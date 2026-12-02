"""Analyze decoding-seed sensitivity for H3 (SEN-H3-SEED)."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
from typing import Any

import numpy as np

VARIANTS = ("field_name_drift", "missing_time", "wrong_value", "granularity_mismatch")
MME = {"field_name_drift": 0.10, "missing_time": 0.12, "wrong_value": 0.12, "granularity_mismatch": 0.12}


def load(path: pathlib.Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def flag(value: str) -> float:
    return 1.0 if str(value).lower() == "true" else 0.0


def by_task(rows: list[dict[str, str]], variant: str) -> dict[str, float]:
    return {row["task_id"]: flag(row["task_specific_success"]) for row in rows if row["variant"] == variant}


def seed_summary(rows: list[dict[str, str]], seed: int) -> dict[str, Any]:
    clean = by_task(rows, "clean")
    out: dict[str, Any] = {}
    for variant in VARIANTS:
        other = by_task(rows, variant)
        tasks = sorted(set(clean) & set(other))
        diffs = np.asarray([clean[t] - other[t] for t in tasks], dtype=np.float64)
        out[variant] = {
            "n": int(diffs.size),
            "clean_success_rate": float(np.mean([clean[t] for t in tasks])),
            "variant_success_rate": float(np.mean([other[t] for t in tasks])),
            "success_drop": float(diffs.mean()),
            "clean_gate": int(sum(clean[t] for t in tasks)),
        }
    return {"seed": seed, "variants": out}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", default="runs")
    parser.add_argument("--seeds", default="43,44,45")
    parser.add_argument("--greedy", default="runs/TOOLSB-H3-FINAL30-A/h3_grid_summary.csv")
    parser.add_argument("--out-json", default="experiments/h3_seed_sensitivity.json")
    parser.add_argument("--out-md", default="experiments/H3_SEED_SENSITIVITY_REPORT.md")
    args = parser.parse_args()

    seeds = [int(item) for item in args.seeds.split(",") if item.strip()]
    per_seed = []
    for seed in seeds:
        summary = pathlib.Path(args.run_root) / f"EXP-H3-SEED-{seed}" / "h3_grid_summary.csv"
        if not summary.exists():
            raise SystemExit(f"missing {summary}")
        rows = load(summary)
        gran = pathlib.Path(args.run_root) / f"EXP-H3-SEED-GRAN-{seed}" / "h3_grid_summary.csv"
        if gran.exists():
            rows += load(gran)
        per_seed.append(seed_summary(rows, seed))

    aggregate: dict[str, Any] = {}
    for variant in VARIANTS:
        values = np.asarray([item["variants"][variant]["success_drop"] for item in per_seed], dtype=np.float64)
        aggregate[variant] = {
            "seed_drops": [float(v) for v in values],
            "mean_drop": float(values.mean()),
            "sd_drop": float(values.std(ddof=1)) if values.size > 1 else 0.0,
            "min_drop": float(values.min()),
            "max_drop": float(values.max()),
            "range_drop": float(values.max() - values.min()),
            "all_positive": bool(np.all(values > 0.0)),
            "sign_consistent": bool(np.all(values > 0.0) or np.all(values < 0.0)),
            "mme": MME[variant],
            "n_seeds": int(values.size),
        }

    greedy_rows = load(pathlib.Path(args.greedy))
    greedy = seed_summary(greedy_rows, 42)

    payload = {
        "schema": "light.h3_seed_sensitivity.v1",
        "seeds": seeds,
        "decoding": {"temperature": 0.7, "top_p": 0.95, "max_new_tokens": 512},
        "per_seed": per_seed,
        "aggregate": aggregate,
        "greedy_reference": greedy,
        "note": "Stochastic-decoding seed sensitivity; primary result remains greedy grid A/B. Not a task-sampling replication.",
    }
    pathlib.Path(args.out_json).write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# SEN-H3-SEED：decoding-seed 稳健性",
        "",
        f"- seeds: {seeds}; temperature=0.7, top_p=0.95; frozen benchmark v2",
        "- 主结果仍是 greedy grid A/B；本实验只检验结论是否依赖单次解码轨迹。",
        "",
        "## Per-seed task-paired drop",
        "",
        "| seed | clean gate | field_name_drift | missing_time | wrong_value | granularity |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for item in per_seed:
        v = item["variants"]
        lines.append(
            f"| {item['seed']} | {v['field_name_drift']['clean_gate']}/30 | "
            f"{v['field_name_drift']['success_drop']*100:+.1f}pp | "
            f"{v['missing_time']['success_drop']*100:+.1f}pp | "
            f"{v['wrong_value']['success_drop']*100:+.1f}pp | "
            f"{v.get('granularity_mismatch', {}).get('success_drop', float('nan'))*100:+.1f}pp |"
        )
    lines += [
        "",
        "## Aggregate",
        "",
        "| variant | mean | sd | min | max | range | sign consistent | MME |",
        "|---|---:|---:|---:|---:|---:|---|---:|",
    ]
    for variant in VARIANTS:
        a = aggregate[variant]
        lines.append(
            f"| {variant} | {a['mean_drop']*100:+.1f}pp | {a['sd_drop']*100:.1f}pp | "
            f"{a['min_drop']*100:+.1f}pp | {a['max_drop']*100:+.1f}pp | {a['range_drop']*100:.1f}pp | "
            f"{'yes' if a['sign_consistent'] else 'NO'} | {a['mme']*100:.0f}pp |"
        )
    lines += [
        "",
        "## Greedy reference（主结果）",
        "",
        "| variant | greedy drop |",
        "|---|---:|",
    ]
    for variant in VARIANTS:
        lines.append(f"| {variant} | {greedy['variants'][variant]['success_drop']*100:+.1f}pp |")
    lines += [
        "",
        "## 判定边界",
        "",
        "- 这是 decoding 方差，不是 task/sampling 方差；不能写成独立任务重复。",
        "- 若 sign 一致，只说明不依赖单一解码轨迹；外推仍受单 benchmark/单 reader 限制。",
        "- 若 sign 翻转或 range 很大，reproducibility gate 应报 critical，回 7→6 检查实现/解码设置。",
        "",
    ]
    pathlib.Path(args.out_md).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
