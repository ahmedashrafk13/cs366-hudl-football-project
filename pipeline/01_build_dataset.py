"""Step 1: raw StatsBomb JSON + football-data.co.uk + stadium geocodes -> clean analysis tables (data/clean).

Outputs
  shots.csv          main dataset: one row per shot (all four leagues, 2015/16)
  matches.csv        one row per match: score, xG, expected points, market odds, Elo, referee, stadium
  team_matches.csv   one row per team per match (long form) with style metrics and cumulative season curves
  game_states.csv    one row per team x match x game state (leading / level / trailing): minutes, shots, xG, goals
  players.csv        one row per player x team: minutes, shots, goals, npxG, xA, finishing z-score
  stadiums.csv       one row per home stadium with coordinates (from 01b_geocode_stadiums.py)
  cleaning_log.json  every count used to document the cleaning steps
"""
from __future__ import annotations

import gzip
import json
import math
import sys
import unicodedata
import multiprocessing as mp
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)

LEAGUES = {(2, 27): ("Premier League", "England", "E0"), (11, 27): ("La Liga", "Spain", "SP1"),
           (12, 27): ("Serie A", "Italy", "I1"), (7, 27): ("Ligue 1", "France", "F1")}
YD2M = 0.9144
GOAL_X, GOAL_Y, POST_L, POST_R = 120.0, 40.0, 36.0, 44.0

POS_GROUP = {1: "Goalkeeper"}
POS_GROUP.update({i: "Defender" for i in range(2, 9)})
POS_GROUP.update({i: "Midfielder" for i in range(9, 17)})
POS_GROUP.update({i: "Midfielder" for i in (18, 19, 20)})
POS_GROUP.update({i: "Forward" for i in (17, 21, 22, 23, 24, 25)})


# ---------------------------------------------------------------------------
# geometry helpers
# ---------------------------------------------------------------------------
def shot_distance_m(x, y):
    return math.hypot(GOAL_X - x, GOAL_Y - y) * YD2M


def shot_angle_deg(x, y):
    """Angle subtended by the two goalposts as seen from the shot location (bigger = more goal to aim at)."""
    a = math.atan2(POST_R - y, GOAL_X - x) - math.atan2(POST_L - y, GOAL_X - x)
    a = abs(a)
    if a > math.pi:
        a = 2 * math.pi - a
    return math.degrees(a)


def in_triangle(px, py, ax, ay, bx, by, cx, cy):
    def sign(x1, y1, x2, y2, x3, y3):
        return (x1 - x3) * (y2 - y3) - (x2 - x3) * (y1 - y3)
    d1, d2, d3 = sign(px, py, ax, ay, bx, by), sign(px, py, bx, by, cx, cy), sign(px, py, cx, cy, ax, ay)
    neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (neg and pos)


def clean_name(s):
    """Same standardisation as 01b: trim tabs/spaces, collapse doubled apostrophes, Unicode NFC."""
    if not s:
        return None
    return unicodedata.normalize("NFC", " ".join(s.replace("''", "'").split()))


def ts_minutes(ts: str) -> float:
    h, m, s = ts.split(":")
    return int(h) * 60 + int(m) + float(s) / 60


def clock(period: int, minute: int, second: int) -> float:
    """Match clock in minutes, as StatsBomb reports it (period 2 starts at 45:00)."""
    return minute + second / 60


