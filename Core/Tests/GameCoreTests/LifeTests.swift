import Foundation
import Testing
@testable import GameCore

/// Somebody plain: round legs, a kilt like a lampshade, and two things that dangle.
func plainFigure(_ seed: Int, king: Bool = false) -> Figure {
    let thigh = Figure.Leg(y0: 0.90, y1: 0.455, a: [0.079, 0.031], b: [0.114, 0.003], r: (0..<96).map { 0.090 - 0.030 * Float($0 / 12) / 7 })
    let shin = Figure.Leg(y0: 0.52, y1: 0.16, a: [0.116, 0], b: [0.124, -0.024], r: (0..<96).map { 0.058 - 0.020 * Float($0 / 12) / 7 })
    var rest: [Float] = []
    for s in 0..<12 {
        let a = Float(s) / 12 * 2 * .pi
        for (y, wide, deep) in [(0.975, 0.150, 0.115), (0.850, 0.167, 0.122), (0.700, 0.192, 0.125), (0.530, 0.186, 0.122)] as [(Float, Float, Float)] {
            rest += [wide * sin(a), y, 0.035 + deep * cos(a)]
        }
    }
    let soft: [[Float]] = [
        [1, 0, 1.025, 0.12, 1, 0], [2, 0.094, 1.23, 0.12, 1, 1], [2, -0.094, 1.23, 0.12, 1, 1], [5, 0.267, 1.235, -0.065, 1, 2], [8, -0.267, 1.235, -0.065, 1, 2],
        [11, 0.1, 0.716, 0.03, 1, 3], [14, -0.1, 0.716, 0.03, 1, 3], [12, 0.12, 0.372, -0.06, 1, 4], [15, -0.12, 0.372, -0.06, 1, 4],
        [0, 0.06, 0.85, -0.07, 1, 5], [0, -0.06, 0.85, -0.07, 1, 5], [1, 0.126, 1.05, 0.015, 1, 6], [1, -0.126, 1.05, 0.015, 1, 6],
    ]
    let earring = Figure.Swing(parent: 4, pivot: Vec3(0.083, 1.558, 0), down: Vec3(0, -1, 0), length: 0.023, stiff: 0, damp: 0.8, cone: 0.8, off: nil)
    let beads = Figure.Swing(parent: 2, pivot: Vec3(0, 1.43, -0.03), down: unit(Vec3(0, -0.8, 0.6)), length: 0.23, stiff: 0.02, damp: 1.2, cone: 0.45, off: Vec3(0, 0, 1))
    return Figure(seed: seed, king: king, points: soft, legs: .init(thigh: thigh, shin: shin), kilt: .init(rest: rest), swings: [earring, beads])
}

/// One person who does what the test says.
private final class Puppet {
    let figure: Figure, life: Life
    var bones = [Bone](repeating: .zero, count: Skeleton.boneCount)
    var root = Skeleton.Root(at: .zero, yaw: 0, scale: 0.8)
    var doing = Doing(ground: 0)

