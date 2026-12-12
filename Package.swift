// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "PositiveFingerEvaluationLab",
    platforms: [.macOS(.v13)],
    products: [
        .library(name: "PositiveFingerJudge", targets: ["PositiveFingerJudge"]),
        .executable(name: "pf-evaluate", targets: ["pf-evaluate"]),
    ],
    targets: [
        .target(
            name: "PositiveFingerJudge",
            path: "Sources/PositiveFingerJudge"
        ),
        .executableTarget(
            name: "pf-evaluate",
            dependencies: ["PositiveFingerJudge"],
            path: "Sources/pf-evaluate"
        ),
        .testTarget(
            name: "PositiveFingerJudgeTests",
            dependencies: ["PositiveFingerJudge"],
            path: "Tests/PositiveFingerJudgeTests"
        ),
    ]
)
