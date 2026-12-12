import CryptoKit
import Foundation
import XCTest
@testable import PositiveFingerJudge

final class PositiveFingerJudgeTests: XCTestCase {
    func testVendoredEngineMatchesProvenance() throws {
        let root = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent() // PositiveFingerJudgeTests
            .deletingLastPathComponent() // Tests
            .deletingLastPathComponent() // repository root
        let manifestURL = root.appendingPathComponent("Documentation/EngineProvenance.json")
        let data = try Data(contentsOf: manifestURL)
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        let files = try XCTUnwrap(json["files"] as? [[String: Any]])
        XCTAssertEqual(files.count, 4)

        for file in files {
            let name = try XCTUnwrap(file["file"] as? String)
            let relativePath = try XCTUnwrap(file["vendored_path"] as? String)
            let expected = try XCTUnwrap(file["vendored_sha256"] as? String)
            let vendored = try Data(contentsOf: root.appendingPathComponent(relativePath))
            let actual = SHA256.hash(data: vendored).map { String(format: "%02x", $0) }.joined()
            XCTAssertEqual(actual, expected, "\(name) was edited after sync-engine.sh")
        }
    }

    func testPositiveDictionaryFormIsDetected() {
        let result = ResearchJudge.predict(id: "p", text: "今日はありがとう。とても嬉しい。", config: .v2)
        XCTAssertEqual(result.predictedLabel, .positive)
        XCTAssertTrue(result.isPositive)
        XCTAssertTrue(result.detectedWords.contains("ありがとう"))
        XCTAssertTrue(result.detectedWords.contains("嬉しい"))
    }

    func testNegativeDictionaryFormIsDetected() {
        let result = ResearchJudge.predict(id: "n", text: "財布を落として、本当に悲しい。", config: .v2)
        XCTAssertEqual(result.predictedLabel, .negative)
        XCTAssertFalse(result.isPositive)
        XCTAssertTrue(result.hits.contains { $0.base == "悲しい" && $0.polarity < 0 })
        XCTAssertTrue(result.detectedWords.contains("悲しい"))
        XCTAssertTrue(result.positiveWords.isEmpty)
    }

    func testSarcasmMarkerIsFlagged() {
        let result = ResearchJudge.predict(
            id: "s",
            text: "「最高だね」と言われた。皮肉にしか聞こえなかった。",
            config: .v2
        )
        XCTAssertTrue(result.isSarcasm)
        XCTAssertEqual(result.rawLabel, "皮肉の可能性あり")
        XCTAssertEqual(result.predictedLabel, .ambiguous)
        XCTAssertFalse(result.isPositive)
    }

    func testLegacyEngineOnlyMatchesItsOwnPositiveList() {
        let text = "完璧な一日だった。"
        let legacy = ResearchJudge.predict(id: "l", text: text, config: .legacy)
        let v2 = ResearchJudge.predict(id: "v", text: text, config: .v2)
        XCTAssertFalse(legacy.isPositive, "legacy list does not contain 完璧")
        XCTAssertTrue(v2.isPositive, "the v2 lexicon does contain 完璧")
    }

    func testCompareModeReturnsTheLegacyDecision() {
        let text = "完璧な一日だった。"
        let compare = ResearchJudge.predict(id: "c", text: text, config: .app, appMode: .compare)
        let v2 = ResearchJudge.predict(id: "v", text: text, config: .app, appMode: .v2)
        XCTAssertFalse(compare.isPositive)
        XCTAssertTrue(v2.isPositive)
        XCTAssertTrue(compare.engine.contains("compare"))
        XCTAssertTrue(v2.engine.contains("v2"))
    }

    func testLongTextFallsBackToLegacyInTheAppPath() {
        let text = String(repeating: "あ", count: 201)
        let result = ResearchJudge.predict(id: "long", text: text, config: .v2)
        XCTAssertFalse(result.v2Ran)
        XCTAssertEqual(result.fallbackReason, "maxCharacters(200)")
        XCTAssertEqual(result.engine, "PositiveEngine(legacy-fallback)")
    }

    func testSimpleDictionaryBaselineDoesNotHandleNegation() {
        let result = ResearchJudge.predict(id: "b", text: "嬉しいとは思わない。", config: .simpleDictionary)
        XCTAssertEqual(result.predictedLabel, .positive)
        XCTAssertTrue(result.isPositive)
        XCTAssertFalse(result.rawLabel.isEmpty)
    }

    func testLabelMappingIsExplicit() {
        XCTAssertEqual(ResearchJudge.map(raw: "ポジティブ"), .positive)
        XCTAssertEqual(ResearchJudge.map(raw: "ネガティブ"), .negative)
        XCTAssertEqual(ResearchJudge.map(raw: "ネガティブ(皮肉の可能性)"), .negative)
        XCTAssertEqual(ResearchJudge.map(raw: "中立"), .neutral)
        XCTAssertEqual(ResearchJudge.map(raw: "判定不能(感情語なし)"), .neutral)
        XCTAssertEqual(ResearchJudge.map(raw: "混在(ポジ・ネガ両方あり)"), .ambiguous)
        XCTAssertEqual(ResearchJudge.map(raw: "皮肉の可能性あり"), .ambiguous)
    }

    func testPredictionIsEncodableWithSnakeCaseKeys() throws {
        let prediction = ResearchJudge.predict(id: "json", text: "ありがとう。", config: .v2)
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        let data = try encoder.encode(prediction)
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        XCTAssertEqual(object["predicted_label"] as? String, "positive")
        XCTAssertNotNil(object["is_sarcasm"])
        XCTAssertNotNil(object["detected_words"])
    }
}
