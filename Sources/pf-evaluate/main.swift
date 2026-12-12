import Foundation
import PositiveFingerJudge

// MARK: - CLI

private struct Arguments {
    var input: String?
    var output: String?
    var config: ResearchConfig = .v2
    var appMode: AppMode = .compare
    var format: OutputFormat = .jsonl
    var options = ResearchOptions.default
    var strict = false
    var pretty = false
    var showHelp = false
}

private enum OutputFormat: String {
    case jsonl
    case csv
}

private enum CLIError: Error, CustomStringConvertible {
    case message(String)

    var description: String {
        switch self {
        case .message(let text): return text
        }
    }
}

private func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data(("error: " + message + "\n").utf8))
    exit(2)
}

private func parseArguments(_ raw: [String]) -> Arguments {
    var args = Arguments()
    var index = 0

    func nextValue(_ name: String) -> String {
        index += 1
        guard index < raw.count else { fail("\(name) requires a value") }
        return raw[index]
    }

    while index < raw.count {
        let item = raw[index]
        switch item {
        case "-h", "--help":
            args.showHelp = true
        case "--input", "-i":
            args.input = nextValue(item)
        case "--output", "-o":
            args.output = nextValue(item)
        case "--config", "-c":
            let value = nextValue(item)
            guard let config = ResearchConfig(rawValue: value) else {
                fail("unknown --config '\(value)'. Use: \(ResearchConfig.allCases.map(\.rawValue).joined(separator: ", "))")
            }
            args.config = config
        case "--mode", "-m":
            let value = nextValue(item)
            guard let mode = AppMode(rawValue: value) else {
                fail("unknown --mode '\(value)'. Use: legacy, compare, v2")
            }
            args.appMode = mode
        case "--format", "-f":
            let value = nextValue(item)
            guard let format = OutputFormat(rawValue: value) else {
                fail("unknown --format '\(value)'. Use: jsonl, csv")
            }
            args.format = format
        case "--sarcasm-mode":
            args.options.sarcasmMode = nextValue(item)
        case "--contrast-weight":
            let value = nextValue(item)
            guard let number = Int(value) else { fail("--contrast-weight must be an integer") }
            args.options.contrastWeight = number
        case "--threshold":
            let value = nextValue(item)
            guard let number = Double(value) else { fail("--threshold must be a number") }
            args.options.threshold = number
        case "--max-characters":
            let value = nextValue(item)
            guard let number = Int(value) else { fail("--max-characters must be an integer") }
            args.options.maxCharacters = number
        case "--no-contrast-rule":
            args.options.contrastRule = false
        case "--strict":
            args.strict = true
        case "--pretty":
            args.pretty = true
        default:
            fail("unknown argument '\(item)'. Try --help.")
        }
        index += 1
    }
    return args
}

private let helpText = """
pf-evaluate — run the unmodified PositiveFinger judge over JSONL/JSON text.

Usage:
  pf-evaluate --input <file> [--output <file>] [--config <name>] [options]

Required:
  --input, -i <path>          JSONL (one object per line) or a JSON array.
                              Each object needs `id` and `text`.

Options:
  --output, -o <path>         Write results to a file (default: stdout).
  --config, -c <name>         app | legacy | v2 | engine-default |
                              engine-no-sarcasm | engine-no-contrast |
                              simple-dictionary              (default: v2)
  --mode, -m <name>           Adapter mode for --config app:
                              legacy | compare | v2           (default: compare)
  --format, -f <name>         jsonl | csv                    (default: jsonl)
  --sarcasm-mode <name>       flag | negative | off          (default: flag)
  --contrast-weight <int>     Contrast clause weight         (default: 2)
  --threshold <double>        Event-similarity threshold     (default: 0.7)
  --max-characters <int>      v2 adapter latency guard       (default: 200)
  --no-contrast-rule          Disable the contrast "rule" (reasons only)
  --strict                    Fail on the first malformed record.
  --pretty                    Pretty-print JSON output.
  -h, --help                  Show this help.

Engine provenance:
  The engine sources are vendored verbatim from
  runrun128/PositiveFinger at the commit recorded in
  Documentation/EngineProvenance.json. Do not edit files under
  Sources/PositiveFingerJudge/Engine/.
"""

// MARK: - Input

private struct InputRecord {
    let id: String
    let text: String
}

private struct DecodeStats {
    var records: [InputRecord] = []
    var skipped = 0
}

private func decodeRecords(from data: Data, strict: Bool) throws -> DecodeStats {
    let trimmed = String(data: data, encoding: .utf8)?
        .trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
    guard !trimmed.isEmpty else { throw CLIError.message("input is empty") }

    if trimmed.hasPrefix("[") {
        let json = try JSONSerialization.jsonObject(with: data)
        guard let array = json as? [Any] else {
            throw CLIError.message("top-level JSON must be an array")
        }
        var stats = DecodeStats()
        for (offset, element) in array.enumerated() {
            if let record = decodeRecord(element, fallbackID: "row-\(offset + 1)") {
                stats.records.append(record)
            } else {
                stats.skipped += 1
                if strict { throw CLIError.message("malformed record at index \(offset)") }
            }
        }
        return stats
    }

    var stats = DecodeStats()
    let lines = trimmed.split(whereSeparator: \.isNewline)
    for (offset, line) in lines.enumerated() {
        let lineText = String(line).trimmingCharacters(in: .whitespaces)
        if lineText.isEmpty { continue }
        guard let lineData = lineText.data(using: .utf8),
              let object = try? JSONSerialization.jsonObject(with: lineData),
              let record = decodeRecord(object, fallbackID: "line-\(offset + 1)") else {
            stats.skipped += 1
            if strict { throw CLIError.message("malformed JSONL at line \(offset + 1)") }
            continue
        }
        stats.records.append(record)
    }
    return stats
}

