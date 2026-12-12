"""
Assignment 2 (Exploratory Data Analysis) workbook, built in Tableau from the integrated project tables.

  deliverables/Assignment2_EDA_BeyondTheScoreline.twbx   five EDA dashboards, 18 views:
     1 Distributions     E1 summary statistics, E2 xG histogram, E3 shot-distance histogram, E4 goals-per-match histogram
     2 Relationships     R1 correlation matrix, R2 points vs xG difference, R3 distance vs conversion / xG, R4 possession vs pressing
     3 Categories        C1 goals vs xG by league, C2 conversion by assist x body part, C3 shot outcomes by league, C4 home vs away
     4 Time              T1 goals by minute, T2 goals per match by month, T3 the four champions' points race
     5 Geography         G1 stadium map, G2 where shots are taken, G3 where goals are scored
  data/clean/eda2_stats.json                              every number quoted in the Assignment 2 report

The datasources, parameters, palettes and helpers are shared with 03_build_workbook.py (its set-up section is executed here),
so the EDA uses exactly the same cleaned, joined tables and colour system as the dashboards.
Usage: python pipeline/06_eda_workbook.py ["Dashboard name to open on" ["output name"]]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = (HERE / "03_build_workbook.py").read_text(encoding="utf-8")
_argv = sys.argv[:]
sys.argv = [sys.argv[0]]                       # let 03's set-up section see no arguments
setup = SRC[:SRC.index("# D1 WHERE GOALS COME FROM")].rsplit("\n", 2)[0]
helpers = SRC[SRC.index("W, H = 1600, 860"):SRC.index("dashboards = []")]
exec(compile(setup + "\n" + helpers, str(HERE / "03_build_workbook.py"), "exec"))
sys.argv = _argv
sheets.clear()  # noqa: F821  (defined by the executed set-up)

ACTIVE = sys.argv[1] if len(sys.argv) > 1 else "1 Distributions"
OUTNAME = sys.argv[2] if len(sys.argv) > 2 else "Assignment2_EDA_BeyondTheScoreline"

# ============================================================================ extra EDA tables (reshaping + season totals only)
TMx = pd.read_csv(CLEAN / "team_matches.csv")
MT = pd.read_csv(CLEAN / "matches.csv")
SH = pd.read_csv(CLEAN / "shots.csv", low_memory=False)
NP = SH[SH.is_penalty == 0]

g = TMx.groupby(["league", "team"])
TS = pd.DataFrame({
    "Points": g.points.sum(),
    "Expected points": g.xpts.sum(),
    "Goal difference": g.goals_for.sum() - g.goals_against.sum(),
    "xG for per match": g.xg_for.mean(),
    "xG against per match": g.xg_against.mean(),
    "xG difference per match": (g.xg_for.sum() - g.xg_against.sum()) / g.size(),
    "Possession": g.passes.sum() / (g.passes.sum() + g.opp_passes.sum()),
    "PPDA": g.opp_passes_own_60.sum() / g.def_actions_high.sum(),
    "Field tilt": g.field_tilt.mean(),
    "Pass length (m)": g.avg_pass_length_m.mean(),
    "Crosses per match": g.crosses.mean(),
    "Pre-season Elo": TMx.sort_values("match_date").groupby(["league", "team"]).elo.first(),
}).reset_index()
TS.to_csv(TAB / "team_season.csv", index=False)

CORR_ATTRS = ["Points", "xG difference per match", "xG for per match", "xG against per match", "Possession", "Field tilt",
              "PPDA", "Pass length (m)", "Crosses per match", "Pre-season Elo"]
pairs = []
for i, a in enumerate(CORR_ATTRS):
    for j, b in enumerate(CORR_ATTRS):
        pairs.append(pd.DataFrame({"league": TS.league, "team": TS.team, "Attribute A": a, "Attribute B": b,
                                   "Order A": i, "Order B": j, "Value A": TS[a], "Value B": TS[b]}))
pd.concat(pairs).to_csv(TAB / "corr_pairs.csv", index=False)

LONG_SPEC = [  # (level, attribute label, source frame, column)
    ("Shot", "xG per shot", NP, "xg"),
    ("Shot", "Shot distance (m)", NP, "distance_m"),
    ("Shot", "Shot angle (deg)", NP, "angle_deg"),
    ("Shot", "Defenders in cone", NP, "defenders_in_cone"),
    ("Team-match", "Goals scored", TMx, "goals_for"),
    ("Team-match", "xG created", TMx, "xg_for"),
    ("Team-match", "Shots taken", TMx, "shots"),
    ("Team-match", "Possession share", TMx, "possession_pct"),
    ("Team-match", "PPDA", TMx, "ppda"),
    ("Team-match", "Avg pass length (m)", TMx, "avg_pass_length_m"),
    ("Match", "Total goals", MT.assign(tg=MT.home_goals + MT.away_goals), "tg"),
    ("Match", "Market P(home win)", MT, "mkt_p_home"),
]
long = pd.concat([pd.DataFrame({"Level": lvl, "Attribute": att, "Order": k, "league": fr.league.values, "value": fr[c].values})
                  for k, (lvl, att, fr, c) in enumerate(LONG_SPEC)])
long = long[np.isfinite(long.value)]
long.to_csv(TAB / "eda_long.csv", index=False)

# ============================================================================ numbers for the report (same definitions as the views)
def r2(x, d=3):
    return round(float(x), d)


summ = {att: {"n": int(v.size), "mean": r2(v.mean()), "median": r2(v.median()), "sd": r2(v.std()), "min": r2(v.min()),
              "q1": r2(v.quantile(.25)), "q3": r2(v.quantile(.75)), "max": r2(v.max()), "skew": r2(v.skew())}
        for att, v in long.groupby("Attribute").value}
corr = TS[CORR_ATTRS].corr()
tg = MT.home_goals + MT.away_goals
dist_bins = pd.cut(NP.distance_m, [0, 6, 12, 18, 24, 30, 200], right=False)
db = NP.groupby(dist_bins, observed=True).agg(shots=("xg", "size"), conv=("is_goal", "mean"), xg=("xg", "mean"))
TS["res"] = TS.Points - np.polyval(np.polyfit(TS["xG difference per match"], TS.Points, 1), TS["xG difference per match"])
lg = MT.groupby("league")
conv_ab = NP.assign(bg=np.where(NP.body_part == "Head", "Header", "Foot / other")).groupby(["assist_type", "bg"]).is_goal.agg(["mean", "size"])
out_mix = NP.groupby("league").outcome_group.value_counts(normalize=True).unstack()
home = TMx[TMx.venue == "Home"].groupby("league").points.mean()
away = TMx[TMx.venue == "Away"].groupby("league").points.mean()
NP2 = NP.assign(bin=pd.cut(NP.minute, list(range(0, 91, 15)) + [200], right=False))
tm_month = TMx.assign(m=pd.to_datetime(TMx.match_date).dt.to_period("M")).groupby("m").goals_for.mean() * 2
champs = {"Premier League": "Leicester City", "La Liga": "Barcelona", "Serie A": "Juventus", "Ligue 1": "Paris Saint-Germain"}
race = {t: TMx[TMx.team == t].sort_values("match_no")[["match_no", "cum_points"]].values.tolist() for t in champs.values()}
pl_race = TMx[TMx.league == "Premier League"].pivot_table(index="match_no", columns="team", values="cum_points")
lei_lead_mw = int(pl_race.index[(pl_race["Leicester City"] >= pl_race.max(axis=1)).values][0]) if (pl_race["Leicester City"] >= pl_race.max(axis=1)).any() else None
hs = TMx[TMx.venue == "Home"].groupby(["league", "team"]).agg(gpm=("goals_for", "mean"), ppm=("points", "mean")).reset_index()
box = NP[(NP.x >= 102) & (NP.y >= 18) & (NP.y <= 62)]
six = NP[(NP.x >= 114) & (NP.y >= 30) & (NP.y <= 50)]
E = {
    "summary": summ,
    "xg_share_below_005": r2((NP.xg < 0.05).mean()), "xg_share_above_03": r2((NP.xg >= 0.3).mean()),
    "total_goals_mode": int(tg.mode()[0]), "total_goals_mean": r2(tg.mean()), "total_goals_var": r2(tg.var()),
    "share_matches_0_goals": r2((tg == 0).mean()), "share_matches_5plus": r2((tg >= 5).mean()), "max_goals_match": MT.loc[tg.idxmax(), "match_label"],
    "max_goals": int(tg.max()),
    "corr": {a: {b: r2(corr.loc[a, b]) for b in CORR_ATTRS} for a in CORR_ATTRS},
    "dist_bins": {str(k): {"shots": int(v.shots), "conv": r2(v.conv), "xg": r2(v.xg)} for k, v in db.iterrows()},
    "points_xgd_fit_resid": {r.team: r2(r.res, 1) for r in TS.sort_values("res").itertuples() if abs(r.res) >= 9},
    "gpm_by_league": {k: r2(v, 2) for k, v in (lg.apply(lambda d: (d.home_goals + d.away_goals).mean())).items()},
    "xgpm_by_league": {k: r2(v, 2) for k, v in (lg.apply(lambda d: (d.home_xg + d.away_xg).mean())).items()},
    "conv_assist_body": {f"{a} | {b}": {"conv": r2(v["mean"]), "n": int(v["size"])} for (a, b), v in conv_ab.iterrows()},
    "outcome_mix": {lg_: {k: r2(v) for k, v in row.items()} for lg_, row in out_mix.iterrows()},
    "home_ppm": {k: r2(v, 2) for k, v in home.items()}, "away_ppm": {k: r2(v, 2) for k, v in away.items()},
    "goals_by_15": {str(k): int(v) for k, v in NP2.groupby("bin", observed=True).is_goal.sum().items()},
    "goals_pm_by_month": {str(k): r2(v, 2) for k, v in tm_month.items()},
    "champ_final": {t: int(TMx[TMx.team == t].points.sum()) for t in champs.values()},
    "champ_mw19": {t: int(TMx[(TMx.team == t) & (TMx.match_no == 19)].cum_points.iloc[0]) for t in champs.values()},
    "lei_first_top_match": lei_lead_mw,
    "home_gpm_top": hs.sort_values("gpm", ascending=False).head(3)[["team", "gpm"]].round(2).values.tolist(),
    "home_gpm_bottom": hs.sort_values("gpm").head(3)[["team", "gpm"]].round(2).values.tolist(),
    "share_shots_in_box": r2(len(box) / len(NP)), "share_goals_in_box": r2(box.is_goal.sum() / NP.is_goal.sum()),
    "share_shots_six": r2(len(six) / len(NP)), "share_goals_six": r2(six.is_goal.sum() / NP.is_goal.sum()),
    "n_shots_np": int(len(NP)), "n_goals_np": int(NP.is_goal.sum()), "n_matches": int(len(MT)), "n_team_matches": int(len(TMx)),
    "n_clubs": int(len(TS)), "n_stadiums": int(MT.stadium.nunique()),
}
(CLEAN / "eda2_stats.json").write_text(json.dumps(E, indent=1, ensure_ascii=False), encoding="utf-8")

# ============================================================================ datasources for the new tables
el = DataSource("federated.edalong", "EDA long table: one row per (unit, attribute) for shots, team-matches and matches", "eda_long.csv",
                read_cols("eda_long.csv"))
dimify(el, ["Order"])
EL = lambda c, d="none", t="nk": F(el.name, c, d, t)  # noqa: E731
el.add(Col("League Filter", "boolean", in_csv=False, formula=LG),
       Col("N", "integer", "measure", "quantitative", in_csv=False, fmt="*#,##0", caption="1 N", formula="COUNT([value])"),
       Col("Mean", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.00", caption="2 Mean", formula="AVG([value])"),
       Col("Median", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.00", caption="6 Median", formula="MEDIAN([value])"),
       Col("SD", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.00", caption="3 SD", formula="STDEV([value])"),
       Col("Min", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.00", caption="4 Min", formula="MIN([value])"),
       Col("Q1", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.00", caption="5 Q1", formula="PERCENTILE([value], 0.25)"),
       Col("Q3", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.00", caption="7 Q3", formula="PERCENTILE([value], 0.75)"),
       Col("Max", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.00", caption="8 Max", formula="MAX([value])"))

tsd = DataSource("federated.teamseason", "Team-season table: 80 clubs, season totals of the team-match table", "team_season.csv",
                 read_cols("team_season.csv"))
TSF = lambda c, d="none", t="nk": F(tsd.name, c, d, t)  # noqa: E731
tsd.add(Col("League Filter", "boolean", in_csv=False, formula=LG))
tsd.palettes = [(TSF("league").inst, LEAGUE_COLORS)]

cp = DataSource("federated.corrpairs", "Correlation pairs: every pair of team-season attributes for every club", "corr_pairs.csv",
                read_cols("corr_pairs.csv"))
dimify(cp, ["Order A", "Order B"])
CPF = lambda c, d="none", t="nk": F(cp.name, c, d, t)  # noqa: E731
cp.add(Col("League Filter", "boolean", in_csv=False, formula=LG),
       Col("Pearson r", "real", "measure", "quantitative", in_csv=False, fmt="*+0.00;-0.00", caption="Pearson r",
           formula="CORR([Value A], [Value B])"))
twb_builder.CUSTOM_PALETTES["Correlation"] = ("ordered-diverging", [RED, "#e7a59c", "#f7f7f5", "#9ec3e0", BLUE])

# extra calcs on the shared datasources
sh_ds.add(Col("xG Bin", "real", "dimension", "quantitative", in_csv=False, caption="xG of the shot (0.02 bins)",
              formula="FLOOR([xg] / 0.02) * 0.02 + 0.01"),
          Col("Distance Bin", "real", "dimension", "quantitative", in_csv=False, caption="Shot distance (2 m bins)",
              formula="MIN(40, FLOOR([distance_m] / 2) * 2 + 1)"),
          Col("Body Simple", "string", in_csv=False, caption="Body part", formula='IF [body_part] = "Head" THEN "Header" ELSE "Foot / other" END'),
          Col("Outcome Share", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Share of the league's shots",
              formula="COUNT([shot_id]) / MIN({FIXED [league]: COUNT([shot_id])})"))
mt.add(Col("Total Goals", "integer", "dimension", "ordinal", in_csv=False, caption="Goals in the match", formula="[home_goals] + [away_goals]"),
       Col("Goals per Match M", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="Goals per match",
           formula="SUM([home_goals] + [away_goals]) / COUNT([match_id])"),
       Col("xG per Match M", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="xG per match",
           formula="SUM([home_xg] + [away_xg]) / COUNT([match_id])"),
       Col("Match Count", "integer", "measure", "quantitative", in_csv=False, fmt="*#,##0", caption="Matches", formula="COUNT([match_id])"))
tm.add(Col("Home Goals per Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="Goals per home match",
           formula='SUM(IF [venue] = "Home" THEN [goals_for] END) / SUM(IF [venue] = "Home" THEN 1 END)'),
       Col("Champion", "boolean", in_csv=False, caption="League champion",
           formula='[team] = "Leicester City" OR [team] = "Barcelona" OR [team] = "Juventus" OR [team] = "Paris Saint-Germain"'))
CHAMP_COLORS = {"Leicester City": LEAGUE_COLORS["Premier League"], "Barcelona": LEAGUE_COLORS["La Liga"],
                "Juventus": LEAGUE_COLORS["Serie A"], "Paris Saint-Germain": LEAGUE_COLORS["Ligue 1"]}
tm.palettes = tm.palettes + [(T("team").inst, CHAMP_COLORS)]

GF = X("Global Filter")
SHOTS, GOALS, XG = X("Shots", "usr", "qk"), X("Goals", "usr", "qk"), X("xG", "usr", "qk")
CONV, XPS = X("Conversion", "usr", "qk"), X("xG per Shot", "usr", "qk")
sh_ds.palettes = sh_ds.palettes + [("[:Measure Names]", {CONV.full: INK, XPS.full: EXPECTED, GOALS.full: INK, XG.full: EXPECTED}),
                                   (X("outcome_group").inst, SHOT_OUT_COLORS)]
mt.palettes = mt.palettes + [("[:Measure Names]", {MF("Goals per Match M", "usr", "qk").full: INK, MF("xG per Match M", "usr", "qk").full: EXPECTED})]
HPPG, APPG = T("Home PPG", "usr", "qk"), T("Away PPG", "usr", "qk")
tm.palettes = tm.palettes + [("[:Measure Names]", {HPPG.full: BLUE, APPG.full: RED})]

# ============================================================================ 1 DISTRIBUTIONS
STATS = [EL(c, "usr", "qk") for c in ["N", "Mean", "Median", "SD", "Min", "Q1", "Q3", "Max"]]
add(Sheet("E1 Summary Statistics", el, rows=f"({EL('Level').full} / {EL('Attribute').full})", cols=f"[{el.name}].[:Measure Names]",
          title="E1  Summary statistics of the main quantitative attributes",
          subtitle="Computed by Tableau on the integrated tables (shot, team-match and match level). Non-penalty shots only.",
          bool_filters=[EL("League Filter")], measure_values=STATS,
          sorts=[(EL("Level"), EL("Order", "min", "qk"), "ASC", "rows"), (EL("Attribute"), EL("Order", "min", "qk"), "ASC", "rows")],
          header_widths=[(EL("Level").full, 92), (EL("Attribute").full, 150)],
          styles='<style-rule element="cell"><format attr="font-size" value="8" /></style-rule>',
          panes=[Pane(mark="Text", text=[f"[{el.name}].[Multiple Values]"])]))

XGB = X("xG Bin", "none", "qk")
add(Sheet("E2 xG Histogram", sh_ds, rows=SHOTS.full, cols=XGB.full,
          title="E2  How good is a typical chance? Histogram of xG per shot",
          subtitle="Each bar = shots in a 0.02-wide xG band. Strongly right-skewed: most shots are poor chances.",
          bool_filters=[GF], axis_ranges=[(XGB.full, "cols", 0, 1)], axis_titles=[(XGB.full, "cols", "xG of the shot"), (SHOTS.full, "rows", "Shots")],
          panes=[Pane(mark="Bar", mark_color=EXPECTED, mark_size=0.9, tooltip=[GOALS, CONV],
                      tooltip_runs=tip(("xG band around ", XGB), (NL + "Shots: ", SHOTS), (NL + "Goals: ", GOALS), (NL + "Conversion: ", CONV)))]))

DB = X("Distance Bin", "none", "qk")
add(Sheet("E3 Distance Histogram", sh_ds, rows=SHOTS.full, cols=DB.full,
          title="E3  How far out are shots taken? Histogram of shot distance",
          subtitle="2-metre bins, distance from the shot to the centre of the goal (shots beyond 40 m grouped at 40 m).",
          bool_filters=[GF], axis_titles=[(DB.full, "cols", "Distance to goal (m)"), (SHOTS.full, "rows", "Shots")],
          panes=[Pane(mark="Bar", mark_color=BLUE, mark_size=3.0, tooltip=[GOALS, CONV, XPS],
                      tooltip_runs=tip(("Distance around ", DB), (" m", None), (NL + "Shots: ", SHOTS), (NL + "Goals: ", GOALS),
                                       (NL + "Conversion: ", CONV), (NL + "Mean xG: ", XPS)))]))

MC = MF("Match Count", "usr", "qk")
add(Sheet("E4 Goals per Match Histogram", mt, rows=MC.full, cols=MF("Total Goals", "none", "ok").full,
          title="E4  How many goals does a match have?",
          subtitle="Matches by total goals scored; labels = number of matches.",
          bool_filters=[MF("Global Filter")], axis_titles=[(MC.full, "rows", "Matches")],
          panes=[Pane(mark="Bar", mark_color=INK, text=[MC], labels=True,
                      tooltip_runs=tip(("", MF("Total Goals", "none", "ok")), (" goals: ", MC), (" matches", None)))]))

# ============================================================================ 2 RELATIONSHIPS
PR = CPF("Pearson r", "usr", "qk")
add(Sheet("R1 Correlation Matrix", cp, rows=CPF("Attribute A").full, cols=CPF("Attribute B").full,
          title="R1  Which team attributes move together? Correlation matrix (80 clubs)",
          subtitle="Pearson r computed by Tableau (CORR) over season totals; blue = positive, red = negative.",
          bool_filters=[CPF("League Filter")], hide_field_labels=True,
          sorts=[(CPF("Attribute A"), CPF("Order A", "min", "qk"), "ASC", "rows"), (CPF("Attribute B"), CPF("Order B", "min", "qk"), "ASC", "columns")],
          palette_rules=[(PR, "Correlation", "interpolated", None, False, 0)],
          styles=(f'<style-rule element="header"><format attr="font-size" value="8" />'
                  f'<format attr="text-orientation" field="{CPF("Attribute B").full}" value="-90" />'
                  f'<format attr="height" field="{CPF("Attribute B").full}" value="96" /></style-rule>'),
          panes=[Pane(mark="Square", color=PR, text=[PR], labels=True,
                      tooltip_runs=tip(("#", CPF("Attribute A")), (" vs ", CPF("Attribute B")), (NL + "Pearson r: ", PR)))]))

XGD, PTS = TSF("xG difference per match", "sum", "qk"), TSF("Points", "sum", "qk")
add(Sheet("R2 Points vs xG Difference", tsd, rows=PTS.full, cols=XGD.full,
          title="R2  Do better chances bring more points?",
          subtitle="One dot per club: season points vs xG difference per match. Labels = clubs far from the common trend.",
          bool_filters=[TSF("League Filter")], axis_titles=[(XGD.full, "cols", "xG difference per match"), (PTS.full, "rows", "Season points")],
          panes=[Pane(mark="Circle", color=TSF("league"), lod=[TSF("team")], text=[TSF("team")], labels=True, opacity=0.85, mark_size=1.4,
                      tooltip=[TSF("Expected points", "sum", "qk")],
                      tooltip_runs=tip(("#", TSF("team")), (" (", TSF("league")), ")", (NL + "Points: ", PTS),
                                       (NL + "xG difference per match: ", XGD), (NL + "Expected points: ", TSF("Expected points", "sum", "qk"))))]))

add(Sheet("R3 Distance vs Conversion", sh_ds, rows=f"[{sh_ds.name}].[Multiple Values]", cols=DB.full,
          title="R3  How quickly do chances fade with distance?",
          subtitle="Actual conversion rate (dark) and mean xG (teal) of shots in each 2-metre distance bin.",
          bool_filters=[GF], measure_values=[CONV, XPS],
          axis_titles=[(DB.full, "cols", "Distance to goal (m)"), (f"[{sh_ds.name}].[Multiple Values]", "rows", "Goal probability")],
          panes=[Pane(mark="Line", color=f"[{sh_ds.name}].[:Measure Names]", mark_size=1.6, tooltip=[SHOTS],
                      tooltip_runs=tip(("Distance around ", DB), (" m", None), (NL + "Conversion: ", CONV), (NL + "Mean xG: ", XPS),
                                       (NL + "Shots: ", SHOTS)))]))

POSS, PPDA_ = TSF("Possession", "sum", "qk"), TSF("PPDA", "sum", "qk")
add(Sheet("R4 Possession vs Pressing", tsd, rows=PPDA_.full, cols=POSS.full,
          title="R4  Do possession teams also press?",
          subtitle="One dot per club; y axis flipped so higher = presses more (fewer opponent passes per defensive action). Size = points.",
          bool_filters=[TSF("League Filter")], reversed_axes=[(PPDA_.full, "rows")],
          axis_ranges=[(POSS.full, "cols", 0.34, 0.68), (PPDA_.full, "rows", 6, 20)],
          axis_titles=[(POSS.full, "cols", "Possession (share of passes)"), (PPDA_.full, "rows", "PPDA")],
          panes=[Pane(mark="Circle", color=TSF("league"), size=PTS, lod=[TSF("team")], opacity=0.85,
                      tooltip_runs=tip(("#", TSF("team")), (" (", TSF("league")), ")", (NL + "Possession: ", POSS), (NL + "PPDA: ", PPDA_),
                                       (NL + "Points: ", PTS)))]))
tsd.cols["Possession"].fmt = "p0%"
tsd.cols["PPDA"].fmt = "*0.0"

# ============================================================================ 3 CATEGORY COMPARISONS
GPMM, XPMM = MF("Goals per Match M", "usr", "qk"), MF("xG per Match M", "usr", "qk")
add(Sheet("C1 Goals vs xG by League", mt, rows=f"({MF('league').full} / [{mt.name}].[:Measure Names])", cols=f"[{mt.name}].[Multiple Values]",
          title="C1  Which league scores most, and is it finishing or chances?",
          subtitle="Goals per match (dark) and xG per match (teal) for each league.",
          bool_filters=[MF("Global Filter")], measure_values=[GPMM, XPMM], header_widths=[(MF("league").full, 110)],
          axis_titles=[(f"[{mt.name}].[Multiple Values]", "cols", "Per match")],
          panes=[Pane(mark="Bar", color=f"[{mt.name}].[:Measure Names]", text=[f"[{mt.name}].[Multiple Values]"], labels=True,
                      tooltip_runs=tip(("#", MF("league")), (NL + "Goals per match: ", GPMM), (NL + "xG per match: ", XPMM)))]))
sheets[-1].hide_headers = [(f"[{mt.name}].[:Measure Names]", "rows")]

add(Sheet("C2 Conversion by Assist and Body", sh_ds, rows=X("assist_type").full, cols=X("Body Simple").full,
          title="C2  Which chance types convert? Conversion by delivery and body part",
          subtitle="Highlight table: cell colour and label = conversion rate (number of shots in brackets).",
          bool_filters=[GF], sorts=[(X("assist_type"), CONV, "DESC", "rows")], header_widths=[(X("assist_type").full, 200)],
          palette_rules=[(CONV, "Shot heat", "interpolated", None, False)],
          panes=[Pane(mark="Square", color=CONV, text=[X("Assist Label", "usr", "nk")], labels=True, tooltip=[SHOTS, GOALS, XPS],
                      tooltip_runs=tip(("#", X("assist_type")), (", ", X("Body Simple")), (NL + "Shots: ", SHOTS), (NL + "Goals: ", GOALS),
                                       (NL + "Conversion: ", CONV), (NL + "Mean xG: ", XPS)))]))

OSH = X("Outcome Share", "usr", "qk")
add(Sheet("C3 Shot Outcomes by League", sh_ds, rows=X("league").full, cols=OSH.full,
          title="C3  What happens to a league's shots?",
          subtitle="100% bars: share of each league's non-penalty shots that are goals, saved, blocked or off target.",
          bool_filters=[GF], context=True, header_widths=[(X("league").full, 110)], axis_titles=[(OSH.full, "cols", "Share of shots")],
          panes=[Pane(mark="Bar", color=X("outcome_group"), text=[OSH], labels=True,
                      tooltip_runs=tip(("#", X("league")), (NL + "", X("outcome_group")), (": ", OSH), (NL + "Shots: ", SHOTS)))]))

add(Sheet("C4 Home vs Away by League", tm, rows=T("league").full, cols=f"[{tm.name}].[Multiple Values]",
          title="C4  How big is home advantage in each league?",
          subtitle="Points per match at home (blue) and away (red); the gap between the dots = home advantage.",
          bool_filters=[T("Global Filter No Venue")], measure_values=[HPPG, APPG], header_widths=[(T("league").full, 110)],
          axis_titles=[(f"[{tm.name}].[Multiple Values]", "cols", "Points per match")],
          panes=[Pane(mark="Circle", color=f"[{tm.name}].[:Measure Names]", mark_size=3.0, text=[f"[{tm.name}].[Multiple Values]"], labels=True,
                      tooltip_runs=tip(("#", T("league")), (NL + "Points per home match: ", HPPG), (NL + "Points per away match: ", APPG)))]))

# ============================================================================ 4 TIME
add(Sheet("T1 Goals by Minute", sh_ds, rows=GOALS.full, cols=X("minute_bin", "none", "ok").full,
          title="T1  When in a match are goals scored?",
          subtitle="Non-penalty goals in each 5-minute window, one line per league. '45+ 1H' and '90+' hold all stoppage time.",
          bool_filters=[GF], axis_titles=[(GOALS.full, "rows", "Goals")],
          panes=[Pane(mark="Line", color=X("league"), mark_size=1.6, tooltip=[SHOTS, XG],
                      tooltip_runs=tip(("#", X("league")), (", minutes ", X("minute_bin", "none", "ok")), (NL + "Goals: ", GOALS),
                                       (NL + "xG: ", XG), (NL + "Shots: ", SHOTS)))]))

MON = F(tm.name, "match_date", "tmn", "qk")
GRL = T("Goals per Match", "usr", "qk")
add(Sheet("T2 Goals per Match by Month", tm, rows=GRL.full, cols=MON.full,
          title="T2  Does scoring change over the season?",
          subtitle="Goals per match in each calendar month (Aug 2015 - May 2016), one line per league.",
          bool_filters=[T("Global Filter")], axis_titles=[(GRL.full, "rows", "Goals per match"), (MON.full, "cols", "Month")],
          panes=[Pane(mark="Line", color=T("league"), mark_size=1.6, tooltip=[T("Matches", "usr", "qk")],
                      tooltip_runs=tip(("#", T("league")), (NL + "Goals per match: ", GRL), (NL + "Team-match rows: ", T("Matches", "usr", "qk"))))]))

CPT = T("Cum Points", "usr", "qk")
add(Sheet("T3 Champions Race", tm, rows=CPT.full, cols=T("match_no", "none", "qk").full,
          title="T3  How did the four champions build their titles?",
          subtitle="Cumulative points match by match for each league's champion (colour = its league).",
          bool_filters=[T("Champion")], axis_titles=[(CPT.full, "rows", "Points (cumulative)"), (T("match_no", "none", "qk").full, "cols", "Match number")],
          panes=[Pane(mark="Line", color=T("team"), mark_size=1.8, text=[T("team")], labels=True,
                      tooltip_runs=tip(("#", T("team")), (NL + "Match ", T("match_no", "none", "qk")), (NL + "Points so far: ", CPT)))]))

# ============================================================================ 5 GEOGRAPHY
HLA, HLO = T("Home Lat", "avg", "qk"), T("Home Lon", "avg", "qk")
HGPM = T("Home Goals per Match", "usr", "qk")
add(Sheet("G1 Stadium Map", tm, rows=HLA.full, cols=HLO.full, map_view=True,
          title="G1  Where are the 80 clubs, and who scores most at home?",
          subtitle="One circle per club at its home stadium (OpenStreetMap coordinates); colour = league, size = goals per home match.",
          bool_filters=[T("Global Filter No Venue")],
          panes=[Pane(mark="Circle", color=T("league"), size=HGPM, lod=[T("team")], opacity=0.85,
                      tooltip=[T("stadium", "attr", "nk"), T("Home PPG", "usr", "qk")],
                      tooltip_runs=tip(("#", T("team")), (" (", T("league")), ")", (NL + "Stadium: ", T("stadium", "attr", "nk")),
                                       (NL + "Goals per home match: ", HGPM), (NL + "Points per home match: ", T("Home PPG", "usr", "qk"))))]))

BA, BU = X("Bin Across", "none", "qk"), X("Bin Up", "none", "qk")
for nm, meas, ttl, sub in [
        ("G2 Where Shots Are Taken", SHOTS, "G2  Where on the pitch are shots taken?", "Shots per 4 x 4 yard cell (cells with 10+ shots), goal at the top."),
        ("G3 Where Goals Are Scored", GOALS, "G3  ... and where are the goals scored?", "Non-penalty goals per 4 x 4 yard cell (cells with 10+ shots), goal at the top.")]:
    add(Sheet(nm, sh_ds, rows=BU.full, cols=BA.full, title=ttl, subtitle=sub,
              bool_filters=[GF], measure_filters=[(SHOTS, 10, None)], no_grid=True,
              axis_ranges=[(BA.full, "cols", 0, 80), (BU.full, "rows", 60, 122)], hide_axes=[(BA.full, "cols"), (BU.full, "rows")],
              palette_rules=[(meas, "Shot heat", "interpolated", None, False)],
              panes=[Pane(mark="Square", color=meas, opacity=0.9, mark_size=4.6, tooltip=[SHOTS, GOALS, CONV],
                          tooltip_runs=tip("4 x 4 yard cell", (NL + "Shots: ", SHOTS), (NL + "Goals: ", GOALS), (NL + "Conversion: ", CONV)))]))

# ============================================================================ dashboards
dashboards = []
OWN_EDA = {"1": "Ahmed Ashraf", "2": "Muhammad Abdullah", "3": "Zaid Abassi", "4": "Muhammad (T1, T2), Zaid (T3)",
           "5": "Ahmed (G1, G2), Zaid (G3)"}


def page(name, title, sub, owner):
    d = Dash(name, W, H, bg=PAGE_BG)
    header(d, title, sub, "EDA owner: " + owner)
    controls(d, ("Parameter 1", "Parameter 4", "Parameter 5"))
    dashboards.append(d)
    return d


d1 = page("1 Distributions", "1  Distributions: what do the main quantitative attributes look like?",
          "Assignment 2 EDA on the integrated StatsBomb + football-data.co.uk + Elo + OpenStreetMap tables. League, venue and penalty controls apply to every view.",
          OWN_EDA["1"])
d1.sheet("E1 Summary Statistics", 0, 124, 800, 353)
d1.sheet("E2 xG Histogram", 800, 124, 800, 353)
d1.sheet("E3 Distance Histogram", 0, 477, 800, 353)
d1.sheet("E4 Goals per Match Histogram", 800, 477, 800, 353)
d1.text(run("Reading: E1 gives the numbers, E2-E4 the shapes. xG and distance are right-skewed, goals per match is a count close to a Poisson shape.",
            size=9, color=INK), 0, 830, W, 30, bg=STRIP_BG, pad=2)

d2 = page("2 Relationships", "2  Relationships: which attributes go together?",
          "Correlations over the 80 club-seasons and over 37,488 non-penalty shots.", OWN_EDA["2"])
d2.sheet("R1 Correlation Matrix", 0, 124, 800, 706)
d2.sheet("R2 Points vs xG Difference", 800, 124, 800, 353)
d2.sheet("R3 Distance vs Conversion", 800, 477, 400, 353)
d2.sheet("R4 Possession vs Pressing", 1200, 477, 400, 353)
d2.text(legend_text(LEAGUE_COLORS, "League: ") + run("   R3: ", bold=True, size=9) +
        legend_text({"Conversion rate": INK, "Mean xG": EXPECTED}, ""), 0, 830, W, 30, bg=STRIP_BG, pad=2)

d3 = page("3 Categories", "3  Category comparisons: how do leagues and chance types differ?",
          "Leagues, delivery types, body parts, shot outcomes and venues compared side by side.", OWN_EDA["3"])
d3.sheet("C1 Goals vs xG by League", 0, 124, 800, 353)
d3.sheet("C2 Conversion by Assist and Body", 800, 124, 800, 353)
d3.sheet("C3 Shot Outcomes by League", 0, 477, 800, 353)
d3.sheet("C4 Home vs Away by League", 800, 477, 800, 353)
d3.text(legend_text({"Goals": INK, "xG": EXPECTED}, "C1: ") + legend_text(SHOT_OUT_COLORS, "  C3: ") +
        legend_text({"Home": BLUE, "Away": RED}, "  C4: "), 0, 830, W, 30, bg=STRIP_BG, pad=2)

d4 = page("4 Time", "4  Time series: how do goals change within a match and across the season?",
          "Match minute (5-minute windows), calendar month and match number.", OWN_EDA["4"])
d4.sheet("T1 Goals by Minute", 0, 124, W, 353)
d4.sheet("T2 Goals per Match by Month", 0, 477, 800, 353)
d4.sheet("T3 Champions Race", 800, 477, 800, 353)
d4.text(legend_text(LEAGUE_COLORS, "League: ") + legend_text(CHAMP_COLORS, "   T3 champions: "), 0, 830, W, 30, bg=STRIP_BG, pad=2)

d5 = page("5 Geography", "5  Geography: where are the clubs, and where on the pitch do shots and goals happen?",
          "Stadium locations from OpenStreetMap Nominatim; pitch locations from StatsBomb event coordinates (attacking half).", OWN_EDA["5"])
d5.sheet("G1 Stadium Map", 0, 124, 640, 706)
d5.sheet("G2 Where Shots Are Taken", 640, 124, 480, 706)
d5.sheet("G3 Where Goals Are Scored", 1120, 124, 480, 706)
d5.text(legend_text(LEAGUE_COLORS, "G1 league: ") + run("   G2-G3: darker = more shots / goals in the cell", size=9, color=INK),
        0, 830, W, 30, bg=STRIP_BG, pad=2)

for sh in sheets:
    for p in ("Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4", "Parameter 5"):
        if p not in sh.params_used:
            sh.params_used.append(p)

xml = workbook_xml([sh_ds, tm, mt, el, tsd, cp], P, sheets, dashboards, [], active=ACTIVE, use_map=True)
out = OUTDIR / f"{OUTNAME}.twbx"
package(xml, out, {f: TAB / f for f in ["shots.csv", "team_matches.csv", "matches.csv", "eda_long.csv", "team_season.csv", "corr_pairs.csv"]},
        {"pitch_half_vertical.png": ROOT / "figures" / "pitch" / "pitch_half_vertical.png"})
(ROOT / "build").mkdir(exist_ok=True)
(ROOT / "build" / f"{OUTNAME}.twb").write_text(xml, encoding="utf-8")
(ROOT / "build" / "layout.json").write_text(json.dumps({d.name: d.layout for d in dashboards}, indent=1))
print(out, f"{out.stat().st_size / 1e6:.1f} MB", len(sheets), "sheets", len(dashboards), "dashboards")
