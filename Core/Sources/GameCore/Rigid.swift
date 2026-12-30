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
    /// Picked up by a worker: it no longer moves by itself or gets in the way.
    public var isHeld = false
    public var tag = 0
    var friction: Float = 0.62
    var bounce: Float
    let invMass: Float
    let invInertia: Vec3
    /// From the middle to a corner.
    let radius: Float
    var stillTime: Float = 0
    var insideBoard = true
    /// The last contact of the step before in which it was the first of the two, or -1.
    var contact = -1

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
        radius = length(half)
        let m = 8 * half.x * half.y * half.z * 2.2
        invMass = 1 / m
        let i = Vec3(half.y * half.y + half.z * half.z, half.x * half.x + half.z * half.z, half.x * half.x + half.y * half.y) * (m / 3)
        invInertia = 1 / i
    }
    public func wake() { isAsleep = false; stillTime = 0 }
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

    /// What a step needs of a body. For the length of a step these lie side by side in one array, and everything else points at them by number.
    private struct Stone {
        var position: Vec3, turn: Turn
        var velocity: Vec3, spin: Vec3
        /// How far it has moved and turned since the step began.
        var shift = Vec3.zero, twist = Vec3.zero
        let invInertia: Vec3, invMass: Float
        var isAsleep: Bool
        let isHeld: Bool, insideBoard: Bool
        var isTouching = false
        let role: Body.Role
        let friction: Float, bounce: Float, radius: Float
        let half: Vec3
        let id: Int
        /// The last of its contacts in the step before.
        let contact: Int
        let lastPosition: Vec3, lastTurn: Turn

        @inline(__always) init(_ b: Body) {
            (position, turn, velocity, spin, lastPosition, lastTurn) = (b.position, b.turn, b.velocity, b.spin, b.position, b.turn)
            (invInertia, invMass, isAsleep, isHeld, insideBoard) = (b.invInertia, b.invMass, b.isAsleep, b.isHeld, b.insideBoard)
            (role, friction, bounce, radius, half, id, contact) = (b.role, b.friction, b.bounce, b.radius, b.half, b.id, b.contact)
        }
        @inline(__always) func velocity(at r: Vec3) -> Vec3 { velocity + cross(spin, r) }
        /// A sleeping stone is as good as part of the ground: it takes no push, or it would store the motion and jump when it wakes.
        @inline(__always) mutating func push(_ j: Vec3, at r: Vec3) {
            if isAsleep { return }
            velocity += j * invMass
            spin += applyInverseInertia(cross(r, j))
        }
        @inline(__always) mutating func pull(_ j: Vec3, at r: Vec3) {
            if isAsleep { return }
            velocity -= j * invMass
            spin -= applyInverseInertia(cross(r, j))
        }
        @inline(__always) private func applyInverseInertia(_ t: Vec3) -> Vec3 { turn.apply(turn.undo(t) * invInertia) }
        /// How much it gives way to a push at `r` in the direction `d`.
        @inline(__always) func give(_ d: Vec3, at r: Vec3) -> Float {
            if isAsleep { return 0 }
            let t = cross(r, d)
            return invMass + dot(t, applyInverseInertia(t))
        }
    }
    private struct Point {
        let rA: Vec3, rB: Vec3
        let separation: Float
        var normalImpulse: Float = 0
        var tangent1: Float = 0
        var tangent2: Float = 0
        var massN: Float = 0, mass1: Float = 0, mass2: Float = 0
        var approach: Float = 0
        var peak: Float = 0
        /// In the air: neither pushes nor holds.
        var isIdle: Bool { normalImpulse == 0 && tangent1 == 0 && tangent2 == 0 }
    }
    private struct Contact {
        let a: Int
        let b: Int      // -1: something that never moves
        let normal: Vec3  // from b to a
        var t1 = Vec3.zero, t2 = Vec3.zero
        let friction: Float
        var bounce: Float
        let onGround: Bool
        /// Its points, one to four of them, in the array of all points.
        let points: Range<Int>
        /// Who touches `a`, and the contact of `a` before this one, for the step after this.
        let other: Int
        var next = -1
    }
    // Everything of one step, and the contacts of the step before. The arrays keep their room.
    private var stones: [Stone] = []
    private var contacts: [Contact] = [], points: [Point] = []
    private var oldContacts: [Contact] = [], oldPoints: [Point] = []
    private var row: [(x: Float, stone: Int)] = []
    private var outline: [Vec3] = [], clipped: [Vec3] = []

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
    public func removeAll() { bodies = [] }
    public func takeImpacts() -> [Impact] {
        defer { impacts = [] }  // to keep the room it would need a new array every time, as the old one is given away
        return impacts
    }
    public func wakeNear(_ body: Body) {
        for o in bodies where o !== body && length(o.position - body.position) < o.radius + body.radius + 0.1 { o.wake() }
    }

    // MARK: Step

    public func step(_ dt: Float) {
        stones.removeAll(keepingCapacity: true)
        for b in bodies {
            b.lastPosition = b.position
            b.lastTurn = b.turn
            b.age += dt
            if b.insideBoard && b.position.z - b.half.max() > boardFront { b.insideBoard = false }
            stones.append(Stone(b))
        }
        findContacts()
        prepare()

        let parts = 4
        let h = dt / Float(parts)
        // a contact behaves like a stiff, well damped spring rather than a hard stop
        let hertz: Float = min(30, 0.25 / h), zeta: Float = 10
        let omega = 2 * Float.pi * hertz
        let a1 = 2 * zeta + h * omega, a2 = h * omega * a1, a3 = 1 / (1 + a2)
        let soft = (bias: omega / a1, mass: a2 * a3, impulse: a3)

        for _ in 0..<parts {
            for i in stones.indices where !stones[i].isAsleep && !stones[i].isHeld {
                stones[i].velocity.y += gravity * h
                stones[i].spin *= 1 / (1 + h * 0.6)
            }
            warmStart()
            solve(h: h, soft: soft)
            for i in stones.indices where !stones[i].isAsleep && !stones[i].isHeld { move(&stones[i], h) }
            solve(h: h, soft: nil)
        }
        rebound()
        rest(dt)
    }
    @inline(__always) private func move(_ s: inout Stone, _ h: Float) {
        s.position += s.velocity * h
        s.turn.integrate(s.spin, h)
        s.shift = s.position - s.lastPosition
        let q = s.turn * Turn(v: -s.lastTurn.v, w: s.lastTurn.w)
        s.twist = q.v * (q.w < 0 ? -2 : 2)
    }

    // MARK: Contacts

    private func findContacts() {
        swap(&contacts, &oldContacts)
        swap(&points, &oldPoints)
        contacts.removeAll(keepingCapacity: true)
        points.removeAll(keepingCapacity: true)
        for i in stones.indices where !stones[i].isHeld && !stones[i].isAsleep {
            againstPlane(i, normal: Vec3(0, 1, 0), offset: ground, isGround: true) { _ in true }
            for f in fixed { againstFixed(i, f) }
            if !stones[i].insideBoard { againstBoard(i) }
        }
        row.removeAll(keepingCapacity: true)
        var reach: Float = 0
        for (i, s) in stones.enumerated() where !s.isHeld && s.role != .shard {
            row.append((s.position.x, i))
            reach = max(reach, s.radius)
        }
        row.sort { $0.x < $1.x }
        reach *= 2
        for i in row.indices {
            let a = row[i].stone
            for j in i + 1..<max(row.count, i + 1) {
                guard row[j].x - row[i].x < reach else { break }
                let b = row[j].stone
                if stones[a].isAsleep && stones[b].isAsleep { continue }
                let r = stones[a].radius + stones[b].radius, d = stones[a].position - stones[b].position
                if dot(d, d) > r * r { continue }
                if boxBox(a, stones[b].position, stones[b].turn, stones[b].half, other: b) {
                    if stones[a].isAsleep && length(stones[b].velocity) > 0.5 { stones[a].isAsleep = false }
                    if stones[b].isAsleep && length(stones[a].velocity) > 0.5 { stones[b].isAsleep = false }
                }
            }
        }
    }
    /// Adds a contact with the points that have been put down since there were `first` of them.
    private func touch(_ a: Int, _ b: Int, _ normal: Vec3, since first: Int, isGround: Bool = false) {
        contacts.append(Contact(
            a: a, b: b, normal: normal, friction: min(stones[a].friction, 0.62), bounce: stones[a].bounce, onGround: isGround, points: first..<points.count,
            other: b >= 0 ? stones[b].id : -1))
    }
    /// Of more than four points the four that matter most, each the best at something else.
    @inline(__always) private func keepFour(since first: Int, _ worth: (Point, Int) -> Float) {
        guard points.count > first + 4 else { return }
        for k in 0..<4 {
            var best = first + k
            for i in best + 1..<points.count where worth(points[i], k) > worth(points[best], k) { best = i }
            points.insert(points.remove(at: best), at: first + k)
        }
        points.removeSubrange((first + 4)...)
    }

    @inline(__always) private func againstPlane(_ i: Int, normal n: Vec3, offset: Float, isGround: Bool, _ isInside: (Vec3) -> Bool) {
        let b = stones[i], first = points.count
        guard dot(b.position, n) - offset < b.radius + 0.02 else { return }
        for k in 0..<8 {
            let r = b.turn.apply(Vec3(k & 1 == 0 ? -1 : 1, k & 2 == 0 ? -1 : 1, k & 4 == 0 ? -1 : 1) * b.half)
            let p = b.position + r
            let s = dot(p, n) - offset
            if s < 0.02, isInside(p) { points.append(Point(rA: r, rB: p - n * s, separation: s)) }
        }
        guard points.count > first else { return }
        keepFour(since: first) { p, _ in -p.separation }
        touch(i, -1, n, since: first, isGround: isGround)
    }
    private func againstBoard(_ i: Int) {
        let p = stones[i].position, foot = boardFoot, wide = boardHalfWidth
        guard abs(p.x) < wide + 0.2, p.y > foot, p.z < boardFront + 1 else { return }
        againstPlane(i, normal: Vec3(0, 0, 1), offset: boardFront, isGround: false) { $0.y > foot && abs($0.x) < wide }
    }
    private func againstFixed(_ i: Int, _ f: Fixed) {
        let r = stones[i].radius, d = stones[i].position - f.centre
        guard abs(d.x) < f.half.x + r, abs(d.y) < f.half.y + r, abs(d.z) < f.half.z + r else { return }
        if stones[i].insideBoard { return }
        _ = boxBox(i, f.centre, .none, f.half, other: -1)
    }

    /// Two boxes: find the direction in which they overlap least, then the patch where they touch.
    private func boxBox(_ i: Int, _ pB: Vec3, _ qB: Turn, _ hB: Vec3, other: Int) -> Bool {
        let pA = stones[i].position, qA = stones[i].turn, hA = stones[i].half
        let axA = Axes(qA.apply(Vec3(1, 0, 0)), qA.apply(Vec3(0, 1, 0)), qA.apply(Vec3(0, 0, 1)))
        let axB = Axes(qB.apply(Vec3(1, 0, 0)), qB.apply(Vec3(0, 1, 0)), qB.apply(Vec3(0, 0, 1)))
        let d = pA - pB, margin: Float = 0.02
        func reach(_ n: Vec3) -> Float {
            var s = hA.x * abs(dot(axA.x, n)) + hA.y * abs(dot(axA.y, n)) + hA.z * abs(dot(axA.z, n))
            s += hB.x * abs(dot(axB.x, n)) + hB.y * abs(dot(axB.y, n)) + hB.z * abs(dot(axB.z, n))
            return s
        }
        var best = -Float.infinity, normal = Vec3.zero, face = -1
        for i in 0..<6 {
            let n = i < 3 ? axA[i] : axB[i - 3]
            let s = abs(dot(d, n)) - reach(n)
            if s > margin { return false }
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
                if s > margin { return false }
                if s > best + 0.012 { best = s; normal = n; edge = true; edgeA = i; edgeB = j }
            }
        }
        if dot(normal, d) < 0 { normal = -normal }
        // whatever stands still has its points in the world
        let first = points.count, originB = other >= 0 ? pB : .zero

        if edge {
            // the two closest edges cross at one point
            var pa = pA, pb = pB
            for k in 0..<3 where k != edgeA { pa -= axA[k] * hA[k] * (dot(axA[k], normal) > 0 ? 1 : -1) }
            for k in 0..<3 where k != edgeB { pb += axB[k] * hB[k] * (dot(axB[k], normal) > 0 ? 1 : -1) }
            let u = axA[edgeA], v = axB[edgeB], w = pa - pb
            let b = dot(u, v), dd = dot(u, w), e = dot(v, w), den = max(1 - b * b, 1e-4)
            let onA = pa + u * ((b * e - dd) / den), onB = pb + v * ((e - b * dd) / den)
            points.append(Point(rA: onA - pA, rB: onB - originB, separation: best))
            touch(i, other, normal, since: first)
            return true
        }

        // clip the touching face of one box against the sides of the other
        let refIsA = face < 3
        let refAxes = refIsA ? axA : axB, incAxes = refIsA ? axB : axA
        let refHalf = refIsA ? hA : hB, incHalf = refIsA ? hB : hA
        let refCentre = refIsA ? pA : pB, incCentre = refIsA ? pB : pA
        let n = refIsA ? -normal : normal  // out of the reference box
        let axis = face % 3
        var steepest = 0, most: Float = 0
        for k in 0..<3 { let q = abs(dot(incAxes[k], n)); if q > most { most = q; steepest = k } }
        let side: Float = dot(incAxes[steepest], n) > 0 ? -1 : 1
        let i1 = (steepest + 1) % 3, i2 = (steepest + 2) % 3
        let middle = incCentre + incAxes[steepest] * (incHalf[steepest] * side)
        let e1 = incAxes[i1] * incHalf[i1], e2 = incAxes[i2] * incHalf[i2]
        outline.removeAll(keepingCapacity: true)
        outline.append(middle + e1 + e2)
        outline.append(middle - e1 + e2)
        outline.append(middle - e1 - e2)
        outline.append(middle + e1 - e2)
        for k in 0..<6 where k / 2 != axis {
            let m = refAxes[k / 2] * (k % 2 == 0 ? 1 : -1), limit = dot(refCentre, m) + refHalf[k / 2]
            clipped.removeAll(keepingCapacity: true)
            for i in outline.indices {
                let p = outline[i], q = outline[i + 1 < outline.count ? i + 1 : 0]
                let dp = dot(p, m) - limit, dq = dot(q, m) - limit
                if dp <= 0 { clipped.append(p) }
                if (dp < 0) != (dq < 0) { clipped.append(p + (q - p) * (dp / (dp - dq))) }
            }
            swap(&outline, &clipped)
        }
        let top = dot(refCentre, n) + refHalf[axis]
        for p in outline {
            let s = dot(p, n) - top
            guard s < margin else { continue }
            let onRef = p - n * s
            let onA = refIsA ? onRef : p, onB = refIsA ? p : onRef
            points.append(Point(rA: onA - pA, rB: onB - originB, separation: s))
        }
        guard points.count > first else { return false }
        // the four that lie furthest apart
        let t = abs(normal.x) < 0.7 ? cross(normal, Vec3(1, 0, 0)) : cross(normal, Vec3(0, 1, 0)), u = cross(normal, t)
        keepFour(since: first) { p, k in dot(p.rA, k == 0 ? t + u : k == 1 ? t - u : k == 2 ? -t - u : u - t) }
        touch(i, other, normal, since: first, isGround: other < 0 && normal.y > 0.7)
        return true
    }

    // MARK: Solving

    private func prepare() {
        for i in contacts.indices {
            let c = contacts[i], a = stones[c.a], n = c.normal
            let t = abs(n.x) < 0.7 ? cross(n, Vec3(1, 0, 0)) : cross(n, Vec3(0, 1, 0)), t1 = t / length(t), t2 = cross(n, t1)
            (contacts[i].t1, contacts[i].t2) = (t1, t2)
            if c.b >= 0 { contacts[i].bounce = max(a.bounce, stones[c.b].bounce) }
            // the contact between the same two in the step before
            var old = a.contact
            while old >= 0, oldContacts[old].other != c.other { old = oldContacts[old].next }
            for j in c.points {
                var p = points[j], v = a.velocity(at: p.rA)
                func mass(_ d: Vec3) -> Float {
                    var k = a.give(d, at: p.rA)
                    if c.b >= 0 { k += stones[c.b].give(d, at: p.rB) }
                    return 1 / max(k, 1e-6)
                }
                p.massN = mass(n)
                p.mass1 = mass(t1)
                p.mass2 = mass(t2)
                if c.b >= 0 { v -= stones[c.b].velocity(at: p.rB) }
                p.approach = dot(v, n)
                if old >= 0, let o = oldContacts[old].points.first(where: { length(oldPoints[$0].rA - p.rA) < 0.06 }) {
                    p.normalImpulse = oldPoints[o].normalImpulse
                    p.tangent1 = oldPoints[o].tangent1
                    p.tangent2 = oldPoints[o].tangent2
                }
                points[j] = p
            }
        }
    }
    private func warmStart() {
        forEachPoint { p, c, a, b in
            if p.isIdle { return }
            let j = c.normal * p.normalImpulse + c.t1 * p.tangent1 + c.t2 * p.tangent2
            a.pointee.push(j, at: p.rA)
            b?.pointee.pull(j, at: p.rB)
        }
    }
    private func solve(h: Float, soft: (bias: Float, mass: Float, impulse: Float)?) {
        forEachPoint { p, c, a, b in
            var d = a.pointee.shift + cross(a.pointee.twist, p.rA)
            if let b { d -= b.pointee.shift + cross(b.pointee.twist, p.rB) }
            let s = p.separation + dot(d, c.normal)
            var bias: Float = 0, mass: Float = 1, give: Float = 0
            if s > 0 {
                bias = s / h
            } else if let soft {
                bias = max(soft.bias * (s + 0.004 > 0 ? 0 : s + 0.004), -3)
                mass = soft.mass
                give = soft.impulse
            }
            var v = a.pointee.velocity(at: p.rA)
            if let b { v -= b.pointee.velocity(at: p.rB) }
            var impulse = -p.massN * mass * (dot(v, c.normal) + bias) - give * p.normalImpulse
            let total = max(p.normalImpulse + impulse, 0)
            impulse = total - p.normalImpulse
            if impulse == 0 && p.isIdle { return }
            p.normalImpulse = total
            p.peak = max(p.peak, total)
            a.pointee.push(c.normal * impulse, at: p.rA)
            b?.pointee.pull(c.normal * impulse, at: p.rB)

            v = a.pointee.velocity(at: p.rA)
            if let b { v -= b.pointee.velocity(at: p.rB) }
            let most = c.friction * p.normalImpulse
            var x = p.tangent1 - p.mass1 * dot(v, c.t1), y = p.tangent2 - p.mass2 * dot(v, c.t2)
            let l = (x * x + y * y).squareRoot()
            if l > most { let k = l > 0 ? most / l : 0; x *= k; y *= k }
            let across = c.t1 * (x - p.tangent1) + c.t2 * (y - p.tangent2)
            a.pointee.push(across, at: p.rA)
            b?.pointee.pull(across, at: p.rB)
            p.tangent1 = x
            p.tangent2 = y
        }
    }
    /// One point after the other, each building on what the one before it did, with its contact and the one or two stones that meet there.
    @inline(__always)
    private func forEachPoint(_ body: (inout Point, Contact, UnsafeMutablePointer<Stone>, UnsafeMutablePointer<Stone>?) -> Void) {
        points.withUnsafeMutableBufferPointer { points in
            stones.withUnsafeMutableBufferPointer { stones in
                guard let first = stones.baseAddress else { return }
                for c in contacts { for i in c.points { body(&points[i], c, first + c.a, c.b >= 0 ? first + c.b : nil) } }
            }
        }
    }
    private func rebound() {
        for c in contacts {
            var hardest: Float = 0, at = Vec3.zero
            for j in c.points {
                let p = points[j]
                guard p.peak > 0 else { continue }
                if -p.approach > hardest { hardest = -p.approach; at = stones[c.a].position + p.rA }
                guard p.approach < -1.4 else { continue }
                var v = stones[c.a].velocity(at: p.rA)
                if c.b >= 0 { v -= stones[c.b].velocity(at: p.rB) }
                let impulse = max(p.normalImpulse - p.massN * (dot(v, c.normal) + c.bounce * p.approach), 0) - p.normalImpulse
                points[j].normalImpulse += impulse
                stones[c.a].push(c.normal * impulse, at: p.rA)
                if c.b >= 0 { stones[c.b].pull(c.normal * impulse, at: p.rB) }
            }
            guard hardest > 1.2 else { continue }
            let half = stones[c.a].half
            impacts.append(Impact(at: at, speed: hardest, role: stones[c.a].role, onGround: c.onGround, size: 2 * powf(half.x * half.y * half.z, 1 / 3)))
        }
    }
    /// Gives everything back to the bodies. Whoever has hardly moved for a while and touches something falls asleep.
    private func rest(_ dt: Float) {
        for b in bodies { b.contact = -1 }
        for i in contacts.indices {
            let c = contacts[i], b = bodies[c.a]
            contacts[i].next = b.contact
            b.contact = i
            stones[c.a].isTouching = true
            if c.b >= 0 { stones[c.b].isTouching = true }
        }
        for (b, s) in zip(bodies, stones) where !s.isHeld && !s.isAsleep {
            if b.isAsleep { b.wake() }
            let still = dot(s.velocity, s.velocity) < 0.010 && dot(s.spin, s.spin) < 0.05 && s.isTouching
            b.stillTime = still ? b.stillTime + dt : 0
            b.isAsleep = b.stillTime > 0.45
            b.position = s.position
            b.turn = s.turn
            b.velocity = b.isAsleep ? .zero : s.velocity
            b.spin = b.isAsleep ? .zero : s.spin
        }
    }
}
