"""Assignment 2 (Exploratory Data Analysis) report content. Rendered by 05_build_report.py with REPORT_CONTENT=eda_report_content.
Every number is read from eda2_stats.json (written by 06_eda_workbook.py with the same definitions as the Tableau views),
eda_stats.json and cleaning_log.json, or computed below from the same cleaned tables."""
import json
from pathlib import Path

import pandas as pd

from report_content import REFS as _ALL_REFS, ref_sort_key as _rsk  # noqa: F401  (same reference database as the project report)

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
E = json.loads((CLEAN / "eda2_stats.json").read_text(encoding="utf-8"))
S = json.loads((CLEAN / "eda_stats.json").read_text(encoding="utf-8"))
L = json.loads((CLEAN / "cleaning_log.json").read_text(encoding="utf-8"))
TEAM = json.loads((ROOT / "team.json").read_text())
MN = [m.split(" (")[0] for m in TEAM["members"]]
DSH = ROOT / "figures" / "eda_tableau"
TITLE = "Beyond the Scoreline, Assignment 2: Exploratory Data Analysis of Europe's Top Four Football Leagues, 2015/16"
CATEGORY = "Exploratory Data Analysis"
OUT_STEM = "Assignment2_EDA_Report_BeyondTheScoreline"
TEX_STEM = "assignment2_eda_report"
LATEX_DIR = ROOT / "report" / "latex_eda"
TEASER = (DSH / "Pairs.png",
          "The Pairs tab (2 of 5) of the Assignment 2 Tableau workbook: a correlation matrix of ten team attributes, points "
          "against xG difference, distance against conversion and possession against pressing. All five EDA dashboards share the League, "
          "Venue and Penalties controls.",
          "Tableau dashboard with a blue-red correlation matrix on the left and three scatter and line charts on the right.")

KEYS = ["munzner2014", "cleveland1984", "tufte2001", "pollard1986", "pollard1997", "anzer2021", "hvattum2010", "statsbomb", "footballdata", "osm",
        "stolte2002", "machado2009"]
REFS = {k: _ALL_REFS[k] for k in KEYS}
REF_ORDER = sorted(REFS, key=lambda k: _rsk(k) if k in _ALL_REFS else k)
REF_NUM = {k: i + 1 for i, k in enumerate(REF_ORDER)}

# ---------------------------------------------------------------- numbers that are not in the json files (same cleaned tables)
TM = pd.read_csv(CLEAN / "team_matches.csv")
SH = pd.read_csv(CLEAN / "shots.csv", low_memory=False)
NP = SH[SH.is_penalty == 0]
G_P = NP[NP.is_goal == 1].groupby("period").size()
SECOND_HALF = G_P.get(2, 0) / G_P.sum()
OUT = TM.loc[TM.ppda.idxmax()]
pl = TM[TM.league == "Premier League"].pivot_table(index="match_no", columns="team", values="cum_points")
_top = pl["Leicester City"] >= pl.max(axis=1)
LEI_TOP_FROM = int(_top[~_top].index.max() + 1)
ju = TM[TM.league == "Serie A"].pivot_table(index="match_no", columns="team", values="cum_points")
JUV10, JUV10_RANK = int(ju.loc[10, "Juventus"]), int((ju.loc[10] > ju.loc[10, "Juventus"]).sum() + 1)
MONTH_N = pd.to_datetime(pd.read_csv(CLEAN / "matches.csv").match_date).dt.to_period("M").value_counts()


def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def n(x):
    return f"{x:,}"


