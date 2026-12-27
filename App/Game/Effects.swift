import GameCore
import simd

// What a match looks like: the lights that fall on everything near it, and the sign that each kind of rune leaves behind.

/// A light that burns for a moment: a point, or a bar along a row or a column.
struct Flare {
    /// A surface looks at no more than this many.
    static let most = 8

    var at: SIMD3<Float>
    /// Half the length of a bar.
    var along = SIMD3<Float>.zero
    /// Where a bar starts to grow, and how long that takes.
    var from: SIMD3<Float>?
    var growth: Float = 0.16
    var colour: SIMD3<Float>
    var strength: Float
    /// Nothing further away than this is lit.
    var reach: Float = 2.5
    var velocity = SIMD3<Float>.zero
    var delay: Float = 0
    var life: Float = 0.42
    var fadeIn: Float = 0.04
    var age: Float = 0
    /// How many bursts share it.
    var shares: Float = 1

    /// How bright it is just now.
    var power: Float {
        guard delay <= 0, age < life else { return 0 }
        let left = 1 - age / life
        return strength * min(1, age / fadeIn) * left * left.squareRoot()
    }
    private var grown: Float { from == nil ? 1 : clamp(age / growth) }
    var place: SIMD3<Float> {
        guard let from else { return at }
        return mix(from, at, grown)
    }
    var bar: SIMD3<Float> { along * grown }

    /// One that burns as long as somebody asks for it again in every frame.
    static func steady(at: SIMD3<Float>, colour: SIMD3<Float>, strength: Float, reach: Float) -> Flare {
        Flare(at: at, colour: colour, strength: strength, reach: reach, life: .infinity, age: 1)
    }

    /// Runes of one colour that burst side by side at the same moment need only one light.
    fileprivate func canShare(_ f: Flare) -> Bool {
        guard along == .zero, f.along == .zero, velocity == .zero, f.velocity == .zero, colour == f.colour else { return false }
        return abs(age - delay + f.delay) < 0.09 && simd_distance(at, f.at) < 1.8
    }
}

/// Every light that burns just now.
struct Flares {
    private var list: [Flare] = []
    var isEmpty: Bool { list.isEmpty }

    mutating func add(_ f: Flare) {
        if let i = list.firstIndex(where: { $0.canShare(f) }) {
            list[i].shares += 1
            list[i].at += (f.at - list[i].at) / list[i].shares
            list[i].strength = min(max(list[i].strength, f.strength) * 1.12, f.strength * 1.5)
            list[i].reach = max(list[i].reach, f.reach) + 0.12
        } else if list.count < 40 {
            list.append(f)
        }
    }
    mutating func update(_ dt: Float) {
        for i in list.indices {
            if list[i].delay > 0 {
                list[i].delay -= dt
            } else {
                list[i].age += dt
                list[i].at += list[i].velocity * dt
            }
        }
        list.removeAll { $0.age >= $0.life }
    }
    func show(in out: inout [Flare]) { out += list }
    /// The brightest of all that burn in this frame. The last of them are dimmed, so that one that drops out is hardly missed.
    static func keepBrightest(_ all: inout [Flare]) {
        all.removeAll { !($0.power > 0.02) }
        guard all.count > Quality.flares else { return }
        all.sort { $0.power > $1.power }
        let next: Float = all[Quality.flares].power
        all.removeLast(all.count - Quality.flares)
        for i in all.indices {
            let power = all[i].power
            all[i].strength *= 0.5 + 0.5 * clamp((power - next) / (0.3 * power))
        }
    }
}

/// The light of each kind of rune, purer than the stone it is cut from.
enum Radiance {
    static let gold = SIMD3<Float>(1, 0.72, 0.30)
    static let molten = SIMD3<Float>(1, 0.40, 0.07)
    static let water = SIMD3<Float>(0.10, 0.42, 1)
    private static let runes: [SIMD3<Float>] = [
        [1, 0.46, 0.06], [0.07, 0.32, 1], [0.06, 1, 0.42], [1, 0.07, 0.09], [0.60, 0.18, 1], [0.52, 0.76, 1], [1, 0.84, 0.52], [1, 0.72, 0.30],
    ]
    static func of(_ kind: RuneKind) -> SIMD3<Float> { runes[kind.rawValue] }
}

