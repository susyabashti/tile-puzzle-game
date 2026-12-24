import Metal
import simd

extension simd_float4x4 {
    /// Size first, then turn, then place.
    static func place(_ at: SIMD3<Float>, turn: SIMD3<Float> = .zero, size: SIMD3<Float> = .one) -> simd_float4x4 {
        .translation(at) * .tilt(turn) * .scale(size)
    }
    /// Turned about y, then tipped about the new x, then rolled about the new z.
    static func yawed(_ yaw: Float, pitch: Float = 0, roll: Float = 0) -> simd_float4x4 {
        .rotation(simd_quatf(angle: yaw, axis: [0, 1, 0]) * simd_quatf(angle: pitch, axis: [1, 0, 0]) * simd_quatf(angle: roll, axis: [0, 0, 1]))
    }
}

// Simple solids to put things together from. All stand on or around the y axis.
extension Solid {
    /// A drum along y with closed ends, its middle at the origin. A top of zero makes a cone.
    static func drum(top: Float, foot: Float, height h: Float, sides: Int = 16) -> Solid {
        var s = Solid(sides, 1) { u, v in
            let a = u * 2 * .pi, r = foot + (top - foot) * v, lean = (foot - top) / h
            return ([sin(a) * r, (v - 0.5) * h, cos(a) * r], simd_normalize([sin(a), lean, cos(a)]))
        }
        for (r, y) in [(top, h / 2), (foot, -h / 2)] where r > 0 {
            let first = UInt32(s.positions.count)
            s.positions.append([0, y, 0])
            s.normals.append([0, y > 0 ? 1 : -1, 0])
            for i in 0...sides {
                let a = Float(i) / Float(sides) * 2 * .pi
                s.positions.append([sin(a) * r, y, cos(a) * r])
                s.normals.append([0, y > 0 ? 1 : -1, 0])
            }
            for i in 0..<UInt32(sides) { s.indices += [first, first + 1 + i, first + 2 + i] }
        }
        return s
    }
    /// A round bar bent into a ring in the plane of x and y.
    static func ring(radius R: Float, bar r: Float, arc: Float = 2 * .pi, around: Int = 24, sides: Int = 8) -> Solid {
        Solid(around, sides) { u, v in
            let a = u * arc, b = v * 2 * .pi, n = SIMD3(cos(a) * cos(b), sin(a) * cos(b), sin(b))
            return (SIMD3(cos(a) * R, sin(a) * R, 0) + n * r, n)
        }
    }
    /// An outline of (radius, height) turned about y. `shape` may press flutes or petals into it.
    static func turned(_ outline: [SIMD2<Float>], sides: Int, shape: (_ angle: Float, _ height: Float) -> Float = { _, _ in 1 }) -> Solid {
        var s = Solid(sides, outline.count - 1) { u, v in
            let p = outline[Int((v * Float(outline.count - 1)).rounded())], a = u * 2 * .pi, r = p.x * shape(a, p.y)
            return ([sin(a) * r, p.y, cos(a) * r], .zero)
        }
        s.smoothNormals()
        return s
    }
    /// Four flat sides that meet in a point. The base lies at y = 0.
    static func pyramid(half b: Float, height h: Float) -> Solid {
        var s = Solid()
        for i in 0..<4 {
            let turn = simd_quatf(angle: Float(i) * .pi / 2, axis: [0, 1, 0]), n = turn.act(simd_normalize([0, b, h])), first = UInt32(s.positions.count)
            for p in [SIMD3<Float>(-b, 0, b), SIMD3(b, 0, b), SIMD3(0, h, 0)] {
                s.positions.append(turn.act(p))
                s.normals.append(n)
            }
            s.indices += [first, first + 1, first + 2]
        }
        return s
    }
    /// A round-ended bar along y, its middle at the origin.
    static func capsule(radius: Float, length: Float) -> Solid {
        var s = Solid.rod(length: length, radius: radius)
        let up = simd_quatf(angle: .pi / 2, axis: [0, 0, 1])
        s.positions = s.positions.map(up.act)
        s.normals = s.normals.map(up.act)
        return s
    }
    /// Any surface over two parameters, 0...1 each, shaded smoothly.
    static func sheet(_ nu: Int, _ nv: Int, _ point: (Float, Float) -> SIMD3<Float>) -> Solid {
        var s = Solid(nu, nv) { (point($0, $1), .zero) }
        s.smoothNormals()
        return s
    }

    /// Normals from the triangles around each point; points in the same place share one.
    mutating func smoothNormals() {
        struct Key: Hashable { let x, y, z: Int32 }
        func key(_ p: SIMD3<Float>) -> Key { Key(x: Int32((p.x * 4096).rounded()), y: Int32((p.y * 4096).rounded()), z: Int32((p.z * 4096).rounded())) }
        var sum: [Key: SIMD3<Float>] = [:]
        for t in stride(from: 0, to: indices.count, by: 3) {
            let i = [indices[t], indices[t + 1], indices[t + 2]].map(Int.init), a = positions[i[0]], b = positions[i[1]], c = positions[i[2]]
            let n = simd_cross(b - a, c - a)
            for k in i { sum[key(positions[k]), default: .zero] += n }
        }
        normals = positions.map { let n = sum[key($0)] ?? .zero, l = simd_length(n); return l > 1e-12 ? n / l : [0, 1, 0] }
    }
}

/// Several solids in one mesh, each with its own colour and finish.
struct Painted {
    private var data: [Float] = []
    private var indices: [UInt32] = []

    mutating func add(_ s: Solid, _ m: simd_float4x4, _ colour: SIMD3<Float>, rough: Float = 0.85, metal: Float = 0) {
        add(s, m, rough: rough, metal: metal) { _ in colour }
    }
    mutating func add(_ s: Solid, _ colour: SIMD3<Float>, rough: Float = 0.85, metal: Float = 0) {
        add(s, matrix_identity_float4x4, rough: rough, metal: metal) { _ in colour }
    }
    mutating func add(_ s: Solid, _ m: simd_float4x4 = matrix_identity_float4x4, rough: Float = 0.85, metal: Float = 0, colour: (SIMD3<Float>) -> SIMD3<Float>) {
        let first = UInt32(data.count / 11)
        let straight = simd_float3x3(SIMD3(m.columns.0.x, m.columns.0.y, m.columns.0.z), SIMD3(m.columns.1.x, m.columns.1.y, m.columns.1.z), SIMD3(m.columns.2.x, m.columns.2.y, m.columns.2.z)).inverse.transpose
        for (p, n) in zip(s.positions, s.normals) {
            let q = m * SIMD4(p, 1), k = simd_normalize(straight * n), c = colour(p)
            data += [q.x, q.y, q.z, k.x, k.y, k.z, c.x, c.y, c.z, rough, metal]
        }
        indices += s.indices.map { $0 + first }
    }
    /// A straight bar between two points.
    mutating func bar(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ r: Float = 0.075, _ colour: SIMD3<Float>, rough: Float = 0.85) {
        let turn = simd_quatf(from: [0, 1, 0], to: simd_normalize(b - a))
        add(.drum(top: r * 0.85, foot: r, height: simd_distance(a, b), sides: 10), .translation((a + b) / 2) * .rotation(turn), colour, rough: rough)
    }
    func mesh(_ device: MTLDevice) -> Mesh { Mesh(vertices: device.buffer(data), indices: device.buffer(indices), count: indices.count) }
}
