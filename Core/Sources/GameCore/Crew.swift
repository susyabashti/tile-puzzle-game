import Foundation

/// How one worker looks. Kinds are numbers because the shader paints them.
public struct WorkerLook: Sendable {
    /// 0 light ... 2 dark
    public var skin: Float
    /// 0 cropped, 1 wig, 2 headcloth
    public var hair: Float
    /// 0 blue, 1 red, 2 ochre, 3 teal, 4 purple
    public var accent: Float
    /// 0 none, 1 beads, 2 collar and bands
    public var extra: Float
    /// 0...1; below zero: striped cloth and a trimmed hem
    public var beard: Float
    public var grey: Float
    public var girth: Float
}

/// The people who build. Blocks exist only because a tile broke on the board: they fall, lie about, get carried up the ramp
/// and are laid on the wonder one by one; masons then dress each stone. With no block to carry, the crew rests.
public final class Crew {
    public enum Mood: Sendable { case work, grumble, strike, cheer }

    public enum Event {
        case lifted(Body)
        /// It is part of the wonder now.
        case laid(Body, slot: Int?, at: Vec3)
        /// It was set down, and waits for the crane.
        case handedOver(Body)
        case tapped(Vec3)
        case stepped(Vec3)
        case fainted(Vec3)
    }

    public enum Tool: Int, Sendable { case staff, chisel, mallet, sign, stretcher }
    public struct Prop: Sendable {
        public var tool: Tool
        public var at: Vec3
        public var turn: Turn
    }

    enum Task { case rest, home, fetch, lift, haul, lay, back, toStone, dress }

    final class Worker {
        let index: Int
        let isForeman: Bool
        /// Which mason this is, or nothing for those who carry.
        let mason: Int?
        let look: WorkerLook
        /// A number of their own, 0...1.
        let own: Float
        let scale: Float
        var home: Vec3
        var homeTurn: Float = 0

        var at: Vec3
        var turn: Float = 0
        var facing: Float = 0
        var speed: Float = 0
        var slope: Float = 0
        var isMoving = false
        /// Whether they hurry on this leg of the way, and how far they have gone from a walk, 0, into a run, 1.
        var isJogging = false
        var run: Float = 0
        /// Their own way of walking.
        let style: Gait.Style
        /// How long somebody in front has been in the way, and how long to squeeze past them.
        var held: Float = 0
        var squeeze: Float = 0
        /// How close to the next point of the way so far, and how long without getting any closer.
        var nearest = Float.infinity
        var stuck: Float = 0
        /// The side on which obstacles are passed.
        var passes: Float = 1
        /// Where on the way the ramp ends and the wonder begins.
        var entry = 0

        var task = Task.rest
        var clock: Float = 0         // time within the task, in the task's own measure
        var path: [Vec3] = []
        var step = 0
        var load: Body?
        var slot: Int?
        /// Whether it is settled where the block goes.
        var isBound = false
        var reach: Float = 0.44
        var grabbedAt = Vec3.zero
        var grabbedTurn = Turn.none
        /// The way the block is turned in the hands.
        var grip = Turn.none
        var pause: Float
        var patience: Float = 0
        var setDown: Float = 0       // on strike: 1 when the block is on the ground
        var stepsAside = false       // on strike: somebody has to get past
        var isTreading = false       // inside the wheel of the crane
        var dressing: Float = 0      // how long this stone takes

        var way = Acting.Idle.hips
        var wayFor: Float
        var phase: Float
        var pose = Pose()
        var shown = Pose()
        var from = Pose()
        var fade: Float = 1
        var fadeTime: Float = 0.4
        var doing = ""
        var wasMoving = false
        var blink: Float
        /// How much they step on the spot, turning round.
        var shuffle: Float = 0
        var beat: Float = 0
        var hits = false
        var mallet: Float = 1

        init(_ i: Int, mason: Int?, look: WorkerLook, home: Vec3) {
            index = i
            isForeman = i == 0
            self.mason = mason
            self.look = look
            self.home = home
            at = home
            let mine = (Float(i) * 0.618).truncatingRemainder(dividingBy: 1)
            own = mine
            style = Gait.Style(own: mine)
            scale = 0.80 * (1 + Float((i * 7) % 5 - 2) * 0.018)
            pause = Float(i) * 0.12
            wayFor = 5 + Float(i) * 1.3
            phase = Float(i) * 0.37
            blink = 1 + Float(i) * 0.5
        }
    }

    let workers: [Worker]
    public let site: Site
    private let stones: RigidWorld
    private var dice = Dice(seed: 99)
    private let ground: Float
    /// Where the way to the site leaves the forecourt.
    public var corner = Vec3(7.4, -5.55, 1.55)
    private var spread: Float = 1
    private var time: Float = 0
    /// Counts down while everyone looks up at the board after something broke.
    private var alert: Float = 0
    private var isGathered = false
    /// Who faints and who carries them off, once everybody is on strike.
    private var rescue: Rescue?
    private var edge: Float = 10.6
    /// How much faster than usual time runs for everyone.
    public var rush: Float = 1
    /// The last stones: whoever has empty hands runs.
    public var isLate = false
    public private(set) var events: [Event] = []

    // what to draw
    public private(set) var bones: [Bone]
    public private(set) var props: [Prop] = []
    public var count: Int { workers.count + (rescue == nil ? 0 : 2) }
    public func look(_ i: Int) -> WorkerLook { person(i).look }
    public func eyes(_ i: Int) -> (gaze: SIMD2<Float>, closed: Bool) { (person(i).shown.gaze, person(i).blink < 0) }
    public func place(_ i: Int) -> Vec3 { person(i).at }
    private func person(_ i: Int) -> Worker { i < workers.count ? workers[i] : rescue!.bearers[i - workers.count] }

