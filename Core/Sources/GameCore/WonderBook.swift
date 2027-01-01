import Foundation

/// The wonders and their landscapes, as Tools/wonders packed them: one file holds the land around each and the yard with its crane,
/// the other the finished buildings, piece by piece.
public struct WonderBook: Sendable {
    /// How a kind of stone is cut and worn, and its colour while the wonder is still being built.
    public struct Stuff: Sendable {
        public let scale, bump, dust, roughness, tone, pits: Float
        public let raw: Vec3
    }
    /// A solid that is used again and again. Its points stay in the file until somebody draws it.
    public struct Shape: Sendable {
        public let name: String
        /// Painted shapes carry their colours; the others take the stone and the tint of each piece.
        public let isPainted: Bool
        public let low, high: Vec3
        public let points, corners: Int
        /// Where in the file the places, normals, colours and corners begin.
        public let places, normals, paint, indices: Int
        public var hasWideIndices: Bool { points > 65_535 }
        /// Only for what belongs to a building, which lies in the other file: three ever plainer versions, for Macs, tablets and phones.
        /// Each uses the first points of the list, 16 bytes to a point from `places` on, as the shader reads them.
        public let levels: [Level]
        public var isBuilt: Bool { !levels.isEmpty }
    }
    public struct Level: Sendable {
        public let points, corners, indices: Int
        public var hasWideIndices: Bool { points > 65_536 }
    }
    public static let pointSize = 16
    /// The file with the land, and the one with the buildings.
    public let data, buildings: Data
    public let stuffs: [Stuff]
    public let shapes: [Shape]
    private let plans: [String: WonderPlan]
    private let regions: [String: WonderRegion]

    public subscript(_ w: Wonder) -> WonderPlan? { plans[w.place.lowercased()] }
    /// The land the wonder stands in.
    public func region(_ w: Wonder) -> WonderRegion? { regions[w.place.lowercased()] }

    public init?(land data: Data, buildings: Data) {
        var r = Reader(data: data), b = Reader(data: buildings)
        guard data.count > 16, buildings.count > 16, r.whole() == 0x3344_4E57, b.whole() == 0x3244_4E57 else { return nil }
        let kinds = r.whole(), forms = r.whole()
        stuffs = (0..<kinds).map { _ in Stuff(scale: r.real(), bump: r.real(), dust: r.real(), roughness: r.real(), tone: r.real(), pits: r.real(), raw: r.point()) }
        var shapes: [Shape] = []
        for _ in 0..<forms {
            let name = r.text(), isPainted = r.whole() == 1, n = r.whole(), corners = r.whole(), low = r.point(), high = r.point()
            let places = r.skip(n * 6), normals = r.skip(n * 3), paint = isPainted ? r.skip(n * 5) : 0, indices = r.skip(corners * (n > 65_535 ? 4 : 2))
            shapes.append(Shape(name: name, isPainted: isPainted, low: low, high: high, points: n, corners: corners, places: places, normals: normals, paint: paint, indices: indices, levels: []))
        }
        let own = b.whole(), wonders = b.whole()
        for _ in 0..<own {
            let name = b.text(), low = b.point(), high = b.point(), sizes = (0..<3).map { _ in (b.whole(), b.whole()) }, places = b.skip(sizes[0].0 * Self.pointSize)
            let levels = sizes.map { n, corners in Level(points: n, corners: corners, indices: b.skip(corners * (n > 65_536 ? 4 : 2))) }
            shapes.append(Shape(name: name, isPainted: true, low: low, high: high, points: sizes[0].0, corners: sizes[0].1, places: places, normals: 0, paint: 0, indices: 0, levels: levels))
        }
        var plans: [String: WonderPlan] = [:]
        for _ in 0..<wonders {
            let name = b.text(), top = b.real(), half = b.real(), front = b.real(), count = b.whole(), flames = b.whole()
            let fires = (0..<flames).map { _ in WonderPlan.Fire(stage: b.whole(), at: b.point(), size: b.real()) }
            let pieces = (0..<count).map { _ -> WonderPlan.Piece in
                let head = b.whole(), number = forms + b.whole(), at = b.point(), size = b.point(), turn = b.point(), from = b.real(), to = b.real()
                return WonderPlan.Piece(stage: head & 255, shape: number, at: at, size: size, turn: turn, part: head >> 8 & 1 == 1 ? (from, to) : nil, isLast: head >> 9 & 1 == 1, of: shapes[min(number, shapes.count - 1)])
            }
            plans[name] = WonderPlan(top: top, half: half, front: front, fires: fires, pieces: pieces)
        }
        var regions: [String: WonderRegion] = [:]
        for _ in 0..<r.whole() {
            let name = r.text()
            regions[name] = WonderRegion(&r)
        }
        guard r.isGood, b.isGood else { return nil }
        self.regions = regions
        (self.data, self.buildings) = (data, buildings)
        self.shapes = shapes
        self.plans = plans
    }

