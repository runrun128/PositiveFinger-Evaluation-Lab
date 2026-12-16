import PositiveFingerJudge
import PositiveFingerLabCore
import SwiftUI

@MainActor
struct LabView: View {
    private static let modes: [ResearchConfig] = [
        .v2, .v2Extended, .v2Tohoku, .engineDefault, .app, .legacy, .simpleDictionary,
    ] + ResearchConfig.allCases.filter { $0.rawValue == "rust-context" }

    @StateObject private var model = LabModel()
    @State private var showsOptions = false

    var body: some View {
        VStack(spacing: 0) {
            toolbar
            Divider()
            HStack(spacing: 12) {
                inputPane.frame(width: 280)
                VStack(spacing: 10) {
                    SummaryCards(summary: model.summary, total: model.total)
                    LabCharts(rows: model.rows, summary: model.summary)
                    results
                    ResultDetail(row: model.selectedRow).frame(height: 142)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            .padding(12)
        }
        .background(Color(nsColor: .windowBackgroundColor))
        .tint(.teal)
        .alert("保存できませんでした", isPresented: Binding(
            get: { model.exportError != nil },
            set: { if !$0 { model.exportError = nil } }
        )) {
            Button("OK", role: .cancel) {}
        } message: {
            Text(model.exportError ?? "")
        }
    }

    private var toolbar: some View {
        HStack(spacing: 14) {
            Text("PositiveFinger Research Lab")
                .font(.title3.weight(.semibold))
                .accessibilityAddTraits(.isHeader)
            Spacer()
            Picker("判定モード", selection: $model.config) {
                ForEach(Self.modes, id: \.self) { mode in
                    Text(modeTitle(mode)).tag(mode)
                }
            }
            .fixedSize()
            .help("東北大辞書の出典は、東北大学 乾・岡崎研究室の日本語評価極性辞書です。")
            .disabled(model.isRunning)
            Button("サンプルを入れる") { model.input = LabModel.sample }
                .disabled(model.isRunning)
            Button("テスト") { model.run() }
                .buttonStyle(.borderedProminent)
                .keyboardShortcut(.return, modifiers: .command)
                .disabled(model.isRunning || model.input.allSatisfy(\.isWhitespace))
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 12)
    }

    private func modeTitle(_ mode: ResearchConfig) -> String {
        if mode.rawValue == "rust-context" { return "Rust（文脈・試作）" }
        switch mode {
        case .v2Extended: return "v2（追加辞書）"
        case .v2Tohoku: return "v2（東北大辞書）"
        case .app: return "app(compare)"
        default: return mode.rawValue
        }
    }

    private var inputPane: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("入力").font(.headline).accessibilityAddTraits(.isHeader)
            TextEditor(text: $model.input)
                .font(.system(.body, design: .monospaced))
                .scrollContentBackground(.hidden)
                .padding(5)
                .background(Color(nsColor: .textBackgroundColor))
                .clipShape(RoundedRectangle(cornerRadius: 6))
                .overlay {
                    RoundedRectangle(cornerRadius: 6)
                        .strokeBorder(Color(nsColor: .separatorColor), lineWidth: 1)
                        .allowsHitTesting(false)
                }
                .overlay(alignment: .topLeading) {
                    if model.input.isEmpty {
                        Text("1行に1文を入力してください")
                            .font(.system(.body, design: .monospaced))
                            .foregroundStyle(.secondary)
                            .padding(.leading, 11)
                            .padding(.top, 12)
                            .accessibilityHidden(true)
                            .allowsHitTesting(false)
                    }
                }
                .accessibilityLabel("1行に1文を入力してください")
                .disabled(model.isRunning)

            DisclosureGroup("詳細設定", isExpanded: $showsOptions) {
                VStack(alignment: .leading, spacing: 10) {
                    if model.config.rawValue == "rust-context" {
                        Text("引用部分を除外し、皮肉の疑いは曖昧と判定します。")
                            .font(.caption)
                    }
                    Picker("皮肉モード", selection: $model.options.sarcasmMode) {
                        Text("flag").tag("flag")
                        Text("negative").tag("negative")
                        Text("off").tag("off")
                    }
                    .disabled(model.config.rawValue == "rust-context")
                    Stepper(value: $model.options.contrastWeight, in: 1...3) {
                        HStack {
                            Text("逆接重み")
                            Text(model.options.contrastWeight.formatted()).monospacedDigit()
                        }
                    }
                    HStack {
                        Slider(value: $model.options.threshold, in: 0.5...0.9) {
                            Text("しきい値")
                        }
                        Text(model.options.threshold.formatted(.number.precision(.fractionLength(2))))
                            .monospacedDigit()
                    }
                    .disabled(model.config.rawValue == "rust-context")
                    if model.config == .app || model.config == .legacy || model.config == .simpleDictionary {
                        Text("このモードの判定には既存の既定設定が使われます。")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }
                .padding(.top, 8)
                .disabled(model.isRunning)
            }
        }
        .padding(12)
        .labCard()
    }

    private var results: some View {
        VStack(spacing: 0) {
            HStack(spacing: 10) {
                Text("判定結果").font(.headline).accessibilityAddTraits(.isHeader)
                if model.total > 0 {
                    Text("\(model.rows.count)/\(model.total)")
                        .font(.callout.monospacedDigit())
                        .foregroundStyle(.secondary)
                        .accessibilityLabel("進捗 \(model.rows.count) / \(model.total)")
                }
                if model.isRunning {
                    ProgressView(value: Double(model.rows.count), total: Double(model.total))
                        .frame(width: 80)
                        .accessibilityLabel("判定中")
                }
                Spacer()
                Group {
                    Button("CSV保存") { model.export(.csv) }
                    Button("JSON保存") { model.export(.json) }
                }
                .disabled(model.rows.isEmpty || model.isRunning)
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 7)
            .overlay(alignment: .bottom) { Divider() }
            Table(model.rows, selection: $model.selection) {
                TableColumn("No.") { row in
                    Text(row.number.formatted()).monospacedDigit()
                }
                .width(30)
                TableColumn("文") { row in
                    Text(row.prediction.text).lineLimit(1)
                }
                .width(min: 80, ideal: 180)
                TableColumn("予測ラベル") { row in
                    Label(row.prediction.predictedLabel.rawValue, systemImage: "circle.fill")
                        .foregroundStyle(row.prediction.predictedLabel.labColor)
                        .lineLimit(1)
                }
                .width(min: 84, ideal: 104)
                TableColumn("生ラベル") { row in
                    Text(row.prediction.rawLabel).lineLimit(1)
                }
                .width(min: 66, ideal: 110)
                TableColumn("スコア") { row in
                    Text(row.prediction.score.formatted()).monospacedDigit()
                }
                .width(43)
                TableColumn("皮肉") { row in
                    Text(row.prediction.isSarcasm ? "あり" : "—")
                }
                .width(36)
                TableColumn("検出語") { row in
                    Text(row.prediction.detectedWords.displayList).lineLimit(1)
                }
                .width(min: 52, ideal: 100)
                TableColumn("レイテンシ(ms)") { row in
                    Text(row.prediction.latencyMilliseconds.labDecimal).monospacedDigit()
                }
                .width(94)
            }
            .frame(minHeight: 105, maxHeight: .infinity)
        }
        .environment(\.controlSize, .small)
        .clipShape(RoundedRectangle(cornerRadius: 8))
        .labCard()
    }
}

private struct SummaryCards: View {
    let summary: LabSummary
    let total: Int

