import Foundation

/// The pyramid. Every stone is a slot that stays empty until a worker lays a block in it.
///
/// The first two courses are the platform it stands on. They and the lower courses above are walls around a core: when the wall
/// of a course is up, sand and rubble fill the middle, and the ramp rises with them. The upper courses are stone all through.
/// The finished pyramid (Tools/wonders/models/giza.py) closes around all of it, so the steps stay just inside its faces.
public final class Worksite: Site {
    public static let courses = 14
    /// How many of them belong to the platform, and how high it is.
    static let platform = 2, platformHeight: Float = 0.846
    /// Stones along the front of a course, the size of one, its height, and how high above the ground it lies.
    static func count(_ course: Int) -> Int { course < platform ? 15 : 15 + platform - course }
    public static func stone(_ course: Int) -> Float { course < platform ? 0.56 : 0.504 }
    public static func height(_ course: Int) -> Float { course < platform ? 0.413 : 0.466 }
    public static func floor(_ course: Int) -> Float { course < platform ? Float(course) * height(0) : platformHeight + Float(course - platform) * height(platform) }
    /// Where the golden stone stands, and the tip of it.
    public static let summitHeight = floor(courses), apex: Float = 8.69
    /// Half the width of the platform when it is finished, and how far it comes forward.
    public static let platformHalf: Float = 4.83, platformFront: Float = 5.65

    /// Which courses each of the seven levels adds. The last one also brings the gold capstone and the white casing.
    public static let layers: [Range<Int>] = (0..<Wonder.levels).map { $0 * 2..<$0 * 2 + 2 }
    /// How many stones thick the wall of a course is. Nothing: stone all through.
    static func wall(_ course: Int) -> Int? { course < 6 ? 1 : course < 8 ? 2 : nil }
    /// Half the width of the core inside a course, 0 when there is none.
    public static func core(_ course: Int) -> Float { wall(course).map { half(course) - Float($0) * stone(course) } ?? 0 }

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
    private var footLocal = Vec3.zero, headLocal = Vec3.zero

    /// How many courses the ramp has reached. Rises smoothly.
    public private(set) var rampLevel: Float = 0
    /// 0 standing, 1 taken away.
    public private(set) var rampSunk: Float = 0
    /// 0 none, then growing to 1.
    public private(set) var capstone: Float = 0
    private var rampGoal: Float = 0

    /// The stones of this level, in the order they are laid.
    public private(set) var plan: Range<Int> = 0..<0
    public private(set) var claimed = 0
    public private(set) var laid = 0
    /// When there are fewer blocks than stones, each one brings its share of the course with it: the block goes in by hand,
    /// and the rest closes up beside it.
    private var loadsClaimed = 0
    private var shares: [Int: [Int]] = [:]
    private var closing: [(slot: Int, wait: Float)] = []
    public var hasCapstone: Bool { capstone > 0 }
    public override var needsCapstone: Bool { isTopLayer && !hasCapstone }
    public override var isBuilt: Bool { laid == total }
    /// Stones just laid, waiting for a mason.
    var fresh: [Int] = []

    /// Half the width of a course.
    public static func half(_ course: Int) -> Float { Float(count(course)) * stone(course) / 2 }
    /// How high the work is once this many courses are up, and half the width of what is up there.
    public static func height(after courses: Float) -> Float {
        let k = min(Int(courses), Self.courses)
        return floor(k) + (k < Self.courses ? (courses - Float(k)) * height(k) : 0)
    }
    private static func edge(after courses: Float) -> Float {
        let k = max(0, courses - 1), a = min(Int(k), Self.courses - 1)
        return half(a) + (half(min(a + 1, Self.courses - 1)) - half(a)) * (k - Float(a))
    }
    public override var extent: (half: Float, front: Float) { (Self.platformHalf, Self.platformFront) }
    public override var tall: Float { Self.apex }

