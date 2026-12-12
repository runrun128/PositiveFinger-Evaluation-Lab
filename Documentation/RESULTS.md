# 実行結果

## 実行環境

- macOS arm64
- Swift 5.10 / Xcode 15.3
- Python 3.9.6（numpy 2.0.2 のみ）
- 実行日: 2026-12-12
- テストセット: `Dataset/test/test_1000.jsonl` v2, SHA-256 `c1ace09c50d09f33…`
- 人間レビュー: **0 / 1,000**

> この結果は **仮ラベル（テンプレート構築）** に対するものです。
> 人間の正解ラベルに対する精度ではありません。数値の絶対値ではなく、
> 構成間の相対比較と失敗パターンの観察として読んでください。

## 再現コマンド

```bash
Scripts/sync-engine.sh ../PositiveFinger check
Scripts/run-experiment.sh --regenerate --count 1000
```

## 全体結果

| 構成 | Accuracy | Macro F1 | Weighted F1 | positive F1 | negative→positive | positive→negative | negative→neutral |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `app-compare` | 0.339 | 0.218 | 0.218 | 0.395 | 27 | 0 | 223 |
| `legacy` | 0.339 | 0.218 | 0.218 | 0.395 | 27 | 0 | 223 |
| `simple-dictionary` | 0.417 | 0.277 | 0.277 | 0.535 | 85 | 0 | 165 |
| `app-v2` | 0.548 | 0.495 | 0.495 | 0.569 | 68 | 25 | 58 |
| `v2` | 0.548 | 0.495 | 0.495 | 0.569 | 68 | 25 | 58 |
| `engine-default` | 0.548 | 0.495 | 0.495 | 0.569 | 68 | 25 | 58 |
| `engine-no-sarcasm` | 0.550 | 0.497 | 0.497 | 0.569 | 73 | 25 | 58 |
| `engine-no-contrast` | **0.556** | **0.510** | **0.510** | **0.572** | 68 | 25 | 58 |

- `app-compare` と `legacy` は完全一致。実アプリの既定は legacy 判定であるため。
- `app-v2` / `v2` / `engine-default` も完全一致。このデータに 200 文字超の文がないため、フォールバックが発動しない。
- `engine-no-contrast` が最も高いが、差は Accuracy +0.008、Macro F1 +0.015。逆接の重み付けがこのデータではわずかに不利。

## クラス別（`engine-default`）

| クラス | Precision | Recall | F1 | 支持数 |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.508 | 0.648 | 0.569 | 250 |
| negative | 0.740 | 0.432 | 0.545 | 250 |
| neutral | 0.515 | 1.000 | 0.680 | 250 |
| ambiguous | 0.560 | 0.112 | 0.187 | 250 |

混同行列（行 = 正解、列 = 予測）:

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| positive | 162 | 25 | 57 | 6 |
| negative | 68 | 108 | 58 | 16 |
| neutral | 0 | 0 | 250 | 0 |
| ambiguous | 89 | 13 | 120 | 28 |

`neutral` の Recall が 1.000 なのは、エンジンが感情語を見つけられない文をすべて neutral に落とすためです。
一方で Precision は 0.515 で、positive / ambiguous の取りこぼしが neutral に流れ込んでいます。

## カテゴリ別 Accuracy（`engine-default`）

| カテゴリ | n | Accuracy | 主な失敗 |
| --- | ---: | ---: | --- |
| neutral | 190 | 1.000 | なし |
| slang | 50 | 0.860 | 未知のスラングは neutral |
| daily_conversation | 120 | 0.817 | 弱い感情語の取りこぼし |
| positive_expression | 140 | 0.807 | 一部が neutral |
| negative_expression | 90 | 0.678 | negative → neutral が 23 |
| contrast | 50 | 0.280 | 逆接後の極性を拾えない |
| complex_emotion | 125 | 0.224 | 混在を positive に寄せる |
| sarcasm | 50 | 0.020 | 皮肉フラグが 5 件のみ |
| negation | 60 | 0.000 | 否定が反転しない |
| context_dependent | 125 | 0.000 | 文脈判断ができない |

