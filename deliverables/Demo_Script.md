# Demo script: Beyond the Scoreline (10 minutes, strict)

Open `Beyond_the_Scoreline.twbx` in Tableau **before** the slot starts, on the *Start Here* tab. Keep the final slides open in a second window.
Reset all controls to their defaults before starting (League = All, matchweeks 1-38, Venue = All, Penalties = Exclude).

| Time | Who | Screen | What to say / click |
|---|---|---|---|
| 0:00-0:20 | Ahmed | Slide 1 | Group, members, the question: "a table counts goals; we look at the chances behind them". |
| 0:20-1:20 | Ahmed | Slide 2 | 5.3 million raw events -> 37,888 shots; 6 datasets joined; complexity (nested JSON, name matching, stoppage time, every score rebuilt, 0 mismatches). |
| 1:20-2:00 | Ahmed | Slide 3 | The four objectives {action, target} and their stakeholders. |
| 2:00-3:30 | Ahmed | Tableau: *1 Where Goals Come From* | V1: point at the dark cells in front of goal. Switch **Pitch metric** to *Goals minus xG per 100 shots*, then back. V3: click **Through ball / Foot, ground**: V1 and V2 filter; click again to clear. V2: dots on the diagonal = xG is trustworthy. V4: hover *Serie A* (fewest shots inside the box, most under pressure). |
| 3:30-5:30 | Muhammad | *2 Skill or Luck* | V5: Leicester +14.8 points vs expected, Toulouse -20.1. Drag **Top N** to 20. V6: click **Leicester City**: V8 switches to Leicester (parameter action) and V7 shows its players. V8: the gap was +9.3 at halfway and kept growing. V7: Bale, Ibrahimovic, Suarez above +1.96; click a player to open a web search. Click Leicester again to clear. |
| 5:30-7:00 | Zaid | *3 Time Score and Venue* | KPIs: 1.60 home vs 1.14 away points per match. V11: click **Sevilla** (2.26 home vs 0.47 away): V9, V10, V12 filter. Clear. V9: the 80-84 window. V10: trailing teams shoot more, leaders create more xG per 90. Set **Venue** = Away, then back to All. |
| 7:00-8:00 | Ahmed / Muhammad / Zaid | *4 Strength Markets and Style* | V13: xG winner wins 41% of close games, 83% with a 2+ xG margin; click *a. under 0.5 xG* to filter V14-V15, then clear. V14: Elo predicts chance share but boxes overlap. V15: market vs xG r = 0.54. V16: Leicester at 42% possession, a counter-attacking champion. |
| 8:00-8:40 | Zaid | Slide 8 | Key insights (pattern, anomaly, relationship, trend, implication). |
| 8:40-9:10 | Muhammad | Slide 9 | Design decisions (position first, line only for ordered keys, colour-blind-safe palette, interactions). |
| 9:10-9:40 | Zaid | Slide 10 | Reflection and limitations. |
| 9:40-10:00 | All | Slide 11 | Who did what. Stop. |

If Tableau is slow: use the dashboard screenshots on slides 4-7 and describe the clicks instead.
