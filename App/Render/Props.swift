import GameCore
import Metal
import simd

/// The things people made: tools, timber, bowls of fire, jars, boats.
enum Props {
    static let wood = SIMD3<Float>(0.30, 0.17, 0.085), rope = SIMD3<Float>(0.78, 0.60, 0.36), bronze = SIMD3<Float>(0.72, 0.40, 0.15)
    static let gold = SIMD3<Float>(1, 0.72, 0.28)

    /// The golden top, covered with sheets of gold. None of them lies quite flat, so each catches another part of the sky.
    static func capstone(half b: Float, height h: Float) -> Painted {
        var p = Painted()
        p.add(.pyramid(half: b * 0.99, height: h * 0.99), gold * SIMD3(0.70, 0.52, 0.34), rough: 0.45, metal: 1)
        let rows: [(from: Float, to: Float, sheets: Int)] = [(0, 0.20, 4), (0.20, 0.40, 3), (0.40, 0.60, 2), (0.60, 0.80, 1), (0.80, 1, 1)]
        let seam: Float = 0.004, leaf = gold * SIMD3(1, 0.86, 0.60)
        var number: Float = 0
        func chance() -> Float {
            number += 1
            let v = sin(number * 12.9898) * 43758.547
            return v - v.rounded(.down)
        }
        for side in 0..<4 {
            let turn = simd_quatf(angle: Float(side) * .pi / 2, axis: [0, 1, 0])
            for row in rows {
                let low = row.from * h + seam, high = row.to < 1 ? row.to * h - seam : h
                for i in 0..<row.sheets {
                    let left = Float(i) / Float(row.sheets) * 2 - 1, right = Float(i + 1) / Float(row.sheets) * 2 - 1
                    let tilt = SIMD3<Float>((chance() - 0.5) * 0.26, b / h + (chance() - 0.5) * 0.26, 1), n = turn.act(simd_normalize(tilt))
                    let corners: [(t: Float, y: Float, inward: Float)] = [(left, low, seam), (right, low, -seam), (right, high, -seam), (left, high, seam)]
                    var s = Solid()
                    for (t, y, inward) in corners {
                        let wide = b * (1 - y / h), x = t * wide + (wide > seam ? inward : 0)
                        s.positions.append(turn.act(SIMD3(x, y, wide)))
                        s.normals.append(n)
                    }
                    s.indices = [0, 1, 2, 0, 2, 3]
                    p.add(s, leaf * mix(0.84, 1.04, chance()), rough: 0.14 + 0.12 * chance(), metal: 1)
                }
            }
        }
        return p
    }

    // MARK: Tools

