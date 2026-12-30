import Foundation

/// The 22 helpers behind the skeleton, worked out from it for every frame, so that skin is never blended between two directions far
/// apart: that is what makes elbows cave in and forearms twist like a towel. For the left side and then for the right one:
/// the collar bone with the shoulder blade; half and all of the way that the upper arm has swung from the chest, without its turn about
/// itself; the same with half of that turn; one and two thirds of the bend of the elbow; the forearm with half and with all of the turn
/// of the hand; half way between hips and thigh; one and two thirds of the bend of the knee. `crowd/joints.py` makes the weights for them.
extension Skeleton {
    public static let helperCount = 22
    /// The joints of one side in the rest pose, and the ways between them.
    private struct Joints {
        let shoulder, elbow, wrist, hip, knee, collar, toShoulder, alongArm, alongForeArm: Vec3
        init(_ side: Float) {
            func own(_ p: Vec3) -> Vec3 { Vec3(p.x * side, p.y, p.z) }
            (shoulder, elbow, wrist, hip, knee) = (own(Skeleton.shoulder), own(Skeleton.elbow), own(Skeleton.wrist), own(Skeleton.hip), own(Skeleton.knee))
            collar = own(Vec3(0.022, 1.372, 0.020))  // where the collar bone meets the breast bone
            (toShoulder, alongArm, alongForeArm) = (unit(shoulder - collar), unit(elbow - shoulder), unit(wrist - elbow))
        }
    }
    private static let joints = (left: Joints(1), right: Joints(-1))

    /// `b` are the 17 bones of one person in the world.
    public static func helpers(_ b: UnsafePointer<Bone>, into out: UnsafeMutablePointer<Bone>) {
        var next = out
        func put(_ q: Turn, _ wide: Vec3, _ at: Vec3, _ rest: Vec3) {
            let a = q.axes, x = a.x * wide.x, y = a.y * wide.y, z = a.z * wide.z
            next.pointee = Bone(x: x, y: y, z: z, t: at - (x * rest.x + y * rest.y + z * rest.z))
            next += 1
        }
        let breast = b[2], chest = Turn(of: breast), hips = Turn(of: b[0]), broad = breast.size, seat = b[0].size
        for side in 0..<2 {
            let first = side * 3, rest = side == 0 ? joints.left : joints.right
            let arm = b[5 + first], fore = b[6 + first], hand = b[7 + first], thigh = b[11 + first], shin = b[12 + first], wide = arm.size
            let upper = Turn(of: arm), lower = Turn(of: fore)

            let at = arm.point(rest.shoulder), d = at - breast.t, lies = Vec3(dot(breast.x, d), dot(breast.y, d), dot(breast.z, d)) / (broad * broad)
            put(chest * Turn(from: rest.toShoulder, to: unit(lies - rest.collar)), broad, breast.point(rest.collar), rest.collar)
            let along = rest.alongArm, (swing, turn) = (chest.inverse * upper).apart(along), swung = chest * swing
            put(chest * swing.part(0.5), (broad + wide) / 2, at, rest.shoulder)
            put(swung, wide, at, rest.shoulder)
            put(swung * Turn(axis: along, angle: turn / 2), wide, at, rest.shoulder)

            let bend = (upper.inverse * lower).thirds, middle = fore.point(rest.elbow)
            put(upper * bend.one, wide, middle, rest.elbow)
            put(upper * bend.two, wide, middle, rest.elbow)
            let down = rest.alongForeArm, (_, twist) = (lower.inverse * Turn(of: hand)).apart(down), end = hand.point(rest.wrist)
            put(lower * Turn(axis: down, angle: twist / 2), wide, end, rest.wrist)
            put(lower * Turn(axis: down, angle: twist), wide, end, rest.wrist)

            let leg = Turn(of: thigh), a = thigh.size, z = shin.size, fold = (leg.inverse * Turn(of: shin)).thirds, here = shin.point(rest.knee)
            put(hips * (hips.inverse * leg).part(0.5), (seat + a) / 2, thigh.point(rest.hip), rest.hip)
            put(leg * fold.one, mix(a, z, 1 / 3), here, rest.knee)
            put(leg * fold.two, mix(a, z, 2 / 3), here, rest.knee)
        }
    }
}

private extension Bone {
    /// How long its three axes are.
    var size: Vec3 { Vec3(length(x), length(y), length(z)) }
}

