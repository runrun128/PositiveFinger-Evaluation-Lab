import Foundation
#if PF_RUST
import CRustJudge
#endif

// MARK: - Public research vocabulary

public enum ResearchLabel: String, Codable, CaseIterable {
    case positive
    case negative
    case neutral
    case ambiguous
}

public enum ResearchConfig: String, Codable, CaseIterable {
    /// The real app pipeline through `PositiveJudgeAdapter` (default mode: compare).
    case app
    /// Legacy substring engine only (`PositiveEngine`).
    case legacy
    /// The morphological judge with the app's 200-character fallback guard.
    case v2
    #if PF_RUST
    case rust = "rust-context"
    #endif
    /// v2 with the additional sentiment dictionary shipped with PositiveFinger.
    case v2Extended = "v2-extended"
    /// v2 with the Tohoku University and PositiveFinger supplementary dictionaries.
    case v2Tohoku = "v2-tohoku"
    /// The morphological judge without the app latency guard (research view).
    case engineDefault = "engine-default"
    /// Morphological judge with sarcasm detection disabled.
    case engineNoSarcasm = "engine-no-sarcasm"
    /// Morphological judge with contrast weighting/rule disabled.
    case engineNoContrast = "engine-no-contrast"
    /// Research baseline: exact positive-lexicon substring matching, no negation.
    case simpleDictionary = "simple-dictionary"
}

public enum AppMode: String, Codable, CaseIterable {
    case legacy
    case compare
    case v2
}

public struct ResearchOptions: Codable {
    public var contrastWeight: Int
    public var sarcasmMode: String
    public var threshold: Double
    public var contrastRule: Bool
    public var maxCharacters: Int

    public init(
        contrastWeight: Int = 2,
        sarcasmMode: String = "flag",
        threshold: Double = 0.7,
        contrastRule: Bool = true,
        maxCharacters: Int = 200
    ) {
        self.contrastWeight = contrastWeight
        self.sarcasmMode = sarcasmMode
        self.threshold = threshold
        self.contrastRule = contrastRule
        self.maxCharacters = maxCharacters
    }

    public static let `default` = ResearchOptions()
}

public struct DetectedHit: Codable, Equatable {
    public let surface: String
    public let base: String
    public let polarity: Int
    public let negations: Int
    public let weight: Int

    public init(surface: String, base: String, polarity: Int, negations: Int, weight: Int) {
        self.surface = surface
        self.base = base
        self.polarity = polarity
        self.negations = negations
        self.weight = weight
    }
}

public struct ResearchPrediction: Codable {
    public let id: String
    public let text: String
    public let config: ResearchConfig
    public let predictedLabel: ResearchLabel
    public let rawLabel: String
    public let isPositive: Bool
    public let score: Int
    public let detectedWords: [String]
    public let positiveWords: [String]
    public let hits: [DetectedHit]
    public let reasons: [String]
    public let isSarcasm: Bool
    public let appMode: AppMode?
    public let v2Ran: Bool
    public let fallbackReason: String?
    public let engine: String
    public let options: ResearchOptions
    public let latencyMilliseconds: Double
}

// MARK: - Facade

/// Thin, logic-free bridge between the research CLI and the unmodified
/// PositiveFinger engines. All judgment work is delegated to the vendored
/// `PositiveJudgeEngine`, `PositiveEngine`, `PositiveJudgeAdapter`, and
/// `PositiveJudgeLexicon` sources.
public enum ResearchJudge {
    private static let extendedJudge = judgeWithDictionary(named: "pf_extended_judge_dictionary")
    private static let tohokuJudge = judgeWithDictionary(named: "pf_tohoku_judge_dictionary")

    private enum DictionaryEdition {
        case builtIn
        case extended
        case tohoku
    }

    private static func judgeWithDictionary(named filename: String) -> PositiveJudgeEngine {
        let url = Bundle.main.url(forResource: filename, withExtension: "tsv")
            ?? Bundle.module.url(forResource: filename, withExtension: "tsv")
        return PositiveJudgeEngine(bundledDictionaryURL: url)
    }

