"""
Pre-computed tables for the expert views (run after 01_build_dataset.py; needs networkx and scipy).

  shot_sets.csv      V3  parallel sets of every shot: delivery > phase > body part > outcome, ribbons coloured by outcome,
                         one geometry per League x Venue x Penalties setting (30 settings)
  style_long.csv     V16 / V19  team-match x 8 style axes (numerator / denominator), so Tableau can rebuild each club's
                         season value under any league / matchweek / venue filter
  pass_network.csv   V17 / V18  season passing network of every club: pitch lines, nodes at average position, strongest links,
                         and the directed passer x receiver counts for the matrix
  network_stats.json numbers quoted in the report and deck
Tableau has no parallel-set, network or radar marks, so their geometry is computed here and drawn as polygons and lines.
"""
import gzip
import json
from collections import defaultdict
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy.stats import spearmanr


ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
RAW = ROOT / "data" / "raw"
stats = {}
LEAGUES = ["Premier League", "La Liga", "Serie A", "Ligue 1"]

# ---------------------------------------------------------------------------
# V3  parallel sets of shots
# ---------------------------------------------------------------------------
S = pd.read_csv(CLEAN / "shots.csv")
S["Phase"] = np.select([S.shot_type.eq("Penalty"), S.is_set_piece.eq(1), S.play_pattern.eq("From Counter")],
                       ["Penalty", "Set piece", "Counter-attack"], "Open play")
S["Delivery"] = S.assist_type.replace({"No assist (individual / rebound)": "No assist", "Set-piece delivery": "Set-piece ball"})
S["Body"] = S.foot_or_head.replace({"Other": "Other body part"})
S["Outcome"] = S.outcome_group
ORDERS = {"Delivery": ["Through ball", "Cut-back", "Ground pass", "Lofted pass", "Cross", "Set-piece ball", "No assist"],
          "Phase": ["Open play", "Counter-attack", "Set piece", "Penalty"],
          "Body": ["Foot", "Header", "Other body part"],
          "Outcome": ["Goal", "Saved", "Blocked", "Off target"]}
DIMS = list(ORDERS)
AX_TITLE = {"Delivery": "Delivery", "Phase": "Phase of play", "Body": "Body part", "Outcome": "Outcome"}
OUT_I = {o: i for i, o in enumerate(ORDERS["Outcome"])}
BARW, NS = 0.035, 14
GAP_AX = {0: 0.02, 1: 0.07, 2: 0.07, 3: 0.03}       # middle axes keep a gap above each category for its label
CHAR_U = 0.04                                        # x-units per character of 8 pt text in the 960 px zone


def sigmoid_pts(x0, x1, n):
    t = np.linspace(0, 1, n)
    s = 1 / (1 + np.exp(-12 * (t - 0.5)))
    s = (s - s[0]) / (s[-1] - s[0])
    return x0 + (x1 - x0) * t, s


