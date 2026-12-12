"""Dataset audit: duplicates, category × label counts, length and tone spread."""

from __future__ import annotations

import argparse
import os
from typing import Any, Dict, List, Optional

from .common import (
    CATEGORIES,
    LABELS,
    count_by,
    normalize_text,
    read_jsonl,
    write_json,
)


def audit(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    seen: Dict[str, List[str]] = {}
    for record in records:
        key = normalize_text(str(record.get("text") or ""))
        seen.setdefault(key, []).append(str(record.get("id") or ""))
    duplicates = {key: ids for key, ids in seen.items() if len(ids) > 1}

    crosstab: Dict[str, Dict[str, int]] = {}
    for record in records:
        category = str(record.get("category") or "unknown")
        label = str(record.get("provisional_label") or "missing")
        crosstab.setdefault(category, {})
        crosstab[category][label] = crosstab[category].get(label, 0) + 1

    lengths = count_by(records, "length")
    tones = count_by(records, "tone")
    text_chars = [len(str(record.get("text") or "")) for record in records]

    return {
        "count": len(records),
        "unique_texts": len(seen),
        "duplicate_groups": len(duplicates),
        "duplicate_examples": dict(list(duplicates.items())[:10]),
        "labels": {label: count_by(records, "provisional_label").get(label, 0) for label in LABELS},
        "categories": count_by(records, "category"),
        "crosstab": crosstab,
        "length_buckets": lengths,
        "tones": tones,
        "characters": {
            "min": min(text_chars) if text_chars else 0,
            "max": max(text_chars) if text_chars else 0,
            "mean": round(sum(text_chars) / len(text_chars), 2) if text_chars else 0,
            "over_200": sum(1 for value in text_chars if value > 200),
        },
        "review_status": count_by(records, "review_status"),
        "known_categories": sorted(CATEGORIES),
        "unknown_categories": sorted(set(count_by(records, "category")) - set(CATEGORIES)),
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit a generated or frozen dataset.")
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--out")
    args = parser.parse_args(argv)

    outputs: Dict[str, Any] = {}
    for path in args.inputs:
        records = read_jsonl(path)
        result = audit(records)
        outputs[path] = result
        print(f"\n{path}")
        print(f"  records: {result['count']} unique: {result['unique_texts']} dup groups: {result['duplicate_groups']}")
        print(f"  labels: {result['labels']}")
        print(f"  chars: min={result['characters']['min']} max={result['characters']['max']} mean={result['characters']['mean']}")
        print(f"  length buckets: {result['length_buckets']}")
        print(f"  review: {result['review_status']}")
        if result["unknown_categories"]:
            print(f"  unknown categories: {result['unknown_categories']}")
        print("  category x label:")
        for category in sorted(result["crosstab"]):
            print(f"    {category}: {result['crosstab'][category]}")

    if args.out:
        write_json(args.out, outputs if len(outputs) > 1 else next(iter(outputs.values())))
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