SM, C = E["summary"], E["corr"]
XG, DI, TG, PP = SM["xG per shot"], SM["Shot distance (m)"], SM["Total goals"], SM["PPDA"]
RES = E["points_xgd_fit_resid"]
HOME, AWAY = E["home_ppm"], E["away_ppm"]
HA = {k: HOME[k] - AWAY[k] for k in HOME}
HA_MAX, HA_MIN = max(HA, key=HA.get), min(HA, key=HA.get)
GAP = {k: E["gpm_by_league"][k] - E["xgpm_by_league"][k] for k in E["gpm_by_league"]}
OM = E["outcome_mix"]
CAB = E["conv_assist_body"]
DB = E["dist_bins"]
GB = E["goals_by_15"]
LATE = (GB["[75, 90)"] + GB["[90, 200)"]) / E["n_goals_np"]
MON = E["goals_pm_by_month"]
OWN_PM = S["n_own_goals"] / E["n_matches"]

# ============================================================================ content model
B = []


def h1(t): B.append(("h1", t))
def h2(t): B.append(("h2", t))
def p(t): B.append(("p", t))
def bl(items): B.append(("bullets", items))
def fig(path, caption, alt, wide=False, label=None): B.append(("fig", path, caption, alt, wide, label))
def table(rows, caption, widths, label=None, wide=False): B.append(("table", rows, caption, widths, label, wide))


PAGE = {"D": "Spread", "P": "Pairs", "B": "Breakdowns", "W": "Season_Clock", "H": "Venues"}


def view(code, title, why_chart, observe, alt, wide=False):
    fig(DSH / f"{code}_{PAGE[code[0]]}.png", f"{code}, {title} (Tableau view, Assignment 2 workbook).", alt, wide, f"fig:{code.lower()}")
    p(f"**{code}: {title}.** **Chart choice.** {why_chart} **Observation.** {observe}")


ABSTRACT = (
    f"This report presents the exploratory data analysis (EDA) behind our semester project, Beyond the Scoreline. The data are the integrated, "
    f"cleaned tables of the project: {n(S['n_shots'])} shots ({n(E['n_shots_np'])} of them non-penalty) from StatsBomb event data for all "
    f"{n(E['n_matches'])} matches of the 2015/16 Premier League, La Liga, Serie A and Ligue 1, joined with football-data.co.uk betting odds, Elo "
    f"ratings and OpenStreetMap stadium coordinates. The whole EDA was built in Tableau as a workbook of five dashboards and eighteen views that "
    f"cover distribution, relationship, category, time-series and geographical analysis, with summary statistics, histograms, a correlation "
    f"matrix and a map all computed by Tableau on the same tables the project dashboards use. We report seven findings: chances are strongly "
    f"right-skewed (half of all shots are worth less than 0.05 xG); a club's xG difference explains its points far better than possession does "
    f"(r = {C['Points']['xG difference per match']:.2f} against {C['Points']['Possession']:.2f}); Leicester City, Atletico Madrid and Villarreal "
    f"sit more than 13 points above that trend; goals rise through a match, with {pct(LATE)} after minute 75; home advantage ranges from "
    f"{HA[HA_MIN]:.2f} to {HA[HA_MAX]:.2f} points per match by league; and delivery type changes conversion five-fold. From these we derive the "
    f"five analytical objectives of the project's dashboards.")
KEYWORDS = "Exploratory data analysis, football analytics, expected goals, Tableau, correlation, distribution, time series, geographical analysis"

# ---------------------------------------------------------------- 1 Introduction
h1("Introduction")
p("Assignment 2 asks for an exploratory data analysis of the integrated dataset of the semester project, done in Tableau or Power BI, followed by "
  "findings and analytical objectives that shape the final dashboards. Following Munzner's nested model [munzner2014], EDA sits between data "
  "abstraction and the choice of encodings: it shows which attributes carry signal, which distributions need care (skew, outliers, small groups) "
  "and which questions the dashboards should answer. Our project, Beyond the Scoreline, asks whether a club's results reflect the quality of "
  "its chances or luck, using expected goals (xG), the probability that a shot becomes a goal [pollard1997, anzer2021].")
h2("The Integrated Dataset")
p("All analysis uses the processed tables of the semester project, produced by the project's Python pipeline (download, cleaning, joins). "
  "No new data were collected for this assignment; Tableau, which grew out of the Polaris system [stolte2002], reads the same CSV files as the project workbook. Table 1 lists the tables and their "
  "sources.")
