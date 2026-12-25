import Foundation

/// Walk cycles, lifting, carrying, laying stone, and the many small ways people wait. All in the body's own metres.
enum Acting {
    private static let ankle: Float = 0.082

    // MARK: Walking

    /// Cycles per second that keep the feet planted. `run` goes from 0, a walk, to 1, a run.
    static func cycleRate(_ speed: Float, _ load: Float, run: Float = 0) -> Float { Gait.rate(speed, load, run: run) }

    /// `phase` in cycles, `speed` in body metres per second. `load` leans the walker back and shortens the step.
    static func walk(phase: Float, speed: Float, load: Float, run: Float = 0, style: Gait.Style = Gait.Style()) -> Pose {
        var p = run < 1 ? Gait.walking(speed, load).pose(phase, speed: speed, load: load, style) : Pose()
        if run > 0 {
            let r = Gait.running(speed).pose(phase, speed: speed, load: load, style)
            p = run < 1 ? Pose.between(p, r, smooth(run)) : r
        }
        if load >= 0.5 { hold(&p, wide: 0.70) }
        return p
    }
    /// Small steps on the spot, while turning round.
    static func shuffle(_ p: inout Pose, phase: Float, _ k: Float) {
        let a = phase * 2 * .pi, l = max(0, sin(a)), r = max(0, -sin(a))
        p.leftFoot.at.y += 0.055 * k * l
        p.leftFoot.pitch += 0.30 * k * l
        p.rightFoot.at.y += 0.055 * k * r
        p.rightFoot.pitch += 0.30 * k * r
        p.hip.x -= 0.022 * k * sin(a)
        p.hip.y -= 0.012 * k
    }

    /// Going up or down a slope: the feet follow it and the body leans into it.
    static func climb(_ p: inout Pose, _ slope: Float) {
        for foot in [\Pose.leftFoot, \Pose.rightFoot] {
            p[keyPath: foot].at.y += slope * p[keyPath: foot].at.z * 0.9
            p[keyPath: foot].pitch -= atan(slope) * 0.8
        }
        p.chest.x += slope * 0.34
        p.hip.y -= 0.05 * abs(slope)
        p.hip.z += slope * 0.05
    }

    // MARK: Lifting

    /// Where a carried block sits, from the ground between the feet: against the belly without sinking into it.
    static let carried = (y: Float(1.14), z: Float(0.437))

    /// Where the wrists are, seen from the block: `out` from its side, up and forward from its middle.
    private struct Grasp {
        let out, y, z: Float
        let fingers, palm: Vec3
        /// Flat against its sides, as long as it lies on the ground.
        static let press = Grasp(out: 0.096, y: 0.105, z: -0.14, fingers: Vec3(-0.05, -0.62, 0.72), palm: Vec3(-0.97, 0.06, 0.05))
        /// Hooked under its lower edges, where arms can bear a weight.
        static let hook = Grasp(out: 0.096, y: -0.163, z: -0.155, fingers: Vec3(-0.35, -0.65, 0.67), palm: Vec3(-0.58, 0.81, 0.08))
        /// Under somebody who lies on the ground.
        static let cradle = Grasp(out: 0.012, y: -0.02, z: -0.10, fingers: Vec3(-0.05, -0.50, 0.80), palm: Vec3(-0.60, 0.75, 0))
        /// Round the edge from the one to the other.
        static func between(_ a: Grasp, _ b: Grasp, _ k: Float) -> Grasp {
            Grasp(out: GameCore.mix(a.out, b.out, k) + 0.14 * k * (1 - k), y: GameCore.mix(a.y, b.y, k), z: GameCore.mix(a.z, b.z, k), fingers: a.fingers + (b.fingers - a.fingers) * k, palm: a.palm + (b.palm - a.palm) * k)
        }
    }

    /// How far a carried block follows the hips up and down.
    static func give(_ p: Pose) -> Float { (p.hip.y + 0.045) * 0.8 }