    var body: some View {
        VStack(spacing: 6) {
            HStack(spacing: 6) {
                metric("入力文数", total.formatted())
                metric("皮肉検知数", summary.sarcasmCount.formatted())
                metric("平均スコア", summary.averageScore?.labDecimal ?? "—")
                metric("平均レイテンシ (ms)", summary.averageLatencyMilliseconds?.labDecimal ?? "—")
                metric("フォールバック件数", summary.fallbackCount.formatted())
            }
            HStack(spacing: 6) {
                ForEach(ResearchLabel.allCases, id: \.self) { label in
                    let share = summary.proportion(for: label).formatted(.percent.precision(.fractionLength(1)))
                    metric(label.rawValue, "\(summary.count(for: label))  /  \(share)", color: label.labColor)
                }
            }
        }
    }

    private func metric(_ title: String, _ value: String, color: Color = .secondary) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(title).font(.caption).foregroundStyle(color)
            Text(value).font(.system(.subheadline, design: .monospaced).weight(.semibold))
        }
        .lineLimit(1)
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 8)
        .padding(.vertical, 5)
        .labCard()
        .accessibilityElement(children: .combine)
    }
}

private struct ResultDetail: View {
    let row: LabRow?

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(row.map { "行 \($0.number) の詳細" } ?? "行の詳細")
                .font(.headline.monospacedDigit())
                .accessibilityAddTraits(.isHeader)
            if let prediction = row?.prediction {
                ScrollView {
                    VStack(alignment: .leading, spacing: 7) {
                        Text(prediction.text)
                            .font(.body)
                            .fixedSize(horizontal: false, vertical: true)
                        HStack(spacing: 18) {
                            field("予測ラベル", prediction.predictedLabel.rawValue)
                                .foregroundStyle(prediction.predictedLabel.labColor)
                            field("生ラベル", prediction.rawLabel)
                            field("スコア", prediction.score.formatted())
                            field("isPositive", String(prediction.isPositive))
                        }
                        field("皮肉", prediction.isSarcasm ? "あり" : "なし")
                        field("理由", prediction.reasons.displayList)
                        field("検出語", prediction.detectedWords.displayList)
                        field("positiveWords", prediction.positiveWords.displayList)
                        field("engine", prediction.engine)
                        field("v2Ran", String(prediction.v2Ran))
                        field("fallbackReason", prediction.fallbackReason ?? "—")
                        Text("hits").font(.caption.weight(.semibold)).foregroundStyle(.secondary)
                        if prediction.hits.isEmpty {
                            Text("—")
                        }
                        ForEach(Array(prediction.hits.enumerated()), id: \.offset) { _, hit in
                            Text("surface \(hit.surface)  ·  base \(hit.base)  ·  polarity \(hit.polarity)  ·  negations \(hit.negations)  ·  weight \(hit.weight)")
                        }
                    }
                    .font(.callout.monospacedDigit())
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .textSelection(.enabled)
                }
                .id(row?.id)
            } else {
                Text("表で行を選択してください。")
                    .font(.callout)
                    .foregroundStyle(.secondary)
                Spacer(minLength: 0)
            }
        }
        .padding(10)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .labCard()
    }

    private func field(_ label: String, _ value: String) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 6) {
            Text(label).font(.caption.weight(.semibold)).foregroundStyle(.secondary)
            Text(value).fixedSize(horizontal: false, vertical: true)
        }
    }
}

extension ResearchLabel {
    var labColor: Color {
        switch self {
        case .positive: return Color(nsColor: .systemGreen)
        case .negative: return Color(nsColor: .systemRed)
        case .neutral: return .secondary
        case .ambiguous: return Color(nsColor: .systemOrange)
        }
    }
}

extension Double {
    var labDecimal: String { formatted(.number.precision(.fractionLength(2))) }
}

private extension Array where Element == String {
    var displayList: String { isEmpty ? "—" : joined(separator: "、") }
}

extension View {
    func labCard() -> some View {
        background(Color(nsColor: .controlBackgroundColor), in: RoundedRectangle(cornerRadius: 8))
            .overlay {
                RoundedRectangle(cornerRadius: 8)
                    .strokeBorder(Color(nsColor: .separatorColor), lineWidth: 1)
                    .allowsHitTesting(false)
            }
    }
}
