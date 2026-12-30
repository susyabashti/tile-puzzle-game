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
        func start() -> Game {  // with the same dice, so that it goes the same way each time
            let game = Game(number: options.number ?? 0, fractures: renderer.fractures, seed: 5)
            game.fit(aspect: aspect)
            game.autoplay = true
            return game
        }
        var steps = Int((options.times.max() ?? 20) * 120)
        if options.isBusiest {
            let game = start()
            var most = -1, busiest = 0
            for i in 1...max(steps, 1) {
                game.update(1 / 120)
                guard i % 12 == 0 else { continue }
                let s = game.scene(aspect: aspect), all = s.shards.count + s.chips.count + s.particles.count
                if all > most { (most, busiest) = (all, i) }
            }
            steps = busiest
        }
        let game = start()
        for _ in 0..<steps { game.update(1 / 120) }
        let clock = PassClock(device, frames: Renderer.framesInFlight)
        print("\(device.name), \(w) x \(h), level \((options.number ?? 0) + 1)")
        for hour in options.day.isEmpty ? [0.3, 1] : options.day {
            game.heldHour = hour
            game.update(1 / 120)
            let scene = game.scene(aspect: aspect)
            print(String(format: "after %.1f s: ", Float(steps) / 120) + "\(scene.shards.count) shards, \(scene.chips.count) chips, \(scene.particles.count) sparks, \(scene.flares.count) flares")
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