private func between(_ a: Float, _ b: Float) -> Float { Float.random(in: a...b) }
private func anyWay() -> SIMD2<Float> {
    let a = Float.random(in: 0..<6.2832)
    return SIMD2<Float>(cos(a), sin(a))
}

extension ParticleData {
    /// Something drawn afresh in every frame, for as long as it is there.
    init(_ kind: Particle.Kind, at: SIMD3<Float>, size: Float, angle: Float = 0, aspect: Float = 1, colour: SIMD3<Float>, opacity: Float, seed: Float = 0) {
        self.init(positionSize: SIMD4(at, size), colour: SIMD4(colour, opacity), shape: SIMD4(kind.rawValue, angle, aspect, seed))
    }
}

extension Particles {
    /// With this much in the air already, every new thing makes do with less.
    private func fewer(_ n: Int) -> Int { list.count > 1400 ? n / 3 : list.count > 700 ? n * 2 / 3 : n }

    /// Streaks that fly off to all sides and fall.
    private mutating func sparks(_ n: Int, at p: SIMD3<Float>, _ colour: SIMD3<Float>, speed: ClosedRange<Float> = 1.6...5.6, gravity: Float = 9, up: Float = 1.3, life: Float = 0.6, delay: Float = 0) {
        for _ in 0..<fewer(n) {
            let way = anyWay(), v = Float.random(in: speed), fly = SIMD3<Float>(way.x * v, way.y * v + up, between(0, 2.2))
            add(Particle(
                kind: .spark, at: p + SIMD3<Float>(way * 0.2, 0), velocity: fly, gravity: gravity, drag: 1.7, size: between(0.20, 0.36), endSize: 0.05,
                aspect: 0.22, colour: colour, life: life * between(0.6, 1.25), fadeIn: 0.01, delay: delay, alongPath: true))
        }
    }
    /// Points of light that float away.
    private mutating func motes(_ n: Int, at p: SIMD3<Float>, _ colour: SIMD3<Float>, spread: Float = 0.42, speed: Float = 0.9, rise: Float = 0.6, size: Float = 0.13, life: Float = 0.7) {
        for _ in 0..<fewer(n) {
            let way = anyWay(), v = speed * between(0.3, 1), fly = SIMD3<Float>(way.x * v, way.y * v + rise, between(0, 0.8))
            add(Particle(
                at: p + SIMD3<Float>(way * between(0.1, spread), 0), velocity: fly, drag: 1.4, size: size * between(0.7, 1.4), endSize: 0.02,
                colour: colour, life: life * between(0.7, 1.2), fadeIn: 0.05))
        }
    }

    // MARK: Runes

