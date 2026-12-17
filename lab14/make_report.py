"""Lab 14 submission for Beyond the Scoreline (group Oculus Datorum): Word report + Tableau workbook + zip."""
import json
import os
import shutil
import zipfile

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

D = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(D)
FIG = os.path.join(PROJ, "figures")
ST = json.load(open(os.path.join(PROJ, "data", "clean", "lab14_stats.json"), encoding="utf-8"))
SUB = os.path.join(D, "submission"); os.makedirs(SUB, exist_ok=True)
BASE = "Lab14_Group_Oculus_Datorum"
OUT = os.path.join(SUB, BASE + ".docx")
TWBX = os.path.join(SUB, BASE + "_Discipline_Dashboard.twbx")
shutil.copy(os.path.join(PROJ, "deliverables", "Lab14_Discipline_Dashboard_BeyondTheScoreline.twbx"), TWBX)
MEMBERS = ["Ahmed Ali", "Luqman Shahzad", "Muhammad Iqrar"]

doc = Document()
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
for s in doc.sections:
    s.left_margin = s.right_margin = Inches(0.9); s.top_margin = s.bottom_margin = Inches(0.8)
    fp = s.footer.paragraphs[0]
    fp.text = "CS 366 Data Visualization  |  Lab 14  |  Group Oculus Datorum: " + ", ".join(MEMBERS)
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.runs[0].font.size = Pt(9); fp.runs[0].font.color.rgb = RGBColor(0x66, 0x66, 0x66)
fig = [0]


def P(text, bold=False, size=None, align=None, italic=False, space=6):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if align is not None: p.alignment = align
    p.paragraph_format.space_after = Pt(space)
    return p


def H(t, l=1): doc.add_heading(t, l)


def B(text, lead=None):
    p = doc.add_paragraph(style="List Bullet")
    if lead: p.add_run(lead).bold = True
    p.add_run(text)


def IMG(path, cap, w=6.6):
    doc.add_picture(path, width=Inches(w))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    fig[0] += 1
    P(f"Figure {fig[0]}: {cap}", italic=True, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, space=10)


def TABLE(rows, widths=None):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Light Grid Accent 1"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ""; r = c.paragraphs[0].add_run(str(v)); r.font.size = Pt(9.5); r.bold = i == 0
            if widths: c.width = Inches(widths[j])
    doc.add_paragraph()


Y, RP = ST["yellows_per_team_match"], ST["red_ppm"]

# ---------------------------------------------------------------- cover
P("National University of Sciences and Technology (NUST)", bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER, space=2)
P("School of Electrical Engineering and Computer Science", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space=2)
P("Department of Computing", size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space=24)
P("CS 366: Data Visualization", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=4)
P("Lab 14: Complex Engineering Problem - Project Development Using Power BI / Tableau", bold=True, size=13, align=WD_ALIGN_PARAGRAPH.CENTER, space=24)
TABLE([["Field", "Details"], ["Group name", "Oculus Datorum"], ["Group members", "1. Ahmed Ali\n2. Luqman Shahzad\n3. Muhammad Iqrar"],
       ["Class", "BSDS 2024 2A (2K24 BSDS-A)"],
       ["Semester project", "Beyond the Scoreline: chance quality, luck and style in Europe's top four leagues, 2015/16"],
       ["Tool", "Tableau Desktop 2026.2"], ["Instructor / Lab Engineer", "Dr. Arham Muslim / Ms. Aamina Jadoon"], ["Date", "17 December 2026"]], [1.8, 4.6])
P("CLO 2: Apply data pre-processing and visualization principles to real-world data sets.", size=10)
P("CLO 4: Develop interactive dashboards using modern visualization tools to solve complex data-driven problems.", size=10)
doc.add_page_break()

# ---------------------------------------------------------------- Task A
H("Task A: Selection of an Unaddressed Analytical Objective")
P("Our EDA produced five objectives, each already served by one tab of the Beyond the Scoreline workbook:")
TABLE([["#", "Objective {action, target}", "Tab"],
       ["O1", "Locate + discover where high-quality chances occur", "Chances (C1-C4)"],
       ["O2", "Identify + compare over/under-performers against xG", "Luck (L1-L4)"],
       ["O3", "Discover how minute, score and venue change play", "Match Situation (S1-S4)"],
       ["O4", "Identify correlations between chances, Elo, markets and style", "Markets & Style (M1-M4)"],
       ["O5", "Explore one club's passing network and style", "Club Lab (A1-A3)"],
       ["O6 (new)", "Compare + identify discipline and refereeing: cards, fouls and the cost of a red card", "Discipline (F1-F5, this lab)"]],
      [0.8, 3.7, 2.1])
