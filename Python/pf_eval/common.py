"""Shared constants and I/O helpers for the PositiveFinger evaluation lab."""

from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional

LABELS: List[str] = ["positive", "negative", "neutral", "ambiguous"]
LABEL_SET = set(LABELS)

# Category id -> Japanese display name.
CATEGORIES: Dict[str, str] = {
    "positive_expression": "ポジティブ表現",
    "negative_expression": "ネガティブ表現",
    "negation": "否定表現",
    "contrast": "逆接表現",
    "sarcasm": "皮肉・嫌味",
    "slang": "若者言葉・ネットスラング",
    "daily_conversation": "日常会話",
    "complex_emotion": "複雑な感情",
    "context_dependent": "文脈依存表現",
    "neutral": "中立表現",
}

# Exact 1,000-record plan used by the offline generator.
# The four label totals are 250 each.
CATEGORY_PLAN: Dict[str, Dict[str, int]] = {
    "positive_expression": {"positive": 140},
    "negative_expression": {"negative": 90},
    "negation": {"positive": 30, "negative": 30},
    "contrast": {"positive": 25, "negative": 25},
    "sarcasm": {"negative": 50},
    "slang": {"positive": 25, "negative": 25},
    "daily_conversation": {"neutral": 60, "positive": 30, "negative": 30},
    "complex_emotion": {"ambiguous": 125},
    "context_dependent": {"ambiguous": 125},
    "neutral": {"neutral": 190},
}

TOTAL_BY_LABEL: Dict[str, int] = {
    label: sum(plan.get(label, 0) for plan in CATEGORY_PLAN.values())
    for label in LABELS
}

TONES = ["casual", "polite", "neutral", "emotional", "formal", "sarcastic", "slang"]

PROVISIONAL_LABEL_FIELD = "provisional_label"
HUMAN_LABEL_FIELD = "human_label"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_text(text: str) -> str:
    """Normalize only for deduplication; the original text is always preserved."""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", "", text)
    return text.strip().lower()


def ensure_parent(path: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)


def read_jsonl(path: str) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    with open(path, encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number}: expected a JSON object")
            records.append(value)
    return records


def iter_jsonl(path: str) -> Iterable[Dict[str, Any]]:
    with open(path, encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if isinstance(value, dict):
                yield value


def write_jsonl(path: str, records: Iterable[Dict[str, Any]]) -> int:
    ensure_parent(path)
    count = 0
    with open(path, "w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=False))
            handle.write("\n")
            count += 1
    return count


def write_json(path: str, value: Any) -> None:
    ensure_parent(path)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def read_json(path: str) -> Any:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_valid_label(value: Any) -> bool:
    return isinstance(value, str) and value in LABEL_SET


def clean_label(value: Any) -> Optional[str]:
    if is_valid_label(value):
        return str(value)
    return None


def gold_label(record: Dict[str, Any], field: str = "auto") -> Optional[str]:
    human = clean_label(record.get(HUMAN_LABEL_FIELD))
    provisional = clean_label(record.get(PROVISIONAL_LABEL_FIELD))
    if field == "human":
        return human
    if field == "provisional":
        return provisional
    return human or provisional


def label_source(record: Dict[str, Any], field: str = "auto") -> str:
    human = clean_label(record.get(HUMAN_LABEL_FIELD))
    if field != "provisional" and human:
        return "human"
    return str(record.get("provisional_label_source") or "provisional")


def count_by(records: Iterable[Dict[str, Any]], key: str) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for record in records:
        value = record.get(key)
        if value is None or value == "":
            value = "missing"
        counts[str(value)] = counts.get(str(value), 0) + 1
    return dict(sorted(counts.items()))
