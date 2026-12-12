# Demo script: Beyond the Scoreline (10 minutes, strict)

Open `Beyond_the_Scoreline.twbx` in Tableau **before** the slot starts, on the *Start Here* tab. Keep the final slides open in a second window.
Reset all controls to their defaults before starting (League = All, matchweeks 1-38, Venue = All, Penalties = Exclude).

| Time | Who | Screen | What to say / click |
|---|---|---|---|
| 0:00-0:20 | Ahmed | Slide 1 | Group, members, the question: "a table counts goals; we look at the chances behind them". |
| 0:20-1:10 | Ahmed | Slide 2 | 5.3 million raw events -> 37,888 shots; 6 datasets joined; complexity (nested JSON, name matching, stoppage time, every score rebuilt, 0 mismatches). |
| 1:10-1:40 | Ahmed | Slide 3 | The five objectives {action, target} and their stakeholders. |
| 1:40-3:00 | Ahmed | Tableau: *1 Where Goals Come From* | V1: dark cells in front of goal; switch **Pitch metric** to *Goals minus xG per 100 shots*, then back. V3 (parallel sets): hover the red **Goal** ribbon and trace it back: through balls convert 30.6%, ground passes 6.4%; a quarter of shots are blocked. V2: dots on the diagonal = xG is trustworthy. V4 (treemap): click **BAR**: V1, V2 and the tiles filter to Barcelona; click again to clear. |
| 3:00-4:30 | Muhammad | *2 Skill or Luck* | V5: Leicester +14.8 points vs expected, Toulouse -20.1. Drag **Top N** to 20. V6: click **Leicester City**: V8 switches to Leicester (parameter action) and V7 shows its players. V7: Bale, Ibrahimovic, Suarez above +1.96. Click Leicester again to clear. |
| 4:30-5:45 | Zaid | *3 Time Score and Venue* | KPIs: 1.60 home vs 1.14 away points per match. V11: click **Sevilla** (2.26 home vs 0.47 away): V9, V10, V12 filter. Clear. V9: the 80-84 window. V10: trailing teams shoot more, leaders create more xG per 90. |
| 5:45-6:45 | Ahmed / Muhammad / Zaid | *4 Strength Markets and Style* | V13: xG winner wins 41% of close games, 83% with a 2+ xG margin; click *a. under 0.5 xG* to filter V14-V15, then clear. V16 (parallel coordinates): Leicester's black line is low on possession, high on pass length and chances made; possession and pass length cross. Click **Barcelona's** line: it becomes the selected club. |
| 6:45-8:00 | Ahmed / Muhammad / Zaid | *5 Team Anatomy* | Barcelona is loaded. V17: a dense network (hub Busquets, 21%). V19: the biggest radar shape in La Liga. Set **Team** = Leicester City: V17 funnels through Drinkwater (32% of passes) and down the right to Mahrez. Hover **Drinkwater** in V17: his row lights up in V18. V18: Drinkwater -> Mahrez 261, the return only 172. |
| 8:00-8:40 | Zaid | Slide 9 | Key insights (pattern, anomaly, relationship, trend, style, implication). |
| 8:40-9:10 | Muhammad | Slide 10 | Design decisions (position first, idiom follows the data type, colour-blind-safe palette, interactions). |
| 9:10-9:40 | Zaid | Slide 11 | Reflection and limitations. |
| 9:40-10:00 | All | Slide 12 | Who did what. Stop. |

If Tableau is slow: use the dashboard screenshots on slides 4-8 and describe the clicks instead.