rows = []
for lsel in ["All"] + LEAGUES:
    for vsel in ["All", "Home", "Away"]:
        for psel in ["Exclude penalties", "Include penalties"]:
            d = S
            if lsel != "All":
                d = d[d.league == lsel]
            if vsel != "All":
                d = d[d.venue == vsel]
            if psel == "Exclude penalties":
                d = d[d.Phase != "Penalty"]
            N = len(d)
            sel = {"League Sel": lsel, "Venue Sel": vsel, "Penalty Sel": psel}
            span, scale_ax = {}, {}
            for k, dim in enumerate(DIMS):
                cats = [c for c in ORDERS[dim] if (d[dim] == c).any()]
                middle = 0 < k < len(DIMS) - 1
                gap = GAP_AX[k]
                scale_ax[k] = (1 - gap * (len(cats) if middle else len(cats) - 1)) / N
                y = 1.0 - (gap if middle else 0)
                for c in cats:
                    h = (d[dim] == c).sum() * scale_ax[k]
                    span[(k, c)] = [y, y - h, y]
                    y -= h + gap
                for c in cats:
                    top, bot, _ = span[(k, c)]
                    n = int((d[dim] == c).sum())
                    goals = int(((d[dim] == c) & (d.Outcome == "Goal")).sum())
                    for v, (x, yy) in enumerate([(k - BARW / 2, top), (k + BARW / 2, top), (k + BARW / 2, bot), (k - BARW / 2, bot)]):
                        rows.append({**sel, "Kind": "bar", "Shape ID": f"bar|{k}|{c}", "Vertex": v + 1, "X": x, "Y": yy,
                                     "Colour Key": "Axis bar", "Axis": AX_TITLE[dim], "From": c, "To": "", "Outcome": "",
                                     "Shots": n, "Goals": goals, "Share": n / N, "Label": ""})
                    if dim == "Outcome":
                        lab = f"{c}  {n:,} ({n / N:.1%})"
                    else:
                        lab = f"{c}  {n:,} ({n / N:.0%})" if n / N >= 0.03 else ""
                    off = 0.06 + len(lab) * CHAR_U / 2
                    lx, ly = (k, top + GAP_AX[k] / 2) if middle else (k + (-off if k == 0 else off), (top + bot) / 2)
                    rows.append({**sel, "Kind": "label", "Shape ID": f"lab|{k}|{c}", "Vertex": 1, "X": round(lx, 4),
                                 "Y": round(ly, 5), "Colour Key": "Axis bar", "Axis": AX_TITLE[dim], "From": c, "To": "",
                                 "Outcome": "", "Shots": n, "Goals": goals, "Share": n / N, "Label": lab})
            incur = {key: v[0] for key, v in span.items()}
            for k in range(len(DIMS) - 1):
                a, b = DIMS[k], DIMS[k + 1]
                g = d.groupby(["Outcome", a, b]).size()
                items = [(o, ca, cb, n) for (o, ca, cb), n in g.items()]
                pos = {}
                for o, ca, cb, n in sorted(items, key=lambda t: (ORDERS[a].index(t[1]), OUT_I[t[0]], ORDERS[b].index(t[2]))):
                    h = n * scale_ax[k]
                    y0 = span[(k, ca)][2]
                    span[(k, ca)][2] -= h
                    pos[(o, ca, cb)] = [y0, y0 - h]
                for o, ca, cb, n in sorted(items, key=lambda t: (ORDERS[b].index(t[2]), OUT_I[t[0]], ORDERS[a].index(t[1]))):
                    h = n * scale_ax[k + 1]
                    y0 = incur[(k + 1, cb)]
                    incur[(k + 1, cb)] -= h
                    pos[(o, ca, cb)] += [y0, y0 - h]
                for (o, ca, cb), (lt, lb, rt, rb) in pos.items():
                    n = int(g[(o, ca, cb)])
                    xs, s = sigmoid_pts(k + BARW / 2, k + 1 - BARW / 2, NS)
                    top = list(zip(xs, lt + (rt - lt) * s))
                    bot = list(zip(xs[::-1], (lb + (rb - lb) * s)[::-1]))
                    for v, (x, yy) in enumerate(top + bot):
                        rows.append({**sel, "Kind": "ribbon", "Shape ID": f"rib|{k}|{o}|{ca}|{cb}", "Vertex": v + 1,
                                     "X": round(x, 4), "Y": round(yy, 5), "Colour Key": o,
                                     "Axis": f"{AX_TITLE[a]} to {AX_TITLE[b]}", "From": ca, "To": cb, "Outcome": o,
                                     "Shots": n, "Goals": n if o == "Goal" else 0, "Share": n / N, "Label": ""})
sets = pd.DataFrame(rows)
for c in ["X", "Y", "Share"]:
    sets[c] = sets[c].round(5)
sets.to_csv(CLEAN / "shot_sets.csv", index=False)
print("shot_sets", sets.shape)
np_ = S[S.Phase != "Penalty"]
conv = np_.groupby("Delivery").apply(lambda g: (g.Outcome == "Goal").mean()).round(3).to_dict()
stats["sets"] = {
    "shots_np": len(np_), "goals_np": int((np_.Outcome == "Goal").sum()),
    "conversion_by_delivery": conv,
    "share_by_delivery": (np_.Delivery.value_counts(normalize=True).round(3)).to_dict(),
    "header_share_of_crosses": round((np_[np_.Delivery == "Cross"].Body == "Header").mean(), 3),
    "conversion_cross_header": round((np_[(np_.Delivery == "Cross") & (np_.Body == "Header")].Outcome == "Goal").mean(), 3),
    "conversion_cross_foot": round((np_[(np_.Delivery == "Cross") & (np_.Body == "Foot")].Outcome == "Goal").mean(), 3),
    "blocked_share": round((np_.Outcome == "Blocked").mean(), 3),
    "counter_conversion": round((np_[np_.Phase == "Counter-attack"].Outcome == "Goal").mean(), 3),
    "open_conversion": round((np_[np_.Phase == "Open play"].Outcome == "Goal").mean(), 3),
    "setpiece_conversion": round((np_[np_.Phase == "Set piece"].Outcome == "Goal").mean(), 3),
}

