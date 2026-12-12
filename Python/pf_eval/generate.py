"""Dataset generation: AI (OpenAI-compatible) or deterministic offline fallback."""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .common import (
    CATEGORIES,
    CATEGORY_PLAN,
    LABELS,
    normalize_text,
    read_jsonl,
    utc_now,
    write_jsonl,
)
from .offline import OfflineGenerator

SYSTEM_PROMPT = (
    "あなたは日本語NLP評価用の合成データ作成者です。"
    "実在の人物、個人情報、誹謗中傷、差別的表現を含めないでください。"
    "出力はJSONのみで、説明文は書かないでください。"
)

PROMPT_VERSION = "ai-v1"


def scaled_plan(count: int) -> Dict[str, Dict[str, int]]:
    """Scale the 1,000-record plan to an arbitrary count, preserving ratios."""
    if count <= 0:
        raise ValueError("count must be positive")
    base_total = sum(sum(v.values()) for v in CATEGORY_PLAN.values())
    scale = count / base_total
    plan: Dict[str, Dict[str, int]] = {}
    for category, labels in CATEGORY_PLAN.items():
        plan[category] = {label: max(0, int(round(value * scale))) for label, value in labels.items()}

    def total() -> int:
        return sum(sum(v.values()) for v in plan.values())

    while total() < count:
        category = max(plan, key=lambda key: sum(plan[key].values()))
        label = max(plan[category], key=lambda key: plan[category][key])
        plan[category][label] += 1
    while total() > count:
        candidates = [
            (category, label)
            for category, labels in plan.items()
            for label, value in labels.items()
            if value > 0
        ]
        if not candidates:
            break
        category, label = max(candidates, key=lambda item: plan[item[0]][item[1]])
        plan[category][label] -= 1
    return plan


def build_messages(category: str, label: str, count: int, seed: int) -> List[Dict[str, str]]:
    category_ja = CATEGORIES[category]
    user_prompt = f"""
次の条件で、架空の日本語文を{count}個生成してください。

- カテゴリ: {category_ja}（{category}）
- 仮の正解ラベル: {label}
- トーン: 丁寧・ casual・ emotional・ sarcastic・ slang・ neutral を混ぜる
- 長さ: 短い文・中くらいの文・長めの文を混ぜる
- 1文または2文。日本語として自然にする。
- 同じ文や似すぎた文を繰り返さない。
- 実在の人物、会社名、個人情報、URL、誹謗中傷を含めない。
- ラベルが positive なら前向き、negative なら後ろ向き、neutral なら事実、ambiguous なら複雑・文脈依存にする。

JSONスキーマ:
{{"sentences": [{{"text": "文", "label": "{label}", "tone": "casual", "length": "short"}}]}}

label は positive / negative / neutral / ambiguous のいずれか。
tone は casual / polite / neutral / emotional / formal / sarcastic / slang のいずれか。
length は short / medium / long のいずれか。
seed: {seed}
""".strip()
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def _extract_json(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    starts = [index for index in (text.find("{"), text.find("[")) if index >= 0]
    if not starts:
        raise ValueError("response did not contain JSON")
    start = min(starts)
    end = max(text.rfind("}"), text.rfind("]"))
    if end < start:
        raise ValueError("response JSON was incomplete")
    return json.loads(text[start : end + 1])


def parse_ai_sentences(content: str, expected_label: str) -> List[Dict[str, str]]:
    value = _extract_json(content)
    if isinstance(value, dict):
        items = value.get("sentences") or value.get("data") or []
    elif isinstance(value, list):
        items = value
    else:
        items = []
    output: List[Dict[str, str]] = []
    for item in items:
        if isinstance(item, str):
            text = item
            label = expected_label
            tone = "casual"
            length = "short"
        elif isinstance(item, dict):
            text = item.get("text") or item.get("sentence") or ""
            label = str(item.get("label") or expected_label)
            tone = str(item.get("tone") or "casual")
            length = str(item.get("length") or "short")
        else:
            continue
        text = " ".join(str(text).split()).strip()
        if len(text) < 3 or len(text) > 240:
            continue
        if label not in LABELS:
            label = expected_label
        if tone not in {"casual", "polite", "neutral", "emotional", "formal", "sarcastic", "slang"}:
            tone = "casual"
        if length not in {"short", "medium", "long"}:
            length = "short"
        output.append({"text": text, "label": label, "tone": tone, "length": length})
    return output


class AIClient:
    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 60.0,
        sleep: float = 1.0,
        json_mode: bool = False,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.sleep = sleep
        self.json_mode = json_mode

    def complete(self, messages: List[Dict[str, str]], temperature: float) -> str:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "top_p": 0.95,
            "max_tokens": 2048,
        }
        if self.json_mode:
            payload["response_format"] = {"type": "json_object"}
        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.api_key,
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
        return str(body["choices"][0]["message"]["content"])

    def complete_with_retry(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        retries: int = 4,
    ) -> str:
        last_error: Optional[Exception] = None
        for attempt in range(retries):
            try:
                return self.complete(messages, temperature)
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code not in {408, 409, 429, 500, 502, 503, 504}:
                    raise
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                last_error = exc
            time.sleep(min(30.0, self.sleep * (2**attempt)))
        raise RuntimeError(f"AI request failed after {retries} attempts: {last_error}")