    /// A rune is spent. Every kind goes in its own way, and all of them grow with the chain.
    mutating func burst(_ kind: RuneKind, at p: SIMD3<Float>, combo: Int) {
        let c = Radiance.of(kind), chain = Float(min(max(combo, 1), 6) - 1), grow = 1 + 0.10 * chain, front = p + SIMD3<Float>(0, 0, 0.25)
        add(Particle(at: p, size: 0.8, endSize: 1.8 * grow, colour: c * 1.3, opacity: kind == .scarab ? 0.34 : 0.55, life: 0.28, fadeIn: 0.015))
        switch kind {
        case .sun:  // flares up, and throws embers
            add(Particle(kind: .sun, at: front, size: 1.1 * grow, endSize: 2.25 * grow, angle: between(0, 6.28), turning: 0.7, colour: [1.9, 0.85, 0.14], life: 0.60, fadeIn: 0.02))
            sparks(11, at: p, [3.2, 1.7, 0.45], speed: 2.5...7.5, gravity: 5)
            motes(4, at: p, [3, 1.2, 0.2], rise: 1.4)
        case .eye:  // opens and looks, and leaves a ripple as in water
            add(Particle(kind: .eye, at: front, size: 1.7 * grow, endSize: 1.95 * grow, colour: [0.16, 0.72, 2.3], life: 0.66, fadeIn: 0.02))
            for _ in 0..<fewer(9) {
                let way = anyWay(), v = between(1.2, 3.4), fly = SIMD3<Float>(way.x * v, way.y * v + 1.8, between(0, 1.5))
                add(Particle(at: p + SIMD3<Float>(way * 0.25, 0.1), velocity: fly, gravity: 8, drag: 0.8, size: between(0.10, 0.19), endSize: 0.06, colour: [0.5, 1.4, 3.4], life: between(0.4, 0.75), fadeIn: 0.01))
            }
        case .scarab:  // spreads golden wings and rises
            add(Particle(kind: .wings, at: front, velocity: [0, 0.75, 0], drag: 1.2, size: 1.45 * grow, endSize: 2.0 * grow, colour: [0.05, 1.10, 0.36], life: 0.58, fadeIn: 0.02))
            for side in [Float(-1), 1] {
                add(Particle(kind: .glint, at: front + SIMD3<Float>(side * 0.35, 0, 0.1), velocity: [side * 1.5, 0.8, 0], size: 0.4, endSize: 1.1, turning: side, colour: [2.6, 1.9, 0.8], life: 0.38, fadeIn: 0.08, delay: 0.10))
            }
            sparks(8, at: p, [0.7, 2.8, 1.3], speed: 1.5...4.5, gravity: 4, up: 2)
        case .ankh:  // the sign of life beats twice and goes up
            add(Particle(kind: .ankh, at: front, velocity: [0, 0.85, 0], drag: 0.8, size: 1.25 * grow, endSize: 1.8 * grow, colour: [2.1, 0.16, 0.14], life: 0.66, fadeIn: 0.02))
            for beat in [Float(0), 0.13] {
                add(Particle(kind: .ring, at: p, size: 0.6, endSize: 1.75 * grow, colour: [2.2, 0.20, 0.16], opacity: 0.6, life: 0.34, fadeIn: 0.02, delay: beat))
            }
            motes(10, at: p, [3.2, 0.7, 0.22], speed: 1.8, rise: 1.6, size: 0.12)
        case .lotus:  // opens, and lets go of its petals
            add(Particle(kind: .lotus, at: front, size: 1.0 * grow, endSize: 2.15 * grow, angle: between(0, 0.78), turning: 0.8, colour: [1.05, 0.38, 2.0], life: 0.62, fadeIn: 0.02))
            let first = between(0, 0.9), n = fewer(7)
            for i in 0..<n {
                let a: Float = first + Float(i) * 6.2832 / Float(max(n, 1)), way = SIMD3<Float>(cos(a), sin(a), 0)
                let fly = way * between(1.7, 2.8) + SIMD3<Float>(0, 0.5, between(0.2, 0.9)), colour: SIMD3<Float> = i % 2 == 0 ? [1.7, 0.62, 2.3] : [2.2, 0.85, 1.5]
                add(Particle(
                    kind: .petal, at: p + way * 0.3 + SIMD3<Float>(0, 0, 0.1), velocity: fly, gravity: 1.5, drag: 2.2, size: between(0.30, 0.42), endSize: 0.20,
                    angle: a, turning: between(-2.4, 2.4), aspect: 0.46, colour: colour, life: between(0.55, 0.85), fadeIn: 0.03))
            }
        case .moon:  // a cold halo round a crescent, and quiet dust
            add(Particle(kind: .moon, at: front, size: 1.35 * grow, endSize: 2.2 * grow, angle: between(-0.3, 0.3), turning: 0.3, colour: [0.85, 1.35, 2.1], life: 0.70, fadeIn: 0.04))
            motes(11, at: p, [1.3, 2.0, 3.2], spread: 0.6, speed: 0.8, rise: 0.25, size: 0.11, life: 0.75)
        case .star:  // white light falls apart into colours
            add(Particle(kind: .star, at: front, size: 1.6 * grow, endSize: 3.4 * grow, angle: between(-0.2, 0.2), turning: 0.9, colour: .one, life: 0.55, fadeIn: 0.02))
            add(Particle(kind: .ring, at: p, size: 0.6, endSize: 3.0 * grow, colour: [2.4, 1.9, 1.3], opacity: 0.7, life: 0.45, fadeIn: 0.02))
            for i in 0..<6 { sparks(3, at: p, Radiance.of(RuneKind.plain[i]) * 2.6 + 0.3, speed: 3...7.5) }
        case .keystone: break
        }
        if chain > 0 { sparks(Int(chain) * 3, at: p, Radiance.gold * 3, speed: 3...(5 + chain), up: 2.2) }
    }