# ---------------------------------------------------------------------------
# V16 / V19  style axes (long table: numerator / denominator per team-match)
# ---------------------------------------------------------------------------
TM = pd.read_csv(CLEAN / "team_matches.csv")
AXES = [  # (name, unit, numerator, denominator, invert)
    ("Possession", "share of the match's passes", "passes", "pass_total", 0),
    ("Field tilt", "share of final-third passes", "field_tilt", "one", 0),
    ("Pressing", "PPDA, low = intense (axis flipped)", "opp_passes_own_60", "def_actions_high", 1),
    ("Line height", "avg. height of defensive actions (m)", "def_action_height_m", "one", 0),
    ("Pass length", "avg. pass length (m)", "avg_pass_length_m", "one", 0),
    ("Crosses", "crosses per match", "crosses", "one", 0),
    ("Chances made", "npxG for per match", "npxg_for", "one", 0),
    ("Chances denied", "npxG against per match, low = good (axis flipped)", "npxg_against", "one", 1),
]
TM["pass_total"] = TM.passes + TM.opp_passes
TM["one"] = 1.0
long = []
for k, (nm, unit, num, den, inv) in enumerate(AXES):
    t = TM[["match_id", "team", "league", "matchweek", "venue"]].copy()
    t["Axis"], t["Axis Name"], t["Axis Unit"], t["Invert"] = k + 1, nm, unit, inv
    t["Num"], t["Den"] = TM[num].astype(float), TM[den].astype(float)
    long.append(t)
style = pd.concat(long, ignore_index=True)
# radar closure: axis 1 again as axis 9 (same angle as axis 1), so a club's radar outline can be drawn as a closed line
style = pd.concat([style, style[style.Axis == 1].assign(Axis=9)], ignore_index=True)
season = style[style.Axis <= 8].groupby(["team", "league", "Axis"]).apply(lambda g: g.Num.sum() / g.Den.sum()).unstack()
season.columns = [a[0] for a in AXES]
pts = TM.groupby("team").points.sum()
stats["style"] = {
    "axes": [a[0] for a in AXES],
    "spearman_vs_points": {c: round(spearmanr(season[c], pts.reindex(season.index.get_level_values(0)))[0], 2) for c in season.columns},
    "possession_vs_pressing_rho": round(spearmanr(season["Possession"], -season["Pressing"])[0], 2),
    "pressing_vs_line_rho": round(spearmanr(-season["Pressing"], season["Line height"])[0], 2),
    "passlen_vs_possession_rho": round(spearmanr(season["Pass length"], season["Possession"])[0], 2),
    "leicester": {c: round(float(season.loc["Leicester City"][c].iloc[0]), 3) for c in season.columns},
    "leicester_possession_rank": int(season["Possession"].rank(ascending=False).loc["Leicester City"].iloc[0]),
    "teams": len(season),
}

# radar grid (V19): rings at 0, 50 and 100% of each axis range plus 8 spokes, appended to style_long as Kind = "grid"
R0 = 0.15
g = []
for lev in (0.0, 0.5, 1.0):
    r = R0 + (1 - R0) * lev
    for v, t in enumerate(np.linspace(0, 2 * np.pi, 73)):
        g.append({"Kind": "grid", "Shape ID": f"ring|{lev}", "Vertex": v + 1, "GX": r * np.sin(t), "GY": r * np.cos(t), "Grid Level": lev})
for k in range(len(AXES)):
    a = 2 * np.pi * k / len(AXES)
    for v, r in enumerate((R0, 1.0)):
        g.append({"Kind": "grid", "Shape ID": f"spoke|{k + 1}", "Vertex": v + 1, "GX": r * np.sin(a), "GY": r * np.cos(a), "Grid Level": -1})