P("Selected objective (O6). The integrated match table has carried football-data.co.uk fouls, yellow and red cards and the referee "
  "of every match since Task 2, but no tab uses them. O6 asks:", space=4)
P("\"How do discipline and refereeing differ across leagues, venues and referees, do pressing teams foul more, and what does a red card cost in points?\"",
  italic=True, space=6)
B(" coaching staff (risk of playing a high press against a strict referee), club analysts, and football journalists covering referee bias.", "Stakeholders:")
B(" {Compare, Identify} on distributions and outliers (referees, leagues), and {Correlate} for fouls vs pressing.", "Munzner task abstraction (Why):")

# ---------------------------------------------------------------- pre-processing
H("Data Pre-processing")
P("Script pipeline/07_lab14_discipline.py prepares a dedicated table from the project's cleaned data:")
B(f" the match table stores home and away columns side by side; it was reshaped to one row per team per match ({ST['team_matches']:,} rows from "
  f"{ST['matches']:,} matches), so home and away can be compared with one field (venue).", "Wide to long:")
B(" fouls, yellow and red cards (football-data.co.uk) were joined by match and team to the StatsBomb team-match table, adding the pressing counts "
  "(opponent passes in their own 60% and our defensive actions there) that define PPDA. Every row matched; the script asserts it.", "Join:")
B(f" referee names were trimmed and filled from the second source where StatsBomb had none; {ST['unknown_ref_matches']} matches still had no referee. "
  "They are labelled \"Unknown\" and excluded only from the referee view.", "Missing values:")
B(" every rate is computed in Tableau from sums (cards per match = SUM(cards) / COUNTD(match); PPDA = SUM / SUM, never an average of ratios), so "
  f"filters never distort it. Referees with fewer than 10 matches are hidden in F1 to avoid noisy rates ({ST['referees_10plus']} remain).", "Rates and thresholds:")

# ---------------------------------------------------------------- Task B
doc.add_page_break()
H("Task B: Dashboard Development")
P("A separate dashboard tab, \"Discipline\", was created (file " + os.path.basename(TWBX) + ") in the project's football style. It has five "
  "visualisations: the top row compares referees, leagues/venues and red cards; the bottom row covers the causes (pressing) and timing (season).")
IMG(os.path.join(FIG, "lab14", "Discipline.png"), "The Discipline dashboard (all leagues, matchweeks 1-38), rendered in Tableau Desktop.")

H("Visualisations (What / Why / How)", 2)
VIEWS = [
    ("F1", "F1 Referee strictness scatterplot",
     "What: one item per referee, two quantitative attributes plus league (categorical). Why: identify outliers (strict or away-biased referees) and compare leagues. "
     "How: point marks on two position channels; hue = league (colour-blind-safe four-hue set); a reference line marks the average away share.", 5.2),
    ("F2", "F2 Yellow cards by league and venue",
     "What: quantitative rate by two categorical keys. Why: compare home vs away. How: aligned bars on a common zero baseline, "
     "venue on hue (blue home, red away), values labelled.", 3.6),
    ("F3", "F3 The cost of a red card",
     "What: points per match by league and red-card status. Why: compare. How: aligned bars with the project's good/bad colours (blue = no red, red = had a red).", 3.6),
    ("F4", "F4 Fouls vs pressing",
     "What: one item per club, PPDA and fouls per match. Why: correlate. How: scatterplot, PPDA axis reversed so harder pressing sits to the right, hue = league.", 5.2),
    ("F5", "F5 Cards through the season",
     "What: ordered key (4-matchweek block) and a rate. Why: discover a trend. How: one line per league; lines are valid because the key is ordered.", 5.2),
]
for code, name, txt, w in VIEWS:
    P(name, bold=True, space=2)
    P(txt, size=10)
    IMG(os.path.join(FIG, "lab14", f"{code}_Discipline.png"), name + ".", w=w)

H("Titles, labels and accuracy", 2)
B(" question titles, how-to-read subtitles, axis titles, data labels on bars, and one colour legend strip along the bottom.", "Labelling:")
B(" bar axes start at zero; rates are built from sums; small-sample referees are filtered; the reversed PPDA axis is named in its title.", "Accuracy:")
B(" league hues keep a minimum CIELAB distance of 23.8 under three colour-vision deficiencies (project palette); no grey data marks.", "Colour:")

