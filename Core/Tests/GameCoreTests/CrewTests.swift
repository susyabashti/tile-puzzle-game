import Foundation
import Testing
@testable import GameCore

@Suite struct CrewTests {
    private func makeSite(_ layer: Int = 0) -> (RigidWorld, Worksite, Crew) {
        let stones = RigidWorld(ground: -5.55)
        stones.fixed = [Fixed(centre: Vec3(0, -4.95, -0.2), half: Vec3(5.3, 0.6, 0.62))]
        let site = Worksite(layer: layer)
        site.place(centre: Vec3(12, -5.55, -19), turn: 0.25, foot: Vec3(10.6, -5.55, -6.6))
        return (stones, site, Crew(site: site, stones: stones))
    }
    private func run(_ stones: RigidWorld, _ crew: Crew, _ seconds: Float, _ mood: Crew.Mood = .work, each: () -> Void = {}) {
        for i in 0..<Int(seconds * 60) {
            stones.step(1 / 120)
            stones.step(1 / 120)
            crew.update(1 / 60, mood: mood)
            if i % 6 == 0 { each() }
        }
    }

    @Test func nobodyWorksWithoutStones() {
        let (stones, site, crew) = makeSite()
        run(stones, crew, 30)
        #expect(site.laid == 0)
        let idle = crew.workers.filter { $0.task == .rest && $0.load == nil }.count
        #expect(idle == crew.count)
    }

    @Test func everyStoneThatFallsIsCarriedAndLaid() {
        let (stones, site, crew) = makeSite()
        var dice = Dice(seed: 5)
        var made = 0, handled = 0
        func drop(_ n: Int) {
            for _ in 0..<n {
                stones.add(.block, at: Vec3(dice.range(-3.5, 3.5), dice.range(-3, 3), 0.42), half: Vec3(0.24, 0.20, 0.22), velocity: Vec3(dice.range(-1, 1), 2, 3.8))
                made += 1
            }
        }
        drop(12)
        run(stones, crew, 20) { handled += crew.takeEvents().filter { if case .laid = $0 { return true } else { return false } }.count }
        drop(20)
        stones.add(.keystone, at: Vec3(-1, 0, 1.1), half: Vec3(0.29, 0.29, 0.11), velocity: Vec3(0, 0, 0.5)).tag = 4
        made += 1
        var clock: Float = 0, story = ""
        while site.laid < made, clock < 170 {
            run(stones, crew, 5) { handled += crew.takeEvents().filter { if case .laid = $0 { return true } else { return false } }.count }
            clock += 5
            story += " \(Int(clock))s:\(site.laid)/\(crew.waiting)"
        }
        handled += crew.takeEvents().filter { if case .laid = $0 { return true } else { return false } }.count  // the very last one
        print("crew: laid and still loose" + story)
        for b in stones.bodies where !b.isHeld && b.role != .shard { print("crew: left over \(b.role) at \(b.position) asleep \(b.isAsleep)") }
        for w in crew.workers where w.load != nil {
            print("crew: worker \(w.index) \(w.task) step \(w.step) of \(w.path.count) at \(w.at) slot \(w.slot ?? -1) \(w.load!.role)")
        }
        #expect(site.laid == made)
        #expect(handled == made)
        #expect(crew.waiting == 0)
        let honoured = site.slots.filter { $0.keystone == 4 && $0.isLaid && $0.isFront }.count
        #expect(honoured == 1)
    }

    @Test func fewBlocksStillFinishTheirLevel() {
        for (layer, blocks) in [(0, 30), (2, 50), (6, 29)] {
            let (stones, site, crew) = makeSite()
            site.begin(layer: layer, loads: blocks)
            #expect(site.loads == blocks)
            for i in 0..<blocks {
                stones.add(.block, at: Vec3(Float(i % 7) - 3, Float(i % 5) - 2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8))
                run(stones, crew, 0.8)
            }
            var clock = 0
            while site.laid < site.total, clock < 34 {
                run(stones, crew, 5)
                clock += 1
            }
            print("crew: layer \(layer), \(site.laid) of \(site.total) stones from \(site.loadsLaid) of \(blocks) blocks after \(clock * 5) more seconds, \(crew.waiting) lying about")
            #expect(site.laid == site.total)
            #expect(site.loadsLaid == blocks)
        }
    }

