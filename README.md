# PositiveFinger Evaluation Lab

PositiveFinger の日本語感情判定エンジンを、**本体を一切変更せずに** 大規模に評価するための研究用リポジトリです。

- 判定ロジックは `PositiveFinger` 本体の Swift ソースを **verbatim** で取り込み、そのまま呼び出します。
- 1,000 件の日本語文を生成し、4 分類（positive / negative / neutral / ambiguous）で評価します。
- 正解ラベルは **AI 生成時の仮ラベル** と **人間確認済みラベル** を分離して管理します。
- 精度・Precision / Recall / F1・混同行列・クラス別精度・誤判定数・グラフを出力します。

> **重要:** 現在コミットされている 1,000 件は **オフライン・テンプレート生成** で、人間レビューは **0 件** です。
> 数値は「仮ラベルに対するエンジンの挙動」であり、人間の正解に対する精度ではありません。
> 詳細は [Documentation/RESULTS.md](Documentation/RESULTS.md) を参照してください。

## 構成

```
PositiveFinger-Evaluation-Lab/
├── Sources/
│   ├── PositiveFingerJudge/
│   │   ├── Engine/                  # 本体から verbatim コピー（編集禁止）
│   │   ├── ResearchFacade.swift     # 研究用の薄い橋渡し（判定ロジックなし）
│   │   └── Support/AppGroupShim.swift
│   └── pf-evaluate/                 # JSONL → JSONL/CSV の CLI
├── Tests/
│   ├── PositiveFingerJudgeTests/    # Swift: エンジン来歴・判定・ラベル写像
│   └── python/                      # Python: 指標・凍結・レビュー
├── Python/pf_eval/
│   ├── generate.py                  # AI / オフライン生成
│   ├── offline.py                   # 決定的テンプレート生成器
│   ├── review.py                    # CSV export/import・対話レビュー
│   ├── freeze.py                    # テストセット凍結 + SHA-256
│   ├── audit.py                     # 重複・分布監査
│   ├── analyze.py                   # 指標・混同行列・グラフ
│   └── charts.py                    # 依存なし SVG グラフ
├── Dataset/
│   ├── generated/                   # 生成データ（未レビュー）
│   ├── reviewed/                    # 人間確認済みデータ + レビューシート
│   └── test/                        # 凍結済みテストセット + manifest
├── Results/                         # 指標 JSON / CSV
├── Reports/                         # Markdown レポート / SVG グラフ
├── Documentation/                   # 方法論・データ・結果・来歴
└── Scripts/
    ├── sync-engine.sh               # エンジン同期 + 改変検出
    └── run-experiment.sh            # 生成→凍結→判定→分析
```

## クイックスタート

### macOS アプリ

