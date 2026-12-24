public enum RuneKind: Int, CaseIterable, Sendable {
    case sun, eye, scarab, ankh, lotus, moon
    case star       // made by matching five
    case keystone   // falls out of the board, then goes to the wonder

    public static let plain: [RuneKind] = [.sun, .eye, .scarab, .ankh, .lotus, .moon]
    public var isPlain: Bool { rawValue < 6 }
}

/// One stone on the board. `column` and `row` say where it belongs; `x` and `y` say where it is right now.
public final class Rune {
    public enum State: Equatable, Sendable { case resting, falling, swapping, popping }

    public let id: Int
    public internal(set) var kind: RuneKind
    public internal(set) var column: Int
    public internal(set) var row: Int
    public internal(set) var state: State = .resting
    /// Clears its whole row and column when it is matched.
    public internal(set) var isLine = false

    // Where it is, in cells. Speeds are cells per second.
    public internal(set) var x: Float
    public internal(set) var y: Float
    var fallSpeed: Float = 0
    var delay: Float = 0
    var restTime: Float = 0

    // Small motions laid over the place it belongs: jolts, hops, squash and tilt, each a damped spring.
    var push = SIMD2<Float>.zero
    var pushSpeed = SIMD2<Float>.zero
    public internal(set) var squash: Float = 0
    var squashSpeed: Float = 0
    public internal(set) var tilt = SIMD3<Float>.zero
    var tiltSpeed = SIMD3<Float>.zero
    public internal(set) var lift: Float = 0
    public internal(set) var glow: Float = 0

    public internal(set) var bornAt: Float = -10
    public internal(set) var popAt: Float = 0
    var popEnd: Float = 0
    var mergeInto: SIMD2<Float>?
    var chain = 0
    var spent = false
    public let seed: Float

    init(id: Int, kind: RuneKind, column: Int, row: Int, y: Float, seed: Float) {
        self.id = id
        self.kind = kind
        self.column = column
        self.row = row
        self.x = Float(column)
        self.y = y
        self.seed = seed
    }

    public var place: SIMD2<Float> { SIMD2(x + push.x, y + push.y) }

    func jolt(_ v: SIMD2<Float>, spin: Float = 0) {
        pushSpeed += v
        tiltSpeed.z += spin
        tiltSpeed.x -= v.y * 1.6
        tiltSpeed.y += v.x * 1.6
    }
}
