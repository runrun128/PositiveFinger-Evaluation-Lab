# 実験方法

## 1. エンジンの取り込み

`Scripts/sync-engine.sh` が `PositiveFinger` 本体から次の 4 ファイルを **そのまま** コピーします。

| ファイル | 役割 |
| --- | --- |
| `PositiveJudgeEngine.swift` | NLTagger + 内蔵辞書 + 否定・逆接・皮肉・類似イベント |
| `PositiveJudgeLexicon.swift` | positive / negative / slang / negators / contrast / verbForms / seedEvents |
| `PositiveJudgeAdapter.swift` | アプリの legacy / compare / v2 切替 |
| `PositiveEngine.swift` | legacy の単純辞書判定（比較用） |

コピー元のコミットと各ファイルの SHA-256 は `Documentation/EngineProvenance.json` に記録されます。
`Scripts/sync-engine.sh ../PositiveFinger check` は、取り込み後に 1 バイトでも変更されていれば失敗します。
Swift テスト `testVendoredEngineMatchesProvenance` も同じ検証を行います。

研究用の `ResearchFacade.swift` は判定ロジックを持たず、以下だけを行います。

- 入力を各エンジンへ渡す
- 出力ラベルを 4 分類へ写像する
- スコア・検出語・理由・皮肉フラグ・レイテンシを記録する

`PositiveJudgeAdapter` が参照する `PositiveActivityStore.appGroupID` だけは、
アプリの App Group に触れないよう `jp.positivefinger.evaluation-lab` を返すシムで置き換えています。
これは比較カウンタ用の保存先であり、判定結果には影響しません。

## 2. 4 分類への写像

エンジンは 7 種類の生ラベルを返します。研究用の写像は明示的です。

| 生ラベル | 研究ラベル | 理由 |
| --- | --- | --- |
| `ポジティブ` | `positive` | スコア > 0 |
| `ネガティブ` | `negative` | スコア < 0 |
| `ネガティブ(皮肉の可能性)` | `negative` | 皮肉モード `negative` のとき |
| `中立` | `neutral` | 感情語はあるが合計 0 |
| `判定不能(感情語なし)` | `neutral` | 極性が見つからない |
| `混在(ポジ・ネガ両方あり)` | `ambiguous` | エンジン自身が極性を決めない |
| `皮肉の可能性あり` | `ambiguous` | エンジン自身が極性を決めない |

`ambiguous` は研究上の便宜的なクラスであり、アプリの報酬判定は `isPositive`
（`label == ポジティブ && !isSarcasm && score > 0 && 正の hit がある`）で行われます。

> `app` 構成ではアダプタの戻り値にスコアが含まれないため、`score` は 0 として記録されます。
> スコアと hit の詳細が必要な場合は `v2` または `engine-default` の結果を使ってください。

`Results/sensitivity_as_negative/` には、皮肉フラグを `negative` と数えた場合の感度分析があります。
主分析では `ambiguous` のまま扱います。

## 3. データの生成と凍結

1. `pf_eval.generate` が 10 カテゴリ・4 ラベル・250 件ずつの計画で 1,000 件を生成します。
2. `pf_eval.freeze` が `Dataset/test/` にコピーし、SHA-256 と分布を `manifest.json` に記録します。
3. 以降の分析は manifest のハッシュを検証し、不一致なら停止します。
4. 判定は凍結後に実行します。同じ実行内でテストセットを調整することはできません。

### 生成バックエンド

- `--provider ai`: OpenAI 互換 `/chat/completions` を使用。API キーは環境変数のみ。
- `--provider offline`: 決定的テンプレート。API キー不要。
- `--provider auto`: キーがあれば AI、なければ offline。

AI 生成時のラベルは「モデルに要求したラベル」であり、人間の正解ではありません。
`provisional_label_source` に `ai` / `construction` を記録します。

## 4. 人間レビュー

`provisional_label` と `human_label` は別フィールドです。

- レビュー前: `review_status = "unreviewed"`, `human_label = null`
- レビュー後: `review_status = "reviewed"`, `human_label = positive|negative|neutral|ambiguous`

`gold_label` の解決順は `human_label` → `provisional_label` です。
`label_source` は `human` または `construction` / `ai` を返すため、
「人間確認済みの行だけ」を抽出できます。

分析の `--gold-field human` は人間ラベルがない行を除外します。
`--gold-field provisional` は人間ラベルを無視して仮ラベルだけを使います。

## 5. 評価指標

- **Accuracy**: 4 分類の一致率
- **Precision / Recall / F1**: クラスごと（one-vs-rest）
- **Macro F1**: 4 クラスの F1 の単純平均
- **Weighted F1**: 支持度で重み付けした F1
- **Binary positive**: positive 対 それ以外の P/R/F1
- **混同行列**: 行 = 正解、列 = 予測

### 誤判定の定義

| 名前 | 正解 → 予測 | 意味 |
| --- | --- | --- |
| `positive_miss` | positive → negative | 喜びの取りこぼし |
| `negative_as_positive` | negative → positive | ネガティブをポジティブと誤判定（最も危険） |
| `negative_miss` | negative → neutral | 不満の取りこぼし |
| `false_alarm` | neutral → negative | 中立をネガティブと誤判定 |

これらは混同行列から直接計算され、レポートに必ず明記されます。

## 6. 比較構成

`Scripts/run-experiment.sh` は次の 8 構成を同じ凍結データに対して実行します。

| 構成 | 目的 |
| --- | --- |
| `app-compare` | 実アプリ既定の挙動 |
| `app-v2` | アダプタ経由の完全版 |
| `v2` | 完全版 + 200 文字ガード |
| `engine-default` | 完全版そのもの |
| `engine-no-sarcasm` | 皮肉検知の寄与 |
| `engine-no-contrast` | 逆接重み・ルールの寄与 |
| `legacy` | 旧判定 |
| `simple-dictionary` | 否定・逆接・皮肉を一切使わない下限ベースライン |

## 7. 再現性

- 生成は seed 固定（既定 `20261212`）。
- テストセットはハッシュで固定。
- 判定はオフライン（ネットワークなし）。
- グラフは依存なしの SVG なので、環境差でレンダリングが変わりません。

## 8. プライバシー

- 実ユーザーの入力、個人情報、端末データは使用しません。
- 生成文は架空の出来事のみです。
- 外部送信は AI 生成を明示的に選んだ場合だけです。
- API キーはコードやデータに保存せず、環境変数から読みます。