    struct Reader {
        let data: Data
        var at = 0
        var isGood = true
        mutating func whole() -> Int {
            guard at + 4 <= data.count else { isGood = false; return 0 }
            defer { at += 4 }
            return Int(data.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: at, as: UInt32.self) })
        }
        mutating func real() -> Float { Float(bitPattern: UInt32(whole())) }
        mutating func point() -> Vec3 { let x = real(), y = real(), z = real(); return Vec3(x, y, z) }
        mutating func text() -> String { let n = whole(), from = skip(n); return from + n <= data.count ? String(decoding: data[data.startIndex + from..<data.startIndex + from + n], as: UTF8.self) : "" }
        /// Everything starts at a multiple of four.
        mutating func skip(_ n: Int) -> Int {
            defer { at = (at + n + 3) & ~3 }
            if at + n > data.count { isGood = false }
            return at
        }
    }
}

/// The land around a wonder: the shape of the ground and what covers it, water, and everything that stands or sails there.
/// The board stands at the middle, x runs to the right, z towards the eye, and 0 is the height of the building site.
public struct WonderRegion: Sendable {
    public struct Piece: Sendable {
        public let shape: Int
        /// Which stone it is made of; nothing when the shape has its own colours.
        public let stuff: Int?
        public let at, size, turn, tint: Vec3
        public let vary: Float
    }
    public struct Ship: Sendable {
        public let shape: Int
        public let at: Vec3
        public let size, turn, speed: Float
        /// It turns around before it gets any farther to the left or to the right.
        public let from, to: Float
    }
    public struct Lamp: Sendable {
        public let at: Vec3
        public let strength: Float
    }
    /// Colours of the ground.
    public let soil, darkGrass, lightGrass, rock, sand: Vec3
    /// The colour of the water, where it lies (left, right, back, front), how high, and how much it breaks on the shore.
    public let water: Vec3
    public let sea: (left: Float, right: Float, back: Float, front: Float)
    public let level, surf: Float
    /// How green the ground behind the board is, and how much the wind has combed its sand.
    public let meadow, ripples: Float
    /// The ground is a net of points between these edges. Heights are shares of the way from `low` to `high`, two bytes each; covers are
    /// grass, rock and fields, one byte each. Both stay in the file, row after row from the front to the back.
    public let left, right, front, back, low, high: Float
    public let across, down: Int
    public let heights, covers: Int
    /// By the board, out on the land, and on the water.
    public let close, away: [Piece]
    public let ships: [Ship]
    public let lamps: [Lamp]

    init(_ r: inout WonderBook.Reader) {
        (soil, darkGrass, lightGrass, rock, sand) = (r.point(), r.point(), r.point(), r.point(), r.point())
        water = r.point()
        sea = (r.real(), r.real(), r.real(), r.real())
        (level, surf, meadow, ripples) = (r.real(), r.real(), r.real(), r.real())
        (left, right, front, back) = (r.real(), r.real(), r.real(), r.real())
        (low, high) = (r.real(), r.real())
        (across, down) = (r.whole(), r.whole())
        let counts = (r.whole(), r.whole(), r.whole(), r.whole()), points = (across + 1) * (down + 1)
        heights = r.skip(points * 2)
        covers = r.skip(points * 3)
        func piece(_ r: inout WonderBook.Reader) -> Piece {
            let head = r.whole(), stuff = head >> 16 & 255, at = r.point(), size = r.point(), turn = r.point(), tint = r.point(), vary = r.real()
            _ = (r.real(), r.real())
            return Piece(shape: head >> 8 & 255, stuff: stuff == 255 ? nil : stuff, at: at, size: size, turn: turn, tint: tint, vary: vary)
        }
        var close: [Piece] = [], away: [Piece] = [], ships: [Ship] = [], lamps: [Lamp] = []
        for _ in 0..<counts.0 where r.isGood { close.append(piece(&r)) }
        for _ in 0..<counts.1 where r.isGood { away.append(piece(&r)) }
        for _ in 0..<counts.2 where r.isGood { ships.append(Ship(shape: r.whole(), at: r.point(), size: r.real(), turn: r.real(), speed: r.real(), from: r.real(), to: r.real())) }
        for _ in 0..<counts.3 where r.isGood { lamps.append(Lamp(at: r.point(), strength: r.real())) }
        (self.close, self.away, self.ships, self.lamps) = (close, away, ships, lamps)
    }
}

