import Foundation

/// When patience runs out somebody always faints, and two friends come running with a stretcher to carry them off.
final class Rescue {
    enum Stage: Int { case coming, setting, walkingRound, moving, walkingBack, raising, leaving, over }

    let patient: Crew.Worker
    /// In the order in which they come: the first holds the poles behind the back, the second in front.
    let bearers: [Crew.Worker]
    private(set) var stage = Stage.coming
    private var clock: Float = 0
    /// Time within the stage, 0...1.
    private var u: Float = 0
    private let ground: Float, edge: Float
    /// Which way the head falls: -1 is left, 1 is right.
    let head: Float
    /// Where the patient lies down, and where the stretcher is put down in front of them.
    private let feet: Vec3
    private let spot: Vec3
    /// The middle of the stretcher, at the height of its poles.
    private(set) var stretcher: Vec3
    /// How far the patient has tipped over.
    private(set) var tilt: Float = 0
    private var speed: Float = 0
    private var hasLanded = false
    var isOver: Bool { stage == .over }
    /// The patient on the ground, from the feet to the head, once down and until carried off.
    var lying: (feet: Vec3, head: Vec3)? {
        guard tilt > 1.2, stage.rawValue < Stage.moving.rawValue || (stage == .moving && u < 0.45) else { return nil }
        return (feet, feet + Vec3(head * Self.tall, 0, 0))
    }

    private static let arm: Float = 1.15, tall: Float = 1.42
    /// From the middle of whoever lies there to the middle of the stretcher beside them: nobody steps on anybody.
    private static let beside: Float = 0.62
    private static let high: Float = 0.64, low: Float = 0.17
    private static let faintsAt: Float = 0.7, falls: Float = 0.55, comeAt: Float = 0.85
    private static let gripAt: Float = 0.10
    /// No stone is pushed further back than this, or it would go into the lowest step of the temple.
    private static let step: Float = 1.42

    /// Picks whoever can be seen best and has room to lie down. Nobody down in front: no rescue.
    init?(among workers: [Crew.Worker], stones: [Body], ground: Float, edge: Float) {
        var best: (cost: Float, who: Crew.Worker, head: Float)?
        for w in workers where !w.isForeman && w.mason == nil && w.slot == nil && w.at.y < ground + 0.02 && w.at.x > -4 && w.at.x < edge - 0.5 {
            for s in [Float(1), -1] {
                let middle = w.at.x + s * Self.tall / 2, lane = w.at.z + Self.beside
                // before the temple there has to be room behind them for the bearers; beside it there is room everywhere
                guard w.at.z > (middle - Self.arm > 5.9 ? -1.5 : 1.7) else { continue }
                // the further to the left, the longer the way for everybody; and the stretcher has to be seen in front of them
                var cost = abs(middle - 4.6) * (middle < 4.6 ? 1.8 : 1) + (w.load == nil ? 0 : w.load!.isHeld ? 9 : 1.5) + max(0, lane - 5) * 4 + max(0, 2.2 - w.at.z) * 1.5
                if w.load?.isHeld == true, sin(w.turn) * s > 0 { cost += 3 }  // nobody falls onto the own block
                for b in stones where b.role != .shard && b.position.y < ground + 1 {
                    let x = b.position.x, z = b.position.z
                    if abs(z - w.at.z) < 0.45, abs(x - middle) < 0.95, b !== w.load { cost += b.isHeld ? 6 : 3 }
                    if abs(z - lane) < 0.5, x > middle - 1.4 { cost += 2 }
                    if z < w.at.z - 0.1, z > w.at.z - 0.9, abs(x - middle) < Self.arm + 0.4 { cost += 1 }
                }
                if cost < best?.cost ?? .infinity { best = (cost, w, s) }
            }
        }
        guard let best else { return nil }
        patient = best.who
        head = best.head
        self.ground = ground
        self.edge = max(edge, best.who.at.x + 3) + 2
        feet = Vec3(patient.at.x, ground, patient.at.z)
        spot = Vec3(feet.x + head * Self.tall / 2, ground, feet.z + Self.beside)
        stretcher = Vec3(self.edge + Self.arm, ground + Self.high, spot.z)
        let start = self.edge, lane = spot.z
        bearers = (0..<2).map { i in
            let w = Crew.Worker(workers.count + i, mason: nil, home: Vec3(start + Float(i) * 2 * Self.arm, ground, lane))
            w.turn = -.pi / 2
            w.facing = w.turn
            return w
        }
        patient.facing = -head * .pi / 2
        patient.isMoving = false
    }

