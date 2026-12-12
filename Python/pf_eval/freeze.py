"""Freeze an evaluation dataset and record its hash.

The manifest is the contract used by the analyzer: if the file changes after
freezing, analysis fails unless --allow-unfrozen is passed.
"""

from __future__ import annotations

import argparse
import os
import shutil
from typing import Dict, List, Optional

from .common import (
    CATEGORIES,
    LABELS,
    LABEL_SET,
    count_by,
    read_jsonl,
    sha256_file,
    utc_now,
    write_json,
)


def validate(records: List[dict]) -> None:
    seen = set()
    for index, record in enumerate(records, 1):
        record_id = str(record.get("id") or "").strip()
        text = str(record.get("text") or "").strip()
        if not record_id:
            raise ValueError(f"record {index}: missing id")
        if record_id in seen:
            raise ValueError(f"record {index}: duplicate id {record_id}")
        seen.add(record_id)
        if not text:
            raise ValueError(f"{record_id}: empty text")
        if record.get("provisional_label") not in LABEL_SET:
            raise ValueError(f"{record_id}: invalid provisional_label {record.get('provisional_label')!r}")
        if record.get("human_label") is not None and record.get("human_label") not in LABEL_SET:
            raise ValueError(f"{record_id}: invalid human_label {record.get('human_label')!r}")
        if record.get("category") not in CATEGORIES:
            raise ValueError(f"{record_id}: invalid category {record.get('category')!r}")


def freeze(
    input_path: str,
    output_path: str,
    name: str,
    version: str,
    notes: str,
    force: bool,
    manifest_path: Optional[str] = None,
) -> Dict[str, object]:
    if os.path.exists(output_path) and os.path.abspath(input_path) != os.path.abspath(output_path) and not force:
        raise FileExistsError(f"{output_path} exists; pass --force to overwrite")
    records = read_jsonl(input_path)
    validate(records)

    if os.path.abspath(input_path) != os.path.abspath(output_path):
        os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
        shutil.copyfile(input_path, output_path)

    reviewed = sum(1 for record in records if record.get("review_status") == "reviewed" and record.get("human_label"))
    manifest = {
        "name": name,
        "version": version,
        "created_at": utc_now(),
        "source": os.path.relpath(input_path),
        "output": os.path.relpath(output_path),
        "sha256": sha256_file(output_path),
        "count": len(records),
        "labels": count_by(records, "provisional_label"),
        "human_labels": count_by(records, "human_label"),
        "categories": count_by(records, "category"),
        "label_sources": count_by(records, "provisional_label_source"),
        "review_status": count_by(records, "review_status"),
        "human_reviewed": reviewed,
        "notes": notes,
        "warning": "AI/construction labels are provisional, not human ground truth."
        if reviewed == 0
        else "Human-reviewed records are mixed with provisional labels.",
    }
    target = manifest_path or os.path.join(os.path.dirname(os.path.abspath(output_path)), "manifest.json")
    write_json(target, manifest)
    print(f"froze {len(records)} records -> {output_path}")
    print(f"sha256: {manifest['sha256']}")
    print(f"labels: {manifest['labels']}")
    print(f"human-reviewed: {reviewed}/{len(records)}")
    print(f"manifest: {target}")
    return manifest


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Freeze the test dataset with a SHA-256 manifest.")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--name", default="gold")
    parser.add_argument("--version", default="1")
    parser.add_argument("--notes", default="Frozen evaluation set. Do not edit after freezing.")
    parser.add_argument("--manifest")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    freeze(
        input_path=args.input,
        output_path=args.output,
        name=args.name,
        version=args.version,
        notes=args.notes,
        force=args.force,
        manifest_path=args.manifest,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