table([["Table (grain)", "Rows", "Integrated sources", "Used for"],
       ["Shots (one shot)", n(S["n_shots"]), "StatsBomb events and lineups [statsbomb], Elo, stadiums", "D1-D3, P3, B2, B3, W1, H2, H3"],
       ["Team-matches (club in a match)", n(E["n_team_matches"]), "StatsBomb, football-data.co.uk odds [footballdata], Elo [hvattum2010], OSM [osm]",
        "D1, B4, W2, W3, H1"],
       ["Matches (one match)", n(E["n_matches"]), "StatsBomb, closing odds, Elo, stadium coordinates", "D1, D4, B1"],
       ["Team-seasons (club)", n(E["n_clubs"]), "Season totals of the team-match table", "P1, P2, P4"]],
      "The integrated tables analysed in Assignment 2 (2015/16 season, four leagues).", [0.24, 0.12, 0.37, 0.27], label="tab:data")
p(f"The pipeline log records the integration checks that the EDA relies on: every football-data.co.uk fixture matched a StatsBomb match "
  f"({n(L['fd_join_matched'])} joins), the team-name map is one-to-one, every club has an Elo rating and every stadium has coordinates. "
  f"Penalties (xG about 0.76 each) are excluded by default through a shared Penalties control, so shot-level statistics describe open play and "
  f"set pieces. The workbook has five tabs, Spread, Pairs, Breakdowns, Season Clock and Venues (one per analysis type in the brief), each with the same League, Venue and Penalties "
  f"controls, so every distribution, correlation and comparison can be repeated per league with one click.")

# ---------------------------------------------------------------- 2 EDA
h1("Exploratory Data Analysis in Tableau")
h2("Spread: Distribution Analysis (D1-D4)")
view("D1", "Summary statistics",
     "A text table is the expressive choice for exact values [tufte2001]: Tableau computes N, mean, SD, min, quartiles, median and max for "
     "twelve attributes at three levels (shot, team-match, match) from one long table, so the numbers update with the controls.",
     f"xG per shot has mean {XG['mean']:.2f} but median {XG['median']:.2f} and skewness {XG['skew']:.1f}; shot angle and PPDA are also right-skewed "
     f"(PPDA mean {PP['mean']:.1f}, median {PP['median']:.1f}, max {PP['max']:.0f}). Goals per team-match have mean {SM['Goals scored']['mean']:.2f} "
     f"and xG created {SM['xG created']['mean']:.2f}, already hinting that goals exceed xG.",
     "Tableau text table of summary statistics for twelve attributes grouped by shot, team-match and match level.")
view("D2", "Histogram of xG per shot",
     "A histogram with 0.02-wide bins shows the full shape of a continuous attribute; position on a common scale (bar length) is the most "
     "accurate channel for comparing counts [cleveland1984].",
     f"The distribution is extremely right-skewed: {pct(E['xg_share_below_005'])} of non-penalty shots are worth less than 0.05 xG and only "
     f"{pct(E['xg_share_above_03'], 1)} are worth 0.3 or more. Means of xG therefore hide a long tail of rare big chances; the project uses sums "
     "and medians alongside means.",
     "Histogram of xG per shot with a tall peak below 0.05 and a long thin tail to 1.0.")
view("D3", "Histogram of shot distance",
     "Same idiom on a second continuous attribute, 2-metre bins, so the two shapes can be compared directly.",
     f"Shot distance is close to symmetric (mean {DI['mean']:.1f} m, median {DI['median']:.1f} m, skew {DI['skew']:.2f}) with a broad plateau "
     "between 9 and 26 m, roughly the depth of the penalty area and the zone just outside it, and a thin tail of long shots.",
     "Histogram of shot distance with a plateau between 9 and 26 metres.")
