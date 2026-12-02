"""Step 2: exploratory data analysis -> figures/eda/*.png + data/clean/eda_stats.json.

Every number quoted in the slides and the report comes from eda_stats.json (or cleaning_log.json), never typed by hand.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Arc, Rectangle

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
FIG = ROOT / "figures" / "eda"
FIG.mkdir(parents=True, exist_ok=True)
INK, MUTED, GRID = "#1f2a37", "#5f6b7a", "#e3e6ea"
LEAGUE_COLORS = {"Premier League": "#0072B2", "La Liga": "#D55E00", "Serie A": "#009E73", "Ligue 1": "#CC79A7"}
LEAGUES = list(LEAGUE_COLORS)
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": "#9aa5b1", "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.titleweight": "bold", "axes.titlesize": 12,
                     "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "figure.dpi": 150})

S = pd.read_csv(CLEAN / "shots.csv")
M = pd.read_csv(CLEAN / "matches.csv")
TM = pd.read_csv(CLEAN / "team_matches.csv")
GS = pd.read_csv(CLEAN / "game_states.csv")
PL = pd.read_csv(CLEAN / "players.csv")
LOG = json.loads((CLEAN / "cleaning_log.json").read_text())
st = {}


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def pitch(ax):
    kw = dict(color="#9aa5b1", lw=1.2, zorder=3)
    ax.plot([0, 80], [120, 120], **kw)
    ax.plot([18, 18, 62, 62], [120, 102, 102, 120], **kw)
    ax.plot([30, 30, 50, 50], [120, 114, 114, 120], **kw)
    ax.add_patch(Arc((40, 108), 20, 20, theta1=217, theta2=323, ec="#9aa5b1", lw=1.2, zorder=3))
    ax.set_xlim(0, 80)
    ax.set_ylim(60, 122)
    ax.set_aspect("equal")
    ax.axis("off")


# ---------------------------------------------------------------- headline numbers
team_season = TM.groupby(["league", "team"]).agg(points=("points", "sum"), xpts=("xpts", "sum"), gf=("goals_for", "sum"),
                                                 ga=("goals_against", "sum"), xgf=("xg_for", "sum"), xga=("xg_against", "sum"),
                                                 npxgf=("npxg_for", "sum"), poss=("possession_pct", "mean"),
                                                 opp60=("opp_passes_own_60", "sum"), dah=("def_actions_high", "sum"),
                                                 height=("def_action_height_m", "mean"), plen=("avg_pass_length_m", "mean"),
                                                 elo0=("elo", "first"), mp=("match_id", "size"),
                                                 setpiece=("setpiece_xg", "sum"), counter=("counter_xg", "sum")).reset_index()
team_season["ppda"] = team_season.opp60 / team_season.dah
team_season["pts_minus_xpts"] = team_season.points - team_season.xpts
team_season["rank"] = team_season.groupby("league").points.rank(ascending=False, method="first")
team_season["xrank"] = team_season.groupby("league").xpts.rank(ascending=False, method="first")
team_season.to_csv(CLEAN / "team_season_eda.csv", index=False)

st["n_shots"] = int(len(S))
st["n_matches"] = int(len(M))
st["n_teams"] = int(TM.team.nunique())
st["n_players"] = int(PL.player_id.nunique())
st["n_players_with_shot"] = int(S.player_id.nunique())
st["n_goals_shots"] = int(S.is_goal.sum())
st["n_goals_total"] = int(M.home_goals.sum() + M.away_goals.sum())
st["n_own_goals"] = st["n_goals_total"] - st["n_goals_shots"]
st["total_xg"] = round(float(S.xg.sum()), 1)
st["conversion"] = round(float(S.is_goal.mean()), 4)
st["mean_xg"] = round(float(S.xg.mean()), 4)
st["median_xg"] = round(float(S.xg.median()), 4)
st["share_shots_xg_below_005"] = round(float((S.xg < 0.05).mean()), 3)
st["share_goals_from_xg_above_03"] = round(float(S[S.is_goal == 1].xg.ge(0.3).mean()), 3)
st["shots_per_match"] = round(len(S) / len(M), 2)
st["goals_per_match_by_league"] = (M.groupby("league").apply(lambda d: (d.home_goals + d.away_goals).mean())).round(2).to_dict()
st["xg_per_match_by_league"] = (M.groupby("league").apply(lambda d: (d.home_xg + d.away_xg).mean())).round(2).to_dict()
st["shots_per_match_by_league"] = (S.groupby("league").size() / M.groupby("league").size()).round(1).to_dict()
st["conversion_by_league"] = S.groupby("league").is_goal.mean().round(4).to_dict()
st["xg_per_shot_by_league"] = S.groupby("league").xg.mean().round(4).to_dict()
st["header_share_by_league"] = S.groupby("league").foot_or_head.apply(lambda s: (s == "Header").mean()).round(3).to_dict()
st["inside_box_share_by_league"] = S.groupby("league").inside_box.mean().round(3).to_dict()
st["home_win_share"] = round(float((M.result == "Home win").mean()), 3)
st["draw_share"] = round(float((M.result == "Draw").mean()), 3)
st["away_win_share"] = round(float((M.result == "Away win").mean()), 3)
st["home_xg_per_match"] = round(float(M.home_xg.mean()), 3)
st["away_xg_per_match"] = round(float(M.away_xg.mean()), 3)
st["home_points_per_match"] = round(float(M.home_points.mean()), 3)
st["away_points_per_match"] = round(float(M.away_points.mean()), 3)

# calibration (is the xG model trustworthy on this data?)
cal = S.groupby("xg_band").agg(n=("xg", "size"), xg=("xg", "mean"), rate=("is_goal", "mean")).reset_index()
st["calibration"] = cal.round(4).to_dict("records")
st["brier_xg"] = round(float(((S.xg - S.is_goal) ** 2).mean()), 4)
st["brier_constant"] = round(float(((S.is_goal.mean() - S.is_goal) ** 2).mean()), 4)

# zones, body parts, assists
for col in ("zone", "body_part", "assist_type", "play_pattern", "shot_type", "game_state", "position_group"):
    g = S.groupby(col).agg(shots=("xg", "size"), goals=("is_goal", "sum"), xg=("xg", "sum"), conv=("is_goal", "mean"))
    g["share_shots"] = g.shots / g.shots.sum()
    g["share_goals"] = g.goals / g.goals.sum()
    st[f"by_{col}"] = g.round(4).reset_index().to_dict("records")

# finishing over/under-performance
st["teams_pts_minus_xpts_top"] = team_season.sort_values("pts_minus_xpts", ascending=False).head(6)[["team", "league", "points", "xpts", "pts_minus_xpts", "rank", "xrank"]].round(1).to_dict("records")
st["teams_pts_minus_xpts_bottom"] = team_season.sort_values("pts_minus_xpts").head(6)[["team", "league", "points", "xpts", "pts_minus_xpts", "rank", "xrank"]].round(1).to_dict("records")
st["corr_points_xpts_team"] = round(float(team_season[["points", "xpts"]].corr().iloc[0, 1]), 3)
st["corr_points_goal_diff"] = round(float(team_season.points.corr(team_season.gf - team_season.ga)), 3)
st["corr_points_xg_diff"] = round(float(team_season.points.corr(team_season.xgf - team_season.xga)), 3)
st["corr_points_elo_preseason"] = round(float(team_season.points.corr(team_season.elo0)), 3)
st["mae_pts_vs_xpts"] = round(float(team_season.pts_minus_xpts.abs().mean()), 2)
st["champions"] = team_season.sort_values("points", ascending=False).groupby("league").head(1)[["league", "team", "points", "xpts", "xrank"]].round(1).to_dict("records")
pl = PL[PL.np_shots >= 30].copy()
st["players_30_np_shots"] = int(len(pl))
st["players_sig_over"] = int((pl.finishing_z > 1.96).sum())
st["players_sig_under"] = int((pl.finishing_z < -1.96).sum())
st["top_finishers"] = pl.sort_values("np_goals_minus_npxg", ascending=False).head(8)[["player", "team", "np_shots", "np_goals", "npxg", "np_goals_minus_npxg", "finishing_z"]].round(2).to_dict("records")
st["worst_finishers"] = pl.sort_values("np_goals_minus_npxg").head(5)[["player", "team", "np_shots", "np_goals", "npxg", "np_goals_minus_npxg", "finishing_z"]].round(2).to_dict("records")
st["top_xa"] = PL.sort_values("xa", ascending=False).head(6)[["player", "team", "xa", "assists", "key_passes"]].round(2).to_dict("records")

# xG result agreement & market
M["xg_winner_side"] = np.where(M.home_xg > M.away_xg, "Home", "Away")
M["margin_abs"] = (M.home_xg - M.away_xg).abs()
dec = M[M.result != "Draw"]
st["xg_winner_wins_share_decisive"] = round(float(((dec.home_xg > dec.away_xg) == (dec.result == "Home win")).mean()), 3)
better = np.where(M.home_xg > M.away_xg, M.result == "Home win", M.result == "Away win")
st["xg_better_side_wins"] = round(float(better.mean()), 3)
st["xg_better_side_draws"] = round(float((M.result == "Draw").mean()), 3)
st["xg_better_side_loses"] = round(float(1 - better.mean() - (M.result == "Draw").mean()), 3)
for lo, hi in ((0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 9)):
    sub = M[(M.margin_abs >= lo) & (M.margin_abs < hi)]
    b = np.where(sub.home_xg > sub.away_xg, sub.result == "Home win", sub.result == "Away win")
    st[f"better_xg_wins_margin_{lo}_{hi}"] = {"n": int(len(sub)), "win": round(float(b.mean()), 3)}
M["mkt_fav_home"] = M.mkt_p_home > M.mkt_p_away
st["market_favourite_wins"] = round(float(np.where(M.mkt_fav_home, M.result == "Home win", M.result == "Away win").mean()), 3)
st["brier_market_home"] = round(float(((M.mkt_p_home - (M.result == "Home win")) ** 2).mean()), 4)
st["brier_xg_home"] = round(float(((M.xg_p_home - (M.result == "Home win")) ** 2).mean()), 4)
st["corr_market_vs_xg_home"] = round(float(M.mkt_p_home.corr(M.xg_p_home)), 3)
st["corr_elo_diff_xg_diff"] = round(float(M.elo_diff.corr(M.home_xg - M.away_xg)), 3)
st["pinnacle_mean_overround"] = round(float(M.pin_overround.mean()), 4)

# game state
gs = GS.groupby("game_state").agg(minutes=("minutes", "sum"), shots=("shots", "sum"), xg=("xg", "sum"), goals=("goals", "sum"))
gs["shots_per90"] = gs.shots / gs.minutes * 90
gs["xg_per90"] = gs.xg / gs.minutes * 90
gs["xg_per_shot"] = gs.xg / gs.shots
st["game_state"] = gs.round(3).reset_index().to_dict("records")
st["minutes_share_by_state"] = (gs.minutes / gs.minutes.sum()).round(3).to_dict()
# time
mt = S.groupby("minute_bin").agg(shots=("xg", "size"), goals=("is_goal", "sum"), xg=("xg", "sum")).reset_index()
st["by_minute5"] = mt.to_dict("records")
st["share_goals_after_75"] = round(float((S[S.is_goal == 1].minute >= 75).mean()), 3)
# style
st["ppda_by_league"] = team_season.groupby("league").apply(lambda d: d.opp60.sum() / d.dah.sum()).round(2).to_dict()
st["possession_corr_xg_for"] = round(float(team_season.poss.corr(team_season.xgf / team_season.mp)), 3)
st["ppda_corr_xg_against"] = round(float(team_season.ppda.corr(team_season.xga / team_season.mp)), 3)
st["setpiece_xg_share"] = round(float(team_season.setpiece.sum() / team_season.xgf.sum()), 3)
st["counter_xg_share"] = round(float(team_season.counter.sum() / team_season.xgf.sum()), 3)
st["most_pressing_team"] = team_season.sort_values("ppda").iloc[0][["team", "league", "ppda"]].to_dict()
st["least_pressing_team"] = team_season.sort_values("ppda").iloc[-1][["team", "league", "ppda"]].to_dict()

# missingness (for the complexity slide)
miss_s = S.isna().mean()
miss_m = M.isna().mean()
st["missing_shots"] = miss_s[miss_s > 0].round(4).to_dict()
st["missing_matches"] = miss_m[miss_m > 0].round(4).to_dict()
(CLEAN / "eda_stats.json").write_text(json.dumps(st, indent=1, default=str))

# ================================================================== figures
# F1 shot density + conversion on the pitch
fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
for ax, (title, val) in zip(axes, (("Where shots are taken (count)", "n"), ("Conversion rate (cells with 20+ shots)", "rate"))):
    bx, by = np.arange(0, 84, 4), np.arange(60, 124, 4)
    H, _, _ = np.histogram2d(S.y, S.x, bins=[bx, by])
    G, _, _ = np.histogram2d(S.y, S.x, bins=[bx, by], weights=S.is_goal)
    Z = H if val == "n" else np.where(H >= 20, G / np.maximum(H, 1), np.nan)
    im = ax.pcolormesh(bx, by, Z.T, cmap="Blues" if val == "n" else "OrRd", shading="flat", zorder=1)
    pitch(ax)
    ax.set_title(title, fontsize=11)
    fig.colorbar(im, ax=ax, shrink=0.7, format="%.0f" if val == "n" else "%.0%" if False else None)
save(fig, "F1_shot_density_conversion")

# F2 xG distribution and calibration
fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
axes[0].hist(S.xg, bins=50, color="#4a5a6a")
axes[0].set_yscale("log")
axes[0].set_xlabel("xG of the shot")
axes[0].set_ylabel("Shots (log scale)")
axes[0].set_title("Most shots are poor chances (right-skewed)")
axes[0].axvline(S.xg.median(), color="#b3262d", ls="--", lw=1)
axes[0].text(S.xg.median() + 0.02, axes[0].get_ylim()[1] * 0.4, f"median {S.xg.median():.3f}", color="#b3262d")
axes[1].plot([0, 1], [0, 1], color="#9aa5b1", ls="--", lw=1)
axes[1].scatter(cal.xg, cal.rate, s=np.sqrt(cal.n) * 3, color="#0072B2", zorder=3)
axes[1].set_xlabel("Mean predicted xG in band")
axes[1].set_ylabel("Actual goal rate")
axes[1].set_title(f"xG is well calibrated (Brier {st['brier_xg']:.3f} vs {st['brier_constant']:.3f})")
save(fig, "F2_xg_distribution_calibration")

# F3 goals vs xG per match by league
fig, ax = plt.subplots(figsize=(6.5, 3.6))
idx = np.arange(len(LEAGUES))
g = [st["goals_per_match_by_league"][l] for l in LEAGUES]
x = [st["xg_per_match_by_league"][l] for l in LEAGUES]
ax.bar(idx - 0.2, g, 0.4, color=[LEAGUE_COLORS[l] for l in LEAGUES], label="Goals per match")
ax.bar(idx + 0.2, x, 0.4, color=[LEAGUE_COLORS[l] for l in LEAGUES], alpha=0.45, label="xG per match")
ax.set_xticks(idx, LEAGUES)
ax.set_ylim(2.0, max(g + x) + 0.2)
ax.set_title("Goals (solid) vs expected goals (light) per match")
for i, (a, b) in enumerate(zip(g, x)):
    ax.text(i - 0.2, a + 0.02, f"{a:.2f}", ha="center", fontsize=8)
    ax.text(i + 0.2, b + 0.02, f"{b:.2f}", ha="center", fontsize=8)
save(fig, "F3_goals_xg_by_league")

# F4 timing
fig, ax = plt.subplots(figsize=(10, 3.4))
xs = np.arange(len(mt))
ax.bar(xs, mt.shots, width=0.8, color=["#d1495b" if "+" in b else "#9aa5b1" for b in mt.minute_bin], label="shots")
ax2 = ax.twinx()
ax2.plot(xs, mt.goals, color="#1f2a37", marker="o", lw=1.5, label="goals")
ax.set_xticks(xs, mt.minute_bin, rotation=60, fontsize=8)
ax.set_xlabel("Match minute (5-minute bins; red = stoppage-time bins, which hold every added minute)")
ax.set_ylabel("Shots")
ax2.set_ylabel("Goals (line)", color=INK)
ax2.grid(False)
ax.set_title("More shots and goals after half-time; the late 80-84 window peaks (red = stoppage-time bins)")
save(fig, "F4_timing")

# F5 points vs expected points
fig, ax = plt.subplots(figsize=(7, 5.2))
for l in LEAGUES:
    d = team_season[team_season.league == l]
    ax.scatter(d.xpts, d.points, color=LEAGUE_COLORS[l], label=l, s=30, alpha=0.85)
lim = [team_season[["xpts", "points"]].min().min() - 3, team_season[["xpts", "points"]].max().max() + 3]
ax.plot(lim, lim, color="#9aa5b1", ls="--", lw=1)
for k, r in enumerate(team_season.reindex(team_season.pts_minus_xpts.abs().sort_values(ascending=False).index).head(5).itertuples()):
    off = (6, -12) if r.pts_minus_xpts < 0 else ((-95, 6) if k % 2 else (6, -12))
    ax.annotate(f"{r.team} ({r.pts_minus_xpts:+.0f})", (r.xpts, r.points), xytext=off,
                textcoords="offset points", fontsize=8, color=INK)
ax.set_xlabel("Expected points (from shot xG)")
ax.set_ylabel("Actual points")
ax.set_title(f"Points vs expected points, r = {st['corr_points_xpts_team']:.2f}")
ax.legend(frameon=False, fontsize=8)
save(fig, "F5_points_vs_xpts")

# F6 correlation matrix of team-season attributes
cm = team_season.assign(**{"xG for /match": team_season.xgf / team_season.mp, "xG against /match": team_season.xga / team_season.mp,
                           "points /match": team_season.points / team_season.mp, "possession": team_season.poss,
                           "PPDA": team_season.ppda, "def. height (m)": team_season.height, "pass length (m)": team_season.plen,
                           "pre-season Elo": team_season.elo0})[["points /match", "xG for /match", "xG against /match", "possession",
                                                                  "PPDA", "def. height (m)", "pass length (m)", "pre-season Elo"]].corr()
st_corr = cm.round(3).to_dict()
fig, ax = plt.subplots(figsize=(7, 5.6))
im = ax.imshow(cm.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(cm)), cm.columns, rotation=40, ha="right")
ax.set_yticks(range(len(cm)), cm.columns)
ax.grid(False)
for i in range(len(cm)):
    for j in range(len(cm)):
        ax.text(j, i, f"{cm.values[i, j]:.2f}", ha="center", va="center", fontsize=8, color="white" if abs(cm.values[i, j]) > 0.6 else INK)
fig.colorbar(im, shrink=0.8)
ax.set_title("Team-season relationships (80 teams, Pearson r)")
save(fig, "F6_correlation_matrix")

# F7 outliers: PPDA per team-match and shot distance
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
axes[0].boxplot([TM[TM.league == l].ppda for l in LEAGUES], tick_labels=LEAGUES, flierprops=dict(markersize=3, alpha=0.5))
axes[0].set_yscale("log")
axes[0].set_ylabel("PPDA in one match (log)")
axes[0].set_title("Single-match PPDA has extreme outliers")
axes[1].boxplot([S[S.league == l].distance_m for l in LEAGUES], tick_labels=LEAGUES, flierprops=dict(markersize=2, alpha=0.4))
axes[1].set_ylabel("Shot distance to goal centre (m)")
axes[1].set_title("Long-range shots: real, kept, flagged")
save(fig, "F7_outliers")

# F8 missing values
miss = pd.concat([S.isna().mean().rename("shots.csv"), M.isna().mean().rename("matches.csv")], axis=1).fillna(0)
miss = miss[(miss > 0).any(axis=1)].sort_values("shots.csv")
fig, ax = plt.subplots(figsize=(7, max(2.5, 0.28 * len(miss))))
ax.barh(miss.index, miss["shots.csv"], color="#0072B2", label="shots.csv")
ax.barh(miss.index, miss["matches.csv"], left=miss["shots.csv"], color="#E69F00", label="matches.csv")
ax.set_xlabel("Share of rows missing")
ax.set_title("Where values are missing (after cleaning)")
ax.legend(frameon=False)
save(fig, "F8_missing_values")

# F9 game state
fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
order = ["Trailing", "Level", "Leading"]
colors = ["#b3262d", "#9aa5b1", "#0072B2"]
axes[0].bar(order, gs.loc[order].shots_per90, color=colors)
axes[0].set_title("Shots per 90 minutes by game state")
axes[1].bar(order, gs.loc[order].xg_per_shot, color=colors)
axes[1].set_title("xG per shot by game state")
save(fig, "F9_game_state")

# F10 market vs xG win probabilities
fig, ax = plt.subplots(figsize=(6, 4.6))
colr = M.result.map({"Home win": "#0072B2", "Draw": "#9aa5b1", "Away win": "#D55E00"})
ax.scatter(M.mkt_p_home, M.xg_p_home, c=colr, s=8, alpha=0.6)
ax.plot([0, 1], [0, 1], color="#9aa5b1", ls="--", lw=1)
ax.set_xlabel("Pre-match market P(home win) (Pinnacle closing, margin removed)")
ax.set_ylabel("Post-match xG P(home win)")
ax.set_title(f"Market vs chance quality, r = {st['corr_market_vs_xg_home']:.2f}")
save(fig, "F10_market_vs_xg")

(CLEAN / "eda_corr.json").write_text(json.dumps(st_corr, indent=1))
print(json.dumps({k: st[k] for k in ("n_shots", "n_matches", "n_teams", "corr_points_xpts_team", "xg_better_side_wins",
                                     "market_favourite_wins", "brier_xg", "players_sig_over", "players_sig_under")}, indent=1))
