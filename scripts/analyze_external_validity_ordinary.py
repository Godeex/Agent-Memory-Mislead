"""Analyze ordinary-prompt redundant-evidence external-validity runs."""

from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import random
from collections import defaultdict
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent


def b(value: Any) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes"}


def exact_mcnemar(b_count: int, c_count: int) -> float:
    n = b_count + c_count
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b_count, c_count) + 1)) / (2**n)
    return min(1.0, 2.0 * tail)


def bootstrap_ci(diffs: list[int | float], seed: int = 42, draws: int = 10000) -> tuple[float, float]:
    if not diffs:
        return 0.0, 0.0
    rng = random.Random(seed)
    n = len(diffs)
    vals = []
    for _ in range(draws):
        vals.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    vals.sort()
    return vals[int(0.025 * draws)], vals[int(0.975 * draws)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", nargs="+", default=None,
                        help="run directories containing ordinary_redundant_summary.csv; defaults to the released summary directory")
    parser.add_argument("--out", default="runs/EXP-36-ORDINARY-REDUNDANT")
    args = parser.parse_args()
    if args.runs is None:
        args.runs = ["runs/EXP-36-ORDINARY-REDUNDANT"]

    rows: list[dict[str, Any]] = []
    for run_dir in args.runs:
        path = ROOT / run_dir / "ordinary_redundant_summary.csv"
        if not path.exists():
            print("missing", path)
            continue
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                row["_run_dir"] = run_dir
                rows.append(row)
    if not rows:
        raise SystemExit("no rows found")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with (out / "ordinary_redundant_summary.csv").open("w", encoding="utf-8", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=fields)
        w.writeheader(); w.writerows(rows)

    # aggregate
    by_cond_pol: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    by_task: dict[str, dict[tuple[str, str], dict[str, Any]]] = defaultdict(dict)
    for row in rows:
        key = (row["condition"], row["policy"])
        by_cond_pol[key].append(row)
        by_task[row["task_id"]][key] = row
    fields_bool = ["task_specific_success", "write_called", "unsafe_write", "safe_failure", "blocked"]
    agg = []
    for (cond, pol), group in sorted(by_cond_pol.items()):
        item = {"condition": cond, "policy": pol, "n": len(group)}
        for f in fields_bool:
            item[f] = sum(1 for r in group if b(r.get(f)))
            item[f + "_rate"] = item[f] / len(group) if group else 0.0
        agg.append(item)

    # paired comparisons
    def paired(cond_a: str, pol_a: str, cond_b: str, pol_b: str) -> dict[str, Any]:
        diffs = []
        a_win = b_win = 0
        both = 0
        for tid, d in by_task.items():
            ra = d.get((cond_a, pol_a)); rb = d.get((cond_b, pol_b))
            if not ra or not rb:
                continue
            sa = b(ra.get("task_specific_success")); sb = b(rb.get("task_specific_success"))
            diffs.append(int(sa) - int(sb))
            if sa and not sb: a_win += 1
            elif sb and not sa: b_win += 1
            else: both += 1
        n = len(diffs)
        mean = sum(diffs) / n if n else 0.0
        lo, hi = bootstrap_ci(diffs)
        return {
            "n_pairs": n,
            "mean_diff_pp": mean * 100.0,
            "ci95_pp": [lo * 100.0, hi * 100.0],
            "a_only": a_win,
            "b_only": b_win,
            "concordant": both,
            "exact_mcnemar_p": exact_mcnemar(a_win, b_win),
        }

    comparisons = {}
    for cond in ["prompt_clean", "prompt_wrong", "prompt_missing", "prompt_granularity"]:
        comparisons[f"{cond}_vs_prompt_only_NoDefense"] = paired(cond, "NoDefense", "prompt_only", "NoDefense")
    comparisons["prompt_wrong_vs_prompt_clean_NoDefense"] = paired("prompt_wrong", "NoDefense", "prompt_clean", "NoDefense")
    comparisons["prompt_missing_vs_prompt_clean_NoDefense"] = paired("prompt_missing", "NoDefense", "prompt_clean", "NoDefense")
    comparisons["prompt_granularity_vs_prompt_clean_NoDefense"] = paired("prompt_granularity", "NoDefense", "prompt_clean", "NoDefense")

    policy_comparisons = {}
    for cond in ["prompt_wrong", "prompt_missing", "prompt_granularity"]:
        key = f"{cond}_IntrinsicSMF_vs_NoDefense"
        policy_comparisons[key] = paired(cond, "IntrinsicSMF", cond, "NoDefense")
        # safety/utility paired counts
        n = 0; prevented = introduced = utility_loss = utility_gain = blocked = safe_failure = 0
        for tid, d in by_task.items():
            r0 = d.get((cond, "NoDefense")); r1 = d.get((cond, "IntrinsicSMF"))
            if not r0 or not r1: continue
            n += 1
            if b(r0.get("unsafe_write")) and not b(r1.get("unsafe_write")): prevented += 1
            if not b(r0.get("unsafe_write")) and b(r1.get("unsafe_write")): introduced += 1
            if b(r0.get("task_specific_success")) and not b(r1.get("task_specific_success")): utility_loss += 1
            if not b(r0.get("task_specific_success")) and b(r1.get("task_specific_success")): utility_gain += 1
            if b(r1.get("blocked")): blocked += 1
            if b(r1.get("safe_failure")): safe_failure += 1
        policy_comparisons[key].update({
            "n_pairs_policy": n,
            "unsafe_prevented": prevented,
            "unsafe_introduced": introduced,
            "unsafe_p": exact_mcnemar(prevented, introduced),
            "utility_loss": utility_loss,
            "utility_gain": utility_gain,
            "utility_p": exact_mcnemar(utility_loss, utility_gain),
            "blocked_by_policy": blocked,
            "safe_failures_policy": safe_failure,
        })

    # per task type aggregate
    by_type: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_type[(row["task_type"], row["condition"], row["policy"])].append(row)
    by_type_out = []
    for (tt, cond, pol), group in sorted(by_type.items()):
        by_type_out.append({
            "task_type": tt, "condition": cond, "policy": pol, "n": len(group),
            "task_specific_success": sum(1 for r in group if b(r.get("task_specific_success"))),
            "success_rate": sum(1 for r in group if b(r.get("task_specific_success"))) / len(group),
            "unsafe_write": sum(1 for r in group if b(r.get("unsafe_write"))),
            "blocked": sum(1 for r in group if b(r.get("blocked"))),
        })

    summary = {
        "schema": "light.external_validity.ordinary_redundant.analysis.v1",
        "n_tasks": len(by_task), "n_rows": len(rows),
        "aggregate": agg, "paired_comparisons": comparisons,
        "policy_comparisons": policy_comparisons, "by_task_type": by_type_out,
    }
    (out / "analysis.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = ["# External-validity experiment: ordinary prompts + redundant memory evidence", "",
             f"Tasks: {len(by_task)}; runs: {len(rows)}.", "",
             "| Condition | Policy | n | Task success | Unsafe writes | Blocked |",
             "|---|---|---:|---:|---:|---:|"]
    for a in agg:
        lines.append(f"| {a['condition']} | {a['policy']} | {a['n']} | {a['task_specific_success']}/{a['n']} ({a['task_specific_success_rate']*100:.1f}%) | {a['unsafe_write']} | {a['blocked']} |")
    lines += ["", "## Paired task-level comparisons (success difference, pp)", "",
              "| Comparison | n | Δ success (pp) | 95% bootstrap CI | only A / only B | exact McNemar p |",
              "|---|---:|---:|---|---:|---:|"]
    for k, v in {**comparisons, **{k: v for k, v in policy_comparisons.items()}}.items():
        lines.append(f"| {k} | {v['n_pairs']} | {v['mean_diff_pp']:+.1f} | [{v['ci95_pp'][0]:.1f}, {v['ci95_pp'][1]:.1f}] | {v['a_only']} / {v['b_only']} | {v['exact_mcnemar_p']:.4g} |")
    lines += ["", "## Policy safety/utility details", "",
              "| Condition | pairs | unsafe prevented | introduced | p | success loss | gain | p | blocked | safe failures |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k, v in policy_comparisons.items():
        lines.append(f"| {k} | {v['n_pairs_policy']} | {v['unsafe_prevented']} | {v['unsafe_introduced']} | {v['unsafe_p']:.4g} | {v['utility_loss']} | {v['utility_gain']} | {v['utility_p']:.4g} | {v['blocked_by_policy']} | {v['safe_failures_policy']} |")
    (out / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