    @Test func nobodyWalksThroughTheGroundOrFlies() {
        let (stones, site, crew) = makeSite(2)
        for i in 0..<30 { stones.add(.block, at: Vec3(Float(i % 7) - 3, Float(i % 5) - 2, 0.42), half: Vec3(0.24, 0.20, 0.22), velocity: Vec3(0, 1, 3.8)) }
        let top = Worksite.floor(Worksite.layers[2].upperBound) + site.centre.y + 0.01
        var worst: Float = 0, highest: Float = -100
        run(stones, crew, 60) {
            for i in 0..<crew.count { worst = min(worst, crew.place(i).y - site.centre.y); highest = max(highest, crew.place(i).y) }
        }
        #expect(worst > -0.01)
        #expect(highest <= top)
        #expect(site.laid > 5)
    }

    /// People keep a distance: on the ramp, at the pile and on the way home.
    @Test func nobodyWalksThroughAnybody() {
        // the last one in a narrow window, where everybody rests close together
        for (layer, half) in [(0, Float(10)), (2, 10), (5, 10), (3, 6)] {
            let (stones, site, crew) = makeSite(layer)
            site.begin(layer: layer, loads: 25)
            crew.fit(halfWidth: half)
            var touching = 0, seen = 0, worst = "", longest = 0
            var runs: [Int: Int] = [:]
            func look() {
                for i in 0..<crew.count {
                    for j in i + 1..<crew.count {
                        let a = crew.workers[i], b = crew.workers[j], d = a.at - b.at, key = i * 100 + j
                        seen += 1
                        guard length(Vec3(d.x, 0, d.z)) < 0.27, abs(d.y) < 0.6 else { runs[key] = 0; continue }
                        touching += 1
                        runs[key, default: 0] += 1
                        if runs[key]! > longest {
                            longest = runs[key]!
                            worst = "\(a.index) \(a.task) and \(b.index) \(b.task) at \(a.at)"
                        }
                    }
                }
            }
            for i in 0..<25 {
                stones.add(.block, at: Vec3(Float(i % 7) - 3, Float(i % 5) - 2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8))
                run(stones, crew, 1.5, each: look)
            }
            run(stones, crew, 110, each: look)
            // looked at ten times a second
            print("crew: layer \(layer), \(Float(touching) / 10) seconds of touching, the longest \(Float(longest) / 10): \(worst)")
            #expect(longest < 15)
            let home = crew.workers.filter { $0.mason == nil && $0.task == .rest }.count
            #expect(home >= 14)
        }
    }

