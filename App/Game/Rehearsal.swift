import Foundation
import GameCore
import Metal

/// Plays whole levels by itself, without a picture, and says what went wrong: a wonder that never gets finished, people or stones that end up nowhere.
struct Rehearsal {
    let options: LaunchOptions
    init(_ options: LaunchOptions) { self.options = options }

    func run() {
        guard let device = MTLCreateSystemDefaultDevice(), let renderer = try? Renderer(device: device, output: .bgra8Unorm_srgb) else { return print("no renderer") }
        let game = Game(number: 0, fractures: renderer.fractures)
        game.fit(aspect: Float(options.width) / Float(options.height))
        game.runsItself = false
        var faults = 0
        for number in options.number.map({ $0...$0 }) ?? 0...(Journey.count - 1) {
            let found = play(number, in: game)
            faults += found.isEmpty ? 0 : 1
            for f in found { print("    fault: " + f) }
            fflush(stdout)
        }
        print(faults == 0 ? "every level can be played to its end" : "\(faults) levels have faults")
    }

    private func play(_ number: Int, in game: Game) -> [String] {
        game.begin(number, lap: options.lap)
        game.look(at: .board)
        game.autoplay = true
        var time: Float = 0, cleared: Float?, seconds = 0, struck: Float?, faults: [String] = [], strays = 0, slowest = 0.0
        while time < 900 {
            let began = CFAbsoluteTimeGetCurrent()
            game.update(1 / 60)
            slowest = max(slowest, CFAbsoluteTimeGetCurrent() - began)
            time += 1 / 60
            strays = max(strays, game.strays)
            switch game.phase {
            case .playing: seconds = game.secondsLeft
            case .building: cleared = cleared ?? time
            case .striking:  // the player that plays by itself is no great thinker: another hour for it
                struck = struck ?? time
                game.persuade()
            case .cheering(let t):
                guard t > 6 else { continue }
                if !game.site.isBuilt { faults.append("cheers before the work is done") }
                if game.board.tilesLeft > 0 { faults.append("\(game.board.tilesLeft) tiles are left") }
                if strays > 0 { faults.append("\(strays) stones or people went astray") }
                let clear = cleared ?? time, strike = struck.map { String(format: " (a strike at %.0f s)", $0) } ?? ""
                let place = game.wonder.name.padding(toLength: 34, withPad: " ", startingAt: 0)
                print(String(format: "level %2d  %@  board clear after %3.0f s with %3d s to spare", number + 1, place, clear, seconds) + strike
                    + String(format: ", last stone %2.0f s later, slowest step %.1f ms", time - 6 - clear, slowest * 1000))
                return faults
            }
        }
        print("level \(number + 1)  \(game.wonder.name)")
        faults.append(String(format: "not finished after %.0f s: %@, %d tiles left, the wonder %.0f%% done", time, "\(game.phase)", game.board.tilesLeft, game.site.progress * 100))
        return faults
    }
}