    // MARK: Time

    /// Moves everybody on. Returns the place where the patient hits the ground, at that moment.
    func update(_ dt: Float) -> Vec3? {
        clock += dt
        let landed = faint()
        for w in bearers { w.isMoving = false }
        switch stage {
        case .coming:
            guard clock > Self.comeAt else { break }
            let left = stretcher.x - spot.x
            speed = min(speed + 9 * dt, 3.5, (2 * 4.5 * max(left, 0)).squareRoot() + 0.15)
            slide(-min(speed * dt, left), dt)
            if left <= speed * dt + 0.001 { next() }
        case .setting:
            u = min(1, u + dt / 0.75)
            stretcher.y = ground + mix(Self.high, Self.low, u < 0.5 ? bend : 1)
            if u >= 1 { next() }
        case .walkingRound:
            let there = bearers.indices.map { walk(bearers[$0], to: [outside($0), behind($0)], dt) }
            if there.allSatisfy({ $0 }) {
                for w in bearers { w.facing = 0 }
                next()
            }
        case .moving:
            u = min(1, u + dt / 2.5)
            let k = shift
            for (i, w) in bearers.enumerated() { w.at.z = behind(i).z + k * Self.across }
            patient.at.z = feet.z + k * Self.beside
            patient.at.y = max(ground + (lifted.y - Self.gripAt) * patient.scale * grip, ground + k * Self.low)
            if u >= 1 { next() }
        case .walkingBack:
            let there = bearers.indices.map { walk(bearers[$0], to: [atPoles($0)], dt) }
            if there.allSatisfy({ $0 }) {
                for w in bearers { w.facing = .pi / 2 }
                next()
            }
        case .raising:
            u = min(1, u + dt / 1.1)
            stretcher.y = ground + mix(Self.high, Self.low, u < 0.5 ? 1 : bend)
            speed = 0
            if u >= 1 { next() }
        case .leaving:
            speed = min(speed + 2.0 * dt, 1.75)
            slide(speed * dt, dt)
            if stretcher.x > edge + 2 { next() }
        case .over: break
        }
        if stage == .raising || stage == .leaving || stage == .over { patient.at.y = stretcher.y + 0.012 * abs(sin(bearers[0].phase * 2 * .pi)) * min(speed, 1) }
        return landed ? feet + Vec3(head * 0.9, 0, 0) : nil
    }
    private func next() {
        stage = Stage(rawValue: stage.rawValue + 1) ?? .over
        u = 0
        for w in bearers { w.step = 0 }
    }
    /// Down to the ground and up again.
    private var bend: Float { smooth(0, 0.5, u) * smooth(1, 0.55, u) }
    /// How far the patient has been moved over to the stretcher.
    private var shift: Float { smooth(0.38, 0.70, u) }
    /// How far the bearers go with them, one step with each foot.
    private static let across: Float = beside - 0.06
    private var grip: Float { u > 0.25 && u < 0.86 ? 1 : 0 }
    private var liftAt: Float {
        if u < 0.25 { return u / 0.25 * 0.5 }
        if u > 0.86 { return 0.5 * (1 - (u - 0.86) / 0.14) }
        return 0.5 + 0.20 * smooth(0.25, 0.42, u) * smooth(0.86, 0.68, u)
    }
    private var lifted: (pose: Pose, y: Float, z: Float) { Acting.scoop(liftAt, height: Self.gripAt, reach: 0.5, wide: 0.42) }

