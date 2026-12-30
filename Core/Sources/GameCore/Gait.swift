import Foundation

/// How people walk and run, after measurements of real walkers: the heel lands first and the foot rolls flat, the body passes over
/// a nearly straight leg, the heel lifts and the ball of the foot pushes off, and the shin swings through. The hips turn, dip and
/// shift over the standing leg, the chest turns against them, and the arms hang from the shoulders and swing against the legs.
/// All in the body's own metres.
struct Gait {
    /// What makes one person's walk their own.
    struct Style {
        var swing: Float = 1
        var bounce: Float = 1
        var lean: Float = 0
        var hips: Float = 1
        var wide: Float = 0
        var elbow: Float = 0

        init() {}
        /// `m` is this person's own number, 0...1.
        init(own m: Float) {
            func other(_ k: Float) -> Float { (m * k + 0.31 * k).truncatingRemainder(dividingBy: 1) }
            swing = mix(0.78, 1.18, other(3.7))
            bounce = mix(0.80, 1.25, other(5.3))
            lean = mix(-0.025, 0.045, other(7.1))
            hips = mix(0.80, 1.25, other(9.7))
            wide = mix(0, 0.016, other(11.9))
            elbow = mix(-0.06, 0.16, other(13.3))
        }
    }

    /// Steps per second times half, metres per cycle, and the share of the cycle that a foot is on the ground.
    let rate: Float, length: Float, duty: Float
    private let isRun: Bool
    /// How large the movements are, against a comfortable walk.
    private let size: Float
    private let tip: Float

    private init(rate: Float, length: Float, duty: Float, isRun: Bool) {
        (self.rate, self.length, self.duty, self.isRun) = (rate, length, duty, isRun)
        size = isRun ? 1 : clamp(length / 1.36, 0.15, 1.15)
        tip = isRun ? 1 : clamp(0.35 + 0.65 * size)
    }
    /// People lengthen their steps and quicken them together.
    static func walking(_ speed: Float, _ load: Float) -> Gait {
        let step = clamp(0.575 * mix(1, 0.90, load) * max(speed, 0.02).squareRoot(), 0.10, mix(0.80, 0.70, load))
        return Gait(rate: speed / (2 * step), length: 2 * step, duty: mix(0.66, 0.605, clamp((speed - 0.6) / 1.0)) + 0.035 * load, isRun: false)
    }
    static func running(_ speed: Float) -> Gait {
        let rate = 1.28 + 0.07 * (speed - 2)
        return Gait(rate: rate, length: speed / rate, duty: mix(0.42, 0.34, clamp((speed - 2) / 2)), isRun: true)
    }
    /// Cycles per second that keep the planted foot where it is. `run` goes from 0, a walk, to 1, a run.
    static func rate(_ speed: Float, _ load: Float, run: Float) -> Float {
        let w = walking(speed, load).rate
        return run <= 0 ? w : mix(w, running(speed).rate, run)
    }

    // MARK: The foot

    private static let ankle: Float = 0.082, heel: Float = 0.052, ball: Float = 0.118, toes: Float = 0.165
    /// How the foot tips and how high it swings. In these the foot is down from 0 to 0.5, whatever share of the time that takes.
    private static let walkPitch = Curve([
        0, -0.301, 0.035, -0.09, 0.075, -0.001, 0.24, 0.031, 0.33, 0.062, 0.415, 0.312, 0.5, 1.046, 0.55, 1.25, 0.66, 0.62, 0.78, 0.119, 0.88, -0.147, 0.96, -0.295,
    ])
    private static let walkLift = Curve([0, 0, 0.16, 0.078, 0.30, 0.0448, 0.48, 0, 0.66, -0.0253, 0.82, 0.0078, 0.999, 0])
    private static let runPitch = Curve([0, -0.12, 0.05, 0, 0.20, 0.05, 0.33, 0.42, 0.5, 1.02, 0.58, 1.40, 0.68, 1.30, 0.82, 0.45, 0.94, -0.08])
    private static let runLift = Curve([0, 0, 0.22, 0.17, 0.42, 0.23, 0.62, 0.15, 0.82, 0.035, 0.999, 0])