style = pd.concat([style.assign(Kind="style"), pd.DataFrame(g).round(5)], ignore_index=True)
style.to_csv(CLEAN / "style_long.csv", index=False)
print("style_long + grid", style.shape)

# ---------------------------------------------------------------------------
# V17 / V18  season passing networks
# ---------------------------------------------------------------------------
PL = pd.read_csv(CLEAN / "players.csv")
CACHE = CLEAN / "pass_pairs_raw.csv"
NODE_CACHE = CLEAN / "pass_nodes_raw.csv"
SET_TYPES = {"Corner", "Free Kick", "Throw-in", "Kick Off", "Goal Kick"}
if not CACHE.exists():
    pairs = defaultdict(int)
    node = defaultdict(lambda: [0.0, 0.0, 0, 0.0, 0.0, 0])          # sx, sy, n_made, rx, ry, n_recv
    files = sorted((RAW / "events").glob("*.json.gz"))
    for i, f in enumerate(files):
        for e in json.load(gzip.open(f)):
            if e["type"]["name"] != "Pass":
                continue
            p = e["pass"]
            if "outcome" in p or "recipient" not in p or p.get("type", {}).get("name") in SET_TYPES:
                continue
            tm, a, b = e["team"]["name"], e["player"]["id"], p["recipient"]["id"]
            pairs[(tm, a, b)] += 1
            na, nb = node[(tm, a)], node[(tm, b)]
            na[0] += e["location"][0]; na[1] += e["location"][1]; na[2] += 1  # noqa: E702
            nb[3] += p["end_location"][0]; nb[4] += p["end_location"][1]; nb[5] += 1  # noqa: E702
        if i % 300 == 0:
            print("events", i, "/", len(files))
    pd.DataFrame([(t, a, b, n) for (t, a, b), n in pairs.items()], columns=["team", "passer_id", "recipient_id", "n"]).to_csv(CACHE, index=False)
    pd.DataFrame([(t, p_, *v) for (t, p_), v in node.items()],
                 columns=["team", "player_id", "sx", "sy", "n_made", "rx", "ry", "n_recv"]).to_csv(NODE_CACHE, index=False)
ALIAS = {"Marseille": "Olympique de Marseille", "Caen": "Stade Malherbe Caen"}   # StatsBomb uses two names for these clubs
PP = pd.read_csv(CACHE)
PP["team"] = PP.team.replace(ALIAS)
PP = PP.groupby(["team", "passer_id", "recipient_id"], as_index=False).n.sum()
ND = pd.read_csv(NODE_CACHE)
ND["team"] = ND.team.replace(ALIAS)
ND = ND.groupby(["team", "player_id"], as_index=False).sum()
PL["team"] = PL.team.replace(ALIAS)
PL = (PL.groupby(["player_id", "team"], as_index=False)
        .agg(player=("player", "first"), position_group=("position_group", "first"), minutes=("minutes", "sum")))
team_league = TM.groupby("team").league.first().to_dict()
NAME = {(r.player_id, r.team): r.player for r in PL.itertuples()}
POSG = {(r.player_id, r.team): r.position_group for r in PL.itertuples()}

# pitch markings (StatsBomb 120 x 80 yards, plotted with y flipped so the left touchline is at the top)
def poly(pts_):
    return [(x, 80 - y) for x, y in pts_]


def arc(cx, cy, r, a0, a1, n=40):
    t = np.radians(np.linspace(a0, a1, n))
    return [(cx + r * np.cos(u), cy + r * np.sin(u)) for u in t]


PITCH = {
    "outline": poly([(0, 0), (120, 0), (120, 80), (0, 80), (0, 0)]),
    "halfway": poly([(60, 0), (60, 80)]),
    "centre circle": poly(arc(60, 40, 10, 0, 360, 60)),
    "box L": poly([(0, 18), (18, 18), (18, 62), (0, 62)]),
    "box R": poly([(120, 18), (102, 18), (102, 62), (120, 62)]),
    "six L": poly([(0, 30), (6, 30), (6, 50), (0, 50)]),
    "six R": poly([(120, 30), (114, 30), (114, 50), (120, 50)]),
    "goal L": poly([(0, 36), (-2, 36), (-2, 44), (0, 44)]),
    "goal R": poly([(120, 36), (122, 36), (122, 44), (120, 44)]),
    "D L": poly(arc(12, 40, 10, -53, 53)),
    "D R": poly(arc(108, 40, 10, 127, 233)),
}
net = []
for nm, ptsl in PITCH.items():
    for v, (x, y) in enumerate(ptsl):
        net.append({"Kind": "pitch", "team": "", "Shape ID": "pitch|" + nm, "Vertex": v + 1, "X": round(x, 3), "Y": round(y, 3)})