    private func faint() -> Bool {
        let t = (clock - Self.faintsAt) / Self.falls
        if t < 1 {
            tilt = t > 0 ? .pi / 2 * t * t : 0
            return false
        }
        let b = clamp((t - 1) * 2.4)
        tilt = .pi / 2 - 0.36 * b * (1 - b) * (1 - b)
        defer { hasLanded = true }
        return !hasLanded
    }
    /// The stretcher and those who carry it move together.
    private func slide(_ x: Float, _ dt: Float) {
        stretcher.x += x
        for (i, w) in bearers.enumerated() {
            w.at.x = stretcher.x + (i == 0 ? -Self.arm : Self.arm)
            w.speed = speed
            w.isMoving = speed > 0.05
        }
        if stage == .leaving { patient.at.x = stretcher.x - head * Self.tall / 2 }
    }
    private func walk(_ w: Crew.Worker, to path: [Vec3], _ dt: Float) -> Bool {
        guard w.step < path.count else { return true }
        let d = path[w.step] - w.at, l = length(Vec3(d.x, 0, d.z))
        w.speed = min(w.speed + 7 * dt, 1.7, (7 * l).squareRoot() + 0.3)
        w.isMoving = true
        if l < max(w.speed * dt, 0.02) {
            w.at = path[w.step]
            w.step += 1
            return w.step >= path.count
        }
        w.facing = atan2(d.x, d.z)
        w.at += Vec3(d.x, 0, d.z) / l * (w.speed * dt)
        return false
    }
    private func atPoles(_ i: Int) -> Vec3 { Vec3(spot.x + (i == 0 ? -Self.arm : Self.arm), ground, spot.z) }
    private func outside(_ i: Int) -> Vec3 { Vec3(spot.x + (i == 0 ? -Self.arm : Self.arm), ground, feet.z - 0.25) }
    /// Behind the patient, at the shoulders and at the knees.
    private func behind(_ i: Int) -> Vec3 { Vec3(spot.x + (i == 0 ? -0.36 : 0.36), ground, feet.z - 0.40) }

    // MARK: Room

    /// Stones that lie where the stretcher has to pass are pushed out of its way. Returns how fast a stone at `p` has to go, or nothing.
    func pushes(_ p: Vec3) -> Float? {
        guard stage != .over, p.y < ground + 0.6 else { return nil }
        // room for the fall, before it is over
        if clock > 0.2, stage.rawValue < Stage.moving.rawValue, abs(p.x - spot.x) < Self.tall / 2 + 0.3, abs(p.z - feet.z) < 0.42 {
            return p.z <= feet.z && (feet.z > Self.step + 0.45 || abs(p.x) > 6.4) ? -2.2 : 2.2
        }
        guard clock > Self.comeAt else { return nil }
        // the bearers have to get round behind whoever lies there
        let after = feet.z - p.z
        if stage.rawValue < Stage.raising.rawValue, abs(p.x - spot.x) < Self.arm + 0.38, after >= 0, after < 1 {
            return p.z > Self.step || abs(p.x) > 6.4 ? -(1 + 0.8 * (1 - after)) : nil
        }
        let reach = Self.arm + 0.72, wide: Float = 0.62, off = p.z - spot.z
        let from = stretcher.x - reach - (stage == .coming ? 1.6 : 0), to = stretcher.x + reach + (stage == .leaving ? 1.6 : 0)
        guard p.x > from, p.x < to, abs(off) < wide else { return nil }
        // towards the board only where nobody lies
        let isBehind = off < 0 && abs(p.x - spot.x) > Self.tall / 2 + 0.3
        return (isBehind ? -1 : 1) * (1 + 1.8 * (1 - abs(off) / wide))
    }

    /// As long as the block of whoever faints may still be on its way.
    var isDropping: Bool { clock < 1.5 }
    /// Where it comes to rest: on the side to which they do not fall, outside the way of the bearers.
    var dropsAt: Vec3 { Vec3(feet.x - head * (Self.arm + 0.72 - Self.tall / 2), ground, max(feet.z - 0.25, Self.step)) }

