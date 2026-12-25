import Foundation

/// The building site of the six wonders after the pyramid. The crew brings the blocks to two trays in front of the wonder, and
/// a crane, driven by a man in a wheel, lifts them to where they belong. Each block that arrives brings its share of the
/// level's pieces: what was a rough block is a drum of a column then, or a course of a statue.
public final class Craneyard: Site {
    public let plan: WonderPlan

    // MARK: What stands

    /// Seconds since each piece was put up, or less than nothing while it is missing.
    public private(set) var ages: [Float]
    /// Changes whenever a piece is added.
    public private(set) var changes = 0
    /// Pieces on their way out of the last blocks: each waits its turn.
    private var rising: [(piece: Int, wait: Float)] = []
    private var raised = 0
    private var granted = 0, grantedLoads = 0
    /// How high the wonder stands, in squares of half a unit.
    private var heights = [Float](repeating: 0, count: 28 * 28)

    // MARK: The trays

    public static let spots = 4
    private struct Berth {
        var tray: Int
        var trip: Int
        var spot: Int
        var place: Int?
    }
    private struct Tray {
        var home: Vec3
        var at: Vec3
        var turn: Float = 0
        var isDown = true
        /// How often it has been up, so that everybody knows for which trip they are waiting.
        var trip = 0
        var claimed: [Int: Int] = [:]
        var load: [(body: Body, spot: Int)] = []
        var idle: Float = 0
    }
    private var trays: [Tray] = []
    private var berths: [Int: Berth] = [:]
    private var nextBerth = 0
    /// Keystones never go up: they stand in a row in front of the wonder.
    public private(set) var honours: [(slot: Int, at: Vec3)] = []
    private var honoured = 0

    // MARK: The crane

    private enum Duty { case waiting, hooking(Int, Float), away(Int), unloading(Int, Float), back(Int), unhooking(Int, Float) }
    private var duty = Duty.waiting
    /// Where its mast stands, and how long its beam is.
    public private(set) var mast = Vec3.zero
    public private(set) var beam: Float = 12
    public static let pivot: Float = 3.2
    /// Where the hook hangs over the ground and how high, and how fast it is.
    private var over = Vec3.zero, overSpeed = Vec3.zero
    private var hookHeight: Float = 2.4, hookSpeed: Float = 0
    private var swing = Vec3.zero, swingSpeed = Vec3.zero
    private var goal = Vec3.zero, routeHeight: Float = 3
    private var hops: [(body: Body, from: Vec3, to: Vec3, clock: Float, shares: Range<Int>)] = []
    private var shares: [Range<Int>] = []
    private var arrivals: [(body: Body, at: Vec3)] = []
    public private(set) var wheelTurn: Float = 0
    private var wheelSpeed: Float = 0
    private var walks: Float = 1
    private var fresh = 0
    /// 0 there, 1 taken away.
    public private(set) var gone: Float = 0

    public init(_ plan: WonderPlan, layer: Int = 0) {
        self.plan = plan
        ages = Array(repeating: -1, count: plan.pieces.count)
        super.init()
        turn = -0.05
        let z = plan.front + 0.35
        mast = Vec3(2.2, 0, z + 0.75)
        beam = max(11.5, (Float(8.6 * 8.6) + (plan.top - 0.7) * (plan.top - 0.7)).squareRoot())
        trays = [-0.2, -2.3].map { Tray(home: Vec3($0, 0, z + 1.85), at: Vec3($0, 0, z + 1.85)) }
        begin(layer: layer, loads: nil)
    }

    public override var extent: (half: Float, front: Float) { (plan.half, plan.front) }
    public override var tall: Float { plan.top }
    public override var progress: Float { Float(raised) / Float(max(plan.stages[layer].count, 1)) }
    public override var isBuilt: Bool { loadsLaid >= loads && raised == plan.stages[layer].count }
    public override var isBusy: Bool { !hops.isEmpty || !rising.isEmpty || trays.contains { !$0.load.isEmpty } }

