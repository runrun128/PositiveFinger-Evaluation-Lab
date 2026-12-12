import Charts
import PositiveFingerJudge
import PositiveFingerLabCore
import SwiftUI

struct LabCharts: View {
    private static let latencyBounds = [0.1, 0.5, 1.0, 5.0, 10.0]
    private static let latencyLabels = ["<0.1", "0.1–", "0.5–", "1–", "5–", "10+"]

    let rows: [LabRow]
    let summary: LabSummary

    var body: some View {
        VStack(spacing: 6) {
            HStack(spacing: 6) {
                card("ラベル分布") { labelChart }
                card("スコア分布") { scoreHistogram }
            }
            HStack(spacing: 6) {
                card("文ごとのスコア推移") { scoreTrend }
                card("レイテンシ分布") { latencyHistogram }
            }
        }
    }

    private var labelChart: some View {
        Chart(ResearchLabel.allCases, id: \.self) { label in
            BarMark(
                x: .value("予測ラベル", label.rawValue),
                y: .value("件数", summary.count(for: label))
            )
            .foregroundStyle(label.labColor)
        }
        .chartXAxisLabel("予測ラベル")
        .chartYScale(domain: 0...max(1, ResearchLabel.allCases.map { summary.count(for: $0) }.max() ?? 0))
        .chartYAxisLabel("件数", position: .leading)
    }

    private var scoreHistogram: some View {
        let counts = rows.reduce(into: [Int: Int]()) { counts, row in
            // The outer bins include scores outside the visible integer range.
            counts[min(11, max(-11, row.prediction.score)), default: 0] += 1
        }
        return Chart(counts.keys.sorted(), id: \.self) { score in
            RectangleMark(
                xStart: .value("スコア区間の下端", Double(score) - 0.45),
                xEnd: .value("スコア区間の上端", Double(score) + 0.45),
                yStart: .value("基準", 0),
                yEnd: .value("件数", counts[score, default: 0])
            )
            .foregroundStyle(Color.teal)
        }
        .chartXScale(domain: -13.0...13.0)
        .chartXAxis {
            AxisMarks(values: [-11.0, -5.0, 0.0, 5.0, 11.0]) { value in
                AxisGridLine()
                AxisTick()
                AxisValueLabel {
                    if let score = value.as(Double.self) {
                        Text(score == -11 ? "<−10" : score == 11 ? ">10" : Int(score).formatted())
                    }
                }
            }
        }
        .chartXAxisLabel("スコア")
        .chartYScale(domain: 0...max(1, counts.values.max() ?? 0))
        .chartYAxisLabel("件数", position: .leading)
    }

    private var scoreTrend: some View {
        Chart(rows) { row in
            LineMark(
                x: .value("行番号", row.number),
                y: .value("スコア", row.prediction.score)
            )
            .foregroundStyle(Color.teal)
            if rows.count == 1 {
                PointMark(
                    x: .value("行番号", row.number),
                    y: .value("スコア", row.prediction.score)
                )
                .foregroundStyle(Color.teal)
            }
        }
        .chartXScale(domain: 1...max(2, rows.count), range: .plotDimension(padding: 10))
        .chartXAxis {
            AxisMarks(values: Array(stride(from: 1, through: rows.count, by: max(1, rows.count / 5))))
        }
        .chartXAxisLabel("行番号")
        .chartYAxisLabel("スコア", position: .leading)
    }

    private var latencyHistogram: some View {
        let counts = rows.reduce(into: Array(repeating: 0, count: Self.latencyLabels.count)) { counts, row in
            let latency = row.prediction.latencyMilliseconds
            let bin = Self.latencyBounds.firstIndex(where: { latency < $0 }) ?? Self.latencyBounds.count
            counts[bin] += 1
        }
        return Chart(Self.latencyLabels.indices, id: \.self) { bin in
            BarMark(
                x: .value("レイテンシ区間", Self.latencyLabels[bin]),
                y: .value("件数", counts[bin])
            )
            .foregroundStyle(Color.teal)
        }
        .chartXAxisLabel("レイテンシ (ms)")
        .chartYScale(domain: 0...max(1, counts.max() ?? 0))
        .chartYAxisLabel("件数", position: .leading)
    }

    private func card<Content: View>(_ title: String, @ViewBuilder chart: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title).font(.subheadline.weight(.semibold)).accessibilityAddTraits(.isHeader)
            chart()
                .chartYAxis { AxisMarks(position: .leading, values: .automatic(desiredCount: 3)) }
                .frame(height: 96)
                .accessibilityLabel(title)
        }
        .font(.caption.monospacedDigit())
        .padding(7)
        .frame(maxWidth: .infinity, alignment: .leading)
        .labCard()
    }
}