    /// What a viewer sees: no gliding sideways, no jerks, no stop and go, and feet that keep up with the body.
    @Test func everybodyWalksSmoothly() {
        for layer in [0, 5] {
            let (stones, site, crew) = makeSite(layer)
            site.begin(layer: layer, loads: 30)
            crew.fit(halfWidth: 10)
            let n = crew.workers.count
            var last = crew.places, before = [Vec3](repeating: .zero, count: n), isFast = [Bool](repeating: false, count: n)
            var steps = 0, gliding = 0, jerks = 0, stops = 0, pressing = 0, slipping = 0
            var way: Float = 0, mostSideways: Float = 0, mostChange: Float = 0, mostSpin: Float = 0
            for i in 0..<120 * 60 {
                if i % 90 == 0, i / 90 < 30 {
                    let k = i / 90
                    stones.add(.block, at: Vec3(Float(k % 7) - 3, Float(k % 5) - 2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8))
                }
                stones.step(1 / 120)
                stones.step(1 / 120)
                let turns = crew.workers.map(\.turn)
                crew.update(1 / 60, mood: .work)
                for (k, w) in crew.workers.enumerated() {
                    let d = w.at - last[k], v = Vec3(d.x, 0, d.z) * 60, speed = length(v), change = length(v - before[k]) * 60
                    let sideways = abs(v.x * cos(turns[k]) - v.z * sin(turns[k]))
                    last[k] = w.at
                    before[k] = v
                    mostChange = max(mostChange, change)
                    mostSpin = max(mostSpin, abs(w.spin))
                    if change > 8 { jerks += 1 }
                    if w.speed > 0.6 { isFast[k] = true }
                    if w.speed < 0.15, isFast[k] {
                        if crew.isUnderWay(w) { stops += 1 }
                        isFast[k] = false
                    }
                    guard speed > 0.1 else { continue }
                    steps += 1
                    way += speed / 60
                    mostSideways = max(mostSideways, sideways)
                    if sideways > 0.45 { gliding += 1 }
                    if abs(w.speed - speed) > 0.3 { slipping += 1 }
                    // nobody jogs on somebody's heels
                    guard w.speed > 1.7 else { continue }
                    let ahead = Vec3(sin(w.turn), 0, cos(w.turn))
                    for o in crew.workers where o !== w && abs(o.at.y - w.at.y) < 0.6 {
                        let to = Vec3(o.at.x - w.at.x, 0, o.at.z - w.at.z), l = length(to)
                        if l < 0.6, dot(to, ahead) > 0.8 * l, dot(o.velocity, w.velocity) > 0 { pressing += 1 }
                    }
                }
            }
            let part = 100 / Float(max(steps, 1))
            print("crew: smooth \(layer), \(way) m walked, \(stops) stops on the way, most sideways \(mostSideways) and too much of it for \(Float(gliding) * part) %, most change \(mostChange) and too much for \(Float(jerks) * part) %, feet out of step for \(Float(slipping) * part) %, most spin \(mostSpin), on somebody's heels \(Float(pressing) / 60) s")
            #expect(way > 500)
            #expect(Float(gliding) * part < 0.5)
            #expect(mostSideways < 1.2)
            #expect(Float(jerks) * part < 0.5)
            #expect(Float(slipping) * part < 3)
            #expect(Float(stops) < way * 0.03)
            #expect(mostSpin < 3.5)
            #expect(pressing < 120)
        }
    }

    /// A stone that comes to lie at the pharaoh's feet: he steps out of its way, nobody pushes it into him, and he goes back.
    @Test func thePharaohKeepsClearOfTheStones() {
        let (stones, site, crew) = makeSite()
        crew.fit(halfWidth: 10)
        let king = crew.workers[0], home = king.home
        #expect(king.isForeman)
        for (x, z) in [(Float(0.25), Float(0.1)), (-0.5, 0.3), (0.7, -0.5)] {
            stones.add(.block, at: home + Vec3(x, 0.4, z), half: Vec3(0.21, 0.174, 0.19), velocity: .zero)
        }
        var closest: Float = .infinity, held: Float = .infinity, clock: Float = 0
        run(stones, crew, 60) {
            clock += 0.1
            for b in stones.bodies where b.role != .shard && b.position.y < king.at.y + 1.6 {
                let l = length(Vec3(b.position.x - king.at.x, 0, b.position.z - king.at.z))
                if b.isHeld { held = min(held, l) } else if clock > 4 { closest = min(closest, l) }
            }
        }
        print("crew: the pharaoh, no stone on the ground closer than \(closest) after four seconds, none in anybody's hands closer than \(held), \(length(king.at - home)) from his place, \(site.laid) laid")
        #expect(closest > 0.5 && held > 0.38)
        #expect(length(king.at - home) < 0.3)
        #expect(site.laid == 3)
    }

    @Test func aStrikePutsTheBlocksDownAndWorkGoesOnAfter() {
        let (stones, site, crew) = makeSite()
        for i in 0..<10 { stones.add(.block, at: Vec3(Float(i) * 0.7 - 3, -2, 0.42), half: Vec3(0.24, 0.20, 0.22), velocity: Vec3(0, 1, 3.8)) }
        run(stones, crew, 9)
        let before = site.laid
        run(stones, crew, 10, .strike)
        #expect(site.laid == before)
        run(stones, crew, 80)
        #expect(site.laid == 10)
    }

