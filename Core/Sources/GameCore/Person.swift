import Foundation

@inline(__always) func unit(_ a: Vec3) -> Vec3 { a / max(length(a), 1e-6) }
/// The part of `v` that stands square to `n`, at length one.
@inline(__always) func square(_ v: Vec3, to n: Vec3) -> Vec3 { unit(v - n * dot(v, n)) }
@inline(__always) func mix(_ a: Float, _ b: Float, _ k: Float) -> Float { a + (b - a) * k }
@inline(__always) func mix(_ a: Vec3, _ b: Vec3, _ k: Float) -> Vec3 { a + (b - a) * k }
@inline(__always) func clamp(_ x: Float, _ a: Float = 0, _ b: Float = 1) -> Float { min(max(x, a), b) }
@inline(__always) func smooth(_ t: Float) -> Float { t * t * (3 - 2 * t) }
@inline(__always) func smooth(_ a: Float, _ b: Float, _ x: Float) -> Float { smooth(clamp((x - a) / (b - a))) }
/// The same angle, between -pi and pi.
@inline(__always) func wrapped(_ a: Float) -> Float { atan2(sin(a), cos(a)) }

/// Three axes at right angles.
struct Axes {
    var x: Vec3, y: Vec3, z: Vec3

    init(_ x: Vec3, _ y: Vec3, _ z: Vec3) { self.x = x; self.y = y; self.z = z }
    /// Yaw about y, then pitch about x, then roll about z.
    init(turn a: Vec3) {
        let cx = cos(a.x), sx = sin(a.x), cy = cos(a.y), sy = sin(a.y), cz = cos(a.z), sz = sin(a.z)
        x = Vec3(cy * cz + sy * sx * sz, cx * sz, -sy * cz + cy * sx * sz)
        y = Vec3(-cy * sz + sy * sx * cz, cx * cz, sy * sz + cy * sx * cz)
        z = Vec3(sy * cx, -sx, cy * cx)
    }
    /// The first axis along `u`, the second as close to `f` as it can be.
    init(along u: Vec3, facing f: Vec3) {
        x = u
        y = square(f, to: u)
        z = cross(x, y)
    }
    @inline(__always) subscript(k: Int) -> Vec3 { k == 0 ? x : k == 1 ? y : z }
    static func * (m: Axes, v: Vec3) -> Vec3 { m.x * v.x + m.y * v.y + m.z * v.z }
    static func * (a: Axes, b: Axes) -> Axes { Axes(a * b.x, a * b.y, a * b.z) }
    /// The rotation that carries these axes onto others.
    func onto(_ t: Axes) -> Axes {
        func column(_ k: Int) -> Vec3 { t.x * x[k] + t.y * y[k] + t.z * z[k] }
        return Axes(column(0), column(1), column(2))
    }
}

/// Where one bone has moved the skin around it. Four columns, laid out as the shader reads them.
public struct Bone: Sendable {
    public var x: Vec3, y: Vec3, z: Vec3, t: Vec3
    public static let zero = Bone(x: .zero, y: .zero, z: .zero, t: .zero)
}

/// Everything a body can do, as goals for the hips, the back, the head, the hands and the feet. The limbs follow.
public struct Pose: Sendable {
    public struct Foot: Sendable {
        var at: Vec3
        var pitch: Float = 0
        var yaw: Float
    }
    public struct Hand: Sendable {
        var at: Vec3
        /// Where the elbow points.
        var elbow: Vec3
        /// Which way fingers and palm face. Shorter than one: partly relaxed.
        var fingers = Vec3.zero
        var palm = Vec3.zero
        /// How far the shoulder comes forward when the arm is too short, in metres.
        var stretch: Float = 0
    }
    var hip = Vec3.zero
    var hipTurn = Vec3.zero
    var chest = Vec3.zero
    var head = Vec3.zero
    var leftFoot = Foot(at: Skeleton.ankle, yaw: 0.12)
    var rightFoot = Foot(at: Skeleton.mirrored(Skeleton.ankle), yaw: -0.12)
    var leftHand = Hand(at: Vec3(0.30, 0.80, 0.06), elbow: Vec3(0.4, 0, -1))
    var rightHand = Hand(at: Vec3(-0.30, 0.80, 0.06), elbow: Vec3(-0.4, 0, -1))
    public var gaze = SIMD2<Float>.zero

