import Foundation

/// The shapes and the plans of the six wonders after the pyramid, as Tools/wonders packed them.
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
    }
    public let data: Data
    public let stuffs: [Stuff]
    public let shapes: [Shape]
    private let plans: [String: WonderPlan]

    public subscript(_ w: Wonder) -> WonderPlan? { plans[w.place.lowercased()] }

    public init?(_ data: Data) {
        var r = Reader(data: data)
        guard data.count > 16, r.whole() == 0x3144_4E57 else { return nil }
        let kinds = r.whole(), forms = r.whole(), wonders = r.whole()
        stuffs = (0..<kinds).map { _ in Stuff(scale: r.real(), bump: r.real(), dust: r.real(), roughness: r.real(), tone: r.real(), pits: r.real(), raw: r.point()) }
        var shapes: [Shape] = []
        for _ in 0..<forms {
            let name = r.text(), isPainted = r.whole() == 1, n = r.whole(), corners = r.whole(), low = r.point(), high = r.point()
            let places = r.skip(n * 6), normals = r.skip(n * 3), paint = isPainted ? r.skip(n * 5) : 0, indices = r.skip(corners * (n > 65_535 ? 4 : 2))
            shapes.append(Shape(name: name, isPainted: isPainted, low: low, high: high, points: n, corners: corners, places: places, normals: normals, paint: paint, indices: indices))
        }
        var plans: [String: WonderPlan] = [:]
        for _ in 0..<wonders {
            let name = r.text(), top = r.real(), half = r.real(), front = r.real(), count = r.whole(), flames = r.whole()
            let fires = (0..<flames).map { _ in WonderPlan.Fire(stage: r.whole(), at: r.point(), size: r.real()) }
            let pieces = (0..<count).map { _ -> WonderPlan.Piece in
                let head = r.whole(), shape = shapes[head >> 8 & 255], stuff = head >> 16 & 255, at = r.point(), size = r.point(), turn = r.point(), tint = r.point(), vary = r.real()
                let from = r.real(), to = r.real()
                return WonderPlan.Piece(
                    stage: head & 255, shape: head >> 8 & 255, stuff: stuff == 255 ? nil : stuff, at: at, size: size, turn: turn, tint: tint, vary: vary,
                    part: head >> 24 & 1 == 1 ? (from, to) : nil, isLast: head >> 25 & 1 == 1, of: shape)
            }
            plans[name] = WonderPlan(top: top, half: half, front: front, fires: fires, pieces: pieces)
        }
        guard r.isGood else { return nil }
        self.data = data
        self.shapes = shapes
        self.plans = plans
    }

    private struct Reader {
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

/// One wonder as a list of pieces, in the order in which they are put up.
public struct WonderPlan: Sendable {
    public struct Piece: Sendable {
        /// The level that brings it.
        public let stage: Int
        public let shape: Int
        /// Which stone it is made of; nothing when the shape has its own colours.
        public let stuff: Int?
        public let at, size: Vec3
        /// Around x, y and z: first z, then x, then y.
        public let turn: Vec3
        public let tint: Vec3
        public let vary: Float
        /// For a statue that rises in courses: this one goes from one share of its height to another.
        public let part: (from: Float, to: Float)?
        /// The one that completes the wonder.
        public let isLast: Bool
        /// The room it takes up, in the site's own space.
        public let low, high: Vec3

        init(stage: Int, shape: Int, stuff: Int?, at: Vec3, size: Vec3, turn: Vec3, tint: Vec3, vary: Float, part: (Float, Float)?, isLast: Bool, of s: WonderBook.Shape) {
            (self.stage, self.shape, self.stuff, self.at, self.size, self.turn, self.tint, self.vary, self.part, self.isLast) = (stage, shape, stuff, at, size, turn, tint, vary, part, isLast)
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