TOPN, TOPE = 14, 30
team_stats = {}
for tm_name, g in PP.groupby("team"):
    core = PL[PL.team == tm_name].sort_values("minutes", ascending=False).head(TOPN)
    ids = list(core.player_id)
    nd = ND[(ND.team == tm_name) & ND.player_id.isin(ids)].set_index("player_id")
    ids = [i for i in ids if i in nd.index]
    pos_ = {}
    for i in ids:
        r = nd.loc[i]
        nt = r.n_made + r.n_recv
        pos_[i] = ((r.sx + r.rx) / nt, 80 - (r.sy + r.ry) / nt, int(nt))
    gg = g[g.passer_id.isin(ids) & g.recipient_id.isin(ids)]
    G = nx.Graph()
    G.add_nodes_from(ids)
    for r in gg.itertuples():
        if r.passer_id == r.recipient_id:
            continue
        w = G[r.passer_id][r.recipient_id]["weight"] + r.n if G.has_edge(r.passer_id, r.recipient_id) else r.n
        G.add_edge(r.passer_id, r.recipient_id, weight=w)
    for u, v, dd in G.edges(data=True):
        dd["dist"] = 1 / dd["weight"]
    btw = nx.betweenness_centrality(G, weight="dist", normalized=True)
    strength = dict(G.degree(weight="weight"))
    tot = sum(dd["weight"] for *_, dd in G.edges(data=True))
    hub = max(strength, key=strength.get)
    order = sorted(ids, key=lambda i: pos_[i][0])
    lab = {i: NAME.get((i, tm_name), str(i)) for i in ids}
    last = [lab[i].split()[-1] for i in ids]
    short = {i: (lab[i].split()[-1] if last.count(lab[i].split()[-1]) == 1 else lab[i].split()[0][0] + ". " + lab[i].split()[-1])
             for i in ids}
    team_stats[tm_name] = {"league": team_league.get(tm_name, ""), "hub": lab[hub], "hub_share": round(strength[hub] / tot, 3),
                           "density_1pm": round(sum(1 for *_, dd in G.edges(data=True) if dd["weight"] >= 38) / (len(ids) * (len(ids) - 1) / 2), 3),
                           "top_btw": lab[max(btw, key=btw.get)], "internal_passes": int(tot)}
    for i in ids:
        x, y, nt = pos_[i]
        net.append({"Kind": "node", "team": tm_name, "Shape ID": f"node|{i}", "Vertex": 1, "X": round(x, 2), "Y": round(y, 2),
                    "Player": lab[i], "Short": short[i], "Position": POSG.get((i, tm_name), ""), "Involvement": nt,
                    "Betweenness": round(btw[i], 4), "Strength": strength[i], "Order P": order.index(i) + 1})
    edges = sorted(G.edges(data=True), key=lambda e: -e[2]["weight"])[:TOPE]
    for u, v, dd in edges:
        sid = f"edge|{lab[u]} - {lab[v]}"
        for vtx, i in enumerate((u, v)):
            net.append({"Kind": "edge", "team": tm_name, "Shape ID": sid, "Vertex": vtx + 1, "X": round(pos_[i][0], 2),
                        "Y": round(pos_[i][1], 2), "Pair": f"{lab[u]} - {lab[v]}", "Weight": dd["weight"]})
    for r in gg.itertuples():
        if r.passer_id == r.recipient_id:
            continue
        net.append({"Kind": "dir", "team": tm_name, "Shape ID": "dir", "Vertex": 1, "Player": lab[r.passer_id],
                    "Receiver": lab[r.recipient_id], "Short": short[r.passer_id],
                    "Receiver Short": short[r.recipient_id], "Passes": int(r.n), "Order P": order.index(r.passer_id) + 1,
                    "Order R": order.index(r.recipient_id) + 1})
