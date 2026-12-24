import Foundation

/// The building site of a wonder, as far as the crew has to know it: the way there, where a block is set down, and when all
/// is done. What goes on beyond that is the business of the pyramid's `Worksite` and of the `Craneyard` of the other six.
///
/// Local space: x to the right, z towards the board, y up from the ground, turned by `turn` about its centre.
public class Site {
    public internal(set) var centre = Vec3(12, -5.55, -19)
    public internal(set) var turn: Float = 0.25
    /// The last stretch of the way there, in the world.
    public internal(set) var foot = Vec3(10.6, -5.55, -6.6)
    public internal(set) var head = Vec3.zero

    /// Which of the seven levels of this wonder is being built.
    public internal(set) var layer = 0
    /// How many blocks the crew brings in this level, and how many of them have found their place.
    public internal(set) var loads = 0
    public internal(set) var loadsLaid = 0
    /// 0 bare stone, 1 in all its colours: the last thing that happens to a wonder.
    public internal(set) var casing: Float = 0
    var casingGoal: Float = 0

    public var isTopLayer: Bool { layer == Wonder.levels - 1 }
    /// How much of this level's work is done.
    public var progress: Float { 0 }
    public var isBuilt: Bool { true }
    /// Something is still on its way to its place, though nobody carries it.
    public var isBusy: Bool { false }
    /// The golden stone that goes on top once everything else is up.
    public var needsCapstone: Bool { false }
    /// Half its width, and how far it comes towards the board.
    public var extent: (half: Float, front: Float) { (4.68, 4.68) }
    /// How high the wonder is once it is finished.
    public var tall: Float { 7 }

    public func begin(layer: Int, loads: Int?) {}
    /// The whole wonder as it stands when everything is done.
    public func complete() {}
    /// Whatever was only needed for the work goes, and the wonder gets its colours.
    public func finish() { casingGoal = 1 }
    /// `isWorking` is false during a strike.
    public func update(_ dt: Float, isWorking: Bool) {}

    // MARK: Where things are

    public func place(centre c: Vec3, turn t: Float, foot f: Vec3) {
        centre = c
        turn = t
        foot = f
    }
    public func world(_ p: Vec3) -> Vec3 {
        let c = cos(turn), s = sin(turn)
        return centre + Vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s)
    }
    func local(_ p: Vec3) -> Vec3 {
        let d = p - centre, c = cos(turn), s = sin(turn)
        return Vec3(d.x * c - d.z * s, d.y, d.x * s + d.z * c)
    }
    /// A point on the last stretch: `along` runs from 0 at its foot to 1 at its head, `aside` is metres to the right for someone going there.
    func onTheWay(_ along: Float, _ aside: Float) -> Vec3 {
        let d = head - foot, l = max(wayLength, 0.01)
        return Vec3(foot.x + d.x * along - d.z / l * aside, foot.y + d.y * clamp(along), foot.z + d.z * along + d.x / l * aside)
    }
    /// The same the other way round: how far along this place is, and how far to the right.
    func onWay(_ p: Vec3) -> (along: Float, aside: Float) {
        let d = head - foot, q = p - foot, l = max(wayLength, 0.01)
        return ((q.x * d.x + q.z * d.z) / (l * l), (q.z * d.x - q.x * d.z) / l)
    }
    /// Where to go first so as not to cut across the way itself, or nothing when the line is free.
    func wayAround(from a: Vec3, to b: Vec3) -> [Vec3] { [] }
    var wayLength: Float { length(Vec3(head.x - foot.x, 0, head.z - foot.z)) }
    /// A slope or a floor under this place, or nothing when it is on the ground.
    func height(at p: Vec3) -> Float? { nil }
    /// Whether people have to go around the ramp or can walk anywhere.
    var isRampUp: Bool { false }
    /// Where one of `all` people stands when everybody gathers in front of the wonder.
    func gathering(_ i: Int, of all: Int) -> Vec3 { .zero }

    // MARK: Blocks

    /// A place for the next block, or nothing when no more is needed. A keystone gets a place of honour.
    func claim(keystone: Int?) -> Int? { nil }
    /// The way to where someone stands to set a block down, from the head of the way.
    func wayTo(_ slot: Int) -> [Vec3] { [] }
    /// Whether the block can be set down yet.
    func isReady(_ slot: Int) -> Bool { true }
    /// Whether two people on their way may trade places, so that whoever comes first takes the first one.
    func isTradable(_ slot: Int) -> Bool { false }
    /// Where the block will sit: its middle, in the world. No slot means the golden stone.
    func seat(_ slot: Int?) -> Vec3 { centre }
    /// The middle of a block that was set down, above the feet of whoever did it.
    var seatHeight: Float { 0.25 }
    /// The block is out of somebody's hands. Returns whether the site keeps it as it is, for now.
    func lay(_ slot: Int, _ b: Body?) -> Bool { false }
    func setCapstone() {}
    /// The way to the very top.
    var summit: [Vec3] { [] }
    /// Blocks that the site had kept and that are part of the wonder now.
    func takeArrivals() -> [(body: Body, at: Vec3)] { [] }

    // MARK: Masons

    /// Where a mason waits, and which way they look.
    func masonHome(_ m: Int) -> (at: Vec3, turn: Float) { (centre, 0) }
    /// The next stone that wants dressing.
    func nextToDress(mason m: Int) -> Int? { nil }
    /// The way to it: the last point is where the mason squats.
    func masonWay(_ i: Int) -> [Vec3] { [] }
    /// Where the chisel meets the stone.
    func chiselPoint(_ i: Int) -> Vec3 { centre }
    /// Somebody whose work is to walk inside a wheel: where, which way and how fast.
    func treader(_ m: Int) -> (at: Vec3, turn: Float, speed: Float)? { nil }
}
