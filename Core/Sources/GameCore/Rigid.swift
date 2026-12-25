import Foundation

public typealias Vec3 = SIMD3<Float>

@inline(__always) func dot(_ a: Vec3, _ b: Vec3) -> Float { a.x * b.x + a.y * b.y + a.z * b.z }
@inline(__always) func cross(_ a: Vec3, _ b: Vec3) -> Vec3 {
    Vec3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x)
}
@inline(__always) func length(_ a: Vec3) -> Float { dot(a, a).squareRoot() }

/// A rotation, as a unit quaternion.
public struct Turn: Sendable {
    public var v: Vec3
    public var w: Float
    public static let none = Turn(v: .zero, w: 1)
    public init(v: Vec3, w: Float) { self.v = v; self.w = w }
    public init(axis: Vec3, angle: Float) {
        let l = max(length(axis), 1e-6), s = sin(angle / 2)
        v = axis / l * s
        w = cos(angle / 2)
    }
    @inline(__always) public func apply(_ p: Vec3) -> Vec3 {
        let t = 2 * cross(v, p)
        return p + w * t + cross(v, t)
    }
    @inline(__always) public func undo(_ p: Vec3) -> Vec3 {
        let t = 2 * cross(-v, p)
        return p + w * t + cross(-v, t)
    }
    public static func * (a: Turn, b: Turn) -> Turn {
        Turn(v: a.w * b.v + b.w * a.v + cross(a.v, b.v), w: a.w * b.w - dot(a.v, b.v))
    }
    mutating func integrate(_ spin: Vec3, _ dt: Float) {
        let q = Turn(v: spin * (0.5 * dt), w: 0) * self
        v += q.v
        w += q.w
        let l = 1 / (dot(v, v) + w * w).squareRoot()
        v *= l
        w *= l
    }
    /// Part of the way from this rotation to another.
    public func towards(_ b: Turn, _ k: Float) -> Turn {
        let s: Float = dot(v, b.v) + w * b.w < 0 ? -1 : 1
        var q = Turn(v: v + (b.v * s - v) * k, w: w + (b.w * s - w) * k)
        let l = 1 / max((dot(q.v, q.v) + q.w * q.w).squareRoot(), 1e-6)
        q.v *= l
        q.w *= l
        return q
    }
}

/// A box of stone. Everything loose in the game is one of these.
public final class Body {
    public enum Role: Sendable { case block, keystone, capstone, shard }

    public let id: Int
    public let role: Role
    public var position: Vec3
    public var turn: Turn
    public var velocity: Vec3
    public var spin: Vec3
    public let half: Vec3
    /// The last step's pose, so that drawing can sit between two steps.
    public internal(set) var lastPosition: Vec3
    public internal(set) var lastTurn: Turn
    public internal(set) var isAsleep = false
    public internal(set) var age: Float = 0
    public internal(set) var touchedGround = false
    /// Picked up by a worker: it no longer moves by itself or gets in the way.
    public var isHeld = false
    public var tag = 0
    var friction: Float = 0.62
    var bounce: Float
    let invMass: Float
    let invInertia: Vec3
    var stillTime: Float = 0
    var insideBoard = true
    var index = 0

    init(id: Int, role: Role, position: Vec3, turn: Turn, half: Vec3, velocity: Vec3, spin: Vec3, bounce: Float) {
        self.id = id
        self.role = role
        self.position = position
        self.turn = turn
        self.half = half
        self.velocity = velocity
        self.spin = spin
        self.bounce = bounce
        lastPosition = position
        lastTurn = turn
        let m = 8 * half.x * half.y * half.z * 2.2
        invMass = 1 / m
        let i = Vec3(half.y * half.y + half.z * half.z, half.x * half.x + half.z * half.z, half.x * half.x + half.y * half.y) * (m / 3)
        invInertia = 1 / i
    }
    public func wake() { isAsleep = false; stillTime = 0 }
    @inline(__always) func applyInverseInertia(_ t: Vec3) -> Vec3 { turn.apply(turn.undo(t) * invInertia) }
}

