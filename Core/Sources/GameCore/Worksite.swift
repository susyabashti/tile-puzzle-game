import Foundation

/// The wonder itself. Every stone is a slot that stays empty until a worker lays a block in it.
///
/// The lower courses are walls around a core: when the wall of a course is up, sand and rubble fill the middle, and the
/// ramp rises with them. The upper courses are stone all through.
///
/// Local space: x to the right, z towards the board, y up from the ground, turned by `turn` about its centre.
public final class Worksite {
    /// Stones along the base, the size of a stone, and the height of a course.
    public static let base = 13, stone: Float = 0.72, courseHeight: Float = 0.5, courses = 12
    /// The height at which the slopes meet.
    public static let apex: Float = 14 * courseHeight

    /// Which courses each of the seven levels adds. The last one also brings the gold capstone and the white casing.
    public static let layers: [Range<Int>] = [0..<2, 2..<4, 4..<6, 6..<7, 7..<8, 8..<9, 9..<12]
    /// How many stones thick the wall of a course is. Nothing: stone all through.
    static func wall(_ course: Int) -> Int? { course < 4 ? 1 : course < 6 ? 2 : nil }
    /// Half the width of the core inside a course, 0 when there is none.
    public static func core(_ course: Int) -> Float { wall(course).map { half(course) - Float($0) * stone } ?? 0 }

    public struct Slot: Sendable {
        public let course: Int
        public let row: Int
        public let column: Int
        /// The middle of the stone.
        public let at: Vec3
        /// The front of the pyramid: the last row of its course.
        public let isFront: Bool
        /// Where whoever lays it stands: 0 in front of it, or inside the wall, to its right (1) or its left (-1).
        let stands: Float
        public internal(set) var isClaimed = false
        public internal(set) var isLaid = false
        /// Seconds since it was laid.
        public internal(set) var age: Float = 100
        /// The keystone set into its face, if any.
        public internal(set) var keystone: Int?
    }
    public private(set) var slots: [Slot] = []
    public private(set) var centre = Vec3(12, -5.55, -19)
    public private(set) var turn: Float = 0.25
    /// The foot of the earth ramp and its head, in the world.
    public private(set) var foot = Vec3(10.6, -5.55, -6.6)
    public private(set) var head = Vec3.zero
    private var footLocal = Vec3.zero, headLocal = Vec3.zero

    /// How many courses the ramp has reached. Rises smoothly.
    public private(set) var rampLevel: Float = 0
    /// 0 standing, 1 taken away.
    public private(set) var rampSunk: Float = 0
    /// 0 none, then growing to 1.
    public private(set) var capstone: Float = 0
    /// How far down the white casing has come.
    public private(set) var casing: Float = 0
    private var casingGoal: Float = 0
    private var rampGoal: Float = 0

    public private(set) var layer = 0
    /// The stones of this level, in the order they are laid.
    public private(set) var plan: Range<Int> = 0..<0
    public private(set) var claimed = 0
    public private(set) var laid = 0
    /// How many blocks the crew carries up in this level. When there are fewer than stones, each one brings its share of the
    /// course with it: the block goes in by hand, and the rest closes up beside it.
    public private(set) var loads = 0
    public private(set) var loadsLaid = 0
    private var loadsClaimed = 0
    private var shares: [Int: [Int]] = [:]
    private var closing: [(slot: Int, wait: Float)] = []
    public var hasCapstone: Bool { capstone > 0 }
    /// The last level of a wonder also brings the capstone.
    public var isTopLayer: Bool { layer == Self.layers.count - 1 }
    /// Stones just laid, waiting for a mason.
    var fresh: [Int] = []

    /// Half the width of a course.
    public static func half(_ course: Int) -> Float { Float(base - course) * stone / 2 }

    public init(layer: Int = 0) {
        for k in 0..<Self.courses {
            let n = Self.base - k, h = Self.half(k), wall = Self.wall(k)
            func add(rows: Range<Int>, columns: Range<Int>, stands: Float = 0) {
                for r in rows {
                    for c in columns {
                        let at = Vec3(-h + (Float(c) + 0.5) * Self.stone, (Float(k) + 0.5) * Self.courseHeight, -h + (Float(r) + 0.5) * Self.stone)
                        slots.append(Slot(course: k, row: r, column: c, at: at, isFront: r == n - 1, stands: stands))
                    }
                }
            }
            if let w = wall {  // the back, one side, the other side, and the front last, where everybody comes in
                add(rows: 0..<w, columns: 0..<n)
                add(rows: w..<n - w, columns: 0..<w, stands: 1)
                add(rows: w..<n - w, columns: n - w..<n, stands: -1)
                add(rows: n - w..<n, columns: 0..<n)
            } else {
                add(rows: 0..<n, columns: 0..<n)
            }
        }
        begin(layer: layer)
    }