    /// Everything the earlier levels built is standing; this level's pieces are missing.
    public override func begin(layer: Int, loads wanted: Int?) {
        self.layer = min(max(layer, 0), Wonder.levels - 1)
        loads = max(wanted ?? 40, 1)
        loadsLaid = 0
        (raised, granted, grantedLoads, honoured, fresh, nextBerth) = (0, 0, 0, 0, 0, 0)
        (rising, hops, shares, arrivals, honours, berths) = ([], [], [], [], [], [:])
        (casing, casingGoal, gone) = (0, 0, 0)
        for i in trays.indices { trays[i] = Tray(home: trays[i].home, at: trays[i].home) }
        duty = .waiting
        (over, overSpeed, swing, swingSpeed) = (trays[0].home + Vec3(0.5, 0, -0.5), .zero, .zero, .zero)
        (hookHeight, hookSpeed, wheelSpeed) = (2.4, 0, 0)
        heights = heights.map { _ in 0 }
        for i in ages.indices {
            ages[i] = plan.pieces[i].stage < self.layer ? 100 : -1
            if ages[i] >= 0 { cover(plan.pieces[i]) }
        }
        changes += 1
        settle()
    }
    public override func complete() {
        begin(layer: Wonder.levels - 1, loads: 1)
        for i in ages.indices { ages[i] = 100 }
        raised = plan.stages[layer].count
        (loadsLaid, casing, casingGoal, gone) = (1, 1, 1, 1)
        changes += 1
    }

    // MARK: Where things are

    public override func place(centre c: Vec3, turn t: Float, foot f: Vec3) {
        super.place(centre: c, turn: t, foot: f)
        settle()
    }
    private func settle() { head = world(Vec3(-1.2, 0, trays[0].home.z + 2.3)) }
    /// In a loose line, before the trays as long as there are any.
    override func gathering(_ i: Int, of all: Int) -> Vec3 {
        let z = (isTopLayer ? plan.front + 1.5 : trays[0].home.z + 1.9) + Float(i % 3) * 0.40
        return world(Vec3(-7.0 + 14.6 * Float(i) / Float(max(all - 1, 1)), 0, z))
    }

    private static func cell(_ x: Float) -> Int { min(max(Int(((x + 7) * 2).rounded(.down)), 0), 27) }
    private func cover(_ p: WonderPlan.Piece) {
        // the arms of a statue do not fill the box around it
        let slim: Float = p.part == nil ? 0 : 0.32, c = (p.low + p.high) / 2, h = (p.high - p.low) / 2 * (1 - slim)
        for i in Self.cell(c.x - h.x)...Self.cell(c.x + h.x) {
            for j in Self.cell(c.z - h.z)...Self.cell(c.z + h.z) { heights[j * 28 + i] = max(heights[j * 28 + i], p.high.y) }
        }
    }
    /// The highest thing within a step of this place.
    private func top(_ x: Float, _ z: Float) -> Float {
        var y: Float = 0
        for dx in [Float(-0.7), 0, 0.7] { for dz in [Float(-0.5), 0, 0.5] where abs(x + dx) < 7 && abs(z + dz) < 7 { y = max(y, heights[Self.cell(z + dz) * 28 + Self.cell(x + dx)]) } }
        return y
    }

    // MARK: Setting down

    private static let offsets = [Vec3(-0.29, 0, -0.25), Vec3(0.29, 0, -0.25), Vec3(-0.29, 0, 0.25), Vec3(0.29, 0, 0.25)]
    private static let floor: Float = 0.10
    /// Where the keystones stand, the best place first.
    private static let row: [Float] = [-1.25, -0.35, -2.15, 0.55, -3.05]