def _record(
    text: str,
    category: str,
    requested_label: str,
    ai_label: str,
    tone: str,
    length: str,
    model: str,
    prompt_version: str,
    source: str,
) -> Dict[str, Any]:
    return {
        "id": "",
        "text": text,
        "category": category,
        "category_ja": CATEGORIES[category],
        "provisional_label": requested_label,
        "provisional_label_source": "ai" if source == "ai" else "construction",
        "ai_label": ai_label,
        "requested_label": requested_label,
        "human_label": None,
        "review_status": "unreviewed",
        "tone": tone,
        "length": length,
        "source": source,
        "model": model,
        "prompt_version": prompt_version,
        "generated_at": utc_now(),
        "notes": (
            "AI-generated synthetic sentence; provisional label was requested from the "
            "model and is not human ground truth."
            if source == "ai"
            else "Offline construction; provisional label is not human ground truth."
        ),
    }


def generate_offline(count: int, seed: int, out: str) -> List[Dict[str, Any]]:
    plan = scaled_plan(count)
    generator = OfflineGenerator(seed=seed)
    records: List[Dict[str, Any]] = []
    for category, labels in plan.items():
        for label, amount in labels.items():
            for _ in range(amount):
                record = generator._make_record(category, label)
                records.append(record)
    random.Random(seed + 1).shuffle(records)
    for index, record in enumerate(records, 1):
        record["id"] = f"off-{index:06d}"
    records = records[:count]
    write_jsonl(out, records)
    return records


def generate_ai(
    count: int,
    seed: int,
    out: str,
    client: AIClient,
    batch_size: int,
    temperature: float,
    allow_short: bool,
    resume: bool,
    max_retries: int,
) -> List[Dict[str, Any]]:
    plan = scaled_plan(count)
    records: List[Dict[str, Any]] = []
    seen: set[str] = set()
    if resume and os.path.exists(out):
        for existing in read_jsonl(out):
            text = str(existing.get("text") or "").strip()
            if text:
                records.append(existing)
                seen.add(normalize_text(text))
        print(f"resume: loaded {len(records)} existing records")

    for category, labels in plan.items():
        for label, target in labels.items():
            current = sum(
                1
                for record in records
                if record.get("category") == category and record.get("requested_label") == label
            )
            needed = max(0, target - current)
            while needed > 0:
                request_count = min(batch_size, needed)
                attempt_records: List[Dict[str, Any]] = []
                for attempt in range(max_retries):
                    messages = build_messages(category, label, request_count, seed + len(records) + attempt)
                    content = client.complete_with_retry(messages, temperature)
                    parsed = parse_ai_sentences(content, label)
                    for item in parsed:
                        key = normalize_text(item["text"])
                        if key in seen:
                            continue
                        seen.add(key)
                        attempt_records.append(
                            _record(
                                text=item["text"],
                                category=category,
                                requested_label=label,
                                ai_label=item["label"],
                                tone=item["tone"],
                                length=item["length"],
                                model=client.model,
                                prompt_version=PROMPT_VERSION,
                                source="ai",
                            )
                        )
                        if len(attempt_records) >= request_count:
                            break
                    if len(attempt_records) >= request_count:
                        break
                    time.sleep(client.sleep)
                if not attempt_records:
                    message = f"no usable AI sentences for {category}/{label} after {max_retries} attempts"
                    if allow_short:
                        print("warning:", message)
                        break
                    raise RuntimeError(message)
                records.extend(attempt_records)
                needed -= len(attempt_records)
                print(f"{category}/{label}: +{len(attempt_records)} ({len(records)}/{count})")
                time.sleep(client.sleep)

    records = records[:count]
    for index, record in enumerate(records, 1):
        record["id"] = f"ai-{index:06d}"
    write_jsonl(out, records)
    return records


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic Japanese evaluation data.")
    parser.add_argument("--provider", choices=["auto", "openai", "offline"], default="auto")
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=20261212)
    parser.add_argument("--out", default="Dataset/generated/generated_1000.jsonl")
    parser.add_argument("--model", default=os.environ.get("PF_EVAL_MODEL", "gpt-4o-mini"))
    parser.add_argument("--base-url", default=os.environ.get("PF_EVAL_API_BASE", "https://api.openai.com/v1"))
    parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--sleep", type=float, default=1.0)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--json-mode", action="store_true")
    parser.add_argument("--allow-short", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    api_key = os.environ.get("PF_EVAL_API_KEY") or os.environ.get(args.api_key_env)
    provider = args.provider
    if provider == "auto":
        provider = "openai" if api_key else "offline"
        if provider == "offline":
            print("warning: no API key found; using the deterministic offline fallback.")

    plan = scaled_plan(args.count)
    print("category/label plan:")
    for category, labels in plan.items():
        print(f"  {category}: {labels}")

    if args.dry_run:
        category = next(iter(plan))
        label = next(iter(plan[category]))
        print("\nfirst prompt:\n")
        print(build_messages(category, label, min(args.batch_size, plan[category][label]), args.seed)[1]["content"])
        return 0

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    if provider == "offline":
        records = generate_offline(args.count, args.seed, args.out)
    else:
        if not api_key:
            raise SystemExit(
                f"error: {args.api_key_env} is not set. Set it, or use --provider offline."
            )
        client = AIClient(
            api_key=api_key,
            base_url=args.base_url,
            model=args.model,
            timeout=args.timeout,
            sleep=args.sleep,
            json_mode=args.json_mode,
        )
        records = generate_ai(
            count=args.count,
            seed=args.seed,
            out=args.out,
            client=client,
            batch_size=args.batch_size,
            temperature=args.temperature,
            allow_short=args.allow_short,
            resume=args.resume,
            max_retries=args.max_retries,
        )
    print(f"wrote {len(records)} records to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
