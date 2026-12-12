# Beyond the Scoreline: CS 366 Data Visualization semester project (Fall 2026)

Chance quality, luck and style in Europe's top four football leagues, 2015/16. Built from the StatsBomb open data published at
[github.com/hudl/open-data](https://github.com/hudl/open-data), joined with football-data.co.uk closing odds, our own Elo ratings and
OpenStreetMap stadium coordinates. Five linked Tableau tabs (Chances, Luck, Match Situation, Markets & Style, Club Lab) contain 19 visualizations, including parallel sets of every shot,
an xG treemap, parallel coordinates and a radar of team style, and each club's passing network as a node-link diagram on the pitch and as a matrix.

## Deliverables (`deliverables/`)
| File | Task |
|---|---|
| `Task2_Dataset_EDA_BeyondTheScoreline.pptx` | Task 2: dataset, abstraction, complexity, pre-processing, EDA, task abstraction (due 13 Dec) |
| `Beyond_the_Scoreline.twbx` | Task 3: packaged Tableau workbook (Kick-off guide + 5 tabs: Chances, Luck, Match Situation, Markets & Style, Club Lab; data and pitch image included) |
| `Final_Presentation_BeyondTheScoreline.pptx` | Task 3: 10-minute presentation (speaker notes with timings and demo clicks) |
| `Project_Report_BeyondTheScoreline_LaTeX_Overleaf.zip` | Report in the official IEEE VGTC template: upload to Overleaf, compile `beyond_the_scoreline_report.tex` (pdfLaTeX + BibTeX) |
| `Project_Report_BeyondTheScoreline.pdf` | The compiled VGTC report (Tectonic build of the same source) |
| `Project_Report_BeyondTheScoreline.docx` | Same report as a two-column Word version |
| `Demo_Script.md` | Who says what and which clicks to make, minute by minute |

## Before submitting
Set the group name (and check members) in `team.json`, then rebuild with steps 3-6 below.

## Reproduce
```
python pipeline/00_download.py          # 3,034 event/lineup JSON files from hudl/open-data (about 15-50 min)
python pipeline/01b_geocode_stadiums.py # stadium coordinates (cached in data/raw/nominatim_cache.json)
python pipeline/01_build_dataset.py     # raw -> data/clean (about 1 min); every count in data/clean/cleaning_log.json
python pipeline/01c_expert_tables.py    # parallel-set ribbons, style axes, passing networks (about 2 min) -> network_stats.json
python pipeline/02_eda.py               # EDA figures + data/clean/eda_stats.json
python pipeline/02b_insight_stats.py    # numbers behind every dashboard insight -> insight_stats.json
python pipeline/03_build_workbook.py    # Tableau workbook
python tools/capture_dashboards.py      # dashboard screenshots (Tableau Desktop 2026.2 must be installed)
python pipeline/04_build_decks.py       # both PowerPoint decks
python pipeline/05_build_report.py      # LaTeX + Word report
python tools/compile_vgtc.py report/latex beyond_the_scoreline_report.tex deliverables/Project_Report_BeyondTheScoreline.pdf   # PDF via Tectonic
```
The PDF step needs Tectonic (`tools/tectonic/tectonic.exe`, the `TECTONIC` variable, or the copy in the sibling Storm Toll folder); it compiles a scratch copy whose `vgtc.cls` gains a XeTeX graphics branch, while the submitted LaTeX zip keeps the unmodified template for pdfLaTeX on Overleaf.
The raw downloads (`data/raw/`, about 440 MB: StatsBomb event JSON and football-data.co.uk CSVs for 2010/11-2015/16, downloaded 1 Dec 2026) are not in this repository; `00_download.py` fetches them. The cleaned tables in `data/clean/` are included, so you can start from `03_build_workbook.py`.

## Design notes
- Main table: 37,888 shots x 59 attributes. Supporting: matches, team-matches, game-state exposure, players, points (long form).
- Every score was rebuilt from the event stream (0 mismatches with official results); club names across sources mapped from agreeing results.
- Set pieces = direct set-piece shots or shots from a set-piece delivery (StatsBomb's possession-level `play_pattern` would label ~40% of xG as set-piece xG).
- Game-state rates are per 90 minutes spent in that state; PPDA is always computed from summed counts.
- Colour system: navy = actual, teal = xG expected, blue/red = better/worse (won/lost, home/away), gold = neutral; league hues purple/ochre/green/magenta,
  minimum CIELAB distance 23.8 under deuteranopia, protanopia and tritanopia (`tools/cvd_check.py`).
- Look and naming: a thin pitch-green rule with a gold tab tag above each page (no dark title band), named tabs instead of numbered pages, and view codes by tab: C1-C4 Chances, L1-L4 Luck, S1-S4 Match Situation, M1-M4 Markets & Style, A1-A3 Club Lab. The Assignment 2 EDA workbook uses Spread (D1-D4), Pairs (P1-P4), Breakdowns (B1-B4), Season Clock (W1-W3) and Venues (H1-H3). Decks use Cambria headings, a pitch-green side stripe and gold kickers.
- Expert views (Lectures 15-22): Tableau has no parallel-set, network or radar marks, so `01c_expert_tables.py` pre-computes their geometry
  (ribbon polygons for 30 League x Venue x Penalties settings, pitch lines, node positions, radar rings) and the workbook draws it with
  polygon and line marks. Passing networks use completed open-play passes among each club's 14 most-used players (season totals).
- The workbook is generated as XML by `pipeline/twb_builder.py` (background image for the pitch, parameter action, fixed axes);
  `reference/twb_2026.2.0.xsd` is Tableau's published schema used to get those elements right.

## Data credits
Event data: StatsBomb open data ([github.com/hudl/open-data](https://github.com/hudl/open-data)). Odds and results: football-data.co.uk. Stadium coordinates: © OpenStreetMap contributors (Nominatim).
