// swift-tools-version: 5.9
import PackageDescription
import Foundation

let rustLibrary = ProcessInfo.processInfo.environment["PF_RUST_LIBRARY"]

let package = Package(
    name: "PositiveFingerEvaluationLab",
    platforms: [.macOS(.v13)],
    products: [
        .library(name: "PositiveFingerJudge", targets: ["PositiveFingerJudge"]),
        .executable(name: "pf-evaluate", targets: ["pf-evaluate"]),
        .executable(name: "pf-lab", targets: ["pf-lab"]),
    ],
    targets: [
        .systemLibrary(name: "CRustJudge"),
        .target(
            name: "PositiveFingerJudge",
            dependencies: ["CRustJudge"],
            path: "Sources/PositiveFingerJudge",
            resources: [
                .copy("Resources/pf_extended_judge_dictionary.tsv"),
                .copy("Resources/pf_tohoku_judge_dictionary.tsv"),
            ],
            swiftSettings: rustLibrary == nil ? [] : [.define("PF_RUST")],
            linkerSettings: rustLibrary.map { [.unsafeFlags([$0])] } ?? []
        ),
        .executableTarget(
            name: "pf-evaluate",
            dependencies: ["PositiveFingerJudge"],
            path: "Sources/pf-evaluate"
        ),
        .target(
            name: "PositiveFingerLabCore",
            dependencies: ["PositiveFingerJudge"]
        ),
        .executableTarget(
            name: "pf-lab",
            dependencies: ["PositiveFingerLabCore", "PositiveFingerJudge"]
        ),
        .testTarget(
            name: "PositiveFingerJudgeTests",
            dependencies: ["PositiveFingerJudge"],
            path: "Tests/PositiveFingerJudgeTests"
        ),
        .testTarget(
            name: "PositiveFingerLabCoreTests",
            dependencies: ["PositiveFingerLabCore", "PositiveFingerJudge"]
        ),
    ]
)
