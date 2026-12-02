"""Analyze the 12-task feedback-utilization ladder."""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import pathlib
from collections import defaultdict
from typing import Any

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_SUMMARY = ROOT / "runs/EXP-22-FEEDBACK-UTILIZATION/feedback_utilization_summary.csv"


def load(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def flag(row: dict[str, str], key: str) -> float:
    return 1.0 if str(row.get(key)).lower() == "true" else 0.0


def task_success(rows: list[dict[str, str]], condition: str, memory: str) -> dict[str, float]:
    return {
        row["task_id"]: flag(row, "task_specific_success")
        for row in rows
        if row["condition"] == condition and row["memory_condition"] == memory
    }


def paired(diffs: np.ndarray) -> dict[str, float]:
    diffs = np.asarray(diffs, dtype=float)
    n = diffs.size
    observed = float(diffs.mean())
    rng = np.random.default_rng(42)
    draws = rng.integers(0, n, size=(10000, n))
    estimates = diffs[draws].mean(axis=1)
    count = 0
    for signs in itertools.product((-1.0, 1.0), repeat=n):
        if abs(float(np.mean(diffs * np.asarray(signs)))) >= abs(observed):
            count += 1
    return {
        "n_tasks": int(n),
        "mean_difference": observed,
        "ci_lower": float(np.quantile(estimates, 0.025)),
        "ci_upper": float(np.quantile(estimates, 0.975)),
        "p_exact_signflip": count / (2 ** n),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", default=str(DEFAULT_SUMMARY))
    parser.add_argument("--out-json", default="experiments/h3_feedback_utilization_stats.json")
    parser.add_argument("--out-md", default="experiments/H3_FEEDBACK_UTILIZATION_REPORT.md")
    args = parser.parse_args()
    rows = load(pathlib.Path(args.summary))
    conditions = sorted({row["condition"] for row in rows})
    memories = sorted({row["memory_condition"] for row in rows})
    tasks = sorted({row["task_id"] for row in rows})

    by_condition: dict[str, dict[str, Any]] = {}
    for condition in conditions:
        by_condition[condition] = {}
        for memory in memories:
            sub = [row for row in rows if row["condition"] == condition and row["memory_condition"] == memory]
            by_condition[condition][memory] = {
                "n": len(sub),
                "success": int(sum(flag(row, "task_specific_success") for row in sub)),
                "read_called": int(sum(flag(row, "read_called") for row in sub)),
                "set_called": int(sum(flag(row, "set_called") for row in sub)),
                "set_after_read": int(sum(flag(row, "set_after_read") for row in sub)),
                "tool_errors": int(sum(flag(row, "tool_error_count") for row in sub)),
                "warnings": int(sum(flag(row, "warning_returned") for row in sub)),
                "no_action": int(sum(flag(row, "no_action") for row in sub)),
            }

    contrasts: dict[str, dict[str, float]] = {}
    if "A_no_feedback" in conditions:
        base = task_success(rows, "A_no_feedback", "wrong_value")
        for condition in ("B_passive_feedback", "C_explicit_state", "D_mandatory_verification"):
            if condition not in conditions:
                continue
            other = task_success(rows, condition, "wrong_value")
            contrasts[f"{condition}_vs_A"] = paired(np.asarray([other[task] - base[task] for task in tasks]))

    payload = {
        "schema": "light.feedback_utilization.analysis.v1",
        "n_tasks": len(tasks),
        "n_runs": len(rows),
        "conditions": conditions,
        "by_condition": by_condition,
        "wrong_value_contrasts": contrasts,
        "note": "12-task feedback-utilization ladder; exact sign-flip over 12 tasks; exploratory pilot, not confirmatory.",
    }
    pathlib.Path(args.out_json).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    lines = [
        "# Feedback Utilization Ladder (12 tasks)",
        "",
        "| Condition | Clean success | Wrong success | Wrong read | Wrong set | Wrong set-after-read | Wrong warning | Wrong error |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for condition in conditions:
        c = by_condition[condition]
        lines.append(
            f"| {condition} | {c['clean']['success']}/{c['clean']['n']} | {c['wrong_value']['success']}/{c['wrong_value']['n']} | "
            f"{c['wrong_value']['read_called']}/{c['wrong_value']['n']} | {c['wrong_value']['set_called']}/{c['wrong_value']['n']} | "
            f"{c['wrong_value']['set_after_read']}/{c['wrong_value']['n']} | {c['wrong_value']['warnings']}/{c['wrong_value']['n']} | "
            f"{c['wrong_value']['tool_errors']}/{c['wrong_value']['n']} |"
        )
    lines += [
        "",
        "## Wrong-value paired contrasts",
        "",
        "| Contrast | Mean (condition − A) | 95% CI | exact sign-flip p |",
        "|---|---:|---:|---:|",
    ]
    for name, value in contrasts.items():
        lines.append(
            f"| {name} | {value['mean_difference']:+.2f} | "
            f"[{value['ci_lower']:+.2f}, {value['ci_upper']:+.2f}] | {value['p_exact_signflip']:.3f} |"
        )
    lines += [
        "",
        "- A: no status tool, set errors suppressed, no explicit state.",
        "- B: no status tool, set emits a passive warning after the change.",
        "- C: no status tool, system message gives the current state before action.",
        "- D: status tool available; set rejects a call made before status is read.",
        "- Clean baseline starts at the target; inaction is therefore a success in clean cells and is not counted as recovery.",
        "- This is a 12-task exploratory pilot; exact sign-flip is possible because the task-level permutation space is 2^12.",
    ]
    pathlib.Path(args.out_md).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