    static func staff() -> Painted {
        var p = Painted()
        p.add(.drum(top: 0.017, foot: 0.021, height: 1.95, sides: 12), wood, rough: 0.6)
        p.add(.ring(radius: 0.055, bar: 0.016, arc: 4.2), .place([0.035, 1.0, 0], turn: [0, 0, -0.5]), wood, rough: 0.6)
        p.add(.drum(top: 0.026, foot: 0.026, height: 0.07), .place([0, 0.55, 0]), [0.80, 0.50, 0.18], rough: 0.35, metal: 0.9)
        return p
    }
    static func chisel() -> Painted {
        var p = Painted()
        p.add(.drum(top: 0.015, foot: 0.013, height: 0.30, sides: 10), [0.58, 0.30, 0.12], rough: 0.35, metal: 0.8)
        p.add(.drum(top: 0.021, foot: 0.021, height: 0.03, sides: 10), .place([0, 0.15, 0]), [0.70, 0.40, 0.18], rough: 0.35, metal: 0.8)
        return p
    }
    static func mallet() -> Painted {
        var p = Painted()
        p.add(.drum(top: 0.016, foot: 0.019, height: 0.34, sides: 10), wood, rough: 0.7)
        p.add(.drum(top: 0.062, foot: 0.068, height: 0.15), .place([0, 0.20, 0]), [0.42, 0.25, 0.12], rough: 0.8)
        return p
    }
    /// What a striking worker holds up.
    static func sign() -> Painted {
        var p = Painted()
        let red = SIMD3<Float>(0.62, 0.06, 0.03)
        p.add(.drum(top: 0.018, foot: 0.022, height: 1.15, sides: 10), .place([0, 0.20, 0]), wood)
        p.add(.block(worn: 0.02), .place([0, 0.86, 0], size: [0.62, 0.40, 0.035]), [0.86, 0.78, 0.60])
        for y in [Float(1.05), 0.67] { p.add(.block(worn: 0.05), .place([0, y, 0], size: [0.66, 0.035, 0.05]), wood) }
        for a in [Float(0.66), -0.66] { p.add(.block(worn: 0.05), .place([0, 0.86, 0.004], turn: [0, 0, a], size: [0.40, 0.065, 0.045]), red) }
        return p
    }
    /// Two poles with a cloth between them, its middle at the height of the poles. It lies along x.
    static func stretcher() -> Painted {
        var p = Painted()
        let along = SIMD3<Float>(0, 0, .pi / 2), w: Float = 0.255
        for z in [w, -w] {
            p.add(.drum(top: 0.021, foot: 0.021, height: 2.94, sides: 12), .place([0, 0, z], turn: along), wood, rough: 0.6)
            for x in [Float(1.02), -1.02] {
                p.add(.drum(top: 0.017, foot: 0.015, height: 0.20, sides: 10), .place([x, -0.10, z], turn: .zero), wood, rough: 0.7)
                p.add(.ring(radius: 0.027, bar: 0.009, around: 14, sides: 6), .place([x + 0.03, 0, z], turn: [0, .pi / 2, 0]), rope)
            }
        }
        for x in [Float(1.02), -1.02] { p.add(.drum(top: 0.017, foot: 0.017, height: 2 * w, sides: 10), .place([x, -0.02, 0], turn: [.pi / 2, 0, 0]), wood, rough: 0.7) }
        // linen that sags between the poles, seen from above and from below
        func linen(_ side: Float) -> Solid {
            Solid.sheet(20, 8) { u, v in
                let z = (v * 2 - 1) * side, x = (u * 2 - 1) * 0.98
                return SIMD3(x, 0.024 * side - 0.052 * (1 - z * z) * (0.75 + 0.25 * cos(x * 5)), z * w)
            }
        }
        for side in [Float(1), -1] { p.add(linen(side), rough: 0.95) { q in abs(abs(q.x) - 0.86) < 0.03 ? SIMD3(0.50, 0.07, 0.04) : SIMD3(0.84, 0.76, 0.60) } }
        return p
    }

    // MARK: Fire

    static func bowl() -> Painted {
        let outline: [SIMD2<Float>] = [
            [0, 0], [0.44, 0], [0.47, 0.04], [0.45, 0.09], [0.38, 0.12], [0.36, 0.17], [0.20, 0.23], [0.13, 0.34], [0.11, 0.50], [0.15, 0.56], [0.15, 0.60], [0.10, 0.66],
            [0.088, 1.0], [0.098, 1.28], [0.16, 1.34], [0.17, 1.40], [0.11, 1.46], [0.16, 1.54], [0.34, 1.62], [0.55, 1.78], [0.67, 1.97], [0.70, 2.08], [0.755, 2.10], [0.76, 2.15],
            [0.71, 2.17], [0.64, 2.06], [0.5, 1.96], [0, 1.9],
        ]
        var p = Painted()
        p.add(.turned(outline, sides: 72) { a, y in y > 1.52 && y < 2.05 ? 1 + 0.045 * abs(sin(a * 9)) : 1 }, bronze, rough: 0.30, metal: 1)
        p.add(.ring(radius: 0.735, bar: 0.022, around: 72), .place([0, 2.05, 0], turn: [.pi / 2, 0, 0]), bronze, rough: 0.25, metal: 1)
        return p
    }
    /// Embers. They glow by the strength of their instance.
    static func coals() -> Painted {
        var dice = Dice(seed: 77), p = Painted()
        for _ in 0..<46 {
            let a = dice.range(0, 6.28), r = 0.52 * dice.unit().squareRoot(), y = 2.00 + 0.14 * (1 - r * r * 3)
            let hot = powf(dice.unit(), 1.5)
            p.add(.chip(seed: UInt64(dice.unit() * 1000)), .place([cos(a) * r, y, sin(a) * r], turn: [a, r * 9, 0], size: SIMD3(repeating: dice.range(0.07, 0.13))),
                  [0.10 + 0.95 * hot, 0.03 + 0.24 * hot * hot, 0.01 + 0.03 * hot])
        }
        return p
    }