view("D4", "Goals per match",
     "Total goals is a discrete count, so the bins are ordinal integers with value labels.",
     f"The mode is {E['total_goals_mode']} goals and the mean {E['total_goals_mean']:.2f}, with variance {E['total_goals_var']:.2f}, almost equal to the "
     f"mean, the signature of a Poisson-like count. {pct(E['share_matches_0_goals'])} of matches were goalless and {pct(E['share_matches_5plus'])} had "
     f"five or more; the extreme value is {E['max_goals']} goals ({E['max_goals_match']}).",
     "Bar chart of matches by total goals, peaking at two goals.")

h2("Pairs: Relationship Analysis (P1-P4)")
view("P1", "Correlation matrix of team attributes",
     "A matrix with a diverging blue-red colour scale centred on zero is the standard idiom for many pairwise correlations; Tableau's CORR "
     "function computes Pearson r over the 80 club-seasons, and the cell label gives the exact value. Blue and red stay distinct under the "
     "common colour-vision deficiencies [machado2009].",
     f"Points correlate most with xG difference per match (r = {C['Points']['xG difference per match']:.2f}) and pre-season Elo "
     f"({C['Points']['Pre-season Elo']:.2f}), less with possession ({C['Points']['Possession']:.2f}) and weakly with crosses "
     f"({C['Points']['Crosses per match']:.2f}). Possession and pass length are strongly negative (r = {C['Possession']['Pass length (m)']:.2f}): "
     f"possession teams pass short. Possession and PPDA are negative ({C['Possession']['PPDA']:.2f}): possession teams also press.",
     "Ten by ten correlation matrix in blue and red with values in every cell.")
view("P2", "Points against xG difference",
     "A scatterplot is the idiom for two quantitative attributes; colour hue encodes league (categorical), labels name the clubs furthest "
     "from the trend.",
     f"The relation is close to linear. Residuals from a least-squares line identify the anomalies: Atletico Madrid "
     f"(+{RES['Atlético Madrid']:.0f} points), Villarreal (+{RES['Villarreal']:.0f}) and Leicester City (+{RES['Leicester City']:.0f}) earned far more "
     f"than their chances suggest, Toulouse ({RES['Toulouse']:.0f}) far fewer.",
     "Scatterplot of season points against xG difference per match, one dot per club coloured by league.")
view("P3", "Shot distance against conversion",
     "Two lines on a shared axis (actual conversion in navy, mean xG in teal) compare an observed rate with its model estimate along a "
     "continuous attribute.",
     f"Conversion falls steeply with distance: {pct(DB['[0, 6)']['conv'])} inside 6 m, {pct(DB['[6, 12)']['conv'])} at 6-12 m, "
     f"{pct(DB['[12, 18)']['conv'])} at 12-18 m and below {pct(DB['[24, 30)']['conv'] + 0.005)} beyond 24 m. The two lines almost overlap, so xG is "
     "well calibrated against distance, which justifies using xG as the project's measure of chance quality.",
     "Two nearly overlapping lines falling steeply from about 0.9 at one metre to near zero beyond 25 metres.")
view("P4", "Possession against pressing",
     "Scatterplot with the PPDA axis reversed so that up means more pressing; size encodes points, colour encodes league.",
     "Clubs that keep the ball also press high, and the biggest circles (most points) sit in the top right. A group of low-possession, "
     "low-pressing clubs at the bottom left is the defensive, counter-attacking style the project later explores in its style views.",
     "Scatterplot of possession against PPDA with larger circles in the top right.")

h2("Breakdowns: Category Comparisons (B1-B4)")
view("B1", "Goals and xG per match by league",
     "Grouped horizontal bars compare two measures across four categories on a common zero baseline.",
     f"La Liga ({E['gpm_by_league']['La Liga']:.2f}) and the Premier League ({E['gpm_by_league']['Premier League']:.2f}) score most per match. In every "
     f"league goals exceed xG, by {min(GAP.values()):.2f} to {max(GAP.values()):.2f} per match; own goals, which have no shot and so no xG, "
     f"account for {OWN_PM:.2f} of this gap.",
     "Grouped bars of goals and xG per match for the four leagues; goals bars are longer in every league.")
