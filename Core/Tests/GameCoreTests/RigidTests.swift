import Foundation
import Testing
@testable import GameCore

@Suite struct RigidTests {
    @Test func aBlockComesToRestOnTheGround() {
        let w = RigidWorld(ground: 0)
        let b = w.add(.block, at: Vec3(0, 3, 3), half: Vec3(repeating: 0.23), turn: Turn(axis: Vec3(1, 2, 0.5), angle: 0.7), spin: Vec3(2, 1, 3))
        for _ in 0..<600 { w.step(1 / 120) }
        #expect(b.isAsleep)
        #expect(abs(b.position.y - 0.23) < 0.02)
    }

    @Test func aTowerStands() {
        let w = RigidWorld(ground: 0)
        let tower = (0..<6).map { w.add(.block, at: Vec3(0, 0.25 + Float($0) * 0.47, 3), half: Vec3(repeating: 0.23)) }
        for _ in 0..<600 { w.step(1 / 120) }
        for (i, b) in tower.enumerated() {
            #expect(abs(b.position.y - (0.23 + Float(i) * 0.46)) < 0.04)
            #expect(abs(b.position.x) < 0.03 && abs(b.position.z - 3) < 0.03)
        }
        let awake = tower.filter { !$0.isAsleep }.count
        #expect(awake == 0)
    }

    @Test func aHeapSettlesAndNothingSinks() {
        let w = RigidWorld(ground: 0)
        var dice = Dice(seed: 3)
        let heap = (0..<40).map { i in
            w.add(.block, at: Vec3(dice.range(-1.2, 1.2), 1 + Float(i) * 0.35, dice.range(2.2, 3.4)), half: Vec3(repeating: 0.23),
                  turn: Turn(axis: Vec3(dice.unit(), dice.unit(), dice.unit()), angle: dice.range(0, 3)))
        }
        for _ in 0..<1800 { w.step(1 / 120) }
        let lowest = heap.map(\.position.y).min()!, highest = heap.map(\.position.y).max()!
        #expect(lowest > 0.17 && highest < 4)
        let asleep = heap.filter { $0.isAsleep }.count
        #expect(asleep > 34)
    }

    @Test func takingABlockAwayWakesThePile() {
        let w = RigidWorld(ground: 0)
        let low = w.add(.block, at: Vec3(0, 0.23, 3), half: Vec3(repeating: 0.23)), high = w.add(.block, at: Vec3(0, 0.70, 3), half: Vec3(repeating: 0.23))
        for _ in 0..<300 { w.step(1 / 120) }
        w.remove(low)
        for _ in 0..<300 { w.step(1 / 120) }
        #expect(abs(high.position.y - 0.23) < 0.03)
    }

    @Test func anImpactKnowsHowBigTheStoneWas() {
        for half in [Vec3(repeating: 0.23), Vec3(0.16, 0.16, 0.05)] {
            let w = RigidWorld(ground: 0), size = 2 * powf(half.x * half.y * half.z, 1 / 3)
            w.add(.shard, at: Vec3(0, 2, 3), half: half)
            for _ in 0..<120 { w.step(1 / 120) }
            let hits = w.takeImpacts()
            #expect(!hits.isEmpty)
            #expect(hits.allSatisfy { abs($0.size - size) < 0.001 && $0.role == .shard })
        }
    }
}