    private static let looks: [WorkerLook] = [
        (0.55, 2, 3, 2, -1, 0, 1.06), (0.8, 0, 0, 0, 0.55, 0, 1), (1.25, 1, 1, 1, 0, 0, 1.03), (1.6, 0, 2, 1, 0, 0, 1.05), (0.35, 2, 0, 0, 0.7, 0, 0.98), (1.0, 1, 3, 0, 0, 0, 1),
        (1.8, 2, 1, 0, 0, 0, 1.02), (0.6, 0, 1, 1, 0.9, 0.7, 0.97), (1.4, 0, 0, 0, 0.35, 0, 1.08), (0.9, 2, 2, 0, 0, 0, 1), (1.1, 1, 4, 1, 0, 0, 0.98), (0.45, 0, 3, 0, 0.6, 0, 1.04),
    ].map { WorkerLook(skin: $0.0, hair: $0.1, accent: $0.2, extra: $0.3, beard: $0.4, grey: $0.5, girth: $0.6) }
    private static let ways: [Acting.Idle] = [.hips, .shade, .squat, .talk, .arms, .brow, .squat, .hips, .stretch, .talk, .sit, .shade]
    /// Resting places: beside the plinth and along the front, clear of where stone lands.
    private static let homes: [(Float, Float)] = [
        (-5.15, 3.0), (-7.7, 1.9), (-8.75, 2.9), (-6.45, 3.75), (-9.7, 1.75), (7.7, 3.15), (8.75, 2.2), (6.2, 3.9), (9.75, 3.3), (-3.1, 4.5), (3.7, 4.45), (-7.7, 4.4), (5.1, 3.1),
        (7.0, 4.9), (-5.0, 4.9), (9.2, 4.6), (-9.3, 4.1), (-6.3, 2.3),
    ]

    public init(site: Site, stones: RigidWorld, carriers: Int = 15, masons: Int = 3) {
        self.site = site
        self.stones = stones
        ground = stones.ground
        workers = (0..<carriers + masons).map { i in
            var l = Self.looks[i % 12]
            if i >= 12 {  // the same faces, dressed differently
                l.hair = Float((Int(l.hair) + 1) % 3)
                l.accent = Float((Int(l.accent) + 2) % 5)
                l.beard = 0.6 - l.beard * 0.4
            }
            if i == 13 { l.grey = 0.8 }
            let h = Self.homes[i % Self.homes.count]
            return Worker(i, mason: i >= carriers ? i - carriers : nil, look: l, home: Vec3(h.0, stones.ground, h.1))
        }
        for w in workers { w.way = Self.ways[w.index % 12] }
        bones = Array(repeating: .zero, count: (workers.count + 2) * Skeleton.boneCount)
        settleMasons()
    }

    /// Fits the resting places to how much of the forecourt can be seen.
    public func fit(halfWidth: Float) {
        edge = halfWidth
        let k = clamp((halfWidth - 0.7) / 9.9, 0.42, 1)
        if k != spread, !isGathered {
            for w in workers where w.mason == nil {
                if w.task == .rest { w.at.x *= k / spread }
                w.home.x *= k / spread
            }
            spread = k
        }
        settleMasons()
    }
    private func settleMasons() {
        for w in workers {
            guard let m = w.mason else { continue }
            (w.home, w.homeTurn) = site.masonHome(m)
            if w.task == .rest { w.at = w.home; w.turn = w.homeTurn; w.facing = w.homeTurn }
        }
    }

    // MARK: From outside

    public func takeEvents() -> [Event] {
        defer { events.removeAll(keepingCapacity: true) }
        return events
    }
    /// Something broke on the board: everyone looks up.
    public func lookUp() { alert = 1.6 }

    /// Whoever has fainted, from the feet to the head, while they lie on the ground.
    public var lying: (feet: Vec3, head: Vec3)? { rescue?.lying }

    /// Stones that nobody has picked up yet.
    public var waiting: Int { stones.bodies.reduce(0) { $0 + ($1.role != .shard && !$1.isHeld ? 1 : 0) } }
    /// Where everybody is.
    public var places: [Vec3] { workers.map(\.at) }
    /// Whether nobody is up on the ramp or on the wonder any more.
    public var isDown: Bool { workers.allSatisfy { $0.isTreading || $0.at.y < ground + 0.1 } }
    public var isBusy: Bool { site.isBusy || waiting > 0 || workers.contains { $0.load != nil } }

    /// When the last stone is up the crew gathers in front of the wonder; in the morning it goes back to the board.
    /// `atOnce` puts everybody in their place without walking there.
    public func celebrate(_ on: Bool, atOnce: Bool = false) {
        guard on != isGathered else { return }
        isGathered = on
        for w in workers where w.mason == nil {
            if on {
                w.home = site.gathering(w.index, of: workers.filter { $0.mason == nil }.count)
            } else {
                let h = Self.homes[w.index % Self.homes.count]
                w.home = Vec3(h.0 * spread, ground, h.1)
            }
            if atOnce {
                w.at = w.home
                w.task = .rest
                w.turn = stance(w, .work)
            } else if w.task == .rest {
                go(w, .home, on ? wayHome(w) : [w.home])
            }
        }
    }
    /// A new level: everyone back to their places, hands empty.
    public func reset() {
        isGathered = false
        rescue = nil
        rush = 1
        isLate = false
        for w in workers {
            if w.mason == nil {
                let h = Self.homes[w.index % Self.homes.count]
                w.home = Vec3(h.0 * spread, ground, h.1)
            }
            w.at = w.home
            w.task = .rest
            w.load = nil
            w.slot = nil
            w.speed = 0
            w.run = 0
            w.isJogging = false
            w.setDown = 0
            w.stepsAside = false
            w.held = 0
            w.squeeze = 0
            w.stuck = 0
            w.isTreading = false
        }
        settleMasons()
    }

    // MARK: Time