    /// Where the ankle is, seen from a flat foot, once the foot has tipped by `a` over the heel or over the ball and then the toes.
    private static func roll(_ a: Float) -> (z: Float, y: Float) {
        let b = a > 0 ? -mix(ball, toes, clamp(a / 0.8)) : heel, c = cos(a), s = sin(a)
        return (b * c + ankle * s - b, ankle * c - b * s)
    }
    private func planted(_ s: Float, _ first: Float) -> (z: Float, y: Float) {
        let r = Self.roll((isRun ? Self.runPitch : Self.walkPitch).at(s / duty * 0.5) * tip)
        return (first - length * s + r.z, r.y)
    }
    /// One foot through its cycle. The planted foot moves back at exactly walking speed, so it never slides.
    private func foot(_ u: Float, _ side: Float, apart: Float) -> Pose.Foot {
        let first = isRun ? length * duty * 0.46 : length * 0.5 * 0.4773
        let pitches = isRun ? Self.runPitch : Self.walkPitch
        var z: Float, y: Float, pitch: Float, swing: Float = 0
        if u < duty {
            pitch = pitches.at(u / duty * 0.5) * tip
            (z, y) = planted(u, first)
        } else {
            // off the ground at the speed the foot had, and down again at the speed the ground has
            let w = 1 - duty, k = (u - duty) / w, e: Float = 0.004
            let a = planted(duty - 1e-5, first), a1 = planted(duty - e, first), b = planted(0, first), b1 = planted(e, first)
            let m0 = min((a.z - a1.z) / e * w, 1.1 * length), m1 = max((b1.z - b.z) / e * w, -0.55 * length)
            let k2 = k * k, k3 = k2 * k
            z = (2 * k3 - 3 * k2 + 1) * a.z + (k3 - 2 * k2 + k) * m0 + (3 * k2 - 2 * k3) * b.z + (k3 - k2) * m1
            y = mix(a.y, b.y, smooth(k)) + (isRun ? Self.runLift : Self.walkLift).at(k) * tip
            pitch = pitches.at(0.5 + 0.5 * k) * tip
            swing = sin(.pi * k)
        }
        return Pose.Foot(at: Vec3(side * (apart + 0.012 * swing), y, z - 0.018), pitch: pitch, yaw: side * (0.11 - 0.03 * swing))
    }

    // MARK: The body