    /// Both hands on a block whose middle is at `y` and `z`. `q` is how far they have come to it from hanging down.
    private static func hands(_ p: inout Pose, _ g: Grasp, wide w: Float, y: Float, z: Float, _ q: Float = 1) {
        for side in [Float(1), -1] {
            let mirror = Vec3(side, 1, 1)
            let hand = Pose.Hand(
                at: Vec3(side * mix(0.30, w / 2 + g.out, q), mix(0.80, y + g.y, q), mix(0.06, z + g.z, q)), elbow: Vec3(side * mix(0.4, 0.75, q), -0.5 * q, -0.75),
                fingers: g.fingers * mirror * q, palm: g.palm * mirror * q)
            if side > 0 { p.leftHand = hand } else { p.rightHand = hand }
        }
    }

    /// How much higher a block is carried up a slope, so that it clears the ground ahead.
    static func rise(_ slope: Float) -> Float { slope * carried.z * 0.35 }

    /// A block held against the belly, with the hands under its edges.
    static func hold(_ p: inout Pose, wide w: Float, slope: Float = 0) { hands(&p, .hook, wide: w, y: carried.y + give(p) + rise(slope), z: carried.z) }

    /// How far the hands have slid from the sides of a block to its lower edges, in a lift that has got to `u`.
    static func hooked(_ u: Float) -> Float { smooth(0.39, 1, smooth(clamp((u - 0.50) / 0.50))) }

    /// Down to a block and up with it. The hands close at u = 0.5. `height` is the block's centre above the feet and
    /// `reach` its distance in front of them. The back stays bent until the block is past the knees.
    static func lift(_ u: Float, height by: Float, reach: Float = 0.50, wide w: Float, cradles: Bool = false) -> (pose: Pose, y: Float, z: Float) {
        var p = Pose()
        let up = smooth(clamp((u - 0.50) / 0.50)), down = u < 0.42 ? smooth(u / 0.42) : 1 - smooth(clamp((up - 0.35) / 0.65))
        let q = smooth(0.10, 0.42, u), low = clamp((0.95 - by) / 0.75), far = clamp((reach - 0.50) / 0.40)
        p.leftFoot = Pose.Foot(at: Vec3(0.21, ankle, 0.05 + 0.10 * far * down), yaw: 0.5)
        p.rightFoot = Pose.Foot(at: Vec3(-0.21, ankle, -0.06 + 0.06 * far * down), yaw: -0.5)
        p.hip = Vec3(0, -0.03 - 0.48 * down * low, (-0.15 * low + 0.26 * far) * down)
        p.hipTurn = Vec3((0.46 * low + 0.20 * far) * down, 0, 0)
        p.chest = Vec3((0.40 * mix(0.45, 1, low) + 0.25 * far) * down - 0.12 * up, 0, 0)
        p.head = Vec3(0.30 * down - 0.05, 0, 0)
        let y = mix(by, carried.y, up), z = mix(reach, carried.z, hooked(u))
        hands(&p, cradles ? .cradle : .between(.press, .hook, hooked(u)), wide: w, y: y, z: z, q)
        return (p, y, z)
    }

    // MARK: Waiting

    enum Idle: CaseIterable { case hips, brow, shade, arms, squat, sit, talk, stretch }

    private static func breathe(_ p: inout Pose, _ t: Float, _ k: Float = 1) {
        let b = sin(t * 1.7)
        p.chest.x -= 0.012 * b * k
        p.hip.y += 0.003 * b * k
    }
    /// The weight on one leg, the other foot loose.
    private static func lean(_ p: inout Pose, _ s: Float, _ k: Float = 1) {
        p.hip = Vec3(0.055 * s * k, -0.016 * k, 0)
        p.hipTurn.z = 0.075 * s * k
        p.chest.z = -0.10 * s * k
        if s > 0 {
            p.rightFoot = Pose.Foot(at: Vec3(-0.165, ankle, 0.075), yaw: -0.42)
        } else {
            p.leftFoot = Pose.Foot(at: Vec3(0.165, ankle, 0.075), yaw: 0.42)
        }
    }
    private static func onHip(_ side: Float) -> Pose.Hand {
        Pose.Hand(at: Vec3(side * 0.215, 0.985, 0.035), elbow: Vec3(side, 0.05, -0.45), fingers: Vec3(-side * 0.4, -0.45, 0.7))
    }