    public func update(_ dt: Float, mood: Mood) {
        props.removeAll(keepingCapacity: true)
        site.update(dt * rush, isWorking: mood != .strike)
        for a in site.takeArrivals() {
            events.append(.laid(a.body, slot: nil, at: a.at))
            stones.remove(a.body)
        }
        let n = max(1, Int(rush.rounded(.up))), part = dt * rush / Float(n)
        for _ in 0..<n {
            time += part
            alert = max(0, alert - part)
            for w in workers {
                step(w, part, mood)
                guard w.at.z < -4 else { continue }
                if let y = site.height(at: w.at) { w.at.y = y }
            }
            keepApart(part)
        }
        if mood == .strike {
            if rescue == nil { rescue = Rescue(among: workers, stones: stones.bodies, ground: ground, edge: edge) }
            if let at = rescue?.update(dt) { events.append(.fainted(at)) }
            for b in stones.bodies where b.role != .shard && !b.isHeld {
                guard let speed = rescue?.pushes(b.position) else { continue }
                b.wake()
                b.velocity.z += (speed - b.velocity.z) * min(1, 12 * dt)
            }
        } else {
            rescue = nil
        }
        for w in workers + (rescue?.bearers ?? []) {
            choosePose(w, dt * rush, mood)
            show(w, mood)
        }
        if let rescue, !rescue.isOver { props.append(Prop(tool: .stretcher, at: rescue.stretcher, turn: .none)) }
    }

    // MARK: Finding work

    /// Goes for the best stone that can be reached: nothing on top of it, and room to stand beside it. No stone, no work.
    private func findStone(_ w: Worker) -> Bool {
        var best: (cost: Float, body: Body, spot: Vec3)?
        let loose = stones.bodies.filter { $0.role != .shard && !$0.isHeld }
        for b in loose where b.isAsleep && !workers.contains(where: { $0.load === b }) {
            if b.role == .capstone, loose.count > 1 || workers.contains(where: { $0.load != nil }) { continue }
            let covered = loose.contains { o in
                o !== b && o.position.y > b.position.y + 0.12 && abs(o.position.x - b.position.x) < 0.40 && abs(o.position.z - b.position.z) < 0.40
            }
            if covered { continue }
            let far = length(Vec3(b.position.x - w.at.x, 0, b.position.z - w.at.z))
            if let best, far * 0.8 > best.cost { continue }
            for r in [Float(0.40), 0.54, 0.70] {
                for i in 0..<10 {
                    // from the front if possible, so that the player sees it
                    let a = Float((i + 1) / 2) * (i % 2 == 0 ? 0.55 : -0.55)
                    let spot = Vec3(b.position.x + sin(a) * r, ground, b.position.z + cos(a) * r)
                    if spot.z < 0.95 && abs(spot.x) < 5.5 { continue }
                    let blocked = loose.contains { o in
                        o !== b && o.position.y - ground < 1.0 && abs(o.position.x - spot.x) < 0.36 && abs(o.position.z - spot.z) < 0.36
                    }
                    if blocked || workers.contains(where: { $0 !== w && isTaken(spot, by: $0) }) { continue }
                    let cost = length(Vec3(spot.x - w.at.x, 0, spot.z - w.at.z)) + (r - 0.40) * 4 + abs(a) * 0.5
                    if cost < best?.cost ?? .infinity { best = (cost, b, spot) }
                }
            }
        }
        guard let best else { return false }
        w.load = best.body
        w.grabbedAt = best.body.position
        w.patience = 9
        go(w, .fetch, aroundTheHeap(from: w.at, to: best.spot))
        return true
    }
    private func isTaken(_ spot: Vec3, by w: Worker) -> Bool {
        switch w.task {
        case .fetch: return w.path.last.map { length($0 - spot) < 0.62 } ?? false
        case .lift: return length(w.at - spot) < 0.62
        default: return false
        }
    }
    /// The front edge of whatever lies about.
    private var lane: Float {
        var z: Float = 2.5
        for b in stones.bodies where b.role != .shard && !b.isHeld && b.position.y - ground < 0.8 && abs(b.position.x) < 6 { z = max(z, b.position.z + 0.5) }
        return min(z, 4.6)
    }
    private func aroundTheHeap(from a: Vec3, to b: Vec3) -> [Vec3] {
        guard abs(a.x - b.x) > 1.2, min(a.z, b.z) < lane - 0.2 else { return [b] }
        let z = lane, way: Float = b.x > a.x ? 1 : -1
        var out: [Vec3] = []
        if a.z < z - 0.2 && abs(a.x) < 5.2 { out.append(Vec3(a.x + way * 0.5, ground, z)) }
        if b.z < z - 0.2 && abs(b.x) < 5.2 { out.append(Vec3(b.x - way * 0.4, ground, z + 0.05)) }
        return out + [b]
    }

    /// Home along the front, each on a line of their own, so that nobody has to push past those who are there already.
    private func wayHome(_ w: Worker) -> [Vec3] {
        let a = w.at, b = w.home, d = b.x - a.x
        if isGathered {
            // round the corner of the temple, unless they are past it already
            let isPast = a.z < corner.z - 1 || a.x > corner.x - 0.4
            let turn = isPast ? [] : [Vec3(corner.x + (w.own - 0.5) * 1.2, ground, corner.z + 0.2 + w.own * 0.9)]
            return turn + site.wayAround(from: turn.last ?? a, to: b) + [b]
        }
        guard abs(d) > 1.8 else { return [b] }
        let z = min(max(lane, 3.7) + w.own * 1.2, 5.0), way: Float = d > 0 ? 1 : -1
        return [Vec3(a.x + way * min(1.4, abs(d) * 0.4), ground, z), Vec3(b.x - way * 0.35, ground, z), b]
    }

