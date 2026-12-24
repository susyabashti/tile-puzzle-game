import Foundation
import Testing
@testable import GameCore

@Suite struct JourneyTests {
    @Test func everyLevelIsWellFormed() {
        for lap in 0...2 {
            for i in 0..<Journey.count {
                let l = Journey.level(i, lap: lap)
                #expect(l.tiles.count == 8 && l.tiles.allSatisfy { $0.count == 8 })
                #expect(l.tiles.joined().reduce(0, +) >= 16)
                #expect(Set(l.keystones.map(\.column)).count == l.keystones.count, "level \(i): one keystone to a column")
                #expect(l.keystones.allSatisfy { (0..<8).contains($0.column) && (4..<8).contains($0.row) })
            }
        }
        #expect(Wonder.allCases.allSatisfy { $0.stages.count == Wonder.levels })
    }

    @Test func theSecondJourneyIsHarder() {
        for i in 0..<Journey.count {
            let a = Journey.level(i), b = Journey.level(i, lap: 1)
            #expect(b.patience < a.patience)
            #expect(b.keystones.count == a.keystones.count + 1)
            #expect(b.tiles.joined().reduce(0, +) >= a.tiles.joined().reduce(0, +))
        }
    }

    /// Plays every level with the first good move it sees, thinking for a moment before each one, and reports how much patience is left.
    @Test(arguments: 0..<49) func everyLevelCanBeBuilt(_ i: Int) {
        let level = Journey.level(i), b = Board(level: level), dt: Float = 1 / 120
        var clock: Float = 0, moves = 0, patience = level.patience, lowest = level.patience, waited: Float = 0
        while !b.isCleared, moves < 500 {
            b.step(dt)
            clock += dt
            patience = min(level.patience, patience - dt)
            for e in b.takeEvents() { if case .tileBroken = e { patience = min(level.patience, patience + level.grace) } }
            lowest = min(lowest, patience)
            waited = b.isSettled ? waited + dt : 0
            if waited > 1.6, let m = b.possibleMove() {
                b.swap(m.0, m.1)
                moves += 1
                waited = 0
            }
        }
        let tiles = level.tiles.joined().reduce(0, +)
        print(String(format: "journey: level %2d, %3d tiles, %3d moves, %3.0f s, patience %3.0f of %3.0f s left, lowest %4.0f, score %d", i + 1, tiles, moves, clock, patience, level.patience, lowest, b.score))
        #expect(b.isCleared, "level \(i + 1): \(b.tilesLeft) tiles left after \(moves) moves")
    }

    @Test func progressIsKept() throws {
        var p = Progress()
        #expect(p.isFresh && p.isOpen(0) && !p.isOpen(1))
        let first = p.finish(0, score: 100), second = p.finish(0, score: 90)
        #expect(first && !second)
        #expect(p.built == 1 && p.best(0) == 100)
        for i in 1..<Journey.count { p.finish(i, score: 10) }
        #expect(p.isComplete && p.points == 100 + 48 * 10 && p.points(for: .giza) == 160)
        #expect(try JSONDecoder().decode(Progress.self, from: JSONEncoder().encode(p)) == p)
        p.setOutAgain()
        #expect(p.lap == 1 && p.built == 0 && p.best(0) == nil && !p.isFresh)
    }
}