    // MARK: Timber and rope

    /// Sheerlegs with a long arm and a rope, waiting for something too heavy to carry.
    static func crane() -> Painted {
        var p = Painted()
        let top = SIMD3<Float>(0, 4.4, 0)
        for foot in [SIMD3<Float>(-0.9, 0, -0.7), [0.9, 0, -0.7], [0, 0, 1.3]] { p.bar(foot, top + (top - foot) * 0.04, 0.075, wood) }
        p.bar([-0.62, 1.4, -0.48], [0.62, 1.4, -0.48], 0.05, wood)
        p.bar([-3.0, 3.7, 0.2], [2.0, 5.0, -0.1], 0.08, wood)
        p.bar([-3.0, 3.7, 0.2], [-3.0, 1.0, 0.2], 0.016, rope, rough: 1)
        p.bar([2.0, 5.0, -0.1], [2.3, 0.2, 0.3], 0.016, rope, rough: 1)
        for i in 0..<4 { p.add(.ring(radius: 0.10, bar: 0.017, around: 14, sides: 6), .place([0, 4.22 + Float(i) * 0.035, 0], turn: [.pi / 2, 0, 0]), rope, rough: 1) }
        return p
    }
    /// What the surveyors left: pegs, a rope pulled square, and little flags. `r` is half the side.
    static func surveyLine(_ r: Float) -> Painted {
        var p = Painted()
        for (a, b) in [(Float(-1), Float(-1)), (1, -1), (1, 1), (-1, 1)] {
            p.add(.drum(top: 0.028, foot: 0.04, height: 0.62, sides: 8), .place([a * r, 0.30, b * r]), wood)
            p.add(.sheet(6, 2) { u, v in [a * r + u * 0.26, 0.53 + (v - 0.5) * 0.13 * (1 - u * 0.3), b * r + 0.02 * sin(u * 6)] }, [0.75, 0.07, 0.03], rough: 0.9)
        }
        for s in [Float(-1), 1] {
            p.bar([-r, 0.44, s * r], [r, 0.44, s * r], 0.013, rope, rough: 1)
            p.bar([s * r, 0.44, -r], [s * r, 0.44, r], 0.013, rope, rough: 1)
        }
        return p
    }
    static func logs() -> Painted {
        var p = Painted()
        for (x, y) in [(Float(0), Float(0)), (0.25, 0), (0.5, 0), (0.125, 0.21), (0.375, 0.21)] {
            p.add(.drum(top: 0.11, foot: 0.13, height: 3.0, sides: 14), .place([x, 0.13 + y, 0], turn: [.pi / 2, 0, 0]), wood)
            for z in [Float(1.505), -1.505] { p.add(.drum(top: 0.09, foot: 0.09, height: 0.01, sides: 14), .place([x, 0.13 + y, z], turn: [.pi / 2, 0, 0]), [0.55, 0.36, 0.19]) }
        }
        return p
    }
    static func sleeper() -> Painted {
        var p = Painted()
        p.add(.drum(top: 0.05, foot: 0.055, height: 1.55, sides: 10), wood)
        return p
    }
    static func jar() -> Solid {
        let k: [SIMD2<Float>] = [[0, 0], [0.13, 0], [0.24, 0.10], [0.33, 0.30], [0.34, 0.46], [0.27, 0.64], [0.15, 0.74], [0.13, 0.82], [0.17, 0.88], [0.15, 0.90], [0.10, 0.84], [0, 0.80]]
        let fine: [SIMD2<Float>] = (0...36).map { i in
            let t = Float(i) / 36 * Float(k.count - 1), j = min(Int(t), k.count - 2), u = t - Float(j)
            let a = k[max(j - 1, 0)], b = k[j], c = k[j + 1], d = k[min(j + 2, k.count - 1)]
            let m = (c - a) * 0.5, n = (d - b) * 0.5, u2 = u * u, u3 = u2 * u
            let p = b * (2 * u3 - 3 * u2 + 1) + m * (u3 - 2 * u2 + u) + c * (3 * u2 - 2 * u3) + n * (u3 - u2)
            return SIMD2(max(p.x, 0), p.y)
        }
        return .turned(fine, sides: 40)
    }

    // MARK: The temple's colonnade