    public static func predict(
        id: String,
        text: String,
        config: ResearchConfig,
        appMode: AppMode = .compare,
        options: ResearchOptions = .default
    ) -> ResearchPrediction {
        let started = DispatchTime.now().uptimeNanoseconds
        var effectiveOptions = options
        switch config {
        case .engineNoSarcasm:
            effectiveOptions.sarcasmMode = "off"
        case .engineNoContrast:
            effectiveOptions.contrastWeight = 1
            effectiveOptions.contrastRule = false
        default:
            break
        }

        let outcome: Outcome
        switch config {
        case .app:
            outcome = judgeApp(text, mode: appMode, options: effectiveOptions)
        case .legacy:
            outcome = judgeLegacy(text)
        case .v2:
            outcome = judgeEngine(text, options: effectiveOptions, guardLength: true)
        #if PF_RUST
        case .rust:
            effectiveOptions = ResearchOptions(contrastWeight: min(3, max(1, options.contrastWeight)))
            outcome = judgeRust(text, weight: effectiveOptions.contrastWeight)
        #endif
        case .v2Extended:
            outcome = judgeEngine(text, options: effectiveOptions, guardLength: true, dictionary: .extended)
        case .v2Tohoku:
            outcome = judgeEngine(text, options: effectiveOptions, guardLength: true, dictionary: .tohoku)
        case .engineDefault, .engineNoSarcasm, .engineNoContrast:
            outcome = judgeEngine(text, options: effectiveOptions, guardLength: false)
        case .simpleDictionary:
            outcome = judgeSimpleDictionary(text)
        }

        let elapsed = DispatchTime.now().uptimeNanoseconds &- started
        return ResearchPrediction(
            id: id,
            text: text,
            config: config,
            predictedLabel: outcome.label,
            rawLabel: outcome.rawLabel,
            isPositive: outcome.isPositive,
            score: outcome.score,
            detectedWords: outcome.detectedWords,
            positiveWords: outcome.positiveWords,
            hits: outcome.hits,
            reasons: outcome.reasons,
            isSarcasm: outcome.isSarcasm,
            appMode: config == .app ? appMode : nil,
            v2Ran: outcome.v2Ran,
            fallbackReason: outcome.fallbackReason,
            engine: outcome.engine,
            options: effectiveOptions,
            latencyMilliseconds: Double(elapsed) / 1_000_000
        )
    }

    // MARK: Outcome

    private struct Outcome {
        let label: ResearchLabel
        let rawLabel: String
        let isPositive: Bool
        let score: Int
        let detectedWords: [String]
        let positiveWords: [String]
        let hits: [DetectedHit]
        let reasons: [String]
        let isSarcasm: Bool
        let v2Ran: Bool
        let fallbackReason: String?
        let engine: String
    }

    #if PF_RUST
    private static func judgeRust(_ text: String, weight: Int) -> Outcome {
        var hits: [DetectedHit] = []
        let flags = text.utf8CString.withUnsafeBytes { bytes in
            withUnsafeMutablePointer(to: &hits) { context in
                pf_predict_v1(bytes.bindMemory(to: UInt8.self).baseAddress, bytes.count - 1,
                              Int32(weight), context) { context, start, count, polarity, negations, weight in
                    let term = String(decoding: UnsafeBufferPointer(start: start, count: count), as: UTF8.self)
                    let hit = DetectedHit(surface: term, base: term, polarity: Int(polarity),
                                          negations: Int(negations), weight: Int(weight))
                    context?.assumingMemoryBound(to: [DetectedHit].self).pointee.append(hit)
                }
            }
        }
        let labels: [ResearchLabel] = [.neutral, .positive, .negative, .ambiguous]
        let label = labels[Int(flags & 3)]
        let sarcasm = flags >= 0 && flags & 4 != 0
        var reasons: [String] = []
        if flags < 0 { reasons.append("Rust入力エラー") }
        if flags >= 0 && flags & 8 != 0 { reasons.append("引用内は集計対象外") }
        if flags >= 0 && flags & 16 != 0 { reasons.append("逆接後の重み ×" + String(weight)) }
        if hits.contains(where: { $0.negations > 0 }) { reasons.append("直後の否定") }
        if sarcasm { reasons.append("皮肉の可能性") }
        return Outcome(label: label, rawLabel: label.rawValue, isPositive: label == .positive,
                       score: hits.reduce(0) { $0 + $1.polarity * $1.weight },
                       detectedWords: hits.map(\.surface),
                       positiveWords: hits.filter { $0.polarity > 0 }.map(\.surface),
                       hits: hits, reasons: reasons, isSarcasm: sarcasm, v2Ran: false,
                       fallbackReason: nil, engine: "Rust context 0.1")
    }
    #endif

    // MARK: App adapter path

    private static func judgeApp(_ text: String, mode: AppMode, options: ResearchOptions) -> Outcome {
        let adapter = PositiveJudgeAdapter.shared
        adapter.modeProvider = {
            switch mode {
            case .legacy: return .legacy
            case .compare: return .compare
            case .v2: return .v2
            }
        }
        adapter.legacyAnalyzer = PositiveEngine.shared
        let result = adapter.analyze(text)

        let rawLabel: String
        if let judgeLabel = result.judgeLabel {
            rawLabel = judgeLabel
        } else if result.isPositive {
            rawLabel = "ポジティブ(legacy)"
        } else {
            rawLabel = "感情語なし(legacy)"
        }
        let label = result.judgeLabel.map { map(raw: $0) }
            ?? (result.isPositive ? .positive : .neutral)

        return Outcome(
            label: label,
            rawLabel: rawLabel,
            isPositive: result.isPositive,
            score: 0,
            detectedWords: result.matchedWords,
            positiveWords: result.matchedWords,
            hits: [],
            reasons: result.judgeReasons,
            isSarcasm: result.isSarcasm,
            v2Ran: mode == .v2,
            fallbackReason: nil,
            engine: "PositiveJudgeAdapter(\(mode.rawValue))"
        )
    }

    // MARK: Legacy path

