"""Cross-environment task-level failure increase (different task sets)."""

from __future__ import annotations

import json
import pathlib

import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "figures" / "fig_crossenv.png"
plt.rcParams.update({"font.size": 7, "axes.titlesize": 8, "axes.labelsize": 7})
VARIANTS = ["missing_time", "granularity_mismatch", "wrong_value"]
LABELS = ["Missing", "Granularity", "Wrong"]


def main() -> int:
    ts = json.loads((ROOT / "experiments/h3_v3_44_stats.json").read_text(encoding="utf-8"))["results"]
    aw = json.loads((ROOT / "experiments/appworld_crossenv_stats.json").read_text(encoding="utf-8"))["contrasts"]
    fig, ax = plt.subplots(figsize=(3.4, 2.25))
    x = np.arange(3)
    width = 0.3
    for offset, data, keymap, color, label, marker in [
        (-width / 2, ts, {v: v for v in VARIANTS}, "#1f77b4", "ToolSandbox (44)", "o"),
        (width / 2, aw, {"missing_time": "missing", "granularity_mismatch": "granularity", "wrong_value": "wrong"}, "#d95f02", "AppWorld (12)", "s"),
    ]:
        values = [data[keymap[v]]["mean_difference" if data is aw else "success_drop"] * 100 for v in VARIANTS]
        lower = [data[keymap[v]]["ci_lower"] * 100 for v in VARIANTS]
        upper = [data[keymap[v]]["ci_upper"] * 100 for v in VARIANTS]
        ax.errorbar(x + offset, values, yerr=[np.asarray(values) - np.asarray(lower), np.asarray(upper) - np.asarray(values)], fmt=marker, color=color, ecolor=color, capsize=2, ms=4, lw=1.0, label=label, markerfacecolor="none" if marker == "s" else color)
        for xi, value in zip(x + offset, values):
            if value >= 99.9:
                continue
            if marker == "o":
                ax.text(xi + 0.08, value + 2, f"{value:.1f}", fontsize=5.2, color=color, ha="left", va="bottom")
            else:
                ax.text(xi - 0.08, value - 3, f"{value:.1f}", fontsize=5.2, color=color, ha="right", va="top")
    ax.set_xticks(x, LABELS)
    ax.set_ylabel("Failure increase (pp)")
    ax.set_ylim(0, 108)
    ax.legend(frameon=False, fontsize=6, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT, dpi=400, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