H("Interactive features", 2)
TABLE([["Feature", "How to use it", "Effect"],
       ["League parameter", "League drop-down", "All five views show one league (Figure 7)"],
       ["Matchweek range", "From / To matchweek sliders", "Every rate recomputes for that part of the season"],
       ["Filter action (F2)", "Click a league bar", "F1, F3, F4, F5 filter to that league"],
       ["Filter action (F4)", "Click a club", "Other views show only that club's matches"],
       ["Highlight actions", "Hover a league in F1 or F5", "The league is highlighted across views"],
       ["Tooltips", "Hover any mark", "Referee / club, matches, cards, fouls, points"]],
      [1.6, 2.2, 2.8])
IMG(os.path.join(FIG, "lab14pl", "Discipline.png"), "Interactivity: League = Premier League. F1 now shows only Premier League referees and F3 shows a red card costs 0.73 points per match there.")

# ---------------------------------------------------------------- Task C
doc.add_page_break()
H("Task C: Demonstration Notes and Insights")
P("Demo order (about 4 minutes): objective (Task A table) -> F2 home vs away -> F1 referees (hover the outliers) -> F3 red cards -> F4 pressing "
  "-> F5 season -> live: League = Premier League, then click a league in F2 and a club in F4.")
H("Insights", 2)
B(f" in every league the away team is booked more: La Liga {Y['La Liga|Away']:.2f} vs {Y['La Liga|Home']:.2f} yellows per match, Serie A "
  f"{Y['Serie A|Away']:.2f} vs {Y['Serie A|Home']:.2f}, Ligue 1 {Y['Ligue 1|Away']:.2f} vs {Y['Ligue 1|Home']:.2f}, Premier League "
  f"{Y['Premier League|Away']:.2f} vs {Y['Premier League|Home']:.2f}. Overall {ST['away_yellow_share_all'] * 100:.1f}% of yellows go to away sides.",
  "1. Away teams get booked more.")
B(f" a team that receives a red card averages {ST['red_ppm_all']['Had a red card']:.2f} points against {ST['red_ppm_all']['No red card']:.2f} "
  f"without one, about half a point per match. The gap is largest in the Premier League ({RP['Premier League']['Had a red card']:.2f} vs "
  f"{RP['Premier League']['No red card']:.2f}). {ST['red_share'] * 100:.1f}% of team-matches include a red card.", "2. A red card costs about half a point.")
B(f" yellows per team-match range from {ST['ypm_by_league']['Premier League']:.2f} (Premier League) to {ST['ypm_by_league']['La Liga']:.2f} (La Liga). "
  f"Referees range from {ST['most_lenient_ref'][1]:.1f} cards per match ({ST['most_lenient_ref'][0][0]}) to {ST['strictest_ref'][1]:.1f} "
  f"({ST['strictest_ref'][0][0]}); referees cluster by league in F1, so the league sets the standard more than the individual.", "3. Leagues, not just referees, set the strictness.")
B(f" the correlation between PPDA and fouls per match across 80 clubs is r = {ST['corr_fouls_ppda']:+.2f}: clubs that press harder (lower PPDA) foul "
  f"somewhat more. {ST['most_fouling_team'][0][1]} commit the most fouls ({ST['most_fouling_team'][1]:.1f} per match), "
  f"{ST['least_fouling_team'][0][1]} the fewest ({ST['least_fouling_team'][1]:.1f}).", "4. Pressing comes with fouls, mildly.")
b = ST["yellows_by_block"]
B(f" cards do not rise late in the season; yellows per team-match fall from {b['1']:.2f} (matchweeks 5-8) to {b['9']:.2f} (37-38).", "5. No end-of-season card rise.")
H("Limitations", 2)
B(" a red card may be a result of losing, not only its cause; F3 shows association, not effect.", "Direction:")
B(" one season (2015/16) and four leagues; referee rates rest on 10-38 matches each.", "Sample:")
H("Expected questions (prepared answers)", 2)
B(" the scatterplot uses two position channels, the most accurate, for the two attributes we judge referees on; colour is only for league.", "Why a scatterplot for referees?")
B(" bars on a common baseline make home vs away a length comparison; a pie or stacked bar would hide the small differences.", "Why side-by-side bars in F2/F3?")
B(" averaging per-match PPDA over-weights low-action matches; summing numerator and denominator gives the true season rate.", "Why sums, not averages of ratios?")

H("Submitted files", 2)
B(" " + os.path.basename(TWBX) + " - packaged Tableau workbook (data included).", "Workbook:")
B(" this report.", "Report:")
B(" 07_lab14_discipline.py - pre-processing and workbook build script.", "Code:")
doc.save(OUT)

zp = os.path.join(SUB, BASE + ".zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(OUT, os.path.basename(OUT)); z.write(TWBX, os.path.basename(TWBX))
    z.write(os.path.join(PROJ, "pipeline", "07_lab14_discipline.py"), "code/07_lab14_discipline.py")
print(OUT, zp)