# ---------------------------------------------------------------------------
# per-match extraction (runs in worker processes)
# ---------------------------------------------------------------------------
def parse_match(args):
    mid, home_id, away_id = args
    ev = json.load(gzip.open(RAW / "events" / f"{mid}.json.gz"))
    ev.sort(key=lambda e: e["index"])
    by_id = {e["id"]: e for e in ev}
    teams = (home_id, away_id)
    other = {home_id: away_id, away_id: home_id}
    agg = {t: Counter() for t in teams}
    formation = {}
    sums = {t: defaultdict(float) for t in teams}
    goals_timeline = []          # (clock, scoring_team)
    shots = []
    reds = {t: 0 for t in teams}
    period_end = {}
    types = Counter()
    for e in ev:
        tname = e["type"]["name"]
        types[tname] += 1
        team = e.get("team", {}).get("id")
        per = e["period"]
        if tname == "Starting XI":
            formation[team] = str(e["tactics"]["formation"])
        if tname == "Half End":
            period_end[per] = max(period_end.get(per, 0), clock(per, e["minute"], e["second"]))
        if team not in agg:
            continue
        a, sm = agg[team], sums[team]
        loc = e.get("location")
        if tname == "Pass":
            p = e["pass"]
            ptype = p.get("type", {}).get("name")
            a["passes"] += 1
            if "outcome" not in p:
                a["passes_completed"] += 1
            if ptype not in ("Corner", "Free Kick", "Throw-in", "Goal Kick", "Kick Off"):
                a["open_passes"] += 1
                if loc and loc[0] < 72:          # opponent's own 60% of the pitch, seen from the passing team
                    a["passes_own_60"] += 1
            if loc and loc[0] >= 80:
                a["final_third_passes"] += 1
            sm["pass_length"] += p.get("length", 0) * YD2M
            if p.get("cross"):
                a["crosses"] += 1
            if p.get("through_ball") or p.get("technique", {}).get("name") == "Through Ball":
                a["through_balls"] += 1
            if loc and p.get("end_location") and p["end_location"][0] - loc[0] >= 9.0 and "outcome" not in p:
                a["progressive_passes"] += 1
        elif tname in ("Pressure",):
            a["pressures"] += 1
            if loc:
                sm["pressure_x"] += loc[0]
                if loc[0] >= 80:
                    a["high_pressures"] += 1
        is_tackle = tname == "Duel" and e.get("duel", {}).get("type", {}).get("name") == "Tackle"
        if is_tackle or tname in ("Interception", "Foul Committed", "Ball Recovery", "Block", "Clearance"):
            a["def_actions"] += 1                # all ball-winning / ball-stopping actions -> defensive line height
            if loc:
                sm["def_x"] += loc[0]
        if (is_tackle or tname in ("Interception", "Foul Committed")) and loc and loc[0] >= 48:
            a["def_actions_high"] += 1           # PPDA denominator: tackles + interceptions + fouls in the opponent's 60%
        if tname == "Dribble":
            a["dribbles"] += 1
            if e["dribble"].get("outcome", {}).get("name") == "Complete":
                a["dribbles_completed"] += 1
        if tname == "Foul Committed":
            a["fouls"] += 1
            card = e.get("foul_committed", {}).get("card", {}).get("name", "")
            if "Red" in card:
                reds[team] += 1
        if tname == "Bad Behaviour":
            card = e.get("bad_behaviour", {}).get("card", {}).get("name", "")
            if "Red" in card:
                reds[team] += 1
        if tname == "Own Goal For":
            goals_timeline.append((per, clock(per, e["minute"], e["second"]), e["index"], team, True))
        if tname == "Shot":
            s = e["shot"]
            x, y = e["location"][0], e["location"][1]
            ff = s.get("freeze_frame") or []
            gk = [p for p in ff if not p["teammate"] and p["position"]["id"] == 1]
            opp_cone = sum(1 for p in ff if not p["teammate"] and in_triangle(p["location"][0], p["location"][1], x, y, GOAL_X, POST_L, GOAL_X, POST_R))
            opp_near = sum(1 for p in ff if not p["teammate"] and math.hypot(p["location"][0] - x, p["location"][1] - y) <= 5.47)  # 5 m
            gk_off_line = (GOAL_X - gk[0]["location"][0]) * YD2M if gk else None
            kp = by_id.get(s.get("key_pass_id")) if s.get("key_pass_id") else None
            assist = "No assist (individual / rebound)"
            if kp is not None:
                kpp = kp["pass"]
                ptype = kpp.get("type", {}).get("name")
                if ptype in ("Corner", "Free Kick", "Throw-in"):
                    assist = "Set-piece delivery"
                elif kpp.get("cut_back"):
                    assist = "Cut-back"
                elif kpp.get("cross"):
                    assist = "Cross"
                elif kpp.get("through_ball") or kpp.get("technique", {}).get("name") == "Through Ball":
                    assist = "Through ball"
                elif kpp.get("height", {}).get("name") == "Ground Pass":
                    assist = "Ground pass"
                else:
                    assist = "Lofted pass"
            end = s.get("end_location") or [None, None, None]
            shots.append({
                "shot_id": e["id"], "match_id": mid, "index": e["index"], "team_id": team, "period": per,
                "minute": e["minute"], "second": e["second"], "clock": clock(per, e["minute"], e["second"]),
                "player_id": e["player"]["id"], "player": e["player"]["name"], "position_id": e["position"]["id"],
                "position": e["position"]["name"], "x": x, "y": y,
                "end_x": end[0], "end_y": end[1], "end_z": end[2] if len(end) > 2 else None,
                "xg": s.get("statsbomb_xg"), "outcome": s["outcome"]["name"], "body_part": s["body_part"]["name"],
                "technique": s["technique"]["name"], "shot_type": s["type"]["name"],
                "play_pattern": e["play_pattern"]["name"], "first_time": bool(s.get("first_time")),
                "under_pressure": bool(e.get("under_pressure")), "one_on_one": bool(s.get("one_on_one")),
                "follows_dribble": bool(s.get("follows_dribble")), "aerial_won": bool(s.get("aerial_won")),
                "has_freeze_frame": bool(ff), "defenders_in_cone": opp_cone if ff else None,
                "opponents_within_5m": opp_near if ff else None, "gk_off_line_m": gk_off_line,
                "assist_type": assist, "key_pass_player": kp["player"]["name"] if kp is not None else None,
                "key_pass_player_id": kp["player"]["id"] if kp is not None else None,
            })
            if s["outcome"]["name"] == "Goal":
                goals_timeline.append((per, clock(per, e["minute"], e["second"]), e["index"], team, False))
    # minutes per period (for game-state exposure)
    return {"match_id": mid, "shots": shots, "agg": {t: dict(agg[t]) for t in teams},
            "sums": {t: dict(sums[t]) for t in teams}, "formation": formation, "goals": goals_timeline,
            "reds": reds, "period_end": period_end, "types": dict(types), "n_events": len(ev)}


# ---------------------------------------------------------------------------
# expected points (Poisson-binomial over every shot's xG)
# ---------------------------------------------------------------------------
def goal_dist(xgs):
    d = np.array([1.0])
    for p in xgs:
        d = np.append(d, 0) * (1 - p) + np.append(0, d) * p
    return d