    /// A papyrus column: fluted shaft, painted bands, an open flower at the top.
    static func column() -> Painted {
        let paint: [SIMD3<Float>] = [[0.045, 0.13, 0.36], [0.50, 0.11, 0.04], [0.06, 0.28, 0.24]], stone = SIMD3<Float>(0.62, 0.48, 0.32)
        let coarse: [SIMD2<Float>] = [
            [1.02, 0], [1.02, 0.32], [0.80, 0.36], [0.74, 0.42], [0.80, 0.9], [0.84, 1.6], [0.80, 4.6], [0.72, 6.7], [0.76, 6.74], [0.76, 6.92], [0.70, 6.96], [0.76, 7.0], [0.76, 7.16],
            [0.70, 7.2], [0.74, 7.35], [0.84, 7.7], [1.06, 8.2], [1.34, 8.55], [1.38, 8.66], [1.30, 8.72], [0.75, 8.74], [0.75, 9.2],
        ]
        var fine: [SIMD2<Float>] = []
        for (a, b) in zip(coarse, coarse.dropFirst()) {
            let n = max(1, Int(((b.y - a.y) / 0.09).rounded()))
            for j in 0..<n { fine.append(a + (b - a) * Float(j) / Float(n)) }
        }
        fine.append(coarse.last!)
        func petal(_ a: Float) -> Float { abs(sin(a * 8)) }
        let shaft = Solid.turned(fine, sides: 96) { a, y in
            if y > 0.9 && y < 6.7 { return 1 - 0.055 * powf(1 - abs(sin(a * 5)), 2) }
            if y > 7.3 && y < 8.68 { return 1 - 0.05 * powf(1 - petal(a), 2) }
            return 1
        }
        var p = Painted()
        p.add(shaft) { q in
            let a = atan2(q.x, q.z), y = q.y
            let wear = Float(0.8 + 0.4 * Hills.noise(Double(a) * 9, Double(y) * 7))
            if y > 6.72 && y < 7.2 { return paint[Int((y - 6.72) / 0.16) % 3] * wear }
            if y > 7.3 && y < 8.62 { return (y - 7.3) / 1.4 < petal(a) ? paint[Int(a * 8 / .pi + 8) % 3] * wear : stone }
            if y > 0.42 && y < 1.5 && (y - 0.42) / 1.1 < petal(a) * 0.9 + 0.05 { return paint[2] * wear }
            if y > 4.6 && y < 4.95 { return paint[0] * wear }
            if y > 5.05 && y < 5.2 { return paint[1] * wear }
            return stone
        }
        return p
    }

    // MARK: On the river

    static func boat() -> Painted {
        var p = Painted()
        p.add(.capsule(radius: 0.42, length: 4.4), .place([0, 0.1, 0], turn: [0, 0, .pi / 2], size: [0.7, 1, 1]), [0.28, 0.14, 0.06], rough: 0.8)
        p.add(.drum(top: 0.05, foot: 0.07, height: 6.8, sides: 8), .place([0.1, 3.4, 0]), [0.28, 0.14, 0.06], rough: 0.8)
        let sail = Solid.sheet(10, 24) { u, v in
            let w = u * (1 - v * 0.92)
            return [0.1 + w * 3.2, 0.4 + v * 6.2 + w, 0.55 * sin(w * 3.1) * sin(.pi * min(1, v + 0.1))]
        }
        p.add(sail, rough: 1) { q in
            let w = (q.x - 0.1) / 3.2, v = 1 - (q.y - 0.4 - w) / 6.2  // from the top down
            let cloth = SIMD3<Float>(0.65, 0.57, 0.40), red = SIMD3<Float>(0.31, 0.05, 0.02), blue = SIMD3<Float>(0.02, 0.09, 0.16)
            for (y, h, c) in [(Float(0.133), Float(0.078), red), (0.242, 0.023, blue), (0.586, 0.086, red), (0.703, 0.023, blue)] where v > y && v < y + h { return c }
            return cloth
        }
        return p
    }

    // MARK: Palms

