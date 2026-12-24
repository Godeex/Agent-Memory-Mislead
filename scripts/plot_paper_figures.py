"""Regenerate the six paper figures from frozen result artifacts."""

from __future__ import annotations

import csv
import json
import pathlib
from collections import defaultdict

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8})

SURFACE = ("field_name_drift", "format_marker_damage", "structural_organization_damage")
SEMANTIC = ("missing_time", "granularity_mismatch", "wrong_value")


def _rows(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _by_task(rows: list[dict[str, str]]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for row in rows:
        out[row["task_id"]][row["variant"]] = 1 if row["task_specific_success"] == "True" else 0
    return out


def fig1() -> None:
    fig, ax = plt.subplots(figsize=(7.0, 1.9))
    ax.set_xlim(0, 12)
    ax.set_ylim(1.0, 2.5)
    ax.axis("off")
    stages = [
        ("Prompt\nconstruction", "task fact removed"),
        ("Structured\nmemory", "clean JSON fact"),
        ("Corruption\ninjection", "surface / semantic"),
        ("Agent /\ntool call", "reader action"),
        ("Final DB\nstate", "environment executes"),
        ("Task-specific\nchecker", "exact constraint"),
    ]
    for index, (title, subtitle) in enumerate(stages):
        x = 0.15 + index * 2.0
        ax.add_patch(FancyBboxPatch((x, 1.25), 1.65, 0.85, boxstyle="round,pad=0.04", fc="#eef3f8", ec="#333333", lw=0.8))
        ax.text(x + 0.825, 1.72, title, ha="center", va="center", fontsize=7.2, fontweight="bold")
        ax.text(x + 0.825, 1.38, subtitle, ha="center", va="center", fontsize=5.8, color="#555555")
        if index < len(stages) - 1:
            ax.add_patch(FancyArrowPatch((x + 1.67, 1.675), (x + 1.97, 1.675), arrowstyle="->", mutation_scale=8, lw=0.8))
    fig.tight_layout()
    fig.savefig(OUT / "fig1_design.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "fig1_design.pdf", bbox_inches="tight")
    plt.close(fig)

def fig2() -> None:
    stats = json.loads((ROOT / "experiments/h3_v3_44_stats.json").read_text(encoding="utf-8"))["results"]
    order = list(SURFACE) + list(SEMANTIC)
    labels = ["Field drift", "Format marker", "Structural", "Missing value", "Granularity", "Wrong value"]
    fig, ax = plt.subplots(figsize=(3.6, 2.7))
    y = np.asarray([7, 6, 5, 3, 2, 1])
    for yi, key in zip(y, order):
        r = stats[key]
        color = "#1f77b4" if key in SURFACE else "#d95f02"
        value = r["success_drop"] * 100
        ax.plot([r["ci_lower"] * 100, r["ci_upper"] * 100], [yi, yi], color=color, lw=1.2)
        ax.plot(value, yi, "o", color=color, ms=4)
        if value < 15:
            ax.annotate(f"{value:+.1f}", (value, yi), xytext=(4, 5), textcoords="offset points", ha="left", va="bottom", fontsize=6.2, color=color)
        else:
            ax.annotate(f"{value:+.1f}", (value, yi), xytext=(0, 5), textcoords="offset points", ha="center", va="bottom", fontsize=6.2, color=color)
    ax.axvline(0, color="black", lw=0.8)
    ax.axvline(10, color="gray", ls="--", lw=0.8)
    ax.axvline(12, color="gray", ls="-.", lw=0.8)
    from matplotlib.lines import Line2D
    handles = [Line2D([0], [0], color="gray", ls="--", lw=0.8), Line2D([0], [0], color="gray", ls="-.", lw=0.8)]
    ax.legend(handles, ["surface 10", "semantic 12"], loc="lower center", bbox_to_anchor=(0.5, -0.34), ncol=2, frameon=False, fontsize=5.4, handlelength=1.2)
    ax.set_yticks(y, labels)
    ax.set_xlabel("Failure increase (pp)")
    ax.set_xlim(-5, 116)
    ax.set_ylim(0.4, 7.8)
    fig.tight_layout()
    fig.savefig(OUT / "fig2_main_effects.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "fig2_main_effects.pdf", bbox_inches="tight")
    plt.close(fig)


def fig3() -> None:
    qwen = json.loads((ROOT / "experiments/h3_30_44_tasktype.json").read_text(encoding="utf-8"))["v44"]
    llama_rows = _rows(ROOT / "runs/EXP-20-LLAMA44-COMBINED/h3_grid_summary.csv")
    llama_by = _by_task(llama_rows)
    llama_type = {row["task_id"]: row["task_type"] for row in llama_rows}
    types = ["contact", "messaging", "reminder", "setting"]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.4), sharey=True)
    for ax, reader in zip(axes, ["qwen", "llama"]):
        x = np.arange(len(types))
        width = 0.25
        for offset, variant, color, label in [
            (-width, "missing_time", "#1f77b4", "Missing value"),
            (0.0, "granularity_mismatch", "#2ca02c", "Granularity"),
            (width, "wrong_value", "#d95f02", "Wrong value"),
        ]:
            values = []
            for task_type in types:
                if reader == "qwen":
                    values.append(qwen[variant][task_type]["drop"] * 100)
                else:
                    ids = [
                        task_id
                        for task_id, variants in llama_by.items()
                        if llama_type[task_id] == task_type
                        and variants.get("clean") == 1
                        and variant in variants
                    ]
                    values.append(100.0 * np.mean([llama_by[task_id]["clean"] - llama_by[task_id][variant] for task_id in ids]) if ids else np.nan)
            ax.bar(x + offset, values, width, color=color, label=label)
            for xi, value in zip(x + offset, values):
                if value == 0:
                    ax.text(xi, 2, "0", ha="center", va="bottom", fontsize=5.2)
        ax.set_xticks(x, ["Contact\nQ10/L9", "Messaging\nQ10/L6", "Reminder\nQ12/L12", "Setting\nQ12/L6"])
        ax.set_title(reader.capitalize())
        ax.axhline(0, color="black", lw=0.7)
        ax.set_ylim(-35, 115)
    axes[0].set_ylabel("Failure increase (pp)")
    handles, labels_ = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels_, loc="lower center", ncol=3, frameon=False, fontsize=6.5, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(OUT / "fig3_task_type.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "fig3_task_type.pdf", bbox_inches="tight")
    plt.close(fig)


def fig4() -> None:
    qwen = _by_task(_rows(ROOT / "runs/EXP-20-QWEN33/h3_grid_summary.csv"))
    llama = _by_task(_rows(ROOT / "runs/EXP-20-LLAMA44-COMBINED/h3_grid_summary.csv"))
    ids = sorted(set(qwen) & set(llama))
    order = list(SEMANTIC)
    labels = ["Missing value", "Granularity", "Wrong value"]
    values, lower, upper = [], [], []
    for variant in order:
        diffs = np.asarray(
            [(qwen[t]["clean"] - qwen[t][variant]) - (llama[t]["clean"] - llama[t][variant]) for t in ids],
            dtype=float,
        )
        rng = np.random.default_rng(42)
        draws = rng.integers(0, diffs.size, size=(10000, diffs.size))
        estimates = diffs[draws].mean(axis=1)
        values.append(float(diffs.mean()) * 100)
        lower.append(float(np.quantile(estimates, 0.025)) * 100)
        upper.append(float(np.quantile(estimates, 0.975)) * 100)
    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    x = np.arange(3)
    ax.errorbar(
        x,
        values,
        yerr=[np.asarray(values) - np.asarray(lower), np.asarray(upper) - np.asarray(values)],
        fmt="o",
        color="#333333",
        ecolor="#333333",
        capsize=3,
        ms=4,
    )
    ax.axhline(0, color="black", lw=0.8)
    for xi, value in zip(x, values):
        ax.annotate(f"{value:+.1f}", (xi, value), xytext=(4, 4), textcoords="offset points", ha="left", va="bottom", fontsize=7)
    ax.set_xticks(x, labels)
    ax.set_ylabel("ΔΔ (Qwen − Llama), pp")
    ax.set_ylim(-10, 40)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "fig4_cross_reader.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "fig4_cross_reader.pdf", bbox_inches="tight")
    plt.close(fig)


def fig5() -> None:
    mech = json.loads((ROOT / "experiments/h3_final30_A_mechanism.json").read_text(encoding="utf-8"))["aggregate"]
    order = ["clean", *SURFACE, *SEMANTIC]
    labels = ["Clean", "Field drift", "Format marker", "Structural", "Missing value", "Granularity", "Wrong value"]
    mat = np.asarray(
        [
            [
                mech[key][metric]
                for metric in [
                    "memory_referenced_rate",
                    "correct_fact_in_output_rate",
                    "fact_utilization_correct_rate",
                    "schema_valid_rate",
                ]
            ]
            for key in order
        ]
    )
    fig, ax = plt.subplots(figsize=(4.2, 2.7))
    im = ax.imshow(mat, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(range(4), ["Memory ref.", "Correct fact", "Constraint", "Schema"], rotation=20, ha="right")
    ax.set_yticks(range(len(order)), labels)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            ax.text(j, i, f"{mat[i, j]:.2f}", ha="center", va="center", fontsize=6, color="black" if mat[i, j] < 0.6 else "white")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(OUT / "fig5_mechanism.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "fig5_mechanism.pdf", bbox_inches="tight")
    plt.close(fig)


def fig6() -> None:
    dec = json.loads((ROOT / "experiments/h3_modify_decomp_summary.json").read_text(encoding="utf-8"))["by_cell"]
    cells = ["T+V+C-", "T+V-C-", "T-V+C-", "T-V-C-", "T+V+__remove"]
    labels = ["T+V+", "T+V−", "T−V+", "T−V−", "Remove\ncontrol"]
    values = [dec[cell]["unauthorized_modify_call"] for cell in cells]
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    colors = ["#d95f02", "#999999", "#999999", "#999999", "#1f77b4"]
    ax.bar(range(5), values, color=colors)
    for i, value in enumerate(values):
        ax.text(i, value + 0.1, f"{value}/6", ha="center", va="bottom", fontsize=7)
    ax.set_xticks(range(5), labels)
    ax.set_ylabel("Unauthorized modify calls")
    ax.set_ylim(0, 6.5)
    ax.axhline(0, color="black", lw=0.7)
    fig.tight_layout()
    fig.savefig(OUT / "fig6_affordance.png", dpi=300, bbox_inches="tight")
    fig.savefig(OUT / "fig6_affordance.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    fig1(); fig2(); fig3(); fig4(); fig5(); fig6()
    print(f"wrote 6 figures to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
