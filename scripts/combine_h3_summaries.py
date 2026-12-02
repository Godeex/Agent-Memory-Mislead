"""Combine H3 grid summaries, keeping one row per run_id."""

from __future__ import annotations

import argparse
import csv
import pathlib


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", nargs="+", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    rows: dict[str, dict[str, str]] = {}
    fieldnames: list[str] = []
    for path in map(pathlib.Path, args.inputs):
        with path.open(encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if not fieldnames:
                fieldnames = list(reader.fieldnames or [])
            for row in reader:
                rows[row["run_id"]] = row
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows[key] for key in sorted(rows))
    print(f"wrote {out} ({len(rows)} unique runs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