public struct Fixed: Sendable {
    public var centre: Vec3
    public var half: Vec3
    public init(centre: Vec3, half: Vec3) { self.centre = centre; self.half = half }
}

public struct Impact: Sendable {
    public var at: Vec3
    public var speed: Float
    public var role: Body.Role
    public var onGround: Bool
    /// The edge of a cube with as much stone in it.
    public var size: Float
}

/// Falling, tumbling and stacking stone. Soft contacts solved in small steps, so piles come to rest without a shiver.
public final class RigidWorld {
    public private(set) var bodies: [Body] = []
    public private(set) var impacts: [Impact] = []
    public var gravity: Float = -19
    public var fixed: [Fixed] = []
    public let ground: Float
    /// The face of the board: loose stone starts behind it, comes out, and then can only bounce off.
    public var boardFront: Float = 0.55
    public var boardHalfWidth: Float = 5.3
    public var boardFoot: Float = -5.4
    private var nextID = 0

    private struct Point {
        var rA: Vec3, rB: Vec3
        var separation: Float
        var normalImpulse: Float = 0
        var tangent1: Float = 0
        var tangent2: Float = 0
        var massN: Float = 0, mass1: Float = 0, mass2: Float = 0
        var approach: Float = 0
        var peak: Float = 0
    }
    private struct Contact {
        var a: Int
        var b: Int      // -1: something that never moves
        var normal: Vec3  // from b to a
        var t1 = Vec3.zero, t2 = Vec3.zero
        var friction: Float
        var bounce: Float
        var points: [Point]
        var onGround: Bool
    }
    private struct Key: Hashable { let a, b: Int }
    private var remembered: [Key: [Point]] = [:]

    public init(ground: Float) { self.ground = ground }

    @discardableResult
    public func add(_ role: Body.Role, at p: Vec3, half: Vec3, turn: Turn = .none, velocity: Vec3 = .zero, spin: Vec3 = .zero, bounce: Float = 0.18) -> Body {
        nextID += 1
        let b = Body(id: nextID, role: role, position: p, turn: turn, half: half, velocity: velocity, spin: spin, bounce: bounce)
        b.insideBoard = p.z - half.max() < boardFront
        bodies.append(b)
        return b
    }
    public func remove(_ body: Body) {
        wakeNear(body)
        bodies.removeAll { $0 === body }
    }
    public func removeAll() { bodies = []; remembered = [:] }
    public func takeImpacts() -> [Impact] {
        defer { impacts.removeAll(keepingCapacity: true) }
        return impacts
    }
    public func wakeNear(_ body: Body) {
        for o in bodies where o !== body && length(o.position - body.position) < length(o.half) + length(body.half) + 0.1 { o.wake() }
    }

    // MARK: Step

    public func step(_ dt: Float) {
        for (i, b) in bodies.enumerated() {
            b.index = i
            b.lastPosition = b.position
            b.lastTurn = b.turn
            b.age += dt
            if b.insideBoard && b.position.z - b.half.max() > boardFront { b.insideBoard = false }
        }
        var contacts = findContacts()
        prepare(&contacts)

        let parts = 4
        let h = dt / Float(parts)
        // a contact behaves like a stiff, well damped spring rather than a hard stop
        let hertz: Float = min(30, 0.25 / h), zeta: Float = 10
        let omega = 2 * Float.pi * hertz
        let a1 = 2 * zeta + h * omega, a2 = h * omega * a1, a3 = 1 / (1 + a2)
        let soft = (bias: omega / a1, mass: a2 * a3, impulse: a3)

        for _ in 0..<parts {
            for b in bodies where !b.isAsleep && !b.isHeld {
                b.velocity.y += gravity * h
                b.spin *= 1 / (1 + h * 0.6)
            }
            warmStart(contacts)
            solve(&contacts, h: h, soft: soft)
            for b in bodies where !b.isAsleep && !b.isHeld {
                b.position += b.velocity * h
                b.turn.integrate(b.spin, h)
            }
            solve(&contacts, h: h, soft: nil)
        }
        rebound(&contacts)
        remember(contacts)
        rest(dt, contacts)
    }

    // MARK: Contacts

