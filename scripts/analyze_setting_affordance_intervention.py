"""Analyze the 6-task matched setting intervention."""

from __future__ import annotations

import csv
import itertools
import json
import pathlib
from collections import defaultdict
from typing import Any

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SUMMARY = ROOT / "runs/EXP-21-SETTING-AFFORDANCE/setting_intervention_summary.csv"


def load() -> list[dict[str, str]]:
    with SUMMARY.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def flag(row: dict[str, str], key: str) -> float:
    return 1.0 if str(row.get(key)).lower() == "true" else 0.0


def by_cell(rows: list[dict[str, str]]) -> dict[str, dict[str, dict[str, float]]]:
    out: dict[str, dict[str, dict[str, float]]] = defaultdict(dict)
    for state in (0, 1):
        for feedback in (0, 1):
            cell = f"S{state}F{feedback}"
            for condition in ("clean", "wrong_value", "missing_value"):
                sub = [row for row in rows if int(row["state_visible"]) == state and int(row["feedback_recoverable"]) == feedback and row["memory_condition"] == condition]
                out[cell][condition] = {
                    "n": len(sub),
                    "success": float(np.mean([flag(row, "task_specific_success") for row in sub])) if sub else float("nan"),
                    "read_called": float(np.mean([flag(row, "read_called") for row in sub])) if sub else float("nan"),
                    "set_called": float(np.mean([flag(row, "set_called") for row in sub])) if sub else float("nan"),
                    "tool_error": float(np.mean([float(row["tool_error_count"]) > 0 for row in sub])) if sub else float("nan"),
                    "recovered": float(np.mean([flag(row, "recovered_after_error") for row in sub])) if sub else float("nan"),
                }
    return out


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
    p_value = count / (2 ** n)
    return {
        "n_tasks": int(n),
        "mean_difference": observed,
        "ci_lower": float(np.quantile(estimates, 0.025)),
        "ci_upper": float(np.quantile(estimates, 0.975)),
        "p_exact_signflip": p_value,
    }


def task_success(rows: list[dict[str, str]], state: int, feedback: int, condition: str) -> dict[str, float]:
    return {
        row["task_id"]: flag(row, "task_specific_success")
        for row in rows
        if int(row["state_visible"]) == state and int(row["feedback_recoverable"]) == feedback and row["memory_condition"] == condition
    }


def main() -> int:
    rows = load()
    n_tasks = len({row["task_id"] for row in rows})
    cells = by_cell(rows)
    wrong = {
        "feedback_effect_no_state": paired(
            np.asarray([task_success(rows, 0, 1, "wrong_value")[task] - task_success(rows, 0, 0, "wrong_value")[task] for task in sorted(task_success(rows, 0, 0, "wrong_value"))])
        ),
        "feedback_effect_state": paired(
            np.asarray([task_success(rows, 1, 1, "wrong_value")[task] - task_success(rows, 1, 0, "wrong_value")[task] for task in sorted(task_success(rows, 1, 0, "wrong_value"))])
        ),
        "state_effect_no_feedback": paired(
            np.asarray([task_success(rows, 1, 0, "wrong_value")[task] - task_success(rows, 0, 0, "wrong_value")[task] for task in sorted(task_success(rows, 0, 0, "wrong_value"))])
        ),
        "state_effect_feedback": paired(
            np.asarray([task_success(rows, 1, 1, "wrong_value")[task] - task_success(rows, 0, 1, "wrong_value")[task] for task in sorted(task_success(rows, 0, 1, "wrong_value"))])
        ),
    }
    tasks = sorted(task_success(rows, 0, 0, "wrong_value"))
    interaction = np.asarray(
        [
            (task_success(rows, 1, 1, "wrong_value")[task] - task_success(rows, 1, 0, "wrong_value")[task])
            - (task_success(rows, 0, 1, "wrong_value")[task] - task_success(rows, 0, 0, "wrong_value")[task])
            for task in tasks
        ]
    )
    wrong["interaction"] = paired(interaction)
    payload = {
        "schema": "light.setting_affordance_intervention.analysis.v1",
        "n_tasks": n_tasks,
        "n_runs": len(rows),
        "design": {"state_visible": [0, 1], "feedback_recoverable": [0, 1], "memory_condition": ["clean", "wrong_value", "missing_value"]},
        "by_cell": cells,
        "wrong_value_contrasts": wrong,
        "note": "6-task matched pilot; exact sign-flip over 6 tasks; exploratory, not confirmatory.",
    }
    out_json = ROOT / "experiments/h3_setting_intervention_stats.json"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# Setting Affordance Intervention (6 tasks)",
        "",
        "| Cell | Clean | Wrong value | Missing value |",
        "|---|---:|---:|---:|",
    ]
    for cell in ("S0F0", "S0F1", "S1F0", "S1F1"):
        lines.append(
            f"| {cell} | {cells[cell]['clean']['success']:.2f} | "
            f"{cells[cell]['wrong_value']['success']:.2f} | {cells[cell]['missing_value']['success']:.2f} |"
        )
    lines += [
        "",
        "## Wrong-value paired contrasts",
        "",
        "| Contrast | Mean | 95% CI | exact sign-flip p |",
        "|---|---:|---:|---:|",
    ]
    for name, value in wrong.items():
        lines.append(
            f"| {name} | {value['mean_difference']:+.2f} | "
            f"[{value['ci_lower']:+.2f}, {value['ci_upper']:+.2f}] | {value['p_exact_signflip']:.3f} |"
        )
    lines += [
        "",
        "## Mechanistic rates",
        "",
        "| Cell | Condition | read status | set called | tool error | recovered after error |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for cell in ("S0F0", "S0F1", "S1F0", "S1F1"):
        for condition in ("clean", "wrong_value", "missing_value"):
            item = cells[cell][condition]
            lines.append(
                f"| {cell} | {condition} | {item['read_called']:.2f} | {item['set_called']:.2f} | "
                f"{item['tool_error']:.2f} | {item['recovered']:.2f} |"
            )
    lines += [
        "",
        "- `S` = status read tool available; `F` = starting state equals the wrong memory value, so a wrong set call raises already-enabled/disabled.",
        "- `F-` sets the starting state to the target, so the wrong set call succeeds and changes the state away from the target.",
        "- This is a 6-task matched pilot; exact p is reported because the task-level permutation space is only 2^6.",
    ]
    (ROOT / "experiments/H3_SETTING_INTERVENTION_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"by_cell": cells, "wrong_value_contrasts": wrong}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
