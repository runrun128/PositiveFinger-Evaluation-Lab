"""Dependency-free tests for the Python half of the lab.

Run with:
    PYTHONPATH=Python python3 -m unittest discover -s Tests/python -v
"""

from __future__ import annotations

import csv
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pf_eval.analyze import _confusion, _errors, _evaluate
from pf_eval.audit import audit
from pf_eval.common import normalize_text, sha256_file
from pf_eval.freeze import freeze
from pf_eval.generate import AIClient, parse_ai_sentences, scaled_plan
from pf_eval.review import import_csv


def record(record_id, label, category="positive_expression", text=None):
    return {
        "id": record_id,
        "text": text or f"文{record_id}",
        "category": category,
        "provisional_label": label,
        "provisional_label_source": "construction",
        "human_label": None,
        "review_status": "unreviewed",
    }


def prediction(record_id, label):
    return {
        "id": record_id,
        "predicted_label": label,
        "raw_label": label,
        "engine": "test",
    }


class MetricsTests(unittest.TestCase):
    def test_confusion_and_errors(self):
        gold = ["positive", "positive", "negative", "negative", "neutral", "ambiguous"]
        predicted = ["positive", "negative", "positive", "neutral", "neutral", "ambiguous"]
        matrix = _confusion(gold, predicted)
        self.assertEqual(matrix["positive"]["positive"], 1)
        self.assertEqual(matrix["positive"]["negative"], 1)
        self.assertEqual(matrix["negative"]["positive"], 1)
        self.assertEqual(matrix["negative"]["neutral"], 1)
        errors = _errors(matrix)
        self.assertEqual(errors["positive_miss"], 1)
        self.assertEqual(errors["negative_as_positive"], 1)
        self.assertEqual(errors["negative_miss"], 1)
        self.assertEqual(errors["false_alarm"], 0)

    def test_evaluate_accuracy_and_missing(self):
        records = [
            record("1", "positive"),
            record("2", "negative"),
            record("3", "neutral"),
            record("4", "negative"),
        ]
        predictions = {
            "1": prediction("1", "positive"),
            "2": prediction("2", "positive"),
            "3": prediction("3", "neutral"),
        }
        metrics = _evaluate(records, predictions, "auto")
        self.assertEqual(metrics["count"], 3)
        self.assertEqual(metrics["missing_predictions"], 1)
        self.assertAlmostEqual(metrics["accuracy"], 2 / 3, places=5)
        self.assertEqual(metrics["errors"]["negative_as_positive"], 1)
        self.assertEqual(metrics["gold_counts"]["negative"], 1)

    def test_human_label_overrides_provisional(self):
        records = [record("1", "positive")]
        records[0]["human_label"] = "negative"
        records[0]["review_status"] = "reviewed"
        metrics = _evaluate(records, {"1": prediction("1", "negative")}, "auto")
        self.assertEqual(metrics["accuracy"], 1.0)
        self.assertEqual(metrics["by_label_source"]["human"]["count"], 1)

    def test_provisional_field_ignores_human(self):
        records = [record("1", "positive")]
        records[0]["human_label"] = "negative"
        metrics = _evaluate(records, {"1": prediction("1", "positive")}, "provisional")
        self.assertEqual(metrics["accuracy"], 1.0)


class DatasetTests(unittest.TestCase):
    def test_normalization_and_audit_duplicates(self):
        self.assertEqual(normalize_text(" 嬉しい　です "), normalize_text("嬉しい です"))
        records = [record("1", "positive", text="同じ文。"), record("2", "positive", text="同じ文。")]
        result = audit(records)
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["unique_texts"], 1)
        self.assertEqual(result["duplicate_groups"], 1)

    def test_freeze_writes_manifest_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            source = os.path.join(directory, "source.jsonl")
            frozen = os.path.join(directory, "frozen.jsonl")
            manifest = os.path.join(directory, "manifest.json")
            with open(source, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(record("1", "positive"), ensure_ascii=False) + "\n")
            result = freeze(source, frozen, "test", "1", "note", False, manifest)
            self.assertEqual(result["sha256"], sha256_file(frozen))
            self.assertEqual(result["count"], 1)


class GenerationTests(unittest.TestCase):
    def test_scaled_plan_preserves_total(self):
        for count in [10, 137, 1000]:
            plan = scaled_plan(count)
            self.assertEqual(sum(sum(labels.values()) for labels in plan.values()), count)

    def test_parse_ai_sentences_handles_fences_and_invalid_labels(self):
        content = """```json
        {"sentences": [
          {"text": "今日はうれしい。", "label": "positive", "tone": "casual", "length": "short"},
          {"text": "意味不明なラベル。", "label": "great", "tone": "unknown", "length": "huge"}
        ]}
        ```"""
        parsed = parse_ai_sentences(content, "neutral")
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[1]["label"], "neutral")
        self.assertEqual(parsed[1]["tone"], "casual")
        self.assertEqual(parsed[1]["length"], "short")

    def test_ai_client_posts_openai_compatible_payload(self):
        captured = {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                captured["path"] = self.path
                captured["auth"] = self.headers.get("Authorization")
                captured["payload"] = json.loads(self.rfile.read(length))
                body = json.dumps({
                    "choices": [{"message": {"content": '{"sentences": [{"text": "テスト。", "label": "neutral"}]}'}}]
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            client = AIClient(
                api_key="test-key",
                base_url=f"http://127.0.0.1:{server.server_port}/v1",
                model="test-model",
                sleep=0,
            )
            content = client.complete([{"role": "user", "content": "hi"}], 0.2)
        finally:
            server.shutdown()
            thread.join(timeout=5)

        self.assertEqual(captured["path"], "/v1/chat/completions")
        self.assertEqual(captured["auth"], "Bearer test-key")
        self.assertEqual(captured["payload"]["model"], "test-model")
        self.assertIn("テスト", content)


class ReviewTests(unittest.TestCase):
    def test_import_marks_reviewed_and_rejects_bad_label(self):
        with tempfile.TemporaryDirectory() as directory:
            source = os.path.join(directory, "source.jsonl")
            reviewed = os.path.join(directory, "reviewed.jsonl")
            sheet = os.path.join(directory, "sheet.csv")
            with open(source, "w", encoding="utf-8") as handle:
                for item in [record("1", "positive"), record("2", "negative")]:
                    handle.write(json.dumps(item, ensure_ascii=False) + "\n")
            with open(sheet, "w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["id", "human_label", "review_status"])
                writer.writeheader()
                writer.writerow({"id": "1", "human_label": "neutral", "review_status": "unreviewed"})
                writer.writerow({"id": "2", "human_label": "", "review_status": "unreviewed"})
            import_csv(source, sheet, reviewed)
            with open(reviewed, encoding="utf-8") as handle:
                rows = [json.loads(line) for line in handle if line.strip()]
            self.assertEqual(rows[0]["human_label"], "neutral")
            self.assertEqual(rows[0]["review_status"], "reviewed")
            self.assertIsNone(rows[1]["human_label"])
            self.assertEqual(rows[1]["review_status"], "unreviewed")

            with open(sheet, "w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["id", "human_label", "review_status"])
                writer.writeheader()
                writer.writerow({"id": "1", "human_label": "excellent", "review_status": "reviewed"})
            with self.assertRaises(ValueError):
                import_csv(source, sheet, reviewed)


if __name__ == "__main__":
    unittest.main()
