"""Plot reader-family semantic effects with task-level 95% CIs."""

from __future__ import annotations

import json
import pathlib

import matplotlib.pyplot as plt
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "figures" / "fig_readers.png"
plt.rcParams.update({"font.size": 7, "axes.titlesize": 8, "axes.labelsize": 7})
VARIANTS = ["missing_time", "granularity_mismatch", "wrong_value"]
LABELS = ["Missing", "Granularity", "Wrong"]
READERS = [
    ("Qwen 44", "experiments/h3_v3_44_stats.json", "#1f77b4", "o"),
    ("Llama 33", "experiments/h3_llama44_stats.json", "#d95f02", "s"),
    ("Mistral 30", "experiments/h3_mistral30_stats.json", "#2ca02c", "^"),
]


def main() -> int:
    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    x = np.arange(len(VARIANTS))
    width = 0.23
    for index, (label, path, color, marker) in enumerate(READERS):
        data = json.loads((ROOT / path).read_text(encoding="utf-8"))["results"]
        values = [data[v]["success_drop"] * 100 for v in VARIANTS]
        lower = [data[v]["ci_lower"] * 100 for v in VARIANTS]
        upper = [data[v]["ci_upper"] * 100 for v in VARIANTS]
        offset = (index - 1) * width
        ax.errorbar(
            x + offset,
            values,
            yerr=[np.asarray(values) - np.asarray(lower), np.asarray(upper) - np.asarray(values)],
            fmt=marker,
            color=color,
            ecolor=color,
            capsize=2,
            ms=3.5,
            lw=1.0,
            label=label,
        )
        for xi, value in zip(x + offset, values):
            ax.text(xi + 0.03, value + 1.5, f"{value:.1f}", fontsize=5.3, color=color, va="bottom")
    ax.set_xticks(x, LABELS)
    ax.set_ylabel("Failure increase (pp)")
    ax.set_ylim(0, 108)
    ax.axhline(0, color="black", lw=0.6)
    ax.legend(frameon=False, fontsize=6)
    fig.tight_layout()
    fig.savefig(OUT, dpi=400, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
