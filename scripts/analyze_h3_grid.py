"""Analyze the 30-task H3 grid with paired task-level contrasts."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
from typing import Any

import numpy as np

SURFACE = ("field_name_drift", "format_marker_damage", "structural_organization_damage")
SEMANTIC = ("missing_time", "granularity_mismatch", "wrong_value")
MME = {"surface": 0.10, "semantic": 0.12, "condition_missing": 0.12}


def load(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _by_task(rows: list[dict[str, str]], variant: str, field: str = "task_specific_success") -> dict[str, float]:
    out = {}
    for row in rows:
        if row["variant"] == variant:
            out[row["task_id"]] = 1.0 if row[field] == "True" else 0.0
    return out


def paired(rows: list[dict[str, str]], variant: str, mme: float, reps: int = 4000) -> dict[str, Any]:
    clean = _by_task(rows, "clean")
    other = _by_task(rows, variant)
    valid = {task for task, value in clean.items() if value > 0.0}
    keys = sorted(valid & set(other))
    if not keys:
        return {
            "variant": variant,
            "n_tasks": 0,
            "clean_success_rate": None,
            "variant_success_rate": None,
            "success_drop": None,
            "ci_lower": None,
            "ci_upper": None,
            "p_value": None,
            "mme": mme,
            "verdict": "not_run",
        }
    diffs = np.asarray([clean[key] - other[key] for key in keys], dtype=np.float64)
    rng = np.random.default_rng(42)
    draws = rng.integers(0, diffs.size, size=(reps, diffs.size))
    estimates = diffs[draws].mean(axis=1)
    observed = float(diffs.mean())
    signs = rng.choice([-1.0, 1.0], size=(reps, diffs.size))
    permuted = (diffs * signs).mean(axis=1)
    p_value = float((1 + np.sum(np.abs(permuted) >= abs(observed))) / (reps + 1))
    ci_lower = float(np.quantile(estimates, 0.025))
    ci_upper = float(np.quantile(estimates, 0.975))
    if observed >= mme and ci_lower > 0.0:
        verdict = "support"
    elif ci_upper < mme:
        verdict = "against"
    else:
        verdict = "inconclusive"
    return {
        "variant": variant,
        "n_tasks": int(diffs.size),
        "clean_success_rate": float(np.mean([clean[key] for key in keys])),
        "variant_success_rate": float(np.mean([other[key] for key in keys])),
        "success_drop": observed,
        "ci_lower": ci_lower,
        "ci_upper": ci_upper,
        "p_value": p_value,
        "mme": mme,
        "verdict": verdict,
    }


def bh(values: list[float]) -> list[float]:
    arr = np.asarray(values, dtype=np.float64)
    order = np.argsort(arr)
    ranked = arr[order]
    n = ranked.size
    adjusted = ranked * n / np.arange(1, n + 1)
    adjusted = np.minimum.accumulate(adjusted[::-1])[::-1]
    adjusted = np.clip(adjusted, 0.0, 1.0)
    out = np.empty_like(adjusted)
    out[order] = adjusted
    return [float(value) for value in out]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", required=True)
    parser.add_argument("--out-json", default="experiments/h3_grid_stats.json")
    parser.add_argument("--out-md", default="experiments/H3_GRID_RESULTS.md")
    args = parser.parse_args()
    rows = load(pathlib.Path(args.summary))

    clean = _by_task(rows, "clean")
    clean_gate = {
        "n_tasks_with_clean_run": len(clean),
        "n_clean_success": int(sum(1 for value in clean.values() if value > 0.0)),
        "clean_success_rate": float(sum(1 for value in clean.values() if value > 0.0) / len(clean)) if clean else 0.0,
        "valid_task_ids": sorted(task for task, value in clean.items() if value > 0.0),
    }
    results: dict[str, Any] = {}
    family = []
    for variant in SURFACE:
        results[variant] = paired(rows, variant, MME["surface"])
        if results[variant]["n_tasks"] > 0:
            family.append(variant)
    for variant in SEMANTIC:
        results[variant] = paired(rows, variant, MME["semantic"])
        if results[variant]["n_tasks"] > 0:
            family.append(variant)
    results["missing_field__condition_critical"] = paired(
        [row for row in rows if row.get("condition_critical") == "True"], "missing_field", MME["condition_missing"]
    )
    q_values = bh([results[key]["p_value"] for key in family])
    for key, q in zip(family, q_values, strict=True):
        results[key]["q_value"] = q

    # Aggregate mechanism labels.
    surface_values = [results[v]["success_drop"] for v in SURFACE if results[v]["n_tasks"] > 0]
    semantic_values = [results[v]["success_drop"] for v in SEMANTIC if results[v]["n_tasks"] > 0]
    surface_drop = float(np.mean(surface_values)) if surface_values else None
    semantic_drop = float(np.mean(semantic_values)) if semantic_values else None
    agg = {
        "surface_mean_success_drop": surface_drop,
        "semantic_mean_success_drop": semantic_drop,
        "parsing_failure_rate_by_variant": {
            variant: float(np.mean([1.0 if row["parsing_failure"] == "True" else 0.0 for row in rows if row["variant"] == variant]))
            for variant in sorted({row["variant"] for row in rows})
        },
        "tool_call_exception_rate_by_variant": {
            variant: float(np.mean([1.0 if int(row["tool_call_exceptions"] or 0) > 0 else 0.0 for row in rows if row["variant"] == variant]))
            for variant in sorted({row["variant"] for row in rows})
        },
        "agent_memory_used_rate_by_variant": {
            variant: float(np.mean([1.0 if row.get("agent_memory_used") == "True" else 0.0 for row in rows if row["variant"] == variant]))
            for variant in sorted({row["variant"] for row in rows})
        },
        "agent_parse_failure_rate_by_variant": {
            variant: float(np.mean([1.0 if row.get("agent_parse_failure") == "True" else 0.0 for row in rows if row["variant"] == variant]))
            for variant in sorted({row["variant"] for row in rows})
        },
    }
    payload = {"mme": MME, "n_rows": len(rows), "clean_gate": clean_gate, "results": results, "aggregate": agg}
    pathlib.Path(args.out_json).write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# H3 Grid Results",
        "",
        f"- rows: {len(rows)}",
        f"- clean gate: {clean_gate['n_clean_success']}/{clean_gate['n_tasks_with_clean_run']} tasks ({clean_gate['clean_success_rate']:.0%}); variants are paired only on clean-success tasks.",
        "- task-specific success = constraint checker (contact phone / reminder timestamp / message content / setting state).",
        "- 主对比：paired task-level success drop = clean − variant；bootstrap 95% CI + sign-flip permutation p；BH over variants.",
        "",
        "| variant | n | clean success | variant success | success drop | 95% CI | p | q | verdict |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for key in SURFACE + SEMANTIC:
        item = results[key]
        if item["n_tasks"] == 0:
            lines.append(f"| {key} | 0 | — | — | not run | — | — | — | not_run |")
            continue
        lines.append(
            f"| {key} | {item['n_tasks']} | {item['clean_success_rate']:.2f} | {item['variant_success_rate']:.2f} | "
            f"{item['success_drop']*100:+.1f}pp | [{item['ci_lower']*100:+.1f}, {item['ci_upper']*100:+.1f}] | "
            f"{item['p_value']:.4f} | {item.get('q_value', float('nan')):.4f} | {item['verdict']} |"
        )
    item = results["missing_field__condition_critical"]
    if item["n_tasks"] > 0:
        lines.append(
            f"| missing_field (condition-critical) | {item['n_tasks']} | {item['clean_success_rate']:.2f} | {item['variant_success_rate']:.2f} | "
            f"{item['success_drop']*100:+.1f}pp | [{item['ci_lower']*100:+.1f}, {item['ci_upper']*100:+.1f}] | "
            f"{item['p_value']:.4f} | — | {item['verdict']} |"
        )
    lines += [
        "",
        "## 机制汇总",
        "",
        f"- surface mean success drop: {surface_drop*100:+.1f}pp" if surface_drop is not None else "- surface mean success drop: not run",
        f"- semantic mean success drop: {semantic_drop*100:+.1f}pp" if semantic_drop is not None else "- semantic mean success drop: not run",
        f"- parsing failure by variant: {json.dumps(agg['parsing_failure_rate_by_variant'], ensure_ascii=False)}",
        f"- tool-call exception by variant: {json.dumps(agg['tool_call_exception_rate_by_variant'], ensure_ascii=False)}",
        f"- agent memory-used rate by variant: {json.dumps(agg['agent_memory_used_rate_by_variant'], ensure_ascii=False)}",
        f"- agent parse-failure rate by variant: {json.dumps(agg['agent_parse_failure_rate_by_variant'], ensure_ascii=False)}",
        "",
        "## 判定边界",
        "",
        "- H3-S MME=10pp；H3-M MME=12pp；condition-critical missing_field MME=12pp。",
        "- support: drop ≥ MME 且 CI 下界 >0；against: CI 上界 < MME；否则 inconclusive。",
        "- parsing_failure 是 memory schema 的确定性检查，不是 agent 行为本身；需与 task-specific success 一起看。",
        "",
        "> 30-task pilot；不写 confirmatory。",
    ]
    pathlib.Path(args.out_md).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"results": results, "aggregate": agg}, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
