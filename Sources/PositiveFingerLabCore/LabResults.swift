import Foundation
import PositiveFingerJudge

public enum LabInput {
    public static func sentences(in input: String) -> [String] {
        input.split(whereSeparator: \.isNewline)
            .map { $0.trimmingCharacters(in: .whitespaces) }
            .filter { !$0.isEmpty }
    }
}

public struct LabSummary {
    public private(set) var count = 0
    public private(set) var sarcasmCount = 0
    public private(set) var fallbackCount = 0
    private var labelCounts: [ResearchLabel: Int] = [:]
    private var scoreTotal = 0.0
    private var latencyTotal = 0.0

    public init() {}

    public mutating func append(_ prediction: ResearchPrediction) {
        count += 1
        labelCounts[prediction.predictedLabel, default: 0] += 1
        scoreTotal += Double(prediction.score)
        latencyTotal += prediction.latencyMilliseconds
        if prediction.isSarcasm { sarcasmCount += 1 }
        if prediction.fallbackReason != nil { fallbackCount += 1 }
    }

    public func count(for label: ResearchLabel) -> Int {
        labelCounts[label, default: 0]
    }

    public func proportion(for label: ResearchLabel) -> Double {
        count == 0 ? 0 : Double(self.count(for: label)) / Double(count)
    }

    public var averageScore: Double? {
        count == 0 ? nil : scoreTotal / Double(count)
    }

    public var averageLatencyMilliseconds: Double? {
        count == 0 ? nil : latencyTotal / Double(count)
    }
}

public enum LabExport {
    private struct Row: Encodable {
        let id: String
        let text: String
        let predictedLabel: ResearchLabel
        let rawLabel: String
        let score: Int
        let isPositive: Bool
        let isSarcasm: Bool
        let detectedWords: [String]
        let reasons: [String]
        let engine: String
        let latencyMs: Double

        init(_ prediction: ResearchPrediction) {
            id = prediction.id
            text = prediction.text
            predictedLabel = prediction.predictedLabel
            rawLabel = prediction.rawLabel
            score = prediction.score
            isPositive = prediction.isPositive
            isSarcasm = prediction.isSarcasm
            detectedWords = prediction.detectedWords
            reasons = prediction.reasons
            engine = prediction.engine
            latencyMs = prediction.latencyMilliseconds
        }

        var csvFields: [String] {
            [
                id, text, predictedLabel.rawValue, rawLabel, String(score),
                String(isPositive), String(isSarcasm), detectedWords.joined(separator: "|"),
                reasons.joined(separator: "|"), engine, String(latencyMs),
            ]
        }
    }

    public static func csv(_ predictions: [ResearchPrediction]) -> String {
        let header = "id,text,predicted_label,raw_label,score,is_positive,is_sarcasm,detected_words,reasons,engine,latency_ms"
        let rows = predictions.map { prediction in
            Row(prediction).csvFields.map(escapeCSV).joined(separator: ",")
        }
        return ([header] + rows).joined(separator: "\r\n") + "\r\n"
    }

    public static func json(_ predictions: [ResearchPrediction]) throws -> String {
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        return String(decoding: try encoder.encode(predictions.map(Row.init)), as: UTF8.self) + "\n"
    }

    private static func escapeCSV(_ value: String) -> String {
        guard value.contains(where: { $0 == "," || $0 == "\"" || $0.isNewline }) else {
            return value
        }
        return "\"" + value.replacingOccurrences(of: "\"", with: "\"\"") + "\""
    }
}
