"""
Builds the Tableau workbook "Beyond_the_Scoreline.twbx" from the cleaned tables.

  Kick-off                          purpose, team sheet of the five tabs, how to use, data sources, team
  Chances           (Ahmed)         C1-C4  shots
  Luck              (Muhammad)      L1-L4  team matches, players
  Match Situation   (Zaid)          S1-S4  shots, game states, team matches
  Markets & Style   (all)           M1-M4  matches, team style
  Club Lab          (all)           A1-A3  passing network, pass matrix, style radar

Football look (deliberately unlike the Storm Toll project): a thin pitch-green rule and a gold tab tag instead of a dark title band,
named tabs instead of numbered pages, and letter view codes per tab.

Global parameters shared by every page: League, From/To matchweek, Venue, Penalties.
Page parameters: pitch metric (D1), team + minimum shots + Top N (D2), team (D4, D5).
Expert idioms (Lectures 15-22): C3 parallel sets, C4 treemap, M4 parallel coordinates, A1 node-link network on the pitch,
A2 adjacency matrix, A3 radial (radar) layout. Their geometry comes from 01c_expert_tables.py.
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import twb_builder  # noqa: E402
from twb_builder import (Col, Dash, DataSource, F, Pane, Param, Sheet, filter_action, highlight_action, package,
                         param_action, run, url_action, workbook_xml)

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
TAB = CLEAN / "tableau"
TAB.mkdir(exist_ok=True)
OUTDIR = ROOT / "deliverables"
OUTDIR.mkdir(exist_ok=True)
ACTIVE = sys.argv[1] if len(sys.argv) > 1 else "Kick-off"
OUTNAME = sys.argv[2] if len(sys.argv) > 2 else "Beyond_the_Scoreline"
TEAM = json.loads((ROOT / "team.json").read_text())
OWN = TEAM["owners"]
STATS = json.loads((CLEAN / "eda_stats.json").read_text()) if (CLEAN / "eda_stats.json").exists() else {}

# Colour system (one meaning per colour across all five pages):
#   ink            = what actually happened (goals, points, the selected club)
#   teal           = what the xG model expected;  gold = neutral (draw, inside the luck band)
#   blue vs red    = diverging good vs bad for the side in question (won/lost, home/away, clinical/wasteful)
#   4 league hues  = league only; chosen to stay clear of blue and red (min CIELAB distance 23.8 under 3 CVD simulations)
#   header         = deep pitch green
INK, MUTED, RED, BLUE = "#1f2a37", "#5f6b7a", "#b2182b", "#2166ac"
EXPECTED, NEUTRAL = "#0f9d8f", "#e9b949"      # teal = what xG expected; gold = neutral (draw, inside the luck band)
HDR, HDR_SUB, PAGE_BG, STRIP_BG = "#14342b", "#c5d6cc", "#eef5f0", "#ffffff"
LEAGUE_COLORS = {"Premier League": "#5e3c99", "La Liga": "#a86b00", "Serie A": "#1e6b3a", "Ligue 1": "#c2307e"}
LEAGUES = list(LEAGUE_COLORS)
KIND_COLORS = {"Actual points": INK, "Expected points": EXPECTED}
OUTCOME_COLORS = {"xG winner won": BLUE, "Draw": NEUTRAL, "xG winner lost": RED}
RESULT_COLORS = {"Home win": BLUE, "Draw": NEUTRAL, "Away win": RED}
FIN_COLORS = {"Clinical (z > 1.96)": BLUE, "Within the luck band": NEUTRAL, "Wasteful (z < -1.96)": RED}
STATE_COLORS = {"Trailing": RED, "Level": NEUTRAL, "Leading": BLUE}
SHOT_OUT_COLORS = {"Goal": "#d62828", "Saved": "#2a6f97", "Blocked": "#f4a261", "Off target": "#9d84c6"}
POS_COLORS = {"Goalkeeper": "#e9b949", "Defender": "#2f6db0", "Midfielder": "#0f9d8f", "Forward": "#d62828"}
SEL_COLOR = INK
twb_builder.CUSTOM_PALETTES.update({
    "Shot heat": ("ordered-sequential", ["#fff5d9", "#fbd38a", "#f29e4c", "#d4582d", "#9e2a1e", "#5c1414"]),
    "Pitch green": ("ordered-sequential", ["#eef4ef", "#b9d6c3", "#6fa886", "#2f7553", "#14342b"]),
    "Away red - home blue": ("ordered-diverging", [RED, "#e7a59c", "#f2f2f0", "#9ec3e0", BLUE]),
})
NL = "\n"

# ---------------------------------------------------------------------------
# Tableau copies of the clean tables
# ---------------------------------------------------------------------------
CLUB_CODES = {  # broadcast-style 3-letter codes, used to label the small boxes of the C4 treemap
    "Athletic Club": "ATH", "Atlético Madrid": "ATM", "Barcelona": "BAR", "Celta Vigo": "CEL", "Eibar": "EIB", "Espanyol": "ESP",
    "Getafe": "GET", "Granada": "GRA", "Las Palmas": "LPA", "Levante UD": "LEV", "Málaga": "MAL", "RC Deportivo La Coruña": "DEP",
    "Rayo Vallecano": "RAY", "Real Betis": "BET", "Real Madrid": "RMA", "Real Sociedad": "RSO", "Sevilla": "SEV",
    "Sporting Gijón": "SPO", "Valencia": "VAL", "Villarreal": "VIL",
    "AS Monaco": "MON", "Angers": "ANG", "Bastia": "BAS", "Bordeaux": "BOR", "Gazélec Ajaccio": "GFC", "Guingamp": "GUI",
    "Lille": "LIL", "Lorient": "LOR", "Lyon": "LYO", "Montpellier": "MTP", "Nantes": "NAN", "OGC Nice": "NIC",
    "Olympique de Marseille": "OM", "Paris Saint-Germain": "PSG", "Rennes": "REN", "Saint-Étienne": "STE",
    "Stade Malherbe Caen": "CAE", "Stade de Reims": "REI", "Toulouse": "TOU", "Troyes": "TRO",
    "AFC Bournemouth": "BOU", "Arsenal": "ARS", "Aston Villa": "AVL", "Chelsea": "CHE", "Crystal Palace": "CRY", "Everton": "EVE",
    "Leicester City": "LEI", "Liverpool": "LIV", "Manchester City": "MCI", "Manchester United": "MUN", "Newcastle United": "NEW",
    "Norwich City": "NOR", "Southampton": "SOU", "Stoke City": "STK", "Sunderland": "SUN", "Swansea City": "SWA",
    "Tottenham Hotspur": "TOT", "Watford": "WAT", "West Bromwich Albion": "WBA", "West Ham United": "WHU",
    "AC Milan": "MIL", "AS Roma": "ROM", "Atalanta": "ATA", "Bologna": "BOL", "Carpi": "CAR", "Chievo": "CHI", "Empoli": "EMP",
    "Fiorentina": "FIO", "Frosinone": "FRO", "Genoa": "GEN", "Hellas Verona": "VER", "Inter Milan": "INT", "Juventus": "JUV",
    "Lazio": "LAZ", "Napoli": "NAP", "Palermo": "PAL", "Sampdoria": "SAM", "Sassuolo": "SAS", "Torino": "TOR", "Udinese": "UDI",
}
S = pd.read_csv(CLEAN / "shots.csv")
S["team_code"] = S.team.map(CLUB_CODES)
assert S.team_code.notna().all(), sorted(S[S.team_code.isna()].team.unique())
S.to_csv(TAB / "shots.csv", index=False)
TMdf = pd.read_csv(CLEAN / "team_matches.csv")
TMdf.to_csv(TAB / "team_matches.csv", index=False)
long = pd.concat([TMdf.assign(kind="Actual points", value=TMdf.points), TMdf.assign(kind="Expected points", value=TMdf.xpts)])
long[["match_id", "league", "matchweek", "team", "venue", "kind", "value"]].to_csv(TAB / "points_long.csv", index=False)
pd.read_csv(CLEAN / "matches.csv").to_csv(TAB / "matches.csv", index=False)
pd.read_csv(CLEAN / "players.csv").to_csv(TAB / "players.csv", index=False)
pd.read_csv(CLEAN / "game_states.csv").to_csv(TAB / "game_states.csv", index=False)
for _f in ("shot_sets.csv", "style_long.csv", "pass_network.csv"):      # written by 01c_expert_tables.py
    pd.read_csv(CLEAN / _f).to_csv(TAB / _f, index=False)
NSTATS = json.loads((CLEAN / "network_stats.json").read_text()) if (CLEAN / "network_stats.json").exists() else {}
TEAMS = sorted(TMdf.team.unique())

CAP = {"xg": "xG", "npxg": "npxG", "xa": "xA", "xpts": "xPts", "ppda": "PPDA", "elo": "Elo", "id": "ID", "pct": "%",
       "m": "(m)", "gk": "GK", "mkt": "market", "pin": "Pinnacle", "b365": "Bet365", "np": "non-penalty", "fd": "FD"}


def caption(name):
    words = name.split("_")
    out = [CAP.get(w, w) for w in words]
    s = " ".join(out)
    return s[:1].upper() + s[1:]


def read_cols(csv, str_cols=(), date_cols=()):
    df = pd.read_csv(TAB / csv, nrows=8000, dtype={c: str for c in str_cols}, low_memory=False)
    cols = []
    for c in df.columns:
        if c in date_cols:
            dt = "date"
        elif c in str_cols or not pd.api.types.is_numeric_dtype(df[c]) or pd.api.types.is_bool_dtype(df[c]):
            dt = "string"
        elif pd.api.types.is_integer_dtype(df[c]):
            dt = "integer"
        else:
            dt = "real"
        cols.append(Col(c, dt, role="dimension" if dt in ("string", "date") else "measure",
                        type="nominal" if dt == "string" else ("ordinal" if dt == "date" else "quantitative"),
                        caption=caption(c)))
    return cols


def dimify(ds, names, type_="ordinal"):
    for n in names:
        c = ds.cols[n]
        c.role, c.type = "dimension", type_


# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------
P = {
    "Parameter 1": Param("Parameter 1", "League", "string", "All", members=["All"] + LEAGUES),
    "Parameter 2": Param("Parameter 2", "From matchweek", "integer", 1, rng=(1, 38, 1), fmt="*0"),
    "Parameter 3": Param("Parameter 3", "To matchweek", "integer", 38, rng=(1, 38, 1), fmt="*0"),
    "Parameter 4": Param("Parameter 4", "Venue", "string", "All", members=["All", "Home", "Away"]),
    "Parameter 5": Param("Parameter 5", "Penalties", "string", "Exclude penalties", members=["Exclude penalties", "Include penalties"]),
    "Parameter 6": Param("Parameter 6", "Pitch metric", "string", "Conversion rate",
                         members=["Conversion rate", "Shots", "xG per shot", "Goals minus xG per 100 shots"]),
    "Parameter 7": Param("Parameter 7", "Team (season race)", "string", "Leicester City", members=TEAMS),
    "Parameter 8": Param("Parameter 8", "Minimum non-penalty shots", "integer", 30, rng=(10, 100, 5)),
    "Parameter 9": Param("Parameter 9", "Top N teams", "integer", 12, rng=(5, 30, 1)),
}
PL_, PW1, PW2, PV, PP, PM, PT, PS, PN = (f"[Parameters].[Parameter {i}]" for i in range(1, 10))
GLOBAL = ["Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4", "Parameter 5"]
LG = f'({PL_} = "All" OR [league] = {PL_})'
MW = f"[matchweek] >= {PW1} AND [matchweek] <= {PW2}"
VN = f'({PV} = "All" OR [venue] = {PV})'

# ---------------------------------------------------------------------------
# DS1 shots (MAIN)
# ---------------------------------------------------------------------------
sh_ds = DataSource("federated.shots", "Shots 2015/16 (StatsBomb events + lineups + Elo + market)", "shots.csv",
                   read_cols("shots.csv", str_cols=["shot_id"], date_cols=["match_date"]),
                   hierarchies={"Competition": ["league", "team", "player"]},
                   images=[{"name": "Pitch (attacking half)", "file": "pitch_half_vertical.png", "x": "Bin Across", "y": "Bin Up",
                            "left": 0, "right": 80, "top": 122, "bottom": 60}])
dimify(sh_ds, ["match_id", "matchweek", "period", "minute", "player_id"])
X = lambda c, d="none", t="nk": F(sh_ds.name, c, d, t)  # noqa: E731
sh_ds.cols["xg"].fmt = "n0.00"
sh_ds.add(
    Col("Global Filter", "boolean", in_csv=False, caption="Global filter (parameters)",
        formula=f'{LG} AND {MW} AND {VN} AND ({PP} = "Include penalties" OR [is_penalty] = 0)'),
    Col("Global Filter No League", "boolean", in_csv=False, caption="Global filter without league",
        formula=f'{MW} AND {VN} AND ({PP} = "Include penalties" OR [is_penalty] = 0)'),
    Col("Bin Across", "real", "dimension", "quantitative", in_csv=False, caption="Pitch width (4-yard cell)",
        formula="FLOOR([y] / 4) * 4 + 2"),
    Col("Bin Up", "real", "dimension", "quantitative", in_csv=False, caption="Pitch length (4-yard cell)",
        formula="FLOOR([x] / 4) * 4 + 2"),
    Col("Shots", "integer", "measure", "quantitative", in_csv=False, fmt="*#,##0", formula="COUNT([shot_id])"),
    Col("Goals", "integer", "measure", "quantitative", in_csv=False, fmt="*#,##0", formula="SUM([is_goal])"),
    Col("xG", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.0", caption="xG (expected goals)", formula="SUM([xg])"),
    Col("Conversion", "real", "measure", "quantitative", in_csv=False, fmt="p0.0%", caption="Conversion rate",
        formula="SUM([is_goal]) / COUNT([shot_id])"),
    Col("xG per Shot", "real", "measure", "quantitative", in_csv=False, fmt="*0.000", formula="AVG([xg])"),
    Col("Goals minus xG", "real", "measure", "quantitative", in_csv=False, fmt="*+#,##0.0;-#,##0.0", formula="SUM([is_goal]) - SUM([xg])"),
    Col("Pitch Metric", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.00", caption="Selected pitch metric",
        formula=(f'CASE {PM} WHEN "Shots" THEN COUNT([shot_id]) WHEN "xG per shot" THEN AVG([xg]) '
                 f'WHEN "Goals minus xG per 100 shots" THEN (SUM([is_goal]) - SUM([xg])) / COUNT([shot_id]) * 100 '
                 f'ELSE SUM([is_goal]) / COUNT([shot_id]) END')),
    Col("Calibration Diagonal", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Perfect calibration",
        formula="AVG([xg])"),
    Col("Mean xG", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Mean predicted xG", formula="AVG([xg])"),
    Col("Goal Share", "real", "measure", "quantitative", in_csv=False, fmt="p0.0%", caption="Share of goals",
        formula="SUM([is_goal]) / WINDOW_SUM(SUM([is_goal]))", table_calc="Columns"),
    Col("xG Share", "real", "measure", "quantitative", in_csv=False, fmt="p0.0%", caption="Share of xG",
        formula="SUM([xg]) / WINDOW_SUM(SUM([xg]))", table_calc="Columns"),
    Col("Share Inside Box", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Shots inside the box",
        formula="AVG([inside_box])"),
    Col("Share Headers", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Headers",
        formula='SUM(IF [foot_or_head] = "Header" THEN 1 ELSE 0 END) / COUNT([shot_id])'),
    Col("Share Set Piece", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Direct from set pieces",
        formula="AVG([is_set_piece])"),
    Col("Share Counter", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="From counter-attacks",
        formula='SUM(IF [play_pattern] = "From Counter" THEN 1 ELSE 0 END) / COUNT([shot_id])'),
    Col("Share First Time", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="First-time shots",
        formula="AVG([first_time])"),
    Col("Share Under Pressure", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Under pressure",
        formula="AVG([under_pressure])"),
    Col("Mean Defenders in Cone", "real", "measure", "quantitative", in_csv=False, fmt="*0.0",
        caption="Defenders between ball and goal (avg)", formula="AVG([defenders_in_cone])"),
    Col("Body Group", "string", in_csv=False, caption="Body part group",
        formula='IF [body_part] = "Head" THEN "Header" ELSEIF [body_part] = "Right Foot" OR [body_part] = "Left Foot" '
                'THEN (IF [technique] = "Volley" OR [technique] = "Half Volley" OR [technique] = "Overhead Kick" OR [technique] = "Diving Header" '
                'THEN "Foot, volley" ELSE "Foot, ground / normal" END) ELSE "Other body part" END'),
    Col("Assist Label", "string", "measure", "nominal", in_csv=False, caption="Cell label",
        formula='STR(ROUND(SUM([is_goal]) / COUNT([shot_id]) * 100, 1)) + "%  (" + STR(COUNT([shot_id])) + ")"'),
)
sh_ds.add(Col("League of Club", "string", "measure", "nominal", in_csv=False, caption="League (of the club)", formula="MIN([league])"))
SH_PAL = [(X("league").inst, LEAGUE_COLORS), (X("League of Club", "usr", "nk").inst, LEAGUE_COLORS)]
sh_ds.palettes = list(SH_PAL)

# ---------------------------------------------------------------------------
# DS2 team matches
# ---------------------------------------------------------------------------
tm = DataSource("federated.teammatch", "Team-Match Table 2015/16 (StatsBomb + football-data odds + Elo + OSM stadiums)",
                "team_matches.csv", read_cols("team_matches.csv", date_cols=["match_date"]),
                hierarchies={"Competition": ["league", "team"]})
dimify(tm, ["match_id", "matchweek", "match_no"])
T = lambda c, d="none", t="nk": F(tm.name, c, d, t)  # noqa: E731
tm.add(
    Col("Global Filter", "boolean", in_csv=False, formula=f"{LG} AND {MW} AND {VN}"),
    Col("Global Filter No Venue", "boolean", in_csv=False, formula=f"{LG} AND {MW}"),
    Col("Team Filter", "boolean", in_csv=False, caption="Is the selected team", formula=f"[team] = {PT}"),
    Col("Matches", "integer", "measure", "quantitative", in_csv=False, fmt="*0", formula="COUNT([match_id])"),
    Col("Points", "integer", "measure", "quantitative", in_csv=False, fmt="*#,##0", formula="SUM([points])"),
    Col("xPts", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.0", caption="Expected points", formula="SUM([xpts])"),
    Col("xG For per Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="xG created per match",
        formula="SUM([xg_for]) / COUNT([match_id])"),
    Col("xG Against per Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="xG conceded per match",
        formula="SUM([xg_against]) / COUNT([match_id])"),
    Col("Points per Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", formula="SUM([points]) / COUNT([match_id])"),
    Col("Team PPDA", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="PPDA (lower = more pressing)",
        formula="SUM([opp_passes_own_60]) / SUM([def_actions_high])"),
    Col("Possession", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Possession (share of passes)",
        formula="SUM([passes]) / (SUM([passes]) + SUM([opp_passes]))"),
    Col("xG Diff per Match", "real", "measure", "quantitative", in_csv=False, fmt="*+0.00;-0.00", caption="xG difference per match",
        formula="(SUM([xg_for]) - SUM([xg_against])) / COUNT([match_id])"),
    Col("Goals For", "integer", "measure", "quantitative", in_csv=False, fmt="*#,##0", formula="SUM([goals_for])"),
    Col("xG For", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0.0", formula="SUM([xg_for])"),
    Col("Pts minus xPts", "real", "measure", "quantitative", in_csv=False, fmt="*+0.0;-0.0", caption="Points minus expected points",
        formula="SUM([points]) - SUM([xpts])"),
    Col("Cum Points", "real", "measure", "quantitative", in_csv=False, fmt="*0", caption="Points (cumulative)", formula="SUM([cum_points])"),
    Col("Cum xPts", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="Expected points (cumulative)", formula="SUM([cum_xpts])"),
    Col("Cum Goals", "real", "measure", "quantitative", in_csv=False, fmt="*0", caption="Goals scored (cumulative)", formula="SUM([cum_goals_for])"),
    Col("Cum xG", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="xG (cumulative)", formula="SUM([cum_xg_for])"),
    Col("Home Lat", "real", "measure", "quantitative", in_csv=False, caption="Home stadium latitude",
        semantic="[Geographical].[Latitude]", formula='{FIXED [team]: AVG(IF [venue] = "Home" THEN [lat] END)}'),
    Col("Home Lon", "real", "measure", "quantitative", in_csv=False, caption="Home stadium longitude",
        semantic="[Geographical].[Longitude]", formula='{FIXED [team]: AVG(IF [venue] = "Home" THEN [lon] END)}'),
    Col("Home PPG", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="Points per home match",
        formula='SUM(IF [venue] = "Home" THEN [points] END) / SUM(IF [venue] = "Home" THEN 1 END)'),
    Col("Away PPG", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="Points per away match",
        formula='SUM(IF [venue] = "Away" THEN [points] END) / SUM(IF [venue] = "Away" THEN 1 END)'),
    Col("Home Advantage", "real", "measure", "quantitative", in_csv=False, fmt="*+0.00;-0.00",
        caption="Home minus away points per match", formula="[Home PPG] - [Away PPG]"),
    Col("Home xG Advantage", "real", "measure", "quantitative", in_csv=False, fmt="*+0.00;-0.00",
        caption="Home minus away xG difference per match",
        formula='SUM(IF [venue] = "Home" THEN [xg_for] - [xg_against] END) / SUM(IF [venue] = "Home" THEN 1 END) - '
                'SUM(IF [venue] = "Away" THEN [xg_for] - [xg_against] END) / SUM(IF [venue] = "Away" THEN 1 END)'),
    Col("Goals per Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="Goals per match",
        formula="AVG([goals_for] + [goals_against])"),
    Col("xG per Match", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="xG per match (both teams)",
        formula="AVG([xg_for] + [xg_against])"),
    Col("Matchweek Block", "string", "dimension", "ordinal", in_csv=False, caption="Matchweeks (4-week blocks)",
        formula='RIGHT("0" + STR(INT(([matchweek] - 1) / 4) * 4 + 1), 2) + "-" + RIGHT("0" + STR(MIN(38, INT(([matchweek] - 1) / 4) * 4 + 4)), 2)'),
)
tm.palettes = [(T("league").inst, LEAGUE_COLORS)]

# ---------------------------------------------------------------------------
# DS3 points long (for the dumbbell)
# ---------------------------------------------------------------------------
pt = DataSource("federated.pointslong", "Points vs Expected Points (long form of the team-match table)", "points_long.csv",
                read_cols("points_long.csv"))
dimify(pt, ["match_id", "matchweek"])
PTF = lambda c, d="none", t="nk": F(pt.name, c, d, t)  # noqa: E731
pt.add(
    Col("Global Filter", "boolean", in_csv=False, formula=f"{LG} AND {MW} AND {VN}"),
    Col("Season Total", "real", "measure", "quantitative", in_csv=False, fmt="*0", caption="Season total", formula="SUM([value])"),
    Col("Season Total Dot", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="Season total ", formula="SUM([value])"),
    Col("Gap", "real", "measure", "quantitative", in_csv=False, fmt="*+0.0;-0.0", caption="Points minus expected points",
        formula='SUM(IF [kind] = "Actual points" THEN [value] END) - SUM(IF [kind] = "Expected points" THEN [value] END)'),
    Col("Gap Abs", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="Size of the gap",
        formula='ABS(SUM(IF [kind] = "Actual points" THEN [value] END) - SUM(IF [kind] = "Expected points" THEN [value] END))'),
    Col("Team Gap", "real", "measure", "quantitative", in_csv=False, fmt="*+0.0;-0.0", caption="Team gap (fixed per team)",
        formula='{FIXED [team]: SUM(IF [kind] = "Actual points" THEN [value] END) - SUM(IF [kind] = "Expected points" THEN [value] END)}'),
    Col("Gap Label", "string", "measure", "nominal", in_csv=False, caption="Gap label",
        formula='IF MIN([kind]) = (IF MIN([Team Gap]) >= 0 THEN "Actual points" ELSE "Expected points" END) '
                'THEN (IF MIN([Team Gap]) >= 0 THEN "+" ELSE "" END) + STR(ROUND(MIN([Team Gap]), 1)) END'),
)
pt.palettes = [(PTF("kind").inst, KIND_COLORS)]

# ---------------------------------------------------------------------------
# DS4 players
# ---------------------------------------------------------------------------
pl = DataSource("federated.players", "Players 2015/16 (StatsBomb lineups + shots)", "players.csv", read_cols("players.csv"),
                hierarchies={"Competition": ["league", "team", "player"]})
dimify(pl, ["player_id", "main_position_id"])
PLF = lambda c, d="none", t="nk": F(pl.name, c, d, t)  # noqa: E731
pl.add(
    Col("Global Filter", "boolean", in_csv=False, formula=f"{LG} AND [np_shots] >= {PS}"),
    Col("Finishing Z", "real", "measure", "quantitative", in_csv=False, fmt="*+0.0;-0.0",
        caption="Finishing z-score (goals above npxG / its standard deviation)",
        formula="(SUM([np_goals]) - SUM([npxg])) / SQRT(SUM([var_npxg]))"),
    Col("NP Shots", "integer", "measure", "quantitative", in_csv=False, fmt="*0", caption="Non-penalty shots", formula="SUM([np_shots])"),
    Col("NP Goals", "integer", "measure", "quantitative", in_csv=False, fmt="*0", caption="Non-penalty goals", formula="SUM([np_goals])"),
    Col("NPxG", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="Non-penalty xG", formula="SUM([npxg])"),
    Col("Goals minus npxG", "real", "measure", "quantitative", in_csv=False, fmt="*+0.0;-0.0", formula="SUM([np_goals]) - SUM([npxg])"),
    Col("Band Upper", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="+1.96 (95% luck band)", formula="MIN(1.96)"),
    Col("Band Lower", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="-1.96 (95% luck band)", formula="MIN(-1.96)"),
    Col("Finishing Class", "string", "measure", "nominal", in_csv=False, caption="Finishing verdict",
        formula='IF [Finishing Z] > 1.96 THEN "Clinical (z > 1.96)" ELSEIF [Finishing Z] < -1.96 THEN "Wasteful (z < -1.96)" '
                'ELSE "Within the luck band" END'),
    Col("Sig Label", "string", "measure", "nominal", in_csv=False, caption="Label (significant players only)",
        formula="IF ABS([Finishing Z]) > 1.96 THEN MIN([player]) END"),
    Col("Minutes", "real", "measure", "quantitative", in_csv=False, fmt="*#,##0", formula="SUM([minutes])"),
    Col("xA", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="Expected assists (xA)", formula="SUM([xa])"),
)
pl.palettes = [(PLF("Finishing Class", "usr", "nk").inst, FIN_COLORS)]

# ---------------------------------------------------------------------------
# DS5 game states
# ---------------------------------------------------------------------------
gs = DataSource("federated.gamestates", "Game-State Exposure (minutes leading / level / trailing, per team-match)", "game_states.csv",
                read_cols("game_states.csv"), hierarchies={"Competition": ["league", "team"]})
dimify(gs, ["match_id", "team_id", "matchweek"])
G = lambda c, d="none", t="nk": F(gs.name, c, d, t)  # noqa: E731
gs.add(
    Col("Global Filter", "boolean", in_csv=False, formula=f"{LG} AND {MW} AND {VN}"),
    Col("State Order", "integer", "measure", "quantitative", in_csv=False,
        formula='IF [game_state] = "Trailing" THEN 1 ELSEIF [game_state] = "Level" THEN 2 ELSE 3 END'),
    Col("xG per 90", "real", "measure", "quantitative", in_csv=False, fmt="*0.00", caption="xG per 90 minutes",
        formula="SUM([xg]) / SUM([minutes]) * 90"),
    Col("Shots per 90", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="Shots per 90 minutes",
        formula="SUM([shots]) / SUM([minutes]) * 90"),
    Col("xG per Shot GS", "real", "measure", "quantitative", in_csv=False, fmt="*0.000", caption="xG per shot",
        formula="SUM([xg]) / SUM([shots])"),
    Col("Level Share", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Share of time at level score",
        formula='SUM(IF [game_state] = "Level" THEN [minutes] END) / SUM([minutes])'),
)
gs.palettes = [(G("league").inst, LEAGUE_COLORS)]

# ---------------------------------------------------------------------------
# DS6 matches
# ---------------------------------------------------------------------------
mt = DataSource("federated.matches", "Matches 2015/16 (StatsBomb + football-data.co.uk odds + own Elo + OSM)", "matches.csv",
                read_cols("matches.csv", date_cols=["match_date", "fd_date"]))
dimify(mt, ["match_id", "matchweek", "home_id", "away_id"])
MF = lambda c, d="none", t="nk": F(mt.name, c, d, t)  # noqa: E731
mt.add(
    Col("Global Filter", "boolean", in_csv=False, formula=f"{LG} AND {MW}"),
    Col("Margin Band", "string", in_csv=False, caption="xG margin (absolute)",
        formula='IF ABS([home_xg] - [away_xg]) < 0.5 THEN "a. under 0.5 xG" ELSEIF ABS([home_xg] - [away_xg]) < 1.0 THEN "b. 0.5 - 1.0" '
                'ELSEIF ABS([home_xg] - [away_xg]) < 1.5 THEN "c. 1.0 - 1.5" ELSEIF ABS([home_xg] - [away_xg]) < 2.0 THEN "d. 1.5 - 2.0" '
                'ELSE "e. 2.0 or more" END'),
    Col("xG Verdict", "string", in_csv=False, caption="Result for the side with more xG",
        formula='IF [result] = "Draw" THEN "Draw" ELSEIF ([home_xg] > [away_xg]) = ([result] = "Home win") '
                'THEN "xG winner won" ELSE "xG winner lost" END'),
    Col("Verdict Share", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Share of matches",
        formula="COUNT([match_id]) / MIN({FIXED [Margin Band]: COUNT([match_id])})"),
    Col("Matches", "integer", "measure", "quantitative", in_csv=False, fmt="*0", formula="COUNT([match_id])"),
    Col("Elo Band", "integer", "dimension", "ordinal", in_csv=False, caption="Pre-match Elo gap (home + 60 - away), 100-pt bands",
        formula="MAX(-400, MIN(400, ROUND([elo_diff] / 100) * 100))"),
    Col("Home xG Share", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Home share of the match xG",
        formula="[home_xg] / ([home_xg] + [away_xg])"),
    Col("Box Q1", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Lower quartile",
        formula="PERCENTILE([Home xG Share], 0.25)"),
    Col("Box IQR", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Interquartile range",
        formula="PERCENTILE([Home xG Share], 0.75) - PERCENTILE([Home xG Share], 0.25)"),
    Col("Box Median", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Median",
        formula="MEDIAN([Home xG Share])"),
    Col("Market Home", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Market P(home win), pre-match",
        formula="[mkt_p_home]"),
    Col("xG Home", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="xG-model P(home win), post-match",
        formula="[xg_p_home]"),
)
mt.palettes = [(MF("xG Verdict").inst, OUTCOME_COLORS), (MF("result").inst, RESULT_COLORS)]

# ---------------------------------------------------------------------------
# DS7 shot parallel sets (C3): pre-computed ribbons, one geometry per League x Venue x Penalties setting
# ---------------------------------------------------------------------------
ss = DataSource("federated.shotsets", "Shot pathways: parallel-set ribbons (pre-computed, 30 control settings)", "shot_sets.csv",
                read_cols("shot_sets.csv", str_cols=["Outcome", "To", "Label", "From"]))
dimify(ss, ["Vertex"])
Q = lambda c, d="none", t="nk": F(ss.name, c, d, t)  # noqa: E731
ss.add(
    Col("Global Filter", "boolean", in_csv=False, formula=f"[League Sel] = {PL_} AND [Venue Sel] = {PV} AND [Penalty Sel] = {PP}"),
    Col("Y Poly", "real", "measure", "quantitative", in_csv=False, formula='IF [Kind] <> "label" THEN [Y] ELSE 99 END'),
    Col("Y Lab", "real", "measure", "quantitative", in_csv=False, formula='IF [Kind] = "label" THEN [Y] ELSE 99 END'),
)
ss.cols["Shots"].fmt = "n#,##0"
ss.cols["Share"].fmt = "p0.0%"
ss.palettes = [(Q("Colour Key").inst, {**SHOT_OUT_COLORS, "Axis bar": INK})]

# ---------------------------------------------------------------------------
# DS8 team style (M4 parallel coordinates, A3 radar): 8 axes as team-match numerator / denominator + radar grid rows
# ---------------------------------------------------------------------------
STYLE_AXES = [("Possession", "share of passes"), ("Field tilt", "final-third share"), ("Pressing", "low PPDA on top"),
              ("Line height", "def. actions (m)"), ("Pass length", "avg. pass (m)"), ("Crosses", "per match"),
              ("Chances made", "npxG for"), ("Chances denied", "low npxG ag. on top")]
R0 = 0.15
sty = DataSource("federated.style", "Team style: 8 axes per team-match (numerator / denominator) + radar grid", "style_long.csv",
                 read_cols("style_long.csv", str_cols=["Shape ID"]), hierarchies={"Competition": ["league", "team"]})
dimify(sty, ["match_id", "matchweek", "Axis", "Vertex"])
Y_ = lambda c, d="none", t="nk": F(sty.name, c, d, t)  # noqa: E731
sty.add(
    Col("Global Filter", "boolean", in_csv=False, formula=f'[Kind] = "grid" OR ({LG} AND {MW} AND {VN})'),
    Col("Global Filter No League", "boolean", in_csv=False, formula=f'[Kind] = "grid" OR ({MW} AND {VN})'),
    Col("Same League", "boolean", in_csv=False, caption="Club in the selected team's league",
        formula=f'[Kind] = "grid" OR [league] = {{FIXED : MIN(IF [team] = {PT} THEN [league] END)}}'),
    Col("Team KPI Filter", "boolean", in_csv=False, formula=f'[Kind] = "style" AND [team] = {PT} AND {MW} AND {VN}'),
    Col("PC Row", "boolean", in_csv=False, caption="Style row on axes 1-8", formula='[Kind] = "style" AND [Axis] <= 8'),
    Col("Axis Pos", "real", "measure", "quantitative", in_csv=False, caption="Axis", formula="[Axis]"),
    Col("Team Value", "real", "measure", "quantitative", in_csv=False, fmt="n0.00", caption="Club value on this axis",
        formula="{FIXED [team], [Axis]: SUM([Num]) / SUM([Den])}"),
    Col("Axis Lo", "real", "measure", "quantitative", in_csv=False, formula="{FIXED [Axis]: MIN([Team Value])}"),
    Col("Axis Hi", "real", "measure", "quantitative", in_csv=False, formula="{FIXED [Axis]: MAX([Team Value])}"),
    Col("Scaled", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Position on axis (lowest to highest club)",
        formula=("IF [Invert] = 1 THEN ([Axis Hi] - [Team Value]) / ([Axis Hi] - [Axis Lo]) "
                 "ELSE ([Team Value] - [Axis Lo]) / ([Axis Hi] - [Axis Lo]) END")),
    Col("Shown Value", "string", "measure", "nominal", in_csv=False, caption="Value",
        formula=('IF MIN([Axis]) <= 2 THEN STR(ROUND(MIN([Team Value]) * 100, 1)) + "%" '
                 'ELSE STR(ROUND(MIN([Team Value]), 2)) END')),
    Col("Scaled Sel", "real", "measure", "quantitative", in_csv=False, fmt="p0%", caption="Position on axis (selected club)",
        formula=f"IF [team] = {PT} THEN [Scaled] ELSE 99 END"),
    Col("End Label", "string", "measure", "nominal", in_csv=False, caption="Club (line end)",
        formula=f"IF MIN([Axis]) = 8 AND MIN([team]) = {PT} THEN MIN([team]) END"),
    Col("Radar Colour", "string", in_csv=False, caption="Radar line",
        formula=f'IF [Kind] = "grid" THEN "Grid" ELSEIF [team] = {PT} THEN "Selected club" ELSE "Other clubs in its league" END'),
    Col("Radar Key", "string", in_csv=False, caption="Radar shape", formula='IF [Kind] = "grid" THEN [Shape ID] ELSE [team] END'),
    Col("Radar Path", "integer", "dimension", "ordinal", in_csv=False, caption="Radar vertex",
        formula='IF [Kind] = "grid" THEN [Vertex] ELSE [Axis] END'),
    Col("Radar R", "real", "measure", "quantitative", in_csv=False, formula=f"{R0} + (1 - {R0}) * [Scaled]"),
    Col("Radar X", "real", "measure", "quantitative", in_csv=False, caption="Radar x",
        formula='IF [Kind] = "grid" THEN [GX] ELSE [Radar R] * SIN(2 * PI() * ([Axis] - 1) / 8) END'),
    Col("Radar Y", "real", "measure", "quantitative", in_csv=False, caption="Radar y",
        formula='IF [Kind] = "grid" THEN [GY] ELSE [Radar R] * COS(2 * PI() * ([Axis] - 1) / 8) END'),
    Col("Radar Y Sel", "real", "measure", "quantitative", in_csv=False, caption="Radar y (selected club)",
        formula=f'IF [Kind] = "style" AND [team] = {PT} THEN [Radar R] * COS(2 * PI() * ([Axis] - 1) / 8) ELSE 99 END'),
    Col("Team Possession", "real", "measure", "quantitative", in_csv=False, fmt="p0.0%", caption="Possession",
        formula="SUM(IF [Axis] = 1 THEN [Num] END) / SUM(IF [Axis] = 1 THEN [Den] END)"),
    Col("Team PPDA", "real", "measure", "quantitative", in_csv=False, fmt="*0.0", caption="PPDA (lower = more pressing)",
        formula="SUM(IF [Axis] = 3 THEN [Num] END) / SUM(IF [Axis] = 3 THEN [Den] END)"),
)
sty.palettes = [(Y_("Radar Colour").inst, {"Selected club": "#1d4e89", "Other clubs in its league": "#8cc4e6", "Grid": "#cfe3d6"}),
                (Y_("league").inst, LEAGUE_COLORS)]

# ---------------------------------------------------------------------------
# DS9 passing networks (A1 node-link on the pitch, A2 passer x receiver matrix); season totals, StatsBomb events
# ---------------------------------------------------------------------------
nw = DataSource("federated.passnet", "Season passing networks: 14 most-used players per club (open-play completed passes)",
                "pass_network.csv", read_cols("pass_network.csv", str_cols=["Shape ID", "Player", "Short", "Receiver",
                                                                            "Receiver Short", "Pair", "Position", "team", "league"]))
dimify(nw, ["Vertex"])
N_ = lambda c, d="none", t="nk": F(nw.name, c, d, t)  # noqa: E731
nw.add(
    Col("Team Filter", "boolean", in_csv=False, caption="Selected club (pitch lines always kept)",
        formula=f'[Kind] = "pitch" OR [team] = {PT}'),
    Col("Line Y", "real", "measure", "quantitative", in_csv=False, formula='IF [Kind] = "pitch" OR [Kind] = "edge" THEN [Y] ELSE 99 END'),
    Col("Node Y", "real", "measure", "quantitative", in_csv=False, formula='IF [Kind] = "node" THEN [Y] ELSE 99 END'),
    Col("Line Kind", "string", in_csv=False, caption="Line", formula='IF [Kind] = "pitch" THEN "Pitch marking" ELSE "Passing link" END'),
    Col("Line Width", "real", "measure", "quantitative", in_csv=False, fmt="n#,##0", caption="Passes between the pair",
        formula='MIN(IF [Kind] = "edge" THEN [Weight] ELSE 0 END)'),
    Col("Pass Count", "real", "measure", "quantitative", in_csv=False, fmt="n#,##0", caption="Completed passes", formula="SUM([Passes])"),
)
nw.cols["Betweenness"].fmt = "n0.000"
nw.cols["Involvement"].caption = "Passes made + received"
nw.cols["Strength"].caption = "Passes with the other 13"
nw.palettes = [(N_("Position").inst, POS_COLORS),
               (N_("Line Kind").inst, {"Pitch marking": "#9cc5a8", "Passing link": "#3d5a80"})]


def tip(*items):
    out = []
    for it in items:
        if isinstance(it, str):
            out.append((it, None, False))
        elif it[0] == "#":
            out.append(("", it[1], True))
        else:
            out.append((it[0], it[1], False))
    return out


sheets: list[Sheet] = []


def add(sh: Sheet):
    sheets.append(sh)
    return sh


def kpi(name, ds, f, label, color=INK, filt=None, extra_filters=()):
    src = ds.cols[f.col]
    formula = src.formula if src.formula else f"SUM([{f.col}])"
    cname = "KPI " + name
    ds.add(Col(cname, "real", "measure", "quantitative", caption=label, formula=formula, fmt=src.fmt, in_csv=False))
    return add(Sheet(name, ds, bool_filters=[filt, *extra_filters], kpi=F(ds.name, cname, "usr", "qk"), kpi_color=color))


# ===========================================================================
# D1 WHERE GOALS COME FROM (Ahmed)
# ===========================================================================
GF = X("Global Filter")
SHOTS, GOALS, XG = X("Shots", "usr", "qk"), X("Goals", "usr", "qk"), X("xG", "usr", "qk")
CONV, XPS, GMX = X("Conversion", "usr", "qk"), X("xG per Shot", "usr", "qk"), X("Goals minus xG", "usr", "qk")
kpi("KPI Shots", sh_ds, SHOTS, "Shots", filt=GF)
kpi("KPI Goals", sh_ds, GOALS, "Goals from shots", filt=GF)
kpi("KPI xG", sh_ds, XG, "Expected goals (xG)", filt=GF)
kpi("KPI Conversion", sh_ds, CONV, "Conversion rate", color=BLUE, filt=GF)
kpi("KPI GmX", sh_ds, GMX, "Goals minus xG", color=BLUE, filt=GF)

BA, BU, PMET = X("Bin Across", "none", "qk"), X("Bin Up", "none", "qk"), X("Pitch Metric", "usr", "qk")
add(Sheet("C1 Shot Map", sh_ds, rows=BU.full, cols=BA.full,
          title="C1  Where do shots become goals?",
          subtitle="Attacking half, goal at the top; each square is a 4 x 4 yard cell with 10+ shots, coloured by {P:Parameter 6}. Click a club in C4 to filter.",
          bool_filters=[GF], measure_filters=[(SHOTS, 10, None)], no_grid=True,
          axis_ranges=[(BA.full, "cols", 0, 80), (BU.full, "rows", 60, 122)],
          hide_axes=[(BA.full, "cols"), (BU.full, "rows")],
          palette_rules=[(PMET, "Shot heat", "interpolated", None, False)],
          panes=[Pane(mark="Square", color=PMET, opacity=0.88, mark_size=4.6,
                      tooltip=[SHOTS, GOALS, XG, CONV, XPS, GMX],
                      tooltip_runs=tip("Shots from this 4 x 4 yard cell", (NL + "Shots: ", SHOTS), (NL + "Goals: ", GOALS),
                                       (NL + "Conversion: ", CONV), (NL + "xG per shot: ", XPS), (NL + "Goals minus xG: ", GMX)))]))

RATE, DIAG, MXG = X("Conversion", "usr", "qk"), X("Calibration Diagonal", "usr", "qk"), X("Mean xG", "usr", "qk")
add(Sheet("C2 xG Calibration", sh_ds, rows=f"({RATE.full} + {DIAG.full})", cols=MXG.full,
          title="C2  Can we trust xG?",
          subtitle="Each dark dot = shots grouped by predicted xG; on the teal diagonal = goals happen exactly as often as xG predicts. Size = shots.",
          bool_filters=[GF], fold=[(DIAG.full, "rows")], hide_axes=[(DIAG.full, "rows")],
          axis_titles=[(RATE.full, "rows", "Actual goal rate"), (MXG.full, "cols", "Predicted xG")],
          axis_ranges=[(MXG.full, "cols", 0, 1), (RATE.full, "rows", 0, 1), (DIAG.full, "rows", 0, 1)],
          panes=[Pane(mark="Circle"),
                 Pane(mark="Circle", pane_id=1, y_axis=RATE.full, lod=[X("xg_band")], size=SHOTS, mark_color=INK, opacity=0.85,
                      tooltip=[SHOTS, GOALS],
                      tooltip_runs=tip(("Predicted xG band ", X("xg_band")), (NL + "Shots: ", SHOTS),
                                       (NL + "Mean predicted xG: ", MXG), (NL + "Actual goal rate: ", RATE), (NL + "Goals: ", GOALS))),
                 Pane(mark="Line", pane_id=2, y_axis=DIAG.full, path=X("xg_band"), mark_color=EXPECTED, mark_size=1.0,
                      tooltip_runs=tip("Perfect calibration: goal rate = predicted xG"))]))

QX, QYP, QYL = Q("X", "avg", "qk"), Q("Y Poly", "avg", "qk"), Q("Y Lab", "avg", "qk")
SET_AXES = ["Delivery (assist)", "Phase of play", "Body part", "Outcome"]
add(Sheet("C3 Shot Pathways", ss, rows=f"({QYP.full} + {QYL.full})", cols=QX.full,
          title="C3  How does a chance become a goal? Parallel sets of every shot",
          subtitle=("Each shot flows delivery > phase > body part > outcome; ribbon width = shots, red = the ones that went in. "
                    "Season totals for the League, Venue and Penalties controls. Hover a ribbon to trace its outcome."),
          bool_filters=[Q("Global Filter")], no_grid=True, fold=[(QYL.full, "rows")],
          axis_ranges=[(QX.full, "cols", -1.24, 4.14), (QYP.full, "rows", -0.12, 1.05), (QYL.full, "rows", -0.12, 1.05)],
          hide_axes=[(QX.full, "cols"), (QYP.full, "rows"), (QYL.full, "rows")],
          annotations=[{"x_axis": QX.full, "x": k, "y_axis": QYP.full, "y": -0.075, "dx": 0, "dy": 0, "width": 150,
                        "runs": [(t, True, INK, 9)]} for k, t in enumerate(SET_AXES)],
          panes=[Pane(mark="Polygon"),
                 Pane(mark="Polygon", pane_id=1, y_axis=QYP.full, color=Q("Colour Key"), lod=[Q("Shape ID"), Q("Outcome")],
                      path=Q("Vertex", "none", "ok"), opacity=0.8,
                      tooltip=[Q("Axis"), Q("From"), Q("To"), Q("Shots", "min", "qk"), Q("Share", "min", "qk")],
                      tooltip_runs=tip(("#", Q("From")), (" > ", Q("To")), (NL + "", Q("Axis")), (NL + "Outcome: ", Q("Outcome")),
                                       (NL + "Shots: ", Q("Shots", "min", "qk")), (NL + "Share of all shots shown: ", Q("Share", "min", "qk")))),
                 Pane(mark="Text", pane_id=2, y_axis=QYL.full, text=[Q("Label")], lod=[Q("Shape ID")],
                      label_runs=[("", Q("Label"), False, 8, INK)])]))

add(Sheet("C4 Who Gets the Chances", sh_ds, rows="", cols="",
          title="C4  Who creates the chances? Treemap of all 80 clubs",
          subtitle="Area = xG created by each club (3-letter code), colour = league. Click a club to filter the pitch, C2 and the tiles.",
          bool_filters=[GF],
          panes=[Pane(mark="Square", size=XG, color=X("League of Club", "usr", "nk"), lod=[X("team")], text=[X("team_code")], labels=True,
                      opacity=0.9, label_runs=[("", X("team_code"), True, 7, "#ffffff")], label_cull=False,
                      tooltip=[SHOTS, GOALS, GMX, XPS],
                      tooltip_runs=tip(("#", X("team")), (" (", X("League of Club", "usr", "nk")), ")", (NL + "xG: ", XG),
                                       (NL + "Shots: ", SHOTS), (NL + "xG per shot: ", XPS), (NL + "Goals: ", GOALS),
                                       (NL + "Goals minus xG: ", GMX)))]))

# ===========================================================================
# D2 SKILL OR LUCK (Muhammad)
# ===========================================================================
GFT = T("Global Filter")
kpi("KPI Points", tm, T("Points", "usr", "qk"), "Points won", filt=GFT)
kpi("KPI xPts", tm, T("xPts", "usr", "qk"), "Expected points (from xG)", color=EXPECTED, filt=GFT)
kpi("KPI Goals For", tm, T("Goals For", "usr", "qk"), "Goals", filt=GFT)
kpi("KPI xG For", tm, T("xG For", "usr", "qk"), "xG", color=EXPECTED, filt=GFT)

ST, ST2 = PTF("Season Total", "usr", "qk"), PTF("Season Total Dot", "usr", "qk")
GAPA = PTF("Gap Abs", "usr", "qk")
add(Sheet("L1 Points vs Expected", pt, rows=PTF("team").full, cols=f"({ST.full} + {ST2.full})",
          title="L1  Whose league table lies the most?",
          subtitle="Dumbbell: actual points (dark) vs expected points from xG (teal), for the Top N teams with the largest gap. Label = gap.",
          bool_filters=[PTF("Global Filter")], context=True, params_used=["Parameter 9"], top_n=(PTF("team"), GAPA, PN),
          fold=[(ST2.full, "cols")], hide_axes=[(ST2.full, "cols")], sorts=[(PTF("team"), PTF("Gap", "usr", "qk"), "DESC", "rows")],
          axis_titles=[(ST.full, "cols", "Season points")], axis_ranges=[(ST.full, "cols", 0, 108), (ST2.full, "cols", 0, 108)],
          header_widths=[(PTF("team").full, 150)],
          panes=[Pane(mark="Circle"),
                 Pane(mark="Line", lod=[PTF("kind")], path=PTF("kind"), mark_size=2.0, mark_color="#a8dadc", pane_id=1, x_axis=ST.full,
                      tooltip_runs=tip(("#", PTF("team")), (NL + "Gap: ", PTF("Gap", "usr", "qk")))),
                 Pane(mark="Circle", color=PTF("kind"), mark_size=2.0, pane_id=2, x_axis=ST2.full,
                      text=[PTF("Gap Label", "usr", "nk")], labels=True, label_pos="right", label_cull=False, tooltip=[PTF("Gap", "usr", "qk")],
                      tooltip_runs=tip(("#", PTF("team")), (NL + "", PTF("kind")), (": ", ST2),
                                       (NL + "Points minus expected points: ", PTF("Gap", "usr", "qk"))))]))

XGF, XGA, PPM = T("xG For per Match", "usr", "qk"), T("xG Against per Match", "usr", "qk"), T("Points per Match", "usr", "qk")
add(Sheet("L2 Attack vs Defence", tm, rows=XGA.full, cols=XGF.full,
          title="L2  Attack vs defence: chance quality created and conceded",
          subtitle="One dot per team (y axis flipped: higher = concedes less). Size = points per match. Click a team to load it into L4 and filter L3.",
          bool_filters=[GFT], reversed_axes=[(XGA.full, "rows")],
          panes=[Pane(mark="Circle", color=T("league"), size=PPM, lod=[T("team")], text=[T("team")], labels=True, opacity=0.85,
                      tooltip=[T("Points", "usr", "qk"), T("xPts", "usr", "qk"), T("Pts minus xPts", "usr", "qk")],
                      reflines=[{"axis": XGF.full, "value": XGF, "formula": "median", "scope": "per-table", "label": "median"},
                                {"axis": XGA.full, "value": XGA, "formula": "median", "scope": "per-table", "label": "median"}],
                      tooltip_runs=tip(("#", T("team")), (" (", T("league")), ")", (NL + "xG created per match: ", XGF),
                                       (NL + "xG conceded per match: ", XGA), (NL + "Points per match: ", PPM),
                                       (NL + "Points: ", T("Points", "usr", "qk")), (NL + "Expected points: ", T("xPts", "usr", "qk")),
                                       NL + "Click to show this team in L4"))]))

FZ, NPS = PLF("Finishing Z", "usr", "qk"), PLF("NP Shots", "usr", "qk")
add(Sheet("L3 Finishing Skill or Luck", pl, rows=FZ.full, cols=NPS.full,
          title="L3  Clinical finisher or lucky streak?",
          subtitle="Each dot = a player (min. shots set above). y = (goals - npxG) / its standard deviation; outside the +/-1.96 lines is beyond 95% luck.",
          bool_filters=[PLF("Global Filter")], params_used=["Parameter 8"], no_grid=True,
          axis_titles=[(FZ.full, "rows", "Finishing z")],
          panes=[Pane(mark="Circle", color=PLF("Finishing Class", "usr", "nk"),
                      text=[PLF("Sig Label", "usr", "nk")], labels=True, opacity=0.8, mark_size=1.2,
                      lod=[PLF("player"), PLF("team"), PLF("Band Upper", "usr", "qk"), PLF("Band Lower", "usr", "qk")],
                      tooltip=[PLF("NP Goals", "usr", "qk"), PLF("NPxG", "usr", "qk"), PLF("Goals minus npxG", "usr", "qk"),
                               PLF("Minutes", "usr", "qk"), PLF("xA", "usr", "qk"), PLF("position_group")],
                      reflines=[{"axis": FZ.full, "value": PLF("Band Upper", "usr", "qk"), "formula": "average", "scope": "per-table", "label": "+1.96"},
                                {"axis": FZ.full, "value": PLF("Band Lower", "usr", "qk"), "formula": "average", "scope": "per-table", "label": "-1.96"}],
                      tooltip_runs=tip(("#", PLF("player")), (", ", PLF("team")), (NL + "Position: ", PLF("position_group")),
                                       (NL + "Non-penalty shots: ", NPS), (NL + "Non-penalty goals: ", PLF("NP Goals", "usr", "qk")),
                                       (NL + "Non-penalty xG: ", PLF("NPxG", "usr", "qk")),
                                       (NL + "Goals minus npxG: ", PLF("Goals minus npxG", "usr", "qk")),
                                       (NL + "Finishing z: ", FZ), (NL + "Minutes: ", PLF("Minutes", "usr", "qk")),
                                       (NL + "xA created for team-mates: ", PLF("xA", "usr", "qk")), NL + "Click to search the player online"))]))

CP, CX = T("Cum Points", "usr", "qk"), T("Cum xPts", "usr", "qk")
tm.palettes.append(("[:Measure Names]", {CP.full: INK, CX.full: EXPECTED}))
add(Sheet("L4 Season Race", tm, rows=f"[{tm.name}].[Multiple Values]", cols=T("match_no", "none", "qk").full,
          title="L4  The season race: points vs expected points",
          subtitle="Cumulative points (dark) and expected points (teal) match by match for {P:Parameter 7}. Pick a team above or click one in L2.",
          bool_filters=[T("Team Filter")], params_used=["Parameter 7"], measure_values=[CP, CX],
          axis_titles=[(f"[{tm.name}].[Multiple Values]", "rows", "Points")],
          panes=[Pane(mark="Line", color=f"[{tm.name}].[:Measure Names]", mark_size=1.6,
                      tooltip=[T("opponent", "attr", "nk"), T("result", "attr", "nk"), T("goals_for", "sum", "qk"),
                               T("goals_against", "sum", "qk"), T("xg_for", "sum", "qk"), T("xg_against", "sum", "qk")],
                      tooltip_runs=tip(("Match ", T("match_no", "none", "qk")), (" vs ", T("opponent", "attr", "nk")),
                                       (" (", T("result", "attr", "nk")), ")",
                                       (NL + "Score: ", T("goals_for", "sum", "qk")), ("-", T("goals_against", "sum", "qk")),
                                       (NL + "xG: ", T("xg_for", "sum", "qk")), (" - ", T("xg_against", "sum", "qk")),
                                       (NL + "Points so far: ", CP), (NL + "Expected points so far: ", CX)))]))

# ===========================================================================
# D3 TIME, SCORE AND VENUE (Zaid)
# ===========================================================================
GFG = G("Global Filter")
kpi("KPI Level Share", gs, G("Level Share", "usr", "qk"), "Share of time at level score", filt=GFG)
kpi("KPI Home PPG", tm, T("Home PPG", "usr", "qk"), "Points per home match", color=BLUE, filt=T("Global Filter No Venue"))
kpi("KPI Away PPG", tm, T("Away PPG", "usr", "qk"), "Points per away match", color=RED, filt=T("Global Filter No Venue"))
kpi("KPI Goals per Match", tm, T("Goals per Match", "usr", "qk"), "Goals per match", filt=GFT)

GPM, XPM = GOALS, XG
sh_ds.palettes.append(("[:Measure Names]", {GPM.full: INK, XPM.full: EXPECTED}))
add(Sheet("S1 Minute Profile", sh_ds, rows=f"({X('league').full} / [{sh_ds.name}].[Multiple Values])", cols=X("minute_bin", "none", "ok").full,
          title="S1  When are goals scored?",
          subtitle="Small multiples per league: goals (dark) and xG (teal) in each 5-minute window of play. '45+ 1H' and '90+' hold all stoppage time.",
          bool_filters=[GF], measure_values=[GPM, XPM], header_widths=[(X("league").full, 110)],
          axis_titles=[(f"[{sh_ds.name}].[Multiple Values]", "rows", "")],
          panes=[Pane(mark="Line", color=f"[{sh_ds.name}].[:Measure Names]", mark_size=1.2,
                      tooltip=[SHOTS, CONV],
                      tooltip_runs=tip(("#", X("league")), (", minutes ", X("minute_bin", "none", "ok")),
                                       (NL + "Goals: ", GPM), (NL + "xG: ", XPM), (NL + "Shots: ", SHOTS),
                                       (NL + "Conversion: ", CONV)))]))

XG90, SO = G("xG per 90", "usr", "qk"), G("State Order", "min", "qk")
add(Sheet("S2 Game State Effect", gs, rows=XG90.full, cols=G("game_state").full,
          title="S2  Do teams attack more when they are losing?",
          subtitle="xG created per 90 minutes while trailing, level or leading (one line per league). Exposure-adjusted: minutes in each state counted.",
          bool_filters=[GFG], sorts=[(G("game_state"), SO, "ASC", "columns")],
          panes=[Pane(mark="Line", color=G("league"), mark_size=1.6, text=[XG90], labels=True,
                      tooltip=[G("Shots per 90", "usr", "qk"), G("xG per Shot GS", "usr", "qk"), G("minutes", "sum", "qk")],
                      tooltip_runs=tip(("#", G("league")), (", while ", G("game_state")), (NL + "xG per 90: ", XG90),
                                       (NL + "Shots per 90: ", G("Shots per 90", "usr", "qk")),
                                       (NL + "xG per shot: ", G("xG per Shot GS", "usr", "qk")),
                                       (NL + "Minutes in this state: ", G("minutes", "sum", "qk"))))]))

HLA, HLO = T("Home Lat", "avg", "qk"), T("Home Lon", "avg", "qk")
HADV = T("Home Advantage", "usr", "qk")
add(Sheet("S3 Home Advantage Map", tm, rows=HLA.full, cols=HLO.full, map_view=True,
          title="S3  Where is home advantage strongest?",
          subtitle="One circle per club at its home stadium: home minus away points per match (blue = better at home, red = better away). Click a club.",
          bool_filters=[T("Global Filter No Venue")],
          palette_rules=[(HADV, "Away red - home blue", "interpolated", None, False, 0)],
          panes=[Pane(mark="Circle", color=HADV, lod=[T("team"), T("league")], opacity=0.9, mark_size=2.2,
                      tooltip=[T("Home PPG", "usr", "qk"), T("Away PPG", "usr", "qk"), T("Home xG Advantage", "usr", "qk"),
                               T("stadium", "attr", "nk")],
                      tooltip_runs=tip(("#", T("team")), (" (", T("league")), ")", (NL + "Stadium: ", T("stadium", "attr", "nk")),
                                       (NL + "Points per home match: ", T("Home PPG", "usr", "qk")),
                                       (NL + "Points per away match: ", T("Away PPG", "usr", "qk")),
                                       (NL + "Home advantage (points): ", HADV),
                                       (NL + "Home advantage (xG difference): ", T("Home xG Advantage", "usr", "qk"))))]))

GRL = T("Goals per Match", "usr", "qk")
add(Sheet("S4 Season Trend", tm, rows=GRL.full, cols=T("Matchweek Block", "none", "ok").full,
          title="S4  Does scoring change as the season goes on?",
          subtitle="Goals per match in each block of 4 matchweeks, one line per league. Hover for xG per match in the same block.",
          bool_filters=[GFT],
          panes=[Pane(mark="Line", color=T("league"), mark_size=1.6,
                      tooltip=[T("xG per Match", "usr", "qk"), T("Matches", "usr", "qk")],
                      tooltip_runs=tip(("#", T("league")), (", matchweeks ", T("Matchweek Block", "none", "ok")),
                                       (NL + "Goals per match: ", GRL), (NL + "xG per match: ", T("xG per Match", "usr", "qk")),
                                       (NL + "Team-match rows: ", T("Matches", "usr", "qk"))))]))

# ===========================================================================
# D4 STRENGTH, MARKETS AND STYLE (shared)
# ===========================================================================
GFM = MF("Global Filter")
VSH = MF("Verdict Share", "usr", "qk")
add(Sheet("M1 Does the Better Side Win", mt, rows=MF("Margin Band").full, cols=VSH.full,
          title="M1  Does the side that creates more win?",
          subtitle="100% bars: result for the team with more xG, by how big its xG margin was. Click a band to filter M2 and M3.",
          bool_filters=[GFM], context=True, header_widths=[(MF("Margin Band").full, 120)],
          panes=[Pane(mark="Bar", color=MF("xG Verdict"), text=[VSH], labels=True, tooltip=[MF("Matches", "usr", "qk")],
                      tooltip_runs=tip(("xG margin ", MF("Margin Band")), (NL + "", MF("xG Verdict")), (": ", VSH),
                                       (NL + "Matches: ", MF("Matches", "usr", "qk"))))]))

HXS = MF("Home xG Share", "avg", "qk")
BQ1, BIQ, BMED = MF("Box Q1", "usr", "qk"), MF("Box IQR", "usr", "qk"), MF("Box Median", "usr", "qk")
add(Sheet("M2 Strength vs Chance Share", mt, rows=f"({HXS.full} + {BQ1.full})", cols=MF("Elo Band", "none", "ok").full,
          title="M2  Does pre-match strength decide who creates the chances?",
          subtitle="Home share of match xG for each band of pre-match Elo gap (home + 60 pts - away). Dot = one match; orange box = middle half, line = median.",
          bool_filters=[GFM], fold=[(BQ1.full, "rows")], hide_axes=[(BQ1.full, "rows")],
          axis_ranges=[(HXS.full, "rows", 0, 1), (BQ1.full, "rows", 0, 1)],
          axis_titles=[(HXS.full, "rows", "Home share of match xG")],
          panes=[Pane(mark="Circle"),
                 Pane(mark="GanttBar", pane_id=2, y_axis=BQ1.full, size=BIQ, mark_color="#f4a261", opacity=0.55,
                      tooltip=[BMED, BIQ],
                      tooltip_runs=tip(("Elo gap band ", MF("Elo Band", "none", "ok")), (NL + "Lower quartile: ", BQ1),
                                       (NL + "Median: ", BMED), (NL + "Interquartile range: ", BIQ))),
                 Pane(mark="Circle", pane_id=1, y_axis=HXS.full, lod=[MF("match_id", "none", "ok"), MF("match_label")], opacity=0.3,
                      mark_size=0.45, mark_color=EXPECTED,
                      reflines=[{"axis": HXS.full, "value": HXS, "formula": "median", "scope": "per-cell"}],
                      tooltip=[MF("home_xg", "sum", "qk"), MF("away_xg", "sum", "qk"), MF("elo_diff", "sum", "qk"), MF("match_date")],
                      tooltip_runs=tip(("#", MF("match_label")), (NL + "Date: ", MF("match_date")),
                                       (NL + "xG: ", MF("home_xg", "sum", "qk")), (" - ", MF("away_xg", "sum", "qk")),
                                       (NL + "Home share of xG: ", HXS), (NL + "Elo gap (incl. home advantage): ", MF("elo_diff", "sum", "qk"))))]))

MH, XH = MF("Market Home", "avg", "qk"), MF("xG Home", "avg", "qk")
add(Sheet("M3 Market vs Chance Quality", mt, rows=XH.full, cols=MH.full,
          title="M3  Did the betting market see it coming?",
          subtitle="Each dot = a match: pre-match market P(home win) vs P(home win) implied by the shots taken. Colour = actual result.",
          bool_filters=[GFM], axis_ranges=[(MH.full, "cols", 0, 1), (XH.full, "rows", 0, 1)],
          panes=[Pane(mark="Circle", color=MF("result"), lod=[MF("match_id", "none", "ok"), MF("match_label")], opacity=0.6, mark_size=0.6,
                      tooltip=[MF("match_date"), MF("home_xg", "sum", "qk"), MF("away_xg", "sum", "qk")],
                      reflines=[{"axis": MH.full, "value": MH, "formula": "average", "scope": "per-table", "label": "average"},
                                {"axis": XH.full, "value": XH, "formula": "average", "scope": "per-table", "label": "average"}],
                      tooltip_runs=tip(("#", MF("match_label")), (NL + "Date: ", MF("match_date")),
                                       (NL + "Market P(home win): ", MH), (NL + "xG P(home win): ", XH),
                                       (NL + "xG: ", MF("home_xg", "sum", "qk")), (" - ", MF("away_xg", "sum", "qk"))))]))

AXP, SCL = Y_("Axis Pos", "avg", "qk"), Y_("Scaled", "avg", "qk")
STY_TIP = [Y_("Team Value", "min", "qk"), Y_("Axis Name"), Y_("Axis Unit"), Y_("Shown Value", "usr", "nk")]
SCLS = Y_("Scaled Sel", "avg", "qk")
PC_Y = (-0.04, 1.52)
add(Sheet("M4 Team Style DNA", sty, rows=f"({SCL.full} + {SCLS.full})", cols=AXP.full,
          title="M4  Style DNA: parallel coordinates of every club",
          subtitle=("One line per club on 8 style axes, each scaled from the lowest club (bottom) to the highest (top); pressing and "
                    "chance prevention are flipped so up = more. Black = {P:Parameter 7}. Click a line to load that club into the Club Lab."),
          bool_filters=[Y_("Global Filter"), Y_("PC Row")], context=True, params_used=["Parameter 7"], no_grid=True,
          fold=[(SCLS.full, "rows")], annotation_fill="#ffffff",
          axis_ranges=[(AXP.full, "cols", 0.6, 9.25), (SCL.full, "rows", *PC_Y), (SCLS.full, "rows", *PC_Y)],
          hide_axes=[(AXP.full, "cols"), (SCL.full, "rows"), (SCLS.full, "rows")],
          annotations=[{"x_axis": AXP.full, "x": k + 1, "y_axis": SCL.full, "y": 1.33, "dx": 0, "dy": 0, "width": 104,
                        "runs": [(nm, True, INK, 8), (NL + un, False, MUTED, 7)]} for k, (nm, un) in enumerate(STYLE_AXES)],
          panes=[Pane(mark="Line"),
                 Pane(mark="Line", pane_id=1, y_axis=SCL.full, color=Y_("league"), lod=[Y_("team")], path=Y_("Axis", "none", "ok"),
                      opacity=0.38, mark_size=0.5, tooltip=STY_TIP + [SCL],
                      tooltip_runs=tip(("#", Y_("team")), (" (", Y_("league")), ")", (NL + "", Y_("Axis Name")),
                                       (": ", Y_("Shown Value", "usr", "nk")), (" (", Y_("Axis Unit")), ")",
                                       (NL + "Position between lowest and highest club: ", SCL), NL + "Click to load this club into the Club Lab")),
                 Pane(mark="Line", pane_id=2, y_axis=SCLS.full, lod=[Y_("team")], path=Y_("Axis", "none", "ok"), mark_color=SEL_COLOR,
                      mark_size=2.2, text=[Y_("End Label", "usr", "nk")], labels=True, tooltip=STY_TIP,
                      tooltip_runs=tip(("#", Y_("team")), " (selected)", (NL + "", Y_("Axis Name")),
                                       (": ", Y_("Shown Value", "usr", "nk")), (" (", Y_("Axis Unit")), ")"))]))
sheets[-1].styles = ""

# ===========================================================================
# D5 TEAM ANATOMY (all)
# ===========================================================================
tm.add(Col("Team Season Filter", "boolean", in_csv=False, formula=f"[team] = {PT} AND {MW} AND {VN}"),
       Col("npxG Diff per Match", "real", "measure", "quantitative", in_csv=False, fmt="*+0.00;-0.00",
           caption="npxG difference per match", formula="(SUM([npxg_for]) - SUM([npxg_against])) / COUNT([match_id])"))
kpi("KPI Team Points", tm, T("Points", "usr", "qk"), "Points (selected club)", filt=T("Team Season Filter"))
kpi("KPI Team npxG Diff", tm, T("npxG Diff per Match", "usr", "qk"), "npxG difference per match", color=BLUE, filt=T("Team Season Filter"))
kpi("KPI Team Possession", sty, Y_("Team Possession", "usr", "qk"), "Possession (share of passes)", filt=Y_("Team KPI Filter"))
kpi("KPI Team PPDA", sty, Y_("Team PPDA", "usr", "qk"), "PPDA (lower = presses more)", filt=Y_("Team KPI Filter"))

NX_, NYL, NYN = N_("X", "avg", "qk"), N_("Line Y", "avg", "qk"), N_("Node Y", "avg", "qk")
NET_Y = (-4.5, 84.5)
add(Sheet("A1 Passing Network", nw, rows=f"({NYL.full} + {NYN.full})", cols=NX_.full,
          title="A1  Who passes to whom? {P:Parameter 7}'s season passing network",
          subtitle=("Node = one of the 14 most-used players at his average touch position (attacking left to right; size = passes "
                    "made + received). Link = the 30 busiest pairs, width = completed open-play passes. Hover a player."),
          bool_filters=[N_("Team Filter")], cat_filters=[(N_("Kind"), ["dir"], True)], params_used=["Parameter 7"], no_grid=True,
          fold=[(NYN.full, "rows")],
          axis_ranges=[(NX_.full, "cols", -4, 124), (NYL.full, "rows", *NET_Y), (NYN.full, "rows", *NET_Y)],
          hide_axes=[(NX_.full, "cols"), (NYL.full, "rows"), (NYN.full, "rows")],
          panes=[Pane(mark="Line"),
                 Pane(mark="Line", pane_id=1, y_axis=NYL.full, color=N_("Line Kind"), lod=[N_("Shape ID"), N_("Pair")],
                      path=N_("Vertex", "none", "ok"), size=N_("Line Width", "usr", "qk"), opacity=0.75,
                      tooltip=[N_("Weight", "min", "qk")],
                      tooltip_runs=tip(("#", N_("Pair")), (NL + "Completed open-play passes between them (both ways): ", N_("Weight", "min", "qk")))),
                 Pane(mark="Circle", pane_id=2, y_axis=NYN.full, color=N_("Position"), size=N_("Involvement", "sum", "qk"),
                      lod=[N_("Player"), N_("Short")], text=[N_("Short")], labels=True, opacity=0.95,
                      tooltip=[N_("Betweenness", "max", "qk"), N_("Strength", "sum", "qk")],
                      tooltip_runs=tip(("#", N_("Player")), (" (", N_("Position")), ")",
                                       (NL + "Passes made + received: ", N_("Involvement", "sum", "qk")),
                                       (NL + "Passes with the other 13: ", N_("Strength", "sum", "qk")),
                                       (NL + "Betweenness (how often he links two others): ", N_("Betweenness", "max", "qk"))))]))

PC = N_("Pass Count", "usr", "qk")
add(Sheet("A2 Pass Matrix", nw, rows=N_("Short").full, cols=N_("Receiver Short").full,
          title="A2  The same network as a matrix: passer (row) x receiver (column)",
          subtitle="Players ordered goalkeeper to most advanced; darker green = more completed passes. Directed, unlike A1.",
          bool_filters=[N_("Team Filter")], cat_filters=[(N_("Kind"), ["dir"], False)], params_used=["Parameter 7"], no_grid=True,
          sorts=[(N_("Short"), N_("Order P", "min", "qk"), "ASC", "rows"), (N_("Receiver Short"), N_("Order R", "min", "qk"), "ASC", "columns")],
          hide_field_labels=True, palette_rules=[(PC, "Pitch green", "interpolated", None, False)],
          styles=(f'<style-rule element="header"><format attr="font-size" value="7" />'
                  f'<format attr="text-orientation" field="{N_("Receiver Short").full}" value="-90" />'
                  f'<format attr="height" field="{N_("Receiver Short").full}" value="56" /></style-rule>'),
          panes=[Pane(mark="Square", color=PC, text=[PC], labels=True,
                      tooltip=[N_("Receiver")],
                      tooltip_runs=tip(("#", N_("Player")), (" > ", N_("Receiver")), (NL + "Completed open-play passes: ", PC)))]))

RX, RY, RYS = Y_("Radar X", "avg", "qk"), Y_("Radar Y", "avg", "qk"), Y_("Radar Y Sel", "avg", "qk")
RAD_X, RAD_Y = (-2.45, 2.45), (-1.3, 1.3)
import math  # noqa: E402


def _lab_x(k):
    sn = math.sin(2 * math.pi * k / 8)
    return round(1.13 * sn + (0.52 if sn > 0.2 else -0.52 if sn < -0.2 else 0), 3)


add(Sheet("A3 Style Radar", sty, rows=f"({RY.full} + {RYS.full})", cols=RX.full,
          title="A3  Style radar: {P:Parameter 7} against its league",
          subtitle="Same 8 axes as M4, bent into a circle. Deep blue = selected club, light blue = the other clubs in its league. "
                   "Rings = lowest, middle and highest of all 80 clubs.",
          bool_filters=[Y_("Global Filter No League"), Y_("Same League")], no_ctx=[Y_("Same League")], context=True,
          params_used=["Parameter 7"], no_grid=True, fold=[(RYS.full, "rows")], annotation_fill="#ffffff",
          axis_ranges=[(RX.full, "cols", *RAD_X), (RY.full, "rows", *RAD_Y), (RYS.full, "rows", *RAD_Y)],
          hide_axes=[(RX.full, "cols"), (RY.full, "rows"), (RYS.full, "rows")],
          annotations=[{"x_axis": RX.full, "x": _lab_x(k), "y_axis": RY.full,
                        "y": round(1.16 * math.cos(2 * math.pi * k / 8), 3), "dx": 0, "dy": 0, "width": 118,
                        "runs": [(nm, True, INK, 8)]} for k, (nm, _u) in enumerate(STYLE_AXES)],
          panes=[Pane(mark="Line"),
                 Pane(mark="Line", pane_id=1, y_axis=RY.full, color=Y_("Radar Colour"), lod=[Y_("Radar Key")],
                      path=Y_("Radar Path", "none", "ok"), opacity=0.8, mark_size=0.5,
                      tooltip=[Y_("team")], tooltip_runs=tip(("#", Y_("Radar Key")))),
                 Pane(mark="Polygon", pane_id=2, y_axis=RYS.full, lod=[Y_("team")], path=Y_("Axis", "none", "ok"),
                      mark_color="#1d4e89", opacity=0.5, tooltip=STY_TIP + [SCL],
                      tooltip_runs=tip(("#", Y_("team")), (NL + "Hover a corner: ", Y_("Axis Name")),
                                       (" = ", Y_("Shown Value", "usr", "nk")), (NL + "Position among all 80 clubs: ", SCL)))]))

# ===========================================================================
# Dashboards
# ===========================================================================
W, H = 1600, 860


HDR_TXT, HDR_SUB2, GOLD = "#14342b", "#2f6b4f", "#b8860b"


def header(d, title, sub, who, tag=""):
    """Football style: a 6-px pitch-green rule, then the question in dark green on the page colour (no dark band)."""
    d.rule(0, 0, W, 8, HDR)
    d.text(run(tag.upper() + "   ", bold=True, color=GOLD, size=9) + run(title, bold=True, color=HDR_TXT, size=15) +
           run("\n" + sub, color=HDR_SUB2, size=9), 0, 8, 1300, 68, bg=PAGE_BG, pad=2)
    d.text(run(who, bold=True, color=HDR_TXT, size=9) + run("\nCS 366 Data Visualization, Fall 2026", color=HDR_SUB2, size=8),
           1300, 8, 300, 68, bg=PAGE_BG, pad=2)


WIDTHS = {"Parameter 1": 240, "Parameter 2": 230, "Parameter 3": 230, "Parameter 4": 180, "Parameter 5": 220,
          "Parameter 6": 280, "Parameter 7": 300, "Parameter 8": 260, "Parameter 9": 220}


def controls(d, include):
    total = sum(WIDTHS[p] for p in include)
    x = 0
    for p in include:
        w = int(WIDTHS[p] * W / total)
        d.param(p, x, 76, w, 48, mode="slider" if p in ("Parameter 2", "Parameter 3", "Parameter 8", "Parameter 9") else "compact")
        x += w


def legend_text(mapping, title):
    s = run(title, bold=True, color=INK, size=9)
    for k, v in mapping.items():
        s += run("■ ", color=v, size=11) + run(k + "    ", color=INK, size=9)
    return s


dashboards = []
d0 = Dash("Kick-off", W, H, bg=PAGE_BG)
d0.rule(0, 0, W, 8, HDR)
d0.text(run("KICK-OFF", bold=True, color=GOLD, size=11) +
        run("\nBeyond the Scoreline", bold=True, color=HDR_TXT, size=24) +
        run("\nChance quality, luck and style in Europe's top four leagues, 2015/16, for club analysts, recruitment scouts, coaches and "
            "football-data journalists.", color=HDR_SUB2, size=11), 0, 8, W, 142, bg=PAGE_BG, pad=10)
n = STATS
intro = (run("The question", bold=True, size=13) +
         run(f"\nIn 2015/16 Leicester City won the Premier League at 5000-1. A league table only counts goals. Using every one of the "
             f"{n.get('n_shots', 0):,} shots taken in {n.get('n_matches', 0):,} matches of the Premier League, La Liga, Serie A and Ligue 1, "
             "each scored for its expected-goals (xG) value, this tool asks: where do goals come from, which results were earned and "
             "which were lucky, how time, score and venue change play, and whether strength, betting markets and playing style line up "
             "with the chances teams create.", size=10, color=INK) +
         run("\n\nHow to use", bold=True, size=13) +
         run("\n1. League, matchweek range, venue and penalties at the top of each page are shared by all five dashboards."
             "\n2. Click a cell, dot or bar to filter the rest of the page; click it again to clear. Hover any mark for details."
             "\n3. Click a team in L2 (Luck) or a line in M4 (Markets & Style) to load it into the season race and the Club Lab "
             "(parameter action), or pick it from the Team list."
             "\n4. Click the + on a League header to drill down League > Team > Player. Click a player in L3 to search for them online."
             "\n5. In the Club Lab, hover a player in the network or the matrix to highlight him in both.",
             size=10, color=INK))
d0.text(intro, 640, 150, 960, 500, pad=16)
pages = (run("Team sheet: five tabs", bold=True, size=13, color=HDR_TXT) + run("\n", size=6) +
         run("\n", size=6) + run("\nCHANCES  C1-C4", bold=True, size=10, color=GOLD) + run("\nWhere do goals come from? Shot map, xG calibration, parallel sets of shot pathways, xG treemap.", size=10, color=INK) +
         run("\n", size=6) + run("\nLUCK  L1-L4", bold=True, size=10, color=GOLD) + run("\nSkill or luck? Points vs expected points, attack vs defence, finishing funnel, season race.", size=10, color=INK) +
         run("\n", size=6) + run("\nMATCH SITUATION  S1-S4", bold=True, size=10, color=GOLD) + run("\nMinute, game state and venue: goals by minute, game-state effects, home-advantage map, season trend.", size=10, color=INK) +
         run("\n", size=6) + run("\nMARKETS & STYLE  M1-M4", bold=True, size=10, color=GOLD) + run("\nDoes the better side win; Elo vs chance share; market vs xG; parallel coordinates of team style.", size=10, color=INK) +
         run("\n", size=6) + run("\nCLUB LAB  A1-A3", bold=True, size=10, color=GOLD) + run("\nOne club's passing network on the pitch, the same network as a matrix, and its style radar.", size=10, color=INK))
d0.text(pages, 0, 150, 640, 500, bg="#ffffff", pad=12)
src = (run("Data (5 public sources, joined in a documented Python pipeline)", bold=True, size=11) +
       run("\nStatsBomb Open Data via github.com/hudl/open-data (events, matches, lineups; 1,517 matches, about 5.4 million events)   |   "
           "football-data.co.uk results and closing odds 2010/11-2015/16 (Pinnacle, Bet365; used for market probabilities and our own Elo "
           "ratings)   |   OpenStreetMap Nominatim (stadium coordinates).", size=9, color=MUTED) +
       run("\nxG = StatsBomb's expected-goals value of each shot (the chance a shot of that type, from that spot, is scored). "
           "Expected points come from simulating every match from its shots' xG.", size=9, color=MUTED))
d0.text(src, 0, 650, W, 145, bg="#ffffff", pad=12)
d0.text(run("Team: ", bold=True, size=10) + run("   |   ".join(TEAM["members"]) + "     Group: " + TEAM["group"], size=10, color=INK),
        0, 795, W, 65, pad=12)
dashboards.append(d0)

d1 = Dash("Chances", W, H, bg=PAGE_BG)
header(d1, "Where do goals come from?", "Pick a league, matchweeks, venue, penalties and a pitch metric. Hover a ribbon in C3; click a club in C4 to filter the pitch.",
       "Page owner: " + OWN["1"], tag="Chances")
controls(d1, ("Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4", "Parameter 5", "Parameter 6"))
for i, nme in enumerate(["KPI Shots", "KPI Goals", "KPI xG", "KPI Conversion", "KPI GmX"]):
    d1.sheet(nme, i * 320, 124, 320, 70, show_title=False)
d1.sheet("C1 Shot Map", 0, 194, 540, 596)
d1.legend("C1 Shot Map", PMET.full, 0, 790, 540, 40)
d1.sheet("C3 Shot Pathways", 540, 194, 1060, 336)
d1.sheet("C2 xG Calibration", 540, 530, 360, 300)
d1.sheet("C4 Who Gets the Chances", 900, 530, 700, 300)
d1.text(legend_text(SHOT_OUT_COLORS, "C3 outcome: ") + legend_text(LEAGUE_COLORS, "     C4 league: "),
        0, 830, W, 30, bg=STRIP_BG, pad=2)
dashboards.append(d1)

d2 = Dash("Luck", W, H, bg=PAGE_BG)
header(d2, "Skill or luck? Results against the chances behind them",
       "Expected points simulate every match from its shots. Click a team in L2 to show its season race in L4.", "Page owner: " + OWN["2"], tag="Luck")
controls(d2, ("Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4", "Parameter 7", "Parameter 8", "Parameter 9"))
for i, nme in enumerate(["KPI Points", "KPI xPts", "KPI Goals For", "KPI xG For"]):
    d2.sheet(nme, i * 400, 124, 400, 70, show_title=False)
d2.sheet("L1 Points vs Expected", 0, 194, 640, 636)
d2.sheet("L2 Attack vs Defence", 640, 194, 960, 330)
d2.sheet("L3 Finishing Skill or Luck", 640, 524, 520, 306)
d2.sheet("L4 Season Race", 1160, 524, 440, 306)
d2.text(legend_text(LEAGUE_COLORS, "League: ") + run("   Points: ", bold=True, size=9) + legend_text(KIND_COLORS, "") +
        run("   Finishing: ", bold=True, size=9) + legend_text(FIN_COLORS, ""), 0, 830, W, 30, bg=STRIP_BG, pad=2)
dashboards.append(d2)

d3 = Dash("Match Situation", W, H, bg=PAGE_BG)
header(d3, "How do time, the score and the venue change a match?",
       "Minute profiles, game-state exposure, home advantage by stadium and the season trend. Click a club on the map to filter the page.",
       "Page owner: " + OWN["3"], tag="Match situation")
controls(d3, ("Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4", "Parameter 5"))
for i, nme in enumerate(["KPI Level Share", "KPI Home PPG", "KPI Away PPG", "KPI Goals per Match"]):
    d3.sheet(nme, i * 400, 124, 400, 70, show_title=False)
d3.sheet("S3 Home Advantage Map", 0, 194, 560, 596)
d3.legend("S3 Home Advantage Map", HADV.full, 0, 790, 560, 40)
d3.sheet("S1 Minute Profile", 560, 194, 1040, 330)
d3.sheet("S2 Game State Effect", 560, 524, 500, 306)
d3.sheet("S4 Season Trend", 1060, 524, 540, 306)
d3.text(legend_text(LEAGUE_COLORS, "League: ") + run("   S1 lines: ", bold=True, size=9) +
        legend_text({"Goals": INK, "xG": EXPECTED}, ""), 0, 830, W, 30, bg=STRIP_BG, pad=2)
dashboards.append(d3)

d4 = Dash("Markets & Style", W, H, bg=PAGE_BG)
header(d4, "Do strength, the market and style line up with chance quality?",
       "Click a margin band in M1 to filter M2-M3. Click a club's line in M4 to load it into the Club Lab.",
       "Page owners: " + OWN["4"], tag="Markets & style")
controls(d4, ("Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4", "Parameter 7"))
d4.sheet("M1 Does the Better Side Win", 0, 124, 800, 353)
d4.sheet("M2 Strength vs Chance Share", 800, 124, 800, 353)
d4.sheet("M3 Market vs Chance Quality", 0, 477, 800, 353)
d4.sheet("M4 Team Style DNA", 800, 477, 800, 353)
d4.text(legend_text(OUTCOME_COLORS, "M1: ") + run("  M3: ", bold=True, size=9) + legend_text(RESULT_COLORS, "") +
        legend_text({**LEAGUE_COLORS, "Selected club (thick)": SEL_COLOR}, "  M4: "), 0, 830, W, 30, bg=STRIP_BG, pad=2)
dashboards.append(d4)

d5 = Dash("Club Lab", W, H, bg=PAGE_BG)
header(d5, "How does one club build its chances?",
       "Pick a club (or click one in L2 / M4). Network and matrix are season totals; the radar and tiles follow matchweeks and venue.",
       "Page owners: " + OWN["5"], tag="Club lab")
controls(d5, ("Parameter 7", "Parameter 2", "Parameter 3", "Parameter 4"))
d5.sheet("A1 Passing Network", 0, 124, 800, 636)
d5.text(legend_text(POS_COLORS, "A1 nodes: ") + run("   Link width = passes between the pair", size=9, color=INK),
        0, 760, 800, 70, bg="#ffffff", pad=8)
d5.sheet("A3 Style Radar", 800, 124, 520, 320)
for i, nme in enumerate(["KPI Team Points", "KPI Team npxG Diff", "KPI Team Possession", "KPI Team PPDA"]):
    d5.sheet(nme, 1320, 124 + i * 80, 280, 80, show_title=False)
d5.sheet("A2 Pass Matrix", 800, 444, 800, 386)
d5.text(run("Read across: A1 and A2 are one network in two idioms (node-link vs adjacency matrix); M4 and A3 are one style "
            "table in parallel and radial axis orientation.", size=9, color=INK), 0, 830, W, 30, bg=STRIP_BG, pad=2)
dashboards.append(d5)

acts = [
    filter_action("ACT_D1_TREE", "Click a box to filter the pitch, calibration and tiles to that club", d1.name, "C4 Who Gets the Chances",
                  exclude="C4 Who Gets the Chances", fields=["Team"]),
    highlight_action("ACT_D1_HL", "Hover a ribbon to trace its outcome", d1.name, "C3 Shot Pathways", ["Outcome"]),
    param_action("ACT_D2_TEAM", "Click a team to show its season race", d2.name, "L2 Attack vs Defence", T("team").full, "Parameter 7"),
    filter_action("ACT_D2_PLAYERS", "Click a team to filter its players", d2.name, "L2 Attack vs Defence",
                  exclude="L2 Attack vs Defence", fields=["Team"]),
    url_action("ACT_D2_SEARCH", "Search this player online", d2.name, "L3 Finishing Skill or Luck",
               "https://en.wikipedia.org/w/index.php?search=<" + PLF("player").full + "> footballer"),
    filter_action("ACT_D3_MAP", "Click a club to filter the Match Situation page", d3.name, "S3 Home Advantage Map", exclude="S3 Home Advantage Map",
                  fields=["Team"]),
    highlight_action("ACT_D3_HL", "Hover a league to highlight it", d3.name, "S2 Game State Effect", ["League"]),
    filter_action("ACT_D4_BAND", "Click a margin band to filter the match views", d4.name, "M1 Does the Better Side Win",
                  exclude="M1 Does the Better Side Win", fields=["xG margin (absolute)"]),
    highlight_action("ACT_D4_HL", "Hover a league to highlight it", d4.name, "M4 Team Style DNA", ["League"]),
    param_action("ACT_D4_TEAM", "Click a club to load it into the Club Lab", d4.name, "M4 Team Style DNA", Y_("team").full, "Parameter 7"),
    highlight_action("ACT_D5_NODE", "Hover a player to highlight him in the matrix", d5.name, "A1 Passing Network", ["Short"]),
    highlight_action("ACT_D5_ROW", "Hover a passer to highlight him in the network", d5.name, "A2 Pass Matrix", ["Short"]),
]

for sh in sheets:
    for p in GLOBAL:
        if p not in sh.params_used:
            sh.params_used.append(p)

xml = workbook_xml([sh_ds, tm, pt, pl, gs, mt, ss, sty, nw], P, sheets, dashboards, acts, active=ACTIVE, use_map=True)
out = OUTDIR / f"{OUTNAME}.twbx"
package(xml, out, {f: TAB / f for f in ["shots.csv", "team_matches.csv", "points_long.csv", "players.csv", "game_states.csv", "matches.csv",
                                         "shot_sets.csv", "style_long.csv", "pass_network.csv"]},
        {"pitch_half_vertical.png": ROOT / "figures" / "pitch" / "pitch_half_vertical.png"})
(ROOT / "build").mkdir(exist_ok=True)
(ROOT / "build" / f"{OUTNAME}.twb").write_text(xml, encoding="utf-8")
(ROOT / "build" / "layout.json").write_text(json.dumps({d.name: d.layout for d in dashboards}, indent=1))
print(out, f"{out.stat().st_size / 1e6:.1f} MB", len(sheets), "sheets", len(dashboards), "dashboards")