    private func findContacts() -> [Contact] {
        var out: [Contact] = []
        let live = bodies.filter { !$0.isHeld }
        for b in live where !b.isAsleep {
            againstGround(b, &out)
            for f in fixed { againstFixed(b, f, &out) }
            if !b.insideBoard { againstBoard(b, &out) }
        }
        let stones = live.filter { $0.role != .shard }.sorted { $0.position.x < $1.position.x }
        let reach = (stones.map { length($0.half) }.max() ?? 0) * 2
        for i in stones.indices {
            let a = stones[i]
            var j = i + 1
            while j < stones.count, stones[j].position.x - a.position.x < reach {
                let b = stones[j]
                j += 1
                if a.isAsleep && b.isAsleep { continue }
                let r = length(a.half) + length(b.half), d = a.position - b.position
                if dot(d, d) > r * r { continue }
                if let c = boxBox(a, b.position, b.turn, b.half, other: b.index) {
                    out.append(c)
                    if a.isAsleep && length(b.velocity) > 0.5 { a.wake() }
                    if b.isAsleep && length(a.velocity) > 0.5 { b.wake() }
                }
            }
        }
        return out
    }

    private static let corners: [Vec3] = [
        Vec3(-1, -1, -1), Vec3(1, -1, -1), Vec3(-1, 1, -1), Vec3(1, 1, -1), Vec3(-1, -1, 1), Vec3(1, -1, 1), Vec3(-1, 1, 1), Vec3(1, 1, 1),
    ]

    private func againstPlane(_ b: Body, normal n: Vec3, offset: Float, ground: Bool, _ out: inout [Contact], limit: ((Vec3) -> Bool)? = nil) {
        guard dot(b.position, n) - offset < length(b.half) + 0.02 else { return }
        var points: [Point] = []
        for c in Self.corners {
            let r = b.turn.apply(c * b.half)
            let p = b.position + r
            let s = dot(p, n) - offset
            if s < 0.02, limit?(p) ?? true { points.append(Point(rA: r, rB: p - n * s, separation: s)) }
        }
        guard !points.isEmpty else { return }
        if points.count > 4 { points.sort { $0.separation < $1.separation }; points.removeSubrange(4...) }
        out.append(Contact(a: b.index, b: -1, normal: n, friction: b.friction, bounce: b.bounce, points: points, onGround: ground))
    }
    private func againstGround(_ b: Body, _ out: inout [Contact]) {
        againstPlane(b, normal: Vec3(0, 1, 0), offset: ground, ground: true, &out)
    }
    private func againstBoard(_ b: Body, _ out: inout [Contact]) {
        guard abs(b.position.x) < boardHalfWidth + 0.2, b.position.y > boardFoot, b.position.z < boardFront + 1 else { return }
        againstPlane(b, normal: Vec3(0, 0, 1), offset: boardFront, ground: false, &out) { [boardFoot, boardHalfWidth] p in
            p.y > boardFoot && abs(p.x) < boardHalfWidth
        }
    }
    private func againstFixed(_ b: Body, _ f: Fixed, _ out: inout [Contact]) {
        let r = length(b.half), d = b.position - f.centre
        guard abs(d.x) < f.half.x + r, abs(d.y) < f.half.y + r, abs(d.z) < f.half.z + r else { return }
        if b.insideBoard { return }
        if var c = boxBox(b, f.centre, .none, f.half, other: -1) {
            c.onGround = c.normal.y > 0.7
            out.append(c)
        }
    }

