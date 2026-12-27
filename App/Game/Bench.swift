import Foundation
import GameCore
import Metal

/// Finds out what every part of the picture costs on this GPU, without a window.
struct Bench {
    let options: LaunchOptions
    init(_ options: LaunchOptions) { self.options = options }

    func run() {
        guard let device = MTLCreateSystemDefaultDevice(), let renderer = try? Renderer(device: device, output: .rgba16Float) else { return print("no renderer") }
        let w = options.width, h = options.height, aspect = Float(w) / Float(h)
        let game = Game(number: options.number ?? 0, fractures: renderer.fractures)
        game.fit(aspect: aspect)
        game.autoplay = true
        for _ in 0..<Int((options.times.max() ?? 20) * 120) { game.update(1 / 120) }
        let clock = PassClock(device, frames: Renderer.framesInFlight)
        print("\(device.name), \(w) x \(h), level \((options.number ?? 0) + 1)")
        for hour in options.day.isEmpty ? [0.3, 1] : options.day {
            game.heldHour = hour
            game.update(1 / 120)
            let scene = game.scene(aspect: aspect)
            func pace() -> Double { renderer.pace(scene, width: w, height: h, frames: 90) * 1000 }
            renderer.leftOut = []
            let all = pace()
            print(String(format: "hour %.2f: %.2f ms a frame, %.0f per second, drawn at %.0f%%, heat: %@", hour, all, 1000 / all, renderer.governor.scale * 100, Heat.now))
            for part in Renderer.Part.allCases {
                renderer.leftOut = []
                let all = pace()  // anew each time, because a chip that gets hot slows down
                renderer.leftOut = [part]
                let t = pace()
                print(String(format: "  without %@ %5.2f ms, saves %5.2f", part.rawValue.padding(toLength: 24, withPad: " ", startingAt: 0), t, all - t))
            }
            renderer.leftOut = []
            print("  heat:", Heat.now)
            for scale in [0.85, 0.7] {
                let t = renderer.pace(scene, width: Int(Double(w) * scale), height: Int(Double(h) * scale), frames: 90) * 1000
                print(String(format: "  at %.0f%% size %5.2f ms", scale * 100, t))
            }
            renderer.clock = clock
            clock?.reset()
            renderer.timePasses(scene, width: w, height: h, frames: 60)
            clock?.report()
            renderer.clock = nil
            fflush(stdout)
        }
    }
}
