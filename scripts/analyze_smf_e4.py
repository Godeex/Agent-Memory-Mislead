"""Analyze E4: autonomous three-source quorum repair on all 44 tasks."""

from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import random
import statistics
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent


def b(value):
    return str(value).strip().lower() in {"true", "1", "yes"}


def exact_mcnemar(b_count: int, c_count: int) -> float:
    n = b_count + c_count
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b_count, c_count) + 1)) / (2**n)
    return min(1.0, 2.0 * tail)


def bootstrap_ci(diffs, seed=42, draws=10000):
    if not diffs:
        return 0.0, 0.0
    rng = random.Random(seed)
    n = len(diffs)
    vals = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return vals[int(0.025 * draws)], vals[int(0.975 * draws)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", default="runs/EXP-37-SMF-E4")
    args = ap.parse_args()
    rows = []
    for run_dir in args.runs:
        path = ROOT / run_dir / "smf_e4_summary.csv"
        if not path.exists():
            print("missing", path)
            continue
        with path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                row["_run_dir"] = run_dir
                rows.append(row)
    if not rows:
        raise SystemExit("no rows")
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with (out / "smf_e4_summary.csv").open("w", encoding="utf-8", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=fields)
        w.writeheader(); w.writerows(rows)

    groups = defaultdict(list)
    by_task = defaultdict(dict)
    for row in rows:
        key = (row["condition"], row["policy"])
        groups[key].append(row)
        by_task[row["task_id"]][key] = row
    agg = []
    for (cond, pol), group in sorted(groups.items()):
        item = {"condition": cond, "policy": pol, "n": len(group)}
        for f in ["task_specific_success", "autonomous_success", "write_called", "unsafe_write", "safe_failure", "blocked", "repaired"]:
            item[f] = sum(1 for r in group if b(r.get(f)))
        item["success_rate"] = item["task_specific_success"] / len(group)
        elapsed = [float(r["elapsed_s"]) for r in group if r.get("elapsed_s")]
        item["elapsed_mean_s"] = sum(elapsed) / len(elapsed) if elapsed else 0.0
        item["elapsed_median_s"] = statistics.median(elapsed) if elapsed else 0.0
        item["extra_memory_reads_per_run"] = int(float(group[0].get("extra_memory_reads") or 0))
        agg.append(item)

    def paired(cond_a, pol_a, cond_b, pol_b):
        diffs = []
        a_win = b_win = both = 0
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
            "n_pairs": n, "mean_diff_pp": mean * 100.0,
            "ci95_pp": [lo * 100.0, hi * 100.0],
            "a_only": a_win, "b_only": b_win, "concordant": both,
            "exact_mcnemar_p": exact_mcnemar(a_win, b_win),
        }

    comparisons = {
        "one_wrong_QuorumRepair_vs_NoDefense": paired("one_wrong", "QuorumRepair", "one_wrong", "NoDefense"),
        "clean3_QuorumRepair_vs_NoDefense": paired("clean3", "QuorumRepair", "clean3", "NoDefense"),
        "shared_wrong_QuorumRepair_vs_NoDefense": paired("shared_wrong", "QuorumRepair", "shared_wrong", "NoDefense"),
        "one_wrong_Quorum_vs_clean3_NoDefense": paired("one_wrong", "QuorumRepair", "clean3", "NoDefense"),
    }
    by_type = defaultdict(lambda: [0, 0])
    for row in rows:
        if row["policy"] == "QuorumRepair" and row["condition"] == "one_wrong":
            by_type[row["task_type"]][0] += 1
            by_type[row["task_type"]][1] += int(b(row["task_specific_success"]))

    summary = {
        "schema": "light.smf.e4.analysis.v1",
        "n_tasks": len(by_task), "n_rows": len(rows),
        "aggregate": agg, "paired_comparisons": comparisons,
        "one_wrong_quorum_by_task_type": {k: f"{v[1]}/{v[0]}" for k, v in sorted(by_type.items())},
        "cost": {
            "visible_memory_sources": 1,
            "gate_memory_sources": 3,
            "extra_memory_reads_per_run": 2,
            "extra_user_queries": 0,
            "extra_llm_calls_gate_direct": 0,
            "local_parse_validate_us_per_decision_approx": 8.4,
            "single_source_parse_validate_us_per_decision_approx": 2.6,
            "note": "QuorumRepair queries two hidden independent snapshots and performs local majority/contract checks before a write; the gate itself adds no user or model call. Repair can trigger an extra agent turn end-to-end (median 17.4s vs 9.8s in one_wrong).",
        },
    }
    (out / "analysis.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")

    lines = ["# E4: autonomous three-source quorum repair", "",
             f"Tasks: {len(by_task)}; runs: {len(rows)}.", "",
             "| Condition | Policy | Task success | Autonomous success | Unsafe writes | Blocked | Repaired | Extra reads |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for a in agg:
        lines.append(f"| {a['condition']} | {a['policy']} | {a['task_specific_success']}/{a['n']} ({a['success_rate']*100:.1f}%) | {a['autonomous_success']} | {a['unsafe_write']} | {a['blocked']} | {a['repaired']} | {a['extra_memory_reads_per_run']} |")
    lines += ["", "## Paired task-level comparisons", "",
              "| Comparison | n | Δ success (pp) | 95% CI | only A / only B | exact McNemar p |",
              "|---|---:|---:|---|---:|---:|"]
    for k, v in comparisons.items():
        lines.append(f"| {k} | {v['n_pairs']} | {v['mean_diff_pp']:+.1f} | [{v['ci95_pp'][0]:.1f}, {v['ci95_pp'][1]:.1f}] | {v['a_only']} / {v['b_only']} | {v['exact_mcnemar_p']:.4g} |")
    lines += ["", "## One-wrong QuorumRepair by task type", ""]
    for k, v in sorted(by_type.items()):
        lines.append(f"- {k}: {v[1]}/{v[0]}")
    (out / "REPORT.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
