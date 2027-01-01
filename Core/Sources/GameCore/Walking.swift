import Foundation

/// How the crew gets about without bumping into each other. Everybody looks two seconds ahead and picks the way that is free for
/// longest and leads there most directly; whoever walks behind somebody else takes on their pace; and those who still end up
/// shoulder to shoulder ease apart. They all keep to the left, so that those who come and those who go do not meet head on.
extension Crew {
    /// What people see of each other: a person or a stone, seen from where they are.
    struct Obstacle {
        let at: Vec3, velocity: Vec3
        let radius: Float
    }

    /// The room that one person takes up, and how far ahead they look, in seconds.
    private static let elbows: Float = 0.44, lookAhead: Float = 2
    /// The directions that somebody weighs up, from the right to the left: how far off the direct one, and the cosine and sine of that.
    private static let fan = (-7...7).map { let a = Float($0) * 0.2; return (angle: a, c: cos(a), s: sin(a)) }

    /// One step along the way. Returns true on arrival.
    func walk(_ w: Worker, _ pace: Float, _ dt: Float) -> Bool {
        w.isWalking = true
        guard let leg = nextLeg(w, dt) else { return true }
        let goal = leg.goal, l = leg.left, stops = leg.isLast && w.task != .back, pushing = patienceLeft(w, l, dt)

        // a run needs room: whoever has caught up with somebody walks for a while
        w.calm = max(0, w.calm - dt)
        let top = pace > 1.6 && w.calm > 0 ? 1.4 : pace
        let limit = stops ? min(top, max(0.22, (3.8 * max(0, l - leg.near)).squareRoot())) : top

        // where to, and how fast
        let direct = alongTheWay(w, goal, l), isClose = stops && l < 0.35
        // one bit for each of the others who are near
        var near: UInt64 = 0
        if !isClose { for o in workers where o !== w && !o.isTreading && abs(o.at.y - w.at.y) < 0.8 && length(flat(o.at - w.at)) < 3.2 { near |= 1 << o.index } }
        var veer: Float = 0, free = Self.lookAhead
        if !isClose { (veer, free) = freeWay(w, direct, leg.isLast ? l : nil, max(limit, 0.7), pushing, near) }
        w.veer += (veer - w.veer) * (1 - exp(-6 * dt))
        let way = turned(direct, w.veer)
        let allowed = isClose ? limit : paceBehind(w, way, limit, pushing, near)
        if top > 1.6, allowed < 1.7, allowed < limit { w.calm = isGathered ? 0.3 : 1.5 }
        let want = min(limit, allowed, limit * clamp(free / 0.7))
        w.isClose = isClose

        // the body turns first and the feet follow: hardly ever sideways, and round a sharp corner slowly
        let ahead = Vec3(sin(w.turn), 0, cos(w.turn)), left = Vec3(ahead.z, 0, -ahead.x)
        var forward: Float, sideways: Float
        if stops, l < 0.25 {
            // the last few inches in any direction, with small steps
            let f = dot(direct, ahead), s = dot(direct, left), k = min(want, 0.28 / max(0.05, f > 0 ? abs(s) : 1))
            (forward, sideways) = (f * k, s * k)
        } else {
            let f = dot(way, ahead), s = dot(way, left)
            if stops, l < 0.8 { forward = want * max(f, 0) } else { forward = f > -0.35 ? want * mix(0.12, 1, clamp((f + 0.35) / 1.2)) : 0 }
            sideways = clamp(want * s, -0.28, 0.28)
        }
        w.forward += clamp(forward - w.forward, -3.4 * dt, 2.4 * dt)
        w.sideways += clamp(sideways - w.sideways, -2.4 * dt, 2.4 * dt)
        if want > 0.05 || length(w.velocity) > 0.2 { w.facing = atan2(way.x, way.z) }
        w.velocity = ahead * w.forward + left * w.sideways
        // the ramp may have risen since the way was laid out
        let floor = site.height(at: goal) ?? goal.y
        let stride = w.velocity * dt, gain = clamp(dot(stride, direct), 0, l), rise = (floor - w.at.y) / max(l, 0.001)
        let slope = l > 0.3 ? rise : w.slope * 0.9
        w.slope += (slope - w.slope) * (1 - exp(-9 * dt))
        w.at += stride
        w.at.y += rise * gain
        return false
    }
    /// Comes to a stand. For everybody who has nowhere to go.
    func comeToRest(_ w: Worker, _ dt: Float) {
        let v = length(w.velocity)
        guard v > 0.01 else { return halt(w) }
        let k = max(0, v - 3.4 * dt) / v
        w.forward *= k
        w.sideways *= k
        w.velocity *= k
        w.at += w.velocity * dt
    }
    func halt(_ w: Worker) {
        (w.forward, w.sideways, w.velocity, w.push) = (0, 0, .zero, .zero)
    }
    /// Those who are on their way somewhere. Everybody else stands.
    func isUnderWay(_ w: Worker) -> Bool {
        switch w.task {
        case .home, .fetch, .haul, .back, .toStone: return true
        case .rest, .lift, .lay, .dress: return false
        }
    }