    /// The whole body at `phase`, in cycles. The left heel lands at 0. Loaded arms are left to whoever holds the load.
    func pose(_ phase: Float, speed: Float, load: Float, _ s: Style) -> Pose {
        var p = Pose()
        let u = phase - phase.rounded(.down), a = 2 * Float.pi * u, turn = 2 * Float.pi
        let apart = (isRun ? 0.045 : mix(0.066, 0.056, size) + 0.032 * load) + s.wide
        p.leftFoot = foot(u, 1, apart: apart)
        p.rightFoot = foot(u < 0.5 ? u + 0.5 : u - 0.5, -1, apart: apart)
        if isRun {
            let low = turn * duty / 2, side = cos(a - low), way = cos(a - 0.1)
            p.hip = Vec3(0.012 * side, -0.075 - 0.036 * s.bounce * cos(2 * a - 2 * low), 0)
            p.hipTurn = Vec3(0.10, -0.12 * way, 0.05 * side)
            p.chest = Vec3(0.15 + s.lean, 0.30 * way, -0.05 * side)
            p.head = Vec3(-0.02, 0, 0)
        } else {
            let list = cos(a - turn * 0.14), way = cos(a - 0.12), nod = cos(2 * a - 0.8)
            let bob = 0.0183 * size * size * s.bounce * cos(2 * a - 2 * turn * 0.0193)
            let hips = size * s.hips, shift = hips * cos(a - turn * 0.30) * (1 + 0.5 * load), low = 0.006 + 0.018 * size + 0.022 * load
            p.hip = Vec3(0.024 * shift, -low - bob, 0.006 * size * sin(2 * a))
            p.hipTurn = Vec3(mix(0.07, 0, load) + 0.012 * size * cos(2 * a), -0.085 * hips * way, 0.062 * hips * list)
            let back = mix(0.035, -0.15, load) + s.lean, twist = 0.150 * size * way * (1 - 0.75 * load)
            p.chest = Vec3(back + 0.012 * size * nod, twist, -0.070 * hips * list)
            p.head = Vec3(mix(0.01, -0.03, load) - 0.010 * size * nod, 0, 0.010 * size * list)
        }
        if load < 0.5 {
            p.leftHand = hand(u, 1, speed, p, s)
            p.rightHand = hand(u, -1, speed, p, s)
        }
        return p
    }
    /// The arm hangs from the shoulder as it is in `p`: the upper arm swings and the elbow follows, a little late.
    private func hand(_ u: Float, _ side: Float, _ speed: Float, _ p: Pose, _ s: Style) -> Pose.Hand {
        let v = side > 0 ? u + 0.5 : u, turn = 2 * Float.pi
        let flex: Float, bend: Float, out: Float
        if isRun {
            let c = cos(turn * (v - 0.04))
            (flex, bend, out) = (-0.22 + 0.52 * c * s.swing, 1.45 + 0.18 * c, 0.22)
        } else {
            let c = cos(turn * (v - 0.035)), late = cos(turn * (v - 0.085)), k = clamp(0.25 + 0.75 * size) * clamp(speed / 1.3, 0.3, 1.2) * s.swing
            (flex, bend, out) = (-0.075 + 0.36 * k * c, 0.20 + s.elbow + 0.15 * k * (1 + late), 0.115)
        }
        let whole = flex + bend, inward = out - 0.10 * max(0, flex) - (isRun ? 0.55 : 0.10)
        let upper = Skeleton.upperArm, fore = Skeleton.foreArm
        let elbow = Skeleton.shoulder(p, side) + Vec3(side * upper * sin(out), -upper * cos(flex) * cos(out), upper * sin(flex))
        let at = elbow + Vec3(side * fore * sin(inward), -fore * cos(whole) * cos(inward), fore * sin(whole))
        return Pose.Hand(at: at, elbow: Vec3(side * 0.28, -0.1, -1))
    }
}

/// A smooth closed curve through points on 0...1, which never swings past them.
private struct Curve {
    /// When, what, and how steep there.
    private let knots: [(t: Float, v: Float, m: Float)]

    /// When and what, by turns.
    init(_ list: [Float]) {
        let n = list.count / 2, t = (0..<n).map { list[$0 * 2] }, v = (0..<n).map { list[$0 * 2 + 1] }
        knots = (0..<n).map { i in
            let a = (i + n - 1) % n, b = (i + 1) % n, h0 = Self.gap(t[a], t[i]), h1 = Self.gap(t[i], t[b])
            let d0 = (v[i] - v[a]) / h0, d1 = (v[b] - v[i]) / h1
            guard d0 * d1 > 0 else { return (t[i], v[i], 0) }
            let w0 = (2 * h1 + h0) / d0, w1 = (h1 + 2 * h0) / d1
            return (t[i], v[i], 3 * (h0 + h1) / (w0 + w1))
        }
    }
    private static func gap(_ a: Float, _ b: Float) -> Float { b > a ? b - a : b - a + 1 }

    func at(_ when: Float) -> Float {
        let x = when - when.rounded(.down)
        var i = knots.count - 1
        while i > 0, knots[i].t > x { i -= 1 }
        let a = knots[i], b = knots[(i + 1) % knots.count], h = Self.gap(a.t, b.t), k = (x - a.t) / h, k2 = k * k, k3 = k2 * k
        let from = (2 * k3 - 3 * k2 + 1) * a.v + (k3 - 2 * k2 + k) * h * a.m
        return from + (3 * k2 - 2 * k3) * b.v + (k3 - k2) * h * b.m
    }
}