    private func go(_ w: Worker, _ task: Task, _ path: [Vec3]) {
        w.task = task
        w.path = path
        w.step = 0
        w.clock = 0
        w.nearest = .infinity
        w.stuck = 0
        // the more stones lie about, the more people run for them, some sooner than others
        w.isJogging = task != .haul && (isGathered || isLate || Float(waiting) > 5 + w.own * 9)
    }
    /// From the board to the head of the way: there on the left in two files, and back again on the right.
    private func wayUp(_ w: Worker) -> [Vec3] {
        let file: Float = w.index % 2 == 0 ? -0.56 : -0.13, before = -1.1 / max(site.wayLength, 1)
        let out = corner + Vec3(-0.05 + file * 0.8, 0, -0.18)
        return aroundTheHeap(from: w.at, to: out) + [site.onTheWay(before, file), site.onTheWay(0, file), site.onTheWay(1, file)]
    }
    private func wayDown(_ w: Worker) -> [Vec3] {
        let file: Float = 0.42, before = -1.1 / max(site.wayLength, 1)
        return [site.onTheWay(1, file), site.onTheWay(0, file), site.onTheWay(before, file), corner + Vec3(0.42, 0, 0.20)]
    }
    /// Whoever gets to the top first takes the first place that is still empty, so that the rows close from the back
    /// and nobody has to walk through a stone.
    private func takeFirstPlace(_ w: Worker) {
        guard let mine = w.slot, site.isTradable(mine) else { return }
        var other: Worker?, best = mine
        for o in workers where o !== w && o.task == .haul && o.step < o.entry {
            if let s = o.slot, s < best, site.isTradable(s) {
                other = o
                best = s
            }
        }
        guard let other else { return }
        send(w, to: best)
        send(other, to: mine)
    }
    private func send(_ w: Worker, to slot: Int) {
        w.slot = slot
        w.path.replaceSubrange(w.entry..., with: site.wayTo(slot))
        w.nearest = .infinity
    }

    // MARK: Doing it

    /// One stretch of the way. Turns are rounded, and the last metre is walked straight and slowly. Returns true on arrival.
    private func walk(_ w: Worker, _ top: Float, _ dt: Float) -> Bool {
        guard w.step < w.path.count else { return true }
        let goal = w.path[w.step], isLast = w.step == w.path.count - 1
        let d = Vec3(goal.x - w.at.x, 0, goal.z - w.at.z), l = length(d)
        w.isMoving = true
        // nobody turns on their heel at full speed: the sharper the turn, the slower
        let heading = Vec3(sin(w.turn), 0, cos(w.turn)), bend = l > 0.4 ? clamp((dot(heading, d / l) + 0.35) / 1.15) : 1
        let limit = (isLast ? min(top, max(0.45, (4.4 * l).squareRoot())) : top) * mix(0.30, 1, bend)
        let free = l > 0.05 ? room(w, d / l, dt) : 1, pace = limit * free
        w.speed = w.speed < pace ? min(pace, w.speed + 2.8 * dt) : max(pace, w.speed - 4.5 * dt)
        if free < 0.1, w.speed < 0.15 {
            w.isMoving = false
            return false
        }
        let stride = w.speed * dt
        // corners are cut, and coming back the last point is only a place to look round from: nobody queues for it
        let near: Float = isLast ? (w.task == .back ? 0.9 : 0) : w.at.z > -4 ? 0.55 : 0.32
        if l <= max(stride, near) {
            if isLast, near == 0 { w.at = goal }
            w.step += 1
            w.nearest = .infinity
            w.stuck = 0
            return w.step >= w.path.count
        }
        // whoever gets no closer for a while stops being polite
        if l < w.nearest - 0.05 { w.nearest = l; w.stuck = max(0, w.stuck - 0.3) } else { w.stuck += dt }
        if w.stuck > 2.2 { w.stuck = 0 }
        var way = d / l
        if l > 0.5 { way = unit(way + dodge(w, way, l)) }
        // the body turns first and the feet follow
        let direct = clamp(1 - (l - 0.35) / 0.6)
        let move = dot(heading, way) < -0.2 ? mix(heading, way, 0.5) * 0.6 : unit(heading * (1 - direct) + way * (direct + 0.55))
        w.facing = atan2(way.x, way.z)
        let rise = goal.y - w.at.y
        ease(&w.slope, to: l > 0.3 ? rise / l : w.slope * 0.9, 9, dt)
        w.at += move * stride
        w.at.y += rise / l * min(stride, l)
        return false
    }
    /// Nobody walks into the back of the one in front, but whoever has waited too long squeezes past. 1 is a free way.
    private func room(_ w: Worker, _ way: Vec3, _ dt: Float) -> Float {
        guard w.mason == nil, w.task == .haul || w.task == .back else { return 1 }
        w.squeeze = max(0, w.squeeze - dt)
        let need: Float = w.task == .haul ? 1.35 : 0.9
        var free: Float = 1
        for o in workers where o !== w && o.task == w.task && abs(o.at.y - w.at.y) < 0.8 {
            let d = o.at - w.at, ahead = d.x * way.x + d.z * way.z
            // side by side in the same spot, one of the two lets the other go first
            guard ahead > (w.index > o.index ? -0.12 : 0.05), ahead < need, abs(d.x * way.z - d.z * way.x) < 0.30, cos(o.turn - w.turn) > 0.3 else { continue }
            free = min(free, clamp((ahead - need * 0.62) / (need * 0.38)))
        }
        if free < 0.8 { w.isJogging = false }  // nobody overtakes at a run
        w.held = free < 0.3 ? w.held + dt : max(0, w.held - dt)
        if w.held > 5 { w.held = 0; w.squeeze = 1.6 }
        return w.squeeze > 0 ? max(free, 0.7) : free
    }
    /// Too long without getting any closer: straight on, whoever is in the way.
    private func isPushing(_ w: Worker) -> Bool { w.stuck > 1.2 }
    /// Steps around stones and people in the way: past all of them on the side that needs the smaller step.
    private func dodge(_ w: Worker, _ way: Vec3, _ left: Float) -> Vec3 {
        guard w.at.z > -4, w.at.y < ground + 0.1, !isPushing(w) else { return .zero }
        let side = Vec3(way.z, 0, -way.x)
        var plus: Float = 0, minus: Float = 0
        func avoid(_ p: Vec3, _ r: Float) {
            let d = p - w.at, ahead = d.x * way.x + d.z * way.z, off = d.x * side.x + d.z * side.z
            guard ahead > -0.1, ahead < min(1.4, left), abs(off) < r else { return }
            let near = 1 - max(ahead, 0) / 1.6
            plus = max(plus, (r + off) * near)
            minus = max(minus, (r - off) * near)
        }
        for b in stones.bodies where b.role != .shard && !b.isHeld && b !== w.load && b.position.y - ground < 0.9 { avoid(b.position, 0.48) }
        for o in workers where o !== w && o.mason == nil && o.at.z > -4 { avoid(o.at, 0.48) }
        guard plus > 0 || minus > 0 else { return .zero }
        // once a side is chosen it takes a good reason to change it
        if w.passes > 0 ? plus > minus + 0.2 : minus > plus + 0.2 { w.passes = -w.passes }
        return side * (w.passes > 0 ? min(plus * 2.6, 1.4) : -min(minus * 2.6, 1.4))
    }
    private func keepApart(_ dt: Float) {
        for i in workers.indices {
            let a = workers[i]
            guard a.mason == nil, a.at.y < ground + 0.1, !isPushing(a) else { continue }
            for j in i + 1..<workers.count {
                let b = workers[j]
                guard b.mason == nil, b.at.y < ground + 0.1, !isPushing(b) else { continue }
                let d = Vec3(a.at.x - b.at.x, 0, a.at.z - b.at.z), l = length(d)
                guard l < 0.44, l > 1e-4 else { continue }
                let push = d / l * ((0.44 - l) * min(1, dt * 6))
                if a.isMoving { a.at += push }
                if b.isMoving { b.at -= push }
            }
        }
    }

