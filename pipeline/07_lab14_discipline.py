"""
Lab 14 (Complex Engineering Problem): one new dashboard for an objective the five tabs do not address.

  O6  Compare + Identify: how referees and discipline (fouls, yellow and red cards) differ across leagues, venues and
      referees, and what a red card costs in points.  Stakeholders: coaching staff, club analysts, football journalists.

  deliverables/Lab14_Discipline_Dashboard_BeyondTheScoreline.twbx   tab "Discipline", views F1-F5
  data/clean/tableau/discipline.csv                                  one row per team per match (3,034 rows), built here
  data/clean/lab14_stats.json                                        numbers quoted in the Lab 14 report

Pre-processing: matches (one row, home + away columns) are reshaped to one row per team-match; football-data.co.uk cards and
fouls are joined to the StatsBomb team-match table (pressing counts, points); referee names are trimmed and the 49 matches
without a referee are labelled "Unknown" and left out of the referee view only.
Usage: python pipeline/07_lab14_discipline.py ["Dashboard name" ["output name"]]
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SRC = (HERE / "03_build_workbook.py").read_text(encoding="utf-8")
_argv = sys.argv[:]
sys.argv = [sys.argv[0]]
setup = SRC[:SRC.index("# D1 WHERE GOALS COME FROM")].rsplit("\n", 2)[0]
helpers = SRC[SRC.index("W, H = 1600, 860"):SRC.index("dashboards = []")]
exec(compile(setup + "\n" + helpers, str(HERE / "03_build_workbook.py"), "exec"))
sys.argv = _argv
sheets.clear()  # noqa: F821

ACTIVE = sys.argv[1] if len(sys.argv) > 1 else "Discipline"
OUTNAME = sys.argv[2] if len(sys.argv) > 2 else "Lab14_Discipline_Dashboard_BeyondTheScoreline"
if os.environ.get("LAB14_LEAGUE"):
    P["Parameter 1"].value = os.environ["LAB14_LEAGUE"]  # noqa: F821
RED_COLORS = {"Had a red card": RED, "No red card": BLUE}  # noqa: F821
VENUE_COLORS = {"Home": BLUE, "Away": RED}  # noqa: F821

# ============================================================================ pre-processing
M = pd.read_csv(CLEAN / "matches.csv")  # noqa: F821
TMd = pd.read_csv(CLEAN / "team_matches.csv")  # noqa: F821
M["referee"] = M.referee.fillna(M.fd_referee).fillna("Unknown").astype(str).str.strip()
rows = []
for side, opp in (("home", "away"), ("away", "home")):
    rows.append(pd.DataFrame({
        "match_id": M.match_id, "league": M.league, "matchweek": M.matchweek, "referee": M.referee,
        "team": M[side], "opponent": M[opp], "venue": side.capitalize(),
        "fouls": M[f"{side}_fouls"], "yellows": M[f"{side}_yellows"], "reds": M[f"fd_{side}_reds"],
        "opp_reds": M[f"fd_{opp}_reds"], "points": M[f"{side}_points"]}))
DC = pd.concat(rows, ignore_index=True)
DC = DC.merge(TMd[["match_id", "team", "opp_passes_own_60", "def_actions_high", "possession_pct"]], on=["match_id", "team"], how="left")
assert len(DC) == 2 * len(M) and DC.opp_passes_own_60.notna().all()
DC["red_status"] = np.where(DC.reds > 0, "Had a red card", "No red card")
DC["cards"] = DC.yellows + DC.reds
(TAB / "discipline.csv").parent.mkdir(exist_ok=True)  # noqa: F821
DC.to_csv(TAB / "discipline.csv", index=False)  # noqa: F821

r = lambda x, d=2: round(float(x), d)  # noqa: E731
ref = DC[DC.referee != "Unknown"].groupby(["referee", "league"]).agg(m=("match_id", "nunique"), y=("yellows", "sum"),
                                                                       ya=("yellows", lambda s: s[DC.loc[s.index, "venue"] == "Away"].sum()))
ref = ref[ref.m >= 10]
ref["ypm"], ref["away_share"] = ref.y / ref.m, ref.ya / ref.y
lg = DC.groupby(["league", "venue"]).agg(y=("yellows", "mean"), f=("fouls", "mean")).unstack()
red = DC.groupby(["league", "red_status"]).points.mean().unstack()
team = DC.groupby(["league", "team"]).agg(f=("fouls", "mean"), a=("opp_passes_own_60", "sum"), d=("def_actions_high", "sum"))
team["ppda"] = team.a / team.d
STATS = {
    "team_matches": len(DC), "matches": int(M.match_id.nunique()), "unknown_ref_matches": int((M.referee == "Unknown").sum()),
    "referees_10plus": len(ref),
    "yellows_per_team_match": {f"{l}|{v}": r(lg.loc[l, ("y", v)]) for l in lg.index for v in ("Home", "Away")},
    "fouls_per_team_match": {f"{l}|{v}": r(lg.loc[l, ("f", v)], 1) for l in lg.index for v in ("Home", "Away")},
    "away_yellow_share_all": r(DC[DC.venue == "Away"].yellows.sum() / DC.yellows.sum(), 3),
    "strictest_ref": [list(ref.ypm.idxmax()), r(ref.ypm.max())], "most_lenient_ref": [list(ref.ypm.idxmin()), r(ref.ypm.min())],
    "most_away_biased_ref": [list(ref.away_share.idxmax()), r(ref.away_share.max(), 3)],
    "ref_away_share_range": [r(ref.away_share.min(), 3), r(ref.away_share.max(), 3)],
    "red_ppm": {l: {k: r(v) for k, v in red.loc[l].items()} for l in red.index},
    "red_ppm_all": {k: r(v) for k, v in DC.groupby("red_status").points.mean().items()},
    "red_share": r((DC.reds > 0).mean(), 3),
    "corr_fouls_ppda": r(np.corrcoef(team.f, team.ppda)[0, 1]),
    "most_fouling_team": [list(team.f.idxmax()), r(team.f.max(), 1)], "least_fouling_team": [list(team.f.idxmin()), r(team.f.min(), 1)],
    "yellows_by_block": {}, "ypm_by_league": {l: r(DC[DC.league == l].yellows.mean()) for l in LEAGUES},  # noqa: F821
}
DC["blk"] = ((DC.matchweek - 1) // 4).clip(upper=9)
STATS["yellows_by_block"] = {int(k): r(v) for k, v in DC.groupby("blk").yellows.mean().items()}
(CLEAN / "lab14_stats.json").write_text(json.dumps(STATS, indent=1))  # noqa: F821

# ============================================================================ datasource + calcs
dc = DataSource("federated.discipline", "Discipline: one row per team per match (football-data.co.uk cards/fouls + StatsBomb pressing)",
                "discipline.csv", read_cols("discipline.csv"))  # noqa: F821
dimify(dc, ["match_id", "matchweek"])  # noqa: F821
D_ = lambda c, d="none", t="nk": F(dc.name, c, d, t)  # noqa: E731
dc.add(
    Col("Lab Filter", "boolean", in_csv=False, caption="League / matchweek controls", formula=f"{LG} AND {MW}"),  # noqa: F821
    Col("Known Referee", "boolean", in_csv=False, formula='[referee] <> "Unknown"'),
    Col("Matches", "integer", "measure", "quantitative", in_csv=False, fmt="*0", formula="COUNTD([match_id])"),
    Col("Cards per Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="Cards per match (both teams)",
        formula="SUM([cards]) / COUNTD([match_id])"),
    Col("Away Card Share", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Share of yellow cards shown to the away team",
        formula='SUM(IF [venue] = "Away" THEN [yellows] END) / SUM([yellows])'),
    Col("Yellows per Team Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="Yellow cards per team per match",
        formula="AVG([yellows])"),
    Col("Fouls per Team Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="Fouls per team per match",
        formula="AVG([fouls])"),
    Col("Points per Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", formula="AVG([points])"),
    Col("Team Matches", "integer", "measure", "quantitative", in_csv=False, fmt="*#,##0", formula="COUNT([match_id])"),
    Col("PPDA", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="PPDA (lower = more pressing)",
        formula="SUM([opp_passes_own_60]) / SUM([def_actions_high])"),
    Col("Matchweek Block", "string", "dimension", "ordinal", in_csv=False, caption="Matchweeks (4-week blocks)",
        formula='RIGHT("0" + STR(INT(([matchweek] - 1) / 4) * 4 + 1), 2) + "-" + RIGHT("0" + STR(MIN(38, INT(([matchweek] - 1) / 4) * 4 + 4)), 2)'),
)
dc.palettes = [(D_("league").inst, LEAGUE_COLORS), (D_("venue").inst, VENUE_COLORS), (D_("red_status").inst, RED_COLORS)]  # noqa: F821
LF = D_("Lab Filter")
CPM, ACS, YPT, FPT = (D_(c, "usr", "qk") for c in ("Cards per Match", "Away Card Share", "Yellows per Team Match", "Fouls per Team Match"))
PPM, MAT, TMM, PPDA = (D_(c, "usr", "qk") for c in ("Points per Match", "Matches", "Team Matches", "PPDA"))
TIP = tip  # noqa: F821

add(Sheet("F1 Referee Strictness", dc, rows=ACS.full, cols=CPM.full,  # noqa: F821
          title="F1  Which referees are strict, and do they card the away side more?",
          subtitle="One dot per referee with 10+ matches. x = cards per match, y = share of yellows shown to the away team (line = average). Hover a dot.",
          bool_filters=[LF, D_("Known Referee")], measure_filters=[(MAT, 10, None)],
          axis_titles=[(CPM.full, "cols", "Cards per match (both teams)"), (ACS.full, "rows", "Away team's share of yellows")],
          panes=[Pane(mark="Circle", color=D_("league"), lod=[D_("referee")], opacity=0.85, mark_size=1.4,
                      reflines=[{"axis": ACS.full, "value": ACS, "formula": "average", "scope": "per-table", "label": "average"}],
                      tooltip_runs=TIP(("#", D_("referee")), (NL + "Matches: ", MAT), (NL + "Cards per match: ", CPM),  # noqa: F821
                                       (NL + "Away share of yellows: ", ACS)))]))

add(Sheet("F2 Cards by League and Venue", dc, rows=f"({D_('league').full} / {D_('venue').full})", cols=YPT.full,  # noqa: F821
          title="F2  Do away teams collect more yellow cards?",
          subtitle="Yellow cards per team per match, home (blue) vs away (red), by league. Click a league to filter the page.",
          bool_filters=[LF], header_widths=[(D_("league").full, 110), (D_("venue").full, 50)], hide_field_labels=True,
          axis_titles=[(YPT.full, "cols", "Yellow cards per team per match")],
          panes=[Pane(mark="Bar", color=D_("venue"), text=[YPT], labels=True,
                      tooltip_runs=TIP(("#", D_("league")), (", ", D_("venue")), (NL + "Yellows per team match: ", YPT),  # noqa: F821
                                       (NL + "Fouls per team match: ", FPT)))]))

add(Sheet("F3 Cost of a Red Card", dc, rows=f"({D_('league').full} / {D_('red_status').full})", cols=PPM.full,  # noqa: F821
          title="F3  What does a red card cost?",
          subtitle="Points per match for teams that did (red) and did not (blue) receive a red card in that match.",
          bool_filters=[LF], header_widths=[(D_("league").full, 110), (D_("red_status").full, 120)], hide_field_labels=True,
          axis_titles=[(PPM.full, "cols", "Points per match")],
          panes=[Pane(mark="Bar", color=D_("red_status"), text=[PPM], labels=True,
                      tooltip_runs=TIP(("#", D_("league")), (", ", D_("red_status")), (NL + "Points per match: ", PPM),  # noqa: F821
                                       (NL + "Team-matches: ", TMM)))]))

add(Sheet("F4 Fouls vs Pressing", dc, rows=FPT.full, cols=PPDA.full,  # noqa: F821
          title="F4  Do pressing teams foul more?",
          subtitle="One dot per club (80). x = PPDA (left = presses harder), y = fouls per match.",
          bool_filters=[LF], reversed_axes=[(PPDA.full, "cols")],
          axis_titles=[(PPDA.full, "cols", "PPDA (reversed: harder press to the right)"), (FPT.full, "rows", "Fouls per match")],
          panes=[Pane(mark="Circle", color=D_("league"), lod=[D_("team")], opacity=0.85, mark_size=1.2,
                      tooltip_runs=TIP(("#", D_("team")), (NL + "PPDA: ", PPDA), (NL + "Fouls per match: ", FPT),  # noqa: F821
                                       (NL + "Yellows per match: ", YPT)))]))

MB = D_("Matchweek Block", "none", "ok")
add(Sheet("F5 Cards Through the Season", dc, rows=YPT.full, cols=MB.full,  # noqa: F821
          title="F5  Do cards rise as the season gets tense?",
          subtitle="Yellow cards per team per match in 4-matchweek blocks, one line per league.",
          bool_filters=[LF], axis_titles=[(YPT.full, "rows", "Yellows per team match"), (MB.full, "cols", "Matchweeks")],
          panes=[Pane(mark="Line", color=D_("league"), mark_size=1.6,
                      tooltip_runs=TIP(("#", D_("league")), (", matchweeks ", MB), (NL + "Yellows per team match: ", YPT)))]))  # noqa: F821

# ============================================================================ dashboard
d = Dash(ACTIVE, W, H, bg=PAGE_BG)  # noqa: F821
header(d, "Who gets booked, and what does it cost?", "Lab 14: O6 discipline and refereeing. League and matchweek controls apply to every view; click a league in F2 or a club in F4 to filter.",  # noqa: F821
       "Group: Oculus Datorum", tag="Discipline")
controls(d, ("Parameter 1", "Parameter 2", "Parameter 3"))  # noqa: F821
d.sheet("F1 Referee Strictness", 0, 124, 800, 400)
d.sheet("F2 Cards by League and Venue", 800, 124, 400, 400)
d.sheet("F3 Cost of a Red Card", 1200, 124, 400, 400)
d.sheet("F4 Fouls vs Pressing", 0, 524, 800, 306)
d.sheet("F5 Cards Through the Season", 800, 524, 800, 306)
d.text(legend_text(LEAGUE_COLORS, "League (F1, F4, F5): ") + legend_text(VENUE_COLORS, "  F2: ") + legend_text(RED_COLORS, "  F3: "),  # noqa: F821
       0, 830, W, 30, bg=STRIP_BG, pad=2)  # noqa: F821
dashboards = [d]
acts = [
    filter_action("ACT_L14_LG", "Click a league to filter the page", d.name, "F2 Cards by League and Venue", exclude="F2 Cards by League and Venue",
                  fields=["League"]),
    filter_action("ACT_L14_TEAM", "Click a club to filter the page", d.name, "F4 Fouls vs Pressing", exclude="F4 Fouls vs Pressing", fields=["Team"]),
    highlight_action("ACT_L14_HL", "Hover a league to highlight it", d.name, "F5 Cards Through the Season", ["League"]),
    highlight_action("ACT_L14_HL2", "Hover a referee's league to highlight it", d.name, "F1 Referee Strictness", ["League"]),
]
for sh in sheets:  # noqa: F821
    for p_ in ("Parameter 1", "Parameter 2", "Parameter 3"):
        if p_ not in sh.params_used:
            sh.params_used.append(p_)

xml = workbook_xml([dc], P, sheets, dashboards, acts, active=ACTIVE)  # noqa: F821
out = ROOT / "deliverables" / f"{OUTNAME}.twbx"  # noqa: F821
package(xml, out, {dc.csv: TAB / dc.csv})  # noqa: F821
(ROOT / "build").mkdir(exist_ok=True)  # noqa: F821
(ROOT / "build" / f"{OUTNAME}.twb").write_text(xml, encoding="utf-8")  # noqa: F821
(ROOT / "build" / "layout.json").write_text(json.dumps({x.name: x.layout for x in dashboards}, indent=1))  # noqa: F821
print(out, f"{out.stat().st_size / 1e6:.1f} MB", len(sheets), "sheets")