private func decodeRecord(_ object: Any, fallbackID: String) -> InputRecord? {
    guard let dictionary = object as? [String: Any],
          let text = dictionary["text"] as? String,
          !text.isEmpty else {
        return nil
    }
    let id: String
    if let value = dictionary["id"] as? String {
        id = value
    } else if let value = dictionary["id"] as? NSNumber {
        id = value.stringValue
    } else {
        id = fallbackID
    }
    return InputRecord(id: id, text: text)
}

// MARK: - Output

private let csvHeader = [
    "id", "text", "config", "predicted_label", "raw_label", "is_positive",
    "score", "detected_words", "positive_words", "reasons", "is_sarcasm", "app_mode",
    "v2_ran", "fallback_reason", "engine", "latency_ms",
    "sarcasm_mode", "contrast_weight", "contrast_rule", "threshold", "max_characters"
]

private func csvEscape(_ value: String) -> String {
    "\"" + value.replacingOccurrences(of: "\"", with: "\"\"") + "\""
}

private func csvRow(_ prediction: ResearchPrediction) -> String {
    let fields: [String] = [
        csvEscape(prediction.id),
        csvEscape(prediction.text),
        csvEscape(prediction.config.rawValue),
        csvEscape(prediction.predictedLabel.rawValue),
        csvEscape(prediction.rawLabel),
        prediction.isPositive ? "true" : "false",
        String(prediction.score),
        csvEscape(prediction.detectedWords.joined(separator: "|")),
        csvEscape(prediction.positiveWords.joined(separator: "|")),
        csvEscape(prediction.reasons.joined(separator: "|")),
        prediction.isSarcasm ? "true" : "false",
        csvEscape(prediction.appMode?.rawValue ?? ""),
        prediction.v2Ran ? "true" : "false",
        csvEscape(prediction.fallbackReason ?? ""),
        csvEscape(prediction.engine),
        String(format: "%.4f", prediction.latencyMilliseconds),
        csvEscape(prediction.options.sarcasmMode),
        String(prediction.options.contrastWeight),
        prediction.options.contrastRule ? "true" : "false",
        String(prediction.options.threshold),
        String(prediction.options.maxCharacters)
    ]
    return fields.joined(separator: ",")
}

private func encodeJSONL(_ predictions: [ResearchPrediction], pretty: Bool) throws -> Data {
    let encoder = JSONEncoder()
    encoder.keyEncodingStrategy = .convertToSnakeCase
    var formatting: JSONEncoder.OutputFormatting = [.sortedKeys, .withoutEscapingSlashes]
    if pretty { formatting.insert(.prettyPrinted) }
    encoder.outputFormatting = formatting

    if pretty {
        return try encoder.encode(predictions)
    }

    var data = Data()
    for prediction in predictions {
        data.append(try encoder.encode(prediction))
        data.append(Data("\n".utf8))
    }
    return data
}

// MARK: - Main

private func run() throws {
    let args = parseArguments(Array(CommandLine.arguments.dropFirst()))
    if args.showHelp {
        print(helpText)
        return
    }
    guard let inputPath = args.input else {
        fail("--input is required. Try --help.")
    }
    guard FileManager.default.fileExists(atPath: inputPath) else {
        throw CLIError.message("input file not found: \(inputPath)")
    }

    let data = try Data(contentsOf: URL(fileURLWithPath: inputPath))
    let decoded = try decodeRecords(from: data, strict: args.strict)
    if decoded.records.isEmpty {
        throw CLIError.message("no valid records found in \(inputPath)")
    }

    let started = DispatchTime.now().uptimeNanoseconds
    let predictions = decoded.records.map {
        ResearchJudge.predict(
            id: $0.id,
            text: $0.text,
            config: args.config,
            appMode: args.appMode,
            options: args.options
        )
    }
    let elapsed = Double(DispatchTime.now().uptimeNanoseconds &- started) / 1_000_000

    let output: Data
    switch args.format {
    case .jsonl:
        output = try encodeJSONL(predictions, pretty: args.pretty)
    case .csv:
        var text = csvHeader.joined(separator: ",") + "\n"
        for prediction in predictions {
            text += csvRow(prediction) + "\n"
        }
        output = Data(text.utf8)
    }

    if let outputPath = args.output, outputPath != "-" {
        let url = URL(fileURLWithPath: outputPath)
        try FileManager.default.createDirectory(
            at: url.deletingLastPathComponent(),
            withIntermediateDirectories: true
        )
        try output.write(to: url, options: .atomic)
    } else {
        FileHandle.standardOutput.write(output)
    }

    let distribution = Dictionary(grouping: predictions, by: \.predictedLabel)
        .mapValues(\.count)
        .sorted { $0.key.rawValue < $1.key.rawValue }
        .map { "\($0.key.rawValue)=\($0.value)" }
        .joined(separator: " ")
    FileHandle.standardError.write(Data("""
    pf-evaluate: \(predictions.count) judged, \(decoded.skipped) skipped, \
    config=\(args.config.rawValue)\(args.config == .app ? "(\(args.appMode.rawValue))" : ""), \
    \(String(format: "%.1f", elapsed)) ms total
    predicted: \(distribution)

    """.utf8))
}

do {
    try run()
} catch {
    FileHandle.standardError.write(Data("error: \(error)\n".utf8))
    exit(1)
}
