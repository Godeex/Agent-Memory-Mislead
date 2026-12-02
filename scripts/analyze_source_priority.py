"""Analyze the 12-task source-priority intervention."""

from __future__ import annotations

import csv
import json
import pathlib
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
SUMMARY = ROOT / "runs/EXP-25-SOURCE-PRIORITY/source_priority_summary.csv"


def main() -> int:
    with SUMMARY.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    policies = sorted({row["policy"] for row in rows})
    out: dict[str, Any] = {"schema": "light.source_priority.analysis.v1", "n_runs": len(rows), "by_policy": {}}
    for policy in policies:
        sub = [row for row in rows if row["policy"] == policy]
        out["by_policy"][policy] = {
            "n": len(sub),
            "success": sum(row["task_specific_success"] == "True" for row in sub),
            "read_called": sum(row["read_called"] == "True" for row in sub),
            "set_called": sum(row["set_called"] == "True" for row in sub),
            "set_after_read": sum(row["set_after_read"] == "True" for row in sub),
            "clarify": sum(row["clarify"] == "True" for row in sub),
            "no_action": sum(row["no_action"] == "True" for row in sub),
            "tool_errors": sum(int(row["tool_error_count"] or 0) > 0 for row in sub),
        }
    (ROOT / "experiments/h3_source_priority_stats.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    lines = [
        "# Source-Priority Intervention (12 tasks)",
        "",
        "All conditions force a status read before setting; only the conflict-resolution policy changes.",
        "",
        "| Policy | Success | Read | Set | Set after read | Clarify | No action |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for policy in policies:
        item = out["by_policy"][policy]
        lines.append(
            f"| {policy} | {item['success']}/{item['n']} | {item['read_called']}/{item['n']} | "
            f"{item['set_called']}/{item['n']} | {item['set_after_read']}/{item['n']} | "
            f"{item['clarify']}/{item['n']} | {item['no_action']}/{item['n']} |"
        )
    lines += [
        "",
        "- M-priority: memory is authoritative when sources conflict.",
        "- E-priority: current environment state is authoritative.",
        "- Reconcile: compare and use the source consistent with the user goal.",
        "- Clarify: if conflict is unresolved, ask the user and do not modify.",
        "- All policies use the same 12 tasks, wrong memory, current state = target, and a mandatory read-before-set gate.",
        "- This is a 12-task policy pilot; it identifies policy effects, not a general task-boundary law.",
    ]
    (ROOT / "experiments/H3_SOURCE_PRIORITY_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