## 失敗パターン

### 1. 否定が反転しない

```
今日は余裕とは言えない。            gold=negative  pred=neutral
元気とは思わない。                  gold=negative  pred=positive
そんなに苦しいわけじゃない。        gold=positive  pred=negative
```

`negation` カテゴリ 60 件で Accuracy 0.000。
原因は 2 つあります。

1. NLTagger が `嬉しく` / `ない` のように分割し、辞書の `嬉しい` と一致しない。
   `builtinTokens` には形容詞の活用処理がありますが、NLTagger がトークンを返す場合は使われません。
2. 感情語の後ろを走査する際、スキップできるのは 1 文字のひらがなだけです。
   `じゃ` / `わけ` / `とは` / `思わ` のように 2 文字以上が挟まると探索が止まり、
   後続の `ない` を見つけられません。

例:

```
嬉しくない。                  → 嬉しく + ない。辞書の「嬉しい」に一致しない
別に不安じゃない。            → 不安 + じゃ（2 文字）で打ち切り、ない に届かない
元気とは思わない。            → 元気 + と + は + 思わ で打ち切り
```

### 2. 皮肉マーカーが限定的

皮肉カテゴリ 50 件のうち、皮肉フラグが立ったのは 5 件だけでした。
`PositiveJudgeEngine` のマーカーは `皮肉` と `棒読み` の 2 語、または
「ネガティブな出来事に似ている」類似判定、逆接ルールだけです。
`嫌味` / `無表情` / `冷たい声` / `ため息まじり` などは検知されません。

### 3. 文脈依存は原理的に苦手

`context_dependent` は 125 件すべて `ambiguous` です。
エンジンは文脈や話者関係を見ないため、`「大丈夫」って言われた` のような文は neutral になります。
これは実装の不具合というより、単文・辞書ベースの限界です。

### 4. legacy はネガティブを出力しない

`PositiveEngine` は 22 語のポジティブ辞書しか持たず、negative ラベルを返しません。
そのため negative の Recall は 0、neutral への誤判定が 223 件です。
実アプリの既定が legacy である点は、報酬判定の保守性としては妥当ですが、
ネガティブ検知という観点では完全版に劣ります。

## 感度分析: 皮肉を negative と数える

`Results/sensitivity_as_negative/` に、`is_sarcasm=true` を `negative` として
再集計した結果があります。

| 構成 | Accuracy | Macro F1 |
| --- | ---: | ---: |
| `engine-default` | 0.553 | 0.500 |
| `engine-no-contrast` | 0.560 | 0.514 |

皮肉フラグが 7 件しか立たないため、主分析からの差は小さいです。
皮肉検知の改善余地が大きいことを示しています。

## 出力物

- `Results/summary.json` — 全構成の指標
- `Results/metrics_<run>.json` — 構成ごとの詳細
- `Results/confusion_<run>.csv` — 混同行列
- `Results/per_class_<run>.csv` — クラス別 P/R/F1
- `Results/by_category_<run>.csv` — カテゴリ別 Accuracy と誤判定
- `Results/judged_<run>.csv` — 文・正解・予測・スコア・検出語・理由・皮肉・レイテンシ
- `Reports/summary.md` — 自動生成レポート
- `Reports/confusion_<run>.svg` — 混同行列
- `Reports/f1_<run>.svg` — クラス別 F1
- `Reports/distribution_<run>.svg` — ラベル分布
- `Reports/comparison.svg` — 構成比較
- `Reports/per_class_comparison.svg` — 全構成のクラス別 F1

## 未実施・注意

- **人間レビューは未実施**。数値は仮ラベルに対するもので、正解精度ではない。
- **AI 生成は未実行**。API キー未設定のためオフライン生成を使用。
- 200 文字超の文は含まれず、アプリのフォールバックは実データでは未検証（Swift テストのみ）。
- 1,000 件は 10 カテゴリ・4 ラベル均等の設計であり、実利用の分布とは異なる。
- ラベル体系 `ambiguous` は研究用。アプリの報酬判定とは直接対応しない。