    override func claim(keystone: Int?) -> Int? {
        guard berths.count < loads else { return nil }
        nextBerth += 1
        if keystone != nil {
            berths[nextBerth] = Berth(tray: -1, trip: 0, spot: 0, place: honoured)
            honoured += 1
            return nextBerth
        }
        // the tray that can be loaded first
        func wait(_ t: Int) -> Float {
            let tray = trays[t], free = openTrip(t)
            return Float(free - tray.trip) * 4 + (tray.isDown ? 0 : 2) + (tray.claimed[free, default: 0] == 0 ? 0.5 : 0)
        }
        let t = wait(0) <= wait(1) ? 0 : 1, trip = openTrip(t), spot = trays[t].claimed[trip, default: 0]
        trays[t].claimed[trip] = spot + 1
        berths[nextBerth] = Berth(tray: t, trip: trip, spot: spot)
        return nextBerth
    }
    /// The first trip of a tray that still has room.
    private func openTrip(_ t: Int) -> Int {
        // once it has left, its number is already that of the next trip
        var n = trays[t].isDown && isLeaving(t) ? trays[t].trip + 1 : trays[t].trip
        while trays[t].claimed[n, default: 0] >= Self.spots { n += 1 }
        return n
    }
    private func isLeaving(_ t: Int) -> Bool {
        switch duty {
        case .hooking(let u, _), .away(let u), .unloading(let u, _): t == u
        default: false
        }
    }
    private func place(ofHonour n: Int) -> Vec3 { Vec3(Self.row[n % Self.row.count], 0, plan.front + 0.40 - 0.5 * Float(n / Self.row.count)) }

    override func wayTo(_ i: Int) -> [Vec3] {
        guard let b = berths[i] else { return [] }
        if let n = b.place {
            let p = place(ofHonour: n), right = trays[0].home.x + 1.38
            return [Vec3(right, 0, trays[0].home.z + 0.9), Vec3(right, 0, p.z + 0.72), Vec3(p.x, 0, p.z + 0.62)].map(world)
        }
        let o = trays[b.tray].home, s = o + Self.offsets[b.spot], side: Float = b.spot % 2 == 0 ? -1 : 1
        let ways = b.spot < 2 ? [Vec3(o.x + side * 1.10, 0, o.z + 0.95), Vec3(s.x + side * 0.62, 0, s.z)] : [Vec3(s.x + side * 0.12, 0, s.z + 1.3), Vec3(s.x, 0, s.z + 0.62)]
        return ways.map(world)
    }
    override func isReady(_ i: Int) -> Bool {
        guard let b = berths[i], b.place == nil else { return true }
        return trays[b.tray].isDown && trays[b.tray].trip == b.trip
    }
    /// The middle of a block on a tray, above the ground.
    private var seatHeight: Float { Self.floor + 0.17 }
    override func seat(_ i: Int?) -> Vec3 {
        guard let i, let b = berths[i] else { return centre }
        if let n = b.place { return world(place(ofHonour: n) + Vec3(0, 0.29, 0)) }
        return world(trays[b.tray].home + Self.offsets[b.spot] + Vec3(0, seatHeight, 0))
    }
    override func lay(_ i: Int, _ body: Body?) -> Bool {
        guard let b = berths[i] else { return false }
        if let n = b.place {
            honours.append((i, place(ofHonour: n)))
            raise(grant())
            loadsLaid += 1
            return false
        }
        guard let body else { return false }
        trays[b.tray].load.append((body, b.spot))
        trays[b.tray].idle = 0
        return true
    }
    override func takeArrivals() -> [(body: Body, at: Vec3)] {
        defer { arrivals.removeAll(keepingCapacity: true) }
        return arrivals
    }

    // MARK: What a block becomes

    /// The pieces that the next block stands for.
    private func grant() -> Range<Int> {
        let all = plan.stages[layer]
        grantedLoads += 1
        let to = grantedLoads >= loads ? all.count : all.count * grantedLoads / loads
        defer { granted = to }
        return all.lowerBound + granted..<all.lowerBound + to
    }
    private func raise(_ r: Range<Int>) {
        let pace = min(0.09, 1.1 / Float(max(r.count, 1)))
        rising += r.enumerated().map { (piece: $1, wait: Float($0) * pace) }
    }
    private func putUp(_ i: Int) {
        ages[i] = 0
        raised += 1
        changes += 1
        cover(plan.pieces[i])
    }

    // MARK: Time