    /// Everything the earlier levels built is standing; this level's courses are empty.
    public func begin(layer: Int, loads wanted: Int? = nil) {
        self.layer = min(max(layer, 0), Self.layers.count - 1)
        let courses = Self.layers[self.layer]
        for i in slots.indices {
            slots[i].isLaid = slots[i].course < courses.lowerBound
            slots[i].isClaimed = slots[i].isLaid
            slots[i].age = 100
            slots[i].keystone = nil
        }
        let first = slots.firstIndex { $0.course == courses.lowerBound }!, last = slots.lastIndex { $0.course == courses.upperBound - 1 }!
        plan = first..<last + 1
        claimed = 0
        laid = 0
        loads = min(max(wanted ?? plan.count, 1), plan.count)
        loadsClaimed = 0
        loadsLaid = 0
        shares = [:]
        closing = []
        fresh = []
        capstone = 0
        casing = 0
        casingGoal = 0
        rampSunk = 0
        rampLevel = Float(courses.lowerBound)
        rampGoal = rampLevel
        settle()
    }

    public var total: Int { plan.count }
    /// How much of this level's work is done.
    public var progress: Float { Float(laid) / Float(max(total, 1)) }

    // MARK: Where things are

    public func place(centre c: Vec3, turn t: Float, foot f: Vec3) {
        centre = c
        turn = t
        foot = f
        let d = f - c, co = cos(t), si = sin(t)
        footLocal = Vec3(d.x * co - d.z * si, 0, d.x * si + d.z * co)
        settle()
    }
    public func world(_ p: Vec3) -> Vec3 {
        let c = cos(turn), s = sin(turn)
        return centre + Vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s)
    }
    private func settle() {
        let k = max(0, rampLevel - 1), half = Float(Self.base) * Self.stone / 2 - k * Self.stone / 2
        let z = rampLevel < 0.01 ? Self.half(0) + 0.3 : half
        headLocal = Vec3(0.6 * clamp(half / 4), rampLevel * Self.courseHeight, z)
        head = world(headLocal)
    }
    /// The slope a worker walks on, or nothing when the first course is still being laid on bare ground.
    public var isRampUp: Bool { rampLevel > 0.1 && rampSunk < 1 }

    /// A point on the ramp: `along` runs from 0 at its foot to 1 at its head, `aside` is metres to the right for someone going up.
    func onRamp(_ along: Float, _ aside: Float) -> Vec3 {
        let d = head - foot, l = max(rampLength, 0.01)
        return Vec3(foot.x + d.x * along - d.z / l * aside, foot.y + d.y * clamp(along), foot.z + d.z * along + d.x / l * aside)
    }
    /// Where the middle of the ramp is, in the site's own space, this far in front of the wonder's middle.
    func rampMiddle(_ z: Float) -> Float {
        let h = headLocal, f = footLocal
        return f.z - h.z < 0.01 ? h.x : h.x + (f.x - h.x) * clamp((z - h.z) / (f.z - h.z))
    }
    var rampLength: Float { length(Vec3(head.x - foot.x, 0, head.z - foot.z)) }
    /// How high the ramp is under this place, or nothing when the place is not on it.
    func rampHeight(at p: Vec3) -> Float? {
        let d = head - foot, q = p - foot, l = rampLength
        guard isRampUp, l > 0.1 else { return nil }
        let along = (q.x * d.x + q.z * d.z) / (l * l), aside = abs(q.x * d.z - q.z * d.x) / l
        guard along > 0, along < 1, aside < 1 else { return nil }
        return foot.y + d.y * along + 0.04 * clamp(along * 12)  // the sleepers stand out a little
    }

    /// How far the sand has risen inside a course.
    public func fill(_ course: Int) -> Float { clamp(rampLevel - Float(course)) }
    /// The sand inside the walls under this place, or nothing when the place is elsewhere.
    func fillHeight(at p: Vec3) -> Float? {
        let course = min(Int(rampLevel), Self.courses - 1), d = p - centre, c = cos(turn), s = sin(turn), core = Self.core(course) + 0.05
        guard core > 0.1, abs(d.x * c - d.z * s) < core, abs(d.x * s + d.z * c) < core else { return nil }
        return centre.y + (Float(course) + fill(course)) * Self.courseHeight
    }

    /// Where someone stands to lay a stone, and the points on the way there from the head of the ramp.
    func wayTo(_ i: Int) -> [Vec3] {
        let s = slots[i], floor = Float(s.course) * Self.courseHeight, h = Self.half(s.course), door: Float = 0.6
        // the front is laid from outside, and everything else by way of the gap that is still open in front
        if s.isFront { return [world(Vec3(s.at.x, floor, h + 0.24))] }
        let stand = s.stands == 0 ? Vec3(s.at.x, floor, s.at.z + 0.62) : Vec3(s.at.x + s.stands * 0.62, floor, s.at.z)
        let across = Vec3(s.stands == 0 ? s.at.x : stand.x + s.stands * 0.35, floor, min(s.at.z + 1.15, h + 0.2))
        let turn = abs(across.x - door) > 0.8 && across.z < h - 0.9 ? [world(Vec3(door, floor, across.z))] : []
        return turn + [world(across), world(stand)]
    }
    /// Where a mason squats to dress a stone that was laid, when the sand has come up behind it.
    func masonWay(_ i: Int) -> [Vec3] {
        let s = slots[i], top = Float(s.course + 1) * Self.courseHeight
        return [world(Vec3(s.at.x * 0.8, top, s.at.z - 1.0)), world(Vec3(s.at.x + 0.12, top, s.at.z - Self.stone / 2 - 0.24))]
    }
    /// The next stone for a mason, starting at the newest.
    func nextToDress(skipping n: Int) -> Int? {
        let ready = fresh.indices.filter { fill(slots[fresh[$0]].course) >= 1 }
        guard !ready.isEmpty else { return nil }
        return fresh.remove(at: ready[max(0, ready.count - 1 - n)])
    }
    /// The top of the building, where the capstone goes.
    var summit: [Vec3] { [world(Vec3(0.1, Float(Self.courses) * Self.courseHeight, 0.50))] }

    // MARK: Building

    /// The next empty slot. A keystone gets a place of honour in the front row.
    func claim(keystone: Int? = nil) -> Int? {
        if let keystone {
            let course = plan.first { !slots[$0].isLaid }.map { slots[$0].course } ?? slots[plan.lowerBound].course, n = Self.base - course
            let spots = [n / 3, n - 1 - n / 3, 1, n - 2, n / 2]
            let free = spots.lazy.compactMap { c in self.plan.first { self.slots[$0].course == course && self.slots[$0].isFront && self.slots[$0].column == c && !self.slots[$0].isClaimed } }.first
            if let i = free { return take(i, keystone) }
        }
        guard let first = plan.first(where: { !slots[$0].isClaimed }) else { return nil }
        // the block goes at the end of its share, so that whoever brings it stands clear of the rest
        var last = first, left = share - 1
        while left > 0, last + 1 < plan.upperBound, !slots[last + 1].isClaimed, isNext(last, last + 1) {
            last += 1
            left -= 1
        }
        return take(last, keystone)
    }
    /// Whether two stones of the plan touch, along a row or from one row to the next.
    private func isNext(_ a: Int, _ b: Int) -> Bool {
        let p = slots[a], q = slots[b]
        return p.course == q.course && abs(p.row - q.row) + abs(p.column - q.column) == 1
    }
    /// How many stones the next block stands for.
    private var share: Int {
        let left = plan.count - claimed, blocks = max(loads - loadsClaimed, 1)
        return max(1, (left + blocks - 1) / blocks)
    }
    private func take(_ i: Int, _ keystone: Int?) -> Int {
        var more = share - 1
        let isLast = loadsClaimed + 1 >= loads
        slots[i].isClaimed = true
        slots[i].keystone = keystone
        shares[i] = plan.filter { j in
            guard more > 0, !slots[j].isClaimed, isLast || slots[j].course == slots[i].course else { return false }
            more -= 1
            return true
        }
        for j in shares[i]! { slots[j].isClaimed = true }
        claimed += 1 + shares[i]!.count
        loadsClaimed += 1
        return i
    }
    /// A block arrives, and its share of the course closes up beside it.
    func lay(_ i: Int) {
        guard !slots[i].isLaid else { return }
        settleIn(i)
        loadsLaid += 1
        if slots[i].row > 0, slots[i].keystone == nil { fresh.append(i) }
        if fresh.count > 24 { fresh.removeFirst(fresh.count - 24) }
        let rest = (shares.removeValue(forKey: i) ?? []).sorted { abs($0 - i) < abs($1 - i) }
        closing += rest.enumerated().map { (slot: $1, wait: 0.18 + 0.09 * Float($0)) }
    }
    private func settleIn(_ i: Int) {
        slots[i].isLaid = true
        slots[i].age = 0
        laid += 1
        // sand and ramp follow, once a whole course is done
        let next = plan.first { !slots[$0].isLaid }
        rampGoal = max(rampGoal, Float(next.map { slots[$0].course } ?? Self.layers[layer].upperBound))
    }
    func setCapstone() { if capstone == 0 { capstone = 0.001 } }
    /// The ramp goes, and white casing slides down over the steps.
    public func finish() { casingGoal = 1 }

    /// The whole wonder as it stands when everything is done.
    public func complete() {
        begin(layer: Self.layers.count - 1)
        for i in plan {
            slots[i].isLaid = true
            slots[i].isClaimed = true
        }
        claimed = plan.count
        laid = plan.count
        rampLevel = Float(Self.courses)
        rampGoal = rampLevel
        settle()
        capstone = 1
        casing = 1
        casingGoal = 1
        rampSunk = 1
    }

    public func update(_ dt: Float) {
        for i in plan where slots[i].isLaid && slots[i].age < 100 { slots[i].age += dt }
        for i in closing.indices { closing[i].wait -= dt }
        for c in closing where c.wait <= 0 { settleIn(c.slot) }
        closing.removeAll { $0.wait <= 0 }
        if capstone > 0 { capstone = min(1, capstone + dt / 0.9) }
        if rampLevel < rampGoal { rampLevel = min(rampGoal, rampLevel + dt * 0.6); settle() }
        if casingGoal > casing {
            casing = min(casingGoal, casing + dt / 5.5)
            rampSunk = min(1, rampSunk + dt / 2.6)
        }
    }
}