    /// A chain goes on: a golden wave from the middle of the match, wider every time.
    mutating func chain(_ combo: Int, at p: SIMD3<Float>) {
        let k = Float(min(combo, 6)), c = Radiance.gold
        add(Particle(kind: .ring, at: p, size: 0.8, endSize: 1.7 + 0.75 * k, colour: c * 2.0, opacity: 0.32 + 0.06 * k, life: 0.34 + 0.05 * k, fadeIn: 0.02))
        add(Particle(kind: .glint, at: p + [0, 0, 0.5], size: 0.8, endSize: 1.4 + 0.5 * k, angle: between(-0.2, 0.2), turning: 0.8, colour: c * 2.6, life: 0.40, fadeIn: 0.05))
        sparks(Int(k) * 4, at: p, c * 3.2, speed: 2...(4 + k), up: 2.5)
        guard combo > 2 else { return }
        add(Particle(kind: .ring, at: p, size: 0.8, endSize: 1.2 + 0.75 * k, colour: c * 1.8, opacity: 0.35, life: 0.34 + 0.05 * k, fadeIn: 0.02, delay: 0.10))
        add(Particle(kind: .sun, at: p + [0, 0, 0.2], size: 1.2, endSize: 1.4 + 0.45 * k, angle: between(0, 6.28), turning: 0.9, colour: [2.0, 1.1, 0.30], opacity: 0.7, life: 0.55, fadeIn: 0.03))
    }

    /// A line rune or a star comes into being.
    mutating func birth(_ kind: RuneKind, at p: SIMD3<Float>) {
        let c = Radiance.of(kind), isStar = kind == .star
        add(Particle(kind: .ring, at: p, size: 1.9, endSize: 0.7, colour: c * 1.8 + 0.3, opacity: 0.7, life: 0.30, fadeIn: 0.06))
        sparks(isStar ? 14 : 8, at: p, Radiance.gold * 3, speed: 1.5...4.5)
        if isStar {
            add(Particle(kind: .star, at: p + [0, 0, 0.3], size: 0.8, endSize: 3.0, turning: 1.2, colour: .one, life: 0.55, fadeIn: 0.04))
            return
        }
        add(Particle(kind: .glint, at: p + [0, 0, 0.3], size: 0.8, endSize: 2.6, colour: c * 1.6 + 1.2, life: 0.55, fadeIn: 0.04))
        for way in [SIMD3<Float>(1, 0, 0), SIMD3<Float>(-1, 0, 0), SIMD3<Float>(0, 1, 0), SIMD3<Float>(0, -1, 0)] {  // it shows where it is going to strike
            add(Particle(kind: .spark, at: p, velocity: way * 7, drag: 3.5, size: 0.9, endSize: 0.3, aspect: 0.16, colour: c * 2.2 + 0.6, life: 0.40, fadeIn: 0.02, alongPath: true))
        }
    }

    /// A rune comes down on the one below.
    mutating func landing(at p: SIMD3<Float>, hard: Float) {
        add(Particle(at: p + [0, -0.44, 0], size: 0.5, endSize: 1.15, aspect: 0.20, colour: Radiance.gold * 1.5, opacity: 0.55 * hard, life: 0.22, fadeIn: 0.01))
        guard hard > 0.45, list.count < 700 else { return }
        for side in [Float(-1), 1] {
            add(Particle(
                kind: .spark, at: p + SIMD3<Float>(side * 0.38, -0.42, 0), velocity: [side * between(1.0, 2.6), between(0.4, 1.4), 0.4], gravity: 7, drag: 2, size: 0.18, endSize: 0.04, aspect: 0.22,
                colour: Radiance.gold * 2.4, life: between(0.18, 0.34), fadeIn: 0.01, alongPath: true))
        }
    }

    // MARK: Great powers

