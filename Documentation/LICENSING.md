# エンジンの来歴とライセンス

## 来歴

`Sources/PositiveFingerJudge/Engine/` の 4 ファイルは、`PositiveFinger` 本体から
`Scripts/sync-engine.sh` で **verbatim** コピーしたものです。

- 取得元: `runrun128/PositiveFinger`
- 取得コミット: `8c2726994a9bf8d1211eee6212872ec74a11dc76`
- 取得日時: `2026-12-12T06:10:04Z`
- 各ファイルの SHA-256: `Documentation/EngineProvenance.json`

| ファイル | SHA-256（先頭 16 桁） |
| --- | --- |
| `PositiveJudgeEngine.swift` | `d43b47ce37439412` |
| `PositiveJudgeLexicon.swift` | `cde3b9c1f50729e0` |
| `PositiveJudgeAdapter.swift` | `5ec09bdd7a970747` |
| `PositiveEngine.swift` | `8066792fbe95149b` |

## 改変の禁止

- `Sources/PositiveFingerJudge/Engine/` は編集しないでください。
- 変更が必要な場合は本体側を変更し、`Scripts/sync-engine.sh` で再同期してください。
- `Scripts/sync-engine.sh ../PositiveFinger check` と Swift テストが改変を検出します。

## ライセンス

**未確認です。**

`PositiveFinger` 本体のリポジトリには、この研究リポジトリへエンジンを再配布するための
明示的なライセンス表示がまだ確認できていません。`NOTICE.txt` も空でした。

そのため、現時点では以下を守ってください。

- このリポジトリを **公開リポジトリとして配布しない**。
- エンジン部分だけを抽出して第三者に配布しない。
- 公開が必要な場合は、本体の権利者に確認し、`LICENSE` / `NOTICE` を整備する。
- 東北大学評価極性辞書などの外部辞書を同梱する場合も、別途ライセンス確認が必要。

判定ロジックの研究・検証目的でローカルに利用する範囲に留めてください。