    private static func judgeLegacy(_ text: String) -> Outcome {
        let result = PositiveEngine.shared.analyze(text)
        return Outcome(
            label: result.isPositive ? .positive : .neutral,
            rawLabel: result.isPositive ? "ポジティブ(legacy)" : "感情語なし(legacy)",
            isPositive: result.isPositive,
            score: result.matchedWords.count,
            detectedWords: result.matchedWords,
            positiveWords: result.matchedWords,
            hits: [],
            reasons: [],
            isSarcasm: false,
            v2Ran: false,
            fallbackReason: nil,
            engine: "PositiveEngine(legacy)"
        )
    }

    // MARK: Morphological judge path

    private static func judgeEngine(
        _ text: String,
        options: ResearchOptions,
        guardLength: Bool,
        dictionary: DictionaryEdition = .builtIn
    ) -> Outcome {
        if guardLength, text.count > options.maxCharacters {
            let legacy = PositiveEngine.shared.analyze(text)
            return Outcome(
                label: legacy.isPositive ? .positive : .neutral,
                rawLabel: legacy.isPositive ? "ポジティブ(legacy-fallback)" : "感情語なし(legacy-fallback)",
                isPositive: legacy.isPositive,
                score: legacy.matchedWords.count,
                detectedWords: legacy.matchedWords,
                positiveWords: legacy.matchedWords,
                hits: [],
                reasons: [],
                isSarcasm: false,
                v2Ran: false,
                fallbackReason: "maxCharacters(\(options.maxCharacters))",
                engine: "PositiveEngine(legacy-fallback)"
            )
        }

        let judge: PositiveJudgeEngine
        let engineName: String
        switch dictionary {
        case .builtIn:
            judge = .shared
            engineName = "PositiveJudgeEngine"
        case .extended:
            judge = extendedJudge
            engineName = "PositiveJudgeEngine(extended-dictionary)"
        case .tohoku:
            judge = tohokuJudge
            engineName = "PositiveJudgeEngine(tohoku-dictionary)"
        }
        let judged = judge.judge(text, options: options.toInternal())
        return Outcome(
            label: map(raw: judged.label),
            rawLabel: judged.label,
            isPositive: judged.isPositive,
            score: judged.score,
            detectedWords: Array(Set(judged.hits.map(\.base))).sorted(),
            positiveWords: judged.positiveWords,
            hits: judged.hits.map {
                DetectedHit(
                    surface: $0.surface,
                    base: $0.base,
                    polarity: $0.polarity,
                    negations: $0.negations,
                    weight: $0.weight
                )
            },
            reasons: judged.reasons,
            isSarcasm: judged.isSarcasm,
            v2Ran: true,
            fallbackReason: nil,
            engine: engineName
        )
    }

    // MARK: Research baseline

    /// Exact substring matching against the same positive vocabulary. It does
    /// not handle negation, contrast, or sarcasm, and exists only as a baseline.
    private static func judgeSimpleDictionary(_ text: String) -> Outcome {
        let normalized = text.precomposedStringWithCompatibilityMapping
        let words = PositiveJudgeLexicon.positive.sorted {
            $0.count == $1.count ? $0 < $1 : $0.count > $1.count
        }
        var masked = normalized
        var found: [String] = []
        for word in words where masked.contains(word) {
            found.append(word)
            masked = masked.replacingOccurrences(of: word, with: "\u{FFFC}")
        }
        return Outcome(
            label: found.isEmpty ? .neutral : .positive,
            rawLabel: found.isEmpty ? "辞書一致なし" : "辞書一致(\(found.count))",
            isPositive: !found.isEmpty,
            score: found.count,
            detectedWords: found,
            positiveWords: found,
            hits: [],
            reasons: [],
            isSarcasm: false,
            v2Ran: false,
            fallbackReason: nil,
            engine: "PositiveJudgeLexicon(simple-dictionary)"
        )
    }

    // MARK: Label mapping

    /// Maps the engine's raw labels into the four research classes.
    ///
    /// - `中立` and `判定不能(感情語なし)` both mean "no positive/negative
    ///   polarity was found", so they map to `neutral`.
    /// - `混在` and `皮肉の可能性あり` are deliberately mapped to `ambiguous`
    ///   because the engine itself does not commit to a polarity.
    /// - The raw label is always preserved in the output so analysts can
    ///   re-map it (the Python analyzer exposes `--sarcasm-as-negative`).
    public static func map(raw: String) -> ResearchLabel {
        switch raw {
        case "ポジティブ":
            return .positive
        case "ネガティブ", "ネガティブ(皮肉の可能性)":
            return .negative
        case "中立", "判定不能(感情語なし)":
            return .neutral
        case "混在(ポジ・ネガ両方あり)", "皮肉の可能性あり":
            return .ambiguous
        default:
            return .ambiguous
        }
    }
}

private extension ResearchOptions {
    func toInternal() -> PositiveJudgeOptions {
        PositiveJudgeOptions(
            contrastWeight: contrastWeight,
            sarcasmMode: sarcasmMode,
            threshold: threshold,
            contrastRule: contrastRule,
            maxCharacters: maxCharacters
        )
    }
}