    public override func update(_ dt: Float, isWorking: Bool) {
        for i in plan.stages[layer] where ages[i] >= 0 && ages[i] < 100 { ages[i] += dt }
        for i in rising.indices { rising[i].wait -= dt }
        for r in rising where r.wait <= 0 { putUp(r.piece) }
        rising.removeAll { $0.wait <= 0 }
        if casingGoal > casing {
            casing = min(casingGoal, casing + dt / 5.5)
            gone = min(1, gone + dt / 2.6)
        }
        guard gone < 1 else { return }
        let n = max(1, Int((dt * 60).rounded(.up)))
        for _ in 0..<n { work(dt / Float(n), isWorking) }
        carry()
    }

    private func work(_ dt: Float, _ isWorking: Bool) {
        for i in hops.indices { hops[i].clock += dt / 0.38 }
        for h in hops where h.clock >= 1 {
            arrivals.append((h.body, world(h.to)))
            loadsLaid += 1
            fresh = min(fresh + 1, 6)
            raise(h.shares)
        }
        hops.removeAll { $0.clock >= 1 }
        for i in trays.indices where trays[i].isDown { trays[i].idle += dt }

        let sling: Float = 1.05
        switch duty {
        case .waiting:
            let next = nextTray(), t = next ?? (trays[1].claimed[trays[1].trip, default: 0] > trays[0].claimed[trays[0].trip, default: 0] ? 1 : 0)
            move(to: trays[t].home, height: 1.9, dt, isWorking)
            if let next, isWorking, length(over - trays[next].home) < 0.10, abs(hookHeight - 1.9) < 0.25 { duty = .hooking(next, 0) }
        case .hooking(let t, let clock):
            move(to: trays[t].home, height: sling, dt, isWorking)
            if clock >= 1 { depart(t) } else { duty = .hooking(t, clock + dt / 0.55) }
        case .away(let t):
            let left = length(Vec3(goal.x - over.x, 0, goal.z - over.z)), isUp = left < 1 || hookHeight - sling > routeHeight - 0.9
            move(to: isUp ? goal : trays[t].home, height: (left < 0.9 ? goal.y : routeHeight) + sling, dt, isWorking)
            if left < 0.12, abs(hookHeight - sling - goal.y) < 0.10 { duty = .unloading(t, 0.15) }
        case .unloading(let t, let clock):
            move(to: goal, height: goal.y + sling, dt, isWorking)
            guard clock <= 0 else { duty = .unloading(t, clock - dt); break }
            if trays[t].load.isEmpty {
                routeHeight = max(routeHeight, clearance(from: trays[t].home, to: goal))
                duty = .back(t)
            } else {
                let b = trays[t].load.removeFirst(), share = shares.isEmpty ? 0..<0 : shares.removeFirst(), from = trays[t].at + Self.offsets[b.spot] + Vec3(0, seatHeight, 0)
                var way = (share.isEmpty ? goal : middle(share.lowerBound)) - from
                way *= min(1, 1.3 / max(length(way), 0.01))
                hops.append((b.body, from, from + way, 0, share))
                duty = .unloading(t, 0.24)
            }
        case .back(let t):
            let home = trays[t].home, left = length(Vec3(home.x - over.x, 0, home.z - over.z)), isUp = left < 1 || hookHeight - sling > routeHeight - 0.9
            move(to: isUp ? home : goal, height: (left < 0.9 ? 0 : routeHeight) + sling, dt, isWorking)
            if left < 0.10, hookHeight - sling < 0.02 {
                (trays[t].isDown, trays[t].at, trays[t].turn, trays[t].idle) = (true, home, 0, 0)
                duty = .unhooking(t, 0)
            }
        case .unhooking(let t, let clock):
            move(to: trays[t].home, height: sling, dt, isWorking)
            duty = clock >= 1 ? .waiting : .unhooking(t, clock + dt / 0.35)
        }

        switch duty {
        case .away(let t), .unloading(let t, _), .back(let t):
            let low = clamp((hookHeight - sling) / 1.2)
            trays[t].at = Vec3(over.x + swing.x * low, hookHeight - sling, over.z + swing.z * low)
            trays[t].turn = 0.10 * swing.x * low
        default: break
        }
        // whoever walks in the wheel turns round when the rope runs out again
        let pull = hookSpeed + 0.25 * length(overSpeed) * (hookSpeed < -0.1 ? -1 : 1)
        wheelSpeed += (clamp(pull * 0.42, -1.5, 1.5) - wheelSpeed) * (1 - exp(-7 * dt))
        wheelTurn += wheelSpeed * dt / Self.wheel
        if abs(wheelSpeed) > 0.12 { walks = wheelSpeed > 0 ? 1 : -1 }
    }
    /// A tray that is full, or that nobody else is on the way to.
    private func nextTray() -> Int? {
        let ready = trays.indices.filter { t in
            let n = trays[t].load.count
            return trays[t].isDown && n > 0 && n == trays[t].claimed[trays[t].trip, default: 0] && (n == Self.spots || trays[t].idle > 0.8)
        }
        return ready.max { (trays[$0].load.count, trays[$0].idle) < (trays[$1].load.count, trays[$1].idle) }
    }
    private func middle(_ i: Int) -> Vec3 { let p = plan.pieces[i]; return Vec3((p.low.x + p.high.x) / 2, p.high.y, (p.low.z + p.high.z) / 2) }
    /// The tray leaves: it is settled which pieces its blocks stand for, and so where they go.
    private func depart(_ t: Int) {
        trays[t].isDown = false
        trays[t].claimed[trays[t].trip] = nil
        trays[t].trip += 1
        shares = trays[t].load.map { _ in grant() }
        let first = shares.first { !$0.isEmpty }?.lowerBound ?? min(plan.stages[layer].lowerBound + granted, plan.pieces.count - 1)
        var p = middle(first), z = p.z
        // under something that is up already it goes no further than the front of it
        while top(p.x, z) > p.y + 0.5, z < plan.front + 0.5 { z += 0.25 }
        if z > p.z { z += 0.35 }
        p = Vec3(clamp(p.x, -4.6, 4.6), max(p.y + 0.30, 0.25), max(z, -2))
        // near the mast the beam cannot turn fast enough, and too far out it hangs too low
        let d = Vec3(p.x - mast.x, 0, p.z - mast.z), l = max(length(d), 0.01), r = clamp(l, 1.7, 9.2)
        goal = Vec3(mast.x + d.x / l * r, p.y, mast.z + d.z / l * r)
        routeHeight = clearance(from: trays[t].home, to: goal)
        duty = .away(t)
    }
    /// How high a tray has to be on the way from one place to the other.
    private func clearance(from a: Vec3, to b: Vec3) -> Float {
        var y = max(2.2, b.y + 0.4)
        for i in 0...16 { let p = mix(a, b, Float(i) / 16); y = max(y, top(p.x, p.z) + 0.6) }
        return min(y, plan.top + 1.0)
    }
    /// Moves the hook, never faster than its beam can follow, and lets what hangs from it swing.
    private func move(to p: Vec3, height: Float, _ dt: Float, _ isWorking: Bool) {
        var d = Vec3(p.x - over.x, 0, p.z - over.z)
        let l = length(d), top: Float = isWorking ? min(4.6, (2 * 3.4 * l).squareRoot()) : 0
        d = l > 1e-4 ? d / l * top : .zero
        var change = d - overSpeed
        let most = (isWorking ? 4.2 : 6) * dt, c = length(change)
        if c > most { change *= most / c }
        overSpeed += change
        if l < 0.03, length(overSpeed) < 0.2, isWorking { (over.x, over.z, overSpeed) = (p.x, p.z, .zero) } else { over += overSpeed * dt }

        let h = height - hookHeight, limit: Float = isWorking ? min(h > 0 ? 4.8 : 4.2, (2 * 5 * abs(h)).squareRoot()) : 0, want = h > 0 ? limit : -limit
        hookSpeed += clamp(want - hookSpeed, -8 * dt, 8 * dt)
        if abs(h) < 0.02, abs(hookSpeed) < 0.3, isWorking { (hookHeight, hookSpeed) = (height, 0) } else { hookHeight = max(0.9, hookHeight + hookSpeed * dt) }

        let rope = max(tip.y - hookHeight, 1.5), pull = change / max(dt, 1e-4)
        swingSpeed += (swing * (-9 / rope - 1.2) - swingSpeed * 1.1 - pull * 0.45) * dt
        swing += swingSpeed * dt
        let s = length(swing)
        if s > 0.8 { swing *= 0.8 / s }
    }
    /// The bodies of the blocks go where the trays are.
    private func carry() {
        for t in trays {
            let turned = Turn(axis: Vec3(0, 1, 0), angle: t.turn)
            for b in t.load { put(b.body, t.at + turned.apply(Self.offsets[b.spot]) + Vec3(0, Self.floor + b.body.half.y, 0), t.turn) }
        }
        for h in hops {
            let u = clamp(h.clock)
            put(h.body, mix(h.from, h.to, smooth(u)) + Vec3(0, 1.1 * u * (1 - u), 0), 0)
        }
    }
    private func put(_ b: Body, _ p: Vec3, _ yaw: Float) {
        b.position = world(p)
        b.turn = Turn(axis: Vec3(0, 1, 0), angle: turn + yaw)
        b.lastPosition = b.position
        b.lastTurn = b.turn
    }

