# 日本語評価極性辞書の出典

著作者は **東北大学 乾・岡崎研究室（Inui-Okazaki Laboratory, Tohoku University）** です。[公式配布ページ](https://www.cl.ecei.tohoku.ac.jp/Open_Resources-Japanese_Sentiment_Polarity_Dictionary.html) に掲載されている ver.1.0 の名詞編・用言編を使用しています。

- 用言編 `wago.121808.pn`。小林のぞみ・乾健太郎・松本裕治・立石健二・福島俊一（2005）「意見抽出のための評価表現の収集」『自然言語処理』12(3), 203–222。
- 名詞編 `pn.csv.m3.120408.trim`。東山昌彦・乾健太郎・松本裕治（2008）「述語の選択選好性に着目した名詞評価極性の獲得」『言語処理学会第14回年次大会論文集』584–587。

公式ページでは、クレジットを記載すれば商用でも利用できると案内されています。

## PositiveFinger での取り込み

名詞編の `p` と `n`、用言編のポジとネガを、それぞれ +1 と −1 に変換します。名詞編の中立・保留等は除外します。表記を Unicode NFKC に正規化し、語の区切り空白を取り除きます。同じ表記で極性が相反する語は除外します。本体の既存語彙と独自追加の32語は優先します。判定には既存の形態素解析エンジンを使います。

公式配布ファイルを同じディレクトリに置いて次を実行すると、検証済みハッシュの原本からTSVを再生成できます。

```sh
python3 Scripts/import-tohoku-dictionary.py <原本ディレクトリ> Sources/PositiveFingerJudge/Resources/pf_tohoku_judge_dictionary.tsv
```

本体側には同じTSVを `PositiveFinger/Resources/positive_judge_dictionary.tsv` として配置します。研究所では `v2-tohoku` で測定できます。元の `v2` で記録した研究結果との比較では、使った辞書を明記してください。
