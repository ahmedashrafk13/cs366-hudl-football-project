"""Step 2b: the exact numbers behind each dashboard insight -> data/clean/insight_stats.json.

Each block mirrors one visualization (V1..V16) and computes what that view shows with all controls at their defaults
(all leagues, matchweeks 1-38, both venues, penalties excluded where the view applies that filter).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
S = pd.read_csv(CLEAN / "shots.csv")
M = pd.read_csv(CLEAN / "matches.csv")
TM = pd.read_csv(CLEAN / "team_matches.csv")
GS = pd.read_csv(CLEAN / "game_states.csv")
PL = pd.read_csv(CLEAN / "players.csv")
NP = S[S.is_penalty == 0]
X = {}


def r(v, d=3):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), d)


# V1 pitch: conversion by zone, six-yard vs edge of box
z = NP.groupby("zone").agg(shots=("xg", "size"), goals=("is_goal", "sum"), conv=("is_goal", "mean"), xg=("xg", "mean"))
X["V1_zone"] = {k: {"shots": int(v.shots), "goals": int(v.goals), "conv": r(v.conv), "xg": r(v.xg)} for k, v in z.iterrows()}
X["V1_share_goals_inside_box"] = r(NP[NP.is_goal == 1].inside_box.mean())
X["V1_share_shots_inside_box"] = r(NP.inside_box.mean())
X["V1_share_shots_outside_box"] = r(1 - NP.inside_box.mean())
X["V1_share_goals_outside_box"] = r(1 - NP[NP.is_goal == 1].inside_box.mean())
central = NP[(NP.x >= 108) & (NP.y >= 32) & (NP.y <= 48)]
X["V1_central_close_conv"] = r(central.is_goal.mean())
X["V1_central_close_shots"] = int(len(central))
# V2 calibration
cal = NP.groupby("xg_band").agg(n=("xg", "size"), xg=("xg", "mean"), rate=("is_goal", "mean"))
X["V2_max_abs_gap"] = r((cal.rate - cal.xg).abs().max())
X["V2_total_goals_np"] = int(NP.is_goal.sum())
X["V2_total_xg_np"] = r(NP.xg.sum(), 1)
# V3 matrix: body group x assist type
def body_group(row):
    if row.body_part == "Head":
        return "Header"
    if "Foot" in row.body_part:
        return "Foot, volley" if row.technique in ("Volley", "Half Volley", "Overhead Kick", "Diving Header") else "Foot, ground / normal"
    return "Other body part"
NP = NP.assign(body_group=NP.apply(body_group, axis=1))
mx = NP.groupby(["assist_type", "body_group"]).agg(shots=("xg", "size"), conv=("is_goal", "mean")).reset_index()
mx = mx[mx.shots >= 100].sort_values("conv", ascending=False)
X["V3_best_cells"] = mx.head(3).round(3).to_dict("records")
X["V3_worst_cells"] = mx.tail(3).round(3).to_dict("records")
hd = NP[NP.body_group == "Header"]
X["V3_header_conv"] = r(hd.is_goal.mean())
X["V3_foot_conv"] = r(NP[NP.body_group.str.startswith("Foot")].is_goal.mean())
X["V3_cutback_conv"] = r(NP[NP.assist_type == "Cut-back"].is_goal.mean())
X["V3_cross_conv"] = r(NP[NP.assist_type == "Cross"].is_goal.mean())
X["V3_throughball_conv"] = r(NP[NP.assist_type == "Through ball"].is_goal.mean())
X["V3_cross_shots"] = int((NP.assist_type == "Cross").sum())
ch = NP[(NP.assist_type == "Cross") & (NP.body_group == "Header")]
X["V3_cross_header_conv"] = r(ch.is_goal.mean())
X["V3_cross_header_shots"] = int(len(ch))
tb = NP[(NP.assist_type == "Through ball") & (NP.body_group == "Foot, ground / normal")]
X["V3_throughball_ground_conv"] = r(tb.is_goal.mean())
X["V3_cutback_shots"] = int((NP.assist_type == "Cut-back").sum())
# V4 league profiles
prof = NP.groupby("league").agg(inside=("inside_box", "mean"), header=("foot_or_head", lambda s: (s == "Header").mean()),
                                counter=("play_pattern", lambda s: (s == "From Counter").mean()),
                                first=("first_time", "mean"), pressure=("under_pressure", "mean"),
                                setpiece=("is_set_piece", "mean"))
X["V4_profiles"] = prof.round(3).to_dict("index")
# V5 points vs xpts
ts = TM.groupby(["league", "team"]).agg(points=("points", "sum"), xpts=("xpts", "sum"), gf=("goals_for", "sum"), xgf=("xg_for", "sum"),
                                        ga=("goals_against", "sum"), xga=("xg_against", "sum")).reset_index()
ts["gap"] = ts.points - ts.xpts
ts["rank"] = ts.groupby("league").points.rank(ascending=False, method="min")
ts["xrank"] = ts.groupby("league").xpts.rank(ascending=False, method="min")
X["V5_top"] = ts.sort_values("gap", ascending=False).head(5).round(1).to_dict("records")
X["V5_bottom"] = ts.sort_values("gap").head(5).round(1).to_dict("records")
lei = ts[ts.team == "Leicester City"].iloc[0]
X["V5_leicester"] = {k: r(lei[k], 1) for k in ("points", "xpts", "gap", "rank", "xrank", "gf", "xgf", "ga", "xga")}
X["V5_teams_within_5"] = int((ts.gap.abs() <= 5).sum())
X["V5_n_teams"] = int(len(ts))
# V6
ts["xgf_pm"] = ts.xgf / 38
ts["xga_pm"] = ts.xga / 38
X["V6_best_attack"] = ts.sort_values("xgf_pm", ascending=False).head(3)[["team", "xgf_pm"]].round(2).to_dict("records")
X["V6_best_defence"] = ts.sort_values("xga_pm").head(3)[["team", "xga_pm"]].round(2).to_dict("records")
X["V6_worst_defence"] = ts.sort_values("xga_pm", ascending=False).head(3)[["team", "xga_pm"]].round(2).to_dict("records")
# V7 finishing
pl = PL[PL.np_shots >= 30]
X["V7_n_players"] = int(len(pl))
X["V7_over"] = int((pl.finishing_z > 1.96).sum())
X["V7_under"] = int((pl.finishing_z < -1.96).sum())
X["V7_expected_by_chance"] = r(len(pl) * 0.05, 1)
X["V7_top_z"] = pl.sort_values("finishing_z", ascending=False).head(5)[["player", "team", "np_shots", "np_goals", "npxg", "finishing_z"]].round(2).to_dict("records")
X["V7_bottom_z"] = pl.sort_values("finishing_z").head(3)[["player", "team", "np_shots", "np_goals", "npxg", "finishing_z"]].round(2).to_dict("records")
# V8 Leicester race: when did actual pull away from expected
lt = TM[TM.team == "Leicester City"].sort_values("match_no")
lt = lt.assign(diff=lt.cum_points - lt.cum_xpts)
X["V8_leicester_final_gap"] = r(lt["diff"].iloc[-1], 1)
X["V8_leicester_gap_at_19"] = r(lt[lt.match_no == 19]["diff"].iloc[0], 1)
X["V8_leicester_min_gap"] = r(lt["diff"].min(), 1)
# V9 minutes
mb = S[S.is_penalty == 0].groupby("minute_bin").agg(goals=("is_goal", "sum"), xg=("xg", "sum"), shots=("xg", "size"))
mb["goal_share"] = mb.goals / mb.goals.sum()
mb["xg_share"] = mb.xg / mb.xg.sum()
X["V9_bins"] = mb.round(4).to_dict("index")
X["V9_share_goals_last_15_incl_stoppage"] = r(mb.loc[["75-79", "80-84", "85-89", "90+"]].goal_share.sum())
X["V9_share_goals_first_15"] = r(mb.loc[["00-04", "05-09", "10-14"]].goal_share.sum())
X["V9_conv_by_half"] = S[S.is_penalty == 0].groupby("half").is_goal.mean().round(4).to_dict()
X["V9_xg_per_shot_by_half"] = S[S.is_penalty == 0].groupby("half").xg.mean().round(4).to_dict()
# V10 game state
g = GS.groupby(["league", "game_state"]).agg(minutes=("minutes", "sum"), xg=("xg", "sum"), shots=("shots", "sum"))
g["xg90"] = g.xg / g.minutes * 90
g["shots90"] = g.shots / g.minutes * 90
X["V10"] = {f"{a}|{b}": {"xg90": r(v.xg90), "shots90": r(v.shots90)} for (a, b), v in g.iterrows()}
ga = GS.groupby("game_state").agg(minutes=("minutes", "sum"), xg=("xg", "sum"), shots=("shots", "sum"))
X["V10_all"] = {k: {"xg90": r(v.xg / v.minutes * 90), "shots90": r(v.shots / v.minutes * 90), "xg_per_shot": r(v.xg / v.shots),
                    "minutes_share": r(v.minutes / ga.minutes.sum())} for k, v in ga.iterrows()}
# V11 home advantage by club
h = TM.groupby(["team", "league", "venue"]).agg(pts=("points", "mean"), xgd=("xg_for", "mean"), xga=("xg_against", "mean")).reset_index()
hp = h.pivot_table(index=["team", "league"], columns="venue", values="pts").reset_index()
hp["adv"] = hp.Home - hp.Away
X["V11_top"] = hp.sort_values("adv", ascending=False).head(4).round(2).to_dict("records")
X["V11_negative"] = hp.sort_values("adv").head(4).round(2).to_dict("records")
X["V11_n_negative"] = int((hp.adv < 0).sum())
X["V11_league_home_adv"] = (TM.groupby(["league", "venue"]).points.mean().unstack().assign(adv=lambda d: d.Home - d.Away).adv).round(3).to_dict()
# V12 season trend
wk = TM.groupby(["league", "matchweek"]).apply(lambda d: (d.goals_for + d.goals_against).mean()).rename("gpm").reset_index()
first = wk[wk.matchweek <= 10].groupby("league").gpm.mean()
last = wk[wk.matchweek >= 29].groupby("league").gpm.mean()
X["V12_first10_vs_last10"] = {l: {"first10": r(first[l], 2), "last10": r(last[l], 2)} for l in first.index}
X["V12_corr_week_goals"] = r(wk.matchweek.corr(wk.gpm))
# V13
M["margin"] = (M.home_xg - M.away_xg).abs()
M["verdict"] = np.where(M.result == "Draw", "Draw", np.where((M.home_xg > M.away_xg) == (M.result == "Home win"), "won", "lost"))
bands = [(0, .5), (.5, 1), (1, 1.5), (1.5, 2), (2, 99)]
X["V13"] = {}
for lo, hi in bands:
    sub = M[(M.margin >= lo) & (M.margin < hi)]
    X["V13"][f"{lo}-{hi}"] = {"n": int(len(sub)), "won": r((sub.verdict == "won").mean()), "draw": r((sub.verdict == "Draw").mean()),
                              "lost": r((sub.verdict == "lost").mean())}
X["V13_all"] = {"won": r((M.verdict == "won").mean()), "draw": r((M.verdict == "Draw").mean()), "lost": r((M.verdict == "lost").mean())}
# V14 Elo vs chance share
M["home_xg_share"] = M.home_xg / (M.home_xg + M.away_xg)
M["elo_band"] = (M.elo_diff / 100).round().clip(-4, 4) * 100
eb = M.groupby("elo_band").home_xg_share.agg(["median", "size"])
X["V14_bands"] = {str(int(k)): {"median": r(v["median"]), "n": int(v["size"])} for k, v in eb.iterrows()}
X["V14_corr"] = r(M.elo_diff.corr(M.home_xg_share))
even = M[M.elo_band == 0]
X["V14_even_iqr"] = [r(even.home_xg_share.quantile(.25)), r(even.home_xg_share.quantile(.75))]
# V15 market vs xG
X["V15_corr"] = r(M.mkt_p_home.corr(M.xg_p_home))
X["V15_brier_market"] = r(((M.mkt_p_home - (M.result == "Home win")) ** 2).mean(), 4)
X["V15_brier_xg"] = r(((M.xg_p_home - (M.result == "Home win")) ** 2).mean(), 4)
fav = M[M.mkt_p_home >= 0.7]
X["V15_heavy_home_fav"] = {"n": int(len(fav)), "home_win": r((fav.result == "Home win").mean()), "mean_market": r(fav.mkt_p_home.mean()),
                           "xg_said_home_better": r((fav.xg_p_home > fav.xg_p_away).mean())}
X["V15_upsets_where_xg_agreed"] = r(((M.mkt_p_home > 0.6) & (M.result == "Away win") & (M.xg_p_away > M.xg_p_home)).sum() /
                                    max(1, ((M.mkt_p_home > 0.6) & (M.result == "Away win")).sum()))
# V16 style
st = TM.groupby(["league", "team"]).agg(opp60=("opp_passes_own_60", "sum"), dah=("def_actions_high", "sum"),
                                        passes=("passes", "sum"), opp=("opp_passes", "sum"), pts=("points", "mean"),
                                        xgd=("xg_for", "mean")).reset_index()
st["ppda"] = st.opp60 / st.dah
st["poss"] = st.passes / (st.passes + st.opp)
st["xgdiff"] = (TM.groupby(["league", "team"]).xg_for.mean() - TM.groupby(["league", "team"]).xg_against.mean()).values
X["V16_press_poss_corr"] = r(st.ppda.corr(st.poss))
X["V16_poss_pts_corr"] = r(st.poss.corr(st.pts))
X["V16_ppda_pts_corr"] = r(st.ppda.corr(st.pts))
X["V16_most_possession"] = st.sort_values("poss", ascending=False).head(3)[["team", "poss", "ppda"]].round(3).to_dict("records")
X["V16_most_pressing"] = st.sort_values("ppda").head(3)[["team", "poss", "ppda"]].round(2).to_dict("records")
X["V16_least_pressing"] = st.sort_values("ppda", ascending=False).head(3)[["team", "poss", "ppda"]].round(2).to_dict("records")
X["V16_league_ppda"] = st.groupby("league").apply(lambda d: d.opp60.sum() / d.dah.sum()).round(2).to_dict()
lc = st[st.team == "Leicester City"].iloc[0]
X["V16_leicester"] = {"poss": r(lc.poss), "ppda": r(lc.ppda, 2), "poss_rank_pl": int(st[st.league == "Premier League"].poss.rank(ascending=False)[lc.name])}
(CLEAN / "insight_stats.json").write_text(json.dumps(X, indent=1, default=str))
print("insight stats:", len(X), "keys")