    private func step(_ w: Worker, _ dt: Float, _ mood: Mood) {
        w.isMoving = false
        if mood == .strike {
            w.speed = 0
            if w.task == .haul { w.setDown = min(1, w.setDown + dt / 0.6) }
            guard let rescue, w !== rescue.patient, w.mason == nil, w.at.y < ground + 0.02 else { return }
            let away = rescue.clears(w.at, w.stepsAside ? 0.98 : 0.80) ?? elbowRoom(w)
            w.stepsAside = away != nil
            if let away {
                w.at += away * (1.1 * dt)
                w.facing = atan2(away.x, away.z)
                w.speed = 1.1
                w.isMoving = true
            }
            return
        }
        if w.setDown > 0 {  // turn back to the way first, then pick the block up again
            if w.setDown >= 1, cos(w.turn - w.facing) < 0.96 { return }
            w.setDown = max(0, w.setDown - dt / 0.7)
            return
        }
        let hurry: Float = mood == .grumble ? 0.85 : 1 + (isLate ? 1 : clamp((Float(waiting) - 4) / 12)) * 0.15, jogs = w.isJogging && mood != .grumble
        if w.mason != nil { return dress(w, dt) }

        switch w.task {
        case .rest, .home:
            if !w.isForeman {
                w.pause -= dt
                if w.pause < 0 {
                    if findStone(w) { return }
                    w.pause = dice.range(0.15, 0.5)
                }
            }
            if w.task == .home, walk(w, isGathered ? 2.8 : 1.1, dt) { w.task = .rest; w.speed = 0 }

        case .fetch:
            guard let b = w.load else { w.task = .rest; return }
            w.patience -= dt
            // the stone rolled away, or somebody stands in the way: think again
            if w.patience < 0 || length(b.position - w.grabbedAt) > 0.12 {
                w.load = nil
                w.pause = 0
                w.task = .rest
                return
            }
            if walk(w, jogs ? 2.4 : 1.28 * hurry, dt) {
                w.task = .lift
                w.clock = 0
                w.speed = 0
                w.facing = atan2(b.position.x - w.at.x, b.position.z - w.at.z)
                w.reach = length(Vec3(b.position.x - w.at.x, 0, b.position.z - w.at.z)) / w.scale
            }

        case .lift:
            guard let b = w.load else { w.task = .rest; return }
            if w.clock < 0.45 || b.isHeld || cos(w.turn - w.facing) > 0.985 { w.clock += dt / 1.05 * min(hurry, 1.6) }
            if w.clock >= 0.5, !b.isHeld { take(w, b) }
            if w.clock >= 1 {
                go(w, .haul, wayUp(w))
                w.slot = nil
                w.isBound = false
            }

        case .haul:
            let onRamp = w.step >= w.path.count - 1 || w.isBound
            if !w.isBound, w.step >= w.path.count - 1, let b = w.load {
                // choose the place on the way up
                w.isBound = true
                if b.role == .capstone {
                    w.path += site.summit
                } else if let s = site.claim(keystone: b.role == .keystone ? b.tag : nil) {
                    w.slot = s
                    w.entry = w.path.count
                    w.path += site.wayTo(s)
                } else {
                    letGo(w, slot: nil)
                    return go(w, .back, wayDown(w))
                }
            }
            if w.slot != nil, w.step == w.entry {
                takeFirstPlace(w)
                if let s = w.slot, !site.isReady(s) { w.speed = 0; return }
            }
            if walk(w, (onRamp ? 1.20 : 1.28) * hurry, dt) {
                w.task = .lay
                w.clock = 0
                w.speed = 0
            }

        case .lay:
            let seat = site.seat(w.slot)
            w.facing = atan2(seat.x - w.at.x, seat.z - w.at.z)
            w.clock += dt / 1.1 * min(1.5, hurry)
            if w.clock >= 0.5, let b = w.load {
                if let s = w.slot, site.lay(s, b) {
                    w.load = nil
                    events.append(.handedOver(b))
                } else {
                    if w.slot == nil, b.role == .capstone { site.setCapstone() }
                    letGo(w, slot: w.slot)
                }
            }
            if w.clock >= 1 {
                let up = w.slot.map { Array(site.wayTo($0).dropLast().reversed()) } ?? []
                w.slot = nil
                go(w, .back, up + wayDown(w))
            }

        case .back:
            let onRamp = w.at.y > ground + 0.05
            if isGathered, !onRamp { return go(w, .home, wayHome(w)) }
            if walk(w, isGathered ? 2.8 : jogs ? (onRamp ? 2.0 : 2.4) : 1.30 * hurry, dt) {
                if !findStone(w) { go(w, .home, wayHome(w)) }
            }
        case .toStone, .dress: break
        }
    }
    /// On strike nobody stands in front of somebody else: the later one of two steps aside, unless a stone lies there.
    private func elbowRoom(_ w: Worker) -> Vec3? {
        let need: Float = w.stepsAside ? 0.74 : 0.60
        for o in workers where o.index < w.index && o.mason == nil && o.at.y < ground + 0.1 && o !== rescue?.patient {
            let dx = w.at.x - o.at.x, dz = w.at.z - o.at.z
            guard abs(dx) < need, abs(dz) < 0.9 else { continue }
            let way: Float = dx == 0 ? 1 : dx.sign == .minus ? -1 : 1, next = w.at + Vec3(way * 0.25, 0, 0)
            guard abs(next.x) < edge - 0.4, !stones.bodies.contains(where: { $0.role != .shard && !$0.isHeld && length($0.position - next) < 0.55 }) else { continue }
            return Vec3(way, 0, 0)
        }
        return nil
    }
    private func take(_ w: Worker, _ b: Body) {
        stones.wakeNear(b)
        b.isHeld = true
        w.grabbedAt = b.position
        w.grabbedTurn = b.turn
        w.grip = Self.grip(Turn(axis: Vec3(0, 1, 0), angle: -w.facing) * b.turn, faceOut: b.role != .block)
        events.append(.lifted(b))
    }
    private func letGo(_ w: Worker, slot: Int?) {
        guard let b = w.load else { return }
        w.load = nil
        events.append(.laid(b, slot: slot, at: slot.map { site.seat($0) } ?? b.position))
        stones.remove(b)
    }
    /// Every way a box can sit square in the hands.
    private static let square: [Turn] = {
        let q = Float.pi / 2, up = [(Vec3(1, 0, 0), 0), (Vec3(1, 0, 0), q), (Vec3(1, 0, 0), 2 * q), (Vec3(1, 0, 0), -q), (Vec3(0, 0, 1), q), (Vec3(0, 0, 1), -q)]
        return up.flatMap { u in (0..<4).map { Turn(axis: Vec3(0, 1, 0), angle: Float($0) * q) * Turn(axis: u.0, angle: u.1) } }
    }()
    private static func grip(_ t: Turn, faceOut: Bool) -> Turn {
        func likeness(_ s: Turn) -> Float { abs(dot(s.v, t.v) + s.w * t.w) }
        let choice = faceOut ? square.filter { $0.apply(Vec3(0, 0, 1)).z > 0.9 && $0.apply(Vec3(0, 1, 0)).y > 0.9 } : square
        return choice.max { likeness($0) < likeness($1) } ?? .none
    }