extension WonderRegion.Ship {
    /// Where it is after some time, and which way it looks: it sails to and fro between its two ends and turns around slowly.
    public func place(after time: Float) -> (x: Float, turn: Float) {
        let length = to - from, wide: Float = 2.4, isBack = speed < 0
        var way = (isBack ? length + (to - at.x) : at.x - from) + abs(speed) * time
        way -= (way / (2 * length)).rounded(.down) * 2 * length
        // how far it still is from the nearer end, before it (negative) or behind it
        let past = way > length / 2 && way <= 1.5 * length ? way - length : (way <= length / 2 ? way : way - 2 * length)
        let isRight = way > length / 2 && way <= 1.5 * length, off = abs(past) < wide ? (past * past + wide * wide) / (2 * wide) : abs(past)
        let k = min(max((past + wide) / (2 * wide), 0), 1), around = Float.pi * k * k * (3 - 2 * k)
        let tilt = turn - (isBack ? Float.pi : 0)
        return isRight ? (to - off, tilt + around) : (from + off, tilt + Float.pi + around)
    }
}

/// One wonder as a list of pieces, in the order in which they are put up. The pyramid's are only what comes with it: its stones are laid by hand.
public struct WonderPlan: Sendable {
    public struct Piece: Sendable {
        /// The level that brings it.
        public let stage: Int
        public let shape: Int
        public let at, size: Vec3
        /// Around x, y and z: first z, then x, then y.
        public let turn: Vec3
        /// For something that rises in courses: this one goes from one share of its height to another.
        public let part: (from: Float, to: Float)?
        /// The one that completes the wonder.
        public let isLast: Bool
        /// The room it takes up, in the site's own space.
        public let low, high: Vec3

        init(stage: Int, shape: Int, at: Vec3, size: Vec3, turn: Vec3, part: (Float, Float)?, isLast: Bool, of s: WonderBook.Shape) {
            (self.stage, self.shape, self.at, self.size, self.turn, self.part, self.isLast) = (stage, shape, at, size, turn, part, isLast)
            let t = Self.turned(turn)
            var a = Vec3(repeating: .infinity), b = -a
            for i in 0..<8 {
                var y = i & 2 == 0 ? s.low.y : s.high.y
                if let part { y = s.low.y + (s.high.y - s.low.y) * (i & 2 == 0 ? part.0 : part.1) }
                let p = at + t.apply(Vec3(i & 1 == 0 ? s.low.x : s.high.x, y, i & 4 == 0 ? s.low.z : s.high.z) * size)
                a = pointwiseMin(a, p)
                b = pointwiseMax(b, p)
            }
            (low, high) = (a, b)
        }
        public static func turned(_ r: Vec3) -> Turn { Turn(axis: Vec3(0, 1, 0), angle: r.y) * Turn(axis: Vec3(1, 0, 0), angle: r.x) * Turn(axis: Vec3(0, 0, 1), angle: r.z) }
    }
    public struct Fire: Sendable {
        public let stage: Int
        public let at: Vec3
        public let size: Float
    }
    /// How high it gets, half its width, and how far it comes forward.
    public let top, half, front: Float
    public let fires: [Fire]
    public let pieces: [Piece]
    /// The pieces of each level.
    public let stages: [Range<Int>]

    init(top: Float, half: Float, front: Float, fires: [Fire], pieces: [Piece]) {
        (self.top, self.half, self.front, self.fires, self.pieces) = (top, half, front, fires, pieces)
        stages = (0..<Wonder.levels).map { n in
            let first = pieces.firstIndex { $0.stage >= n } ?? pieces.count
            return first..<(pieces.firstIndex { $0.stage > n } ?? pieces.count)
        }
    }
}
