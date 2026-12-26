// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "GameCore",
    platforms: [.macOS(.v15), .iOS(.v18)],
    products: [.library(name: "GameCore", targets: ["GameCore"])],
    targets: [
        .target(name: "GameCore", swiftSettings: [.swiftLanguageMode(.v5)]),
        .testTarget(name: "GameCoreTests", dependencies: ["GameCore"], swiftSettings: [.swiftLanguageMode(.v5)]),
    ]
)