    /// `t` is this person's own clock and `m` their own number, 0...1.
    static func wait(_ way: Idle, _ t: Float, _ m: Float) -> Pose {
        var p = Pose()
        switch way {
        case .hips:
            let w = sin(t * 0.32 + m * 6), s: Float = w > 0 ? 1 : -1
            lean(&p, s, clamp(abs(w) * 4))
            breathe(&p, t)
            p.leftHand = Pose.Hand(at: Vec3(0.215 + p.hip.x, 0.985, 0.035), elbow: Vec3(1, 0.05, -0.45), fingers: Vec3(-0.40, -0.45, 0.70), palm: Vec3(-0.8, 0, -0.3))
            p.rightHand = Pose.Hand(at: Vec3(-0.215 + p.hip.x, 0.985, 0.035), elbow: Vec3(-1, 0.05, -0.45), fingers: Vec3(0.40, -0.45, 0.70), palm: Vec3(0.8, 0, -0.3))
            p.head = Vec3(-0.20 + 0.05 * sin(t * 0.5), 0.32 * sin(t * 0.27 + m * 4), 0.04 * s)
        case .brow:  // wiping the sweat off
            lean(&p, -1, 0.8)
            breathe(&p, t, 1.6)
            let u = (t * 0.16 + m).truncatingRemainder(dividingBy: 1), q = smooth(0.12, 0.24, u) * smooth(0.62, 0.50, u), w = sin((u - 0.24) * 26) * q
            p.rightHand = Pose.Hand(
                at: Vec3(mix(-0.27, -0.105 + 0.05 * w, q), mix(0.83, 1.655, q), mix(0.07, 0.205, q)), elbow: Vec3(mix(-0.4, -1, q), -0.25 * q, mix(-1, 0.25, q)),
                fingers: Vec3(0.92, 0.30, -0.12) * q, palm: Vec3(0, 0, -0.9 * q))
            p.head = Vec3(0.02 * q - 0.04, 0.16 * q * w, 0.10 * q)
            p.leftHand = onHip(1)
            p.leftHand.at.x = 0.195
        case .shade:  // a hand over the eyes, looking up at the board
            lean(&p, 1, 0.9)
            breathe(&p, t)
            p.leftHand = Pose.Hand(at: Vec3(0.120, 1.690, 0.185), elbow: Vec3(1, -0.45, 0.1), fingers: Vec3(-0.93, 0.18, 0.12), palm: Vec3(0, -0.95, 0))
            p.head = Vec3(-0.34 + 0.04 * sin(t * 0.6), 0.45 * sin(t * 0.23 + m * 5), 0)
            p.rightHand = onHip(-1)
            p.gaze.y = 0.4
        case .arms:  // folded, one foot tapping
            lean(&p, 1)
            breathe(&p, t)
            p.leftHand = Pose.Hand(at: Vec3(-0.135, 1.180, 0.205), elbow: Vec3(0.8, -0.8, 0.15), fingers: Vec3(-0.9, 0.22, -0.05), palm: Vec3(0, 0, -0.9))
            p.rightHand = Pose.Hand(at: Vec3(0.125, 1.135, 0.215), elbow: Vec3(-0.8, -0.8, 0.15), fingers: Vec3(0.9, 0.20, -0.05), palm: Vec3(0, 0, -0.9))
            let k = max(0, sin(t * 7.5)) * smooth(-0.25, 0.05, sin(t * 0.7 + m * 5))
            p.rightFoot.pitch = -0.30 * k
            p.rightFoot.at.y += 0.010 * k
            p.head = Vec3(-0.10 + 0.03 * sin(t * 0.9), 0.35 * sin(t * 0.31 + m * 3), 0.06)
        case .squat:  // heels down, forearms on the knees: how builders have always rested
            p.hip = Vec3(0, -0.605, -0.13)
            p.hipTurn = Vec3(0.10, 0, 0)
            p.chest = Vec3(0.42 + 0.02 * sin(t * 1.5), 0.06 * sin(t * 0.4), 0)
            p.leftFoot = Pose.Foot(at: Vec3(0.175, ankle, 0.06), yaw: 0.50)
            p.rightFoot = Pose.Foot(at: Vec3(-0.175, ankle, 0.06), yaw: -0.50)
            let w = 0.012 * sin(t * 1.1 + m * 5)
            p.leftHand = Pose.Hand(at: Vec3(0.125, 0.455 + w, 0.435), elbow: Vec3(1, 0.1, 0.1), fingers: Vec3(-0.35, -0.65, 0.5))
            p.rightHand = Pose.Hand(at: Vec3(-0.10, 0.475 - w, 0.420), elbow: Vec3(-1, 0.1, 0.1), fingers: Vec3(0.35, -0.65, 0.5))
            p.head = Vec3(-0.04 + 0.10 * max(0, sin(t * 0.5 + m * 7)), 0.45 * sin(t * 0.24 + m * 6), 0)
        case .sit:  // on the ground, knees up, leaning back on one hand
            p.hip = Vec3(0, -0.79, -0.10)
            p.hipTurn = Vec3(-0.22, 0, 0)
            p.chest = Vec3(0.10 + 0.015 * sin(t * 1.5), 0.10, 0)
            p.leftFoot = Pose.Foot(at: Vec3(0.13, ankle, 0.42), yaw: 0.15)
            p.rightFoot = Pose.Foot(at: Vec3(-0.15, ankle, 0.50), yaw: -0.2)
            p.rightHand = Pose.Hand(at: Vec3(-0.34, 0.055, -0.30), elbow: Vec3(-0.3, 0.1, -1), fingers: Vec3(-0.2, -0.35, -0.75), palm: Vec3(0, -0.9, 0))
            p.leftHand = Pose.Hand(at: Vec3(0.14, 0.56, 0.33), elbow: Vec3(0.8, -0.2, -0.2), fingers: Vec3(-0.2, -0.6, 0.6))
            p.head = Vec3(-0.16, 0.40 * sin(t * 0.26 + m * 5), 0.05 * sin(t * 0.4))
        case .talk:
            lean(&p, m > 0.5 ? 1 : -1, 0.8)
            breathe(&p, t)
            let g = smooth(-0.2, 0.4, sin(t * 0.55 + m * 6)), a = sin(t * 3.1 + m * 9), b = sin(t * 2.3 + m * 4)
            p.rightHand = Pose.Hand(
                at: Vec3(mix(-0.26, -0.20 - 0.05 * a, g), mix(0.84, 1.13 + 0.05 * b, g), mix(0.08, 0.34 + 0.03 * a, g)), elbow: Vec3(-0.6, -0.7, -0.5),
                fingers: Vec3(0.1, 0.25, 0.7) * g, palm: Vec3(0.3, 0.75, 0) * g)
            p.leftHand = onHip(1)
            p.head = Vec3(-0.02 + 0.06 * a * g + 0.04 * sin(t * 1.9), 0.10 * b, 0.06 * sin(t * 0.8))
        case .stretch:
            breathe(&p, t)
            let u = (t * 0.13 + m).truncatingRemainder(dividingBy: 1), q = smooth(0.15, 0.32, u) * smooth(0.72, 0.56, u)
            p.hip = Vec3(0, 0.012 * q, 0.02 * q)
            p.chest.x = -0.22 * q
            for side in [Float(1), -1] {
                let hand = Pose.Hand(
                    at: Vec3(side * mix(0.27, 0.20, q), mix(0.82, 1.86, q), mix(0.06, -0.04, q)), elbow: Vec3(side * mix(0.4, 1, q), 0, mix(-1, -0.1, q)),
                    fingers: Vec3(-side * 0.7, 0.7, 0) * q)
                if side > 0 { p.leftHand = hand } else { p.rightHand = hand }
            }
            p.head = Vec3(-0.30 * q, 0.15 * sin(t * 0.4), 0.08 * q)
        }
        return p
    }

