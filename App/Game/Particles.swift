import simd

struct Particle {
    /// Each has its shape in Particles.metal, in the same order. From `lotus` to `star` they are the signs that runes leave behind.
    enum Kind: Float { case glow = 0, dust, spark, flame, ring, glint, petal, lotus, sun, wings, moon, eye, ankh, star, ray, arc, cell }

    var kind = Kind.glow
    var at: SIMD3<Float>
    var velocity = SIMD3<Float>.zero
    var gravity: Float = 0
    var drag: Float = 0
    var size: Float = 0.2
    /// The size it grows or shrinks to over its life.
    var endSize: Float?
    var angle: Float = 0
    var turning: Float = 0
    var aspect: Float = 1
    var colour: SIMD3<Float> = .one
    var opacity: Float = 1
    var life: Float = 1
    var fadeIn: Float = 0.08
    var delay: Float = 0
    var alongPath = false
    var steady = false
    var ground: Float?
    var age: Float = 0
    var seed = Float.random(in: 0..<1)
}

struct Particles {
    private(set) var list: [Particle] = []
    static let most = 4000

    mutating func add(_ p: Particle) { if list.count < Self.most { list.append(p) } }

    mutating func update(_ dt: Float) {
        var n = 0
        for i in list.indices {  // in place: whatever is left moves up
            var p = list[i]
            if p.delay > 0 {
                p.delay -= dt
            } else {
                p.age += dt
                if p.age >= p.life { continue }
                p.velocity *= exp(-p.drag * dt)
                p.velocity.y -= p.gravity * dt
                p.at += p.velocity * dt
                p.angle += p.turning * dt
                if let g = p.ground, p.at.y < g {
                    p.at.y = g
                    p.velocity.y *= -0.3
                    p.velocity.x *= 0.6
                    p.velocity.z *= 0.6
                }
            }
            list[n] = p
            n += 1
        }
        list.removeLast(list.count - n)
    }

    func show(in out: inout [ParticleData]) {
        for p in list where p.delay <= 0 {
            let u = p.age / p.life, size = p.endSize.map { p.size + ($0 - p.size) * (1 - (1 - u) * (1 - u)) } ?? p.size
            let fade = p.steady ? 1 : min(1, p.age / p.fadeIn) * powf(1 - u, p.kind == .spark ? 0.8 : 1.3)
            let angle = p.alongPath ? atan2(p.velocity.y, p.velocity.x) : p.angle
            out.append(ParticleData(
                positionSize: SIMD4(p.at, size), colour: SIMD4(p.colour, p.opacity * fade), shape: SIMD4(p.kind.rawValue + min(u, 0.99), angle, p.aspect, p.seed)))
        }
    }
}

extension [Chip] {
    mutating func update(_ dt: Float) {
        var n = 0
        for i in indices {
            var c = self[i]
            guard c.update(dt) else { continue }
            self[n] = c
            n += 1
        }
        removeLast(count - n)
    }
}

/// Small broken pieces: they fly, spin, bounce once or twice and are gone.
struct Chip {
    var at: SIMD3<Float>
    var velocity: SIMD3<Float>
    var axis = simd_normalize(SIMD3<Float>.random(in: -1...1) + 0.001)
    var angle = Float.random(in: 0..<6.28)
    var spin = Float.random(in: 5...16)
    var size: SIMD3<Float>
    var colour: SIMD3<Float>
    var metal: Float = 0
    var roughness: Float = 0.9
    var glow: Float = 0
    var life: Float = 1.6
    var age: Float = 0

    mutating func update(_ dt: Float) -> Bool {
        age += dt
        velocity.y -= 17 * dt
        velocity *= exp(-0.25 * dt)
        at += velocity * dt
        angle += spin * dt
        if at.y < Place.ground + size.y * 0.6, velocity.y < 0 {
            at.y = Place.ground + size.y * 0.6
            velocity = SIMD3(velocity.x * 0.55, -velocity.y * 0.32, velocity.z * 0.55)
            spin *= 0.45
        }
        return age < life
    }
    var instance: InstanceData {
        let u = age / life, k = 1 - u * u * u * u
        var i = InstanceData(.placed(at, .rotation(simd_quatf(angle: angle, axis: axis)), size * max(k, 0.01)), tint: colour)
        i.effect = SIMD4(glow * (1 - u), metal, roughness, 1)
        return i
    }
}