    // MARK: The way

    /// The point to walk to, once those that have been reached are ticked off. Nothing when the last one is.
    private func nextLeg(_ w: Worker, _ dt: Float) -> (goal: Vec3, left: Float, near: Float, isLast: Bool)? {
        while w.step < w.path.count {
            let goal = w.path[w.step], isLast = w.step == w.path.count - 1, l = length(flat(goal - w.at))
            // corners are cut, and coming back the last point is only a place to look round from: nobody queues for it
            var near: Float = isLast ? (w.task == .back ? 0.9 : 0) : w.at.y > ground + 0.1 ? 0.32 : 0.55
            let room: Float = isLast ? 0.40 : 0.50
            let isTaken = workers.contains { $0 !== w && !isUnderWay($0) && abs($0.at.y - goal.y) < 0.6 && length(flat($0.at - goal)) < room }
            if isTaken {
                // somebody stands there: a step short of it will do
                if !isLast { near = 0.8 } else { near = max(near, w.task == .haul || w.task == .toStone ? 0.42 : 0.2) }
            }
            if isLast, w.stuck > 0.8 { near = max(near, 0.15) }
            var isPast = false
            if !isLast, l < 0.9 {
                let on = flat(w.path[w.step + 1] - goal), n = length(on)
                isPast = n > 0.01 && dot(flat(w.at - goal), on) / max(n, 0.01) > -0.05
            }
            guard isPast || l <= max(length(w.velocity) * dt, near, 0.004) else { return (goal, l, near, isLast) }
            if isLast, l < 0.02 { w.at = goal }
            w.step += 1
            w.nearest = .infinity
            w.stuck = 0
        }
        return nil
    }
    /// Straight on, or back to the line between two points of the way after stepping out of it.
    private func alongTheWay(_ w: Worker, _ goal: Vec3, _ l: Float) -> Vec3 {
        let direct = flat(goal - w.at) / max(l, 0.001)
        guard w.step > 0 else { return direct }
        let from = w.path[w.step - 1], leg = flat(goal - from), long = length(leg)
        guard long > 1 else { return direct }
        let on = leg / long, done = dot(flat(w.at - from), on)
        guard done > -0.5 else { return direct }
        let aim = from + on * min(long, max(done, 0) + 2), d = flat(aim - w.at), n = length(d)
        return n > 0.05 ? d / n : direct
    }
    /// Points on the way between two places, moved to the left hand of whoever goes there.
    func keepLeft(_ path: [Vec3], from start: Vec3) -> [Vec3] {
        var out = path, last = start
        for i in path.indices.dropLast() {
            let d = flat(path[i] - last), l = length(d)
            last = path[i]
            if l > 0.3 { out[i] += Vec3(d.z, 0, -d.x) * (0.22 / l) }
        }
        return out
    }
    /// The same place, or one beside it when somebody rests there.
    func clearOfHomes(_ p: Vec3, _ w: Worker) -> Vec3 {
        var p = p
        for _ in 0..<2 {
            for o in workers where o !== w && o.mason == nil {
                let d = flat(p - o.home), l = length(d)
                if l < 0.75 { p = o.home + (l > 0.05 ? d * (0.75 / l) : Vec3(0, 0, 0.75)) }
            }
        }
        return Vec3(p.x, ground, p.z)
    }