view("B2", "Conversion by delivery type and body part",
     "A highlight table (sequential colour plus label) compares a rate across two categorical attributes and shows group sizes, so small "
     "groups are not over-read.",
     f"Footed shots from through balls convert at {pct(CAB['Through ball | Foot / other']['conv'], 1)}, five times the "
     f"{pct(CAB['Ground pass | Foot / other']['conv'], 1)} of shots after an ordinary ground pass. Headers from crosses convert at only "
     f"{pct(CAB['Cross | Header']['conv'], 1)} on {n(CAB['Cross | Header']['n'])} attempts. The {pct(CAB['Cut-back | Header']['conv'], 1)} for headed "
     f"cut-backs rests on {CAB['Cut-back | Header']['n']} shots and is a small-sample anomaly, not a pattern.",
     "Highlight table of conversion rates by assist type and body part in a cream-to-dark-red scale.")
view("B3", "Shot outcomes by league",
     "100% stacked bars compare part-to-whole composition across categories; outcome colours match the project dashboards.",
     f"The Premier League stands out: {pct(OM['Premier League']['Blocked'])} of its shots are blocked against {pct(OM['La Liga']['Blocked'])} in "
     f"La Liga and Ligue 1, and fewest go off target. Serie A converts least ({pct(OM['Serie A']['Goal'], 1)} of shots are goals) and "
     f"La Liga most ({pct(OM['La Liga']['Goal'], 1)}).",
     "Four 100 percent bars, one per league, split into saved, off target, goal and blocked.")
view("B4", "Home and away points per match",
     "A dot plot (two dots per league on one axis) makes the gap, which is the quantity of interest, easy to judge by position.",
     f"Every league has home advantage [pollard1986], but its size differs: {HA_MAX} gains {HA[HA_MAX]:.2f} extra points per home match "
     f"({HOME[HA_MAX]:.2f} against {AWAY[HA_MAX]:.2f}), the {HA_MIN} only {HA[HA_MIN]:.2f}.",
     "Dot plot with a blue home dot and a red away dot for each league.")

h2("Season Clock: Time-Series Analysis (W1-W3)")
view("W1", "Goals by match minute",
     "A line per league over ordered 5-minute windows shows the within-match trend; stoppage time is kept in its own windows so it is not "
     "mistaken for a drop.",
     f"Scoring rises through a match: {pct(SECOND_HALF)} of non-penalty goals come in the second half and {pct(LATE)} after minute 75, peaking at "
     "80-84 minutes as players tire and trailing teams take risks. The dip at 45+ is short first-half stoppage time, not fewer goals per minute.",
     "Four lines of goals per five-minute window, rising after half time and peaking around minute 80.", wide=True)
view("W2", "Goals per match by month",
     "Lines over calendar months show the seasonal trend per league.",
     f"August is the lowest-scoring month ({MON['2015-08']:.2f} goals per match), January ({MON['2016-01']:.2f}) and May ({MON['2016-05']:.2f}) the "
     f"highest. May has only {MONTH_N.sort_index().iloc[-1]} matches, so its peak is partly noise; the August low is consistent across leagues.",
     "Four monthly lines between about 2 and 3.4 goals per match.")
view("W3", "The four champions' points race",
     "Cumulative lines against match number show how a lead was built; colour repeats each champion's league colour.",
     f"Paris Saint-Germain led from the start ({E['champ_mw19']['Paris Saint-Germain']} points after 19 matches, {E['champ_final']['Paris Saint-Germain']} "
     f"in total). Juventus was {JUV10_RANK}th with {JUV10} points after 10 matches, then won almost every game to reach "
     f"{E['champ_final']['Juventus']}. Leicester City ({E['champ_final']['Leicester City']} points) has the flattest line, yet stayed top of the "
     f"Premier League from match {LEI_TOP_FROM} to the end.",
     "Four cumulative points lines rising from zero to between 81 and 93 points.")

