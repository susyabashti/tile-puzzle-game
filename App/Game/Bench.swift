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
        if options.comparesSpares { return compare(renderer, device, game, aspect) }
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

    /// The same picture by turns, with a spare and without, so that a chip that gets hot and slow slows down both.
    private func compare(_ plain: Renderer, _ device: MTLDevice, _ game: Game, _ aspect: Float) {
        let w = options.width, h = options.height
        print("\(device.name), \(w) x \(h), level \((options.number ?? 0) + 1), at \(options.times.max() ?? 20) s")
        let candidates = Quality.Spare.allCases.map { ($0.rawValue, Set([$0])) } + [("all", Set(Quality.Spare.allCases))]
        for (name, spares) in candidates {
            Quality.spares = spares
            guard let sparing = try? Renderer(device: device, output: .rgba16Float) else { return print("no renderer") }
            for hour in options.day.isEmpty ? [0.3, 1] : options.day {
                game.heldHour = hour
                game.update(1 / 120)
                let scene = game.scene(aspect: aspect)
                func pace(_ r: Renderer, _ s: Set<Quality.Spare>, frames: Int = 40) -> Double {
                    Quality.spares = s
                    return r.pace(scene, width: w, height: h, frames: frames) * 1000
                }
                _ = (pace(plain, [], frames: 1), pace(sparing, spares, frames: 1))
                let turns = (0..<8).map { i in
                    if i % 2 == 0 {
                        let a = pace(plain, [])
                        return (a, pace(sparing, spares))
                    }
                    let b = pace(sparing, spares)
                    return (pace(plain, []), b)
                }
                func middle(_ v: [Double]) -> Double { v.sorted()[v.count / 2] }
                let shares = turns.map { $1 / $0 }
                print(String(format: "%@ hour %.2f: %5.2f ms, without it %5.2f, saves %4.1f %% (%.1f to %.1f), heat: %@", name.padding(toLength: 7, withPad: " ", startingAt: 0), hour,
                    middle(turns.map(\.1)), middle(turns.map(\.0)), (1 - middle(shares)) * 100, (1 - shares.max()!) * 100, (1 - shares.min()!) * 100, "\(Heat.now)"))
                fflush(stdout)
            }
        }
        Quality.spares = []
    }
}