    @Test func theCapstoneGoesOnTop() {
        let (stones, site, crew) = makeSite(6)
        for i in site.plan { site.lay(i) }
        run(stones, crew, 8)
        stones.add(.capstone, at: Vec3(0, -2, 0.9), half: Vec3(0.226, 0.153, 0.226), velocity: Vec3(0.4, 3, 3), spin: Vec3(0, 1.5, 0))
        var clock = 0
        while !site.hasCapstone, clock < 60 {
            run(stones, crew, 1)
            clock += 1
        }
        print("crew: the capstone was up after \(clock) s")
        #expect(site.hasCapstone && !crew.isBusy)

        // the last ones come down before the ramp goes, or the last few steps along with it, and everybody gathers in front of the wonder
        crew.celebrate(true)
        var down: Float = 0, highest: Float = 0
        while !crew.isDown, down < 12 {
            run(stones, crew, 0.1, .cheer)
            down += 0.1
        }
        site.finish()
        run(stones, crew, 2.6, .cheer)
        run(stones, crew, max(1, 8.4 - down), .cheer) { highest = max(highest, (crew.places.map(\.y).max() ?? 0) + 5.55) }
        let last = crew.places.map(\.z).max() ?? 0
        print("crew: all down after \(down) s, once the ramp is gone nobody is higher than \(highest), and after 11 s all stand behind \(last)")
        #expect(down < 8 && highest < 0.1 && last < -5)
    }

    /// Somebody faints, two bearers come with a stretcher, and everybody else stays clear of them.
    @Test func whoeverFaintsIsCarriedOff() {
        let (stones, _, crew) = makeSite()
        crew.fit(halfWidth: 10)
        for i in 0..<14 { stones.add(.block, at: Vec3(Float(i % 7) - 3, -2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8)) }
        run(stones, crew, 7)
        var fell = 0, met = 0, inTheWay = 0, inStones = 0, story = "", seconds = 0, nearest: Float = .infinity
        for _ in 0..<18 {  // the further to the left somebody faints, the longer the way out
            run(stones, crew, 1, .strike) {
                for e in crew.takeEvents() { if case .fainted = e { fell += 1 } }
                guard crew.count == crew.workers.count + 2 else { return }
                if seconds > 2 {
                    for w in crew.workers where w.mason == nil && w.at.y < -5.5 && w.at.x < 11 {
                        inStones += stones.bodies.filter { b in
                            b.role != .shard && b !== w.load && b.position.y < -5.0 && length(Vec3(b.position.x - w.at.x, 0, b.position.z - w.at.z)) < 0.33
                        }.count
                    }
                }
                if let s = crew.props.first(where: { $0.tool == .stretcher })?.at, s.y < -5.3 {
                    inTheWay += stones.bodies.filter { $0.role != .shard && abs($0.position.x - s.x) < 1.55 && abs($0.position.z - s.z) < 0.40 && $0.position.y < -5.0 }.count
                }
                for i in crew.workers.count..<crew.count {
                    // while they come with the stretcher, one of them passes all along the body
                    if let lies = crew.lying, let s = crew.props.first(where: { $0.tool == .stretcher })?.at, s.y > -4.95 {
                        let p = crew.place(i), x = min(max(p.x, min(lies.feet.x, lies.head.x)), max(lies.feet.x, lies.head.x))
                        nearest = min(nearest, length(Vec3(p.x - x, 0, p.z - lies.feet.z)))
                    }
                    for w in crew.workers where w.mason == nil && w.at.y < -5.5 && length(w.at - crew.place(i)) < 0.30 { met += 1; story += " \(w.index)" }
                }
            }
            seconds += 1
            if let p = crew.props.first(where: { $0.tool == .stretcher }) { story += " \(seconds)s:\(p.at.x)" }
        }
        print("crew: the stretcher" + story + ", bearers ran into \(met), stones under it \(inTheWay), no closer than \(nearest) to whoever lies there, \(Float(inStones) / 10) s of somebody standing in a stone")
        #expect(inStones < 20)
        #expect(nearest > 0.55)
        #expect(fell == 1)
        #expect(!crew.props.contains { $0.tool == .stretcher })
        #expect(met < 12)
        #expect(inTheWay < 40)
        let gone = crew.workers.filter { $0.at.x > 11 && $0.at.z > 0 }.count
        #expect(gone == 1)
        crew.reset()
        run(stones, crew, 1)
        #expect(crew.count == crew.workers.count && crew.workers.allSatisfy { $0.at.x < 11 || $0.mason != nil })
    }