    /// A mason follows the courses and squares up each new stone.
    private func dress(_ w: Worker, _ dt: Float) {
        if let m = w.mason, let t = site.treader(m) {
            (w.task, w.at, w.homeTurn, w.facing, w.speed) = (.rest, t.at, t.turn, t.turn, t.speed)
            w.isMoving = t.speed > 0.05
            w.isTreading = true
            return
        }
        if w.isTreading { (w.isTreading, w.speed) = (false, 0); go(w, .home, [w.home]) }
        func next() -> Bool {
            guard !isGathered, let i = site.nextToDress(mason: w.mason ?? 0) else { return false }
            w.slot = i
            return true
        }
        switch w.task {
        case .rest:
            w.pause -= dt
            if w.pause < 0, next(), let s = w.slot {
                go(w, .toStone, (site.isRampUp ? [site.foot, site.head] : []) + site.masonWay(s))
            }
        case .toStone:
            if walk(w, 1.28, dt) {
                w.task = .dress
                w.clock = 0
                w.speed = 0
                w.facing = site.turn
                w.dressing = dice.range(3, 5.5)
            }
        case .dress:
            w.clock += dt
            guard w.clock > w.dressing || isGathered else { return }
            let before = w.slot.map { site.masonWay($0)[0] }
            if next(), let s = w.slot, let before {
                go(w, .toStone, [before] + site.masonWay(s))
            } else if w.clock > w.dressing + 2.5 || isGathered, let before {
                w.slot = nil
                go(w, .home, [before] + (site.isRampUp ? [site.head, site.foot] + site.wayAround(from: site.foot, to: w.home) : []) + [w.home])
            }
        case .home:
            if walk(w, isGathered ? 2.8 : 1.2, dt) { w.task = .rest; w.pause = 0.5; w.speed = 0; w.facing = w.homeTurn }
        default: w.task = .rest
        }
    }

    // MARK: Acting

    private func width(_ w: Worker) -> Float {
        guard let b = w.load else { return 0.52 }
        return abs(w.grip.apply(Vec3(b.half.x, 0, 0)).x) * 2 / w.scale + abs(w.grip.apply(Vec3(0, b.half.y, 0)).x) * 2 / w.scale + abs(w.grip.apply(Vec3(0, 0, b.half.z)).x) * 2 / w.scale
    }

