"""Human review workflow: export CSV, import corrections, or review interactively."""

from __future__ import annotations

import argparse
import csv
import os
import sys
from typing import Dict, List, Optional

from .common import (
    LABELS,
    LABEL_SET,
    count_by,
    read_jsonl,
    utc_now,
    write_jsonl,
)

CSV_FIELDS = [
    "id",
    "text",
    "category",
    "category_ja",
    "provisional_label",
    "provisional_label_source",
    "human_label",
    "review_status",
    "tone",
    "length",
    "source",
    "notes",
]
REVIEW_STATUSES = {"pending", "unreviewed", "reviewed", "skipped"}


def export_csv(input_path: str, output_path: str, only_pending: bool = False) -> int:
    records = read_jsonl(input_path)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
    count = 0
    with open(output_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for record in records:
            status = str(record.get("review_status") or "pending")
            if only_pending and status not in {"pending", "unreviewed"}:
                continue
            writer.writerow(
                {
                    "id": record.get("id", ""),
                    "text": record.get("text", ""),
                    "category": record.get("category", ""),
                    "category_ja": record.get("category_ja", ""),
                    "provisional_label": record.get("provisional_label", ""),
                    "provisional_label_source": record.get("provisional_label_source", ""),
                    "human_label": record.get("human_label") or "",
                    "review_status": status,
                    "tone": record.get("tone", ""),
                    "length": record.get("length", ""),
                    "source": record.get("source", ""),
                    "notes": record.get("notes", ""),
                }
            )
            count += 1
    print(f"exported {count} rows to {output_path}")
    return count


def import_csv(input_path: str, csv_path: str, output_path: str) -> int:
    records = read_jsonl(input_path)
    by_id = {str(record.get("id")): record for record in records}
    if len(by_id) != len(records):
        raise ValueError("input contains duplicate ids")

    updated = 0
    with open(csv_path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = {"id", "human_label", "review_status"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV is missing columns: {sorted(missing)}")
        for row in reader:
            record_id = str(row.get("id") or "").strip()
            if not record_id or record_id not in by_id:
                continue
            human_label = str(row.get("human_label") or "").strip()
            status = str(row.get("review_status") or "").strip()
            if human_label and human_label not in LABEL_SET:
                raise ValueError(f"{record_id}: invalid human_label '{human_label}'")
            if status and status not in REVIEW_STATUSES:
                raise ValueError(f"{record_id}: invalid review_status '{status}'")
            if human_label and not status:
                status = "reviewed"
            if human_label and status in {"pending", "unreviewed", "skipped"}:
                status = "reviewed"
            if not status:
                status = "pending"
            record = by_id[record_id]
            record["human_label"] = human_label or None
            record["review_status"] = status
            if human_label:
                record["reviewed_at"] = utc_now()
            updated += 1

    write_jsonl(output_path, records)
    print(f"imported {updated} rows; wrote {len(records)} records to {output_path}")
    return updated


def review_interactive(input_path: str, output_path: str, start: int = 0) -> int:
    records = read_jsonl(input_path)
    reviewed = 0
    print("Commands: p=positive n=negative u=neutral a=ambiguous s=skip q=quit")
    for index in range(start, len(records)):
        record = records[index]
        if record.get("review_status") == "reviewed":
            continue
        print("\n" + "-" * 72)
        print(f"[{index + 1}/{len(records)}] {record.get('category_ja')} / {record.get('provisional_label')}")
        print(record.get("text", ""))
        answer = input("label> ").strip().lower()
        if answer in {"q", "quit"}:
            break
        if answer in {"s", "skip"}:
            record["review_status"] = "skipped"
            continue
        mapping = {"p": "positive", "n": "negative", "u": "neutral", "a": "ambiguous"}
        label = mapping.get(answer, answer)
        if label not in LABEL_SET:
            print("unknown label; skipped")
            continue
        record["human_label"] = label
        record["review_status"] = "reviewed"
        record["reviewed_at"] = utc_now()
        reviewed += 1
        # Save after every item so an interrupted review is not lost.
        write_jsonl(output_path, records)
    write_jsonl(output_path, records)
    print(f"\nreviewed {reviewed} records this session; wrote {len(records)} records to {output_path}")
    return reviewed


def stats(input_path: str) -> None:
    records = read_jsonl(input_path)
    print(f"total: {len(records)}")
    for field in ["provisional_label", "human_label", "review_status", "category", "source"]:
        print(f"\n{field}:")
        for key, value in count_by(records, field).items():
            print(f"  {key}: {value}")
    reviewed = sum(1 for record in records if record.get("review_status") == "reviewed")
    print(f"\nhuman-reviewed: {reviewed} / {len(records)}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Review generated data before evaluation.")
    sub = parser.add_subparsers(dest="command", required=True)

    export = sub.add_parser("export", help="Export JSONL to an editable CSV.")
    export.add_argument("--input", required=True)
    export.add_argument("--output", required=True)
    export.add_argument("--only-pending", action="store_true")

    imp = sub.add_parser("import", help="Import a reviewed CSV back to JSONL.")
    imp.add_argument("--input", required=True)
    imp.add_argument("--csv", required=True)
    imp.add_argument("--output", required=True)

    interactive = sub.add_parser("interactive", help="Review records one by one.")
    interactive.add_argument("--input", required=True)
    interactive.add_argument("--output", required=True)
    interactive.add_argument("--start", type=int, default=0)

    stat = sub.add_parser("stats", help="Show label and review counts.")
    stat.add_argument("--input", required=True)

    args = parser.parse_args(argv)
    if args.command == "export":
        export_csv(args.input, args.output, args.only_pending)
    elif args.command == "import":
        import_csv(args.input, args.csv, args.output)
    elif args.command == "interactive":
        review_interactive(args.input, args.output, args.start)
    elif args.command == "stats":
        stats(args.input)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
