# Demo script: Beyond the Scoreline (10 minutes, strict)

Open `Beyond_the_Scoreline.twbx` in Tableau **before** the slot starts, on the *Kick-off* tab. Keep the final slides open in a second window.
Reset all controls to their defaults before starting (League = All, matchweeks 1-38, Venue = All, Penalties = Exclude).

| Time | Who | Screen | What to say / click |
|---|---|---|---|
| 0:00-0:20 | Ahmed | Slide 1 | Group, members, the question: "a table counts goals; we look at the chances behind them". |
| 0:20-1:10 | Ahmed | Slide 2 | 5.3 million raw events -> 37,888 shots; 6 datasets joined; complexity (nested JSON, name matching, stoppage time, every score rebuilt, 0 mismatches). |
| 1:10-1:40 | Ahmed | Slide 3 | The five objectives {action, target} and their stakeholders. |
| 1:40-3:00 | Ahmed | Tableau: *Chances* | C1: dark cells in front of goal; switch **Pitch metric** to *Goals minus xG per 100 shots*, then back. C3 (parallel sets): hover the red **Goal** ribbon and trace it back: through balls convert 30.6%, ground passes 6.4%; a quarter of shots are blocked. C2: dots on the diagonal = xG is trustworthy. C4 (treemap): click **BAR**: C1, C2 and the tiles filter to Barcelona; click again to clear. |
| 3:00-4:30 | Muhammad | *Luck* | L1: Leicester +14.8 points vs expected, Toulouse -20.1. Drag **Top N** to 20. L2: click **Leicester City**: L4 switches to Leicester (parameter action) and L3 shows its players. L3: Bale, Ibrahimovic, Suarez above +1.96. Click Leicester again to clear. |
| 4:30-5:45 | Zaid | *Match Situation* | KPIs: 1.60 home vs 1.14 away points per match. S3: click **Sevilla** (2.26 home vs 0.47 away): S1, S2, S4 filter. Clear. S1: the 80-84 window. S2: trailing teams shoot more, leaders create more xG per 90. |
| 5:45-6:45 | Ahmed / Muhammad / Zaid | *Markets & Style* | M1: xG winner wins 41% of close games, 83% with a 2+ xG margin; click *a. under 0.5 xG* to filter M2-M3, then clear. M4 (parallel coordinates): Leicester's black line is low on possession, high on pass length and chances made; possession and pass length cross. Click **Barcelona's** line: it becomes the selected club. |
| 6:45-8:00 | Ahmed / Muhammad / Zaid | *Club Lab* | Barcelona is loaded. A1: a dense network (hub Busquets, 21%). A3: the biggest radar shape in La Liga. Set **Team** = Leicester City: A1 funnels through Drinkwater (32% of passes) and down the right to Mahrez. Hover **Drinkwater** in A1: his row lights up in A2. A2: Drinkwater -> Mahrez 261, the return only 172. |
| 8:00-8:40 | Zaid | Slide 9 | Key insights (pattern, anomaly, relationship, trend, style, implication). |
| 8:40-9:10 | Muhammad | Slide 10 | Design decisions (position first, idiom follows the data type, colour-blind-safe palette, interactions). |
| 9:10-9:40 | Zaid | Slide 11 | Reflection and limitations. |
| 9:40-10:00 | All | Slide 12 | Who did what. Stop. |

If Tableau is slow: use the dashboard screenshots on slides 4-8 and describe the clicks instead.