    /// Decides what the body is doing, then eases into it from whatever it did last.
    private func choosePose(_ w: Worker, _ dt: Float, _ mood: Mood) {
        let own = time + w.own * 40
        var p: Pose, doing: String, fade: Float = 0.30
        let resting = w.task == .rest

        if w.setDown > 0, w.setDown < 1 {
            (p, doing, fade) = (Acting.lift(mix(1, 0.5, w.setDown), height: 0.25, wide: width(w)).pose, "set", 0.15)
        } else if let part = rescue?.act(w, dt) {
            (p, doing, fade) = part
        } else if mood == .strike, !w.isMoving {
            let a = Acting.protest(time, w.own, sign: w.index % 2 == 0)
            (p, doing, fade) = (a.pose, "strike", 0.35)
            w.beat = a.beat
        } else if w.isMoving {
            let load: Float = w.task == .haul && mood != .strike ? 1 : 0, speed = w.speed / w.scale
            p = stride(w, speed, load, dt)
            if abs(w.slope) > 0.02 { Acting.climb(&p, w.slope) }
            if load > 0 { Acting.hold(&p, wide: width(w)) }
            if w.isForeman { Acting.staff(&p) }
            doing = load > 0 ? "haul" : "walk"
        } else {
            switch w.task {
            case .lift:
                let from = w.load.map { $0.isHeld ? w.grabbedAt.y : $0.position.y } ?? ground
                (p, doing) = (Acting.lift(w.clock, height: (from - w.at.y) / w.scale, reach: w.reach, wide: width(w)).pose, "lift")
            case .lay:
                (p, doing) = (Acting.lift(1 - w.clock, height: site.seatHeight / w.scale, reach: 0.6 / w.scale, wide: width(w)).pose, "lay")
            case .haul:  // waiting on the ramp, block in hand
                p = Pose()
                Acting.hold(&p, wide: width(w))
                doing = "hold"
            case .dress:
                let a = Acting.chisel(time + w.own, clamp(1 - (w.clock - w.dressing + 0.1) * 3))
                (p, doing, fade) = (a.pose, "dress", 0.5)
                w.mallet = a.mallet
                if a.hit, !w.hits, let s = w.slot { events.append(.tapped(site.chiselPoint(s))) }
                w.hits = a.hit
            default:
                if resting, mood == .cheer {
                    (p, doing) = (Acting.cheer(time, w.own), "cheer")
                } else if w.isForeman, isBusy {
                    (p, doing, fade) = (Acting.order(own), "order", 0.5)
                } else {
                    p = idle(w, dt, own)
                    (doing, fade) = ("idle\(w.way)", 0.75)
                }
            }
        }

        if doing != w.doing {
            // out of a walk it takes two steps to stand
            if !w.isMoving, w.wasMoving { fade = max(fade, 0.45) }
            w.from = w.shown
            w.doing = doing
            w.fade = 0
            w.fadeTime = fade
        }
        w.fade = min(1, w.fade + dt / w.fadeTime)
        w.shown = w.fade >= 1 ? p : Pose.stepping(w.from, p, w.fade)
        w.pose = p
        w.wasMoving = w.isMoving

        // which way to look when standing still
        let isInRescue = w.index >= workers.count || w === rescue?.patient
        if !w.isMoving, resting, !isInRescue { w.facing = stance(w, mood) }
        if mood == .strike, !isInRescue, !w.isMoving, w.setDown == 0 || w.setDown >= 1 {
            let f = clamp(-w.at.x * 0.05, -0.45, 0.45)
            turn(w, to: f, 5, dt)
        } else {
            turn(w, to: w.facing, w.isMoving ? 8 : 5, dt)
        }
        if rescue?.tilt ?? 0 < 1.5 || w !== rescue?.patient { w.blink -= dt }
        if w.blink < -0.13 { w.blink = dice.range(1.5, 5.5) }
        if w.isMoving, !w.isTreading, dice.unit() < dt * 3 { events.append(.stepped(w.at)) }
    }

    /// Walking, or running once it takes longer steps than legs can walk.
    private func stride(_ w: Worker, _ speed: Float, _ load: Float, _ dt: Float) -> Pose {
        let runs = load < 0.5 && speed > (w.run > 0.5 ? 1.95 : 2.15)
        w.run = clamp(w.run + (runs ? dt : -dt) / 0.35)
        w.phase += dt * Acting.cycleRate(speed, load, run: w.run)
        w.phase -= w.phase.rounded(.down)
        return Acting.walk(phase: w.phase, speed: speed, load: load, run: w.run, style: w.style)
    }
    /// Turns the body as fast as a person can. Whoever stands takes small steps while turning.
    private func turn(_ w: Worker, to goal: Float, _ rate: Float, _ dt: Float) {
        let most = (w.isMoving ? 3.6 : 3.0) * dt, by = clamp(wrapped(goal - w.turn) * (1 - exp(-rate * dt)), -most, most)
        w.turn = wrapped(w.turn + by)
        let isTurning = !w.isMoving && dt > 0 && abs(by) > 0.45 * dt && w.setDown == 0 && w.task != .lift && w.task != .lay
        w.shuffle = clamp(w.shuffle + (isTurning ? dt : -dt) / 0.2)
        guard w.shuffle > 0, !w.isMoving else { return }
        w.phase += dt * 1.35
        w.phase -= w.phase.rounded(.down)
        Acting.shuffle(&w.shown, phase: w.phase, smooth(w.shuffle))
    }

