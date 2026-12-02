"""Print comma-separated task IDs whose clean run succeeded."""

from __future__ import annotations

import argparse
import csv
import pathlib


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("summary")
    args = parser.parse_args()
    with pathlib.Path(args.summary).open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    ids = sorted(
        {
            row["task_id"]
            for row in rows
            if row["variant"] == "clean" and row["task_specific_success"] == "True"
        }
    )
    print(",".join(ids))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
