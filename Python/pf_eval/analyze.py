"""Metrics, confusion matrices, per-class accuracy, error counts, and charts.

Everything is computed from:
  * a frozen test JSONL (verified against its SHA-256 manifest), and
  * one or more result JSONL files produced by `pf-evaluate`.

The analyzer never re-implements judgment. It only joins predictions to gold
labels and computes statistics.
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .charts import (
    LABEL_COLORS,
    bar_chart_svg,
    confusion_matrix_svg,
    distribution_svg,
    grouped_bar_chart_svg,
)
from .common import (
    HUMAN_LABEL_FIELD,
    LABELS,
    LABEL_SET,
    PROVISIONAL_LABEL_FIELD,
    count_by,
    gold_label,
    label_source,
    read_json,
    read_jsonl,
    sha256_file,
    utc_now,
    write_json,
)

LABEL_ORDER = ["positive", "negative", "neutral", "ambiguous"]

# Error definitions are explicit so the report cannot be misread.
#   positive_miss   : gold positive -> predicted negative (喜びの取りこぼし)
#   negative_as_positive : gold negative -> predicted positive (最も危険な誤り)
#   negative_miss   : gold negative -> predicted neutral (不満の取りこぼし)
#   false_alarm     : gold neutral  -> predicted negative
ERROR_DEFINITIONS = {
    "positive_miss": ("positive", "negative"),
    "negative_as_positive": ("negative", "positive"),
    "negative_miss": ("negative", "neutral"),
    "false_alarm": ("neutral", "negative"),
}


def _verify_manifest(test_path: str, manifest_path: Optional[str]) -> Optional[Dict[str, Any]]:
    if not manifest_path:
        return None
    manifest = read_json(manifest_path)
    expected = str(manifest.get("sha256") or "")
    actual = sha256_file(test_path)
    if expected != actual:
        raise SystemExit(
            f"error: frozen test file hash mismatch.\n  expected {expected}\n  actual   {actual}\n"
            "The test set must not change after freezing."
        )
    print(f"frozen test verified: {os.path.basename(test_path)} sha256={actual[:16]}…")
    return manifest


def _index_predictions(records: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    index: Dict[str, Dict[str, Any]] = {}
    for record in records:
        record_id = str(record.get("id") or "").strip()
        if record_id:
            index[record_id] = record
    return index


def _confusion(gold: Sequence[str], predicted: Sequence[str]) -> Dict[str, Dict[str, int]]:
    matrix = {label: {other: 0 for other in LABEL_ORDER} for label in LABEL_ORDER}
    for expected, actual in zip(gold, predicted):
        matrix[expected][actual] += 1
    return matrix


def _per_class(matrix: Dict[str, Dict[str, int]]) -> Dict[str, Dict[str, float]]:
    total = sum(sum(row.values()) for row in matrix.values()) or 1
    output: Dict[str, Dict[str, float]] = {}
    for label in LABEL_ORDER:
        true_positive = matrix[label][label]
        false_positive = sum(matrix[other][label] for other in LABEL_ORDER if other != label)
        false_negative = sum(matrix[label][other] for other in LABEL_ORDER if other != label)
        support = sum(matrix[label].values())
        precision = true_positive / (true_positive + false_positive) if (true_positive + false_positive) else 0.0
        recall = true_positive / (true_positive + false_negative) if (true_positive + false_negative) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        output[label] = {
            "precision": round(precision, 6),
            "recall": round(recall, 6),
            "f1": round(f1, 6),
            "support": support,
            "share": round(support / total, 6),
            "true_positive": true_positive,
            "false_positive": false_positive,
            "false_negative": false_negative,
        }
    return output


def _binary_positive(gold: Sequence[str], predicted: Sequence[str]) -> Dict[str, float]:
    tp = sum(1 for g, p in zip(gold, predicted) if g == "positive" and p == "positive")
    fp = sum(1 for g, p in zip(gold, predicted) if g != "positive" and p == "positive")
    fn = sum(1 for g, p in zip(gold, predicted) if g == "positive" and p != "positive")
    tn = sum(1 for g, p in zip(gold, predicted) if g != "positive" and p != "positive")
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    accuracy = (tp + tn) / max(1, tp + tn + fp + fn)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "accuracy": round(accuracy, 6),
    }


def _errors(matrix: Dict[str, Dict[str, int]]) -> Dict[str, int]:
    return {
        name: matrix[gold][predicted]
        for name, (gold, predicted) in ERROR_DEFINITIONS.items()
    }


def _evaluate(
    test_records: List[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    gold_field: str,
    sarcasm_as_negative: bool = False,
) -> Dict[str, Any]:
    gold: List[str] = []
    predicted: List[str] = []
    sources: List[str] = []
    categories: List[str] = []
    missing: List[str] = []
    for record in test_records:
        record_id = str(record.get("id") or "")
        expected = gold_label(record, gold_field)
        if expected is None:
            continue
        result = predictions.get(record_id)
        if result is None:
            missing.append(record_id)
            continue
        actual = str(result.get("predicted_label") or "")
        if actual not in LABEL_SET:
            actual = "ambiguous"
        if sarcasm_as_negative and result.get("is_sarcasm"):
            actual = "negative"
        gold.append(expected)
        predicted.append(actual)
        sources.append(label_source(record, gold_field))
        categories.append(str(record.get("category") or "unknown"))

    matrix = _confusion(gold, predicted)
    per_class = _per_class(matrix)
    correct = sum(matrix[label][label] for label in LABEL_ORDER)
    total = len(gold) or 1
    macro_f1 = sum(per_class[label]["f1"] for label in LABEL_ORDER) / len(LABEL_ORDER)
    weighted_f1 = sum(per_class[label]["f1"] * per_class[label]["support"] for label in LABEL_ORDER) / total
    errors = _errors(matrix)
    gold_counts = {label: sum(matrix[label].values()) for label in LABEL_ORDER}
    predicted_counts = {label: sum(matrix[other][label] for other in LABEL_ORDER) for label in LABEL_ORDER}

    by_source: Dict[str, Dict[str, Any]] = {}
    for source in sorted(set(sources)):
        indices = [index for index, value in enumerate(sources) if value == source]
        subset_gold = [gold[index] for index in indices]
        subset_pred = [predicted[index] for index in indices]
        subset_matrix = _confusion(subset_gold, subset_pred)
        subset_per_class = _per_class(subset_matrix)
        subset_correct = sum(subset_matrix[label][label] for label in LABEL_ORDER)
        by_source[source] = {
            "count": len(indices),
            "accuracy": round(subset_correct / max(1, len(indices)), 6),
            "macro_f1": round(sum(subset_per_class[label]["f1"] for label in LABEL_ORDER) / len(LABEL_ORDER), 6),
            "errors": _errors(subset_matrix),
        }

    by_category: Dict[str, Dict[str, Any]] = {}
    category_names = sorted(set(categories))
    for category in category_names:
        subset_gold = [value for value, name in zip(gold, categories) if name == category]
        subset_pred = [value for value, name in zip(predicted, categories) if name == category]
        subset_matrix = _confusion(subset_gold, subset_pred)
        subset_correct = sum(subset_matrix[label][label] for label in LABEL_ORDER)
        by_category[category] = {
            "count": len(subset_gold),
            "accuracy": round(subset_correct / max(1, len(subset_gold)), 6),
            "confusion": subset_matrix,
            "errors": _errors(subset_matrix),
        }

    return {
        "count": len(gold),
        "missing_predictions": len(missing),
        "missing_ids": missing[:20],
        "accuracy": round(correct / total, 6),
        "macro_f1": round(macro_f1, 6),
        "weighted_f1": round(weighted_f1, 6),
        "confusion": matrix,
        "per_class": per_class,
        "binary_positive": _binary_positive(gold, predicted),
        "errors": errors,
        "gold_counts": gold_counts,
        "predicted_counts": predicted_counts,
        "by_label_source": by_source,
        "by_category": by_category,
        "sarcasm_as_negative": sarcasm_as_negative,
        "error_definitions": {name: {"gold": pair[0], "predicted": pair[1]} for name, pair in ERROR_DEFINITIONS.items()},
    }


def _write_confusion_csv(matrix: Dict[str, Dict[str, int]], path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["gold\\predicted"] + LABEL_ORDER)
        for gold in LABEL_ORDER:
            writer.writerow([gold] + [matrix[gold][predicted] for predicted in LABEL_ORDER])


def _write_per_class_csv(per_class: Dict[str, Dict[str, float]], path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["label", "precision", "recall", "f1", "support", "share", "true_positive", "false_positive", "false_negative"])
        for label in LABEL_ORDER:
            row = per_class[label]
            writer.writerow([
                label,
                f"{row['precision']:.6f}",
                f"{row['recall']:.6f}",
                f"{row['f1']:.6f}",
                row["support"],
                f"{row['share']:.6f}",
                row["true_positive"],
                row["false_positive"],
                row["false_negative"],
            ])


def _write_category_csv(by_category: Dict[str, Dict[str, Any]], path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "category", "count", "accuracy",
            "positive_miss", "negative_as_positive", "negative_miss", "false_alarm",
        ])
        for category, row in by_category.items():
            writer.writerow([
                category,
                row["count"],
                f"{row['accuracy']:.6f}",
                row["errors"]["positive_miss"],
                row["errors"]["negative_as_positive"],
                row["errors"]["negative_miss"],
                row["errors"]["false_alarm"],
            ])


def _write_joined_jsonl(
    test_records: List[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    path: str,
    gold_field: str,
) -> int:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    written = 0
    with open(path, "w", encoding="utf-8") as handle:
        for record in test_records:
            record_id = str(record.get("id") or "")
            result = predictions.get(record_id)
            if result is None:
                continue
            merged = {
                "id": record_id,
                "text": record.get("text", ""),
                "category": record.get("category", ""),
                "gold_label": gold_label(record, gold_field),
                "label_source": label_source(record, gold_field),
                "provisional_label": record.get(PROVISIONAL_LABEL_FIELD),
                "human_label": record.get(HUMAN_LABEL_FIELD),
                "predicted_label": result.get("predicted_label"),
                "raw_label": result.get("raw_label"),
                "is_positive": result.get("is_positive"),
                "score": result.get("score"),
                "is_sarcasm": result.get("is_sarcasm"),
                "detected_words": result.get("detected_words") or [],
                "positive_words": result.get("positive_words") or [],
                "reasons": result.get("reasons") or [],
                "hits": result.get("hits") or [],
                "engine": result.get("engine"),
                "app_mode": result.get("app_mode"),
                "v2_ran": result.get("v2_ran"),
                "fallback_reason": result.get("fallback_reason"),
                "latency_ms": result.get("latency_ms"),
            }
            handle.write(json.dumps(merged, ensure_ascii=False) + "\n")
            written += 1
    return written


def _write_joined_csv(
    test_records: List[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    path: str,
    gold_field: str,
) -> int:
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    columns = [
        "id", "text", "category", "gold_label", "label_source",
        "predicted_label", "raw_label", "is_positive", "score", "is_sarcasm",
        "detected_words", "positive_words", "reasons", "hits",
        "app_mode", "v2_ran", "fallback_reason", "engine", "latency_ms",
    ]
    written = 0
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for record in test_records:
            record_id = str(record.get("id") or "")
            result = predictions.get(record_id)
            if result is None:
                continue
            writer.writerow({
                "id": record_id,
                "text": record.get("text", ""),
                "category": record.get("category", ""),
                "gold_label": gold_label(record, gold_field) or "",
                "label_source": label_source(record, gold_field),
                "predicted_label": result.get("predicted_label", ""),
                "raw_label": result.get("raw_label", ""),
                "is_positive": result.get("is_positive", ""),
                "score": result.get("score", ""),
                "is_sarcasm": result.get("is_sarcasm", ""),
                "detected_words": "|".join(result.get("detected_words") or []),
                "positive_words": "|".join(result.get("positive_words") or []),
                "reasons": "|".join(result.get("reasons") or []),
                "hits": json.dumps(result.get("hits") or [], ensure_ascii=False),
                "app_mode": result.get("app_mode") or "",
                "v2_ran": result.get("v2_ran", ""),
                "fallback_reason": result.get("fallback_reason") or "",
                "engine": result.get("engine", ""),
                "latency_ms": result.get("latency_ms", ""),
            })
            written += 1
    return written


def _run_name(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def _describe_run(predictions: Dict[str, Dict[str, Any]]) -> Tuple[str, str]:
    values = list(predictions.values())
    if not values:
        return "unknown", ""
    first = values[0]
    config = str(first.get("config") or "unknown")
    mode = str(first.get("app_mode") or "")
    label = config if not mode else f"{config}({mode})"
    return config, label


def _markdown_report(
    summary: List[Dict[str, Any]],
    manifests: List[Optional[Dict[str, Any]]],
    gold_field: str,
) -> str:
    lines: List[str] = []
    lines.append("# PositiveFinger evaluation report")
    lines.append("")
    lines.append(f"- Generated: `{utc_now()}`")
    lines.append(f"- Gold label source preference: `{gold_field}`")
    if any(item["metrics"].get("sarcasm_as_negative") for item in summary):
        lines.append(
            "- **Sensitivity mode:** engine-flagged sarcasm is scored as `negative` "
            "instead of `ambiguous`."
        )
    for manifest in manifests:
        if not manifest:
            continue
        lines.append(
            f"- Frozen test: `{manifest.get('name')}` v{manifest.get('version')} "
            f"({manifest.get('count')} records, sha256 `{str(manifest.get('sha256'))[:16]}…`)"
        )
        lines.append(f"- Human-reviewed: **{manifest.get('human_reviewed')} / {manifest.get('count')}**")
    lines.append("")
    lines.append(
        "> Provisional labels come from AI generation or template construction. "
        "They are not human ground truth; rows with `label_source=human` are the only reviewed labels."
    )
    lines.append("")

    lines.append("## Run comparison")
    lines.append("")
    lines.append("| run | engine | n | accuracy | macro F1 | weighted F1 | pos P/R/F1 | negative→positive | positive→negative |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |")
    for item in summary:
        metrics = item["metrics"]
        binary = metrics["binary_positive"]
        lines.append(
            f"| `{item['run']}` | {item['config']} | {metrics['count']} | "
            f"{metrics['accuracy']:.3f} | {metrics['macro_f1']:.3f} | {metrics['weighted_f1']:.3f} | "
            f"{binary['precision']:.2f}/{binary['recall']:.2f}/{binary['f1']:.2f} | "
            f"{metrics['errors']['negative_as_positive']} | {metrics['errors']['positive_miss']} |"
        )
    lines.append("")

    for item in summary:
        metrics = item["metrics"]
        lines.append(f"## {item['run']}")
        lines.append("")
        lines.append(f"Engine: `{item['engine']}` ・ records: {metrics['count']}")
        lines.append("")
        lines.append("### Confusion matrix (gold → predicted)")
        lines.append("")
        lines.append("| gold \\ predicted | " + " | ".join(LABEL_ORDER) + " |")
        lines.append("| --- | " + " | ".join("---:" for _ in LABEL_ORDER) + " |")
        for gold in LABEL_ORDER:
            lines.append(
                f"| **{gold}** | "
                + " | ".join(str(metrics["confusion"][gold][predicted]) for predicted in LABEL_ORDER)
                + " |"
            )
        lines.append("")
        lines.append("### Per-class")
        lines.append("")
        lines.append("| label | precision | recall | F1 | support |")
        lines.append("| --- | ---: | ---: | ---: | ---: |")
        for label in LABEL_ORDER:
            row = metrics["per_class"][label]
            lines.append(
                f"| {label} | {row['precision']:.3f} | {row['recall']:.3f} | "
                f"{row['f1']:.3f} | {row['support']} |"
            )
        lines.append("")
        lines.append("### Error counts")
        lines.append("")
        explanations = {
            "positive_miss": "positive → negative (喜びの取りこぼし)",
            "negative_as_positive": "negative → positive (ネガティブをポジティブと誤判定)",
            "negative_miss": "negative → neutral (不満の取りこぼし)",
            "false_alarm": "neutral → negative (中立をネガティブと誤判定)",
        }
        for name, value in metrics["errors"].items():
            lines.append(f"- **{name}**: {value} — {explanations.get(name, '')}")
        lines.append("")
        if metrics.get("by_label_source"):
            lines.append("### By label source")
            lines.append("")
            lines.append("| source | n | accuracy | macro F1 |")
            lines.append("| --- | ---: | ---: | ---: |")
            for source, row in metrics["by_label_source"].items():
                lines.append(f"| {source} | {row['count']} | {row['accuracy']:.3f} | {row['macro_f1']:.3f} |")
            lines.append("")
        if metrics.get("by_category"):
            lines.append("### By category")
            lines.append("")
            lines.append("| category | n | accuracy | neg→pos | pos→neg |")
            lines.append("| --- | ---: | ---: | ---: | ---: |")
            for category, row in metrics["by_category"].items():
                lines.append(
                    f"| {category} | {row['count']} | {row['accuracy']:.3f} | "
                    f"{row['errors']['negative_as_positive']} | {row['errors']['positive_miss']} |"
                )
            lines.append("")
        if metrics.get("missing_predictions"):
            lines.append(f"Missing predictions: **{metrics['missing_predictions']}** (first ids: {metrics['missing_ids']})")
            lines.append("")
        lines.append(f"Charts: `Reports/confusion_{item['run']}.svg`, `Reports/f1_{item['run']}.svg`, `Reports/distribution_{item['run']}.svg`")
        lines.append("")

    lines.append("## Limitations")
    lines.append("")
    lines.append("- The vendored engine is the shipping app's logic; the lab does not tune it.")
    lines.append("- Label quality is bounded by the dataset. Provisional labels are not human truth.")
    lines.append("- `ambiguous` is a research convenience class; the app itself does not commit to it.")
    lines.append("- A frozen test set is required before drawing conclusions; re-freeze creates a new version.")
    lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Compute metrics and charts for engine predictions.")
    parser.add_argument("--test", default="Dataset/test/test_1000.jsonl")
    parser.add_argument("--manifest", default="Dataset/test/manifest.json")
    parser.add_argument("--results-dir", default="Results/predictions")
    parser.add_argument("--out-dir", default="Results")
    parser.add_argument("--reports-dir", default="Reports")
    parser.add_argument("--gold-field", choices=["auto", "human", "provisional"], default="auto")
    parser.add_argument("--allow-unfrozen", action="store_true")
    parser.add_argument("--skip-joined", action="store_true", help="Do not write per-row joined files.")
    parser.add_argument(
        "--sarcasm-as-negative",
        action="store_true",
        help="Sensitivity analysis: count engine-flagged sarcasm as negative.",
    )
    parser.add_argument("--strict-coverage", action="store_true", help="Fail if any test id has no prediction.")
    args = parser.parse_args(argv)

    if not os.path.exists(args.test):
        raise SystemExit(f"error: test file not found: {args.test}")
    manifest = None
    if args.manifest and os.path.exists(args.manifest):
        manifest = _verify_manifest(args.test, args.manifest)
    elif not args.allow_unfrozen:
        raise SystemExit(
            f"error: manifest not found: {args.manifest}. Freeze the test set first "
            "(pf_eval.freeze) or pass --allow-unfrozen."
        )

    test_records = read_jsonl(args.test)
    expected_ids = {str(record.get("id")) for record in test_records}

    paths = sorted(glob.glob(os.path.join(args.results_dir, "*.jsonl")))
    if not paths:
        raise SystemExit(f"error: no result JSONL files in {args.results_dir}")

    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs(args.reports_dir, exist_ok=True)

    summary: List[Dict[str, Any]] = []
    manifests: List[Optional[Dict[str, Any]]] = [manifest]

    for path in paths:
        run = _run_name(path)
        prediction_records = read_jsonl(path)
        predictions = _index_predictions(prediction_records)
        config, engine = _describe_run(predictions)
        metrics = _evaluate(test_records, predictions, args.gold_field, args.sarcasm_as_negative)
        if metrics["count"] == 0:
            raise SystemExit(
                f"error: {run}: no gold labels available for --gold-field {args.gold_field}. "
                "Review the data first or use --gold-field provisional."
            )
        if args.strict_coverage and metrics["missing_predictions"]:
            raise SystemExit(
                f"error: {run}: {metrics['missing_predictions']} test records have no prediction"
            )
        extra = set(predictions) - expected_ids
        metrics["extra_prediction_ids"] = len(extra)
        metrics["extra_ids"] = sorted(extra)[:20]

        write_json(os.path.join(args.out_dir, f"metrics_{run}.json"), metrics)
        _write_confusion_csv(
            metrics["confusion"],
            os.path.join(args.out_dir, f"confusion_{run}.csv"),
        )
        _write_per_class_csv(
            metrics["per_class"],
            os.path.join(args.out_dir, f"per_class_{run}.csv"),
        )
        _write_category_csv(
            metrics["by_category"],
            os.path.join(args.out_dir, f"by_category_{run}.csv"),
        )
        joined = 0
        if not args.skip_joined:
            joined = _write_joined_csv(
                test_records,
                predictions,
                os.path.join(args.out_dir, f"judged_{run}.csv"),
                args.gold_field,
            )
            _write_joined_jsonl(
                test_records,
                predictions,
                os.path.join(args.out_dir, f"judged_{run}.jsonl"),
                args.gold_field,
            )

        confusion_matrix_svg(
            metrics["confusion"],
            LABEL_ORDER,
            f"Confusion matrix — {run}",
            os.path.join(args.reports_dir, f"confusion_{run}.svg"),
        )
        bar_chart_svg(
            [(label, metrics["per_class"][label]["f1"]) for label in LABEL_ORDER],
            f"Per-class F1 — {run}",
            os.path.join(args.reports_dir, f"f1_{run}.svg"),
            y_max=1.0,
        )
        distribution_svg(
            metrics["gold_counts"],
            metrics["predicted_counts"],
            LABEL_ORDER,
            os.path.join(args.reports_dir, f"distribution_{run}.svg"),
        )

        summary.append({
            "run": run,
            "config": config,
            "engine": engine,
            "file": path,
            "joined_rows": joined,
            "metrics": metrics,
        })
        print(
            f"{run}: n={metrics['count']} acc={metrics['accuracy']:.3f} "
            f"macroF1={metrics['macro_f1']:.3f} "
            f"neg→pos={metrics['errors']['negative_as_positive']} "
            f"pos→neg={metrics['errors']['positive_miss']}"
        )

    # Cross-run comparison charts.
    runs = [item["run"] for item in summary]
    grouped_bar_chart_svg(
        runs,
        [
            ("accuracy", [item["metrics"]["accuracy"] for item in summary], "#4c6ef5"),
            ("macro F1", [item["metrics"]["macro_f1"] for item in summary], "#2f9e6e"),
            ("positive F1", [item["metrics"]["binary_positive"]["f1"] for item in summary], "#e0a458"),
        ],
        "Run comparison",
        os.path.join(args.reports_dir, "comparison.svg"),
    )

    per_label_series = [
        (
            label,
            [item["metrics"]["per_class"][label]["f1"] for item in summary],
            LABEL_COLORS.get(label, "#8d99ae"),
        )
        for label in LABEL_ORDER
    ]
    grouped_bar_chart_svg(
        runs,
        per_label_series,
        "Per-class F1 by run",
        os.path.join(args.reports_dir, "per_class_comparison.svg"),
    )

    best = max(summary, key=lambda item: (item["metrics"]["macro_f1"], item["metrics"]["accuracy"]))
    result = {
        "generated_at": utc_now(),
        "gold_field": args.gold_field,
        "sarcasm_as_negative": args.sarcasm_as_negative,
        "test": args.test,
        "manifest": manifest,
        "best_run_by_macro_f1": best["run"],
        "runs": summary,
    }
    write_json(os.path.join(args.out_dir, "summary.json"), result)
    report = _markdown_report(summary, manifests, args.gold_field)
    with open(os.path.join(args.reports_dir, "summary.md"), "w", encoding="utf-8") as handle:
        handle.write(report)

    print(f"\nbest run by macro F1: {best['run']}")
    print(f"wrote {args.out_dir}/summary.json and {args.reports_dir}/summary.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
