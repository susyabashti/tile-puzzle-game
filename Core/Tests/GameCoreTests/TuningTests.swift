import Dispatch
import Foundation
import Testing
@testable import GameCore

/// Not a test of anything: measures how many moves every level takes, to decide how patient the workers should be.
/// `TUNE=1 swift test -c release -Xswiftc -enable-testing --filter TuningTests`
@Suite struct TuningTests {
    @Test(.enabled(if: ProcessInfo.processInfo.environment["TUNE"] != nil)) func movesPerLevel() {
        let games = 24
        final class Results: @unchecked Sendable {
            private let lock = NSLock()
            private(set) var moves = [[Int]](repeating: [], count: Journey.count * 2)
            private(set) var motion = [Float](repeating: 0, count: Journey.count * 2)
            func add(_ level: Int, _ n: Int, _ seconds: Float) { lock.withLock { moves[level].append(n); motion[level] += seconds } }
        }
        let results = Results()
        DispatchQueue.concurrentPerform(iterations: Journey.count * 2 * games) { k in
            let i = k / games
            var level = Journey.level(i % Journey.count, lap: i / Journey.count)
            level.seed = UInt64(k) &* 7919 + 13
            let b = Board(level: level)
            var moves = 0, clock: Float = 0
            while !b.isCleared, moves < 400, clock < 3000 {
                b.step(1 / 120)
                clock += 1 / 120
                if b.isSettled, let m = b.possibleMove() {
                    b.swap(m.0, m.1)
                    moves += 1
                }
            }
            results.add(i, moves, clock)
        }
        for i in 0..<Journey.count * 2 {
            let m = results.moves[i].sorted(), level = Journey.level(i % Journey.count, lap: i / Journey.count), all = m.reduce(0, +)
            print(String(format: "tune: lap %d level %2d, %3d tiles, %d keystones, moves median %3d, 80%% %3d, worst %3d, %.2f s of motion a move",
                i / Journey.count, i % Journey.count + 1, level.tiles.joined().reduce(0, +), level.keystones.count, m[games / 2], m[games * 4 / 5], m[games - 1], results.motion[i] / Float(max(all, 1))))
        }
    }
}