    public init() {}

    /// From one pose to another in a straight line.
    static func between(_ a: Pose, _ b: Pose, _ k: Float) -> Pose { between(a, b, k, feet: (k, k)) }

    /// From one pose to another by stepping there: one foot after the other, and each is lifted on its way. `t` runs evenly.
    static func stepping(_ a: Pose, _ b: Pose, _ t: Float) -> Pose {
        let first = clamp(t / 0.6), second = clamp((t - 0.4) / 0.6), isLeftFirst = a.leftFoot.at.y >= a.rightFoot.at.y
        let l = isLeftFirst ? first : second, r = isLeftFirst ? second : first
        var p = between(a, b, smooth(t), feet: (smooth(l), smooth(r)))
        func lift(_ from: Foot, _ to: Foot, _ k: Float) -> Float {
            min(0.075, 0.28 * length(Vec3(to.at.x - from.at.x, 0, to.at.z - from.at.z))) * sin(.pi * k)
        }
        p.leftFoot.at.y += lift(a.leftFoot, b.leftFoot, l)
        p.rightFoot.at.y += lift(a.rightFoot, b.rightFoot, r)
        return p
    }
    private static func between(_ a: Pose, _ b: Pose, _ k: Float, feet: (left: Float, right: Float)) -> Pose {
        func foot(_ a: Foot, _ b: Foot, _ k: Float) -> Foot { Foot(at: mix(a.at, b.at, k), pitch: mix(a.pitch, b.pitch, k), yaw: mix(a.yaw, b.yaw, k)) }
        func hand(_ a: Hand, _ b: Hand) -> Hand {
            Hand(at: mix(a.at, b.at, k), elbow: mix(a.elbow, b.elbow, k), fingers: mix(a.fingers, b.fingers, k), palm: mix(a.palm, b.palm, k),
                stretch: mix(a.stretch, b.stretch, k))
        }
        var p = Pose()
        p.hip = mix(a.hip, b.hip, k)
        p.hipTurn = mix(a.hipTurn, b.hipTurn, k)
        p.chest = mix(a.chest, b.chest, k)
        p.head = mix(a.head, b.head, k)
        p.leftFoot = foot(a.leftFoot, b.leftFoot, feet.left)
        p.rightFoot = foot(a.rightFoot, b.rightFoot, feet.right)
        p.leftHand = hand(a.leftHand, b.leftHand)
        p.rightHand = hand(a.rightHand, b.rightHand)
        // a hand on its way from the head to the ground goes round the shoulder in front, not through it
        func clear(_ hand: inout Hand, _ shoulder: Vec3, _ side: Float) {
            let d = hand.at - shoulder, near = clamp((0.36 - length(d)) / 0.36) * 4 * k * (1 - k)
            hand.at += Vec3(side * 0.12, -0.05, 0.34) * near
            hand.elbow += Vec3(side * 0.5, -1.2, -0.2) * near
        }
        let left = Skeleton.shoulder(p, 1), right = Skeleton.shoulder(p, -1)
        clear(&p.leftHand, left, 1)
        clear(&p.rightHand, right, -1)
        p.gaze = a.gaze + (b.gaze - a.gaze) * k
        return p
    }
}