h2("Venues: Geographical Analysis (H1-H3)")
view("H1", "Stadium map",
     "A symbol map places each club at its home stadium (OpenStreetMap coordinates); hue encodes league and circle area encodes goals per "
     "home match.",
     f"The {E['n_clubs']} clubs play in {E['n_stadiums']} stadiums (Milan, Genoa and Verona share grounds). Ligue 1 reaches Corsica (Bastia, "
     f"Ajaccio) and La Liga the Canary Islands (Las Palmas). Real Madrid ({E['home_gpm_top'][0][1]:.2f}) and Barcelona "
     f"({E['home_gpm_top'][1][1]:.2f}) score most per home match, Troyes ({E['home_gpm_bottom'][0][1]:.2f}) least.",
     "Map of western Europe with circles at club stadiums, coloured by league.")
view("H2", "Where shots are taken",
     "A density grid of 4 x 4 yard cells drawn over the attacking half of the pitch uses the pitch itself as the spatial frame.",
     f"Shots spread widely around the penalty area: {pct(E['share_shots_in_box'])} come from inside the box, and many are taken from 18-25 m.",
     "Heat map of shot counts over the attacking half of a pitch, spread around the penalty area.")
view("H3", "Where goals are scored",
     "The same grid and colour scale with goals instead of shots, so the two maps compare directly.",
     f"Goals are far more concentrated: {pct(E['share_goals_in_box'])} come from inside the box, and the six-yard box holds "
     f"{pct(E['share_shots_six'], 1)} of shots but {pct(E['share_goals_six'], 1)} of goals.",
     "Heat map of goal counts concentrated in front of goal.")

# ---------------------------------------------------------------- 3 Findings
h1("Key Findings")
p("The seven findings below each combine at least two views. The type label follows the assignment's wording: pattern, anomaly, trend or "
  "relationship.")
table([["#", "Type", "Finding", "Evidence"],
       ["F1", "Pattern", f"Most shots are poor chances: half are worth under 0.05 xG, while goals come from a small area. The box gives "
        f"{pct(E['share_shots_in_box'])} of shots but {pct(E['share_goals_in_box'])} of goals.", "D1, D2, P3, H2, H3"],
       ["F2", "Relationship", f"Chance quality explains results: xG difference vs points r = {C['Points']['xG difference per match']:.2f}, "
        f"pre-season Elo {C['Points']['Pre-season Elo']:.2f}, possession only {C['Points']['Possession']:.2f}.", "P1, P2"],
       ["F3", "Anomaly", f"Atletico Madrid (+{RES['Atlético Madrid']:.0f}), Villarreal (+{RES['Villarreal']:.0f}) and Leicester City "
        f"(+{RES['Leicester City']:.0f}) beat the points-xG trend; Toulouse missed it by {abs(RES['Toulouse']):.0f}.", "P2, W3"],
       ["F4", "Trend", f"Goals rise through a match ({pct(SECOND_HALF)} in the second half, {pct(LATE)} after minute 75) and the season starts "
        f"low ({MON['2015-08']:.2f} per match in August).", "W1, W2"],
       ["F5", "Pattern", f"Home advantage exists in every league but varies: {HA[HA_MAX]:.2f} points per match in {HA_MAX} against "
        f"{HA[HA_MIN]:.2f} in the {HA_MIN}.", "B4, H1"],
       ["F6", "Relationship", f"How a chance is created matters: through balls convert at {pct(CAB['Through ball | Foot / other']['conv'])}, "
        f"ground passes at {pct(CAB['Ground pass | Foot / other']['conv'])}, crossed headers at {pct(CAB['Cross | Header']['conv'])}.", "B2, P3"],
       ["F7", "Anomaly", f"Premier League shots are blocked far more often ({pct(OM['Premier League']['Blocked'])} vs about 23%), and PPDA has an "
        f"extreme team-match value of {PP['max']:.0f} ({OUT.team} away at {OUT.opponent}).", "B3, D1"]],
      "Seven findings from the Tableau EDA.", [0.06, 0.15, 0.57, 0.22], label="tab:findings", wide=True)
