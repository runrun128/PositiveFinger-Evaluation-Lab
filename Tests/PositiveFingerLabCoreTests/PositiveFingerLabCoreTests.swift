import Foundation
import PositiveFingerJudge
import XCTest
@testable import PositiveFingerLabCore

final class PositiveFingerLabCoreTests: XCTestCase {
    func testSentenceSplittingTrimsWhitespaceAndDropsEmptyLines() {
        let input = " \t 最初の文。 \r\n\r\n\t\r\n二 文目。\n  三文目。\r最後。\r\n"
        XCTAssertEqual(LabInput.sentences(in: input), ["最初の文。", "二 文目。", "三文目。", "最後。"])
        XCTAssertEqual(LabInput.sentences(in: " \r\n\t\n"), [])
    }

    func testSummaryCountsCompletedPredictionsAndAverages() throws {
        var summary = LabSummary()
        XCTAssertEqual(summary.count, 0)
        XCTAssertEqual(summary.proportion(for: .positive), 0)
        XCTAssertNil(summary.averageScore)
        XCTAssertNil(summary.averageLatencyMilliseconds)

        summary.append(try prediction(label: .positive, score: 3, latency: 2))
        summary.append(try prediction(label: .negative, score: -2, latency: 4))
        summary.append(try prediction(label: .ambiguous, score: -1, latency: 6, sarcasm: true))
        summary.append(try prediction(label: .positive, score: 2, latency: 8, fallback: "maxCharacters(200)"))

        XCTAssertEqual(summary.count, 4)
        XCTAssertEqual(summary.count(for: .positive), 2)
        XCTAssertEqual(summary.count(for: .negative), 1)
        XCTAssertEqual(summary.count(for: .neutral), 0)
        XCTAssertEqual(summary.count(for: .ambiguous), 1)
        XCTAssertEqual(summary.proportion(for: .positive), 0.5)
        XCTAssertEqual(summary.proportion(for: .ambiguous), 0.25)
        XCTAssertEqual(summary.sarcasmCount, 1)
        XCTAssertEqual(summary.fallbackCount, 1)
        XCTAssertEqual(summary.averageScore, 0.5)
        XCTAssertEqual(summary.averageLatencyMilliseconds, 5)
    }

    func testCSVEscapesCommasQuotesAndNewlines() throws {
        let row = try prediction(text: "文, \"引用\"\r\n次の行")
        let csv = LabExport.csv([row])
        XCTAssertEqual(
            csv,
            "id,text,predicted_label,raw_label,score,is_positive,is_sarcasm,detected_words,reasons,engine,latency_ms\r\n"
            + "1,\"文, \"\"引用\"\"\r\n次の行\",positive,生ラベル,3,true,false,語A|語B,\"理由,補足\",engine,2.5\r\n"
        )
    }

    func testJSONUsesTheCSVSchemaAndPreservesArrays() throws {
        let json = try LabExport.json([prediction(text: "文", sarcasm: true)])
        let rows = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(json.utf8)) as? [[String: Any]])
        XCTAssertEqual(rows.count, 1)
        let row = try XCTUnwrap(rows.first)
        XCTAssertEqual(Set(row.keys), [
            "id", "text", "predicted_label", "raw_label", "score", "is_positive", "is_sarcasm",
            "detected_words", "reasons", "engine", "latency_ms",
        ])
        XCTAssertEqual(row["detected_words"] as? [String], ["語A", "語B"])
        XCTAssertEqual(row["reasons"] as? [String], ["理由,補足"])
        XCTAssertEqual(row["is_sarcasm"] as? Bool, true)
        XCTAssertEqual(row["latency_ms"] as? Double, 2.5)
    }

    private func prediction(
        text: String = "文",
        label: ResearchLabel = .positive,
        score: Int = 3,
        latency: Double = 2.5,
        sarcasm: Bool = false,
        fallback: String? = nil
    ) throws -> ResearchPrediction {
        var fixture: [String: Any] = [
            "id": "1", "text": text, "config": "v2", "predictedLabel": label.rawValue,
            "rawLabel": "生ラベル", "isPositive": label == .positive, "score": score,
            "detectedWords": ["語A", "語B"], "positiveWords": [], "hits": [],
            "reasons": ["理由,補足"], "isSarcasm": sarcasm, "v2Ran": fallback == nil,
            "engine": "engine", "latencyMilliseconds": latency,
            "options": [
                "contrastWeight": 2, "sarcasmMode": "flag", "threshold": 0.7,
                "contrastRule": true, "maxCharacters": 200,
            ],
        ]
        fixture["fallbackReason"] = fallback
        return try JSONDecoder().decode(
            ResearchPrediction.self,
            from: JSONSerialization.data(withJSONObject: fixture)
        )
    }
}