/// The bones of the sculpted worker, in metres, and the way from a pose to bone matrices.
public enum Skeleton {
    public static let boneCount = 17
    static let pelvis = Vec3(0, 0.9, 0), spine = Vec3(0, 1.01, 0), chest = Vec3(0, 1.16, -0.005), neck = Vec3(0, 1.395, -0.02), head = Vec3(0, 1.475, -0.002)
    static let shoulder = Vec3(0.194, 1.352, -0.022), elbow = Vec3(0.354, 1.142, -0.028), wrist = Vec3(0.494, 0.957, 0.01)
    static let hip = Vec3(0.098, 0.865, 0), knee = Vec3(0.116, 0.475, 0.012), ankle = Vec3(0.126, 0.082, -0.025)

    static func mirrored(_ v: Vec3) -> Vec3 { Vec3(-v.x, v.y, v.z) }

    /// How one side of the body stands in the sculpt.
    private struct Side {
        let shoulder, elbow, wrist, hip, knee, ankle: Vec3
        let upperArm, foreArm, hand, thigh, shin: Axes
        let sign: Float

        init(_ sign: Float) {
            self.sign = sign
            let m: (Vec3) -> Vec3 = { sign > 0 ? $0 : Skeleton.mirrored($0) }
            shoulder = m(Skeleton.shoulder)
            elbow = m(Skeleton.elbow)
            wrist = m(Skeleton.wrist)
            hip = m(Skeleton.hip)
            knee = m(Skeleton.knee)
            ankle = m(Skeleton.ankle)
            let front = Vec3(0, 0, 1), f = unit(wrist - elbow)
            upperArm = Axes(along: unit(elbow - shoulder), facing: front)
            foreArm = Axes(along: f, facing: front)
            hand = Axes(along: f, facing: Vec3(-sign, 0, 0))
            thigh = Axes(along: unit(knee - hip), facing: -front)
            shin = Axes(along: unit(ankle - knee), facing: -front)
        }
    }
    private static let left = Side(1), right = Side(-1)
    static let upperArm = length(elbow - shoulder), foreArm = length(wrist - elbow)
    private static let thigh = length(knee - hip), shin = length(ankle - knee)

    /// Where the shoulder of one side is in this pose, before the arm is raised.
    static func shoulder(_ p: Pose, _ side: Float) -> Vec3 {
        let hips = Axes(turn: p.hipTurn), low = hips * Axes(turn: p.chest * 0.45), high = low * Axes(turn: p.chest * 0.55)
        let c = pelvis + p.hip + hips * (spine - pelvis) + low * (chest - spine)
        return c + high * ((side > 0 ? shoulder : mirrored(shoulder)) - chest)
    }

    /// Two bones from `a` towards `t`, bending towards `pole`. Returns the joint in the middle and the end.
    private static func bend(_ a: Vec3, _ t: Vec3, _ l1: Float, _ l2: Float, _ pole: Vec3) -> (Vec3, Vec3) {
        let d = t - a, l = clamp(length(d), abs(l1 - l2) * 1.02, (l1 + l2) * 0.9985), u = unit(d)
        let along = (l1 * l1 - l2 * l2 + l * l) / (2 * l), out = max(0, l1 * l1 - along * along).squareRoot()
        return (a + u * along + square(pole, to: u) * out, a + u * l)
    }

    /// Where someone stands: feet at `at`, turned by `yaw`, `scale` world units to the metre.
    public struct Root: Sendable {
        public var at: Vec3
        public var yaw: Float
        public var scale: Float
        /// How far the whole body has tipped over backwards.
        public var tilt: Float = 0
        func point(_ p: Vec3) -> Vec3 { at + turned(p) * scale }
        func turned(_ v: Vec3) -> Vec3 { way.turned(v) }
        /// Its two angles worked out, for whoever has many points to turn.
        fileprivate var way: Way { Way(c: cos(yaw), s: sin(yaw), ct: cos(tilt), st: sin(tilt)) }
        fileprivate struct Way {
            let c, s, ct, st: Float
            func turned(_ v: Vec3) -> Vec3 {
                let y = v.y * ct + v.z * st, z = v.z * ct - v.y * st
                return Vec3(v.x * c + z * s, y, z * c - v.x * s)
            }
        }
    }

