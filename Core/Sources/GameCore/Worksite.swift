import Foundation

/// The wonder itself. Every stone is a slot that stays empty until a worker lays a block in it.
///
/// Local space: x to the right, z towards the board, y up from the ground, turned by `turn` about its centre.
public final class Worksite {
    /// Stones along the base, the size of a stone, and the height of a course.
    public static let base = 13, stone: Float = 0.72, courseHeight: Float = 0.5, courses = 12
    /// The height at which the slopes meet.
    public static let apex: Float = 14 * courseHeight

    /// Which courses each of the seven levels adds. The last one also brings the gold capstone and the white casing.
    public static let layers: [Range<Int>] = [0..<1, 1..<2, 2..<3, 3..<4, 4..<6, 6..<9, 9..<12]

    public struct Slot: Sendable {
        public let course: Int
        public let row: Int
        public let column: Int
        /// The middle of the stone.
        public let at: Vec3
        /// The front of the pyramid: the last row of its course.
        public let isFront: Bool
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
    private var footLocal = Vec3.zero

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
    /// The stones of this level, by index.
    public private(set) var plan: Range<Int> = 0..<0
    public private(set) var claimed = 0
    public private(set) var laid = 0
    public var hasCapstone: Bool { capstone > 0 }
    /// The last level of a wonder also brings the capstone.
    public var isTopLayer: Bool { layer == Self.layers.count - 1 }
    /// Stones just laid, waiting for a mason.
    var fresh: [Int] = []

    /// Half the width of a course.
    public static func half(_ course: Int) -> Float { Float(base - course) * stone / 2 }

    public init(layer: Int = 0) {
        for k in 0..<Self.courses {
            let n = Self.base - k, h = Self.half(k)
            for r in 0..<n {
                for c in 0..<n {
                    let at = Vec3(-h + (Float(c) + 0.5) * Self.stone, (Float(k) + 0.5) * Self.courseHeight, -h + (Float(r) + 0.5) * Self.stone)
                    slots.append(Slot(course: k, row: r, column: c, at: at, isFront: r == n - 1))
                }
            }
        }
        begin(layer: layer)
    }

    /// Everything the earlier levels built is standing; this level's courses are empty.
    public func begin(layer: Int) {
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
        head = world(Vec3(0.6 * clamp(half / 4), rampLevel * Self.courseHeight, z))
    }
    /// The slope a worker walks on, or nothing when the first course is still being laid on bare ground.
    public var isRampUp: Bool { rampLevel > 0.1 && rampSunk < 1 }

    /// Where someone stands to lay a stone, and the points on the way there from the head of the ramp.
    func wayTo(_ i: Int) -> [Vec3] {
        let s = slots[i], floor = Float(s.course) * Self.courseHeight, h = Self.half(s.course)
        let beside = Vec3(s.at.x + 0.60, floor, s.at.z)
        // round the right-hand side of whatever is already standing in the front row
        if s.isFront { return [world(Vec3(s.at.x + 0.62, floor, h + 0.17)), world(Vec3(s.at.x + 0.58, floor, s.at.z))] }
        return [world(Vec3(max(s.at.x + 0.62, 0.3), floor, min(s.at.z + 1.4, h + 0.17))), world(beside)]
    }
    /// Where a mason squats to dress a stone that was just laid.
    func masonWay(_ i: Int) -> [Vec3] {
        let s = slots[i], top = Float(s.course + 1) * Self.courseHeight
        return [world(Vec3(s.at.x + 0.1, top - Self.courseHeight, s.at.z + 0.62)), world(Vec3(s.at.x + 0.12, top, s.at.z - Self.stone / 2 - 0.24))]
    }
    /// The top of the building, where the capstone goes.
    var summit: [Vec3] { [world(Vec3(0.1, Float(Self.courses) * Self.courseHeight, 0.50))] }

    // MARK: Building

    /// The next empty slot. A keystone gets a place of honour in the front row.
    func claim(keystone: Int? = nil) -> Int? {
        if let keystone {
            let course = plan.first { !slots[$0].isLaid }.map { slots[$0].course } ?? slots[plan.lowerBound].course, n = Self.base - course
            let spots = [n / 3, n - 1 - n / 3, n / 2, 1, n - 2]
            let free = spots.lazy.compactMap { c in self.plan.first { self.slots[$0].course == course && self.slots[$0].isFront && self.slots[$0].column == c && !self.slots[$0].isClaimed } }.first
            if let i = free {
                slots[i].isClaimed = true
                slots[i].keystone = keystone
                claimed += 1
                return i
            }
        }
        guard let i = plan.first(where: { !slots[$0].isClaimed }) else { return nil }
        slots[i].isClaimed = true
        slots[i].keystone = keystone
        claimed += 1
        return i
    }
    func lay(_ i: Int) {
        guard !slots[i].isLaid else { return }
        slots[i].isLaid = true
        slots[i].age = 0
        laid += 1
        if slots[i].row > 0, slots[i].keystone == nil { fresh.append(i) }
        if fresh.count > 24 { fresh.removeFirst(fresh.count - 24) }
        // the ramp follows, once a whole course is done
        if let next = plan.first(where: { !slots[$0].isLaid }) {
            rampGoal = max(rampGoal, Float(slots[next].course))
        } else if layer == Self.layers.count - 1 {
            rampGoal = Float(Self.courses)
        }
    }
    func setCapstone() { if capstone == 0 { capstone = 0.001 } }
    /// The ramp goes, and white casing slides down over the steps.
    public func finish() { casingGoal = 1 }

    public func update(_ dt: Float) {
        for i in plan where slots[i].isLaid && slots[i].age < 100 { slots[i].age += dt }
        if capstone > 0 { capstone = min(1, capstone + dt / 0.9) }
        if rampLevel < rampGoal { rampLevel = min(rampGoal, rampLevel + dt * 0.6); settle() }
        if casingGoal > casing {
            casing = min(casingGoal, casing + dt / 5.5)
            rampSunk = min(1, rampSunk + dt / 2.6)
        }
    }
}