    private func idle(_ w: Worker, _ dt: Float, _ own: Float) -> Pose {
        w.wayFor -= dt
        if w.wayFor < 0 {
            w.wayFor = dice.range(7, 14)
            // neighbours do not mirror each other
            let near = workers.filter { $0 !== w && $0.mason == nil && $0.task == .rest && length($0.at - w.at) < 3 }.map(\.way)
            let free = Self.ways.filter { $0 != w.way && ($0 != .sit || abs(w.home.x) > 6) }, other = free.filter { !near.contains($0) }
            let list = other.isEmpty ? free : other
            w.way = list[dice.below(list.count)]
        }
        if w.isForeman, w.way == .squat || w.way == .sit || w.way == .stretch { w.way = .shade }
        var p = Acting.wait(w.way, own, w.own)
        if w.isForeman { Acting.staff(&p) }
        if alert > 0, w.mason == nil {
            let k = clamp(alert * 2)
            p.head.x = mix(p.head.x, -0.42, k)
            p.head.y = mix(p.head.y, clamp(-w.home.x * 0.10, -0.7, 0.7), k)
        }
        return p
    }
    private func stance(_ w: Worker, _ mood: Mood) -> Float {
        if w.mason != nil { return w.homeTurn }
        let x = w.home.x
        if isGathered { return site.turn - (Float(w.index) - 8) * 0.03 }
        if w.isForeman, isBusy, mood != .strike { return 0.35 }
        if mood == .cheer { return -x * 0.05 }
        switch w.way {
        case .talk: return x > 0 ? -0.75 : 0.75
        case .shade: return abs(x) > 5 ? .pi * (x > 0 ? -0.80 : 0.80) - 0.1 : -0.1
        case .arms: return -x * 0.09
        default: return -x * 0.045 + (w.own - 0.5) * 0.5
        }
    }

    // MARK: Showing it

    private func show(_ w: Worker, _ mood: Mood) {
        let tilt = w === rescue?.patient ? rescue!.tilt : 0
        // lying down, the back rests on the ground and not the middle of the body
        let root = Skeleton.Root(at: w.at + Vec3(0, 0.012 + 0.125 * w.look.girth * w.scale * sin(tilt), 0), yaw: w.turn, scale: w.scale, tilt: tilt)
        let hands = bones.withUnsafeMutableBufferPointer {
            Skeleton.solve(w.shown, root, girth: w.look.girth, into: $0.baseAddress! + w.index * Skeleton.boneCount)
        }
        carry(w)

        func turned(_ pitch: Float, _ roll: Float = 0) -> Turn {
            Turn(axis: Vec3(0, 1, 0), angle: w.turn) * Turn(axis: Vec3(1, 0, 0), angle: pitch) * Turn(axis: Vec3(0, 0, 1), angle: roll)
        }
        func off(_ p: Vec3) -> Vec3 { root.turned(p) * w.scale }
        let strike = mood == .strike
        if w.index >= workers.count || w === rescue?.patient { return }
        if w.isForeman {
            var at = hands.right
            if !strike { at.y = w.at.y + 0.975 * w.scale }
            props.append(Prop(tool: .staff, at: at, turn: turned(strike ? 0 : -0.06)))
        } else if strike, w.index % 2 == 0, w.fade > 0.6, !w.isMoving, w.setDown == 0 || w.setDown >= 1 {
            props.append(Prop(tool: .sign, at: hands.right + off(Vec3(0, 0.05, 0.04)), turn: turned(0.05, 0.16 * w.beat)))
        }
        if w.mason != nil, !w.isTreading {
            let on = w.task == .dress
            props.append(Prop(tool: .chisel, at: hands.left + off(on ? Vec3(0, -0.05, 0.03) : Vec3(0, -0.06, 0)), turn: turned(on ? 0.30 : 2.6)))
            props.append(Prop(tool: .mallet, at: hands.right + off(on ? Vec3(0, 0.02, 0.06) : Vec3(0, -0.06, 0)), turn: turned(on ? w.mallet : 2.6)))
        }
    }

    /// The block goes where the hands are.
    private func carry(_ w: Worker) {
        guard let b = w.load, b.isHeld, w.setDown < 1 else { return }
        let ahead = Vec3(sin(w.turn), 0, cos(w.turn)), k = w.scale
        var y = Acting.carried.y, z = Acting.carried.z
        switch w.task {
        case .lift:
            let l = Acting.lift(w.clock, height: (w.grabbedAt.y - w.at.y) / k, reach: w.reach, wide: 0.52)
            (y, z) = (l.y, l.z)
        case .lay:
            let l = Acting.lift(1 - w.clock, height: site.seatHeight / k, reach: 0.6 / k, wide: 0.52)
            (y, z) = (l.y, l.z)
        default:
            if w.setDown > 0 {
                let l = Acting.lift(mix(1, 0.5, w.setDown), height: 0.25, wide: 0.52)
                (y, z) = (l.y, l.z)
            } else {
                y += Acting.give(w.shown)
            }
        }
        var at = w.at + ahead * (z * k), turn = Turn(axis: Vec3(0, 1, 0), angle: w.turn) * w.grip
        at.y += y * k + (w.task == .haul ? w.slope * z * k * 0.35 : 0)
        if w.task == .lift {
            let u = smooth(clamp((w.clock - 0.5) / 0.3))
            at.x = mix(w.grabbedAt.x, at.x, u)
            at.z = mix(w.grabbedAt.z, at.z, u)
            turn = w.grabbedTurn.towards(turn, u)
        } else if w.task == .lay {
            let u = smooth(clamp(w.clock / 0.5)), s = site.seat(w.slot)
            at = Vec3(mix(at.x, s.x, u), mix(at.y, s.y, u * u), mix(at.z, s.z, u))
            // the shortest way round to lie square with the wonder
            let quarter = Float.pi / 2, off = wrapped(site.turn - w.turn), least = b.role == .block ? off - (off / quarter).rounded() * quarter : off
            turn = Turn(axis: Vec3(0, 1, 0), angle: w.turn + least * u) * w.grip
        }
        b.position = at
        b.turn = turn
        b.lastPosition = at
        b.lastTurn = turn
    }
}

@inline(__always) private func ease(_ v: inout Float, to goal: Float, _ rate: Float, _ dt: Float) { v += (goal - v) * (1 - exp(-rate * dt)) }