配布版が公開されたら、[GitHub Releases](https://github.com/runrun128/PositiveFinger-Evaluation-Lab/releases) の「Assets」から `PositiveFinger-Research-Lab-<バージョン>-macOS-Universal.zip` をダウンロードしてください。ZIPを展開し、`PositiveFinger Research Lab.app` を「アプリケーション」フォルダに移して開きます。macOS 13以降のApple Silicon MacとIntel Macに対応します。

ソースから起動する場合は、リポジトリ直下で `swift run pf-lab` を実行してください。起動後は「サンプルを入れる」→「テスト」で6文を試せます。

判定モードの「v2（東北大辞書）」で、本体に同梱する東北大学の日本語評価極性辞書と独自の追加語彙を使えます。「v2（追加辞書）」は独自の追加語彙だけを使い、既定の `v2` は従来の実験を再現できます。出典と変換方法は [東北大辞書の資料](Documentation/TohokuDictionary.md) を参照してください。

#### Rust版と比較する

隣に `PositiveFinger-engine` を配置し、Rust 2024 editionとlet chainsに対応するツールチェーンを使います。別の場所にある場合は環境変数 `PF_ENGINE_DIR` に指定します。

```bash
bash Scripts/build-rust-lab.sh 1.3.0
```

RustとSwiftのテスト後、実行したMacのCPU向けに静的リンクしたアプリのZIPを生成します。末尾のバージョンを省くとビルドとテストまで実行します。起動は `.build/release/pf-lab`、CLIは `.build/release/pf-evaluate --config rust-context --input 入力.jsonl` です。通常の `swift run pf-lab` はSwift専用の構成です。

同じ入力で「v2（東北大辞書）」と「Rust（文脈・試作）」を選び、それぞれの結果を保存して比較します。Rust版は小規模な独自語彙、直後の否定、逆接後の重み、引用の除外を使います。詳細設定は逆接重みだけが有効です。皮肉の疑いを曖昧に保留するため、肯定の取りこぼしと誤加点の両方を確認してください。

#### 配布担当者向け

macOS上で `bash Scripts/package-lab.sh 1.2.0` を実行すると、`.build/pf-lab-distribution/` に動作確認用のアプリを入れたZIPが作成されます。配布用は `PF_LAB_SIGN_IDENTITY` にキーチェーン内の **Developer ID Application** の署名IDを指定してビルドします。

署名後のZIPを [Appleの公証サービス](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) に提出します。承認されたらZIPを展開し、`xcrun stapler staple` で `.app` に公証チケットを添付します。チケット付きの `.app` を `ditto -c -k --keepParent` で再圧縮し、そのZIPを同じバージョンのGitHub Releaseへ添付してください。

### CLIと実験

```bash
# 1. エンジンが本体と同一か確認
Scripts/sync-engine.sh ../PositiveFinger check

# 2. 全工程（生成 → 凍結 → 8 構成で判定 → 分析）
Scripts/run-experiment.sh --regenerate --count 1000

# 3. 個別実行
swift build
.build/debug/pf-evaluate \
  --input Dataset/test/test_1000.jsonl \
  --output Results/predictions/v2.jsonl \
  --config v2

PYTHONPATH=Python python3 -m pf_eval analyze \
  --test Dataset/test/test_1000.jsonl \
  --manifest Dataset/test/manifest.json \
  --results-dir Results/predictions \
  --out-dir Results --reports-dir Reports
```

### 人間レビュー

```bash
# 未レビュー行だけ CSV に書き出す
PYTHONPATH=Python python3 -m pf_eval review export \
  --input Dataset/generated/generated_1000.jsonl \
  --output Dataset/reviewed/REVIEW_SHEET.csv \
  --only-pending

# human_label と review_status を記入して取り込む
PYTHONPATH=Python python3 -m pf_eval review import \
  --input Dataset/generated/generated_1000.jsonl \
  --csv Dataset/reviewed/REVIEW_SHEET.csv \
  --output Dataset/reviewed/reviewed_1000.jsonl

# 人間ラベルを正解として評価
PYTHONPATH=Python python3 -m pf_eval analyze \
  --gold-field auto \
  --test Dataset/test/test_1000.jsonl \
  --manifest Dataset/test/manifest.json
```

`human_label` が入っている行は自動的に `label_source=human` として扱われ、仮ラベルより優先されます。

## 判定構成

| 名前 | 内容 |
| --- | --- |
| `app(compare)` | 実アプリの既定。legacy が実判定、v2 は比較記録のみ |
| `app(v2)` | アダプタ経由で完全版エンジンを使用 |
| `v2` | `PositiveJudgeEngine` + 200 文字フォールバック |
| `engine-default` | フォールバックなしの完全版 |
| `engine-no-sarcasm` | 皮肉検知を無効化 |
| `engine-no-contrast` | 逆接の重み付け・ルールを無効化 |
| `legacy` | `PositiveEngine`（22 語の単純辞書） |
| `simple-dictionary` | 研究用ベースライン（否定・逆接・皮肉なし） |

`simple-dictionary` だけは研究側で実装した下限ベースラインで、アプリのエンジンではありません。
辞書は本体の `PositiveJudgeLexicon.positive` をそのまま使い、部分一致だけを行います。
否定・逆接・皮肉を一切扱わないため、「辞書一致だけでどこまで行けるか」の比較用です。

## 現在の結果（仮ラベル 1,000 件）

| 構成 | Accuracy | Macro F1 | negative→positive | positive→negative |
| --- | ---: | ---: | ---: | ---: |
| app(compare) / legacy | 0.339 | 0.218 | 27 | 0 |
| app(v2) / v2 / engine-default | 0.548 | 0.495 | 68 | 25 |
| engine-no-contrast | **0.556** | **0.510** | 68 | 25 |
| engine-no-sarcasm | 0.550 | 0.497 | 73 | 25 |
| simple-dictionary | 0.417 | 0.277 | 85 | 0 |

主な観察:

- legacy はネガティブを一度も出力できない（`negative` の Recall = 0）。
- 完全版は否定・逆接・皮肉の一部を扱えるが、否定文（`negation`）と文脈依存（`context_dependent`）は Accuracy 0.00。
- 皮肉カテゴリは 50 件中 5 件しか皮肉フラグが立たない（マーカー語が `皮肉` / `棒読み` に限定されているため）。
- 中立（190 件）は 100% 正しく neutral。

## 整合性ルール

1. `Sources/PositiveFingerJudge/Engine/` は編集禁止。`sync-engine.sh check` で SHA-256 を検証します。
2. テストセットは評価前に凍結し、`Dataset/test/manifest.json` の SHA-256 と一致しなければ分析を中断します。
3. AI / テンプレートのラベルは `provisional_label`、人間ラベルは `human_label`。混在させません。
4. 実ユーザー入力・個人情報は使いません。外部送信は AI 生成時のみです。

## テスト

```bash
swift test
PYTHONPATH=Python python3 -m unittest discover -s Tests/python -v
```

## 環境

- macOS arm64 / Swift 5.10 / Xcode 15.3
- Python 3.9.6（numpy のみ。pandas / matplotlib は不要）
- 外部 API キーなしでもオフライン生成で完走します。

## 未完了・制約

- **人間レビュー 0 件**。`Dataset/reviewed/` のワークフローは実装済みですが、実際の確認作業は未実施です。
- **AI 生成は未実行**（`OPENAI_API_KEY` 等が未設定）。現在のデータはテンプレート生成です。
- 文長は最大 88 文字で、アプリの 200 文字フォールバックはこのデータでは発動しません（ユニットテストでのみ検証）。
- エンジンの再配布ライセンスは未確認です。[Documentation/LICENSING.md](Documentation/LICENSING.md) を参照してください。
- iOS 実機・Keyboard Extension の確認は Xcode 26 環境が必要で、このリポジトリの対象外です。

## ドキュメント

- [Documentation/METHODOLOGY.md](Documentation/METHODOLOGY.md) — 実験方法・ラベル写像・指標定義
- [Documentation/DATASET.md](Documentation/DATASET.md) — データ生成・カテゴリ・レビュー手順
- [Documentation/RESULTS.md](Documentation/RESULTS.md) — 実行結果と考察
- [Documentation/LICENSING.md](Documentation/LICENSING.md) — エンジン来歴とライセンス
- [Reports/summary.md](Reports/summary.md) — 自動生成レポート