def outcome_probs(xg_h, xg_a):
    dh, da = goal_dist(xg_h), goal_dist(xg_a)
    m = np.outer(dh, da)
    ph = float(np.tril(m, -1).sum())
    pd_ = float(np.trace(m))
    pa = float(np.triu(m, 1).sum())
    return ph, pd_, pa


# ---------------------------------------------------------------------------
# Elo from football-data.co.uk results 2010/11 - 2015/16 (pre-match ratings for 2015/16)
# ---------------------------------------------------------------------------
def fd_date(s):
    for f in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    raise ValueError(s)


def load_fd(code, season):
    df = pd.read_csv(RAW / "football_data" / f"{code}_{season}.csv", encoding="latin-1")
    df = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    df["date"] = df["Date"].map(fd_date)
    return df


def compute_elo(code, log):
    """World-Football-Elo style: K=20, home advantage 60, goal-difference multiplier.
    Promoted clubs enter at the mean rating of the clubs relegated the season before."""
    seasons = ["1011", "1112", "1213", "1314", "1415", "1516"]
    R, pre = {}, {}
    prev_teams, relegated_mean = set(), 1450.0
    for s in seasons:
        df = load_fd(code, s).sort_values("date")
        teams = set(df.HomeTeam) | set(df.AwayTeam)
        for t in teams - set(R):
            R[t] = relegated_mean if prev_teams else 1500.0
        for r in df.itertuples():
            h, a = r.HomeTeam, r.AwayTeam
            if s == "1516":
                pre[(r.date, h, a)] = (R[h], R[a])
            dr = R[h] + 60 - R[a]
            we = 1 / (10 ** (-dr / 400) + 1)
            gd = abs(int(r.FTHG) - int(r.FTAG))
            g = 1 if gd <= 1 else (1.5 if gd == 2 else (11 + gd) / 8)
            w = 1.0 if r.FTHG > r.FTAG else (0.5 if r.FTHG == r.FTAG else 0.0)
            R[h] += 20 * g * (w - we)
            R[a] -= 20 * g * (w - we)
        if s != "1516":
            # clubs missing next season = relegated; computed when the next file is read
            nxt = load_fd(code, seasons[seasons.index(s) + 1])
            nteams = set(nxt.HomeTeam) | set(nxt.AwayTeam)
            rel = [R[t] for t in teams - nteams]
            relegated_mean = float(np.mean(rel)) if rel else 1450.0
            prev_teams = teams
    log[f"elo_{code}_clubs_rated"] = len(R)
    return pre


