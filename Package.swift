// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "PositiveFingerEvaluationLab",
    platforms: [.macOS(.v13)],
    products: [
        .library(name: "PositiveFingerJudge", targets: ["PositiveFingerJudge"]),
        .executable(name: "pf-evaluate", targets: ["pf-evaluate"]),
        .executable(name: "pf-lab", targets: ["pf-lab"]),
    ],
    targets: [
        .target(
            name: "PositiveFingerJudge",
            path: "Sources/PositiveFingerJudge",
            resources: [
                .copy("Resources/pf_extended_judge_dictionary.tsv"),
                .copy("Resources/pf_tohoku_judge_dictionary.tsv"),
            ]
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