    /// Where somebody with a block should go before putting it down, or nothing when it is in nobody's way here.
    func keepsFree(_ p: Vec3) -> Vec3? {
        let off = p.z - spot.z
        // the bearers walk round both ends to get behind whoever lies there
        let isBehind = off < 0 && off > -1.5 && abs(p.x - spot.x) < Self.arm + 0.9
        guard stage.rawValue < Stage.leaving.rawValue, isBehind || (p.x > spot.x - Self.arm - 0.7 && abs(off) < 0.85) else { return nil }
        return Vec3(0, 0, off < 0 ? -1 : 1)
    }
    /// Where somebody at `p` should go to be out of the way, or nothing.
    func clears(_ p: Vec3, _ need: Float) -> Vec3? {
        let lying = Vec3(clamp(p.x, spot.x - 0.9, spot.x + 0.9), 0, feet.z - 0.15)
        var from = stretcher.x - Self.arm, to = stretcher.x + Self.arm
        switch stage {
        case .coming: from = max(from - 3.2, spot.x - Self.arm)
        case .leaving: to += 2.4
        case .over: return nil
        default: (from, to) = (spot.x - Self.arm, spot.x + Self.arm)
        }
        let lane = Vec3(clamp(p.x, from, to), 0, spot.z)
        let taken = stage == .leaving ? [lane] : [lane, lying]
        for q in taken {
            let d = Vec3(p.x - q.x, 0, p.z - q.z), l = length(d)
            if l < need { return l > 0.05 ? d / l : Vec3(0, 0, p.z > q.z ? 1 : -1) }
        }
        return nil
    }

    // MARK: Acting

    /// What the body of somebody in this scene does, or nothing for everyone else.
    func act(_ w: Crew.Worker, _ dt: Float) -> (Pose, String, Float)? {
        if w === patient {
            if clock < Self.faintsAt { return (Acting.sway(clock / Self.faintsAt), "sway", 0.25) }
            if stage == .leaving || stage == .raising { return (Acting.lie(clock, swing: sin(bearers[0].phase * 2 * .pi) * min(speed, 1), isCarried: true), "carried", 0.5) }
            return (Acting.lie(clock, swing: 0, isCarried: false), "lie", 0.35)
        }
        guard let i = bearers.firstIndex(where: { $0 === w }) else { return nil }
        // coming, the second one sees the poles; leaving, the first one does
        let isAhead = (stage == .raising || stage == .leaving) == (i == 0)
        switch stage {
        case .coming, .leaving, .over:
            var p: Pose
            if w.isMoving {
                let v = w.speed / w.scale
                w.run = clamp(w.run + (v > 2.1 ? dt : -dt) / 0.35)
                w.phase += dt * Acting.cycleRate(v, 0.2, run: w.run)
                p = Acting.walk(phase: w.phase + (i == 0 ? 0 : 0.5), speed: v, load: 0.2, run: w.run, style: w.style)
            } else {
                p = Pose()
            }
            Acting.bear(&p, height: Self.high / w.scale, isAhead: isAhead)
            return (p, "bear", 0.2)
        case .setting:
            var p = Acting.stoop(bend)
            if u < 0.55 { Acting.bear(&p, height: (stretcher.y - ground) / w.scale, isAhead: isAhead) }
            return (p, u < 0.55 ? "set" : "up", 0.25)
        case .raising:
            var p = Acting.stoop(bend)
            Acting.bear(&p, height: (stretcher.y - ground) / w.scale, isAhead: isAhead)
            return (p, "raise", 0.3)
        case .moving:
            var p = lifted.pose
            func step(_ foot: inout Pose.Foot, from: Float) {
                let t = clamp((u - from) / 0.18)
                foot.at.z += (smooth(t) - shift) * Self.across / w.scale
                foot.at.y += 0.07 * sin(.pi * t)
            }
            step(&p.leftFoot, from: 0.36)
            step(&p.rightFoot, from: 0.54)
            return (p, "lift", 0.2)
        case .walkingRound, .walkingBack:
            guard w.isMoving else { return (Pose(), "stand", 0.2) }
            let v = w.speed / w.scale
            w.phase += dt * Acting.cycleRate(v, 0)
            return (Acting.walk(phase: w.phase, speed: v, load: 0, style: w.style), "walk", 0.2)
        }
    }
}