    /// A date palm: ringed trunk and drooping feathered fronds, in two meshes.
    static func palm(height h: Float, lean: Float, fronds: Int = 17, seed: Int) -> (trunk: Painted, leaves: Painted) {
        var s = seed * 9301
        func roll() -> Float {
            s = (s * 9301 + 49297) % 233280
            return Float(s) / 233280
        }
        let bark = SIMD3<Float>(0.34, 0.21, 0.12), leaf = SIMD3<Float>(0.13, 0.30, 0.07), tip = SIMD3<Float>(0.42, 0.50, 0.12), rings = 16
        var trunk = Painted()
        for i in 0..<rings {
            let u = (Float(i) + 0.5) / Float(rings), w = 0.24 - 0.1 * u, k = 0.75 + 0.4 * roll()
            trunk.add(.drum(top: 0.8, foot: 1, height: 1, sides: 10), .place([lean * u * u, h * u, 0], turn: [0, 0, -2 * lean * u / h], size: [w, h / Float(rings) * 1.12, w]), bark * k, rough: 0.95)
        }
        // each frond: a bent rib with narrow leaflets on both sides
        var leaves = Painted()
        for f in 0..<fronds {
            let a = Float(f) / Float(fronds) * 6.283 + roll() * 0.4, up = 0.25 + roll() * 0.85, l = 2.6 * (0.8 + roll() * 0.35), dx = cos(a), dz = sin(a)
            func rib(_ u: Float) -> SIMD3<Float> {
                let d = l * sin(u * 1.35) * 0.9, y = l * (up * u - (0.55 + up * 0.75) * u * u)
                return [lean + dx * d, h + y, dz * d]
            }
            var blades = Solid()
            var tones: [Float] = []
            let steps = 22
            for k in 0..<steps {
                let u = (Float(k) + 0.5) / Float(steps), at = rib(u), next = rib(min(u + 0.075, 1.05)), along = next - at
                let long = 0.62 * sin(.pi * min(1, u * 0.86 + 0.12)) * (0.9 + 0.2 * roll())
                for side in [Float(-1), 1] {
                    let across = SIMD3(-dz, 0, dx) * side, end = at + across * long + along * 1.5 - [0, long * 0.42, 0], first = UInt32(blades.positions.count)
                    let n = simd_normalize(simd_cross(along, end - at) * side + [0, 0.02, 0])
                    blades.positions += [at, at + along, end]
                    blades.normals += [n, n, n]
                    blades.indices += [first, first + 1, first + 2]
                    tones += [u, u, u + 0.25]
                }
            }
            var i = 0
            let shade = 0.8 + 0.4 * roll()
            leaves.add(blades, rough: 0.75) { _ in
                defer { i += 1 }
                let t = min(tones[i], 1)
                return mix(leaf, tip, t * (0.5 + 0.5 * t)) * shade
            }
        }
        return (trunk, leaves)
    }

    /// Rushes and long grass at the foot of the palms.
    static func tuft(seed: UInt64) -> Painted {
        var dice = Dice(seed: seed), p = Painted(), blades = Solid(), tones: [Float] = []
        for _ in 0..<90 {
            let a = dice.range(0, 6.28), r = 0.55 * dice.unit().squareRoot(), lean = dice.range(0.1, 0.45), tall = dice.range(0.45, 1.1) * (1.25 - r)
            let out = SIMD3<Float>(cos(a), 0, sin(a)), across = SIMD3<Float>(-sin(a), 0, cos(a)) * 0.035, up = SIMD3<Float>(0, 1, 0)
            let foot = out * r - up * 0.1, end = foot + out * lean + up * tall, first = UInt32(blades.positions.count)
            blades.positions += [foot - across, foot + across, end]
            blades.normals += [SIMD3<Float>](repeating: simd_normalize(out * 0.5 + up * 0.8), count: 3)
            blades.indices += [first, first + 1, first + 2]
            tones += [0, 0, dice.range(0.4, 1)]
        }
        var i = 0
        p.add(blades, rough: 0.8) { _ in
            defer { i += 1 }
            return mix(SIMD3<Float>(0.06, 0.12, 0.03), SIMD3<Float>(0.38, 0.40, 0.12), tones[i])
        }
        return p
    }

    static func obelisk() -> Painted {
        var p = Painted()
        p.add(.drum(top: 0.55, foot: 0.95, height: 12, sides: 4), .place([0, 6.8, 0], turn: [0, .pi / 4, 0]), [0.86, 0.62, 0.45], rough: 0.55)
        p.add(.block(worn: 0.03), .place([0, 0.4, 0], size: [2.4, 0.8, 2.4]), [0.62, 0.46, 0.30], rough: 0.8)
        return p
    }
}