    /// Light shoots from a line rune along its row and its column, as fast as the runes in its way burst.
    mutating func beams(_ kind: RuneKind, at p: SIMD3<Float>) {
        let c = Radiance.of(kind), edge: Float = 4.3
        let arms: [(way: SIMD3<Float>, length: Float)] = [
            (SIMD3<Float>(1, 0, 0), edge - p.x), (SIMD3<Float>(-1, 0, 0), edge + p.x), (SIMD3<Float>(0, 1, 0), edge - p.y), (SIMD3<Float>(0, -1, 0), edge + p.y),
        ]
        for arm in arms {
            let way = arm.way, aside = SIMD3<Float>(-way.y, way.x, 0)
            let middle = p + way * (arm.length / 2)
            add(Particle(kind: .ray, at: middle, size: arm.length, angle: atan2(way.y, way.x), aspect: 1.25 / arm.length, colour: c * 2.3, life: 0.52, fadeIn: 0.015))
            for along in stride(from: Float(0.7), to: arm.length, by: 0.36) {
                let side: Float = Bool.random() ? 1 : -1, v: SIMD3<Float> = way * between(1, 4) + aside * (side * between(0.8, 3.2))
                add(Particle(
                    kind: .spark, at: p + way * along, velocity: v, gravity: 5, drag: 1.8, size: between(0.18, 0.32), endSize: 0.05, aspect: 0.22, colour: c * 2.2 + 0.5, life: between(0.28, 0.55),
                    fadeIn: 0.01, delay: 0.03 + 0.022 * along, alongPath: true))
            }
        }
        add(Particle(kind: .star, at: p + [0, 0, 0.2], size: 1.2, endSize: 2.8, turning: 0.6, colour: .one, opacity: 0.9, life: 0.45, fadeIn: 0.02))
        add(Particle(kind: .ring, at: p, size: 0.6, endSize: 2.6, colour: c * 2, opacity: 0.6, life: 0.42, fadeIn: 0.02))
    }

    /// The middle of the strip that a bridge of light is drawn on: its foot is the straight line between the two ends.
    private func bridge(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ flip: Float, _ tall: Float) -> SIMD3<Float> {
        let d = b - a, l = max(simd_length(SIMD2<Float>(d.x, d.y)), 0.2), up = SIMD3<Float>(-d.y, d.x, 0) * (flip / l)
        return mix(a, b, 0.5) + up * (0.375 * tall) + SIMD3<Float>(0, 0, 0.3)
    }
    /// A bridge of light from the star to a rune of the colour it has chosen. They spring up one after the other.
    mutating func arc(_ kind: RuneKind, from a: SIMD3<Float>, to b: SIMD3<Float>, order: Int) {
        let d = b - a, l = max(simd_length(SIMD2<Float>(d.x, d.y)), 0.2), wait: Float = 0.018 * Float(order), c = Radiance.of(kind)
        let flip: Float = d.x < 0 ? -1 : 1, tall: Float = min(1.7, 0.45 + 0.17 * l)  // it always bows upwards
        add(Particle(
            kind: .arc, at: bridge(a, b, flip, tall), size: l, angle: atan2(d.y, d.x), aspect: flip * tall / l, colour: c * 2.2 + 0.1, life: 0.46, fadeIn: 0.01, delay: wait))
        add(Particle(at: b + [0, 0, 0.1], size: 0.5, endSize: 1.4, colour: c * 2, opacity: 0.8, life: 0.34, fadeIn: 0.03, delay: wait + 0.11))
        add(Particle(kind: .cell, at: SIMD3<Float>(b.x, b.y, 0.42), size: 1.5, colour: c * 2.4 + 0.2, life: 0.32, fadeIn: 0.03, delay: wait + 0.09))
    }

    /// Where the sun of Ra stands above the board, and what feeds it.
    static let ra = SIMD3<Float>(0, 4.62, 0.95)
    mutating func callRa(from gems: [SIMD3<Float>]) {
        add(Particle(kind: .sun, at: Self.ra, size: 0.9, endSize: 3.5, turning: 0.5, colour: [3.0, 1.45, 0.32], opacity: 1.4, life: 1.8, fadeIn: 0.40))
        add(Particle(at: Self.ra, size: 2.2, endSize: 4.4, colour: Radiance.gold * 1.4, opacity: 0.6, life: 1.7, fadeIn: 0.4))
        for (i, gem) in gems.enumerated() {
            let d = Self.ra - gem, l = simd_length(SIMD2<Float>(d.x, d.y)), flip: Float = i % 2 == 0 ? 1 : -1, tall: Float = 1.2
            add(Particle(
                kind: .arc, at: bridge(gem, Self.ra, flip, tall), size: l, angle: atan2(d.y, d.x), aspect: flip * tall / l, colour: [2.6, 0.62, 0.16], life: 0.75, fadeIn: 0.02,
                delay: 0.05 * Float(i)))
            sparks(6, at: gem + SIMD3<Float>(0, 0, 0.2), [3.2, 0.8, 0.25], speed: 1...3, up: 3)
        }
    }
    /// One of the nine rays.
    mutating func strike(at p: SIMD3<Float>) {
        let from = Self.ra + SIMD3<Float>(0, -0.2, 0), d = p - from, l = max(simd_length(SIMD2<Float>(d.x, d.y)), 0.2), hit: Float = 0.09
        add(Particle(kind: .ray, at: mix(from, p, 0.5) + SIMD3<Float>(0, 0, 0.1), size: l, angle: atan2(d.y, d.x), aspect: 0.85 / l, colour: [2.8, 1.5, 0.40], life: 0.40, fadeIn: 0.01))
        add(Particle(at: p + [0, 0, 0.1], size: 0.8, endSize: 1.9, colour: [2.6, 1.3, 0.34], opacity: 0.8, life: 0.34, fadeIn: 0.02, delay: hit))
        add(Particle(kind: .ring, at: p + [0, 0, 0.1], size: 0.5, endSize: 1.9, colour: [2.6, 1.6, 0.6], opacity: 0.7, life: 0.34, fadeIn: 0.02, delay: hit))
        sparks(9, at: p, [3.4, 1.9, 0.6], speed: 2...6, up: 2, delay: hit)
    }