extension Turn {
    /// How a bone is turned.
    init(of b: Bone) {
        let x = GameCore.unit(b.x), y = GameCore.unit(b.y), z = GameCore.unit(b.z), sum = x.x + y.y + z.z
        if sum > 0 {
            let s = (sum + 1).squareRoot() * 2
            self.init(v: Vec3(y.z - z.y, z.x - x.z, x.y - y.x) / s, w: s / 4)
        } else if x.x >= y.y, x.x >= z.z {
            let s = max(1 + x.x - y.y - z.z, 1e-9).squareRoot() * 2
            self.init(v: Vec3(s / 4, (x.y + y.x) / s, (x.z + z.x) / s), w: (y.z - z.y) / s)
        } else if y.y >= z.z {
            let s = max(1 + y.y - x.x - z.z, 1e-9).squareRoot() * 2
            self.init(v: Vec3((x.y + y.x) / s, s / 4, (y.z + z.y) / s), w: (z.x - x.z) / s)
        } else {
            let s = max(1 + z.z - x.x - y.y, 1e-9).squareRoot() * 2
            self.init(v: Vec3((x.z + z.x) / s, (y.z + z.y) / s, s / 4), w: (x.y - y.x) / s)
        }
    }
    /// The shortest one from one direction to another.
    init(from a: Vec3, to b: Vec3) {
        let v = cross(a, b), w = 1 + dot(a, b), l = 1 / max((dot(v, v) + w * w).squareRoot(), 1e-6)
        self.init(v: v * l, w: w * l)
    }
    var inverse: Turn { Turn(v: -v, w: w) }
    /// Some of the way, the short way round.
    func part(_ k: Float) -> Turn {
        let sign: Float = w < 0 ? -1 : 1, s = length(v), a = atan2(s, w * sign) * k
        return Turn(v: v * (sign * sin(a) / max(s, 1e-9)), w: cos(a))
    }
    /// One third and two thirds of the way.
    var thirds: (one: Turn, two: Turn) {
        let sign: Float = w < 0 ? -1 : 1, s = length(v), whole = atan2(s, w * sign)
        func part(_ k: Float) -> Turn { let a = whole * k; return Turn(v: v * (sign * sin(a) / max(s, 1e-9)), w: cos(a)) }
        return (part(1 / 3), part(2 / 3))
    }
    /// Where the three axes go, as `apply` has it, without all that is multiplied by nothing.
    var axes: Axes {
        let t = 2 * v
        return Axes(
            Vec3(1 - (v.y * t.y + v.z * t.z), w * t.z + v.x * t.y, v.x * t.z - w * t.y),
            Vec3(v.y * t.x - w * t.z, 1 - (v.z * t.z + v.x * t.x), w * t.x + v.y * t.z),
            Vec3(w * t.y + v.z * t.x, v.z * t.y - w * t.x, 1 - (v.x * t.x + v.y * t.y)))
    }
    /// How far it swings the direction `u`, and the angle by which it turns about it before that.
    func apart(_ u: Vec3) -> (swing: Turn, angle: Float) {
        let swing = Turn(from: u, to: apply(u)), rest = swing.inverse * self
        return (swing, wrapped(2 * atan2(dot(rest.v, u), rest.w)))
    }
}

// MARK: - What bending and working do to the flesh

/// How strong the shapes are that the joints and muscles of a body need: each left and right, in the order of the resource file, where they
/// come after the first 24. `crowd/bend.py` makes them.
enum BodyShape: Int, CaseIterable {
    case raise, reach, front, elbow, hip, knee, biceps, triceps, deltoid, forearm, chest, back, thigh, hamstring, calf, glute, relax
    static let first = 24
}

/// How far the joints of somebody are bent.
struct Bends {
    /// Left and right: the bend of the elbow, the knee and the hip in radians; the arm near the direction where it is raised, and where it
    /// reaches across the chest, or forward above the shoulder; how far the arm is away from hanging; the heel above the ball of the foot; the share of the weight.
    var elbow = SIMD2<Float>.zero, knee = SIMD2<Float>.zero, hip = SIMD2<Float>.zero, raised = SIMD2<Float>.zero, across = SIMD2<Float>.zero
    var ahead = SIMD2<Float>.zero, away = SIMD2<Float>.zero, tiptoe = SIMD2<Float>.zero, stands = SIMD2<Float>.zero
    /// How far the trunk is bent forward, 0...1.
    var stoop: Float = 0