# ---------------------------------------------------------------------------
def main():
    log = {}
    comps = json.load(open(RAW / "competitions.json", encoding="utf-8"))
    log["statsbomb_competitions_available"] = len(comps)
    matches = []
    for (cid, sid), (lname, country, code) in LEAGUES.items():
        for m in json.load(open(RAW / "matches" / f"{cid}_{sid}.json", encoding="utf-8")):
            matches.append({
                "match_id": m["match_id"], "league": lname, "country": country, "fd_code": code,
                "match_date": m["match_date"], "kick_off": (m.get("kick_off") or "")[:5], "matchweek": m["match_week"],
                "home_id": m["home_team"]["home_team_id"], "home": m["home_team"]["home_team_name"],
                "away_id": m["away_team"]["away_team_id"], "away": m["away_team"]["away_team_name"],
                "home_goals": m["home_score"], "away_goals": m["away_score"],
                "home_manager": "; ".join((x.get("nickname") or x["name"]) for x in m["home_team"].get("managers", []) or []) or None,
                "away_manager": "; ".join((x.get("nickname") or x["name"]) for x in m["away_team"].get("managers", []) or []) or None,
                "stadium": clean_name((m.get("stadium") or {}).get("name")), "referee": (m.get("referee") or {}).get("name"),
            })
    M = pd.DataFrame(matches)
    log["matches_raw"] = len(M)
    log["matches_by_league_raw"] = M.league.value_counts().to_dict()
    log["missing_stadium"] = int(M.stadium.isna().sum())
    log["missing_referee"] = int(M.referee.isna().sum())
    log["missing_manager"] = int(M.home_manager.isna().sum() + M.away_manager.isna().sum())
    log["missing_kickoff"] = int((M.kick_off == "").sum())

    have = {int(f.name.split(".")[0]) for f in (RAW / "events").glob("*.json.gz")} &            {int(f.name.split(".")[0]) for f in (RAW / "lineups").glob("*.json.gz")}
    log["matches_without_event_file"] = int((~M.match_id.isin(have)).sum())
    if log["matches_without_event_file"]:
        print("WARNING: dev run, missing event files for", log["matches_without_event_file"], "matches", file=sys.stderr)
        M = M[M.match_id.isin(have)].reset_index(drop=True)

    # ---- parse events (parallel)
    args = [(r.match_id, r.home_id, r.away_id) for r in M.itertuples()]
    with mp.Pool(max(2, mp.cpu_count() - 1)) as pool:
        parsed = pool.map(parse_match, args, chunksize=8)
    P = {p["match_id"]: p for p in parsed}
    types = Counter()
    for p in parsed:
        types.update(p["types"])
    log["raw_events_total"] = int(sum(p["n_events"] for p in parsed))
    log["raw_event_types"] = len(types)
    log["raw_event_type_counts"] = dict(types.most_common())

    # ---- score timeline -> game state for every shot; minutes in each state per team
    S_rows, GS_rows = [], []
    for m in M.itertuples():
        p = P[m.match_id]
        h, a = m.home_id, m.away_id
        goals = sorted(p["goals"], key=lambda g: g[2])
        # validate: our goal count must equal the official score
        gh = sum(1 for g in goals if g[3] == h)
        ga = sum(1 for g in goals if g[3] == a)
        if (gh, ga) != (m.home_goals, m.away_goals):
            log.setdefault("score_mismatch", []).append(int(m.match_id))
        score = {h: 0, a: 0}
        gi = 0
        shots = sorted(p["shots"], key=lambda s: s["index"])
        for s in shots:
            while gi < len(goals) and goals[gi][2] < s["index"]:
                score[goals[gi][3]] += 1
                gi += 1
            t, o = s["team_id"], (a if s["team_id"] == h else h)
            s["goal_diff_before"] = score[t] - score[o]
            S_rows.append(s)
        # exposure: game-state minutes per team. timeline in absolute match minutes
        end1 = max(45.0, p["period_end"].get(1, 45.0))
        end2 = max(90.0, p["period_end"].get(2, 90.0))
        def absmin(per, c):
            return c if per == 1 else end1 + (c - 45.0)
        total = end1 + (end2 - 45.0)
        marks = [0.0] + [absmin(g[0], g[1]) for g in goals] + [total]
        st = {h: 0, a: 0}
        expo = {h: Counter(), a: Counter()}
        for k in range(len(marks) - 1):
            dur = max(0.0, marks[k + 1] - marks[k])
            for t, o in ((h, a), (a, h)):
                d = st[t] - st[o]
                expo[t]["Leading" if d > 0 else ("Trailing" if d < 0 else "Level")] += dur
            if k < len(goals):
                st[goals[k][3]] += 1
        for t in (h, a):
            for state in ("Leading", "Level", "Trailing"):
                GS_rows.append({"match_id": m.match_id, "team_id": t, "game_state": state, "minutes": round(expo[t][state], 2)})

    S = pd.DataFrame(S_rows)
    log["shots_raw"] = len(S)

    # ---- clean / standardise shots
    S = S.merge(M[["match_id", "league", "country", "match_date", "matchweek", "home_id", "away_id", "home", "away"]], on="match_id")
    S["venue"] = np.where(S.team_id == S.home_id, "Home", "Away")
    S["team"] = np.where(S.venue == "Home", S.home, S.away)
    S["opponent"] = np.where(S.venue == "Home", S.away, S.home)
    S["is_goal"] = (S.outcome == "Goal").astype(int)
    log["shots_missing_xg"] = int(S.xg.isna().sum())
    S = S.dropna(subset=["xg"])
    S["is_penalty"] = (S.shot_type == "Penalty").astype(int)
    S["distance_m"] = [round(shot_distance_m(x, y), 2) for x, y in zip(S.x, S.y)]
    S["angle_deg"] = [round(shot_angle_deg(x, y), 2) for x, y in zip(S.x, S.y)]
    # body part: standardise four categories
    S["body_part"] = S.body_part.replace({"Other": "Other (chest, knee...)"})
    S["foot_or_head"] = np.where(S.body_part == "Head", "Header", np.where(S.body_part.str.contains("Foot"), "Foot", "Other"))
    S["position_group"] = S.position_id.map(POS_GROUP).fillna("Unknown")
    S["game_state"] = np.where(S.goal_diff_before > 0, "Leading", np.where(S.goal_diff_before < 0, "Trailing", "Level"))
    # time: stoppage time kept in its own bins ("45+", "90+") instead of being merged into the next half
    def tbin(r):
        if r.period == 1 and r.minute >= 45:
            return "45+"
        if r.period == 2 and r.minute >= 90:
            return "90+"
        lo = (r.minute // 15) * 15
        return f"{lo:02d}-{lo + 15:02d}"
    S["time_window"] = S.apply(tbin, axis=1)
    # 5-minute bins as ordered labels; first-half stoppage ("45+ 1H") must not merge with minutes 45-49 of the 2nd half
    def mbin(r):
        if r.period == 1 and r.minute >= 45:
            return "45+ 1H"
        if r.minute >= 90:
            return "90+"
        lo = (r.minute // 5) * 5
        return f"{lo:02d}-{lo + 4:02d}"
    S["minute_bin"] = S.apply(mbin, axis=1)
    S["half"] = np.where(S.period == 1, "1st half", "2nd half")
    S["inside_box"] = ((S.x >= 102) & (S.y >= 18) & (S.y <= 62)).astype(int)
    S["zone"] = np.where((S.x >= 114) & (S.y >= 30) & (S.y <= 50), "Six-yard box",
                 np.where(S.inside_box == 1, np.where((S.y >= 30) & (S.y <= 50), "Central box", "Wide box"),
                          np.where(S.x >= 90, "Edge / outside box", "Long range (30 m+)")))
    S.loc[S.distance_m >= 30, "zone"] = "Long range (30 m+)"
    bins = [0, .05, .1, .15, .2, .3, .4, .5, .6, .7, .8, 1.01]
    labels = ["0.00-0.05", "0.05-0.10", "0.10-0.15", "0.15-0.20", "0.20-0.30", "0.30-0.40", "0.40-0.50", "0.50-0.60", "0.60-0.70", "0.70-0.80", "0.80+"]
    S["xg_band"] = pd.cut(S.xg, bins=bins, labels=labels, right=False).astype(str)
    S["outcome_group"] = S.outcome.replace({"Saved": "Saved", "Saved to Post": "Saved", "Saved Off Target": "Saved",
                                            "Post": "Off target", "Off T": "Off target", "Wayward": "Off target",
                                            "Blocked": "Blocked", "Goal": "Goal"})
    S["on_target"] = S.outcome.isin(["Goal", "Saved", "Saved to Post"]).astype(int)
    # direct set piece = the shot itself is a free kick / penalty / corner, or its key pass was a corner, free kick or throw-in.
    # play_pattern is NOT used: StatsBomb tags a whole possession "From Free Kick" / "From Throw In" even 20 passes later,
    # which would label about 40% of all xG as set-piece xG.
    S["is_set_piece"] = (S.shot_type.isin(["Free Kick", "Penalty", "Corner"]) | (S.assist_type == "Set-piece delivery")).astype(int)
    # outliers: shots from inside the shooter's own half are kept (they are real) but flagged
    S["own_half_shot"] = (S.x < 60).astype(int)
    log["shots_own_half"] = int(S.own_half_shot.sum())
    log["shots_no_freeze_frame"] = int((~S.has_freeze_frame).sum())
    log["shots_freeze_frame_missing_by_type"] = S[~S.has_freeze_frame].shot_type.value_counts().to_dict()
    dup = S.duplicated(subset=["shot_id"]).sum()
    log["shots_duplicate_ids"] = int(dup)
    S = S.drop_duplicates("shot_id")

    # ---- matches: xG, expected points
    rows = []
    for m in M.itertuples():
        sh = S[S.match_id == m.match_id]
        xh, xa = sh[sh.team_id == m.home_id].xg.tolist(), sh[sh.team_id == m.away_id].xg.tolist()
        ph, pdr, pa = outcome_probs(xh, xa)
        rows.append({"match_id": m.match_id, "home_xg": sum(xh), "away_xg": sum(xa),
                     "home_npxg": sh[(sh.team_id == m.home_id) & (sh.is_penalty == 0)].xg.sum(),
                     "away_npxg": sh[(sh.team_id == m.away_id) & (sh.is_penalty == 0)].xg.sum(),
                     "home_shots": len(xh), "away_shots": len(xa),
                     "xg_p_home": ph, "xg_p_draw": pdr, "xg_p_away": pa,
                     "home_xpts": 3 * ph + pdr, "away_xpts": 3 * pa + pdr,
                     "home_formation": P[m.match_id]["formation"].get(m.home_id),
                     "away_formation": P[m.match_id]["formation"].get(m.away_id),
                     "home_reds": P[m.match_id]["reds"][m.home_id], "away_reds": P[m.match_id]["reds"][m.away_id]})
    M = M.merge(pd.DataFrame(rows), on="match_id")
    M["result"] = np.where(M.home_goals > M.away_goals, "Home win", np.where(M.home_goals < M.away_goals, "Away win", "Draw"))
    M["home_points"] = np.select([M.home_goals > M.away_goals, M.home_goals == M.away_goals], [3, 1], 0)
    M["away_points"] = np.select([M.away_goals > M.home_goals, M.home_goals == M.away_goals], [3, 1], 0)

    # ---- football-data.co.uk join: team-name mapping learned from (league, date, score) agreement
    fd = pd.concat([load_fd(c, "1516").assign(fd_code=c) for c in ("E0", "SP1", "I1", "F1")], ignore_index=True)
    log["fd_matches"] = len(fd)
    votes = defaultdict(Counter)
    M["date"] = pd.to_datetime(M.match_date).dt.date
    fd_idx = defaultdict(list)
    for r in fd.itertuples():
        fd_idx[(r.fd_code, r.date)].append(r)
    for m in M.itertuples():
        for dd in (0, -1, 1):
            d = m.date + pd.Timedelta(days=dd)
            for r in fd_idx.get((m.fd_code, d), []):
                if (int(r.FTHG), int(r.FTAG)) == (m.home_goals, m.away_goals):
                    votes[m.home][r.HomeTeam] += 1
                    votes[m.away][r.AwayTeam] += 1
    name_map = {sb: c.most_common(1)[0][0] for sb, c in votes.items()}
    log["team_name_map_size"] = len(name_map)
    log["team_name_map"] = name_map
    log["team_name_map_is_one_to_one"] = len(set(name_map.values())) == len(name_map)
    fdk = {(r["fd_code"], r["HomeTeam"], r["AwayTeam"]): r for r in fd.to_dict("records")}
    log["fd_duplicate_fixtures"] = len(fd) - len(fdk)
    odds_cols = {"PSCH": "pin_close_h", "PSCD": "pin_close_d", "PSCA": "pin_close_a",
                 "B365H": "b365_h", "B365D": "b365_d", "B365A": "b365_a",
                 "HS": "fd_home_shots", "AS": "fd_away_shots", "HST": "fd_home_sot", "AST": "fd_away_sot",
                 "HF": "home_fouls", "AF": "away_fouls", "HC": "home_corners", "AC": "away_corners",
                 "HY": "home_yellows", "AY": "away_yellows", "HR": "fd_home_reds", "AR": "fd_away_reds",
                 "Referee": "fd_referee", "FTHG": "fd_hg", "FTAG": "fd_ag", "date": "fd_date"}
    add = []
    for m in M.itertuples():
        k = (m.fd_code, name_map.get(m.home), name_map.get(m.away))
        row = {"match_id": m.match_id, "fd_join": k in fdk}
        if k in fdk:
            r = fdk[k]
            for c, n in odds_cols.items():
                row[n] = r.get(c)
        add.append(row)
    A = pd.DataFrame(add)
    M = M.merge(A, on="match_id", how="left")
    log["fd_join_matched"] = int(M.fd_join.sum())
    log["fd_join_score_disagreements"] = int(((M.fd_hg != M.home_goals) | (M.fd_ag != M.away_goals))[M.fd_join].sum())
    log["fd_date_shift_days"] = Counter(int((pd.Timestamp(a) - pd.Timestamp(b)).days)
                                        for a, b in zip(M.fd_date[M.fd_join], M.date[M.fd_join]))
    log["fd_date_shift_days"] = {str(k): v for k, v in log["fd_date_shift_days"].items()}
    # referee: StatsBomb has it for most matches; football-data adds it for the Premier League -> fill gaps
    filled = M.referee.isna() & M.fd_referee.notna()
    log["referee_filled_from_fd"] = int(filled.sum())
    M.loc[filled, "referee"] = M.loc[filled, "fd_referee"]
    # market: Pinnacle closing odds -> implied probabilities with the bookmaker margin (overround) removed
    for pre, cols in (("pin", ("pin_close_h", "pin_close_d", "pin_close_a")), ("b365", ("b365_h", "b365_d", "b365_a"))):
        inv = 1 / M[list(cols)].astype(float)
        over = inv.sum(axis=1)
        M[f"{pre}_overround"] = over - 1
        M[f"{pre}_p_home"], M[f"{pre}_p_draw"], M[f"{pre}_p_away"] = (inv.iloc[:, i] / over for i in range(3))
    log["pinnacle_missing"] = int(M.pin_p_home.isna().sum())
    # fall back to Bet365 when the Pinnacle closing line is missing
    for s in ("home", "draw", "away"):
        M[f"mkt_p_{s}"] = M[f"pin_p_{s}"].fillna(M[f"b365_p_{s}"])
    log["market_prob_missing_after_fallback"] = int(M.mkt_p_home.isna().sum())

    # ---- Elo (own computation from five seasons of results)
    pre = {}
    for code in ("E0", "SP1", "I1", "F1"):
        pre.update({(code,) + k: v for k, v in compute_elo(code, log).items()})
    eh, ea = [], []
    for m in M.itertuples():
        v = pre.get((m.fd_code, m.fd_date, name_map.get(m.home), name_map.get(m.away)))
        eh.append(v[0] if v else np.nan)
        ea.append(v[1] if v else np.nan)
    M["home_elo"], M["away_elo"] = eh, ea
    M["elo_diff"] = M.home_elo + 60 - M.away_elo
    M["elo_p_home_not_lose"] = 1 / (10 ** (-M.elo_diff / 400) + 1)
    log["elo_missing"] = int(M.home_elo.isna().sum())

    # ---- missing stadium -> the home team's most frequent home stadium that season
    usual = M.dropna(subset=["stadium"]).groupby("home").stadium.agg(lambda s: s.value_counts().index[0])
    miss = M.stadium.isna()
    log["stadium_filled_from_home_team_mode"] = int(miss.sum())
    M.loc[miss, "stadium"] = M.loc[miss, "home"].map(usual)

    # ---- stadium coordinates
    st = pd.read_csv(RAW / "stadiums_geocoded.csv")
    M = M.merge(st[["stadium", "lat", "lon", "geo_source"]], on="stadium", how="left")
    log["stadium_missing_coords"] = int(M.lat.isna().sum())

    # labels used everywhere
    M["xg_winner"] = np.where(M.home_xg - M.away_xg > 0.0, "Home", "Away")
    M["xg_margin"] = M.home_xg - M.away_xg
    M["match_label"] = M.home + " " + M.home_goals.astype(str) + "-" + M.away_goals.astype(str) + " " + M.away

    # ---- team_matches (long form)
    TM = []
    for m in M.itertuples():
        p = P[m.match_id]
        for side, t, o in (("Home", m.home_id, m.away_id), ("Away", m.away_id, m.home_id)):
            h = side == "Home"
            a, sm = p["agg"][t], p["sums"][t]
            ao = p["agg"][o]
            gf, ga = (m.home_goals, m.away_goals) if h else (m.away_goals, m.home_goals)
            sh_t = S[(S.match_id == m.match_id) & (S.team_id == t)]
            sh_o = S[(S.match_id == m.match_id) & (S.team_id == o)]
            TM.append({
                "match_id": m.match_id, "league": m.league, "match_date": m.match_date, "matchweek": m.matchweek,
                "team": m.home if h else m.away, "opponent": m.away if h else m.home, "venue": side,
                "goals_for": gf, "goals_against": ga, "points": m.home_points if h else m.away_points,
                "result": "Win" if gf > ga else ("Draw" if gf == ga else "Loss"),
                "xg_for": m.home_xg if h else m.away_xg, "xg_against": m.away_xg if h else m.home_xg,
                "npxg_for": m.home_npxg if h else m.away_npxg, "npxg_against": m.away_npxg if h else m.home_npxg,
                "xpts": m.home_xpts if h else m.away_xpts,
                "p_win_xg": m.xg_p_home if h else m.xg_p_away, "p_win_market": m.mkt_p_home if h else m.mkt_p_away,
                "elo": m.home_elo if h else m.away_elo, "opp_elo": m.away_elo if h else m.home_elo,
                "shots": len(sh_t), "shots_against": len(sh_o), "shots_on_target": int(sh_t.on_target.sum()),
                "passes": a.get("passes", 0), "passes_completed": a.get("passes_completed", 0),
                "opp_passes": ao.get("passes", 0),
                "possession_pct": a.get("passes", 0) / max(1, a.get("passes", 0) + ao.get("passes", 0)),
                "ppda": ao.get("passes_own_60", 0) / max(1, a.get("def_actions_high", 0)),
                "opp_passes_own_60": ao.get("passes_own_60", 0), "def_actions_high": a.get("def_actions_high", 0),
                "def_action_height_m": (sm.get("def_x", 0) / max(1, a.get("def_actions", 0))) * YD2M,
                "pressures": a.get("pressures", 0), "high_pressures": a.get("high_pressures", 0),
                "field_tilt": a.get("final_third_passes", 0) / max(1, a.get("final_third_passes", 0) + ao.get("final_third_passes", 0)),
                "avg_pass_length_m": sm.get("pass_length", 0) / max(1, a.get("passes", 0)),
                "crosses": a.get("crosses", 0), "through_balls": a.get("through_balls", 0),
                "progressive_passes": a.get("progressive_passes", 0), "dribbles": a.get("dribbles", 0),
                "fouls": a.get("fouls", 0), "red_cards": p["reds"][t],
                "setpiece_xg": sh_t[sh_t.is_set_piece == 1].xg.sum(),
                "counter_xg": sh_t[sh_t.play_pattern == "From Counter"].xg.sum(),
                "formation": p["formation"].get(t), "stadium": m.stadium, "lat": m.lat, "lon": m.lon,
            })
    TM = pd.DataFrame(TM).sort_values(["team", "match_date"])
    TM["match_no"] = TM.groupby("team").cumcount() + 1
    for c in ("points", "xpts", "goals_for", "xg_for", "npxg_for", "goals_against", "xg_against"):
        TM[f"cum_{c}"] = TM.groupby("team")[c].cumsum()

    # ---- game states
    GS = pd.DataFrame(GS_rows)
    tid2name = {}
    for m in M.itertuples():
        tid2name[m.home_id], tid2name[m.away_id] = m.home, m.away
    GS["team"] = GS.team_id.map(tid2name)
    agg = S.groupby(["match_id", "team_id", "game_state"]).agg(shots=("shot_id", "size"), xg=("xg", "sum"),
                                                              goals=("is_goal", "sum")).reset_index()
    np_ = S[S.is_penalty == 0].groupby(["match_id", "team_id", "game_state"]).xg.sum().rename("npxg").reset_index()
    agg = agg.merge(np_, how="left")
    GS = GS.merge(agg, on=["match_id", "team_id", "game_state"], how="left").fillna({"shots": 0, "xg": 0, "goals": 0, "npxg": 0})
    GS = GS.merge(M[["match_id", "league", "matchweek"]], on="match_id")
    home_of = dict(zip(M.match_id, M.home_id))
    GS["venue"] = np.where(GS.team_id == GS.match_id.map(home_of), "Home", "Away")
    log["game_state_minutes_total"] = round(float(GS.minutes.sum()), 1)

    # ---- players (minutes from lineup position spells)
    mins = Counter()
    pinfo = {}
    for m in M.itertuples():
        lu = json.load(gzip.open(RAW / "lineups" / f"{m.match_id}.json.gz"))
        end_total = max(90.0, P[m.match_id]["period_end"].get(2, 90.0))
        for tm in lu:
            for pl in tm["lineup"]:
                tot = 0.0
                for sp in pl.get("positions", []):
                    f = ts_minutes("00:" + sp["from"]) if sp.get("from") else 0
                    t_ = ts_minutes("00:" + sp["to"]) if sp.get("to") else max(end_total, f)
                    tot += max(0.0, t_ - f)
                key = (pl["player_id"], tm["team_name"])
                if tot > 0:
                    mins[key] += tot
                    pinfo[key] = (pl["player_name"], pl.get("player_nickname"), (pl.get("country") or {}).get("name"),
                                  Counter(sp["position_id"] for sp in pl["positions"]))
    log["lineup_player_team_rows"] = len(mins)
    pl_rows = []
    for (pid, team), mn in mins.items():
        name, nick, nat, posc = pinfo[(pid, team)]
        pl_rows.append({"player_id": pid, "team": team, "player": nick or name, "full_name": name, "nationality": nat,
                        "minutes": round(mn, 1), "main_position_id": posc.most_common(1)[0][0]})
    PL = pd.DataFrame(pl_rows)
    PL["position_group"] = PL.main_position_id.map(POS_GROUP).fillna("Unknown")
    shp = S.groupby(["player_id", "team"]).agg(shots=("shot_id", "size"), goals=("is_goal", "sum"), xg=("xg", "sum"),
                                               np_shots=("is_penalty", lambda s: int((s == 0).sum())),
                                               headers=("foot_or_head", lambda s: int((s == "Header").sum())),
                                               avg_distance_m=("distance_m", "mean")).reset_index()
    npg = S[S.is_penalty == 0].groupby(["player_id", "team"]).agg(np_goals=("is_goal", "sum"), npxg=("xg", "sum"),
                                                                  var_npxg=("xg", lambda s: float((s * (1 - s)).sum()))).reset_index()
    xa = S.dropna(subset=["key_pass_player_id"]).groupby(["key_pass_player_id", "team"]).agg(
        xa=("xg", "sum"), key_passes=("shot_id", "size"), assists=("is_goal", "sum")).reset_index().rename(columns={"key_pass_player_id": "player_id"})
    xa["player_id"] = xa.player_id.astype(int)
    PL = PL.merge(shp, on=["player_id", "team"], how="left").merge(npg, on=["player_id", "team"], how="left").merge(xa, on=["player_id", "team"], how="left")
    for c in ("shots", "goals", "xg", "np_shots", "headers", "np_goals", "npxg", "var_npxg", "xa", "key_passes", "assists"):
        PL[c] = PL[c].fillna(0)
    PL = PL.merge(M.drop_duplicates("home")[["home", "league"]].rename(columns={"home": "team"}), on="team", how="left")
    PL["np_goals_minus_npxg"] = PL.np_goals - PL.npxg
    PL["finishing_z"] = np.where(PL.var_npxg > 0, PL.np_goals_minus_npxg / np.sqrt(PL.var_npxg.where(PL.var_npxg > 0)), np.nan)
    # a player who scored shots for a team but never appeared in its lineup would be a join failure
    log["shots_players_without_minutes"] = int(len(set(zip(S.player_id, S.team)) - set(zip(PL.player_id, PL.team))))
    log["players_rows"] = len(PL)

    # ---- tidy and write
    S = S.merge(M[["match_id", "home_elo", "away_elo", "mkt_p_home", "mkt_p_away", "referee", "stadium"]], on="match_id", how="left")
    S["team_elo"] = np.where(S.venue == "Home", S.home_elo, S.away_elo)
    S["opponent_elo"] = np.where(S.venue == "Home", S.away_elo, S.home_elo)
    S["team_pre_match_win_prob"] = np.where(S.venue == "Home", S.mkt_p_home, S.mkt_p_away)
    S["score_state_label"] = S.goal_diff_before.clip(-3, 3).map(lambda d: f"{d:+d}" if d else "0").replace({"+3": "+3 or more", "-3": "-3 or less"})
    shot_cols = ["shot_id", "match_id", "league", "country", "match_date", "matchweek", "team", "opponent", "venue",
                 "player", "player_id", "position", "position_group", "period", "half", "minute", "minute_bin", "time_window",
                 "x", "y", "distance_m", "angle_deg", "zone", "inside_box", "own_half_shot",
                 "xg", "xg_band", "is_goal", "on_target", "outcome", "outcome_group", "is_penalty", "shot_type", "play_pattern",
                 "body_part", "foot_or_head", "technique", "first_time", "under_pressure", "one_on_one", "follows_dribble",
                 "is_set_piece", "assist_type", "key_pass_player", "defenders_in_cone", "opponents_within_5m", "gk_off_line_m", "has_freeze_frame",
                 "goal_diff_before", "game_state", "score_state_label", "team_elo", "opponent_elo", "team_pre_match_win_prob",
                 "referee", "stadium", "end_x", "end_y", "end_z"]
    S = S[shot_cols].sort_values(["match_date", "match_id", "period", "minute", "x"])
    for c in ("first_time", "under_pressure", "one_on_one", "follows_dribble", "has_freeze_frame"):
        S[c] = S[c].astype(int)
    S.to_csv(CLEAN / "shots.csv", index=False, float_format="%.4f")
    M = M.drop(columns=["date", "fd_join", "fd_hg", "fd_ag"])
    M.to_csv(CLEAN / "matches.csv", index=False, float_format="%.4f")
    TM.to_csv(CLEAN / "team_matches.csv", index=False, float_format="%.4f")
    GS.to_csv(CLEAN / "game_states.csv", index=False, float_format="%.3f")
    PL.to_csv(CLEAN / "players.csv", index=False, float_format="%.4f")
    stadium_tbl = TM[TM.venue == "Home"].groupby(["stadium", "team", "league"]).agg(lat=("lat", "first"), lon=("lon", "first"), home_games=("match_id", "size")).reset_index()
    stadium_tbl.to_csv(CLEAN / "stadiums.csv", index=False)
    log["final_rows"] = {"shots": len(S), "matches": len(M), "team_matches": len(TM), "game_states": len(GS),
                         "players": len(PL), "stadiums": len(stadium_tbl)}
    log["final_columns"] = {"shots": len(S.columns), "matches": len(M.columns), "team_matches": len(TM.columns),
                            "game_states": len(GS.columns), "players": len(PL.columns)}
    log["shots_by_league"] = S.league.value_counts().to_dict()
    log["goals_from_shots"] = int(S.is_goal.sum())
    log["total_xg"] = round(float(S.xg.sum()), 1)
    (CLEAN / "cleaning_log.json").write_text(json.dumps(log, indent=1, default=str))
    print(json.dumps({k: log[k] for k in ("final_rows", "fd_join_matched", "elo_missing", "stadium_missing_coords", "shots_players_without_minutes")}, indent=1, default=str))
    if "score_mismatch" in log:
        print("score mismatches:", len(log["score_mismatch"]))


if __name__ == "__main__":
    main()