    init(_ figure: Figure = plainFigure(1)) {
        self.figure = figure
        life = Life(figure)
    }
    func step(_ dt: Float, _ pose: Pose) {
        doing.ground = root.at.y
        bones.withUnsafeMutableBufferPointer { _ = Skeleton.solve(pose, root, girth: figure.girth, into: $0.baseAddress!) }
        bones.withUnsafeBufferPointer { life.step(dt, $0.baseAddress!, doing) }
    }
    func rest(_ i: Int) -> Vec3 { bones[0].point(Vec3(figure.kilt!.rest[i * 3], figure.kilt!.rest[i * 3 + 1], figure.kilt!.rest[i * 3 + 2])) }
    /// Where the kilt is, in the world.
    func cloth(_ i: Int) -> Vec3 {
        let c = life.cloth[i]
        return rest(i) + Vec3(c.x, c.y, c.z)
    }
    /// The furthest that any part of the cloth is stretched, against its length.
    var stretch: Float {
        (0..<48).filter { $0 % 4 > 0 }.map { length(cloth($0) - cloth($0 - 1)) / length(rest($0) - rest($0 - 1)) }.max()!
    }
    /// How deep the cloth is in a leg, in metres, below the groin.
    var depths: [Float] {
        (0..<48).filter { $0 % 4 > 1 }.map { i in
            var worst: Float = 0
            for (bone, leg, side) in [(11, figure.legs.thigh, 1), (12, figure.legs.shin, 1), (14, figure.legs.thigh, -1), (15, figure.legs.shin, -1)] as [(Int, Figure.Leg, Float)] {
                let b = bones[bone], d = cloth(i) - b.t, p = Vec3(dot(b.x, d) / dot(b.x, b.x), dot(b.y, d) / dot(b.y, b.y), dot(b.z, d) / dot(b.z, b.z))
                let t = (leg.y0 - p.y) / (leg.y0 - leg.y1)
                guard t >= 0, t <= 1 else { continue }
                let m = leg.a + (leg.b - leg.a) * t, x = p.x * side - m.x, z = p.z - m.y
                worst = max(worst, mix(leg.r[0], leg.r[95], t) - (x * x + z * z).squareRoot())
            }
            return worst
        }
    }
    var isFinite: Bool {
        (0..<48).allSatisfy { cloth($0).x.isFinite && cloth($0).y.isFinite && cloth($0).z.isFinite }
            && (0..<13).allSatisfy { life.jiggle[$0].x.isFinite && life.jiggle[$0].y.isFinite && life.jiggle[$0].z.isFinite }
            && (0..<life.swingCount).allSatisfy { length(life.swings[$0].t).isFinite && abs(length(life.swings[$0].y) - 0.8) < 0.01 }
    }
}

@Suite struct LifeTests {
    private static let frames: [Float] = [1 / 240, 1 / 120, 1 / 60, 1 / 30, 1 / 20]

    /// Walks a circle at `speed`, body metres per second.
    private func walk(_ p: Puppet, _ seconds: Float, _ dt: Float, speed: Float, rush: Float = 1, each: () -> Void) {
        var phase: Float = 0
        for _ in 0..<Int(seconds / dt) {
            let run = clamp((speed - 1.8) / 0.4), step = dt * rush
            phase += step * Acting.cycleRate(speed, 0, run: run)
            p.root.yaw += 0.7 * step
            p.root.at += Vec3(sin(p.root.yaw), 0, cos(p.root.yaw)) * (speed * 0.8 * step)
            p.step(step, Acting.walk(phase: phase, speed: speed, load: 0, run: run))
            each()
        }
    }