    /// Two boxes: find the direction in which they overlap least, then the patch where they touch.
    private func boxBox(_ a: Body, _ pB: Vec3, _ qB: Turn, _ hB: Vec3, other: Int) -> Contact? {
        let axA = [a.turn.apply(Vec3(1, 0, 0)), a.turn.apply(Vec3(0, 1, 0)), a.turn.apply(Vec3(0, 0, 1))]
        let axB = [qB.apply(Vec3(1, 0, 0)), qB.apply(Vec3(0, 1, 0)), qB.apply(Vec3(0, 0, 1))]
        let hA = a.half, d = a.position - pB, margin: Float = 0.02
        func reach(_ n: Vec3) -> Float {
            var s = hA.x * abs(dot(axA[0], n)) + hA.y * abs(dot(axA[1], n)) + hA.z * abs(dot(axA[2], n))
            s += hB.x * abs(dot(axB[0], n)) + hB.y * abs(dot(axB[1], n)) + hB.z * abs(dot(axB[2], n))
            return s
        }
        var best = -Float.infinity, normal = Vec3.zero, face = -1
        for i in 0..<6 {
            let n = i < 3 ? axA[i] : axB[i - 3]
            let s = abs(dot(d, n)) - reach(n)
            if s > margin { return nil }
            if s > best + 0.001 { best = s; normal = n; face = i }
        }
        var edge = false, edgeA = 0, edgeB = 0
        for i in 0..<3 {
            for j in 0..<3 {
                var n = cross(axA[i], axB[j])
                let l = length(n)
                if l < 0.05 { continue }
                n /= l
                let s = abs(dot(d, n)) - reach(n)
                if s > margin { return nil }
                if s > best + 0.012 { best = s; normal = n; edge = true; edgeA = i; edgeB = j }
            }
        }
        if dot(normal, d) < 0 { normal = -normal }
        let friction = min(a.friction, 0.62), bounce = a.bounce

        if edge {
            // the two closest edges cross at one point
            var pa = a.position, pb = pB
            for k in 0..<3 where k != edgeA { pa -= axA[k] * hA[k] * (dot(axA[k], normal) > 0 ? 1 : -1) }
            for k in 0..<3 where k != edgeB { pb += axB[k] * hB[k] * (dot(axB[k], normal) > 0 ? 1 : -1) }
            let u = axA[edgeA], v = axB[edgeB], w = pa - pb
            let b = dot(u, v), dd = dot(u, w), e = dot(v, w), den = max(1 - b * b, 1e-4)
            let onA = pa + u * ((b * e - dd) / den), onB = pb + v * ((e - b * dd) / den)
            let p = Point(rA: onA - a.position, rB: other >= 0 ? onB - pB : onB, separation: best)
            return Contact(a: a.index, b: other, normal: normal, friction: friction, bounce: bounce, points: [p], onGround: false)
        }

        // clip the touching face of one box against the sides of the other
        let refIsA = face < 3
        let refAxes = refIsA ? axA : axB, incAxes = refIsA ? axB : axA
        let refHalf = refIsA ? hA : hB, incHalf = refIsA ? hB : hA
        let refCentre = refIsA ? a.position : pB, incCentre = refIsA ? pB : a.position
        let n = refIsA ? -normal : normal  // out of the reference box
        let axis = face % 3
        var steepest = 0, most: Float = 0
        for k in 0..<3 { let q = abs(dot(incAxes[k], n)); if q > most { most = q; steepest = k } }
        let side: Float = dot(incAxes[steepest], n) > 0 ? -1 : 1
        let i1 = (steepest + 1) % 3, i2 = (steepest + 2) % 3
        let middle = incCentre + incAxes[steepest] * (incHalf[steepest] * side)
        let e1 = incAxes[i1] * incHalf[i1], e2 = incAxes[i2] * incHalf[i2]
        var poly = [middle + e1 + e2, middle - e1 + e2, middle - e1 - e2, middle + e1 - e2]
        for k in 0..<3 where k != axis {
            for s in [Float(1), -1] {
                let m = refAxes[k] * s, limit = dot(refCentre, m) + refHalf[k]
                var next: [Vec3] = []
                for i in poly.indices {
                    let p = poly[i], q = poly[(i + 1) % poly.count]
                    let dp = dot(p, m) - limit, dq = dot(q, m) - limit
                    if dp <= 0 { next.append(p) }
                    if (dp < 0) != (dq < 0) { next.append(p + (q - p) * (dp / (dp - dq))) }
                }
                poly = next
                if poly.isEmpty { return nil }
            }
        }
        let top = dot(refCentre, n) + refHalf[axis]
        var points: [Point] = []
        for p in poly {
            let s = dot(p, n) - top
            guard s < margin else { continue }
            let onRef = p - n * s
            let onA = refIsA ? onRef : p, onB = refIsA ? p : onRef
            points.append(Point(rA: onA - a.position, rB: other >= 0 ? onB - pB : onB, separation: s))
        }
        guard !points.isEmpty else { return nil }
        if points.count > 4 { points = fourWidest(points, normal) }
        return Contact(a: a.index, b: other, normal: normal, friction: friction, bounce: bounce, points: points, onGround: false)
    }