    public init(layer: Int = 0) {
        super.init()
        for k in 0..<Self.courses {
            let n = Self.count(k), h = Self.half(k), wall = Self.wall(k), stone = Self.stone(k)
            func add(rows: Range<Int>, columns: Range<Int>, stands: Float = 0) {
                for r in rows {
                    for c in columns {
                        let at = Vec3(-h + (Float(c) + 0.5) * stone, Self.floor(k) + Self.height(k) / 2, -h + (Float(r) + 0.5) * stone)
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
        begin(layer: layer, loads: nil)
    }

    /// Everything the earlier levels built is standing; this level's courses are empty.
    public override func begin(layer: Int, loads wanted: Int?) {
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
    public override var progress: Float { Float(laid) / Float(max(total, 1)) }

    // MARK: Where things are

    public override func place(centre c: Vec3, turn t: Float, foot f: Vec3) {
        super.place(centre: c, turn: t, foot: f)
        footLocal = local(Vec3(f.x, c.y, f.z))
        settle()
    }
    private func settle() {
        let half = Self.edge(after: rampLevel)
        let z = rampLevel < 0.01 ? Self.half(0) + 0.3 : half
        headLocal = Vec3(0.6 * clamp(half / 4), Self.height(after: rampLevel), z)
        head = world(headLocal)
    }
    /// The slope a worker walks on, or nothing when the first course is still being laid on bare ground.
    override var isRampUp: Bool { rampLevel > 0.1 && rampSunk < 1 }

    /// Where the middle of the ramp is, in the site's own space, this far in front of the wonder's middle.
    private func rampMiddle(_ z: Float) -> Float {
        let h = headLocal, f = footLocal
        return f.z - h.z < 0.01 ? h.x : h.x + (f.x - h.x) * clamp((z - h.z) / (f.z - h.z))
    }
    /// In a loose line, on both sides of the ramp.
    override func gathering(_ i: Int, of all: Int) -> Vec3 {
        let z = Self.platformFront + 0.85 + Float(i % 3) * 0.40, left: Float = -7.0, right: Float = 8.4, gap: Float = isRampUp ? 3.6 : 0, middle = rampMiddle(z)
        var x = left + (right - left - gap) * Float(i) / Float(max(all - 1, 1))
        if gap > 0, x > middle - gap / 2 { x += gap }
        return world(Vec3(x, 0, z))
    }
    override func height(at p: Vec3) -> Float? {
        if let y = rampHeight(at: p) { return y }
        return fillHeight(at: p).map { max($0, p.y) }
    }
    /// How high the ramp is under this place, or nothing when the place is not on it.
    private func rampHeight(at p: Vec3) -> Float? {
        let d = head - foot, q = p - foot, l = wayLength
        guard isRampUp, l > 0.1 else { return nil }
        let along = (q.x * d.x + q.z * d.z) / (l * l), aside = abs(q.x * d.z - q.z * d.x) / l
        guard along > 0, along < 1, aside < 1 else { return nil }
        let y = d.y * along + 0.04 * clamp(along * 12) - rampSunk * (d.y + 0.6)  // the sleepers stand out a little
        return y > 0 ? foot.y + y : nil
    }
    override func wayAround(from a: Vec3, to b: Vec3) -> [Vec3] {
        guard isRampUp, wayLength > 0.1 else { return [] }
        let d = head - foot
        func side(_ p: Vec3) -> Float { ((p.z - foot.z) * d.x - (p.x - foot.x) * d.z) / wayLength }
        let from = side(a), to = side(b)
        return from * to > 0 && abs(from) > 1.1 ? [] : [onTheWay(-0.04, to < 0 ? -1.5 : 1.5)]
    }

    /// How far the sand has risen inside a course.
    public func fill(_ course: Int) -> Float { clamp(rampLevel - Float(course)) }
    /// The sand inside the walls under this place, or nothing when the place is elsewhere.
    private func fillHeight(at p: Vec3) -> Float? {
        let course = min(Int(rampLevel), Self.courses - 1), d = p - centre, c = cos(turn), s = sin(turn), core = Self.core(course) + 0.05
        guard core > 0.1, abs(d.x * c - d.z * s) < core, abs(d.x * s + d.z * c) < core else { return nil }
        return centre.y + Self.floor(course) + fill(course) * Self.height(course)
    }

    /// Where someone stands to lay a stone, and the points on the way there from the head of the ramp.
    override func wayTo(_ i: Int) -> [Vec3] {
        let s = slots[i], floor = Self.floor(s.course), h = Self.half(s.course), door: Float = 0.6
        // the front is laid from outside, and everything else by way of the gap that is still open in front
        if s.isFront { return [world(Vec3(s.at.x, floor, h + 0.24))] }
        let stand = s.stands == 0 ? Vec3(s.at.x, floor, s.at.z + 0.62) : Vec3(s.at.x + s.stands * 0.62, floor, s.at.z)
        let across = Vec3(s.stands == 0 ? s.at.x : stand.x + s.stands * 0.35, floor, min(s.at.z + 1.15, h + 0.2))
        let turn = abs(across.x - door) > 0.8 && across.z < h - 0.9 ? [world(Vec3(door, floor, across.z))] : []
        return turn + [world(across), world(stand)]
    }
    /// When the sand has come up behind a stone that was laid, a mason squats there to dress it.
    override func masonWay(_ i: Int) -> [Vec3] {
        let s = slots[i], top = Self.floor(s.course) + Self.height(s.course)
        return [world(Vec3(s.at.x * 0.8, top, s.at.z - 1.0)), world(Vec3(s.at.x + 0.12, top, s.at.z - Self.stone(s.course) / 2 - 0.24))]
    }
    override func chiselPoint(_ i: Int) -> Vec3 {
        let c = slots[i].at
        return world(Vec3(c.x, c.y + Self.height(slots[i].course) / 2 + 0.04, c.z - 0.1))
    }
    override func masonHome(_ m: Int) -> (at: Vec3, turn: Float) {
        let spots: [(Float, Float, Float)] = [(-6.0, -12.0, 0.3), (-6.9, -12.9, 0.9), (3.4, -12.4, -0.5), (-7.6, -11.6, 0.6)], s = spots[m % spots.count]
        return (Vec3(centre.x + s.0, centre.y, s.1), s.2)
    }
    /// Starting at the newest; each mason leaves a few of them to the others.
    override func nextToDress(mason m: Int) -> Int? {
        let n = m * 3
        let ready = fresh.indices.filter { fill(slots[fresh[$0]].course) >= 1 }
        guard !ready.isEmpty else { return nil }
        return fresh.remove(at: ready[max(0, ready.count - 1 - n)])
    }
    override var summit: [Vec3] { [world(Vec3(0.1, Self.summitHeight, 0.50))] }

    // MARK: Building

    override func isReady(_ i: Int) -> Bool {
        let c = slots[i].course
        return rampLevel > Float(c) - 0.06 && !plan.contains { slots[$0].course < c && !slots[$0].isLaid }
    }
    override func isTradable(_ i: Int) -> Bool { slots[i].keystone == nil }
    override func seat(_ i: Int?) -> Vec3 { world(i.map { slots[$0].at } ?? Vec3(0, Self.summitHeight + 0.2, 0)) }

    /// The next empty slot. A keystone is set into the front row.
    override func claim(keystone: Int?) -> Int? {
        if let keystone {
            let course = plan.first { !slots[$0].isLaid }.map { slots[$0].course } ?? slots[plan.lowerBound].course, n = Self.count(course)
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
    @discardableResult override func lay(_ i: Int, _ b: Body? = nil) -> Bool {
        guard !slots[i].isLaid else { return false }
        settleIn(i)
        loadsLaid += 1
        if slots[i].row > 0, slots[i].keystone == nil { fresh.append(i) }
        if fresh.count > 24 { fresh.removeFirst(fresh.count - 24) }
        let rest = (shares.removeValue(forKey: i) ?? []).sorted { abs($0 - i) < abs($1 - i) }
        closing += rest.enumerated().map { (slot: $1, wait: 0.18 + 0.09 * Float($0)) }
        return false
    }
    private func settleIn(_ i: Int) {
        slots[i].isLaid = true
        slots[i].age = 0
        laid += 1
        // sand and ramp follow, once a whole course is done
        let next = plan.first { !slots[$0].isLaid }
        rampGoal = max(rampGoal, Float(next.map { slots[$0].course } ?? Self.layers[layer].upperBound))
    }
    override func setCapstone() { if capstone == 0 { capstone = 0.001 } }

    public override func complete() {
        begin(layer: Self.layers.count - 1, loads: nil)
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

    /// Once it is finished the ramp goes, white casing slides down over the steps, and the gate with its statues rises before it.
    public override func update(_ dt: Float, isWorking: Bool) {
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
