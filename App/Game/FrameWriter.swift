import Foundation
import GameCore
import ImageIO
import Metal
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
            Canvas.startsUpright = options.width < options.height
            Footprint.report("at the start", device)
            let renderer = try Renderer(device: device, output: .bgra8Unorm_srgb) { Footprint.report(String(format: "at %.0f%% of getting ready", $0 * 100), device) }
            print(String(format: "ready in %.2f s on %@", CFAbsoluteTimeGetCurrent() - began, device.name))
            let game = Game(number: options.number ?? 0, fractures: renderer.fractures), aspect = Float(options.width) / Float(options.height)
            game.fit(aspect: aspect)

            func write(_ name: String, _ scene: Scene, follows: Bool = false) {
                let image = renderer.picture(scene, width: options.width, height: options.height, follows: follows)
                let url = folder.appendingPathComponent(name + ".png")
                guard let out = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else { return }
                CGImageDestinationAddImage(out, image, nil)
                CGImageDestinationFinalize(out)
                Footprint.report("after " + name, device)
                print(String(format: "%@  gpu %.2f ms, %d tiles left, score %d", url.lastPathComponent, renderer.lastGPUTime() * 1000, game.board.tilesLeft, game.board.score))
                fflush(stdout)
            }

            if let wanted = options.screen {
                let director = Director(game: game, canvas: renderer.canvas, sound: nil, device: device, options: options, keeps: false)
                for name in wanted == "all" ? Director.names : wanted.split(separator: ",").map(String.init) {
                    director.arrange(name)
                    for _ in 0..<20 { _ = director.frame(1 / 60, width: options.width, height: options.height) }
                    write("screen-" + name, director.frame(1 / 60, width: options.width, height: options.height))
                }
                return
            }

            game.heldHour = options.hour
            game.autoplay = options.plays
            if options.seesCrew { game.look(at: .crew) }
            var time: Float = 0
            for (i, at) in options.times.sorted().enumerated() {
                while time < at - 0.001 {
                    game.update(1 / 120)
                    time += 1 / 120
                }
                write(String(format: "%02d-%.2fs", i, at), game.scene(aspect: aspect))
            }
            if options.film > 1, let dusk = options.day.first, let night = options.day.last {  // shows what jumps or flickers from one picture to the next
                for i in 0..<options.film {
                    game.heldHour = dusk + (night - dusk) * Float(i) / Float(options.film - 1)
                    game.update(1 / 60)
                    write(String(format: "film-%03d", i), game.scene(aspect: aspect), follows: i > 0)
                }
                return
            }
            for hour in options.day {
                game.heldHour = hour
                write(String(format: "hour-%.2f", hour), game.scene(aspect: aspect))
            }
        } catch { print("could not draw:", error) }
    }
}