    /// Whoever rests with a stone at their feet steps out of its way, and goes back once it is gone. Returns whether they do.
    func makeWay(_ w: Worker) -> Bool {
        guard !isGathered, w.at.y < ground + 0.02 else { return false }
        let loose = stones.bodies.filter { $0.role != .shard && !$0.isHeld && $0.position.y - ground < 0.9 }
        func gap(_ p: Vec3) -> Float { loose.map { length(flat($0.position - p)) }.min() ?? .infinity }
        func isFree(_ p: Vec3) -> Bool {
            let isOutside = p.z < 0.95 && abs(p.x) < 5.6 || p.z < 0.6 || p.z > 5.1 || abs(p.x) > edge - 0.4
            return !isOutside && gap(p) > 0.66 && !workers.contains { $0 !== w && !isUnderWay($0) && length(flat($0.at - p)) < 0.62 }
        }
        if gap(w.at) > 0.56 {
            guard length(flat(w.home - w.at)) > 0.3, isFree(w.home) else { return false }
            go(w, .home, [w.home])
            return true
        }
        for far in [Float(0.4), 0.7, 1.1] {
            // to the front rather than to the back
            for a in [Float(0), 0.7, -0.7, 1.4, -1.4, 2.1, -2.1, .pi] {
                let p = w.at + turned(Vec3(0, 0, 1), a) * far
                guard isFree(p) else { continue }
                go(w, .home, [p])
                return true
            }
        }
        return false
    }

    // MARK: The others

    /// How wide a berth somebody still gives to others: less and less after a while without getting any closer, and in the end none.
    private func patienceLeft(_ w: Worker, _ l: Float, _ dt: Float) -> Float {
        if l < w.nearest - 0.05 {
            w.nearest = l
            w.stuck = max(0, w.stuck - 0.3)
        } else if !w.isQueuing {
            w.stuck += dt
        }
        w.isQueuing = false
        if w.stuck > 7 { w.stuck = 0 }
        return w.stuck > Self.fedUp ? 0 : 1 - 0.55 * clamp((w.stuck - 2.5) / 2)
    }
    private static let fedUp: Float = 5.5