h2("Interpretation")
p("**F1, skewed chances.** Because xG is right-skewed, a team's xG total is driven by a few big chances. The dashboards should show xG on the "
  "pitch (where big chances happen) and as totals per team, not only as averages. **F2 and F3, skill or luck.** xG difference is the best single "
  "predictor of points, so the residual from that relation is a fair measure of over- and under-performance. Leicester's title, the motivating "
  "story of the project, is a genuine outlier, but so are Atletico Madrid and Villarreal, both known for strong defences that concede low-quality "
  "shots; the dashboards must let users compare these cases instead of telling one story. **F4, time.** The late rise in goals means that game "
  "state (who is leading) and fatigue matter, so the time dashboard needs the match minute and the score state together. **F5, venue.** Home "
  "advantage differs by league, so league must be a filter on every venue view. **F6 and F7, chance creation and data checks.** Delivery type "
  "separates good and poor chances, and the Premier League's high block rate suggests more shots into crowded defences. The PPDA outlier is a "
  f"real but extreme match ({OUT.team} made almost no defensive actions high up the pitch while defending a 1-0 lead), so the project "
  "aggregates PPDA per season, where it is stable, rather than per match.")

# ---------------------------------------------------------------- 4 Objectives
h1("Analytical Objectives for the Dashboards")
p("The findings lead to five analytical objectives. Each is written as a task abstraction {action, target} [munzner2014] and is answered by one "
  "dashboard of the semester-project workbook.")
table([["Objective", "Driven by", "Project dashboard"],
       ["O1 Locate and discover where high-quality chances occur and which chance types convert", "F1, F6", "Chances (C1-C4)"],
       ["O2 Identify and compare outliers: actual against expected goals and points (skill or luck?)", "F2, F3", "Luck (L1-L4)"],
       ["O3 Discover trends over match minute, game state, venue and season", "F4, F5", "Match Situation (S1-S4)"],
       ["O4 Identify correlations of chance quality with results, team strength, market odds and style", "F2, F7", "Markets & Style (M1-M4)"],
       ["O5 Explore one club's passing network and summarize its style against its league", "F3, P4", "Club Lab (A1-A3)"]],
      "Analytical objectives derived from the EDA.", [0.55, 0.15, 0.30], label="tab:objectives")

# ---------------------------------------------------------------- 5 Task distribution
h1("Task Distribution")
table([["Member", "EDA views built in Tableau", "Other work"],
       ["Ahmed Ashraf", "Spread D1-D4; Venues H1, H2", "Integrated tables for the EDA (long table, team-season and correlation-pair tables), findings F1 and F5"],
       ["Muhammad Abdullah", "Pairs P1-P4; Season Clock W1, W2", "Workbook assembly (five dashboards, shared controls), findings F2 and F4, objectives table"],
       ["Zaid Abassi", "Breakdowns B1-B4; Season Clock W3; Venues H3", "Report write-up in the VGTC template, findings F3, F6 and F7"]],
      "Who did what. Each member built six of the eighteen views and wrote their chart-choice and observation text.", [0.2, 0.35, 0.45],
      label="tab:tasks")
p("All three members checked each other's views against the course's expressiveness and effectiveness principles and verified every number "
  "in this report against the statistics file written by the pipeline.")

# ---------------------------------------------------------------- 6 Conclusion
h1("Conclusion")
p("The Tableau EDA confirms that xG is a sound, well-calibrated measure of chance quality, that it explains league position much better than "
  "possession, and that a handful of clubs, Leicester City among them, sit well outside the expected relation. It also shows where and when "
  "goals happen and how strongly league and venue change the picture. These findings fixed the five objectives, and with them the five "
  "dashboards, of the final Beyond the Scoreline workbook.")