    // MARK: Stone

    /// Molten light wells up as a tile breaks. When nothing is left of it, the blue below lights up.
    mutating func tileBreaks(at p: SIMD3<Float>, isBare: Bool) {
        add(Particle(at: p + [0, 0, 0.45], size: 1.6, endSize: 0.9, colour: Radiance.molten * 1.7, opacity: 0.5, life: 0.26, fadeIn: 0.01))
        add(Particle(kind: .cell, at: p + [0, 0, 0.24], size: 1.5, colour: Radiance.molten * 1.9, opacity: 0.7, life: 0.30, fadeIn: 0.01))
        sparks(8, at: p + [0, 0, 0.3], [3.4, 1.35, 0.25], speed: 1.5...4.6, gravity: 11, up: 2.4, life: 0.5)
        guard isBare else { return }
        let floor = p + SIMD3<Float>(0, 0, 0.10)
        add(Particle(at: floor, size: 1.1, endSize: 1.65, colour: Radiance.water * 1.8, opacity: 0.6, life: 0.6, fadeIn: 0.12, delay: 0.08))
        add(Particle(kind: .cell, at: floor + [0, 0, 0.14], size: 1.5, colour: [0.22, 0.80, 2.4], opacity: 0.7, life: 0.6, fadeIn: 0.10, delay: 0.12))
        motes(4, at: p + [0, 0, 0.35], [0.7, 1.7, 3.4], speed: 0.4, rise: 1.1, size: 0.10, life: 0.6)
    }

    /// A keystone leaves the board: the gate behind it stands open for a moment, full of gold.
    mutating func keystoneLeaves(at p: SIMD3<Float>) {
        add(Particle(kind: .sun, at: p + [0, 0, 0.06], size: 1.4, endSize: 3.3, angle: between(0, 6.28), turning: 0.5, colour: [2.2, 1.25, 0.36], life: 0.78, fadeIn: 0.05))
        add(Particle(kind: .cell, at: p + [0, 0, 0.34], size: 1.5, colour: Radiance.gold * 2.8, life: 0.70, fadeIn: 0.04))
        add(Particle(kind: .ring, at: p + [0, 0, 0.5], size: 0.8, endSize: 3.2, colour: Radiance.gold * 2, opacity: 0.6, life: 0.55, fadeIn: 0.03, delay: 0.16))
        sparks(18, at: p + [0, 0, 0.5], [3.3, 2.1, 0.8], speed: 1.5...5.5, up: 1.8, life: 0.8)
        for i in 0..<4 {
            let way = anyWay() * between(0.3, 0.7)
            add(Particle(kind: .glint, at: p + SIMD3<Float>(way, 0.9), size: 0.4, endSize: between(1.0, 1.7), turning: 0.7, colour: [2.8, 2.1, 1.1], life: 0.45, fadeIn: 0.12, delay: 0.08 * Float(i)))
        }
    }

    // MARK: The end of a level