    /// Writes the bones of one person and returns both hands, in the world.
    @discardableResult
    public static func solve(_ p: Pose, _ root: Root, girth: Float, into out: UnsafeMutablePointer<Bone>) -> (left: Vec3, right: Vec3) {
        var next = 0
        let way = root.way
        func put(_ r: Axes, _ at: Vec3, _ rest: Vec3, _ wide: Float = 1) {
            let x = way.turned(r.x) * (root.scale * wide), y = way.turned(r.y) * root.scale, z = way.turned(r.z) * (root.scale * wide)
            out[next] = Bone(x: x, y: y, z: z, t: root.at + way.turned(at) * root.scale - (x * rest.x + y * rest.y + z * rest.z))
            next += 1
        }
        let hips = Axes(turn: p.hipTurn), h = pelvis + p.hip
        let low = hips * Axes(turn: p.chest * 0.45), high = low * Axes(turn: p.chest * 0.55)
        let s0 = h + hips * (spine - pelvis), c0 = s0 + low * (chest - spine), n0 = c0 + high * (neck - chest)
        let skull = Axes(turn: p.head)  // aims in the person's own space, which keeps the eyes level
        let ny = unit(high.y + skull.y), nz = square(high.z + skull.z, to: ny), throat = Axes(cross(ny, nz), ny, nz)
        put(hips, h, pelvis, girth)
        put(low, s0, spine, girth)
        put(high, c0, chest, (1 + girth) / 2)
        put(throat, n0, neck)
        put(skull, n0 + throat * (head - neck), head)

        func arm(_ q: Side, _ hand: Pose.Hand) -> Vec3 {
            var a = c0 + high * (q.shoulder - chest)
            a += high.y * (clamp((hand.at.y - a.y + 0.05) / 0.45) * 0.035)  // the shoulder rises with the arm
            if hand.stretch > 0 {
                let way = hand.at - a, far = length(way)
                a += way / far * clamp(far - (upperArm + foreArm) * 0.985, 0, hand.stretch)
            }
            let (e, w) = bend(a, hand.at, upperArm, foreArm, hand.elbow), u = unit(e - a), f = unit(w - e)
            var b = f - u * dot(f, u)
            b = length(b) < 0.02 ? square(-hand.elbow, to: u) : unit(b)
            let hinge = cross(u, b), fore = q.foreArm.onto(Axes(along: f, facing: cross(hinge, f)))
            put(q.upperArm.onto(Axes(u, b, hinge)), a, q.shoulder)
            put(fore, e, q.elbow)
            let k = 1 - min(1, length(hand.fingers)), along = unit(f * k + hand.fingers)
            let relaxed = 1 - min(1, length(hand.palm)), palm = square((fore * q.hand.y) * relaxed + hand.palm, to: along)
            put(q.hand.onto(Axes(along, palm, cross(along, palm))), w, q.wrist)
            return root.point(w + along * 0.09)
        }
        let l = arm(left, p.leftHand), r = arm(right, p.rightHand)

        func leg(_ q: Side, _ foot: Pose.Foot) {
            let a = h + hips * (q.hip - pelvis), pole = unit(Vec3(sin(foot.yaw) * 0.8 + q.sign * 0.10, 0.15, cos(foot.yaw)))
            let (k, e) = bend(a, foot.at, thigh, shin, pole), t = unit(k - a), s = unit(e - k)
            var b = s - t * dot(s, t)
            b = length(b) < 0.02 ? square(-pole, to: t) : unit(b)
            let hinge = cross(t, b)
            put(q.thigh.onto(Axes(t, b, hinge)), a, q.hip, girth)
            put(q.shin.onto(Axes(along: s, facing: cross(hinge, s))), k, q.knee)
            put(Axes(turn: Vec3(foot.pitch, foot.yaw - q.sign * 0.12, 0)), e, q.ankle)
        }
        leg(left, p.leftFoot)
        leg(right, p.rightFoot)
        return (l, r)
    }
}