    // MARK: To be looked at, in the site's own space

    /// The end of the beam.
    public var tip: Vec3 {
        let d = Vec3(over.x - mast.x, 0, over.z - mast.z), r = min(length(d), beam * 0.98)
        return Vec3(over.x, Self.pivot + (beam * beam - r * r).squareRoot(), over.z)
    }
    /// The hook, with the swing of whatever hangs on it.
    public var hook: Vec3 {
        let low = clamp((hookHeight - 1.05) / 1.2)
        return Vec3(over.x + swing.x * low, hookHeight, over.z + swing.z * low)
    }
    /// The two trays, and whether each hangs on the hook.
    public var trayPlaces: [(at: Vec3, turn: Float, hangs: Bool)] {
        trays.indices.map { t in
            var hangs = isLeaving(t)
            switch duty {
            case .back(let u), .unhooking(let u, _): hangs = t == u
            default: break
            }
            return (trays[t].at, trays[t].turn, hangs)
        }
    }

    /// The wheel stands beside the mast.
    public static let wheel: Float = 1.0
    public var wheelPlace: Vec3 { Vec3(mast.x + 1.15, Self.wheel + 0.06, mast.z) }

    // MARK: Masons

    override func treader(_ m: Int) -> (at: Vec3, turn: Float, speed: Float)? {
        guard m == 0, gone == 0 else { return nil }
        return (world(Vec3(wheelPlace.x, 0.13, wheelPlace.z)), turn + walks * .pi / 2, abs(wheelSpeed) > 0.05 ? max(abs(wheelSpeed), 0.25) : 0)
    }
    /// Slabs that lie about in the yard and are being dressed.
    public var slabs: [Vec3] { [Vec3(4.5, 0, plan.front + 2.6), Vec3(-4.3, 0, plan.front + 1.3)] }
    private func slab(_ m: Int) -> Vec3 { slabs[(m + 1) % 2] }
    /// The one from the wheel shares a slab with somebody once the crane is gone, and stands on its other side.
    override func masonHome(_ m: Int) -> (at: Vec3, turn: Float) {
        let side: Float = m == 0 ? -1 : 1
        return (world(slab(m) + Vec3(0.75 * side, 0, -0.75)), turn - 0.4 * side)
    }
    override func nextToDress(mason m: Int) -> Int? {
        guard m > 0, fresh > 0 else { return nil }
        fresh -= 1
        return m
    }
    override func masonWay(_ m: Int) -> [Vec3] { [world(slab(m) + Vec3(0.3, 0, -1.0)), world(slab(m) + Vec3(0.12, 0, -0.62))] }
    override func chiselPoint(_ m: Int) -> Vec3 { world(slab(m) + Vec3(0, 0.16, -0.18)) }
}
