import XCTest
import PositiveFingerJudge

final class RustBridgeTests: XCTestCase {
    func testRustPredictions() throws {
        guard let mode = ResearchConfig(rawValue: "rust-context") else {
            throw XCTSkip("Run Scripts/build-rust-lab.sh for the native Rust integration")
        }
        let result = ResearchJudge.predict(id: "1", text: "疲れたけど楽しかった", config: mode)
        XCTAssertTrue(result.isPositive)
        XCTAssertEqual(result.hits.map(\.weight), [1, 2])
        XCTAssertEqual(result.score, 1)
        let quote = ResearchJudge.predict(id: "2", text: "遅刻して「最高ですね」", config: mode)
        XCTAssertTrue(quote.isSarcasm)
        XCTAssertFalse(quote.isPositive)
        XCTAssertEqual(quote.predictedLabel, .ambiguous)
        let negated = ResearchJudge.predict(id: "3", text: "嬉しくない", config: mode)
        XCTAssertEqual(negated.hits.first?.negations, 1)
        XCTAssertEqual(negated.predictedLabel, .negative)
    }
}
