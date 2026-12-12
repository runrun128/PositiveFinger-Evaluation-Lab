# データセット

## ディレクトリの分離

| ディレクトリ | 内容 | 人間確認 |
| --- | --- | --- |
| `Dataset/generated/` | 生成直後のデータ | 未確認 |
| `Dataset/reviewed/` | 人間が確認・修正したデータ | 確認済み |
| `Dataset/test/` | 評価用に凍結したコピー + manifest | 生成時のまま |

`Dataset/reviewed/REVIEW_SHEET.csv` は **空のレビュー用ワークシート** です。
記入前は `human_label` が空で、人間確認済みデータではありません。

## 現在のデータ

- `Dataset/generated/generated_1000.jsonl`: 1,000 件
- `Dataset/test/test_1000.jsonl`: 同一内容の凍結コピー
- `Dataset/test/manifest.json`: SHA-256 `c1ace09c50d09f33…`, version `2`
- 重複: 0
- ラベル: positive 250 / negative 250 / neutral 250 / ambiguous 250
- 文長: 5〜88 文字（平均 34.8）、short 447 / medium 360 / long 193
- 人間レビュー: **0 / 1,000**

> version 1 は全文が 40 文字以下で、長さの変動が不足していました。
> 要件を満たすため、**精度を見る前** に生成器を修正し version 2 として再凍結しています。
> version 1 の結果は最終成果物には含めていません。

## カテゴリとラベル計画

| カテゴリ | 内容 | positive | negative | neutral | ambiguous |
| --- | --- | ---: | ---: | ---: | ---: |
| `positive_expression` | ポジティブ表現 | 140 | | | |
| `negative_expression` | ネガティブ表現 | | 90 | | |
| `negation` | 否定表現 | 30 | 30 | | |
| `contrast` | 逆接表現 | 25 | 25 | | |
| `sarcasm` | 皮肉・嫌味 | | 50 | | |
| `slang` | 若者言葉・ネットスラング | 25 | 25 | | |
| `daily_conversation` | 日常会話 | 30 | 30 | 60 | |
| `complex_emotion` | 複雑な感情 | | | | 125 |
| `context_dependent` | 文脈依存 | | | | 125 |
| `neutral` | 中立 | | | 190 | |
| **合計** | | **250** | **250** | **250** | **250** |

### ラベルの意味

- `positive`: 話者にとって肯定的な出来事・感情
- `negative`: 否定的な出来事・感情
- `neutral`: 事実の報告。感情語を含まない
- `ambiguous`: 肯定・否定が混在する、または文脈なしでは決められない

`ambiguous` は「判定不能」ではなく「人間でも一意に決めにくい」という意味です。
エンジンが `混在` や `皮肉の可能性あり` を返した場合も `ambiguous` に写像します。

## オフライン生成の仕組み

`Python/pf_eval/offline.py` は、カテゴリごとの語彙・イベント・感情語・皮肉マーカーを組み合わせて文を作ります。

- seed 固定で再現可能
- 正規化後の完全一致で重複排除
- 文長を short / medium / long に拡張（前置き・振り返り・感情の言語化）
- ラベルは構築時に決まるため `provisional_label_source = "construction"`

### 既知の限界

- テンプレート由来のため、AI 生成より表現の多様性が低い
- `tone` は生成時の割り当てであり、文面から検証したものではない（`polite` でも普通体のことがある）
- 丁寧体と普通体の混在が限定的
- 皮肉は「マーカー語を含む文」に偏る
- 長文でも最大 88 文字で、200 文字超のアプリ・フォールバックは試せない
- ラベルは構築時の意図であり、人間の直感と一致しない場合がある

## AI 生成

```bash
export OPENAI_API_KEY=...
PYTHONPATH=Python python3 -m pf_eval generate \
  --provider ai --count 1000 \
  --model gpt-4o-mini \
  --out Dataset/generated/generated_ai_1000.jsonl
```

- OpenAI 互換 API（`--base-url` で変更可）
- バッチ単位で生成し、重複を排除
- 失敗時は指数バックオフ
- `--resume` で中断再開
- `--dry-run` でプロンプトだけ確認

AI のラベルはモデルへの要求ラベルであり、正解ではありません。
生成後は必ず `review` で人間確認してください。

## レビュー手順

1. CSV を書き出す

   ```bash
   PYTHONPATH=Python python3 -m pf_eval review export \
     --input Dataset/generated/generated_1000.jsonl \
     --output Dataset/reviewed/REVIEW_SHEET.csv \
     --only-pending
   ```

2. `human_label` に `positive` / `negative` / `neutral` / `ambiguous` を記入
3. `review_status` を `reviewed` にする（空でも `human_label` があれば自動で reviewed）
4. 取り込む

   ```bash
   PYTHONPATH=Python python3 -m pf_eval review import \
     --input Dataset/generated/generated_1000.jsonl \
     --csv Dataset/reviewed/REVIEW_SHEET.csv \
     --output Dataset/reviewed/reviewed_1000.jsonl
   ```

対話形式でも確認できます。

```bash
PYTHONPATH=Python python3 -m pf_eval review interactive \
  --input Dataset/generated/generated_1000.jsonl \
  --output Dataset/reviewed/reviewed_1000.jsonl
```

## 凍結

レビュー済みデータを評価に使う場合は、評価前に凍結します。

```bash
PYTHONPATH=Python python3 -m pf_eval freeze \
  --input Dataset/reviewed/reviewed_1000.jsonl \
  --output Dataset/test/test_1000_reviewed.jsonl \
  --manifest Dataset/test/manifest_reviewed.json \
  --name reviewed-1000 --version 1
```

凍結後にファイルが変わると、分析は SHA-256 不一致で停止します。
再凍結すると新しい version になります。
