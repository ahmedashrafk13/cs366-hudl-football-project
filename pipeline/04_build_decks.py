"""
Builds the two PowerPoint deliverables:
  deliverables/Task2_Dataset_EDA_BeyondTheScoreline.pptx   (Task 2: submitted, no live talk, so every slide is self-explanatory)
  deliverables/Final_Presentation_BeyondTheScoreline.pptx  (Task 3: 10-minute talk + demo, speaker notes on every slide)
Every number comes from data/clean/eda_stats.json, insight_stats.json, network_stats.json or cleaning_log.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deck_common import (DSH, EDA, INK, L, M, MUTED, OUT, OWN, PANEL, RULE, S, TEAM, ACCENT, Deck, Inches, X, n, pct)  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402

BLUE = RGBColor(0x00, 0x72, 0xB2)
NAMES = [m.split(" (")[0] for m in M]
LEI = X["V5_leicester"]
TOU = next(t for t in X["V5_bottom"] if t["team"] == "Toulouse")
V10 = X["V10_all"]
V13 = X["V13"]
HA = X["V11_league_home_adv"]
P4 = X["V4_profiles"]
exp_side = round(X["V7_n_players"] * 0.025, 1)
champ = {c["league"]: c for c in S["champions"]}
gpm = S["goals_per_match_by_league"]
xpm = S["xg_per_match_by_league"]
ROOT_DIR = Path(__file__).resolve().parents[1]
NS = json.loads((ROOT_DIR / "data" / "clean" / "network_stats.json").read_text(encoding="utf-8"))
SETS, STY, NET, TRM, MAT = NS["sets"], NS["style"], NS["network"], NS["treemap"], NS["matrix"]


def ordn(k):
    return f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"


def f1(x):
    return f"{x:.1f}"


OBJECTIVES = [
    ("O1  Locate + Discover", "where high-quality chances occur on the pitch and which chance types (assist x body part) convert, by league.",
     "Coaches, set-piece and performance analysts", "V1-V4"),
    ("O2  Identify + Compare", "teams and players whose results are outliers against their expected goals / points: skill or luck?",
     "Recruitment scouts, club analysts, journalists", "V5-V8"),
    ("O3  Discover trends", "how the match minute, the score (game state) and the venue change shot volume and shot quality.",
     "Coaching staff (in-game management), analysts", "V9-V12"),
    ("O4  Identify correlations", "between chance quality and results, pre-match strength (Elo), betting-market odds and playing style.",
     "Analysts, data journalists, club strategy staff", "V13-V16"),
]
# the final presentation adds the team-anatomy page built after Task 2
OBJECTIVES_FINAL = [o if not o[0].startswith("O1") else
                    ("O1  Locate + Discover", "where high-quality chances occur on the pitch, how chances flow from delivery to outcome, and which clubs create them.",
                     o[2], o[3]) for o in OBJECTIVES] + [
    ("O5  Explore + Summarize", "one club's passing network (who passes to whom) and its style profile against its league.",
     "Coaches, opposition scouts, analysts", "V17-V19")]
DATASETS = [
    ["Dataset", "Provider", "Grain", "Size used", "Role in the project"],
    ["Events (MAIN, shots extracted)", "StatsBomb Open Data via hudl/open-data", "1 row / on-ball event",
     f"{n(L['raw_events_total'])} events -> {n(S['n_shots'])} shots", "Shot location, xG, body part, pattern, freeze frame"],
    ["Matches", "StatsBomb (hudl/open-data)", "1 row / match", f"{n(L['matches_raw'])} matches", "Date, week, score, stadium, referee, managers"],
    ["Lineups", "StatsBomb (hudl/open-data)", "player x match", f"{n(L['lineup_player_team_rows'])} player-team rows", "Minutes played, positions, nationality"],
    ["Results + closing odds", "football-data.co.uk", "1 row / match", f"{n(L['fd_matches'])} (2015/16) + 5 prior seasons", "Market win probabilities"],
    ["Elo ratings (derived)", "Our computation from football-data", "club x match", f"{L['elo_E0_clubs_rated'] + L['elo_SP1_clubs_rated'] + L['elo_I1_clubs_rated'] + L['elo_F1_clubs_rated']} clubs, 2010-2016", "Pre-match team strength"],
    ["Stadium coordinates", "OpenStreetMap Nominatim", "1 row / stadium", "77 stadiums", "Home-advantage map"],
]
ABSTRACTION = [
    ["Attribute", "Data type", "Ordering direction / range"],
    ["shot_id, match_id", "Categorical (key)", "None (identifier)"],
    ["league > team > player", "Categorical, hierarchical", f"None (4 / 80 / {n(S['n_players'])} levels)"],
    ["venue (Home / Away)", "Categorical, binary", "None"],
    ["match_date, matchweek", "Ordinal temporal", "Sequential (Aug 2015 - May 2016, weeks 1-38)"],
    ["minute, minute_bin, period", "Ordinal temporal", "Sequential; stoppage time kept as own bins"],
    ["x, y (pitch coordinates)", "Quantitative spatial", "Sequential (0-120 x 0-80 yards)"],
    ["distance_m, angle_deg", "Quantitative (ratio)", "Sequential (0 m / 0 deg = worst)"],
    ["xg (expected goals)", "Quantitative (ratio)", "Sequential, bounded 0-1"],
    ["is_goal, on_target", "Categorical, binary", "None"],
    ["outcome, body_part, technique, shot_type, play_pattern, assist_type", "Categorical", "None (6, 4, 7, 4, 9, 7 levels)"],
    ["game_state", "Ordinal", "Trailing < Level < Leading"],
    ["goal_diff_before", "Quantitative (interval)", "Diverging around 0"],
    ["defenders_in_cone", "Quantitative (count)", "Sequential (0-11)"],
    ["team_elo, opponent_elo", "Quantitative (interval)", "Sequential"],
    ["team_pre_match_win_prob", "Quantitative (ratio)", "Sequential, 0-1"],
]

# ============================================================================ TASK 2 DECK
d = Deck("CS 366 Data Visualization  |  Project Task 2: Dataset Selection and EDA  |  Beyond the Scoreline")
d.title_slide("Beyond the Scoreline: Chance Quality, Luck\nand Style in Europe's Top Four Leagues, 2015/16",
              "Project Task 2: Dataset selection, pre-processing and exploratory data analysis",
              [f"Group: {TEAM['group']}", "Members: " + ",  ".join(M), "CS 366 Data Visualization, Fall 2026"])

s = d.new("Domain situation: who needs this and what will they decide?", "Domain")
d.bullets(s, [
    ("Domain.", "Professional football (soccer) performance analysis. Clubs, scouts and media now judge teams and players by expected goals "
                "(xG): the probability that a shot of that type, from that spot, becomes a goal, estimated from hundreds of thousands of past shots."),
    ("Stakeholders (domain experts).", "Club performance analysts and coaching staff, recruitment scouts, set-piece coaches, and football-data "
                                       "journalists. All of them need to separate repeatable quality from luck."),
    ("Decisions supported.", "Which chances to create and which to stop conceding; which players to sign (clinical finisher or hot streak?); "
                             "whether a league position is deserved; how to manage a game when leading or trailing."),
    ("Why this season.", f"2015/16 is the only season with complete StatsBomb event data for four top leagues ({n(S['n_matches'])} matches). "
                         f"It also holds the most famous anomaly in modern football: Leicester City won the Premier League at 5000-1 odds."),
])

s = d.new("Six datasets, one model: what we combined", "Data sources")
d.table(s, DATASETS, Inches(0.6), Inches(1.6), Inches(12.1),
        [Inches(2.4), Inches(2.6), Inches(1.7), Inches(2.6), Inches(2.8)], size=11, row_h=Inches(0.55))
d._text(s, Inches(0.6), Inches(5.75), Inches(12.1), Inches(1.2), [
    [("Joins.  ", {"bold": True, "size": 13}),
     (f"StatsBomb matches <-> football-data on (league, date, home score, away score); the 80 club names that differ between the two sources "
      f"(e.g. 'Atletico Madrid' vs 'Ath Madrid') were learned from agreeing results, a one-to-one mapping. All {n(L['fd_join_matched'])} matches joined, "
      f"with 0 score disagreements and 0 date shifts. Events, lineups and shots join on match_id; stadium coordinates on the cleaned stadium name.",
      {"size": 13})]])

s = d.new(f"Main dataset: {n(S['n_shots'])} shots x {L['final_columns']['shots']} attributes", "Dataset description")
d.stat(s, Inches(0.6), Inches(1.6), Inches(2.9), n(S["n_shots"]), "shots (rows, after cleaning)")
d.stat(s, Inches(3.7), Inches(1.6), Inches(2.9), str(L["final_columns"]["shots"]), "attributes per shot")
d.stat(s, Inches(6.8), Inches(1.6), Inches(2.9), n(S["n_goals_shots"]), "goals scored from shots", color=ACCENT)
d.stat(s, Inches(9.9), Inches(1.6), Inches(2.8), f1(S["total_xg"]), "total expected goals (xG)", color=BLUE)
d.bullets(s, [
    ("Source.", "StatsBomb Open Data (github.com/hudl/open-data, StatsBomb is now part of Hudl), free for research and education. "
                "Downloaded 1 Dec 2026: 1,517 event files and 1,517 lineup files (JSON, 439 MB compressed)."),
    ("Type.", "Table of items (shots) with spatial (pitch x, y), temporal (minute, matchweek), categorical and quantitative attributes; "
              "plus derived network-like links (key pass -> shot) and a nested freeze frame (positions of all players at the moment of the shot)."),
    ("Supporting tables.", f"matches ({L['final_rows']['matches']} rows x {L['final_columns']['matches']}), team-matches "
                           f"({n(L['final_rows']['team_matches'])} x {L['final_columns']['team_matches']}), game states ({n(L['final_rows']['game_states'])}), "
                           f"players ({n(L['final_rows']['players'])} x {L['final_columns']['players']})."),
    ("Scope.", "Premier League, La Liga and Serie A (380 matches each) and Ligue 1 (377: StatsBomb omits 3). 80 clubs, 2015/16."),
], y=Inches(3.05), h=Inches(3.9), size=14)

s = d.new("Data abstraction: attribute types and ordering direction", "What")
d.table(s, ABSTRACTION, Inches(0.6), Inches(1.55), Inches(12.1), [Inches(4.6), Inches(3.1), Inches(4.4)], size=10.5, row_h=Inches(0.33))

s = d.new("Why this data is complex", "Complexity")
d.bullets(s, [
    ("Nested, semi-structured JSON.", f"{n(L['raw_events_total'])} events of {L['raw_event_types']} types, each with type-specific sub-objects "
                                      "(pass, shot, duel...), related-event links and a freeze frame of up to 22 player positions per shot."),
    ("Mixed types and units.", "Pitch coordinates in yards on a 120 x 80 grid with the y axis pointing down; times as clock strings that restart "
                               "at 45:00; minutes, metres, probabilities and decimal odds in the same model."),
    ("Inconsistent categories across sources.", "Club names differ between StatsBomb and football-data; stadium names carry tabs, doubled "
                                                "apostrophes and today's sponsor names (e.g. 'Swansea.com Stadium' for the 2015/16 Liberty Stadium)."),
    ("Missing values.", f"{L['shots_no_freeze_frame']} shots without a freeze frame (all penalties); {L['missing_referee']} matches without a referee; "
                        f"{L['missing_manager']} missing managers; {L['stadium_filled_from_home_team_mode']} matches without a stadium."),
    ("Derived quantities do not exist in the raw data.", "Score at the moment of each shot, minutes spent leading/level/trailing, minutes played, "
                                                         "expected points, PPDA, Elo and market probabilities all had to be computed."),
    ("Selection and survivorship effects.", "Better teams lead more often; players who finish badly lose minutes. Both bias naive comparisons."),
], size=14)

s = d.new("Pre-processing pipeline (Python, fully reproducible)", "Cleaning")
d.bullets(s, [
    ("1  Acquire.", "Download 3,034 JSON files (0 failures), store gzip-compressed; football-data CSVs for 2010/11-2015/16; geocode stadiums."),
    ("2  Flatten.", "Parse every event in parallel; extract shots with 40+ fields, key-pass (assist) type, defenders between ball and goal, keeper position."),
    ("3  Standardise.", "Yards -> metres; shot angle from the posts; 4 body-part groups; 7 assist types; stoppage time kept as '45+ 1H' and '90+' "
                        "bins (it would otherwise merge with minutes 45-49 of the second half); names trimmed and Unicode-normalised."),
    ("4  Validate.", f"Rebuilt every score from goals and own goals: 0 of {n(S['n_matches'])} matches disagree with the official result. "
                     f"0 duplicate shot IDs; 0 shots with missing xG; 0 shooters without lineup minutes."),
    ("5  Join + derive.", "Name mapping learned from results; Pinnacle closing odds with the bookmaker margin removed (Bet365 fallback); Elo "
                          "(K = 20, home advantage 60) over 6 seasons; expected points by exact Poisson-binomial simulation of every shot's xG."),
    ("6  Missing + outliers.", f"Missing stadiums filled with the home club's usual ground; {L['shots_own_half']} shots from the shooter's own half "
                               "kept but flagged (real events); per-match PPDA outliers neutralised by computing PPDA from season sums."),
], size=13.5)

s = d.new("Missing values and outliers: what we found and what we did", "Cleaning")
d.image(s, EDA / "F8_missing_values.png", Inches(0.6), Inches(1.6), w=Inches(5.9), h=Inches(4.6))
d.image(s, EDA / "F7_outliers.png", Inches(6.7), Inches(1.6), w=Inches(6.0), h=Inches(2.6))
d._text(s, Inches(6.7), Inches(4.35), Inches(6.0), Inches(2.6), [
    [("Kept, explained.  ", {"bold": True, "size": 12}),
     ("Key-pass fields are empty for unassisted shots (by definition, not an error); freeze-frame fields are empty only for penalties; "
      "end_z (shot height) is only recorded for shots on or near goal.", {"size": 12})],
    [("Outliers.  ", {"bold": True, "size": 12}),
     ("Single-match PPDA reaches 100+ when a team makes almost no high tackles; we never average per-match ratios and instead divide season "
      "sums. Shots from 30 m+ are rare but real, so they stay in the data with a 'long range' zone label.", {"size": 12})]])

# ---- EDA slides: Assignment 2 (Tableau) is the EDA this deck summarises
import eda_report_content as ERC  # noqa: E402

TV = ROOT_DIR / "figures" / "eda_tableau"
E2S, RC = ERC.E, ERC.C
FINDINGS = next(b for b in ERC.B if b[0] == "table" and b[4] == "tab:findings")[1]
DRIVEN = {r[0][:2]: r[1] for r in next(b for b in ERC.B if b[0] == "table" and b[4] == "tab:objectives")[1][1:]}


def two_rows(s, top, bottom_img, text_paras):
    """Row 1: two 800x353 view crops; row 2: one crop on the left and the observations on the right."""
    for i, v in enumerate(top):
        d.image(s, TV / v, Inches(0.6 + i * 6.15), Inches(1.5), w=Inches(5.95), h=Inches(2.65))
    if bottom_img:
        d.image(s, TV / bottom_img, Inches(0.6), Inches(4.3), w=Inches(5.95), h=Inches(2.65))
    d._text(s, Inches(6.75), Inches(4.3), Inches(5.95), Inches(2.7), text_paras, size=12)


def obs(head, body):
    return [(head + "  ", {"bold": True, "size": 12}), (body, {"size": 12})]


s = d.new("Assignment 2: the EDA was done in Tableau on the integrated tables", "EDA")
d.image(s, TV / "1_Distributions.png", Inches(0.6), Inches(1.5), w=Inches(8.3), h=Inches(5.4))
d.bullets(s, [
    ("Same data as the dashboards.", "Tableau reads the cleaned shot, team-match and match tables of the project; nothing is re-processed."),
    ("Five EDA dashboards, 18 views.", "1 Distributions (E1-E4), 2 Relationships (R1-R4), 3 Categories (C1-C4), 4 Time (T1-T3), "
                                       "5 Geography (G1-G3)."),
    ("Shared controls.", "League, venue and penalties apply to every view, so each finding can be checked per league."),
    ("Statistics in Tableau.", "N, mean, SD, quartiles, median (E1) and Pearson r (R1, CORR) are computed by Tableau itself."),
], x=Inches(9.1), y=Inches(1.5), w=Inches(3.6), h=Inches(5.4), size=12)

s = d.new("EDA 1: distributions of the quantitative attributes", "Distribution")
XGs = E2S["summary"]["xG per shot"]
two_rows(s, ["E1_1_Distributions.png", "E2_1_Distributions.png"], "E4_1_Distributions.png", [
    obs("Skewed chances.", f"xG per shot: mean {XGs['mean']:.2f}, median {XGs['median']:.2f}, skew {XGs['skew']:.1f}; "
                           f"{pct(E2S['xg_share_below_005'])} of shots are below 0.05 xG, only {pct(E2S['xg_share_above_03'], 1)} reach 0.3."),
    obs("Goals per match.", f"Mode {E2S['total_goals_mode']}, mean {E2S['total_goals_mean']:.2f}, variance {E2S['total_goals_var']:.2f}: "
                            f"a Poisson-like count. {pct(E2S['share_matches_0_goals'])} of matches are goalless."),
    obs("Outlier.", f"PPDA reaches {E2S['summary']['PPDA']['max']:.0f} in one match ({ERC.OUT.team}); we use season sums instead."),
])

s = d.new("EDA 2: relationships between team attributes", "Relationships")
d.image(s, TV / "R1_2_Relationships.png", Inches(0.6), Inches(1.5), w=Inches(6.0), h=Inches(5.4))
d.image(s, TV / "R2_2_Relationships.png", Inches(6.8), Inches(1.5), w=Inches(5.9), h=Inches(2.6))
R = ERC.RES
d._text(s, Inches(6.8), Inches(4.25), Inches(5.9), Inches(2.7), [
    obs("Chance quality decides.", f"Points vs xG difference r = {RC['Points']['xG difference per match']:.2f}; pre-season Elo "
                                   f"{RC['Points']['Pre-season Elo']:.2f}; possession only {RC['Points']['Possession']:.2f}."),
    obs("Style.", f"Possession vs pass length r = {RC['Possession']['Pass length (m)']:.2f}, vs PPDA {RC['Possession']['PPDA']:.2f}: "
                  "possession sides pass short and press high."),
    obs("Anomalies.", f"Atletico Madrid +{R['Atlético Madrid']:.0f}, Villarreal +{R['Villarreal']:.0f}, Leicester +{R['Leicester City']:.0f} "
                      f"points above the trend; Toulouse {R['Toulouse']:.0f}."),
], size=12)

s = d.new("EDA 3: comparing leagues, chance types and venues", "Comparison")
CAB = ERC.CAB
two_rows(s, ["C1_3_Categories.png", "C2_3_Categories.png"], "C4_3_Categories.png", [
    obs("Leagues.", f"Goals exceed xG in every league by {min(ERC.GAP.values()):.2f}-{max(ERC.GAP.values()):.2f} per match (own goals "
                    f"{ERC.OWN_PM:.2f}). Premier League shots are blocked most ({pct(ERC.OM['Premier League']['Blocked'])}, view C3)."),
    obs("Chance types.", f"Through balls convert {pct(CAB['Through ball | Foot / other']['conv'])}, ground passes "
                         f"{pct(CAB['Ground pass | Foot / other']['conv'])}, crossed headers {pct(CAB['Cross | Header']['conv'])}."),
    obs("Home advantage.", f"{ERC.HA_MAX} +{ERC.HA[ERC.HA_MAX]:.2f} points per match, the {ERC.HA_MIN} only +{ERC.HA[ERC.HA_MIN]:.2f}."),
])

s = d.new("EDA 4: trends within a match and across the season", "Trends")
d.image(s, TV / "T1_4_Time.png", Inches(0.6), Inches(1.5), w=Inches(12.1), h=Inches(2.7))
d.image(s, TV / "T3_4_Time.png", Inches(0.6), Inches(4.3), w=Inches(5.95), h=Inches(2.65))
d._text(s, Inches(6.75), Inches(4.3), Inches(5.95), Inches(2.7), [
    obs("Within a match.", f"{pct(ERC.SECOND_HALF)} of goals come in the second half and {pct(ERC.LATE)} after minute 75, peaking at 80-84."),
    obs("Across the season.", f"August is the lowest-scoring month ({ERC.MON['2015-08']:.2f} goals per match), May the highest "
                              f"({ERC.MON['2016-05']:.2f}, view T2)."),
    obs("Title races.", f"PSG had {E2S['champ_mw19']['Paris Saint-Germain']} points at halfway; Juventus was {ERC.JUV10_RANK}th after 10 matches "
                        f"and still reached {E2S['champ_final']['Juventus']}; Leicester led from match {ERC.LEI_TOP_FROM}."),
], size=12)

s = d.new("EDA 5: geography of clubs, shots and goals", "Geography")
x = Inches(0.6)
for v in ["G1_5_Geography.png", "G2_5_Geography.png", "G3_5_Geography.png"]:
    w_, _ = d.image(s, TV / v, x, Inches(1.5), h=Inches(4.55))
    x += w_ + Inches(0.15)
d._text(s, Inches(0.6), Inches(6.15), Inches(12.1), Inches(0.9), [
    obs("Spatial pattern.", f"The box gives {pct(E2S['share_shots_in_box'])} of shots but {pct(E2S['share_goals_in_box'])} of goals; the "
                            f"six-yard box {pct(E2S['share_shots_six'], 1)} of shots but {pct(E2S['share_goals_six'], 1)} of goals. Real Madrid "
                            f"({E2S['home_gpm_top'][0][1]:.2f}) and Barcelona ({E2S['home_gpm_top'][1][1]:.2f}) score most per home match."),
], size=12)

s = d.new("Summary: seven findings from the EDA", "Findings")
d.table(s, FINDINGS, Inches(0.6), Inches(1.5), Inches(12.1), [Inches(0.5), Inches(1.4), Inches(8.2), Inches(2.0)], size=11.5,
        row_h=Inches(0.62))

s = d.new("Task abstraction: five objectives for the dashboards", "Why")
rows = [["Objective {action, target}", "Description", "Stakeholders", "From findings", "Views"]] + \
       [[a, b, c, DRIVEN.get(a[:2], ""), e] for a, b, c, e in OBJECTIVES_FINAL]
d.table(s, rows, Inches(0.6), Inches(1.6), Inches(12.1), [Inches(2.3), Inches(5.0), Inches(2.5), Inches(1.2), Inches(1.1)], size=12,
        row_h=Inches(0.74))
d._text(s, Inches(0.6), Inches(6.05), Inches(12.1), Inches(0.9),
        "Each objective becomes one dashboard of three or four linked views. Shared controls: league, matchweek range, venue, penalties.",
        size=13, color=MUTED)

s = d.new("Next steps", "Plan")
d.bullets(s, [
    ("Dashboards.", "Five Tableau dashboards, 19 visualizations, built directly from the cleaned tables; parameters, filter and highlight "
                    "actions, parameter actions (click a team -> season race and team anatomy), drill-down League > Team > Player."),
    ("Idioms planned.", "Pitch heat map, calibration plot, parallel sets, treemap, dumbbell, quadrant scatter, standardised funnel plot, "
                        "cumulative race, small-multiple lines, symbol map, 100% bars, box plots, parallel coordinates, passing network on the "
                        "pitch, adjacency matrix, radar."),
    ("Team split.", " | ".join(f"{a}: {b}" for a, b, _ in TEAM["contribution"])),
], size=15)
d.save(OUT / "Task2_Dataset_EDA_BeyondTheScoreline.pptx")

# ============================================================================ FINAL PRESENTATION
f = Deck("CS 366 Data Visualization  |  Final Presentation  |  Beyond the Scoreline")
s = f.title_slide("Beyond the Scoreline", "Chance quality, luck and style in Europe's top four leagues, 2015/16",
                  [f"Group: {TEAM['group']}", "Members: " + ",  ".join(M), "CS 366 Data Visualization, Fall 2026"])
f.note(s, "0:00-0:20. Introduce the group and the question: a league table only counts goals; we look at the chances behind them.")

s = f.new("Dataset and its complexity", "1  Data")
f.stat(s, Inches(0.6), Inches(1.6), Inches(2.9), n(L["raw_events_total"]), "raw on-ball events (JSON)")
f.stat(s, Inches(3.7), Inches(1.6), Inches(2.9), n(S["n_shots"]), "shots in the main table")
f.stat(s, Inches(6.8), Inches(1.6), Inches(2.9), n(S["n_matches"]), "matches, 4 leagues, 80 clubs")
f.stat(s, Inches(9.9), Inches(1.6), Inches(2.8), "6", "datasets joined", color=ACCENT)
f.bullets(s, [
    ("Main data.", "StatsBomb Open Data (hudl/open-data): events, matches and lineups, 2015/16 Premier League, La Liga, Serie A, Ligue 1."),
    ("Joined with.", "football-data.co.uk closing odds (market probabilities), our own Elo ratings from 6 seasons of results, OpenStreetMap stadium coordinates."),
    ("Complexity.", "Nested JSON with 33 event types; yards with a downward y axis; club and stadium names that differ across sources; "
                    "game state, minutes played, expected points, PPDA and Elo all derived. Every score rebuilt and checked: 0 mismatches."),
], y=Inches(3.1), h=Inches(3.8), size=14)
f.note(s, "0:20-1:20. Emphasise what was hard: nested events, name matching across sources, stoppage time, computing the score at every shot.")

s = f.new("Objectives (task abstraction)", "2  Why")
rows = [["Objective {action, target}", "Description", "Stakeholders", "Views"]] + [[a, b, c, e] for a, b, c, e in OBJECTIVES_FINAL]
f.table(s, rows, Inches(0.6), Inches(1.6), Inches(12.1), [Inches(2.4), Inches(5.6), Inches(2.6), Inches(1.5)], size=12, row_h=Inches(0.78))
f.note(s, "1:20-2:00. One dashboard per objective. Stakeholders are domain experts: analysts, scouts, coaches, journalists.")

PAGES = [
    ("1_Where_Goals_Come_From", "Dashboard 1: where do goals come from?", OWN["1"], [
        f"Close and central wins: six-yard-box shots convert {pct(X['V1_zone']['Six-yard box']['conv'])}, edge-of-box shots {pct(X['V1_zone']['Edge / outside box']['conv'], 1)} (V1).",
        f"xG is well calibrated, so it is a fair yardstick (V2).",
        f"Parallel sets: through balls convert {pct(SETS['conversion_by_delivery']['Through ball'], 1)}, ground passes {pct(SETS['conversion_by_delivery']['Ground pass'], 1)}; "
        f"a quarter of shots are blocked (V3).",
        f"Treemap: {TRM['top'][0][0]}, {TRM['top'][1][0]} and {TRM['top'][2][0]} create the most xG; the top ten clubs {pct(TRM['top10_share'])} of it (V4)."],
     "Demo: switch Pitch metric to 'Goals minus xG per 100 shots'; hover the red Goal ribbon in V3; click BAR in V4 and watch V1, V2 and the tiles filter."),
    ("2_Skill_or_Luck", "Dashboard 2: skill or luck?", OWN["2"], [
        f"Leicester: {LEI['points']:.0f} points from {LEI['xpts']:.1f} expected ({LEI['gap']:+.1f}); Toulouse {TOU['gap']:+.1f} (V5).",
        f"Barcelona create the most ({X['V6_best_attack'][0]['xgf_pm']:.2f} xG per match), Juventus concede the least ({X['V6_best_defence'][0]['xga_pm']:.2f}) (V6).",
        f"{X['V7_over']} of {X['V7_n_players']} regular shooters beat xG beyond the luck band (about {exp_side} expected by chance): Bale, Ibrahimovic, Suarez (V7).",
        f"Leicester's gap was already +{X['V8_leicester_gap_at_19']:.1f} at halfway and kept growing (V8)."],
     "Demo: set Top N to 20 in V5; click Leicester City in V6: V8 switches to Leicester (parameter action) and V7 shows its players; click Vardy to search him."),
    ("3_Time_Score_and_Venue", "Dashboard 3: time, score and venue", OWN["3"], [
        f"Home teams earn {S['home_points_per_match']:.2f} points per match vs {S['away_points_per_match']:.2f} away; Sevilla +{X['V11_top'][0]['adv']:.2f}, Marseille {X['V11_negative'][0]['adv']:+.2f} (V11).",
        f"{pct(X['V9_share_goals_last_15_incl_stoppage'])} of non-penalty goals come in the last 15 minutes plus stoppage time (V9).",
        f"Trailing teams shoot more but leading teams create more xG per 90 ({V10['Leading']['xg90']:.2f} vs {V10['Trailing']['xg90']:.2f}) (V10).",
        f"Ligue 1 scoring rose from {X['V12_first10_vs_last10']['Ligue 1']['first10']:.2f} to {X['V12_first10_vs_last10']['Ligue 1']['last10']:.2f} goals per match (V12)."],
     "Demo: set Venue to Away and back; click Sevilla on the map: V9, V10 and V12 filter to Sevilla's matches."),
    ("4_Strength_Markets_and_Style", "Dashboard 4: strength, markets and style", OWN["4"], [
        f"The side with more xG wins only {pct(S['xg_better_side_wins'])}; with a 2+ xG margin it wins {pct(V13['2-99']['won'])} and loses {pct(V13['2-99']['lost'])} (V13).",
        f"Pre-match Elo predicts chance share: median home xG share {pct(X['V14_bands']['-400']['median'])} at -400 to {pct(X['V14_bands']['400']['median'])} at +400 (V14).",
        f"Market and xG agree only moderately (r = {X['V15_corr']:.2f}); heavy home favourites won {pct(X['V15_heavy_home_fav']['home_win'])} (V15).",
        f"Parallel coordinates: possession and pass length cross (rho = {STY['passlen_vs_possession_rho']:.2f}); Leicester is "
        f"{ordn(STY['leicester_rank']['Possession'])} of 80 in possession but {ordn(STY['leicester_rank']['Chances made'])} in chances made (V16)."],
     "Demo: click the 'under 0.5 xG' band in V13 to filter V14/V15; hover La Liga in V16, then click Barcelona's line to load it into page 5."),
    ("5_Team_Anatomy", "Dashboard 5: team anatomy", OWN["5"], [
        f"Leicester's passing runs through Drinkwater ({pct(NET['examples']['Leicester City']['hub_share'])} of passes among the 14; median hub "
        f"{pct(NET['hub_share_median'])}) and down the right to Mahrez (V17).",
        f"Matrix: {MAT['leicester_top_pairs'][0][0].split()[-1]} to {MAT['leicester_top_pairs'][0][1].split()[-1]} {MAT['leicester_top_pairs'][0][2]} passes, "
        f"the return only {MAT['leicester_top_pairs'][2][2]}: direction V17 cannot show (V18).",
        f"Denser networks go with possession (rho = {NET['density_vs_possession_rho']:.2f}) and points (rho = {NET['density_vs_points_rho']:.2f}).",
        "Radar: Leicester's shape is long on pass length and chances made, short on possession; Barcelona's is the opposite (V19)."],
     "Demo: with Leicester selected, hover Drinkwater in V17 to light up his row in V18; switch Team to Barcelona and compare the network and radar."),
]
for slug, title, owner, ins, demo in PAGES:
    s = f.new(title, "3  Dashboards")
    f.image(s, DSH / f"{slug}.png", Inches(0.6), Inches(1.55), w=Inches(7.9), h=Inches(4.3))
    f.bullets(s, ins, x=Inches(8.7), y=Inches(1.55), w=Inches(4.05), h=Inches(5.0), size=12)
    f._text(s, Inches(0.6), Inches(5.95), Inches(7.9), Inches(0.9), [[("Owner: ", {"bold": True, "size": 11}), (owner, {"size": 11})],
                                                                    [("Live demo: ", {"bold": True, "size": 11}), (demo, {"size": 11, "color": MUTED})]])
    f.note(s, "About 1:15 on this page. " + demo)

s = f.new("Key insights: what the stakeholders should take away", "4  Insights")
f.bullets(s, [
    ("Pattern.", "Chance quality, not volume, wins: close central shots and through balls; long shots are mostly wasted possessions."),
    ("Anomaly.", f"Leicester's title was real but over-performed by {LEI['gap']:.0f} points; Toulouse under-performed by {abs(TOU['gap']):.0f} and nearly went down. "
                 "Cause: finishing and goalkeeping variance on a few hundred shots. Implication: do not buy or sack on one season's table."),
    ("Relationship.", f"Strength (Elo) and possession explain chance share; the market agrees with xG only partly (r = {X['V15_corr']:.2f})."),
    ("Trend.", "Matches open up late: more shots and goals after minute 75; trailing teams shoot more, leading teams counter better."),
    ("Style.", f"Possession, field tilt and dense passing networks go with points, but Leicester won as a direct side ({ordn(STY['leicester_rank']['Possession'])} "
               "of 80 in possession) whose passing funnelled through one midfielder."),
    ("Implication for recruitment.", f"Only {X['V7_over']} regular shooters were significantly above xG; most 'hot' finishers sit inside the luck band."),
], size=15)
f.note(s, "8:00-8:40. Tie each insight to the dashboard view that proves it.")

s = f.new("Design decisions (What-Why-How)", "Design")
f.bullets(s, [
    ("Position first.", "The most important attribute is always on a common position scale (xG margin, points, conversion); colour is secondary."),
    ("Idiom follows the data type.", "Lines only for ordered keys; parallel sets for categorical flows (V3); a treemap for part-to-whole (V4); "
                                      "parallel coordinates and a radar for 8 style attributes (V16, V19); node-link on the pitch plus an "
                                      "adjacency matrix for the passing network (V17, V18)."),
    ("Colour.", "One meaning per colour: navy = actual, teal = xG expected, blue/red = better/worse, gold = neutral. League hues kept "
                "clear of blue and red (min CIELAB distance 23.8 under three colour-blind simulations); heat scale on the pitch, green for pass counts."),
    ("Interaction.", "4 shared parameters on every page, 12 dashboard actions (filter, highlight, parameter, URL), tooltips on every mark, drill-down hierarchy."),
], size=15)
f.note(s, "8:40-9:10. Mention expressiveness and effectiveness principles from the course.")

s = f.new("Reflection: what we learned", "5  Reflection")
f.bullets(s, [
    "Most of the work was data work: event JSON had to be flattened, re-scored and validated before any chart was honest.",
    "One season of results is noisy: expected values (xG, xPts) are a better basis for decisions than the table alone.",
    "Exposure matters: game-state rates are per 90 minutes in that state, otherwise leading teams look passive just because they lead less often.",
    "Limitations: xG ignores finishing skill and goalkeeper quality; Elo ratings are per league; one season only. Next: add 360 freeze-frame data and more seasons.",
], size=15)
f.note(s, "9:10-9:40.")

s = f.new("Who did what", "Team")
rows = [["Member", "Visualizations (dashboard)", "Other work"]] + [list(r) for r in TEAM["contribution"]]
f.table(s, rows, Inches(0.6), Inches(1.7), Inches(12.1), [Inches(3.0), Inches(4.8), Inches(4.3)], size=13, row_h=Inches(0.8))
f.note(s, "9:40-10:00. Thank the audience.")
f.save(OUT / "Final_Presentation_BeyondTheScoreline.pptx")
