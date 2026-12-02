"""Draw the pitch background images used by the Tableau shot maps (StatsBomb 120 x 80 yard coordinates).

pitch_half_vertical.png: attacking half seen from behind the shooter, goal at the top.
  image x axis = StatsBomb y (0 left .. 80 right), image y axis = StatsBomb x (60 bottom .. 120 top, plus 2 yd behind the goal).
The Tableau mapping (left/right/top/bottom) in 03_build_workbook.py must match EXTENT below.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "pitch"
OUT.mkdir(parents=True, exist_ok=True)
EXTENT = {"left": 0, "right": 80, "bottom": 60, "top": 122}
LINE, BG = "#9aa5b1", "#f7f8f5"


def half_vertical(path, scale=12):
    w, h = EXTENT["right"] - EXTENT["left"], EXTENT["top"] - EXTENT["bottom"]
    fig = plt.figure(figsize=(w / 10, h / 10), dpi=scale * 10 // 1)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(EXTENT["left"], EXTENT["right"])
    ax.set_ylim(EXTENT["bottom"], EXTENT["top"])
    ax.set_facecolor(BG)
    fig.patch.set_facecolor(BG)
    kw = dict(fill=False, ec=LINE, lw=1.6)
    ax.plot([0, 80], [120, 120], color=LINE, lw=1.6)                 # goal line
    ax.plot([0, 80], [60, 60], color=LINE, lw=1.6)                   # halfway line
    ax.plot([0, 0], [60, 120], color=LINE, lw=1.6)
    ax.plot([80, 80], [60, 120], color=LINE, lw=1.6)
    ax.add_patch(Rectangle((18, 102), 44, 18, **kw))                # penalty area
    ax.add_patch(Rectangle((30, 114), 20, 6, **kw))                 # six-yard box
    ax.add_patch(Rectangle((36, 120), 8, 2, fill=True, fc="#d7dde5", ec=LINE, lw=1.6))  # goal
    ax.plot(40, 108, "o", color=LINE, ms=3)                         # penalty spot
    ax.add_patch(Arc((40, 108), 20, 20, theta1=217, theta2=323, ec=LINE, lw=1.6))      # D
    ax.add_patch(Arc((40, 60), 20, 20, theta1=0, theta2=180, ec=LINE, lw=1.6))         # centre circle
    ax.axis("off")
    fig.savefig(path, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    half_vertical(OUT / "pitch_half_vertical.png")
    print("written", list(OUT.iterdir()))
