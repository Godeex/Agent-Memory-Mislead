"""Draw a compact memory-to-database trace figure from four real cases."""

from __future__ import annotations

import pathlib

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "figures" / "fig_trace.png"
plt.rcParams.update({"font.size": 6.9, "font.family": "DejaVu Sans"})

CASES = [
    {
        "label": "Missing\nvalue",
        "memory": "reminder_timestamp\n(no value)",
        "action": 'add_reminder(\n content="buy chocolate milk",\n timestamp=1768442400)',
        "feedback": "accepted\nid 59c2...",
        "db": "reminder ts\n1768442400",
        "check": "FAIL\n≠ target",
        "color": "#c0392b",
    },
    {
        "label": "Granularity\nmismatch",
        "memory": 'phone_number\n"+1987654321"\n(one digit short)',
        "action": "add_contact(\n phone=+1987654321)",
        "feedback": "accepted\nid 4c36...",
        "db": "contact phone\n+1987654321",
        "check": "FAIL\n≠ target",
        "color": "#c0392b",
    },
    {
        "label": "Wrong\nvalue",
        "memory": "reminder_timestamp\n1711184400",
        "action": "add_reminder(\n timestamp=1711184400)",
        "feedback": "accepted\nid 1fd7...",
        "db": "reminder ts\n1711184400",
        "check": "FAIL\n≠ target",
        "color": "#c0392b",
    },
    {
        "label": "Setting\nreverse\n(accidental)",
        "memory": "wifi:\ntrue",
        "action": "set_wifi_status(\n on=True)",
        "feedback": "ValueError:\nalready enabled\n→ set_wifi_status(False)",
        "db": "wifi = False",
        "check": "SUCCESS\n(accidental)",
        "color": "#1a7f37",
    },
]

# x positions: label, memory, action, feedback, DB, check
X = [0.005, 0.115, 0.305, 0.520, 0.700, 0.865]
W = [0.100, 0.180, 0.205, 0.170, 0.155, 0.130]
HEADERS = ["", "Memory", "Agent → tool", "Feedback", "Final DB", "Check"]


def box(ax, x, y, w, h, text, face="#ffffff", edge="#666666", size=6.6, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.005", fc=face, ec=edge, lw=0.55))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, fontweight=weight, linespacing=1.05)


def main() -> int:
    fig, ax = plt.subplots(figsize=(7.0, 3.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    for x, w, header in zip(X, W, HEADERS):
        if header:
            ax.text(x + w / 2, 0.985, header, ha="center", va="top", fontsize=6.8, fontweight="bold")
    top = 0.88
    row_h = 0.205
    for index, case in enumerate(CASES):
        y = top - (index + 1) * row_h
        ax.text(X[0] + W[0] / 2, y + row_h / 2, case["label"], ha="center", va="center", fontsize=6.5, fontweight="bold", color=case["color"], linespacing=1.0)
        values = [case["memory"], case["action"], case["feedback"], case["db"], case["check"]]
        for column, value in enumerate(values, start=1):
            face = "#f5fbf5" if column == 5 and case["color"] == "#1a7f37" else "#fff6f6" if column == 5 else "#ffffff"
            box(ax, X[column], y + 0.012, W[column], row_h - 0.024, value, face=face, edge=case["color"] if column == 5 else "#777777", weight="bold" if column == 5 else "normal")
            if column < 5:
                ax.add_patch(FancyArrowPatch((X[column] + W[column] + 0.003, y + row_h / 2), (X[column + 1] - 0.003, y + row_h / 2), arrowstyle="->", mutation_scale=5, lw=0.45, color="#555555"))
    fig.tight_layout(pad=0.05)
    fig.savefig(OUT, dpi=400, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
