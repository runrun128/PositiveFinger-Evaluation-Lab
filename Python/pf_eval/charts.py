"""Dependency-free SVG chart helpers.

matplotlib is not installed in the lab environment, and the charts only need to
be readable and diffable, so the analyzer emits small SVG files directly.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

FONT = "'Hiragino Sans', 'Noto Sans JP', 'Helvetica Neue', Arial, sans-serif"

LABEL_COLORS = {
    "positive": "#2f9e6e",
    "negative": "#d1495b",
    "neutral": "#8d99ae",
    "ambiguous": "#e0a458",
}

INK = "#1f2933"
MUTED = "#6b7280"
GRID = "#d9dee5"


def _escape(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _svg(width: int, height: int, body: List[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}">\n'
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


def _text(x: float, y: float, value: str, size: int = 13, fill: str = INK,
          anchor: str = "start", weight: str = "normal") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" font-weight="{weight}">{_escape(value)}</text>'
    )


def confusion_matrix_svg(
    matrix: Dict[str, Dict[str, int]],
    labels: Sequence[str],
    title: str,
    path: str,
) -> None:
    cell = 92
    left = 132
    top = 96
    width = left + cell * len(labels) + 40
    height = top + cell * len(labels) + 80
    body: List[str] = [_text(left, 40, title, 18, INK, "start", "bold")]
    body.append(_text(left, 62, "行 = 正解ラベル / 列 = 予測ラベル", 12, MUTED))

    maximum = max((matrix[g].get(p, 0) for g in labels for p in labels), default=0) or 1

    for column, predicted in enumerate(labels):
        body.append(_text(left + column * cell + cell / 2, top - 14, predicted, 12, MUTED, "middle"))
    for row, gold in enumerate(labels):
        y = top + row * cell
        body.append(_text(left - 14, y + cell / 2 + 5, gold, 12, MUTED, "end"))
        for column, predicted in enumerate(labels):
            x = left + column * cell
            value = matrix[gold].get(predicted, 0)
            intensity = value / maximum
            fill = "#eef2f6" if value == 0 else f"rgba(47, 158, 110, {0.18 + 0.72 * intensity:.3f})"
            if gold == predicted:
                fill = "#ffffff" if value == 0 else f"rgba(47, 158, 110, {0.30 + 0.65 * intensity:.3f})"
            stroke = "#2f9e6e" if gold == predicted else GRID
            body.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{fill}" '
                f'stroke="{stroke}" stroke-width="1"/>'
            )
            body.append(_text(x + cell / 2, y + cell / 2 + 7, str(value), 20, INK, "middle", "bold"))

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(_svg(width, height, body))


def bar_chart_svg(
    series: Sequence[Tuple[str, float]],
    title: str,
    path: str,
    y_max: Optional[float] = None,
    value_format: str = "{:.3f}",
    color: str = "#2f9e6e",
) -> None:
    width = max(560, 120 + len(series) * 92)
    height = 380
    left = 70
    top = 64
    plot_height = 250
    maximum = y_max or max([value for _, value in series] + [0.001])
    body: List[str] = [_text(left, 34, title, 17, INK, "start", "bold")]

    for tick in range(0, 5):
        value = maximum * tick / 4
        y = top + plot_height - plot_height * tick / 4
        body.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width - 30}" y2="{y:.1f}" stroke="{GRID}"/>')
        body.append(_text(left - 10, y + 4, f"{value:.2f}", 11, MUTED, "end"))

    slot = (width - left - 30) / max(1, len(series))
    bar_width = slot * 0.56
    for index, (label, value) in enumerate(series):
        x = left + slot * index + (slot - bar_width) / 2
        bar_height = 0 if maximum == 0 else plot_height * (value / maximum)
        y = top + plot_height - bar_height
        fill = LABEL_COLORS.get(label, color)
        body.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" height="{bar_height:.1f}" '
            f'rx="4" fill="{fill}"/>'
        )
        body.append(_text(x + bar_width / 2, y - 8, value_format.format(value), 12, INK, "middle", "bold"))
        body.append(_text(x + bar_width / 2, top + plot_height + 22, label, 12, MUTED, "middle"))

    body.append(f'<line x1="{left}" y1="{top + plot_height}" x2="{width - 30}" y2="{top + plot_height}" stroke="{MUTED}"/>')
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(_svg(width, height, body))


def grouped_bar_chart_svg(
    categories: Sequence[str],
    series: Sequence[Tuple[str, Sequence[float], str]],
    title: str,
    path: str,
    value_format: str = "{:.3f}",
) -> None:
    width = max(640, 140 + len(categories) * 120)
    height = 400
    left = 80
    top = 72
    plot_height = 250
    maximum = 1.0
    body: List[str] = [_text(left, 34, title, 17, INK, "start", "bold")]

    for tick in range(0, 5):
        value = maximum * tick / 4
        y = top + plot_height - plot_height * tick / 4
        body.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width - 30}" y2="{y:.1f}" stroke="{GRID}"/>')
        body.append(_text(left - 10, y + 4, f"{value:.2f}", 11, MUTED, "end"))

    slot = (width - left - 30) / max(1, len(categories))
    bar_width = slot * 0.72 / max(1, len(series))
    for group_index, category in enumerate(categories):
        base_x = left + slot * group_index + slot * 0.14
        for series_index, (name, values, color) in enumerate(series):
            value = values[group_index]
            bar_height = plot_height * max(0.0, min(1.0, value))
            y = top + plot_height - bar_height
            x = base_x + bar_width * series_index
            body.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width - 2:.1f}" '
                f'height="{bar_height:.1f}" rx="3" fill="{color}"/>'
            )
            body.append(_text(x + (bar_width - 2) / 2, y - 6, value_format.format(value), 10, INK, "middle"))
        body.append(_text(base_x + bar_width * len(series) / 2, top + plot_height + 22, category, 11, MUTED, "middle"))

    for index, (name, _, color) in enumerate(series):
        legend_x = left + index * 140
        legend_y = height - 34
        body.append(f'<rect x="{legend_x}" y="{legend_y - 11}" width="14" height="14" rx="3" fill="{color}"/>')
        body.append(_text(legend_x + 20, legend_y + 1, name, 12, INK))

    body.append(f'<line x1="{left}" y1="{top + plot_height}" x2="{width - 30}" y2="{top + plot_height}" stroke="{MUTED}"/>')
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(_svg(width, height, body))


def distribution_svg(
    gold: Dict[str, int],
    predicted: Dict[str, int],
    labels: Sequence[str],
    path: str,
) -> None:
    categories = list(labels)
    total_gold = sum(gold.values()) or 1
    total_pred = sum(predicted.values()) or 1
    series = [
        ("正解ラベル", [gold.get(label, 0) / total_gold for label in labels], "#4c6ef5"),
        ("予測ラベル", [predicted.get(label, 0) / total_pred for label in labels], "#2f9e6e"),
    ]
    grouped_bar_chart_svg(
        categories,
        series,
        "ラベル分布（正解 vs 予測）",
        path,
        value_format="{:.2f}",
    )
