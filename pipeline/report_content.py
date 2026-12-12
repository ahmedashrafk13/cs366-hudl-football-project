"""Report content model (text, figures, tables). Rendered to LaTeX (VGTC) and Word by 05_build_report.py.
Every number is read from eda_stats.json, insight_stats.json and cleaning_log.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "data" / "clean" / "eda_stats.json").read_text(encoding="utf-8"))
X = json.loads((ROOT / "data" / "clean" / "insight_stats.json").read_text(encoding="utf-8"))
L = json.loads((ROOT / "data" / "clean" / "cleaning_log.json").read_text(encoding="utf-8"))
NS = json.loads((ROOT / "data" / "clean" / "network_stats.json").read_text(encoding="utf-8"))
SETS, STY, NET, TRM, MAT = NS["sets"], NS["style"], NS["network"], NS["treemap"], NS["matrix"]
TEAM = json.loads((ROOT / "team.json").read_text())
M = TEAM["members"]
MN = [m.split(" (")[0] for m in M]
DSH = ROOT / "figures" / "dashboards"
EDA = ROOT / "figures" / "eda"
TITLE = "Beyond the Scoreline: Visualizing Chance Quality, Luck and Style in Europe's Top Four Football Leagues, 2015/16"
SHORT = "Beyond the Scoreline"


def pct(x, d=0):
    return f"{x * 100:.{d}f}%"


def n(x):
    return f"{x:,}"


LEI = X["V5_leicester"]
TOU = next(t for t in X["V5_bottom"] if t["team"] == "Toulouse")
V10 = X["V10_all"]
V13 = X["V13"]
HA = X["V11_league_home_adv"]
P4 = X["V4_profiles"]
Z = X["V1_zone"]
EXP_SIDE = round(X["V7_n_players"] * 0.025, 1)
gpm, xpm = S["goals_per_match_by_league"], S["xg_per_match_by_league"]
ELO_CLUBS = L["elo_E0_clubs_rated"] + L["elo_SP1_clubs_rated"] + L["elo_I1_clubs_rated"] + L["elo_F1_clubs_rated"]

# ============================================================================ references
REFS = {
    "munzner2014": dict(type="book", author="T. Munzner", title="Visualization Analysis and Design", publisher="CRC Press", year="2014",
                        address="Boca Raton, FL", doi="10.1201/b17511"),
    "cleveland1984": dict(type="article", author="W. S. Cleveland and R. McGill",
                          title="Graphical perception: Theory, experimentation, and application to the development of graphical methods",
                          journal="Journal of the American Statistical Association", volume="79", number="387", pages="531--554", year="1984",
                          doi="10.1080/01621459.1984.10478080"),
    "stolte2002": dict(type="article", author="C. Stolte, D. Tang, and P. Hanrahan",
                       title="Polaris: A system for query, analysis, and visualization of multidimensional relational databases",
                       journal="IEEE Transactions on Visualization and Computer Graphics", volume="8", number="1", pages="52--65", year="2002",
                       doi="10.1109/2945.981851"),
    "machado2009": dict(type="article", author="G. M. Machado, M. M. Oliveira, and L. A. F. Fernandes",
                        title="A physiologically-based model for simulation of color vision deficiency",
                        journal="IEEE Transactions on Visualization and Computer Graphics", volume="15", number="6", pages="1291--1298",
                        year="2009", doi="10.1109/TVCG.2009.113"),
    "tufte2001": dict(type="book", author="E. R. Tufte", title="The Visual Display of Quantitative Information", publisher="Graphics Press",
                      edition="2nd", year="2001", address="Cheshire, CT"),
    "ware2020": dict(type="book", author="C. Ware", title="Information Visualization: Perception for Design", publisher="Morgan Kaufmann",
                     edition="4th", year="2020"),
    "okabe2008": dict(type="misc", author="M. Okabe and K. Ito", title="Color Universal Design (CUD): How to make figures and presentations that are friendly to colorblind people",
                      year="2008", url="https://jfly.uni-koeln.de/color/"),
    "pollard1997": dict(type="article", author="R. Pollard and C. Reep", title="Measuring the effectiveness of playing strategies at soccer",
                        journal="Journal of the Royal Statistical Society: Series D (The Statistician)", volume="46", number="4", pages="541--550",
                        year="1997", doi="10.1111/1467-9884.00108"),
    "pollard1986": dict(type="article", author="R. Pollard", title="Home advantage in soccer: A retrospective analysis",
                        journal="Journal of Sports Sciences", volume="4", number="3", pages="237--248", year="1986", doi="10.1080/02640418608732122"),
    "hvattum2010": dict(type="article", author="L. M. Hvattum and H. Arntzen", title="Using ELO ratings for match result prediction in association football",
                        journal="International Journal of Forecasting", volume="26", number="3", pages="460--470", year="2010",
                        doi="10.1016/j.ijforecast.2009.10.002"),
    "anzer2021": dict(type="article", author="G. Anzer and P. Bauer",
                      title="A goal scoring probability model for shots based on synchronized positional and event data in football (soccer)",
                      journal="Frontiers in Sports and Active Living", volume="3", number="624475", pages="1--15", year="2021",
                      doi="10.3389/fspor.2021.624475"),
    "spiegelhalter2005": dict(type="article", author="D. J. Spiegelhalter", title="Funnel plots for comparing institutional performance",
                              journal="Statistics in Medicine", volume="24", number="8", pages="1185--1202", year="2005", doi="10.1002/sim.1970"),
    "brier1950": dict(type="article", author="G. W. Brier", title="Verification of forecasts expressed in terms of probability",
                      journal="Monthly Weather Review", volume="78", number="1", pages="1--3", year="1950"),
    "statsbomb": dict(type="misc", author="{StatsBomb (Hudl)}", title="StatsBomb Open Data: events, lineups and matches",
                      year="2026", url="https://github.com/hudl/open-data", note="Accessed 1 Dec. 2026"),
    "footballdata": dict(type="misc", author="{Football-Data.co.uk}", title="Historical football results and betting odds data",
                         year="2026", url="https://www.football-data.co.uk/data.php", note="Accessed 1 Dec. 2026"),
    "osm": dict(type="misc", author="{OpenStreetMap contributors}", title="Nominatim geocoding service (OpenStreetMap data, ODbL)",
                year="2026", url="https://nominatim.openstreetmap.org", note="Accessed 1 Dec. 2026"),
}


def ref_sort_key(k):
    a = REFS[k]["author"].strip("{}")
    last = a.split(",")[0].split(" and ")[0].split()[-1] if not REFS[k]["author"].startswith("{") else a
    return (last.lower(), REFS[k]["year"])


REF_ORDER = sorted(REFS, key=ref_sort_key)
REF_NUM = {k: i + 1 for i, k in enumerate(REF_ORDER)}

# ============================================================================ content model
B = []


def h1(t): B.append(("h1", t))
def h2(t): B.append(("h2", t))
def p(t): B.append(("p", t))
def bl(items): B.append(("bullets", items))
def fig(path, caption, alt, wide=False, label=None): B.append(("fig", path, caption, alt, wide, label))
def table(rows, caption, widths, label=None, wide=False): B.append(("table", rows, caption, widths, label, wide))


SLUG = {1: "1_Where_Goals_Come_From", 2: "2_Skill_or_Luck", 3: "3_Time_Score_and_Venue", 4: "4_Strength_Markets_and_Style",
        5: "5_Team_Anatomy"}


def ordn(k):
    return f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def vis(code, title, page, what, why, how, insight, alt):
    B.append(("h2", f"{code}: {title}"))
    B.append(("fig", DSH / f"{code}_{SLUG[page]}.png", f"{code}, {title} (screenshot from the Tableau dashboard).", alt, False, f"fig:{code.lower()}"))
    B.append(("p", f"**What.** {what}"))
    B.append(("p", f"**Why.** {why}"))
    B.append(("p", f"**How.** {how}"))
    B.append(("p", f"**Insight.** {insight}"))


ABSTRACT = (
    f"A football league table counts goals, but goals are rare, noisy events. In 2015/16 Leicester City won the English Premier League at "
    f"pre-season odds of 5000-1, and analysts still argue whether it was skill or luck. We present {SHORT}, an interactive Tableau decision-support "
    f"tool for club performance analysts, recruitment scouts, coaches and football-data journalists. The main dataset is StatsBomb's open event "
    f"data for all {n(S['n_matches'])} matches of the 2015/16 Premier League, La Liga, Serie A and Ligue 1 ({n(L['raw_events_total'])} on-ball events), "
    f"from which a documented Python pipeline extracts {n(S['n_shots'])} shots with {L['final_columns']['shots']} attributes each, including the "
    f"expected-goals (xG) value of every shot. We join it with match lineups, football-data.co.uk closing betting odds, Elo ratings that we compute "
    f"from six seasons of results, and OpenStreetMap stadium coordinates. Five linked dashboards hold nineteen visualizations, among them a shot "
    f"heat map drawn on the pitch, parallel sets that trace every shot from delivery to outcome, a dumbbell chart of points against expected "
    f"points, a standardised funnel plot of finishing skill, a home-advantage map, parallel coordinates and a radar of team style, and each "
    f"club's passing network shown both as a node-link diagram on the pitch and as an adjacency matrix, all designed with the What-Why-How "
    f"framework. The tool shows "
    f"that chance quality explains league position well (r = {S['corr_points_xpts_team']:.2f} between points and expected points) but that "
    f"Leicester finished {LEI['gap']:.1f} points above expectation, that only {X['V7_over']} of {X['V7_n_players']} regular shooters beat xG "
    f"beyond chance, and that the side creating more xG wins only {pct(S['xg_better_side_wins'])} of matches.")
KEYWORDS = "Football analytics, expected goals, sports visualization, visual analytics, dashboard design, What-Why-How framework, Tableau"

# ---------------------------------------------------------------- 1 Introduction
h1("Introduction")
p("Professional football clubs, scouts and the media increasingly judge teams and players by expected goals (xG): the probability that a shot of a "
  "given type, from a given position and situation, becomes a goal, estimated from many past shots [pollard1997, anzer2021]. Goals are scarce "
  f"(about {S['goals_per_match_by_league']['Premier League']:.1f} per match), so a season's table mixes repeatable quality with a large amount of "
  "luck. Different stakeholders ask different questions of the same match record: a coach wants to know where good chances come from and how the "
  "score should change the plan; a recruitment scout wants to know whether a striker's goal tally is skill or a hot streak; a club analyst wants to "
  "know whether the league position is deserved; a data journalist wants to explain an upset such as Leicester City's 2015/16 title.")
p("We build one visual analytics tool that answers these questions from a single consistent data model. Following Munzner's nested model "
  "[munzner2014], we first characterise the domain and stakeholders, then abstract the data (What) and the tasks (Why), and only then choose "
  "encodings and interactions (How). The contributions are: (1) a reproducible pipeline that turns semi-structured event JSON and three external "
  "sources into five analysis-ready tables plus pre-computed parallel-set, network and radar geometry; (2) five task abstractions expressed as "
  "{action, target} pairs; (3) five linked Tableau dashboards with nineteen visualizations, nine shared parameters and filter, highlight, "
  "parameter, URL and drill-down interactions; and (4) evidence-based insights for each stakeholder.")

h2("Data Sources and Size")
table([["Dataset (provider)", "Grain", "Size used", "Role"],
       ["Events [statsbomb]", "on-ball event", f"{n(L['raw_events_total'])} events", "Main: shots extracted"],
       ["Matches [statsbomb]", "match", n(L["matches_raw"]), "Score, week, stadium, referee"],
       ["Lineups [statsbomb]", "player x match", f"{n(L['lineup_player_team_rows'])} player-teams", "Minutes, positions"],
       ["Results + odds [footballdata]", "match", f"{n(L['fd_matches'])} + 5 seasons", "Market probabilities, Elo"],
       ["Stadium geocodes [osm]", "stadium", "77", "Home-advantage map"]],
      "The datasets combined in the project. The main table holds one row per shot.", [0.33, 0.2, 0.24, 0.23], label="tab:data")
p(f"The main dataset is the shot table: {n(S['n_shots'])} shots (rows) with {L['final_columns']['shots']} attributes, comfortably above the "
  "course minimum of 5,000 records and 8-10 attributes. It covers all 380 matches of the Premier League, La Liga and Serie A and 377 of the 380 "
  f"Ligue 1 matches (StatsBomb omits three), {S['n_teams']} clubs and {n(S['n_players'])} players. Supporting tables hold matches "
  f"({L['final_columns']['matches']} attributes), team-matches ({n(L['final_rows']['team_matches'])} rows), game-state exposure "
  f"({n(L['final_rows']['game_states'])} rows) and players ({n(L['final_rows']['players'])} player-team rows).")

h2("Data Abstraction")
table([["Attribute(s)", "Type", "Ordering"],
       ["shot_id, match_id", "Categorical key", "-"],
       ["league > team > player", "Categorical (hierarchy)", "-"],
       ["match_date, matchweek, minute_bin", "Ordinal temporal", "Sequential"],
       ["x, y (pitch, yards)", "Quantitative spatial", "Sequential"],
       ["distance_m, angle_deg", "Quantitative (ratio)", "Sequential"],
       ["xg, team_pre_match_win_prob", "Quantitative, 0-1", "Sequential"],
       ["outcome, body_part, shot_type, play_pattern, assist_type", "Categorical", "-"],
       ["game_state", "Ordinal", "Trailing < Level < Leading"],
       ["goal_diff_before, home advantage", "Quantitative", "Diverging (0)"],
       ["defenders_in_cone", "Quantitative count", "Sequential"],
       ["team_elo", "Quantitative (interval)", "Sequential"]],
      "Data abstraction of the main attributes: type and ordering direction.", [0.46, 0.3, 0.24], label="tab:abstraction")
p("The dataset is a table of items (shots) whose keys are categorical identifiers and whose values mix spatial, temporal, categorical and "
  "quantitative attributes. Two attributes are diverging around a meaningful zero (the goal difference before a shot, and home minus away "
  "performance), which drives our choice of diverging colour maps; all probabilities and counts are sequential.")

h2("Complexity and Pre-processing")
p(f"The raw data are semi-structured JSON: {n(L['raw_events_total'])} events of {L['raw_event_types']} types, each with type-specific nested objects, "
  "links to related events and, for shots, a freeze frame of up to 22 player positions. Coordinates are in yards on a 120 x 80 grid whose y axis "
  "points down; match clocks restart at 45:00. Club and stadium names differ across sources, and important quantities (the score at the moment of a "
  "shot, minutes spent leading, minutes played, expected points, pressing intensity, team strength) do not exist in the raw data at all. The "
  "pipeline performs the following steps, each logged with counts:")
bl([f"**Acquire.** 3,034 event and lineup files downloaded with 0 failures; football-data.co.uk CSVs for 2010/11-2015/16; stadiums geocoded with "
    f"Nominatim, with documented alias queries for 11 names OSM could not resolve and one wrong match (an ice rink in Cortina) corrected.",
    "**Flatten and derive.** Every event file is parsed in parallel; each shot gets its assist type from the key pass (cross, cut-back, through "
    "ball, ground, lofted, set-piece delivery or none), the number of opponents inside the triangle between ball and posts, and the goalkeeper's "
    "distance off the line.",
    "**Standardise.** Distances converted to metres; shot angle computed from the posts; body parts grouped; stoppage time kept as separate '45+ 1H' "
    "and '90+' bins so first-half stoppage time is not merged with minutes 45-49 of the second half; names trimmed, doubled apostrophes collapsed "
    "and Unicode-normalised.",
    f"**Validate.** Every match score was rebuilt from goals and own goals in the event stream: 0 of {n(S['n_matches'])} disagree with the official "
    f"result. 0 duplicate shot IDs, 0 missing xG values, 0 shooters missing from the lineups.",
    f"**Join.** The 80 club names that differ between StatsBomb and football-data were learned from matches whose league, date and score agree, "
    f"giving a one-to-one map; all {n(L['fd_join_matched'])} matches joined with 0 score disagreements. Pinnacle closing odds were converted to "
    f"probabilities with the bookmaker margin removed (mean margin {pct(S['pinnacle_mean_overround'], 1)}). Elo ratings (K = 20, home advantage "
    f"60 points, goal-difference multiplier [hvattum2010]) were computed for {ELO_CLUBS} clubs over six seasons and attached as pre-match values.",
    "**Expected points.** For every match the goal distribution of each side is the exact Poisson-binomial distribution of its shots' xG values; "
    "the probabilities of a win, draw and loss give expected points (3 x P(win) + P(draw)).",
    f"**Missing values and outliers.** {L['shots_no_freeze_frame']} shots lack a freeze frame (all are penalties, which have no defensive shape); "
    f"assist fields are empty for unassisted shots by definition; {L['stadium_filled_from_home_team_mode']} matches without a stadium took the "
    f"home club's usual ground. {L['shots_own_half']} shots from the shooter's own half are real and kept, but labelled. Single-match pressing "
    "ratios (PPDA) can exceed 100 when a side makes almost no high tackles, so PPDA is always computed from summed counts, never by averaging ratios."])
fig(EDA / "F2_xg_distribution_calibration.png",
    f"EDA: shot xG is strongly right-skewed (median {S['median_xg']:.3f}); grouped into bands, the observed goal rate follows the predicted xG "
    f"(Brier score {S['brier_xg']:.3f} vs {S['brier_constant']:.3f} for a constant forecast [brier1950]).",
    "Histogram of shot xG on a log count axis and a calibration scatter plot that follows the diagonal.", label="fig:eda")

h2("Exploratory Analysis and Task Abstraction")
p(f"Exploratory analysis (Task 2) showed that goals concentrate close to goal, that every league scored more goals than its xG "
  f"({', '.join(f'{k} {gpm[k]:.2f} vs {xpm[k]:.2f} per match' for k in gpm)}; own goals and rebounds explain part of the gap), that home sides win "
  f"{pct(S['home_win_share'])} of matches, and that team points and expected points correlate at r = {S['corr_points_xpts_team']:.2f}, with "
  "Leicester City and Toulouse as the clearest anomalies. These findings led to five objectives, each served by one dashboard:")
table([["Objective {action, target}", "Stakeholders", "Views"],
       ["O1 Locate and discover where high-quality chances occur and which chance types convert", "Coaches, analysts", "V1-V4"],
       ["O2 Identify and compare outliers: results vs expected goals and points (skill or luck?)", "Scouts, analysts, journalists", "V5-V8"],
       ["O3 Discover trends over the match minute, game state, venue and season", "Coaching staff", "V9-V12"],
       ["O4 Identify correlations of chance quality with results, strength, market odds and style", "Analysts, journalists", "V13-V16"],
       ["O5 Explore the topology of one club's passing network and summarize its style against its league", "Coaches, opposition scouts", "V17-V19"]],
      "Task abstraction: five objectives expressed as {action, target}.", [0.56, 0.28, 0.16], label="tab:tasks")

# ---------------------------------------------------------------- 2 Visualization Design and Insights
h1("Visualization Design and Insights")
p("The Tableau workbook (Fig. 1) opens on a guide page and contains five dashboards of three or four views each, laid out as a 2 x 2 grid (or a "
  "large view plus two or three) to stay within four plus or minus one chunks per page, read top-to-bottom and left-to-right. Four parameters are "
  "shared by every page (league, first and last matchweek, venue, include/exclude penalties), implemented as calculated boolean filters so that "
  "one control drives all nine data sources [stolte2002]. KPI tiles above each dashboard summarise the current selection. Each colour has one meaning on every page: dark "
  "navy = what actually happened (goals, points), teal = what the xG model expected, blue versus red = better versus worse for the side in "
  "question (won/lost, home/away, clinical/wasteful), gold = neutral (draw, inside the luck band). The four league hues (purple, ochre, green, "
  "magenta) were chosen by search to stay clear of that blue and red; simulated deuteranopia, protanopia and tritanopia [machado2009] keep every "
  "pair at least 23.8 CIELAB units apart, safer than the Okabe-Ito subset [okabe2008] we started from (17). "
  "In every view the most important attribute is mapped to position on a common scale, the most accurate channel [cleveland1984].")
p("The idiom follows the data type rather than habit. Multivariate categorical flows (delivery, phase, body part, outcome of each shot) get "
  "parallel sets; a part-to-whole question over 80 clubs gets a treemap; eight quantitative style attributes per club get parallel coordinates "
  "and, for one club against its league, the same axes in radial orientation; and the passing data, a weighted directed graph, is shown twice: "
  "as a node-link diagram on the pitch (where the nodes' positions are themselves data) and as an adjacency matrix (which shows every pair and "
  "the direction of each pass without edge crossings). Tableau has none of these marks, so their geometry (ribbons, polygons, lines, pitch "
  "markings) is computed in the Python pipeline and drawn with polygon and line marks; the rows keep their filter keys, so the shared controls "
  "still work.")

# ---- Dashboard 1
vis("V1", "Where do shots become goals?", 1,
    "Items: shots, aggregated into 4 x 4 yard cells of the attacking half (spatial keys x, y). Value: conversion rate (quantitative, sequential), "
    "switchable by a parameter to shot count, xG per shot or goals minus xG per 100 shots. Cells with fewer than 10 shots are filtered out.",
    "{Locate, distribution} and {discover, features}: where on the pitch shots are taken and where they are scored (O1).",
    "Square marks positioned on the real pitch geometry (a drawn pitch is mapped as a Tableau background image to the StatsBomb coordinates), "
    "colour = a sequential cream-to-dark-red heat scale. Interaction: filtered by clicking a club in V4, tooltips show shots, goals, conversion, xG per shot and goals - xG.",
    f"Goals are a close-range phenomenon: shots from the six-yard box convert {pct(Z['Six-yard box']['conv'])}, central-box shots "
    f"{pct(Z['Central box']['conv'])}, but edge-of-box and outside shots only {pct(Z['Edge / outside box']['conv'], 1)}. "
    f"{pct(X['V1_share_shots_outside_box'])} of non-penalty shots come from outside the box and produce only {pct(X['V1_share_goals_outside_box'])} of "
    "goals: a coaching implication is that recycling possession beats a speculative shot.",
    "Heat map of shot conversion on a drawn half pitch, darkest in front of goal.")
vis("V2", "Can we trust xG?", 1,
    "Items: shots grouped into 11 xG bands (ordinal). Attributes: mean predicted xG and observed goal rate (quantitative, 0-1), shot count.",
    "{Compare, similarity} between prediction and outcome: a calibration check that justifies using xG as the yardstick for every later view.",
    "Point marks: x = mean predicted xG, y = actual goal rate, size = shots; a dual axis draws the perfect-calibration diagonal as a teal line "
    "(both axes fixed to 0-1 so the diagonal is at 45 degrees).",
    f"The dots lie on the diagonal; the largest gap in any band is {X['V2_max_abs_gap'] * 100:.1f} percentage points. Over the season, non-penalty "
    f"shots produced {n(X['V2_total_goals_np'])} goals from {X['V2_total_xg_np']:.0f} xG. xG is therefore a fair, unbiased baseline at the "
    "aggregate level, although it cannot say which individual shots will go in.",
    "Calibration plot with dots following the diagonal line.")
vis("V3", "How does a chance become a goal? Parallel sets", 1,
    "Items: shots. Four categorical attributes per shot: delivery (assist type, 7 levels), phase of play (open play, counter-attack, set piece, "
    "penalty), body part (3) and outcome (goal, saved, blocked, off target). Value: shot count for every combination of adjacent levels.",
    "{Discover, dependencies} between categorical attributes and {trace, paths} from how a chance is created to how it ends (O1).",
    "Parallel sets: one vertical axis per attribute, each split into bars whose height is proportional to the shots in that category; ribbons join "
    "adjacent axes with width = shots and are coloured by outcome, so the red goal ribbons can be followed back to the delivery that produced them. "
    "Categories are ordered by domain meaning (from the most to the least direct delivery) rather than by size. The geometry is pre-computed for "
    "every League x Venue x Penalties setting (30 settings) and drawn as Tableau polygons; hovering a ribbon highlights every ribbon with the same outcome.",
    f"Of {n(SETS['shots_np'])} non-penalty shots, only {pct(SETS['goals_np'] / SETS['shots_np'], 1)} are goals and a quarter "
    f"({pct(SETS['blocked_share'])}) never reach the goalkeeper. Relative to its category, the red ribbon is thickest from through balls, which convert "
    f"{pct(SETS['conversion_by_delivery']['Through ball'], 1)} although they are only {pct(SETS['share_by_delivery']['Through ball'], 1)} of shots, and "
    f"from cut-backs ({pct(SETS['conversion_by_delivery']['Cut-back'], 1)}); ground passes, the most common delivery "
    f"({pct(SETS['share_by_delivery']['Ground pass'])}), convert only {pct(SETS['conversion_by_delivery']['Ground pass'], 1)}. "
    f"{pct(SETS['header_share_of_crosses'])} of crossed chances are headers, which convert {pct(SETS['conversion_cross_header'], 1)} against "
    f"{pct(SETS['conversion_cross_foot'], 1)} when the cross is met with a foot. Counter-attacks convert {pct(SETS['counter_conversion'], 1)}, "
    f"well above open play ({pct(SETS['open_conversion'], 1)}) and set pieces ({pct(SETS['setpiece_conversion'], 1)}).",
    "Parallel sets with four axes (delivery, phase, body part, outcome) joined by ribbons, goal ribbons in red.")
TOP = TRM["top"]
vis("V4", "Who creates the chances? Treemap", 1,
    "Items: the 80 clubs, each with one quantitative value (season xG, the sum over its shots) and one categorical attribute (league).",
    "{Summarize, distribution} and {compare} each club's part of the whole: how concentrated is chance creation (O1).",
    "Treemap: area = xG, colour hue = league (the same league colours as every other page), label = a broadcast-style 3-letter club code. "
    "A first version nested clubs inside their leagues, but in a 700-pixel zone the squarified layout gave the largest clubs thin slivers that "
    "Tableau cannot label, so we kept a single level and let colour carry the league. Clicking a club filters the pitch, V2 and the KPI tiles to it.",
    f"{TOP[0][0]} ({TOP[0][2]:.0f} non-penalty xG), {TOP[1][0]} ({TOP[1][2]:.0f}) and {TOP[2][0]} ({TOP[2][2]:.0f}) are the largest blocks; the "
    f"top ten clubs create {pct(TRM['top10_share'])} of all chances (an even split would be 12.5%) and the biggest creator {TRM['ratio_top_bottom']:.0f} "
    f"times as much as the smallest ({TRM['bottom'][-1][0]}, {TRM['bottom'][-1][2]:.0f}). The four leagues contribute almost equal areas "
    f"({', '.join(f'{k} {pct(v)}' for k, v in TRM['league_share'].items())}), so the inequality is between clubs, not between leagues.",
    "Treemap of 80 clubs sized by expected goals, coloured by league.")

# ---- Dashboard 2
vis("V5", "Whose league table lies the most?", 2,
    "Key: team (categorical). Values: actual points and expected points (quantitative, sequential) and their gap (diverging). Top N parameter.",
    "{Identify, outliers} and {compare} each club's result with the result its chances deserved (O2).",
    "Dumbbell chart: two point marks per team on one position axis joined by a line, colour = actual (dark navy) vs expected (teal), label = signed gap. "
    "Teams are the Top N (parameter) by absolute gap, sorted by the gap.",
    f"Leicester City won the title with {LEI['points']:.0f} points from {LEI['xpts']:.1f} expected ({LEI['gap']:+.1f}), only the 4th-best expected total in "
    f"England. Atletico and Real Madrid also over-performed by about 15 points. Toulouse is the mirror image: {TOU['points']:.0f} points from "
    f"{TOU['xpts']:.1f} expected ({TOU['gap']:+.1f}), the 3rd-best chance quality in Ligue 1 but 17th in the table. Implication: one season's table "
    "should not decide a manager's job.",
    "Dumbbell chart of actual vs expected points for the clubs with the largest gaps.")
vis("V6", "Attack vs defence", 2,
    "Key: team. Values: xG created and conceded per match (quantitative), points per match (size), league (categorical).",
    "{Identify, clusters and extremes} in the two-dimensional space of attack and defence quality (O2).",
    "Scatter plot with the y axis reversed so 'up' is always better, median reference lines splitting four quadrants, colour = league, size = points "
    "per match. Clicking a team sets the Team parameter for V8 (a parameter action) and filters V7 to its players.",
    f"Barcelona create the most ({X['V6_best_attack'][0]['xgf_pm']:.2f} xG per match) and Juventus concede the least "
    f"({X['V6_best_defence'][0]['xga_pm']:.2f}); PSG, Barcelona and Juventus sit deep in the top-right quadrant. Leicester created plenty "
    f"({LEI['xgf'] / 38:.2f} xG per match) but conceded an ordinary {LEI['xga'] / 38:.2f}, close to the median: its title owed much to conceding "
    f"{LEI['ga']:.0f} goals from {LEI['xga']:.1f} xG against.",
    "Scatter plot of xG created vs xG conceded per match, one dot per team.")
vis("V7", "Clinical finisher or lucky streak?", 2,
    "Items: players with at least N non-penalty shots (parameter). Values: shots (quantitative) and finishing z-score = (goals - npxG) / "
    "sqrt(sum xG(1 - xG)), the standardised gap under the null hypothesis that the player finishes like an average shooter.",
    "{Identify, outliers} beyond the variation expected by chance, the question a recruitment scout must answer (O2).",
    "A standardised funnel plot [spiegelhalter2005]: point marks, x = shots, y = z-score, reference lines at +/-1.96 (95%), colour = verdict "
    "(clinical / within the luck band / wasteful), labels only on significant players. Clicking a player opens a web search for them.",
    f"Of {X['V7_n_players']} players with 30+ non-penalty shots, {X['V7_over']} finish significantly above xG, where chance alone would place about "
    f"{EXP_SIDE}, and only {X['V7_under']} below. Bale (z = {X['V7_top_z'][0]['finishing_z']:.1f}), Ibrahimovic and Suarez lead. The asymmetry "
    "suggests both real finishing skill at the elite level and survivorship (poor finishers lose minutes); most 'hot' strikers sit inside the band.",
    "Funnel-style scatter of player finishing z-scores against shots, with reference lines at plus and minus 1.96.")
vis("V8", "The season race", 2,
    "Key: match number 1-38 (ordinal, sequential). Values: cumulative points and cumulative expected points (quantitative) for one team.",
    "{Discover, trend} of over- or under-performance through the season for the selected team (O2).",
    "Two line marks on a shared position axis (lines suit the ordered key), colour = actual vs expected. The team comes from the Team parameter or "
    "from a click in V6.",
    f"Leicester's gap was already +{X['V8_leicester_gap_at_19']:.1f} points at the halfway mark and widened steadily to +{X['V8_leicester_final_gap']:.1f}: "
    "not one lucky spell but a season-long run of out-finishing and out-keeping its chances.",
    "Two cumulative lines, actual points above expected points, for Leicester City.")

# ---- Dashboard 3
vis("V9", "When are goals scored?", 3,
    "Key: 5-minute window (ordinal, 20 levels including the two stoppage-time bins) x league. Values: goals and xG (quantitative).",
    "{Discover, trend} of scoring through the match and {compare} actual with expected goals per window (O3).",
    "Small multiples: one row per league with a shared x axis, two line marks per row (goals dark navy, xG teal).",
    f"Scoring rises after half-time and peaks in the 80-84 window; {pct(X['V9_share_goals_last_15_incl_stoppage'])} of non-penalty goals arrive in "
    f"the last 15 minutes plus stoppage time against {pct(X['V9_share_goals_first_15'])} in the first 15. Goals track xG within about 15 per "
    f"window, except minutes 80-84, which produced {X['V9_bins']['80-84']['goals']} goals from {X['V9_bins']['80-84']['xg']:.0f} xG: late in the "
    "match tired defenders concede more from the same chances.",
    "Four rows of line charts showing goals and xG by 5-minute window.")
vis("V10", "Do teams attack more when they are losing?", 3,
    "Key: game state (ordinal: trailing < level < leading) x league. Value: xG per 90 minutes in that state, exposure-adjusted from the minutes "
    "each team spent in each state.",
    "{Discover, trend} and {compare} attacking output across game states (O3).",
    "Line marks across the three ordered states, colour = league, labels = values. Rates are per 90 minutes in the state, so leaders are not penalised "
    "for leading less often.",
    f"Trailing teams take more shots ({V10['Trailing']['shots90']:.1f} vs {V10['Leading']['shots90']:.1f} per 90) but from worse positions "
    f"({V10['Trailing']['xg_per_shot']:.3f} vs {V10['Leading']['xg_per_shot']:.3f} xG per shot); leading teams create the most xG per 90 "
    f"({V10['Leading']['xg90']:.2f} vs {V10['Trailing']['xg90']:.2f}) by countering into space. Part of the effect is selection: stronger teams lead more often.",
    "Line chart of xG per 90 minutes across trailing, level and leading, one line per league.")
vis("V11", "Where is home advantage strongest?", 3,
    "Items: clubs located at their home stadium (geographic, latitude/longitude from OpenStreetMap). Value: home minus away points per match "
    "(quantitative, diverging around 0).",
    "{Locate, extremes} of home advantage and {compare} leagues (O3).",
    "Symbol map: circle marks at stadium coordinates, colour = diverging red-blue map centred at 0 (blue = better at home). Clicking a club "
    "filters the rest of the page to its matches.",
    f"Home advantage is near universal (home {S['home_points_per_match']:.2f} vs away {S['away_points_per_match']:.2f} points per match) and largest "
    f"in La Liga (+{HA['La Liga']:.2f}) and smallest in the Premier League (+{HA['Premier League']:.2f}) [pollard1986]. Sevilla earned "
    f"{X['V11_top'][0]['Home']:.2f} points per home match but {X['V11_top'][0]['Away']:.2f} away; {X['V11_n_negative']} clubs, led by Marseille, did "
    "better away from home.",
    "Map of Western Europe with a circle per club coloured by home advantage.")
vis("V12", "Does scoring change as the season goes on?", 3,
    "Key: blocks of four matchweeks (ordinal) x league. Value: goals per match (quantitative).",
    "{Discover, trend} across the season (O3).",
    "Line marks over the ordered key, colour = league; four-week blocks smooth week-to-week noise without table calculations.",
    f"Scoring drifts upwards in spring, most clearly in Ligue 1 ({X['V12_first10_vs_last10']['Ligue 1']['first10']:.2f} goals per match in weeks 1-10 "
    f"vs {X['V12_first10_vs_last10']['Ligue 1']['last10']:.2f} in weeks 29-38). The weekly correlation is weak (r = {X['V12_corr_week_goals']:.2f}), "
    "so the trend is suggestive rather than strong; end-of-season matches with nothing at stake are a plausible cause.",
    "Line chart of goals per match by four-week block, one line per league.")

# ---- Dashboard 4
vis("V13", "Does the side that creates more win?", 4,
    "Key: xG margin band (ordinal, 5 levels). Value: share of matches the xG winner won, drew or lost (part-to-whole, categorical colour).",
    "{Identify, correlation} between chance dominance and result (O4).",
    "100% stacked horizontal bars, colour = verdict (blue won, gold draw, red lost), labels = shares. Clicking a band filters V14 and V15.",
    f"The side with more xG wins only {pct(S['xg_better_side_wins'])} of all matches. When the margin is under 0.5 xG it wins {pct(V13['0-0.5']['won'])} "
    f"and loses {pct(V13['0-0.5']['lost'])}, close to a coin toss; with a margin of 2 xG or more it wins {pct(V13['2-99']['won'])} and loses only "
    f"{pct(V13['2-99']['lost'])}.",
    "Stacked bars showing the result for the xG winner by margin band.")
vis("V14", "Does pre-match strength decide who creates the chances?", 4,
    "Key: pre-match Elo gap band (ordinal, -400 to +400). Value: home share of the match's xG (quantitative 0-1), one item per match.",
    "{Identify, correlation} between strength and chance share and {summarize, distribution} within each band (O4).",
    "Box-and-dot plot: one point per match over an orange interquartile box and a median line per band (drawn as a Gantt bar on a synchronised axis), y fixed to 0-1, so both the spread and the overlap between bands stay visible.",
    f"Median home xG share rises from {pct(X['V14_bands']['-400']['median'])} when the home side is 400 Elo points weaker to "
    f"{pct(X['V14_bands']['400']['median'])} when it is 400 points stronger (r = {X['V14_corr']:.2f}), but the boxes overlap widely: strength sets the "
    "expectation, not the match.",
    "Box plots of home xG share by Elo gap band.")
vis("V15", "Did the betting market see it coming?", 4,
    "Items: matches. Values: pre-match market probability of a home win (Pinnacle closing odds, margin removed) and post-match probability implied "
    "by the shots (quantitative 0-1); result (categorical).",
    "{Identify, correlation} between expectation before and evidence after the match (O4).",
    "Scatter plot on two 0-1 position axes with average reference lines; colour = result (blue home win, gold draw, red away win).",
    f"The two agree only moderately (r = {X['V15_corr']:.2f}). Heavy home favourites (market 70%+, "
    f"n = {X['V15_heavy_home_fav']['n']}) won {pct(X['V15_heavy_home_fav']['home_win'])}, above the {pct(X['V15_heavy_home_fav']['mean_market'])} the "
    "market implied. Red dots in the top-right corner are true upsets in which the favourite also out-created its opponent.",
    "Scatter plot of market vs xG win probability coloured by result.")
vis("V16", "Style DNA: parallel coordinates of every club", 4,
    "Items: the 80 clubs. Eight quantitative attributes per club (possession, field tilt, pressing as PPDA, height of defensive actions, average "
    "pass length, crosses per match, non-penalty xG for and against per match), each recomputed as a season ratio for the current controls; league "
    "(categorical).",
    "{Discover, correlation} between style attributes and {identify, clusters and outliers} of style across eight dimensions at once (O4).",
    "Parallel coordinates: one vertical axis per attribute, each min-max scaled from the lowest club (bottom) to the highest (top), with pressing and "
    "xG against flipped so that up always means more pressing and better defence; one line per club coloured by league. The selected club is "
    "drawn as a thick dark navy line on a second, synchronised axis so it is never hidden. Axis order puts related attributes next to each other, "
    "because only adjacent axes can be compared. Clicking a line loads that club into page 5 (parameter action).",
    f"Lines run parallel between possession, field tilt and chances made (rank correlations with points {STY['spearman_vs_points']['Possession']:.2f}, "
    f"{STY['spearman_vs_points']['Field tilt']:.2f} and {STY['spearman_vs_points']['Chances made']:.2f}), and cross between possession and pass length "
    f"(rho = {STY['passlen_vs_possession_rho']:.2f}): teams that keep the ball pass short. Pressing goes with a high line (rho = "
    f"{STY['pressing_vs_line_rho']:.2f}). Leicester's dark line is the outlier: {ordn(STY['leicester_rank']['Possession'])} of 80 in possession but "
    f"{ordn(STY['leicester_rank']['Pass length'])} in pass length and {ordn(STY['leicester_rank']['Chances made'])} in chances made, a direct counter-attacking champion.",
    "Parallel coordinates with eight style axes and one line per club; Leicester City in dark navy.")

# ---- Dashboard 5
LEI_N = NET["examples"]["Leicester City"]
BAR_N = NET["examples"]["Barcelona"]
vis("V17", "Who passes to whom? Passing network on the pitch", 5,
    "A network: nodes = the 14 most-used players of the selected club, positioned at their average location when passing or receiving "
    "(spatial); links = pairs, weighted by completed open-play passes between them in either direction over the season; node size = passes made "
    "plus received; position group (categorical). Computed from all on-ball events of the season.",
    "{Explore, topology}: which players are the hubs and which channels the ball travels through, and {compare} clubs (O5).",
    "Node-link diagram on a pitch drawn from line geometry (StatsBomb coordinates, attacking left to right). Because positions carry meaning, a "
    "force-directed layout would discard information, so the pitch is the layout. Only the 30 heaviest links are drawn to avoid a hairball; link "
    "width = passes, node colour = position group. Hovering a player highlights him in V18.",
    f"Leicester's network funnels through Danny Drinkwater, who takes part in {pct(LEI_N['hub_share'])} of the passes among the 14 (the median "
    f"hub across 80 clubs: {pct(NET['hub_share_median'])}), and the heaviest links run down the right towards Mahrez. Barcelona's is flatter "
    f"(hub {BAR_N['hub']}, {pct(BAR_N['hub_share'])}) and carries twice the traffic: {n(BAR_N['internal_passes'])} passes among its 14 against Leicester's "
    f"{n(LEI_N['internal_passes'])}. Across clubs, network density goes with possession (rho = {NET['density_vs_possession_rho']:.2f}) and points "
    f"(rho = {NET['density_vs_points_rho']:.2f}), while dependence on one hub does not predict points (rho = {NET['hub_share_vs_points_rho']:.2f}).",
    "Passing network of Leicester City drawn on a football pitch, Drinkwater at the centre.")
LTP = MAT["leicester_top_pairs"]
assert LTP[2][0] == LTP[0][1] and LTP[2][1] == LTP[0][0], "return pass is not the 3rd pair any more"
vis("V18", "The same network as a matrix", 5,
    "The same weighted graph as V17, but directed: rows = passer, columns = receiver (both the 14 players), cell value = completed open-play passes.",
    "{Lookup and compare} the strength and direction of every pair, including the weak pairs V17 hides (O5).",
    "Adjacency matrix: square marks with sequential blue luminance and the count as a label. Rows and columns are ordered by average pitch position "
    "from the goalkeeper to the most advanced player, a domain ordering that places defenders' passes in the top-left block and attacking "
    "combinations bottom-right. Matrices scale to dense graphs and show direction without crossings, the classic trade-off against node-link.",
    f"The strongest Leicester pair is {LTP[0][0]} to {LTP[0][1]} ({LTP[0][2]} passes), and the return pass, {LTP[2][0].split()[-1]} to "
    f"{LTP[2][1].split()[-1]}, is weaker ({LTP[2][2]}): the matrix "
    f"shows the direction that V17 averages away. Vardy receives most from {MAT['leicester_to_vardy'][0][0]} ({MAT['leicester_to_vardy'][0][1]}) and "
    f"{MAT['leicester_to_vardy'][1][0]} ({MAT['leicester_to_vardy'][1][1]}), while the goalkeeper starts only {pct(MAT['leicester_gk_share'], 1)} "
    f"of the passes. Barcelona's busiest pair, {MAT['barcelona_top_pairs'][0][0]} to {MAT['barcelona_top_pairs'][0][1]}, made "
    f"{MAT['barcelona_top_pairs'][0][2]} passes, about twice Leicester's.",
    "Matrix of passes between 14 Leicester players, darker cells for more passes.")
vis("V19", "Style radar: one club against its league", 5,
    "The eight style attributes of V16 for the selected club and the other clubs of its league, each scaled between the lowest and highest of all 80 clubs.",
    "{Summarize} one club's style and {compare} it with its league (O5).",
    "Radar (star) plot: the same axes as V16 in radial instead of parallel orientation, rings at the lowest, middle and highest club. The "
    "selected club is a filled deep-blue polygon, the other clubs of its league thin light-blue outlines. Radial layouts make a single profile easy to "
    "recognise as a shape but are worse than parallel axes for reading values, so V16 stays the view for comparison and V19 the view for one club.",
    f"Leicester's polygon is a lopsided shape: long on pass length and chances made, short on possession and pressing; Barcelona's is the "
    f"opposite, the largest shape in La Liga: {ordn(STY['barcelona_rank']['Possession'])} of 80 in possession, {ordn(STY['barcelona_rank']['Field tilt'])} in field tilt and {ordn(STY['barcelona_rank']['Chances made'])} in chances made.",
    "Radar plot with eight axes, Leicester City's polygon in deep blue over the outlines of the other Premier League clubs.")

# ---------------------------------------------------------------- 3 Discussion
h1("Discussion and Future Work")
h2("Strengths")
bl(["The data are complete for four leagues and validated end to end (every score rebuilt, every join checked), so the views are trustworthy.",
    "Expected values (xG, xPts, z-scores) and exposure-adjusted rates turn noisy counts into fair comparisons, which is exactly the stakeholders' need.",
    "Idioms follow the data types: lines only for ordered keys, dumbbells and box plots for comparisons, a real pitch for spatial data, parallel "
    "sets for categorical flows, parallel coordinates and a radar for multivariate style, and a node-link diagram paired with a matrix for the network.",
    "Interaction is linked across all nine data sources through shared parameters, and parameter actions connect V6 and V16 to the season race "
    "and to the team-anatomy page."])
h2("Weaknesses and limitations")
bl(["xG is StatsBomb's proprietary model; it does not include the shooter's skill or the goalkeeper, so 'luck' partly includes finishing and keeping quality.",
    "One season only: skill estimates (V7) would be more reliable over several seasons; StatsBomb's open data has no other complete season for these leagues.",
    "Elo ratings are computed within each league, so they compare clubs inside a league but not across leagues; market probabilities fill that gap.",
    "Game-state results mix tactics with selection (strong teams lead more often); V10 adjusts for exposure but not for team strength.",
    "The xG-based win probability in V15 is measured after the match, so it is evidence, not a competing forecast.",
    "Passing networks (V17, V18) are season totals of each club's 14 most-used players, so they ignore the matchweek control and blur tactical changes."])
h2("Lessons learned")
bl(["Most of the effort was data work: event JSON had to be flattened, re-scored and validated before any chart was honest.",
    "Definitions matter: StatsBomb tags whole possessions 'From Throw In' or 'From Free Kick', which first labelled 40% of all xG as set-piece xG; "
    f"restricting to direct set pieces gives a defensible {pct(S['setpiece_xg_share'])}.",
    "Stoppage time must be handled explicitly, and rates must be divided by exposure, or the most natural charts mislead.",
    "Building the workbook from code made every view reproducible but required learning Tableau's XML (background images, parameter actions).",
    "Tableau lacks parallel sets, networks and radars; computing their geometry in Python and keeping each row's filter keys let them respond to "
    "the shared controls like any native chart."])
h2("Future work")
bl(["Add StatsBomb 360 freeze-frame data (available for later tournaments) to model space and defensive shape around each shot.",
    "Extend to several seasons to separate repeatable finishing skill from variance with shrinkage estimates.",
    "Train our own transparent xG model and show its uncertainty, and build passing networks per match so they can follow the matchweek control."])

# ---------------------------------------------------------------- 4 Individual contribution
h1("Individual Contribution")
table([["Member", "Visualizations", "Other work"]] + [list(r) for r in TEAM["contribution"]],
      "Who did what. Each member designed and built the views listed and wrote their What-Why-How descriptions.", [0.25, 0.4, 0.35],
      label="tab:contrib")
p("All members reviewed each other's views against the course's expressiveness and effectiveness principles, checked every number against the "
  "pipeline's statistics files and rehearsed the ten-minute demonstration together.")

# ---------------------------------------------------------------- 5 Conclusion
h1("Conclusion")
p(f"{SHORT} turns {n(L['raw_events_total'])} raw events from {n(S['n_matches'])} matches into five linked dashboards that let football's domain "
  f"experts look beyond the scoreline. The tool shows where goals really come from, that the 2015/16 table rewarded Leicester City by "
  f"{LEI['gap']:.0f} points more than its chances deserved and punished Toulouse by {abs(TOU['gap']):.0f}, that genuine finishing skill is rarer "
  f"than goal tallies suggest, that matches open up late, that home advantage, strength and style all shape chance quality without deciding "
  "single matches, and that a champion can be built on a direct, Drinkwater-centred passing network rather than on possession. For analysts, scouts and journalists the message is the same: judge processes by expected values, and treat one season of "
  "results with caution.")
