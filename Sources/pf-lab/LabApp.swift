import AppKit
import PositiveFingerJudge
import PositiveFingerLabCore
import SwiftUI
import UniformTypeIdentifiers

@main
struct LabApp: App {
    @NSApplicationDelegateAdaptor(LabAppDelegate.self) private var appDelegate

    var body: some Scene {
        Window("PositiveFinger Research Lab", id: "research-lab") {
            LabView()
                .frame(minWidth: 1100, minHeight: 720)
        }
        .defaultSize(width: 1260, height: 820)
        .windowResizability(.contentMinSize)
    }
}

final class LabAppDelegate: NSObject, NSApplicationDelegate {
    func applicationWillFinishLaunching(_ notification: Notification) {
        NSApplication.shared.setActivationPolicy(.regular)
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.activate(ignoringOtherApps: true)
    }
}

struct LabRow: Identifiable {
    let number: Int
    let prediction: ResearchPrediction
    var id: String { prediction.id }
}

enum ExportFormat {
    case csv
    case json

    var contentType: UTType {
        switch self {
        case .csv: return .commaSeparatedText
        case .json: return .json
        }
    }

    var filename: String {
        switch self {
        case .csv: return "positivefinger-results.csv"
        case .json: return "positivefinger-results.json"
        }
    }

    func encode(_ predictions: [ResearchPrediction]) throws -> String {
        switch self {
        case .csv: return LabExport.csv(predictions)
        case .json: return try LabExport.json(predictions)
        }
    }
}

@MainActor
final class LabModel: ObservableObject {
    static let sample = """
    今日は友達にありがとうと言われて、とても嬉しい。
    財布を落としてしまって、本当に悲しい。
    別に不安じゃない。
    疲れたけど、楽しかった。
    「最高だね」と言われた。皮肉にしか聞こえなかった。
    今日は水曜日だ。
    """

    @Published var input = ""
    @Published var config: ResearchConfig = .v2
    @Published var options = ResearchOptions.default
    @Published var selection: String?
    @Published var exportError: String?
    @Published private(set) var rows: [LabRow] = []
    @Published private(set) var summary = LabSummary()
    @Published private(set) var total = 0
    @Published private(set) var isRunning = false

    var selectedRow: LabRow? {
        guard let selection, let number = Int(selection), rows.indices.contains(number - 1) else {
            return nil
        }
        return rows[number - 1]
    }

    func run() {
        guard !isRunning else { return }
        let sentences = LabInput.sentences(in: input)
        guard !sentences.isEmpty else { return }

        let config = self.config
        let options = self.options
        selection = nil
        rows = []
        summary = LabSummary()
        total = sentences.count
        isRunning = true

        Task.detached(priority: .userInitiated) {
            for (index, sentence) in sentences.enumerated() {
                let number = index + 1
                let prediction = ResearchJudge.predict(
                    id: String(number),
                    text: sentence,
                    config: config,
                    options: options
                )
                await self.append(LabRow(number: number, prediction: prediction))
            }
            await self.finish()
        }
    }

    private func append(_ row: LabRow) {
        rows.append(row)
        summary.append(row.prediction)
    }

    private func finish() {
        isRunning = false
    }

    func export(_ format: ExportFormat) {
        let predictions = rows.map(\.prediction)
        let panel = NSSavePanel()
        panel.allowedContentTypes = [format.contentType]
        panel.nameFieldStringValue = format.filename
        panel.canCreateDirectories = true
        guard panel.runModal() == .OK, let url = panel.url else { return }

        do {
            try format.encode(predictions).write(to: url, atomically: true, encoding: .utf8)
        } catch {
            exportError = error.localizedDescription
        }
    }
}