    init(_ b: UnsafePointer<Bone>) {
        func angle(_ a: Vec3, _ b: Vec3) -> Float { acos(clamp(dot(a, b), -1, 1)) }
        let chest = Turn(of: b[2]), hips = Turn(of: b[0])
        var ankles = SIMD2<Float>.zero
        for i in 0..<2 {
            let m = Vec3(i == 0 ? 1 : -1, 1, 1), k = i * 3, upper = Turn(of: b[5 + k]), foot = Turn(of: b[13 + k])
            // the way of each bone, in the world and in the chest
            let arm = upper.apply(Self.upperArm * m), fore = Turn(of: b[6 + k]).apply(Self.foreArm * m), thigh = Turn(of: b[11 + k]).apply(Self.thigh * m), shin = Turn(of: b[12 + k]).apply(Self.shin * m)
            let at = chest.undo(arm)
            elbow[i] = angle(arm, fore)
            knee[i] = angle(thigh, shin)
            hip[i] = angle(hips.apply(Self.thigh * m), thigh)
            ahead[i] = smooth(0.70, 0.97, dot(at, Self.ahead * m))
            raised[i] = max(smooth(0.35, 0.93, dot(at, Self.up * m)), 0.45 * smooth(0.75, 1, dot(at, Self.aside * m))) * (1 - ahead[i])
            across[i] = smooth(0.35, 0.93, dot(at, Self.front * m)) * (1 - ahead[i])
            away[i] = angle(Self.upperArm * m, at)
            tiptoe[i] = clamp(-foot.apply(Vec3(0, 0, 1)).y * 1.6)
            ankles[i] = b[13 + k].point(Vec3(Skeleton.ankle.x * m.x, 0, 0.02)).y / max(length(b[0].y), 0.01)
        }
        let left = clamp(0.5 + (ankles.y - ankles.x) / 0.08)
        stands = SIMD2(left, 1 - left)
        stoop = clamp(1 - dot(unit(b[2].y), Vec3(0, 1, 0))) * 1.6
    }
    private static let upperArm = unit(Skeleton.elbow - Skeleton.shoulder), foreArm = unit(Skeleton.wrist - Skeleton.elbow)
    private static let thigh = unit(Skeleton.knee - Skeleton.hip), shin = unit(Skeleton.ankle - Skeleton.knee)
    /// Where the arm points when the shapes `raise`, `reach` and `front` are at their full strength, as in `crowd/bend.py`. Straight to the side it takes some of the first.
    private static let up = unit(Vec3(0.34, 0.90, 0.27)), front = unit(Vec3(-0.18, -0.42, 0.89)), ahead = unit(Vec3(0.49, 0.36, 0.79)), aside = unit(Vec3(0.96, -0.10, 0))

    /// The shapes of the joints go with the bend. Those of the muscles go with the bend, the load on the arms, the effort, and with what the hands hold.
    func shapes(load: Float, effort: Float, grip: SIMD2<Float>, hold: Float) -> SIMD64<Float> {
        var s = SIMD64<Float>.zero
        let stoop = min(self.stoop, 1)
        for i in 0..<2 {
            func set(_ k: BodyShape, _ x: Float) { s[k.rawValue * 2 + i] = clamp(x) }
            let bent = clamp(elbow[i] / 1.95), folded = clamp(knee[i] / 2.2), down = smooth(0.15, 1.4, knee[i]) * stands[i]
            set(.raise, raised[i])
            set(.reach, across[i] * (1 - raised[i]))
            set(.front, ahead[i])
            set(.elbow, smooth(0.10, 2.30, elbow[i]))
            set(.hip, smooth(0.2, 1.95, hip[i]))
            set(.knee, smooth(0.10, 2.37, knee[i]))
            set(.biceps, 0.06 + bent * (0.62 + 0.38 * load) + 0.45 * load * (1 - bent) + 0.12 * effort)
            set(.triceps, 0.06 + 0.28 * effort * (1 - bent) + 0.45 * raised[i] * (1 - bent) + 0.25 * load)
            set(.deltoid, 0.05 + (0.45 + 0.25 * raised[i]) * smooth(0.35, 1.9, away[i]) + 0.45 * load + 0.10 * effort)
            set(.forearm, 0.08 + 0.55 * max(grip[i], hold) + 0.40 * load + 0.15 * effort + 0.15 * bent)
            set(.chest, 0.05 + 0.65 * (across[i] + ahead[i]) + 0.45 * load + 0.15 * effort)
            set(.back, 0.05 + load * (0.35 + 0.65 * stoop) + 0.20 * effort + 0.10 * raised[i])
            set(.thigh, 0.06 + down * (0.35 + 0.45 * load + 0.20 * effort) + stands[i] * (0.30 * load + 0.15 * effort))
            set(.hamstring, 0.05 + 0.60 * stoop * load + 0.35 * folded * (1 - stands[i]) + 0.15 * effort)
            set(.calf, 0.08 + tiptoe[i] * (0.45 + 0.35 * stands[i]) + stands[i] * (0.25 * load + 0.15 * effort) + 0.15 * down)
            set(.relax, (1 - grip[i]) * (1 - hold))
            set(.glute, 0.05 + load * (0.30 + 0.55 * stoop) * stands[i] * 1.5 + 0.20 * effort * stands[i])
        }
        return s
    }
}
