import AppKit
import GameCore
import ImageIO
import UniformTypeIdentifiers

/// Plays without a window and saves pictures of it.
struct FrameWriter {
    let options: LaunchOptions
    init(_ options: LaunchOptions) { self.options = options }

    func run() {
        guard let folder = options.framesFolder, let device = MTLCreateSystemDefaultDevice() else { return }
        do {
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            let began = CFAbsoluteTimeGetCurrent()
            let renderer = try Renderer(device: device, output: .bgra8Unorm_srgb)
            print(String(format: "ready in %.2f s on %@", CFAbsoluteTimeGetCurrent() - began, device.name))
            let game = Game(fractures: renderer.fractures)
            game.heldHour = options.hour
            game.autoplay = options.plays
            var time: Float = 0
            for (i, at) in options.times.sorted().enumerated() {
                while time < at - 0.001 {
                    game.update(1 / 120)
                    time += 1 / 120
                }
                let image = renderer.picture(game.scene(aspect: Float(options.width) / Float(options.height)), width: options.width, height: options.height)
                let url = folder.appendingPathComponent(String(format: "%02d-%.2fs.png", i, at))
                guard let out = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else { continue }
                CGImageDestinationAddImage(out, image, nil)
                CGImageDestinationFinalize(out)
                print(String(format: "%@  gpu %.2f ms, %d tiles left, score %d", url.lastPathComponent, renderer.lastGPUTime() * 1000, game.board.tilesLeft, game.board.score))
            }
        } catch { print("could not draw:", error) }
    }
}
