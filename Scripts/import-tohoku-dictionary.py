#!/usr/bin/env python3
"""Convert the two official Tohoku polarity lists to PositiveFinger's TSV."""

import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from unicodedata import normalize


ROOT = Path(__file__).resolve().parents[1]
RESOURCES = ROOT / "Sources/PositiveFingerJudge/Resources"
NOUN_FILE = "pn.csv.m3.120408.trim"
VERB_FILE = "wago.121808.pn"
NOUN_TAGS = {"p": 1, "n": -1}
VERB_TAGS = {"ポジ（経験）": 1, "ポジ（評価）": 1, "ネガ（経験）": -1, "ネガ（評価）": -1}
EXPECTED_SHA256 = {
    NOUN_FILE: "94f545a49028c8a07929c0ac35afa56fbfce9e8a277ce70233c6340845439ae3",
    VERB_FILE: "968b8f758e79531a70b26600e943f11e9fc2962c5c30174b2bc96a342c1bb8b4",
}
SOURCE = "https://www.cl.ecei.tohoku.ac.jp/Open_Resources-Japanese_Sentiment_Polarity_Dictionary.html"


def verified_lines(directory: Path, filename: str) -> list[str]:
    source = (directory / filename).read_bytes()
    if sha256(source).hexdigest() != EXPECTED_SHA256[filename]:
        raise ValueError(f"{filename}: SHA-256 differs from the recorded official file")
    return source.decode("utf-8").splitlines()


def normalized_word(word: str) -> str:
    return "".join(normalize("NFKC", word.strip().removeprefix('"').removesuffix('"')).split())


def project_words() -> dict[str, int]:
    words = {}
    source = RESOURCES / "pf_extended_judge_dictionary.tsv"
    for line in source.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            word, polarity = line.split("\t")
            words[word] = int(polarity)
    return words


def builtin_words() -> set[str]:
    # Read the two literal word lists from the pinned copy; they take precedence
    # over the imported dictionary to preserve their established meanings.
    source = (ROOT / "Sources/PositiveFingerJudge/Engine/PositiveJudgeLexicon.swift").read_text(encoding="utf-8")
    words = set()
    for name in ("positive", "negative"):
        marker = f'static let {name} = Set("'
        if source.count(marker) != 1:
            raise ValueError(f"Could not locate the built-in {name} list")
        words.update(source.split(marker, 1)[1].split('"', 1)[0].split())
    return words


def convert(directory: Path) -> tuple[dict[str, int], int]:
    candidates: dict[str, set[int]] = defaultdict(set)
    for line in verified_lines(directory, NOUN_FILE):
        word, label, _ = line.split("\t")
        if label in NOUN_TAGS:
            candidates[normalized_word(word)].add(NOUN_TAGS[label])
    for line in verified_lines(directory, VERB_FILE):
        label, word = line.split("\t")
        candidates[normalized_word(word)].add(VERB_TAGS[label])

    project = project_words()
    protected = builtin_words() | project.keys()
    imported = {
        word: next(iter(polarities))
        for word, polarities in candidates.items()
        if word and word not in protected and len(polarities) == 1
    }
    return imported | project, len(imported)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path, help="directory containing the two original downloads")
    parser.add_argument("output", type=Path, help="output UTF-8 TSV")
    args = parser.parse_args()

    words, imported_count = convert(args.source_dir)
    header = (
        "# 日本語評価極性辞書 ver.1.0（名詞編・用言編）を PositiveFinger 用に変換\n"
        "# 著作者: 東北大学 乾・岡崎研究室 / Inui-Okazaki Laboratory, Tohoku University\n"
        f"# 出典・利用条件: {SOURCE}\n"
        "# 用言編: 小林ほか (2005) 自然言語処理 12(3), pp.203-222.\n"
        "# 名詞編: 東山ほか (2008) 言語処理学会第14回年次大会論文集, pp.584-587.\n"
        f"# PositiveFingerへの追加: 東北大学 {imported_count} 語、独自語彙 {len(words) - imported_count} 語\n"
    )
    rows = "".join(f"{word}\t{words[word]}\n" for word in sorted(words))
    args.output.write_text(header + rows, encoding="utf-8")
    print(f"Imported {imported_count} Tohoku entries; {len(words)} entries in the supplementary TSV")


if __name__ == "__main__":
    main()
