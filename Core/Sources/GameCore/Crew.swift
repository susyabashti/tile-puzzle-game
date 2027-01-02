import Foundation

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

    public enum Tool: Int, Sendable { case chisel, mallet, sign, stretcher }
    public struct Prop: Sendable {
        public var tool: Tool
        public var at: Vec3
        public var turn: Turn
    }

    enum Task { case rest, home, fetch, lift, haul, lay, back, toStone, dress }
    /// What the body is doing. As long as it stays the same the pose goes on, and with something else it changes over.
    enum Act: Equatable { case nothing, idle(Acting.Idle), stand, walk, haul, hold, lift, lay, set, up, dress, order, cheer, strike, sway, lie, carried, bear, raise }

    final class Worker {
        let index: Int
        let isForeman: Bool
        /// Which mason this is, or nothing for those who carry.
        let mason: Int?
        /// A number of their own, 0...1.
        let own: Float
        /// World units to their metre, and how wide they are against the others.
        var scale: Float
        var girth: Float = 1
        var home: Vec3
        var homeTurn: Float = 0

        var at: Vec3
        /// Where they were a frame ago.
        var before = Vec3.zero
        var turn: Float = 0
        var facing: Float = 0
        /// How fast they really get along, a little smoothed. The legs follow this.
        var speed: Float = 0
        /// How fast they mean to go: ahead, to their left, and both together in the world.
        var forward: Float = 0
        var sideways: Float = 0
        var velocity = Vec3.zero
        /// How others press them out of the way.
        var push = Vec3.zero
        /// How fast the body turns, in radians per second.
        var spin: Float = 0
        var slope: Float = 0
        var isMoving = false
        /// Whether they hurry on this leg of the way, and how far they have gone from a walk, 0, into a run, 1.
        var isJogging = false
        var run: Float = 0
        /// Their own way of walking.
        let style: Gait.Style
        /// How long not to run, after catching up with somebody.
        var calm: Float = 0
        /// How far they turn off the direct way for the sake of others.
        var veer: Float = 0
        /// Whether they are on their way in this very moment, all but there, or waiting for those in front.
        var isWalking = false
        var isClose = false
        var isQueuing = false
        /// How close to the next point of the way so far, and how long without getting any closer.
        var nearest = Float.infinity
        var stuck: Float = 0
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
        /// Where somebody has to look who stands square before the block they are after.
        var square: Float = 0
        /// Where the block was when they took it, or will be once they have put it down.
        var grabbedAt = Vec3.zero
        var grabbedTurn = Turn.none
        /// The way the block is turned in the hands, and the way it lay before them.
        var grip = Turn.none
        var lying = Turn.none
        /// Half the size of the block they are busy with, where they are laying it, and how far their fingers have closed round it.
        var held = Acting.usual * 0.8
        var seat = Vec3.zero
        var closed: Float = 0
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
        var doing = Act.nothing
        /// Put in their place without walking there: they are found in their pose, and do not take it before everybody's eyes.
        var isFresh = true
        var wasMoving = false
        /// How much they step on the spot, turning round.
        var shuffle: Float = 0
        var beat: Float = 0
        var hits = false
        var mallet: Float = 1

        init(_ i: Int, mason: Int?, home: Vec3) {
            index = i
            isForeman = i == 0
            self.mason = mason
            self.home = home
            at = home
            let mine = (Float(i) * 0.618).truncatingRemainder(dividingBy: 1)
            own = mine
            style = Gait.Style(own: mine)
            scale = 0.80 * (1 + Float((i * 7) % 5 - 2) * 0.018)
            pause = Float(i) * 0.12
            wayFor = 5 + Float(i) * 1.3
            phase = Float(i) * 0.37
        }
    }

    let workers: [Worker]
    public let site: Site
    let stones: RigidWorld
    private var dice = Dice(seed: 99)
    let ground: Float
    /// Where the way to the site leaves the forecourt.
    public var corner = Vec3(7.4, -5.55, 1.55)
    private var spread: Float = 1
    /// What whoever is looking for their way sees. The array keeps its room.
    var things: [Obstacle] = []
    private var time: Float = 0
    /// Counts down while everyone looks up at the board after something broke.
    private var alert: Float = 0
    private(set) var isGathered = false
    /// Who faints and who carries them off, once everybody is on strike.
    private(set) var rescue: Rescue?
    /// The block that fell out of the hands of whoever fainted.
    private var dropped: Body?
    private(set) var edge: Float = 10.6
    /// How much faster than usual time runs for everyone.
    public var rush: Float = 1
    /// The last stones: whoever has empty hands runs.
    public var isLate = false
    public private(set) var events: [Event] = []

    /// The bodies, by number, with the two bearers last. Until they are known, nobody has a face to pull or clothes that swing.
    public var figures: [Figure] = [] {
        didSet {
            for i in lives.indices { lives[i] = Life(i < figures.count ? figures[i] : nil) }
            for w in workers + (rescue?.bearers ?? []) { fit(w) }
        }
    }
    private var lives: [Life]
    /// Whether everybody is alive in every detail, and not only those in front, for a camera that goes close to the building site.
    public var isWatchedClosely = false

    // what to draw
    public private(set) var bones: [Bone]
    public private(set) var props: [Prop] = []
    public var count: Int { workers.count + (rescue == nil ? 0 : 2) }
    public func place(_ i: Int) -> Vec3 { person(i).at }
    /// World units to one metre of this person.
    public func scale(_ i: Int) -> Float { person(i).scale }
    /// Face, sweat, flesh, clothes and hands of this person, for as long as `figures` stays the same.
    public func life(_ i: Int) -> Life { lives[i] }
    private func person(_ i: Int) -> Worker { i < workers.count ? workers[i] : rescue!.bearers[i - workers.count] }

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
        precondition(carriers + masons <= 64)  // `walk` has one bit for each
        workers = (0..<carriers + masons).map { i in
            let h = Self.homes[i % Self.homes.count]
            return Worker(i, mason: i >= carriers ? i - carriers : nil, home: Vec3(h.0, stones.ground, h.1))
        }
        for w in workers { w.way = Self.ways[w.index % 12] }
        bones = Array(repeating: .zero, count: (workers.count + 2) * Skeleton.boneCount)
        lives = (0..<workers.count + 2).map { _ in Life(nil) }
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
    private func fit(_ w: Worker) {
        guard w.index < figures.count else { return }
        w.scale = 0.80 * figures[w.index].scale
        w.girth = figures[w.index].girth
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
        defer { events = [] }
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
    /// Whether nobody is high up on the ramp or on the wonder any more. Whoever is low on the ramp comes down with it when it goes.
    public var isDown: Bool { workers.allSatisfy { $0.isTreading || $0.at.y < ground + 1.2 } }
    public var isBusy: Bool { site.isBusy || waiting > 0 || workers.contains { $0.load != nil } }

    /// When the last stone is up the crew gathers in front of the wonder; in the morning it goes back to the board.
    /// `atOnce` puts everybody in their place without walking there.
    public func celebrate(_ on: Bool, atOnce: Bool = false) {
        guard on != isGathered else { return }
        isGathered = on
        let places = on ? gatheringPlaces() : []
        for (i, w) in workers.filter({ $0.mason == nil }).enumerated() {
            if on {
                w.home = places[i]
            } else {
                let h = Self.homes[w.index % Self.homes.count]
                w.home = Vec3(h.0 * spread, ground, h.1)
            }
            if atOnce {
                w.at = w.home
                w.task = .rest
                w.turn = stance(w, .work)
                halt(w)
                w.isFresh = true
                lives[w.index].startFresh()
            } else if w.task == .rest {
                go(w, .home, on ? wayHome(w) : [w.home])
            }
        }
    }
    /// A place for everybody but the masons, who stand among the others where they are at home.
    private func gatheringPlaces() -> [Vec3] {
        let masons = workers.filter { $0.mason != nil }.map(\.home), count = workers.count - masons.count
        for total in count...(count + masons.count * 2) {
            let free = (0..<total).map { site.gathering($0, of: total) }.filter { p in
                !masons.contains { length(Vec3($0.x - p.x, 0, $0.z - p.z)) < 0.75 }
            }
            if free.count >= count { return Array(free.prefix(count)) }
        }
        return (0..<count).map { site.gathering($0, of: count) }
    }
    /// A new level: everyone back to their places, hands empty.
    public func reset() {
        isGathered = false
        (rescue, dropped) = (nil, nil)
        time = 0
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
            w.calm = 0
            w.veer = 0
            w.spin = 0
            w.stuck = 0
            halt(w)
            w.isTreading = false
            w.isFresh = true
        }
        settleMasons()
        for l in lives { l.startFresh() }
    }

    // MARK: Time

    public func update(_ dt: Float, mood: Mood) {
        props.removeAll(keepingCapacity: true)
        site.update(dt * rush, isWorking: mood != .strike)
        for a in site.takeArrivals() {
            events.append(.laid(a.body, slot: nil, at: a.at))
            stones.remove(a.body)
        }
        if mood == .strike, rescue == nil {
            rescue = Rescue(among: workers, stones: stones.bodies, ground: ground, edge: edge)
            for w in rescue?.bearers ?? [] { fit(w) }
            if let rescue { faint(rescue.patient, dropsAt: rescue.dropsAt) }
        }
        let n = max(1, Int(rush.rounded(.up))), part = dt * rush / Float(n)
        for w in workers { w.before = w.at }
        for _ in 0..<n {
            time += part
            alert = max(0, alert - part)
            for w in workers {
                let was = w.at
                step(w, part, mood)
                // between one errand and the next nobody freezes in mid-step
                if w.at == was, mood != .strike { w.at += w.velocity * part }
                guard w.at.z < -4 else { continue }
                if let y = site.height(at: w.at) { w.at.y += clamp(y - w.at.y, -1.4 * part, 1.4 * part) }
            }
            keepApart(part)
        }
        for w in workers where !w.isTreading && dt > 0 {
            let way = Vec3(w.at.x - w.before.x, 0, w.at.z - w.before.z), real = length(way) / (dt * rush)
            w.speed += (real - w.speed) * (1 - exp(-14 * dt * rush))
            w.isMoving = w.task != .lift && w.speed > (w.isMoving ? 0.06 : 0.12)
        }
        if mood == .strike {
            if let at = rescue?.update(dt) { events.append(.fainted(at)) }
            for b in stones.bodies where b.role != .shard && !b.isHeld {
                if b === dropped, let rescue, rescue.isDropping {  // it slides on until it is out of the way, and then lies still
                    let way = Vec3(rescue.dropsAt.x - b.position.x, 0, rescue.dropsAt.z - b.position.z), l = length(way)
                    guard l > 0.08 else { continue }
                    let v = unit(way) * min(2.8, (20 * l).squareRoot()), k = min(1, 30 * dt)
                    b.wake()
                    b.velocity.x += (v.x - b.velocity.x) * k
                    b.velocity.z += (v.z - b.velocity.z) * k
                    continue
                }
                guard let speed = rescue?.pushes(b.position) else { continue }
                b.wake()
                // firmly enough for the ground not to hold it back
                b.velocity.z += (speed - b.velocity.z) * min(1, 30 * dt)
            }
        } else {
            (rescue, dropped) = (nil, nil)
        }
        for i in 0..<count {
            let w = person(i)
            choosePose(w, dt * rush, mood)
            show(w, mood)
            let now = doing(w, mood)
            bones.withUnsafeBufferPointer { lives[w.index].step(dt * rush, $0.baseAddress! + w.index * Skeleton.boneCount, now) }
        }
        if let rescue, !rescue.isOver { props.append(Prop(tool: .stretcher, at: rescue.stretcher, turn: .none)) }
    }

    // MARK: Finding work

    /// Goes for the best stone that can be reached: nothing on top of it, and room to stand beside it. No stone, no work.
    private func findStone(_ w: Worker) -> Bool {
        var best: (cost: Float, body: Body, spot: Vec3, square: Float)?
        let loose = stones.bodies.filter { $0.role != .shard && !$0.isHeld }
        for b in loose where b.isAsleep && !workers.contains(where: { $0.load === b }) {
            if b.role == .capstone, loose.count > 1 || workers.contains(where: { $0.load != nil }) { continue }
            let covered = loose.contains { o in
                o !== b && o.position.y > b.position.y + 0.12 && abs(o.position.x - b.position.x) < 0.40 && abs(o.position.z - b.position.z) < 0.40
            }
            if covered { continue }
            let far = length(Vec3(b.position.x - w.at.x, 0, b.position.z - w.at.z))
            if let best, far * 0.8 > best.cost { continue }
            for (n, half) in Self.sides(b) {
                // square before one of its sides, from the front if possible, so that the player sees it
                let a = abs(atan2(n.x, n.z))
                for gap in [Float(0), 0.10] {
                    let spot = Vec3(b.position.x, ground, b.position.z) + n * (half + Acting.carried(.zero).z * w.scale + gap)
                    if spot.z < 0.95 && abs(spot.x) < 5.5 { continue }
                    func isBlocked(_ room: Float) -> Bool {
                        loose.contains { o in
                            o !== b && o.position.y - ground < 1.0 && abs(o.position.x - spot.x) < room && abs(o.position.z - spot.z) < room
                        }
                    }
                    if isBlocked(0.28) || workers.contains(where: { $0 !== w && isTaken(spot, by: $0) }) { continue }
                    var cost = length(Vec3(spot.x - w.at.x, 0, spot.z - w.at.z)) + gap * 4 + a * 0.5 + (isBlocked(0.36) ? 2 : 0)
                    // rather not turn round with a block right before the pharaoh
                    if let king = workers.first, king.isForeman, length(Vec3(spot.x - king.at.x, 0, spot.z - king.at.z)) < 0.95 { cost += 4 }
                    if cost < best?.cost ?? .infinity { best = (cost, b, spot, atan2(-n.x, -n.z)) }
                }
            }
        }
        guard let best else { return false }
        w.load = best.body
        w.held = best.body.half
        w.grabbedAt = best.body.position
        w.square = best.square
        w.patience = 6 + best.cost * 1.1
        go(w, .fetch, aroundTheHeap(w, to: best.spot))
        return true
    }
    /// The four sides of a block as it lies there: which way each one faces, and how far it is from the middle.
    private static func sides(_ b: Body) -> [(Vec3, Float)] {
        let axes = [(Vec3(1, 0, 0), b.half.x), (Vec3(0, 1, 0), b.half.y), (Vec3(0, 0, 1), b.half.z)].map { (b.turn.apply($0.0), $0.1) }
        return axes.sorted { abs($0.0.y) < abs($1.0.y) }.prefix(2).flatMap { side in
            let n = unit(Vec3(side.0.x, 0, side.0.z))
            return [(n, side.1), (-n, side.1)]
        }
    }
    private func isTaken(_ spot: Vec3, by w: Worker) -> Bool {
        switch w.task {
        case .fetch: return w.path.last.map { length($0 - spot) < 0.62 } ?? false
        case .lift: return length(w.at - spot) < 0.62
        case .rest: return length(w.at - spot) < 0.46
        default: return false
        }
    }
    /// The front edge of whatever lies about.
    private var lane: Float {
        var z: Float = 2.5
        for b in stones.bodies where b.role != .shard && !b.isHeld && b.position.y - ground < 0.8 && abs(b.position.x) < 6 { z = max(z, b.position.z + 0.5) }
        return min(z, 4.6)
    }
    private func aroundTheHeap(_ w: Worker, to b: Vec3) -> [Vec3] {
        let a = w.at
        guard abs(a.x - b.x) > 1.2, min(a.z, b.z) < lane - 0.2 else { return [b] }
        let z = lane, way: Float = b.x > a.x ? 1 : -1
        var out: [Vec3] = []
        if a.z < z - 0.2 && abs(a.x) < 5.2 { out.append(clearOfHomes(Vec3(a.x + way * 0.5, ground, z), w)) }
        if b.z < z - 0.2 && abs(b.x) < 5.2 { out.append(clearOfHomes(Vec3(b.x - way * 0.4, ground, z + 0.05), w)) }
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
        let out = Vec3(a.x + way * min(1.4, abs(d) * 0.4), ground, z), there = Vec3(b.x - way * 0.35, ground, z)
        return [clearOfHomes(out, w), clearOfHomes(there, w), b]
    }

    func go(_ w: Worker, _ task: Task, _ path: [Vec3]) {
        w.task = task
        w.path = path
        w.step = 0
        w.clock = 0
        w.nearest = .infinity
        w.stuck = 0
        // the more stones lie about, the more people run for them, some sooner than others
        w.isJogging = task != .haul && (isGathered || isLate || Float(waiting) > 5 + w.own * 9)
    }
    /// Metres to the right of the middle, for someone going up.
    private static let upFiles: (Float, Float) = (-0.66, -0.16), downFile: Float = 0.46
    /// From the board to the head of the way: there on the left in two files, and back again on the right.
    private func wayUp(_ w: Worker) -> [Vec3] {
        let file = w.index % 2 == 0 ? Self.upFiles.0 : Self.upFiles.1, before = -1.1 / max(site.wayLength, 1)
        let out = corner + Vec3(-0.05 + file * 0.8, 0, -0.18)
        return aroundTheHeap(w, to: out) + [site.onTheWay(before, file), site.onTheWay(0, file), site.onTheWay(1, file)]
    }
    private func wayDown(_ w: Worker) -> [Vec3] {
        // when all is done nobody comes up any more, and there is room for two files
        let file = isGathered && w.index % 2 == 0 ? Self.upFiles.1 : Self.downFile, before = -1.1 / max(site.wayLength, 1)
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
        w.path.replaceSubrange(w.entry..., with: keepLeft(site.wayTo(slot), from: site.head))
        w.nearest = .infinity
    }

    // MARK: Doing it

    private func step(_ w: Worker, _ dt: Float, _ mood: Mood) {
        (w.isWalking, w.isClose) = (false, false)
        if mood == .strike, !isBusyWithBlock(w) {
            if w === rescue?.patient { halt(w) } else { comeToRest(w, dt) }
            if w.isTreading { (w.speed, w.isMoving) = (0, false) }
            let isFree = w !== rescue?.patient && w.mason == nil && w.at.y < ground + 0.02
            // a block is not put down where the stretcher has to go
            let first = isFree && w.task == .haul && w.setDown == 0 ? rescue?.keepsFree(w.at) ?? rescue?.keepsFree(w.at + Vec3(sin(w.turn), 0, cos(w.turn)) * 0.5) : nil
            if w.task == .haul, first == nil {
                if w.setDown < 0.7, let b = w.load { (w.grabbedAt, w.grabbedTurn, w.lying) = beforeTheFeet(w, b) }
                w.setDown = min(1, w.setDown + dt / 0.9)
            }
            guard let rescue, isFree else { return }
            var away = first ?? rescue.clears(w.at, w.stepsAside ? 1.04 : 0.90), pace: Float = 1.1
            if let stone = stoneRoom(w) {
                pace = stone.isNear ? 1.9 : 1.1
                let both = (away ?? .zero) + stone.away
                // between the two there is only the way along
                away = length(both) > 0.4 ? unit(both) : Vec3(stone.away.z, 0, -stone.away.x) * (stone.away.z * w.at.x < 0 ? -1 : 1)
            }
            away = away ?? elbowRoom(w)
            w.stepsAside = away != nil
            if let away {
                w.at += away * (pace * dt)
                w.facing = atan2(away.x, away.z)
            }
            return
        }
        if w.setDown > 0 || !isUnderWay(w) { comeToRest(w, dt) }
        if w.setDown > 0 {  // turn back to the way first, then pick the block up again
            if w.setDown >= 1, cos(w.turn - w.facing) < 0.96 { return }
            w.setDown = max(0, w.setDown - dt)
            return
        }
        let hurry: Float = mood == .grumble ? 0.85 : 1 + (isLate ? 1 : clamp((Float(waiting) - 4) / 12)) * 0.15, jogs = w.isJogging && mood != .grumble
        if w.mason != nil { return dress(w, dt) }

        switch w.task {
        case .rest, .home:
            w.pause -= dt
            if w.pause < 0 {
                if !w.isForeman, findStone(w) { return }
                w.pause = dice.range(0.15, 0.5)
                if w.task == .rest, makeWay(w) { return }
            }
            if w.task == .home, walk(w, isGathered ? 2.8 : 1.1, dt) { w.task = .rest }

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
                w.facing = w.square
                w.lying = Self.grip(Turn(axis: Vec3(0, 1, 0), angle: -w.facing) * b.turn)
            }

        case .lift:
            guard let b = w.load else { w.task = .rest; return }
            if !b.isHeld {  // right before its middle
                let left = Vec3(cos(w.facing), 0, -sin(w.facing))
                w.at += left * (dot(b.position - w.at, left) * (1 - exp(-6 * dt)))
            }
            if w.clock < 0.45 || b.isHeld || cos(w.turn - w.facing) > 0.9992 { w.clock += dt / 1.5 * min(hurry, 1.6) }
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
                    w.path += keepLeft(site.wayTo(s), from: site.head)
                } else {
                    letGo(w, slot: nil)
                    return go(w, .back, wayDown(w))
                }
            }
            if w.slot != nil, w.step == w.entry {
                takeFirstPlace(w)
                if let s = w.slot, !site.isReady(s) {
                    // the head of the queue
                    comeToRest(w, dt)
                    (w.isWalking, w.isQueuing, w.stuck) = (true, true, 0)
                    return
                }
            }
            if walk(w, (onRamp ? 1.20 : 1.28) * hurry, dt) {
                w.task = .lay
                w.clock = 0
                w.seat = site.seat(w.slot)
                // square before the place, like the stones round it
                let quarter = Float.pi / 2
                w.facing = site.turn + ((atan2(w.seat.x - w.at.x, w.seat.z - w.at.z) - site.turn) / quarter).rounded() * quarter
            }

        case .lay:
            if w.clock > 0 || cos(w.turn - w.facing) > 0.995 && w.speed < 0.2 { w.clock += dt / 1.5 * min(1.5, hurry) }
            if w.clock >= 0.56, let b = w.load {
                (w.grabbedAt, w.grabbedTurn) = (b.position, b.turn)
                if let s = w.slot, site.lay(s, b) {
                    w.load = nil
                    events.append(.handedOver(b))
                } else {
                    if w.slot == nil, b.role == .capstone { site.setCapstone() }
                    letGo(w, slot: w.slot)
                }
            }
            if w.clock >= 1 {
                let up = w.slot.map { Array(site.wayTo($0).dropLast().reversed()) } ?? [], down = wayDown(w)
                w.slot = nil
                go(w, .back, keepLeft(up + down.prefix(1), from: w.at) + down.dropFirst())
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
    /// On strike nobody stands in a stone, though many lie about and the stretcher pushes some of them aside.
    private func stoneRoom(_ w: Worker) -> (away: Vec3, isNear: Bool)? {
        let need: Float = w.stepsAside ? 0.60 : 0.48
        var away = Vec3.zero, isNear = false
        for b in stones.bodies where b.role != .shard && b !== w.load && b.position.y - ground < 0.6 {
            let d = Vec3(w.at.x - b.position.x, 0, w.at.z - b.position.z), l = length(d)
            guard l < need else { continue }
            away += (l > 0.05 ? d / l : Vec3(0, 0, 1)) * (need - l + 0.01)
            if l < 0.36 { isNear = true }
        }
        return length(away) > 0.001 ? (unit(away), isNear) : nil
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
    /// Whether they are picking a block up or laying it down in this moment. Nothing interrupts that, or it would hang in the air.
    private func isBusyWithBlock(_ w: Worker) -> Bool { w.load?.isHeld == true && (w.task == .lift || w.task == .lay) }
    private func take(_ w: Worker, _ b: Body) {
        stones.wakeNear(b)
        b.isHeld = true
        w.grabbedAt = b.position
        w.grabbedTurn = b.turn
        w.grip = Self.grip(Turn(axis: Vec3(0, 1, 0), angle: -w.facing) * b.turn, isFaced: b.role != .block)
        events.append(.lifted(b))
    }
    /// Whoever faints lets go of the block, and it drops on the side to which they do not fall.
    private func faint(_ w: Worker, dropsAt: Vec3) {
        if let b = w.load, b.isHeld {
            b.isHeld = false
            b.wake()
            dropped = b
            // as fast as it takes to fall for a quarter of a second and then slide as far as that
            let way = Vec3(dropsAt.x - b.position.x, 0, dropsAt.z - b.position.z), l = length(way)
            b.velocity = unit(way) * (11.8 * ((0.0625 + l / 5.9).squareRoot() - 0.25))
        }
        (w.load, w.task, w.setDown) = (nil, .rest, 0)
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
    /// The one that is nearest to how it lies. A stone with a face is held upright with the face towards whoever carries it, because
    /// it is set from the outside and has to look out of the wonder.
    private static func grip(_ t: Turn, isFaced: Bool = false) -> Turn {
        func likeness(_ s: Turn) -> Float { abs(dot(s.v, t.v) + s.w * t.w) }
        let choice = isFaced ? square.filter { $0.apply(Vec3(0, 0, 1)).z < -0.9 && $0.apply(Vec3(0, 1, 0)).y > 0.9 } : square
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
        if w.isTreading { w.isTreading = false; halt(w); go(w, .home, [w.home]) }
        func next() -> Bool {
            guard !isGathered, let i = site.nextToDress(mason: w.mason ?? 0) else { return false }
            w.slot = i
            return true
        }
        switch w.task {
        case .rest:
            w.pause -= dt
            if w.pause < 0, next(), let s = w.slot {
                let file = Self.upFiles.1, up: [Vec3] = site.isRampUp ? [site.onTheWay(0, file), site.onTheWay(1, file)] : []
                go(w, .toStone, up + site.masonWay(s))
            }
        case .toStone:
            if isGathered {  // the work is done: back down from wherever this is
                let isUp = w.at.y > site.head.y - 0.15, before = isUp ? w.slot.map { [site.masonWay($0)[0]] } ?? [] : []
                w.slot = nil
                return go(w, .home, before + descent(w, fromHead: isUp))
            }
            if walk(w, 1.28, dt) {
                w.task = .dress
                w.clock = 0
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
                go(w, .home, [before] + descent(w, fromHead: true))
            }
        case .home:
            if walk(w, isGathered ? 2.8 : 1.2, dt) { w.task = .rest; w.pause = 0.5; w.facing = w.homeTurn }
        default: w.task = .rest
        }
    }
    /// A mason's way home, down the ramp if there is one; `fromHead` when they are still up on a course.
    private func descent(_ w: Worker, fromHead: Bool) -> [Vec3] {
        guard site.isRampUp else { return [w.home] }
        let file = Self.downFile
        return (fromHead ? [site.onTheWay(1, file)] : []) + [site.onTheWay(0, file)] + site.wayAround(from: site.foot, to: w.home) + [w.home]
    }

    // MARK: Acting

    private func holdsSign(_ w: Worker) -> Bool { w.index % 2 == 0 && !w.isForeman }

    /// Decides what the body is doing, then eases into it from whatever it did last.
    private func choosePose(_ w: Worker, _ dt: Float, _ mood: Mood) {
        let own = time + w.own * 40
        var p: Pose, doing: Act, fade: Float = 0.30
        let resting = w.task == .rest

        if w.setDown > 0, w.setDown < 1 {
            (p, doing, fade) = (reaching(w), .set, 0.15)
        } else if let part = rescue?.act(w, dt) {
            (p, doing, fade) = part
        } else if mood == .strike, !w.isMoving, !isBusyWithBlock(w) {
            let a = Acting.protest(time, w.own, sign: holdsSign(w))
            (p, doing, fade) = (a.pose, .strike, 0.35)
            if w.isForeman { p = Acting.wait(.hips, own, w.own); Acting.reign(&p, .raised, beat: a.beat) }
            w.beat = a.beat
        } else if w.isMoving {
            let load: Float = w.load?.isHeld == true && w.setDown == 0 ? 1 : 0, speed = w.speed / w.scale
            p = stride(w, speed, load, dt)
            if abs(w.slope) > 0.02 { Acting.climb(&p, w.slope) }
            if w.isForeman { Acting.reign(&p, walks: true) }
            doing = load > 0 ? .haul : .walk
        } else {
            switch w.task {
            case .lift:
                (p, doing) = (reaching(w), .lift)
            case .lay where w.clock > 0:
                (p, doing) = (reaching(w), .lay)
            case .haul, .lay:  // waiting on the ramp or turning to the place, block in hand
                p = Pose()
                p.chest.x = -0.13
                doing = .hold
            case .dress:
                let a = Acting.chisel(time + w.own, clamp(1 - (w.clock - w.dressing + 0.1) * 3))
                (p, doing, fade) = (a.pose, .dress, 0.5)
                w.mallet = a.mallet
                if a.hit, !w.hits, let s = w.slot { events.append(.tapped(site.chiselPoint(s))) }
                w.hits = a.hit
            case .fetch, .back, .home, .toStone:  // about to go, or letting somebody pass
                p = Pose()
                if w.isForeman { Acting.reign(&p) }
                doing = .stand
            default:
                if resting, mood == .cheer {
                    (p, doing) = (Acting.cheer(time, w.own), .cheer)
                    if w.isForeman { p = Acting.wait(.hips, own, w.own); Acting.reign(&p, .raised) }
                } else if w.isForeman, isBusy {
                    (p, doing, fade) = (Acting.order(own), .order, 0.5)
                    Acting.reign(&p, .points, beat: sin(own * 4.2))
                } else {
                    p = idle(w, dt, own)
                    doing = .idle(w.way)
                    // down to the ground and up again takes longer than a hand to the hip
                    let isLow = w.way == .sit || w.way == .squat || w.doing == .idle(.sit) || w.doing == .idle(.squat)
                    fade = isLow ? 1.2 : 0.75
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
        w.fade = w.isFresh ? 1 : min(1, w.fade + dt / w.fadeTime)
        w.isFresh = false
        w.shown = w.fade >= 1 ? p : Pose.stepping(w.from, p, w.fade)
        w.pose = p
        w.wasMoving = w.isMoving

        // which way to look when standing still
        let isInRescue = w.index >= workers.count || w === rescue?.patient
        if !w.isMoving, resting, !isInRescue { w.facing = stance(w, mood) }
        if mood == .strike, !isInRescue, !w.isMoving, !isBusyWithBlock(w), w.setDown == 0 || w.setDown >= 1 {
            let f = clamp(-w.at.x * 0.05, -0.45, 0.45)
            turn(w, to: f, dt)
        } else {
            turn(w, to: w.facing, dt)
        }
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
    /// Turns the body as fast as a person can: the faster they walk the wider the bend, and whoever stands takes small steps
    /// while turning.
    private func turn(_ w: Worker, to goal: Float, _ dt: Float) {
        let most: Float = w.isMoving ? min(3.4, 3.4 / max(0.5, length(w.velocity))) : 2.4
        let want = clamp(wrapped(goal - w.turn) * (w.isMoving ? 7 : 5), -most, most)
        w.spin += clamp(want - w.spin, -18 * dt, 18 * dt)
        w.turn = wrapped(w.turn + w.spin * dt)
        let isTurning = !w.isMoving && dt > 0 && abs(w.spin) > 0.4 && w.setDown == 0 && w.task != .lift && w.task != .lay
        w.shuffle = clamp(w.shuffle + (isTurning ? dt : -dt) / 0.2)
        guard w.shuffle > 0, !w.isMoving else { return }
        // about fifty degrees with each step
        w.phase += dt * (0.75 + 0.3 * abs(w.spin))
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
        if w.isForeman { Acting.reign(&p, w.way == .talk ? .free : .hangs) }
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
        if w.isForeman, isBusy, mood != .strike { return 0.8 }  // the way is on his left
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
        var root = Self.root(w)
        root.at.y += 0.125 * w.girth * w.scale * sin(tilt)
        root.tilt = tilt
        carry(w)
        let hands = bones.withUnsafeMutableBufferPointer {
            Skeleton.solve(w.shown, root, girth: w.girth, into: $0.baseAddress! + w.index * Skeleton.boneCount)
        }

        func turned(_ pitch: Float, _ roll: Float = 0) -> Turn {
            Turn(axis: Vec3(0, 1, 0), angle: w.turn) * Turn(axis: Vec3(1, 0, 0), angle: pitch) * Turn(axis: Vec3(0, 0, 1), angle: roll)
        }
        func off(_ p: Vec3) -> Vec3 { root.turned(p) * w.scale }
        let strike = mood == .strike
        if w.index >= workers.count || w === rescue?.patient { return }
        if strike, holdsSign(w), w.fade > 0.6, !w.isMoving, !isBusyWithBlock(w), w.setDown == 0 || w.setDown >= 1 {
            props.append(Prop(tool: .sign, at: hands.right + off(Vec3(0, 0.05, 0.04)), turn: turned(0.05, 0.16 * w.beat)))
        }
        if w.mason != nil, !w.isTreading {
            let on = w.task == .dress
            props.append(Prop(tool: .chisel, at: hands.left + off(on ? Vec3(0, -0.05, 0.03) : Vec3(0, -0.06, 0)), turn: turned(on ? 0.30 : 2.6)))
            props.append(Prop(tool: .mallet, at: hands.right + off(on ? Vec3(0, 0.02, 0.06) : Vec3(0, -0.06, 0)), turn: turned(on ? w.mallet : 2.6)))
        }
    }

    private static func root(_ w: Worker) -> Skeleton.Root { Skeleton.Root(at: w.at + Vec3(0, 0.012, 0), yaw: w.turn, scale: w.scale) }

    /// Where the block is that somebody holds, reaches for or has just let go of, how far their hands are on it, and how they see
    /// it themselves. `p` is what the body does meanwhile. Nothing else moves a block that is in somebody's hands, and hands and
    /// back go by this, so that they are always where the block is.
    private func holding(_ w: Worker, _ p: Pose) -> (at: Vec3, turn: Turn, hands: Float, block: Acting.Block)? {
        let root = Self.root(w), up = Vec3(0, 1, 0), square = Turn(axis: up, angle: w.turn) * w.grip
        var at = w.grabbedAt, turn = w.grabbedTurn, hands: Float = 1, turned: Float = 1
        if let b = w.load {
            // against the belly, going with the hips
            var home = Acting.carried(Acting.Block.size(b.half, w.grip) / w.scale)
            home.x += p.hip.x * 0.8
            if w.task == .haul { home.y += Acting.rise(w.slope) + (w.setDown == 0 ? Acting.give(p) : 0) }
            let carried = root.point(home)
            switch w.task {
            case .lift where b.isHeld:
                let u = clamp((w.clock - 0.5) / 0.5)
                at = mix(at, carried, smooth(u))
                turned = smooth(0.15, 0.85, u)
                turn = turn.towards(square, turned)
            case .lift:
                (at, turn, hands, turned) = (b.position, b.turn, clamp((w.clock - 0.02) / 0.45), 0)
            case .lay:
                let u = smooth(clamp((w.clock - 0.16) / 0.40)), s = w.seat
                at = Vec3(mix(carried.x, s.x, u), mix(carried.y, s.y, u * u), mix(carried.z, s.z, u))
                // the shortest way round to lie square with the wonder
                let quarter = Float.pi / 2, off = wrapped(site.turn - w.turn)
                turn = Turn(axis: up, angle: (off - (off / quarter).rounded() * quarter) * u) * square
            case .haul where w.setDown == 0:
                (at, turn) = (carried, square)
            case .haul:  // put down for a strike: the hands let go once it lies there
                let u = smooth(clamp(w.setDown / 0.75))
                at = mix(carried, at, u)
                turn = square.towards(turn, u)
                hands = clamp((1 - w.setDown) / 0.25)
            default: return nil
            }
        } else if w.task == .lay {
            hands = clamp((0.96 - w.clock) / 0.38)
        } else {
            return nil
        }
        let back = Turn(axis: up, angle: -w.turn)
        return (at, turn, hands, Acting.Block(at: back.apply(at - root.at) / w.scale, half: w.held / w.scale, turn: back * turn, way: w.grip, lay: w.lying, turned: turned))
    }
    /// Bent down to a block, or on the way there or back.
    private func reaching(_ w: Worker) -> Pose {
        guard let h = holding(w, Pose()) else { return Pose() }
        w.closed = Acting.closed(h.hands)
        // how far off it lies on the ground, and the step up to it
        let there = Turn(axis: Vec3(0, 1, 0), angle: -w.turn).apply((w.task == .lay ? w.seat : w.grabbedAt) - w.at).z / w.scale
        let near = Acting.carried(Acting.Block.size(h.block.half, w.task == .lift ? w.lying : w.grip)).z, step = w.task == .lift ? clamp(w.clock / 0.40) : w.task == .lay ? clamp(w.clock / 0.45) : 1
        return Acting.stoop(to: h.block, h.hands, lunge: w.setDown > 0 ? 0 : clamp(there - near, 0, 0.45), step: step)
    }
    /// Moves the block, and lays the hands exactly where it has got to.
    private func carry(_ w: Worker) {
        guard let b = w.load, b.isHeld, w.setDown < 1, let h = holding(w, w.shown) else { return }
        (b.position, b.turn, b.lastPosition, b.lastTurn) = (h.at, h.turn, h.at, h.turn)
        if h.hands >= 1 { Acting.hold(&w.shown, h.block) }
    }
    /// Where a block goes that is put down right here.
    private func beforeTheFeet(_ w: Worker, _ b: Body) -> (Vec3, Turn, Turn) {
        let half = Acting.Block.size(b.half, w.grip), ahead = Acting.carried(half / w.scale).z * w.scale, tip = atan(w.slope)
        let at = w.at + Vec3(sin(w.turn) * ahead, w.slope * ahead + half.y, cos(w.turn) * ahead)
        return (at, Turn(axis: Vec3(0, 1, 0), angle: w.turn) * Turn(axis: Vec3(1, 0, 0), angle: -tip) * w.grip, w.grip)
    }
    // MARK: How they feel

    /// What the pose in `w.doing` means for the face, the breath and the hands.
    private func doing(_ w: Worker, _ mood: Mood) -> Doing {
        let isClimbing = w.slope > 0.02 || w.at.y > ground + 0.1
        var d = Doing(isNear: w.at.z > -8 || isWatchedClosely, ground: w.at.y)
        switch w.doing {
        case .haul: (d.effort, d.load) = (isClimbing ? 0.75 : 0.66, 1)
        case .hold: (d.effort, d.load) = (0.62, 1)
        case .lift, .lay:
            // the bearers have no clock for it, and share the weight of the one they lift
            let u = w.task == .lay ? 1 - w.clock : w.clock, isBearer = w.index >= workers.count
            d.hold = isBearer ? 0.5 : w.closed
            d.load = isBearer ? 0.6 : smooth(0.44, 0.56, u)
            d.effort = mix(0.45, 0.95, d.load)
            if d.load > 0.5 { d.mood = .teeth }
            d.sight = w.load?.position ?? (w.task == .lay ? site.seat(w.slot) : rescue?.stretcher)
        case .set where w.index < workers.count: (d.effort, d.load, d.hold) = (0.6, 1 - w.setDown, w.closed)
        case .bear, .set, .raise:
            (d.effort, d.load, d.grip) = (w.run > 0.5 ? 0.5 : 0.65, 0.5, .one)
            d.sight = rescue?.stretcher
        case .dress:
            (d.effort, d.load, d.mood) = (0.42, 0.2, .concentrating)
            d.sight = w.slot.map { site.chiselPoint($0) }
        case .walk: d.effort = w.isTreading ? 0.55 : w.run > 0.5 ? 0.5 : 0.28
        case .strike, .cheer: d.effort = w.isForeman ? 0.1 : 0.32
        case .sway, .lie, .carried:
            (d.effort, d.mood) = (0.12, .exhausted)
            d.isUnconscious = (rescue?.tilt ?? 0) > 0.3
            return d
        default: rest(w, &d)
        }
        if w.doing == .haul || w.doing == .hold { d.hold = 1 }
        if w.isForeman || w.mason != nil && !w.isTreading { d.grip = .one }

        guard w.index < workers.count else { return d }
        if mood == .strike {
            d.mood = .stern
            if w.doing == .strike {
                if holdsSign(w) { d.grip = .one } else { d.grip.y = 1 }
                if !w.isForeman { d.voice = max(0, w.beat) }
                d.sight = rescue?.lying?.head ?? Self.player
            }
        } else if mood == .cheer {
            d.mood = w.isForeman ? .content : .joy
            if w.doing == .cheer, !w.isForeman { d.voice = 0.6 * max(0, sin(time * 2.6 + w.own * 6)) }
        } else if w.isForeman, w.doing == .order {
            d.mood = .pride
            d.voice = 0.4 * smooth(0.2, 0.6, sin(time * 0.7))
        }
        return d
    }
    /// Whoever waits looks about, talks, and sees what happens on the board.
    private func rest(_ w: Worker, _ d: inout Doing) {
        guard w.task == .rest else { return }
        if alert > 0, w.mason == nil {
            d.sight = Self.board
            // the pharaoh has seen it all before
            d.mood = alert > 0.7 && !w.isForeman ? .surprise : .content
            return
        }
        guard w.doing != .order else { return }
        switch w.way {
        case .talk:
            let near = workers.lazy.filter { $0 !== w && $0.task == .rest && length($0.at - w.at) < 3 }.min { length($0.at - w.at) < length($1.at - w.at) }
            d.sight = near.map { $0.at + Vec3(0, 1.6 * $0.scale, 0) }
            // while the hand moves
            if sin((time + w.own * 40) * 0.55 + w.own * 6) > 0 { d.voice = 0.45 }
        case .hips, .arms: d.sight = Self.player
        case .shade, .brow, .squat, .sit, .stretch: d.sight = Self.board
        }
    }
    private static let board = Vec3(0, -1, 0.4), player = Vec3(0, -0.5, 31)
}

extension Acting {
    enum Flail { case hangs, points, raised, free }

    /// The arms of the pharaoh: his left fist holds the crook before the chest, the right one the flail. Both go with the shoulders.
    static func reign(_ p: inout Pose, _ flail: Flail = .hangs, beat: Float = 0, walks: Bool = false) {
        let left = Skeleton.shoulder(p, 1), right = Skeleton.shoulder(p, -1)
        p.leftHand = Pose.Hand(at: left + Vec3(-0.224, -0.182, 0.222), elbow: Vec3(1, -0.55, -0.1), fingers: Vec3(-0.882, -0.461, 0.088), palm: Vec3(-0.15, 0, -1))
        switch flail {
        case .hangs:
            // walking, a little of the swing is left
            let swing = walks ? (p.rightHand.at - right - Vec3(-0.12, -0.46, 0.06)) * 0.3 : .zero
            p.rightHand = Pose.Hand(at: right + Vec3(-0.141, -0.437, 0.172) + swing, elbow: Vec3(-0.75, 0.1, -1), fingers: Vec3(-0.042, -0.621, 0.419), palm: Vec3(0.8, 0, 0))
        case .points:
            p.rightHand = Pose.Hand(at: right + Vec3(0.16, 0.03 + 0.03 * beat, 0.45), elbow: Vec3(-0.6, -0.9, -0.1), fingers: Vec3(0.33, 0.08, 0.92), palm: Vec3(0.9, 0, -0.2))
        case .raised:
            p.rightHand = Pose.Hand(at: right + Vec3(-0.13, 0.30 + 0.05 * beat, 0.20), elbow: Vec3(-1, -0.5, -0.1), fingers: Vec3(0, 0.80, 0.45), palm: Vec3(0.75, 0, -0.3))
        case .free: break
        }
    }
}