    // MARK: The foreman, the masons, and strong feelings

    static func staff(_ p: inout Pose) {
        p.rightHand = Pose.Hand(at: Vec3(-0.36, 1.12, 0.17), elbow: Vec3(-0.8, -0.6, -0.4), fingers: Vec3(0.15, 0.1, 0.85), palm: Vec3(0.9, 0, 0))
    }
    /// Sending a block on its way.
    static func order(_ t: Float) -> Pose {
        var p = Pose()
        lean(&p, -1, 0.7)
        breathe(&p, t)
        let b = sin(t * 4.2)
        p.leftHand = Pose.Hand(at: Vec3(0.56, 1.30 + 0.03 * b, 0.22), elbow: Vec3(0.3, -0.9, -0.2), fingers: Vec3(0.85, 0.12, 0.35), palm: Vec3(0, -0.8, 0.2))
        p.head = Vec3(-0.04 + 0.05 * b, 0.55, 0)
        staff(&p)
        return p
    }
    static func cheer(_ t: Float, _ m: Float) -> Pose {
        var p = Pose()
        let up = pow(abs(sin(t * 5.2 + m * 6)), 0.7), air = max(0, up - 0.35) * 0.22
        p.hip = Vec3(0, -0.10 + 0.10 * up + air, 0)
        for foot in [\Pose.leftFoot, \Pose.rightFoot] {
            p[keyPath: foot].at.y = ankle + air
            p[keyPath: foot].pitch = 0.45 * up
        }
        p.chest.x = -0.10
        for side in [Float(1), -1] {
            let hand = Pose.Hand(at: Vec3(side * (0.30 + 0.05 * sin(t * 9 + m)), 1.80 + 0.06 * up, 0.08), elbow: Vec3(side, -0.1, -0.25))
            if side > 0 { p.leftHand = hand } else { p.rightHand = hand }
        }
        p.head = Vec3(-0.20, 0.15 * sin(t * 3 + m), 0.08 * sin(t * 5))
        return p
    }
    /// On strike. `beat` swings between -1 and 1 with the chanting.
    static func protest(_ t: Float, _ m: Float, sign: Bool) -> (pose: Pose, beat: Float) {
        var p = Pose()
        let b = sin(t * 5 + m * 6), up = max(0, b) * 0.07
        p.hip = Vec3(0.03 * b, -0.03, 0)
        p.chest = Vec3(0.02, 0, 0.06 * b)
        p.rightHand = Pose.Hand(at: sign ? Vec3(-0.23, 1.44 + up, 0.27) : Vec3(-0.34, 1.63 + up, 0.13), elbow: Vec3(-1, -0.5, -0.2), fingers: Vec3(0, 0.85, 0.2))
        p.leftHand = sign ? Pose.Hand(at: Vec3(0.02, 1.30 + up, 0.30), elbow: Vec3(1, -0.6, 0), fingers: Vec3(-0.7, 0.4, 0.2)) : onHip(1)
        p.head = Vec3(-0.08, 0.25 * b, 0)
        return (p, b)
    }
    /// The last moment on their feet: the back of a hand on the forehead, and the knees going soft.
    static func sway(_ u: Float) -> Pose {
        var p = Pose()
        let k = smooth(clamp(u * 2)), w = sin(u * 7) * k
        p.hip = Vec3(0.07 * w, -0.05 * k, 0.03 * k)
        p.chest = Vec3(-0.16 * k, 0, 0.12 * w)
        p.head = Vec3(-0.35 * k, 0, 0.18 * w)
        p.leftHand = swoon(k)
        p.rightHand = Pose.Hand(at: Vec3(-0.50, 1.02 + 0.10 * w, 0.10), elbow: Vec3(-0.4, -0.3, -1), fingers: Vec3(-0.7, 0.2, 0.2))
        return p
    }
    private static func swoon(_ k: Float) -> Pose.Hand {
        Pose.Hand(
            at: Vec3(mix(0.27, 0.115, k), mix(0.83, 1.625, k), mix(0.07, 0.195, k)), elbow: Vec3(mix(0.4, 1, k), -0.25 * k, mix(-1, 0.35, k)),
            fingers: Vec3(-0.93, 0.25, -0.05) * k, palm: Vec3(0, 0.2, 0.9) * k)
    }
    /// Flat on the back, stiff as a plank. The body still thinks it stands: whoever draws it tips it over.
    static func lie(_ t: Float, swing: Float, isCarried: Bool) -> Pose {
        var p = Pose()
        p.leftFoot = Pose.Foot(at: Vec3(0.13, ankle + 0.015, 0.03), pitch: 0.25, yaw: 0.35)
        p.rightFoot = Pose.Foot(at: Vec3(-0.10, ankle, 0), pitch: 0.35, yaw: -0.35)
        p.chest = Vec3(-0.03 - 0.02 * sin(t * 2.6), 0, 0)
        p.head = Vec3(-0.06, isCarried ? -0.25 + 0.08 * swing : 0.12, 0)
        p.leftHand = swoon(1)
        // the other arm lies flung out, or hangs over the edge and swings
        p.rightHand = isCarried
            ? Pose.Hand(at: Vec3(-0.36, 1.05 + 0.10 * swing, -0.40), elbow: Vec3(-1, 0.2, 0.3), fingers: Vec3(0, 0.1 * swing, -0.8))
            : Pose.Hand(at: Vec3(-0.60, 1.36, -0.05), elbow: Vec3(-0.2, -1, 0), fingers: Vec3(-0.8, 0.1, 0), palm: Vec3(0, 0, 0.9))
        return p
    }
    /// Two poles, one in each hand.
    static func bear(_ p: inout Pose, height y: Float, isAhead: Bool) {
        for side in [Float(1), -1] {
            let hand = Pose.Hand(at: Vec3(side * 0.255, y, isAhead ? 0.16 : -0.10), elbow: Vec3(side * 0.5, 0, -1), fingers: Vec3(0, -0.55, 0.45), palm: Vec3(-side * 0.8, 0, 0))
            if side > 0 { p.leftHand = hand } else { p.rightHand = hand }
        }
    }
    /// Down to something on the ground at both sides. 1 is all the way down.
    static func stoop(_ k: Float) -> Pose {
        var p = Pose()
        p.leftFoot = Pose.Foot(at: Vec3(0.15, ankle, 0.10), yaw: 0.30)
        p.rightFoot = Pose.Foot(at: Vec3(-0.15, ankle, -0.10), pitch: 0.35 * k, yaw: -0.30)
        p.hip = Vec3(0, -0.52 * k, -0.06 * k)
        p.hipTurn = Vec3(0.20 * k, 0, 0)
        p.chest = Vec3(0.55 * k, 0, 0)
        p.head = Vec3(0.10 * k, 0, 0)
        return p
    }
    /// Squatting on the course, chisel in the left hand, mallet in the right.
    static func chisel(_ t: Float, _ on: Float) -> (pose: Pose, hit: Bool, mallet: Float) {
        var p = wait(.squat, 0, 0.3)
        let u = (t * 1.55).truncatingRemainder(dividingBy: 1), swing = u < 0.62 ? smooth(u / 0.62) : 1 - smooth(clamp((u - 0.62) / 0.14)), up = swing * on
        p.chest = Vec3(0.50 + 0.05 * (1 - up), -0.06, 0)
        p.head = Vec3(0.34, -0.05, 0)
        p.leftHand = Pose.Hand(at: Vec3(0.035, 0.335, 0.50), elbow: Vec3(1, 0.2, -0.1), fingers: Vec3(-0.55, -0.35, 0.55), palm: Vec3(0, 0, 0.8))
        p.rightHand = Pose.Hand(
            at: Vec3(-0.13 - 0.05 * up, 0.50 + 0.30 * up, 0.44 - 0.12 * up), elbow: Vec3(-1, 0.15 + 0.3 * up, -0.3), fingers: Vec3(0.35, 0.10 + 0.3 * up, 0.75), palm: Vec3(0.7, 0.3, 0))
        return (p, on > 0.5 && u > 0.75 && u < 0.86, 1.35 - up)
    }
}
