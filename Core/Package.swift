// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "GameCore",
    platforms: [.macOS(.v15), .iOS(.v18)],
    products: [.library(name: "GameCore", targets: ["GameCore"])],
    targets: [
        // one thread runs the whole game: asking at every access whether another one is under way costs a quarter of the time. Debug builds still ask
        .target(name: "GameCore", swiftSettings: [.swiftLanguageMode(.v5), .unsafeFlags(["-enforce-exclusivity=unchecked"], .when(configuration: .release))]),
        .testTarget(name: "GameCoreTests", dependencies: ["GameCore"], swiftSettings: [.swiftLanguageMode(.v5)]),
    ]
)