NET = pd.DataFrame(net)
NET["league"] = NET.team.map(team_league).fillna("")
for c in ["Order P", "Order R", "Passes", "Involvement", "Strength", "Weight"]:
    NET[c] = NET[c].astype("Int64")
NET.to_csv(CLEAN / "pass_network.csv", index=False)
print("pass_network", NET.shape, len(team_stats), "teams")

TS = pd.DataFrame(team_stats).T
TS["points"] = pts.reindex(TS.index).astype(float)
TS["hub_share"] = TS.hub_share.astype(float)
TS["density_1pm"] = TS.density_1pm.astype(float)
TS["possession"] = season["Possession"].droplevel(1).reindex(TS.index)
stats["network"] = {
    "teams": len(TS), "nodes_per_team": TOPN, "edges_shown": TOPE,
    "hub_share_median": round(float(TS.hub_share.median()), 3),
    "hub_share_max": [TS.hub_share.astype(float).idxmax(), float(TS.hub_share.max()), TS.loc[TS.hub_share.astype(float).idxmax(), "hub"]],
    "hub_share_min": [TS.hub_share.astype(float).idxmin(), float(TS.hub_share.min()), TS.loc[TS.hub_share.astype(float).idxmin(), "hub"]],
    "hub_share_vs_points_rho": round(spearmanr(TS.hub_share.astype(float), TS.points)[0], 2),
    "density_vs_points_rho": round(spearmanr(TS.density_1pm.astype(float), TS.points)[0], 2),
    "density_vs_possession_rho": round(spearmanr(TS.density_1pm.astype(float), TS.possession)[0], 2),
    "examples": {t: team_stats[t] for t in ["Leicester City", "Barcelona", "Arsenal", "Juventus", "Paris Saint-Germain"] if t in team_stats},
}
# V4 treemap: concentration of chance creation (non-penalty xG, season)
cx = S[S.Phase != "Penalty"].groupby(["league", "team"]).xg.sum().sort_values(ascending=False)
stats["treemap"] = {"top": [[t, lg, round(v, 1)] for (lg, t), v in cx.head(5).items()],
                    "bottom": [[t, lg, round(v, 1)] for (lg, t), v in cx.tail(3).items()],
                    "top10_share": round(cx.head(10).sum() / cx.sum(), 3), "top20_share": round(cx.head(20).sum() / cx.sum(), 3),
                    "ratio_top_bottom": round(cx.iloc[0] / cx.iloc[-1], 1),
                    "league_share": (cx.groupby(level=0).sum() / cx.sum()).round(3).to_dict()}
# V16 / V19 Leicester on the 8 axes (rank among 80 clubs, 1 = highest raw value)
rk = season.rank(ascending=False)
stats["style"]["leicester_rank"] = {c: int(rk.loc["Leicester City"][c].iloc[0]) for c in season.columns}
stats["style"]["barcelona"] = {c: round(float(season.loc["Barcelona"][c].iloc[0]), 3) for c in season.columns}
stats["style"]["barcelona_rank"] = {c: int(rk.loc["Barcelona"][c].iloc[0]) for c in season.columns}
# V18 strongest directed pairs
dirs = NET[NET.Kind == "dir"]
lei = dirs[dirs.team == "Leicester City"].sort_values("Passes", ascending=False)
stats["matrix"] = {"leicester_top_pairs": [[r.Player, r.Receiver, int(r.Passes)] for r in lei.head(3).itertuples()],
                   "leicester_to_vardy": [[r.Player, int(r.Passes)] for r in lei[lei.Receiver == "Jamie Vardy"].head(2).itertuples()],
                   "leicester_gk_share": round(lei[lei.Player == "Kasper Schmeichel"].Passes.sum() / lei.Passes.sum(), 3)}
bar = dirs[dirs.team == "Barcelona"].sort_values("Passes", ascending=False)
stats["matrix"]["barcelona_top_pairs"] = [[r.Player, r.Receiver, int(r.Passes)] for r in bar.head(3).itertuples()]
(CLEAN / "network_stats.json").write_text(json.dumps(stats, indent=1, default=str))
print(json.dumps(stats, indent=1, default=str)[:3000])