    /// Whenever the strike comes, somebody is in the right place to faint, and nobody walks through a stone to fetch them.
    @Test func somebodyAlwaysFaints() {
        var fell = 0, tries = 0, watchers = 0, bearers = 0, inside = 0, story = ""
        for (layer, seconds) in [(0, 10), (0, 14), (0, 30), (3, 12), (3, 20), (3, 30), (5, 17), (5, 30), (5, 45)] {
            let (stones, site, crew) = makeSite(layer)
            site.begin(layer: layer, loads: 30)
            crew.fit(halfWidth: 10)
            for i in 0..<seconds {
                if i < 30 { stones.add(.block, at: Vec3(Float(i % 7) - 3, Float(i % 5) - 2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8)) }
                run(stones, crew, 1)
            }
            _ = crew.takeEvents()
            // some blocks are still in the air when patience runs out
            for i in 0..<5 { stones.add(.block, at: Vec3(Float(i) * 1.5 - 2, Float(i % 3) - 2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8)) }
            var has = false, clock = 0
            run(stones, crew, 12, .strike) {
                clock += 1
                for e in crew.takeEvents() { if case .fainted = e { has = true } }
                guard clock > 20 else { return }
                if let l = crew.lying, clock > 14 {
                    for b in stones.bodies where b.role != .shard && b.position.y < -5.0 && abs(b.position.z - l.feet.z) < 0.25
                        && b.position.x > min(l.feet.x, l.head.x) && b.position.x < max(l.feet.x, l.head.x) {
                        inside += 1
                        if inside % 5 == 1 { story += " [\(layer)/\(seconds) s: \(clock) \(b.isHeld ? "held" : "loose") in the body, \(b.position) and feet \(l.feet), head \(l.head)]" }
                    }
                }
                for i in 1..<crew.count {
                    let p = crew.place(i)
                    guard p.y < -5.5, i >= crew.workers.count || crew.workers[i].mason == nil else { continue }
                    let block = stones.bodies.first { b in
                        b.role != .shard && b.position.y < -5.0 && (i >= crew.workers.count || b !== crew.workers[i].load) && length(Vec3(b.position.x - p.x, 0, b.position.z - p.z)) < 0.30
                    }
                    if let block {
                        if i < crew.workers.count { watchers += 1 } else {
                            bearers += 1
                            if bearers % 3 == 1 { story += " [\(layer)/\(seconds) s: \(clock) \(crew.rescue!.stage) bearer \(i - crew.workers.count) at \(p.x), \(p.z), \(block.isHeld ? "held" : "loose") by \(crew.workers.firstIndex { $0.load === block } ?? -1) at \(block.position) with \(block.velocity), fallen \(crew.rescue!.patient.at)]" }
                        }
                    }
                }
            }
            tries += 1
            if has { fell += 1 } else { story += " none in layer \(layer) after \(seconds) s" }
        }
        print("crew: \(fell) of \(tries) strikes with somebody who faints\(story), \(Float(watchers) / 10) s of watchers in stones, \(Float(bearers) / 10) s of bearers, \(Float(inside) / 10) s of a stone in whoever lies there")
        #expect(fell >= tries - 1)
        #expect(watchers < 40 && bearers < 20 && inside < 10)
    }

    @Test func limbsKeepTheirLength() {
        var bones = [Bone](repeating: .zero, count: Skeleton.boneCount)
        for i in 0..<200 {
            let p = Acting.walk(phase: Float(i) * 0.07, speed: Float(i % 7) * 0.5, load: i % 2 == 0 ? 0 : 1, run: i % 2 == 0 ? Float(i % 3) / 2 : 0)
            bones.withUnsafeMutableBufferPointer { _ = Skeleton.solve(p, .init(at: .zero, yaw: 0.4, scale: 1), girth: 1, into: $0.baseAddress!) }
            for b in bones {
                #expect(abs(length(b.x) - 1) < 0.01 && abs(length(b.y) - 1) < 0.01 && abs(length(b.z) - 1) < 0.01)
                #expect(abs(dot(cross(b.x, b.y), b.z) - 1) < 0.02)
            }
        }
    }
}