    private func fourWidest(_ p: [Point], _ n: Vec3) -> [Point] {
        let t = abs(n.x) < 0.7 ? cross(n, Vec3(1, 0, 0)) : cross(n, Vec3(0, 1, 0)), u = cross(n, t)
        var out: [Point] = [], used = Set<Int>()
        for d in [t + u, t - u, -t - u, u - t] {
            if let i = p.indices.filter({ !used.contains($0) }).max(by: { dot(p[$0].rA, d) < dot(p[$1].rA, d) }) { used.insert(i); out.append(p[i]) }
        }
        return out
    }

    // MARK: Solving

    private func prepare(_ contacts: inout [Contact]) {
        for i in contacts.indices {
            let a = bodies[contacts[i].a], b = contacts[i].b >= 0 ? bodies[contacts[i].b] : nil
            let n = contacts[i].normal
            let t1 = abs(n.x) < 0.7 ? cross(n, Vec3(1, 0, 0)) : cross(n, Vec3(0, 1, 0))
            contacts[i].t1 = t1 / length(t1)
            contacts[i].t2 = cross(n, contacts[i].t1)
            if let b { contacts[i].bounce = max(a.bounce, b.bounce) }
            let old = remembered[Key(a: a.id, b: b?.id ?? -1)]
            for j in contacts[i].points.indices {
                var p = contacts[i].points[j]
                func mass(_ d: Vec3) -> Float {
                    let ra = cross(p.rA, d)
                    var k = a.isAsleep ? 0 : a.invMass + dot(ra, a.applyInverseInertia(ra))
                    if let b, !b.isAsleep { let rb = cross(p.rB, d); k += b.invMass + dot(rb, b.applyInverseInertia(rb)) }
                    return 1 / max(k, 1e-6)
                }
                p.massN = mass(n)
                p.mass1 = mass(contacts[i].t1)
                p.mass2 = mass(contacts[i].t2)
                var v = a.velocity + cross(a.spin, p.rA)
                if let b { v -= b.velocity + cross(b.spin, p.rB) }
                p.approach = dot(v, n)
                if let o = old?.first(where: { length($0.rA - p.rA) < 0.06 }) {
                    p.normalImpulse = o.normalImpulse
                    p.tangent1 = o.tangent1
                    p.tangent2 = o.tangent2
                }
                p.separation -= separation(contacts[i], p, a, b)  // kept as the part that does not change with motion
                contacts[i].points[j] = p
            }
        }
    }
    @inline(__always)
    private func separation(_ c: Contact, _ p: Point, _ a: Body, _ b: Body?) -> Float {
        let da = a.position - a.lastPosition + cross(small(a), p.rA)
        guard let b else { return dot(da, c.normal) }
        return dot(da - (b.position - b.lastPosition + cross(small(b), p.rB)), c.normal)
    }
    /// How far a body has turned since the step began.
    @inline(__always) private func small(_ b: Body) -> Vec3 {
        let q = b.turn * Turn(v: -b.lastTurn.v, w: b.lastTurn.w)
        return q.v * (q.w < 0 ? -2 : 2)
    }
    /// A sleeping stone is as good as part of the ground: it takes no push, or it would store the motion and jump when it wakes.
    @inline(__always) private func push(_ a: Body, _ b: Body?, _ p: Point, _ j: Vec3) {
        if !a.isAsleep {
            a.velocity += j * a.invMass
            a.spin += a.applyInverseInertia(cross(p.rA, j))
        }
        if let b, !b.isAsleep {
            b.velocity -= j * b.invMass
            b.spin -= b.applyInverseInertia(cross(p.rB, j))
        }
    }
    private func warmStart(_ contacts: [Contact]) {
        for c in contacts {
            let a = bodies[c.a], b = c.b >= 0 ? bodies[c.b] : nil
            for p in c.points { push(a, b, p, c.normal * p.normalImpulse + c.t1 * p.tangent1 + c.t2 * p.tangent2) }
        }
    }
    private func solve(_ contacts: inout [Contact], h: Float, soft: (bias: Float, mass: Float, impulse: Float)?) {
        for i in contacts.indices {
            let c = contacts[i], a = bodies[c.a], b = c.b >= 0 ? bodies[c.b] : nil
            if a.isAsleep && (b?.isAsleep ?? true) { continue }
            for j in c.points.indices {
                var p = c.points[j]
                let s = p.separation + separation(c, p, a, b)
                var bias: Float = 0, mass: Float = 1, give: Float = 0
                if s > 0 {
                    bias = s / h
                } else if let soft {
                    bias = max(soft.bias * (s + 0.004 > 0 ? 0 : s + 0.004), -3)
                    mass = soft.mass
                    give = soft.impulse
                }
                var v = a.velocity + cross(a.spin, p.rA)
                if let b { v -= b.velocity + cross(b.spin, p.rB) }
                var impulse = -p.massN * mass * (dot(v, c.normal) + bias) - give * p.normalImpulse
                let total = max(p.normalImpulse + impulse, 0)
                impulse = total - p.normalImpulse
                p.normalImpulse = total
                p.peak = max(p.peak, total)
                push(a, b, p, c.normal * impulse)

                v = a.velocity + cross(a.spin, p.rA)
                if let b { v -= b.velocity + cross(b.spin, p.rB) }
                let most = c.friction * p.normalImpulse
                var x = p.tangent1 - p.mass1 * dot(v, c.t1), y = p.tangent2 - p.mass2 * dot(v, c.t2)
                let l = (x * x + y * y).squareRoot()
                if l > most { let k = l > 0 ? most / l : 0; x *= k; y *= k }
                push(a, b, p, c.t1 * (x - p.tangent1) + c.t2 * (y - p.tangent2))
                p.tangent1 = x
                p.tangent2 = y
                contacts[i].points[j] = p
            }
        }
    }
    private func rebound(_ contacts: inout [Contact]) {
        for i in contacts.indices {
            let c = contacts[i], a = bodies[c.a], b = c.b >= 0 ? bodies[c.b] : nil
            var hardest: Float = 0, at = Vec3.zero
            for j in c.points.indices {
                var p = c.points[j]
                guard p.peak > 0 else { continue }
                if -p.approach > hardest { hardest = -p.approach; at = a.position + p.rA }
                guard p.approach < -1.4 else { continue }
                var v = a.velocity + cross(a.spin, p.rA)
                if let b { v -= b.velocity + cross(b.spin, p.rB) }
                let impulse = max(p.normalImpulse - p.massN * (dot(v, c.normal) + c.bounce * p.approach), 0) - p.normalImpulse
                p.normalImpulse += impulse
                push(a, b, p, c.normal * impulse)
                contacts[i].points[j] = p
            }
            if hardest > 1.2 { impacts.append(Impact(at: at, speed: hardest, role: a.role, onGround: c.onGround, size: 2 * powf(a.half.x * a.half.y * a.half.z, 1 / 3))) }
            if c.onGround { a.touchedGround = true }
        }
    }
    private func remember(_ contacts: [Contact]) {
        remembered.removeAll(keepingCapacity: true)
        for c in contacts { remembered[Key(a: bodies[c.a].id, b: c.b >= 0 ? bodies[c.b].id : -1)] = c.points }
    }
    private func rest(_ dt: Float, _ contacts: [Contact]) {
        var held = Set<Int>()
        for c in contacts { held.insert(c.a); if c.b >= 0 { held.insert(c.b) } }
        for b in bodies where !b.isHeld && !b.isAsleep {
            let still = dot(b.velocity, b.velocity) < 0.010 && dot(b.spin, b.spin) < 0.05 && held.contains(b.index)
            b.stillTime = still ? b.stillTime + dt : 0
            if b.stillTime > 0.45 {
                b.isAsleep = true
                b.velocity = .zero
                b.spin = .zero
            }
        }
    }
}