    /// Which way to turn from the direct one, to the left if above zero, and for how long that way is free.
    private func freeWay(_ w: Worker, _ direct: Vec3, _ left: Float?, _ pace: Float, _ berth: Float, _ near: UInt64) -> (veer: Float, free: Float) {
        things.removeAll(keepingCapacity: true)
        func see(_ at: Vec3, _ velocity: Vec3, _ wide: Float) {
            let d = flat(at - w.at)
            var r = wide * berth
            // nothing keeps anybody from getting to the very place they want
            if let left { r = min(r, length(d - direct * left) * 0.9) }
            r = min(r, max(0.30 * berth, length(d) - 0.02))
            if r > 0.05 { things.append(Obstacle(at: d, velocity: velocity, radius: r)) }
        }
        // whoever carries a block goes round the pharaoh, block and all
        for o in workers where near >> o.index & 1 == 1 { see(o.at, o.velocity, isUnderWay(o) && length(o.velocity) > 0.1 ? 0.50 : o.isForeman && w.task == .haul ? 0.80 : Self.elbows) }
        let isUp = w.at.y > ground + 0.1, isInFront = !isUp && w.at.z > 0
        if !isUp, w.at.z > -1 {
            for b in stones.bodies where b.role != .shard && !b.isHeld && b !== w.load && b.position.y - ground < 0.9 && length(flat(b.position - w.at)) < 3 {
                see(b.position, .zero, 0.40)
            }
        }
        let here = site.onWay(w.at), isOnRamp = site.isRampUp && here.along > -0.05 && here.along < 1

        var best: (cost: Float, veer: Float, free: Float) = (.infinity, 0, Self.lookAhead)
        for (a, c, s) in isUp ? Self.fan[1...13] : Self.fan[...] {
            let u = Vec3(direct.x * c + direct.z * s, 0, direct.z * c - direct.x * s), v = u * pace
            var free = Self.lookAhead
            for o in things {
                guard let t = Self.meeting(o, v) else { continue }
                if let left, t * pace > left { continue }
                free = min(free, t)
            }
            if isOnRamp {
                // not over the edge
                let next = site.onWay(w.at + u * 0.4)
                if next.along < 1, abs(next.aside) > 0.85, abs(next.aside) > abs(here.aside) { free = min(free, 0.3) }
            }
            if isInFront {
                // nor into the temple
                let next = w.at + u * 0.5
                if abs(next.x) < 5.55, next.z < 0.72, next.z < w.at.z { free = min(free, 0.3) }
            }
            let f = free / Self.lookAhead, detour: Float = 1 + f * f - 2 * f * c
            let cost = detour + 0.25 * abs(a - w.veer) + (a < 0 ? 0.06 : 0)
            if cost < best.cost { best = (cost, a, free) }
        }
        return (best.veer, best.free)
    }
    /// How long it takes somebody with this velocity to touch it, if they ever do.
    private static func meeting(_ o: Obstacle, _ v: Vec3) -> Float? {
        let rel = v - o.velocity, b = dot(o.at, rel)
        guard b > 0 else { return nil }
        let c = dot(o.at, o.at) - o.radius * o.radius, q = dot(rel, rel), root = b * b - q * c
        guard root >= 0, q > 1e-6 else { return nil }
        return max(0, (b - root.squareRoot()) / q)
    }
    /// The pace that keeps a natural distance to whoever walks in front. Of two side by side the one with the lower number goes first.
    private func paceBehind(_ w: Worker, _ way: Vec3, _ limit: Float, _ berth: Float, _ near: UInt64) -> Float {
        var pace = Float.infinity
        guard berth > 0 else { return pace }
        let distance: Float = ((w.task == .haul ? 0.95 : 0.75) + (limit > 1.6 ? 0.3 : 0)) * berth
        for o in workers where near >> o.index & 1 == 1 && isUnderWay(o) {
            let theirs = length(o.velocity), along = dot(o.velocity, way)
            // only those who go the same way, or wait to
            let isOnTheSameWay = theirs > 0.2 ? along > 0.4 * theirs : cos(o.turn - w.turn) > 0.3
            guard isOnTheSameWay else { continue }
            let d = flat(o.at - w.at), ahead = dot(d, way) + (w.index > o.index ? 0.07 : -0.07), aside = abs(d.x * way.z - d.z * way.x)
            guard ahead > 0, ahead < distance + 2, aside < 0.36 * berth else { continue }
            let most = max(max(0, along) + (ahead - distance) * 1.3, 0.45 * max(0, along))
            guard most < pace else { continue }
            pace = most
            // whoever waits in a queue is not stuck, unless their own place is free
            if o.isQueuing, most < 0.3 { w.isQueuing = !(w.slot.map { site.isReady($0) } ?? false) }
        }
        return max(0, pace)
    }
    /// Those who are too close to each other all the same ease apart. Whoever stands does not budge.
    func keepApart(_ dt: Float) {
        for w in workers {
            var push = Vec3.zero
            if w.isWalking, !w.isClose, w.stuck < Self.fedUp {
                for o in workers where o !== w && !o.isTreading && abs(o.at.y - w.at.y) < 0.6 {
                    let d = flat(w.at - o.at), l = length(d)
                    guard l < Self.elbows else { continue }
                    let way = l > 0.02 ? d / l : Vec3(w.index > o.index ? 1 : -1, 0, 0)
                    push += way * min(0.35, (Self.elbows - l) * 3.5)
                }
                let l = length(push)
                if l > 0.4 { push *= 0.4 / l }
            }
            w.push += (push - w.push) * (1 - exp(-15 * dt))
            guard length(w.push) > 0.01 else { continue }
            let to = w.at + w.push * dt
            if site.isRampUp {
                let p = site.onWay(to)
                if p.along > 0, p.along < 1, abs(p.aside) > 0.85, abs(p.aside) < 1.1 { continue }
            }
            w.at = to
        }
    }

    private func flat(_ a: Vec3) -> Vec3 { Vec3(a.x, 0, a.z) }
    /// Turned to the left by an angle, seen from above.
    private func turned(_ way: Vec3, _ a: Float) -> Vec3 {
        let c = cos(a), s = sin(a)
        return Vec3(way.x * c + way.z * s, 0, way.z * c - way.x * s)
    }
}
