"""Analyze the 12-task AppWorld cross-environment replication."""

from __future__ import annotations

import csv
import itertools
import json
import pathlib
from collections import defaultdict

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SUMMARY = ROOT / "runs/EXP-31-APPWORLD-CROSSENV/appworld_crossenv_summary.json"


def paired(diffs: np.ndarray) -> dict:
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
    return {"n_tasks": int(n), "mean_difference": observed, "ci_lower": float(np.quantile(estimates, 0.025)), "ci_upper": float(np.quantile(estimates, 0.975)), "p_exact_signflip": count / (2**n)}


def main() -> int:
    rows = json.loads(SUMMARY.read_text(encoding="utf-8"))
    tasks = sorted({row["task_id"] for row in rows})
    apps = {row["task_id"]: row["app"] for row in rows}
    by = defaultdict(dict)
    for row in rows:
        by[(row["task_id"], row["condition"], row["seed"])] = bool(row["success"])
    conditions = ["clean", "missing", "granularity", "wrong"]
    counts = {}
    for app in ("phone", "gmail", "todoist"):
        counts[app] = {}
        for condition in conditions:
            sub = [row for row in rows if row["app"] == app and row["condition"] == condition]
            counts[app][condition] = {"n": len(sub), "success": sum(bool(row["success"]) for row in sub)}
    contrasts = {}
    for condition in ("missing", "granularity", "wrong"):
        diffs = []
        for task in tasks:
            clean = np.mean([by[(task, "clean", seed)] for seed in (43, 44)])
            corrupt = np.mean([by[(task, condition, seed)] for seed in (43, 44)])
            diffs.append(clean - corrupt)
        contrasts[condition] = paired(np.asarray(diffs))
    no_memory = [row for row in rows if row["condition"] == "no_memory"]
    seed_counts = {}
    for seed in (43, 44):
        seed_counts[str(seed)] = {}
        for condition in conditions:
            sub = [row for row in rows if row["seed"] == seed and row["condition"] == condition]
            seed_counts[str(seed)][condition] = {"n": len(sub), "success": sum(bool(row["success"]) for row in sub)}
    out = {"schema": "light.appworld.crossenv.analysis.v1", "n_tasks": len(tasks), "n_runs": len(rows), "by_app": counts, "contrasts": contrasts, "no_memory": {"n": len(no_memory), "success": sum(bool(row["success"]) for row in no_memory)}, "by_seed": seed_counts}
    (ROOT / "experiments/appworld_crossenv_stats.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = ["# AppWorld 12-Task Cross-Environment Replication", "", "| App | Condition | Success |", "|---|---|---:|"]
    for app in ("phone", "gmail", "todoist"):
        for condition in conditions:
            c = counts[app][condition]
            lines.append(f"| {app} | {condition} | {c['success']}/{c['n']} |")
    lines += ["", "## Task-level paired contrasts (2 seeds averaged per task)", "", "| Condition | Failure increase | 95% CI | exact sign-flip p |", "|---|---:|---:|---:|"]
    for condition, item in contrasts.items():
        lines.append(f"| {condition} | {item['mean_difference']*100:+.1f} pp | [{item['ci_lower']*100:+.1f}, {item['ci_upper']*100:+.1f}] | {item['p_exact_signflip']:.3f} |")
    lines += ["", f"No-memory: {out['no_memory']['success']}/{out['no_memory']['n']} success.", "", "Seeds are repeated runs, not independent tasks; task is the paired unit."]
    (ROOT / "experiments/APPWORLD_CROSSENV_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