    /// The last tile is gone: the blue wakes up all over the board, in a wave that starts here.
    mutating func lastTile(at p: SIMD3<Float>) {
        for c in 0..<8 {
            for r in 0..<8 {
                let at = SIMD3<Float>(Float(c) - Place.half, Float(r) - Place.half, 0.05), away = simd_length(SIMD2<Float>(at.x - p.x, at.y - p.y))
                add(Particle(kind: .cell, at: at, size: 1.5, colour: [0.35, 1.15, 3.0], opacity: 0.65, life: 0.70, fadeIn: 0.12, delay: 0.10 + 0.07 * away))
            }
        }
        add(Particle(kind: .ring, at: p + [0, 0, 0.6], size: 0.8, endSize: 9, colour: [0.5, 1.2, 2.8], opacity: 0.55, life: 0.75, fadeIn: 0.03, delay: 0.08))
        add(Particle(kind: .star, at: p + [0, 0, 0.8], size: 1.4, endSize: 4.2, turning: 0.5, colour: .one, life: 0.75, fadeIn: 0.04))
        sparks(24, at: p + [0, 0, 0.6], [1.0, 2.0, 3.4], speed: 3...9, up: 2, life: 0.8)
    }
    /// All is clear: gold runs up over the board, and both corners of the sill throw fountains.
    mutating func triumph() {
        for c in 0..<8 {
            for r in 0..<8 {
                let corner = SIMD3<Float>(Float(c) - Place.half + 0.34, Float(r) - Place.half + 0.34, 0.45), late: Float = 0.08 * Float(r) + 0.012 * Float(c)
                add(Particle(kind: .glint, at: corner, size: 0.3, endSize: between(0.9, 1.5), turning: 0.6, colour: [2.7, 1.9, 0.9], life: 0.50, fadeIn: 0.12, delay: late))
            }
        }
        for side in [Float(-1), 1] {
            for i in 0..<44 {
                let fly = SIMD3<Float>(side * between(-3.4, 1.0), between(8, 13.5), between(0, 1.6))
                var colour = SIMD3<Float>(3.2, 2.1, 0.8)
                if i % 3 == 0 { colour = Radiance.of(RuneKind.plain[(i / 3) % 6]) * 2.8 + 0.2 }
                add(Particle(
                    kind: .spark, at: SIMD3<Float>(side * 4.75, -4.35, 0.8), velocity: fly, gravity: 11, drag: 0.55, size: between(0.40, 0.70), endSize: 0.16,
                    aspect: 0.18, colour: colour, life: between(1.0, 1.7), fadeIn: 0.02, delay: between(0, 0.8), alongPath: true))
            }
        }
        for _ in 0..<26 { petal(at: [between(-6, 9), between(3.5, 6.2), between(1.0, 3.2)]) }
    }
    /// A petal that somebody has thrown from the roof.
    mutating func petal(at p: SIMD3<Float>, size: Float = 0.3) {
        let colours: [SIMD3<Float>] = [[1.9, 0.6, 1.4], [1.1, 0.45, 2.0], [2.1, 1.3, 0.45]]
        add(Particle(
            kind: .petal, at: p, velocity: [between(-0.5, 0.5), between(-1.9, -1.1), 0], size: size * between(0.7, 1.2), angle: between(0, 6.28), turning: between(-2.6, 2.6), aspect: between(0.3, 0.6),
            colour: colours[Int.random(in: 0..<3)], opacity: 0.85, life: between(3.0, 4.6), fadeIn: 0.3))
    }
    /// A flower of light in the sky above a wonder that has grown.
    mutating func bloom(at p: SIMD3<Float>, _ kind: RuneKind) {
        let c = Radiance.of(kind)
        add(Particle(at: p, size: 1.5, endSize: 5.5, colour: c * 1.6, opacity: 0.7, life: 0.8, fadeIn: 0.03))
        add(Particle(kind: .ring, at: p, size: 0.8, endSize: 5.6, colour: c * 2, opacity: 0.4, life: 0.8, fadeIn: 0.03))
        for i in 0..<34 {
            let a: Float = Float(i) * 2.4, high: Float = 1 - (Float(i) + 0.5) / 17, flat = (1 - high * high).squareRoot()
            let way = SIMD3<Float>(cos(a) * flat, high, sin(a) * flat), colour: SIMD3<Float> = i % 4 == 0 ? Radiance.gold * 3.4 : c * 3 + 0.3
            add(Particle(
                kind: .spark, at: p, velocity: way * between(5.2, 6.4), gravity: 2.2, drag: 1.7, size: 0.62, endSize: 0.16, aspect: 0.20,
                colour: colour, life: between(1.0, 1.6), fadeIn: 0.02, alongPath: true))
        }
    }
}