    @Test func aKiltFollowsTheLegs() {
        for dt in Self.frames {
            for (speed, rush) in [(1.25, 1), (2.6, 1), (1.25, 1.45), (2.6, 6)] as [(Float, Float)] {
                let p = Puppet()
                var stretch: Float = 0, depth: Float = 0, inside = 0, all = 0, highest: Float = -1, belt: Float = 0, isFinite = true
                walk(p, 8, dt, speed: speed, rush: rush) {
                    stretch = max(stretch, p.stretch)
                    let d = p.depths
                    depth = max(depth, d.max()!)
                    inside += d.filter { $0 > 0.01 }.count
                    all += d.count
                    isFinite = isFinite && p.isFinite
                    for i in 0..<48 {
                        if i % 4 == 0 { belt = max(belt, length(p.cloth(i) - p.rest(i))) } else { highest = max(highest, p.cloth(i).y - p.rest(i - i % 4).y) }
                    }
                }
                print("life: 1/\(Int((1 / dt).rounded())) s, \(speed) m/s, time x \(rush): stretched \(stretch), up to \(depth * 1000) mm in a leg and \(inside) times of \(all) more than ten, \(highest) above the belt")
                #expect(isFinite)
                #expect(stretch < 1.1)
                if speed < 2 { #expect(depth < 0.002) }
                #expect(inside * 100 < all && depth < 0.05)  // a knee that flies up may get ahead for a moment
                #expect(highest < 0)
                #expect(belt < 1e-5)
            }
        }
    }

    @Test func clothHangsStillOnWhoeverStandsStill() {
        for dt in Self.frames {
            let p = Puppet()
            var last = [Vec3](repeating: .zero, count: 48), fastest: Float = 0, furthest: Float = 0
            for k in 0..<Int(6 / dt) {
                p.step(dt, Pose())
                for i in 0..<48 {
                    let c = p.cloth(i)
                    if Float(k) * dt > 3 { fastest = max(fastest, length(c - last[i]) / dt) }
                    last[i] = c
                    furthest = max(furthest, length(c - p.rest(i)))
                }
            }
            print("life: standing, 1/\(Int((1 / dt).rounded())) s: cloth moves at \(fastest) m/s and hangs up to \(furthest) from where it was cut")
            #expect(fastest < 0.12)  // there is a breeze
            #expect(furthest < 0.11)
        }
    }

    /// Squatting, sitting and lying: over the thighs, and not through the ground.
    @Test func aKiltFitsEveryPose() {
        for way in Acting.Idle.allCases {
            let p = Puppet()
            var stretch: Float = 0, depth: Float = 0, low: Float = 1, fastest: Float = 0, last = [Vec3](repeating: .zero, count: 48)
            for k in 0..<360 {
                p.step(1 / 60, Pose.between(Pose(), Acting.wait(way, Float(k) / 60, 0.4), min(1, Float(k) / 40)))
                stretch = max(stretch, p.stretch)
                if k > 120 { depth = max(depth, p.depths.max()!) }
                for i in 0..<48 {
                    let c = p.cloth(i)
                    low = min(low, c.y)
                    if k > 120, way != .stretch { fastest = max(fastest, length(c - last[i]) * 60) }
                    last[i] = c
                }
            }
            print("life: \(way): stretched \(stretch), \(depth * 1000) mm in a leg, down to \(low), at most \(fastest) m/s")
            #expect(p.isFinite && stretch < 1.1 && low > -0.02)
            #expect(depth < 0.03 && fastest < 0.9)
            if way == .squat {  // the thighs are covered, and the cloth falls between them
                let b = p.bones[11], hem = p.cloth(7) - b.t, down = (p.figure.legs.thigh.y0 - dot(b.y, hem) / dot(b.y, b.y)) / (p.figure.legs.thigh.y0 - p.figure.legs.thigh.y1)
                #expect(down > 0.6 && p.cloth(3).y < p.cloth(7).y - 0.03)
            }
        }
    }

    @Test func whoeverIsSuddenlyElsewhereDoesNotWhip() {
        let p = Puppet()
        walk(p, 2, 1 / 60, speed: 1.2) {}
        p.root.at += Vec3(9, 1, -20)
        p.root.yaw += 2
        var furthest: Float = 0
        for _ in 0..<60 {
            p.step(1 / 60, Pose())
            for i in 0..<48 { furthest = max(furthest, length(p.cloth(i) - p.rest(i))) }
            for i in 0..<13 { furthest = max(furthest, length(Vec3(p.life.jiggle[i].x, p.life.jiggle[i].y, p.life.jiggle[i].z))) }
        }
        #expect(furthest < 0.09)
    }

    @Test func fleshLagsBehindAndComesToRest() {
        let p = Puppet()
        var most: Float = 0
        func size() -> Float { (0..<13).map { length(Vec3(p.life.jiggle[$0].x, p.life.jiggle[$0].y, p.life.jiggle[$0].z)) }.max()! }
        walk(p, 3, 1 / 60, speed: 2.6) { most = max(most, size()) }
        #expect(most > 0.002 && most < 0.0145)
        for _ in 0..<120 { p.step(1 / 60, Pose()) }
        #expect(size() < 0.0005)
    }

    @Test func everybodyBlinksInTheirOwnTime() {
        let people = (0..<12).map { Puppet(plainFigure($0 + 1)) }
        var starts = [[Int]](repeating: [], count: 12), was = [Bool](repeating: false, count: 12)
        for k in 0..<60 * 120 {
            for (i, p) in people.enumerated() {
                // all are startled in the same moment, over and over
                p.doing.mood = k % 600 < 60 ? .stern : nil
                p.step(1 / 60, Pose())
                let isShut = p.life.face.blink > 0.4
                if isShut, !was[i] { starts[i].append(k) }
                was[i] = isShut
            }
        }
        let each = starts.map(\.count)
        var together = 0, pairs = 0
        for i in 0..<12 {
            for j in i + 1..<12 {
                pairs += starts[i].count
                together += starts[i].filter { a in starts[j].contains { abs($0 - a) <= 1 } }.count
            }
        }
        print("life: blinks in two minutes \(each), \(together) of \(pairs) at the same time as somebody else's")
        #expect(each.allSatisfy { $0 > 15 && $0 < 80 })
        #expect(Float(together) / Float(pairs) < 0.05)
    }

    @Test func thereAreNeverMoreThanEightShapes() {
        let p = Puppet()
        var dice = Dice(seed: 4), phase: Float = 0, last = [Float](repeating: 0, count: 24), jump: Float = 0
        for k in 0..<6000 {
            if k % 90 == 0 {
                p.doing.effort = dice.unit()
                p.doing.load = Float(dice.below(2))
                p.doing.hold = p.doing.load
                p.doing.mood = dice.below(3) == 0 ? nil : Life.Mood.allCases[dice.below(11)]
                p.doing.voice = dice.below(3) == 0 ? dice.unit() : 0
                p.doing.grip = p.doing.load > 0 ? .zero : SIMD2(Float(dice.below(2)), Float(dice.below(2)))
                p.doing.sight = Vec3(dice.range(-9, 9), dice.range(-1, 5), 9)
            }
            phase += 0.02
            p.step(1 / 60, Acting.walk(phase: phase, speed: 1.2, load: p.doing.load))
            let t = p.life.targets
            var now = [Float](repeating: 0, count: 24), before = Float.infinity
            for i in 0..<8 {
                #expect(t.weight[i] >= 0 && t.weight[i] <= 1 && t.index[i] < 24)
                if t.weight[i] == 0 { before = 0 } else { #expect(before > 0) }  // no holes
                #expect(t.weight[i] == 0 || now[Int(t.index[i])] == 0)  // nothing twice
                now[Int(t.index[i])] += t.weight[i]
            }
            for i in 2..<24 where i != 3 && i != 4 && k > 0 { jump = max(jump, abs(now[i] - last[i])) }
            last = now
            let e = p.life.eyes, f = p.life.folds
            #expect(abs(e.x) < 0.361 && abs(e.z) < 0.361 && abs(e.y) <= 0.5 && abs(e.w) <= 0.5)
            #expect(f.min() >= 0 && f.max() <= 1 && p.life.wet >= 0 && p.life.wet <= 1)
        }
        print("life: no shape but the lids changes by more than \(jump) in a frame")
        #expect(jump < 0.3)
    }

    @Test func eyesStayOnWhatTheyLookAt() {
        let p = Puppet()
        p.doing.sight = Vec3(0.5, 1.3, 6)
        var on = 0, all = 0
        for k in 0..<1800 {
            var pose = Pose()
            pose.head = Vec3(0, 0.2 * sin(Float(k) * 0.03), 0)
            p.step(1 / 60, pose)
            let b = p.bones[4], a = p.life.eyes.x, y = (p.life.eyes.y + p.life.eyes.w) / 2
            let way = unit(b.x) * (sin(y) * cos(a)) - unit(b.y) * sin(a) + unit(b.z) * (cos(y) * cos(a)), want = unit(p.doing.sight! - b.point(Vec3(0, 1.608, 0.088)))
            all += 1
            if dot(way, want) > cos(0.05) { on += 1 }
        }
        print("life: eyes on the thing for \(on * 100 / all) % of the time while the head turns")
        #expect(on * 100 > all * 35 && on * 100 < all * 97)
    }

    @Test func theSameSeedGivesTheSameLife() {
        let a = Puppet(plainFigure(7)), b = Puppet(plainFigure(7)), c = Puppet(plainFigure(8))
        for p in [a, b, c] { walk(p, 5, 1 / 60, speed: 1.3) {} }
        #expect(a.life.targets.weight == b.life.targets.weight && a.life.targets.index == b.life.targets.index)
        #expect(a.life.eyes == b.life.eyes && a.life.cloth[23] == b.life.cloth[23] && a.life.jiggle[0] == b.life.jiggle[0])
        #expect(a.life.eyes != c.life.eyes)
    }

    @Test func aFigureIsReadFromTheFile() throws {
        let text = """
            {"seed": 3, "king": true, "points": [[1, 0, 1, 0.1, 1, 0]], "kilt": null,
             "legs": {"thigh": {"y0": 0.9, "y1": 0.45, "a": [0.1, 0], "b": [0.1, 0], "r": [0.1]}, "shin": {"y0": 0.5, "y1": 0.1, "a": [0.1, 0], "b": [0.1, 0], "r": [0.1]}},
             "swings": [{"name": "a beard", "parent": 4, "pivot": [0, 1.5, 0.1], "down": [0, -1, 0], "length": 0.1, "stiff": 0.5, "damp": 1, "cone": 0.1, "off": null}]}
            """
        let f = try JSONDecoder().decode(Figure.self, from: Data(text.utf8))
        #expect(f.king && f.kilt == nil && f.swings[0].pivot.y == 1.5 && f.swings[0].off == nil && f.scale == 1)
        // what is missing just does not move
        let p = Puppet(f)
        for _ in 0..<10 { p.step(1 / 60, Pose()) }
        #expect(p.life.cloth[47] == .zero && p.life.jiggle[0] == .zero && p.life.swingCount == 1)
    }

    // MARK: The crew

    private func makeCrew(layer: Int = 0) -> (RigidWorld, Crew) {
        let stones = RigidWorld(ground: -5.55)
        stones.fixed = [Fixed(centre: Vec3(0, -4.95, -0.2), half: Vec3(5.3, 0.6, 0.62))]
        let site = Worksite(layer: layer)
        site.place(centre: Vec3(12, -5.55, -19), turn: 0.25, foot: Vec3(10.6, -5.55, -6.6))
        let crew = Crew(site: site, stones: stones)
        crew.figures = (0..<20).map { plainFigure($0 + 1, king: $0 == 0) }
        crew.isWatchedClosely = true
        return (stones, crew)
    }
    private func run(_ stones: RigidWorld, _ crew: Crew, _ seconds: Float, _ mood: Crew.Mood = .work, each: () -> Void = {}) {
        for _ in 0..<Int(seconds * 60) {
            stones.step(1 / 120)
            stones.step(1 / 120)
            crew.update(1 / 60, mood: mood)
            each()
        }
    }
    private func weight(_ crew: Crew, _ i: Int, _ target: UInt32) -> Float {
        let t = crew.life(i).targets
        return (0..<8).reduce(0) { $0 + (t.index[$1] == target ? t.weight[$1] : 0) }
    }

    private func at(_ b: Bone, _ p: Vec3) -> Vec3 { b.x * p.x + b.y * p.y + b.z * p.z + b.t }

    @Test func handsReachTheLowerEdgesOfEveryStone() {
        var bones = [Bone](repeating: .zero, count: Skeleton.boneCount)
        let root = Skeleton.Root(at: .zero, yaw: 0, scale: 1, tilt: 0)
        for half in [Acting.usual, Vec3(0.2175, 0.264, 0.239), Vec3(0.239, 0.2175, 0.272), Vec3(0.30, 0.25, 0.275), Vec3(0.297, 0.108, 0.297)] {
            let home = Acting.carried(half)
            // the front of the belly is 0.17 before the hips
            #expect(home.z - half.z > 0.17)
            // from the ground right before the feet and a little further off, crooked, and off another stone
            for (from, crooked) in [(Vec3(0, half.y, home.z), Float(0)), (Vec3(0.03, half.y, home.z + 0.20), 0.1), (Vec3(0, half.y + 0.35, home.z + 0.09), -0.1)] {
                for i in 0...20 {
                    let k = Float(i) / 20, block = Acting.Block(at: mix(from, home, k), half: half, turn: Turn(axis: Vec3(0, 1, 0), angle: crooked * (1 - k))), p = Acting.stoop(to: block)
                    _ = bones.withUnsafeMutableBufferPointer { Skeleton.solve(p, root, girth: 1, into: $0.baseAddress!) }
                    let short = max(length(at(bones[7], Skeleton.wrist) - p.leftHand.at), length(at(bones[10], Skeleton.mirrored(Skeleton.wrist)) - p.rightHand.at))
                    #expect(short < 0.008, "\(short) out of reach at \(k) of \(from), \(half)")
                }
            }
        }
    }

    /// Once a stone is in somebody's hands they stay where they are on it, by its lower edges, until it lies in its place.
    @Test func handsNeverSlideAlongAStoneOrLetItHang() {
        let (stones, crew) = makeCrew(layer: 2)
        (crew.site as? Worksite)?.begin(layer: 2, loads: 21)
        for i in 0..<21 { stones.add(.block, at: Vec3(Float(i % 7) - 3, Float(i % 5) - 2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8)) }
        var first: [Int: (left: Vec3, right: Vec3)] = [:], last: [Int: Vec3] = [:], slid: Float = 0, off: Float = 0, jump: Float = 0, frames = 0, story = "", leap = ""
        func look() {
            for w in crew.workers {
                guard let b = w.load, b.isHeld, w.setDown < 0.7 else { first[w.index] = nil; last[w.index] = nil; continue }
                func seen(_ bone: Int, _ rest: Vec3) -> Vec3 { b.turn.undo(at(crew.bones[w.index * Skeleton.boneCount + bone], rest) - b.position) / w.scale }
                let now = (left: seen(7, Skeleton.wrist), right: seen(10, Skeleton.mirrored(Skeleton.wrist)))
                frames += 1
                if let was = last[w.index], length(b.position - was) > jump { (jump, leap) = (length(b.position - was), "worker \(w.index) \(w.task) at \(w.clock), on strike \(w.setDown)") }
                last[w.index] = b.position
                guard let was = first[w.index] else {
                    first[w.index] = now
                    // each hand by a side of the stone, a palm's thickness from it, and both by opposite ones
                    let half = b.half / w.scale
                    for p in [now.left, now.right] {
                        let out = [abs(p.x) - half.x, abs(p.y) - half.y, abs(p.z) - half.z].max()!
                        off = max(off, abs(out - 0.030))
                    }
                    #expect(length(now.left - now.right) > 0.4)
                    continue
                }
                let s = max(length(now.left - was.left), length(now.right - was.right))
                if s > slid { (slid, story) = (s, "worker \(w.index) \(w.task) at \(w.clock), on strike \(w.setDown)") }
            }
        }
        run(stones, crew, 45, each: look)
        run(stones, crew, 6, .strike, each: look)
        run(stones, crew, 45, each: look)
        print("life: hands slid \(slid) m at the most (\(story)) in \(frames) frames, \(off) off the side, stones moved \(jump) m a frame at the most (\(leap))")
        #expect(frames > 3000)
        #expect(slid < 0.003 && off < 0.003)
        #expect(jump < 0.05)
    }

    @Test func facesAndHandsFollowTheWork() {
        let (stones, crew) = makeCrew(layer: 2)
        (crew.site as? Worksite)?.begin(layer: 2, loads: 21)
        for i in 0..<21 { stones.add(.block, at: Vec3(Float(i % 7) - 3, Float(i % 5) - 2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8)) }
        var held = 0, open = 0, strained = 0, climbing = 0, wettest: Float = 0, dressed = 0, slack = 0
        var since = [Int](repeating: 0, count: 20)
        run(stones, crew, 100) {
            for w in crew.workers {
                let isHeld = w.load?.isHeld == true
                since[w.index] = isHeld ? since[w.index] + 1 : 0
                if since[w.index] > 3, w.setDown == 0 {
                    held += 1
                    if min(weight(crew, w.index, 22), weight(crew, w.index, 23)) < 0.9 { open += 1 }
                }
                if w.task == .haul, w.isMoving, w.at.y > -5.4 {
                    climbing += 1
                    if weight(crew, w.index, 5) + weight(crew, w.index, 6) + weight(crew, w.index, 7) > 0.4 { strained += 1 }
                }
                if w.mason != nil, w.task == .dress, w.clock > 0.5 {
                    dressed += 1
                    if min(weight(crew, w.index, 20), weight(crew, w.index, 21)) < 0.9 { slack += 1 }
                }
                wettest = max(wettest, crew.life(w.index).wet)
            }
            #expect(min(weight(crew, 0, 20), weight(crew, 0, 21)) > 0.9)  // crook and flail
        }
        print("life: strained for \(strained) of \(climbing) frames on the ramp, hands open for \(open) of \(held), \(slack) of \(dressed) at the chisel, the wettest \(wettest)")
        #expect(held > 1000 && open == 0)
        #expect(climbing > 300 && strained * 10 > climbing * 8)
        #expect(dressed > 60 && slack == 0)
        #expect(wettest > 0.25)
        run(stones, crew, 150)
        let wet = (0..<18).map { crew.life($0).wet }.max()!
        print("life: long after the wettest \(wet)")
        #expect(wet < 0.1)
    }

    @Test func aStrikeAFeastAndASurpriseShowInTheFaces() {
        let (stones, crew) = makeCrew()
        run(stones, crew, 3)
        crew.lookUp()
        run(stones, crew, 0.75)
        #expect((1..<15).filter { weight(crew, $0, 14) > 0.4 }.count > 11)
        #expect(weight(crew, 0, 14) == 0)
        run(stones, crew, 3)
        run(stones, crew, 5, .strike)
        #expect((0..<15).filter { weight(crew, $0, 13) > 0.6 }.count == 14)  // and one who does not mind any more
        let patient = (0..<15).filter { weight(crew, $0, 0) > 0.7 && weight(crew, $0, 8) > 0.5 }
        #expect(patient.count == 1)
        #expect(crew.count == 20 && crew.life(18).targets.weight[0] > 0)
        crew.reset()
        run(stones, crew, 1)
        run(stones, crew, 2, .cheer)
        #expect((1..<15).allSatisfy { weight(crew, $0, 11) > 0.6 } && weight(crew, 0, 10) > 0.6)
    }

    @Test func thoseFarAwayKeepStill() {
        let (stones, crew) = makeCrew()
        crew.isWatchedClosely = false
        run(stones, crew, 4) {
            for i in 0..<18 where crew.place(i).z < -8 {
                #expect(weight(crew, i, 0) == 0 && crew.life(i).cloth[23] == .zero && crew.life(i).jiggle[0] == .zero)
            }
        }
        #expect(weight(crew, 16, 20) > 0.9)  // the chisel stays in the hand all the same
        #expect(crew.life(1).cloth[23] != .zero)
    }

    @Test func withoutFiguresNobodyIsAnimated() {
        let (stones, crew) = makeCrew()
        run(stones, crew, 1)
        crew.figures = []
        run(stones, crew, 1)
        for i in 0..<18 { #expect(crew.life(i).targets.weight == .zero && crew.life(i).cloth[23] == .zero && crew.life(i).swingCount == 0) }
    }
}
