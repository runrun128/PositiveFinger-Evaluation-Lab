# reviewed

人間が確認・修正したデータを置くディレクトリです。

- `REVIEW_SHEET.csv`: **空のレビュー用ワークシート**。`human_label` は未記入
- `reviewed_1000.jsonl`: レビュー完了後にここへ出力する想定（現在は未作成）

`REVIEW_SHEET.csv` は作業ファイルであり、人間確認済みデータではありません。
`human_label` を記入して `pf_eval.review import` で取り込んだものだけが
`review_status=reviewed` になります。

手順は [../Documentation/DATASET.md](../Documentation/DATASET.md) を参照してください。
