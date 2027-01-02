import GameCore
import Metal
import simd

struct Mesh {
    let vertices: MTLBuffer
    let indices: MTLBuffer
    let count: Int
    var first = 0
    var hasNarrowIndices = false
    /// For a building, whose points are shares of the box around it: its lowest corner and its size.
    var box: [Float] = []
}

/// A flat outline, filled with triangles, with walls around it. Faces sit at z = 1 and the shader lifts them to
/// their carved height; the foot of the walls sits at z = 0.
struct Outline {
    var positions: [SIMD3<Float>] = []
    var normals: [SIMD3<Float>] = []
    var walls: [Float] = []
    var indices: [UInt32] = []

    mutating func add(_ p: SIMD3<Float>, _ n: SIMD3<Float>, wall: Bool) -> UInt32 {
        positions.append(p)
        normals.append(n)
        walls.append(wall ? 1 : 0)
        return UInt32(positions.count - 1)
    }

    /// Marching squares over a distance field that is negative inside.
    init(from low: SIMD2<Float>, to high: SIMD2<Float>, cells nx: Int, _ ny: Int, field: (Float, Float) -> Float) {
        let dx = (high.x - low.x) / Float(nx), dy = (high.y - low.y) / Float(ny), w = nx + 1
        var value = [Float](repeating: 0, count: w * (ny + 1))
        for j in 0...ny {
            for i in 0...nx {
                let v = field(low.x + Float(i) * dx, low.y + Float(j) * dy)
                value[j * w + i] = abs(v) < 1e-5 ? -1e-5 : v
            }
        }
        var corners = [Int32](repeating: -1, count: w * (ny + 1)), across = corners, upward = corners
        func corner(_ i: Int, _ j: Int) -> UInt32 {
            let k = j * w + i
            if corners[k] < 0 { corners[k] = Int32(add(SIMD3(low.x + Float(i) * dx, low.y + Float(j) * dy, 1), [0, 0, 1], wall: false)) }
            return UInt32(corners[k])
        }
        var edges: [(UInt32, UInt32)] = []
        for j in 0..<ny {
            for i in 0..<nx {
                let c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)], v = c.map { value[$0.1 * w + $0.0] }
                if v.allSatisfy({ $0 > 0 }) { continue }
                var poly: [UInt32] = []
                var leaving: UInt32?, entering: UInt32?
                for k in 0..<4 {
                    let a = c[k], b = c[(k + 1) % 4], va = v[k], vb = v[(k + 1) % 4]
                    if va < 0 { poly.append(corner(a.0, a.1)) }
                    guard (va < 0) != (vb < 0) else { continue }
                    let t = va / (va - vb), flat = a.1 == b.1, key = min(a.1, b.1) * w + min(a.0, b.0)
                    var q = flat ? across[key] : upward[key]
                    if q < 0 {
                        let x = low.x + (Float(a.0) + Float(b.0 - a.0) * t) * dx, y = low.y + (Float(a.1) + Float(b.1 - a.1) * t) * dy
                        q = Int32(add(SIMD3(x, y, 1), [0, 0, 1], wall: false))
                        if flat { across[key] = q } else { upward[key] = q }
                    }
                    poly.append(UInt32(q))
                    if va < 0 {
                        leaving = UInt32(q)
                    } else if let l = leaving {
                        edges.append((l, UInt32(q)))
                        leaving = nil
                    } else {
                        entering = UInt32(q)
                    }
                }
                if let l = leaving, let e = entering { edges.append((l, e)) }
                if poly.count > 2 { for k in 2..<poly.count { indices += [poly[0], poly[k - 1], poly[k]] } }
            }
        }
        buildWalls(edges)
    }

    /// The same with a flat back, for a plate that comes off the board and can be seen from all sides.
    func backed() -> Outline {
        var out = self, behind: [UInt32: UInt32] = [:]
        for t in stride(from: 0, to: indices.count, by: 3) where indices[t..<t + 3].allSatisfy({ walls[Int($0)] == 0 }) {
            for i in [indices[t], indices[t + 2], indices[t + 1]] {
                if behind[i] == nil { behind[i] = out.add(SIMD3(positions[Int(i)].x, positions[Int(i)].y, 0), [0, 0, -1], wall: true) }
                out.indices.append(behind[i]!)
            }
        }
        return out
    }

    /// One convex piece of a broken plate: a face, a back and rough sides.
    init(convex ring: [SIMD2<Float>]) {
        let middle = ring.reduce(SIMD2<Float>.zero, +) / Float(ring.count)
        var inner: [[UInt32]] = []
        for k in [Float(0), 0.5, 1] {  // two rings, so the face can follow the carving
            inner.append(ring.map { p in
                let q = middle + (p - middle) * max(k, 0.001)
                return add(SIMD3(q, 1), [0, 0, 1], wall: false)
            })
        }
        let n = ring.count
        for r in 0..<2 {
            for i in 0..<n {
                let j = (i + 1) % n, a = inner[r][i], b = inner[r][j], c = inner[r + 1][i], d = inner[r + 1][j]
                indices += [a, c, d, a, d, b]
            }
        }
        for i in 0..<n {  // every side is its own flat break
            let p = ring[i], q = ring[(i + 1) % n], d = simd_normalize(q - p), out = SIMD3(d.y, -d.x, 0)
            let a = add(SIMD3(p, 1), out, wall: true), b = add(SIMD3(q, 1), out, wall: true)
            let c = add(SIMD3(p, 0), out, wall: true), e = add(SIMD3(q, 0), out, wall: true)
            indices += [a, c, e, a, e, b]
        }
        let back = ring.map { add(SIMD3($0, 0), [0, 0, -1], wall: true) }
        for i in 2..<n { indices += [back[0], back[i], back[i - 1]] }
    }

    private mutating func buildWalls(_ edges: [(UInt32, UInt32)]) {
        var normal: [UInt32: SIMD2<Float>] = [:]
        for (a, b) in edges {
            let p = positions[Int(a)], q = positions[Int(b)], d = SIMD2(q.x - p.x, q.y - p.y), l = max(simd_length(d), 1e-9)
            for k in [a, b] { normal[k, default: .zero] += SIMD2(d.y, -d.x) / l }
        }
        var wall: [UInt32: (UInt32, UInt32)] = [:]
        for (k, n) in normal.sorted(by: { $0.key < $1.key }) {
            let m = SIMD3(simd_normalize(n), 0), p = positions[Int(k)]
            wall[k] = (add(p, m, wall: true), add(SIMD3(p.x, p.y, 0), m, wall: true))
        }
        for (a, b) in edges {
            let (a1, a0) = wall[a]!, (b1, b0) = wall[b]!
            indices += [a1, a0, b1, b1, a0, b0]
        }
    }

    func mesh(_ device: MTLDevice) -> Mesh {
        var v: [Float] = []
        v.reserveCapacity(positions.count * 7)
        for i in positions.indices {
            let p = positions[i], n = normals[i]
            v += [p.x, p.y, p.z, n.x, n.y, n.z, walls[i]]
        }
        return Mesh(vertices: device.buffer(v), indices: device.buffer(indices), count: indices.count)
    }
}

func roundedBox(_ x: Float, _ y: Float, _ hx: Float, _ hy: Float, _ r: Float) -> Float {
    let a = abs(x) - hx + r, b = abs(y) - hy + r
    return min(max(a, b), 0) + (max(a, 0) * max(a, 0) + max(b, 0) * max(b, 0)).squareRoot() - r
}

/// The temple frame seen from the front: jambs, cornice and sill around the opening for the board.
func templeOutline(_ x: Float, _ y: Float) -> Float {
    let cove = 0.32 * clamp((5.2 - y) / 0.5)
    let body = roundedBox(x, y - 0.1, 4.98, 5.2, 0.06), cornice = roundedBox(x, y - 5.02, 5.34 - cove, 0.40, 0.06), sill = roundedBox(x, y + 4.86, 5.30, 0.52, 0.07)
    return max(min(body, cornice, sill), -roundedBox(x, y, 4.06, 4.06, 0.05))
}

extension MTLDevice {
    func buffer<T>(_ list: [T]) -> MTLBuffer {
        list.withUnsafeBytes { bytes in
            bytes.isEmpty ? makeBuffer(length: 16, options: .storageModeShared)! : makeBuffer(bytes: bytes.baseAddress!, length: bytes.count, options: .storageModeShared)!
        }
    }
}

/// Plain solids: position and normal, nothing else.
struct Solid {
    var positions: [SIMD3<Float>] = []
    var normals: [SIMD3<Float>] = []
    var indices: [UInt32] = []

    func mesh(_ device: MTLDevice) -> Mesh {
        var v: [Float] = []
        for (p, n) in zip(positions, normals) { v += [p.x, p.y, p.z, n.x, n.y, n.z] }
        return Mesh(vertices: device.buffer(v), indices: device.buffer(indices), count: indices.count)
    }

    init() {}

    /// A grid wrapped over a surface given by two parameters.
    init(_ nu: Int, _ nv: Int, _ point: (Float, Float) -> (SIMD3<Float>, SIMD3<Float>)) {
        for j in 0...nv {
            for i in 0...nu {
                let (p, n) = point(Float(i) / Float(nu), Float(j) / Float(nv))
                positions.append(p)
                normals.append(n)
            }
        }
        let w = UInt32(nu + 1)
        for j in 0..<UInt32(nv) {
            for i in 0..<UInt32(nu) {
                let a = j * w + i
                indices += [a, a + 1, a + w, a + 1, a + w + 1, a + w]
            }
        }
    }
    static func sphere() -> Solid {
        Solid(48, 28) { u, v in
            let a = u * 2 * .pi, e = (v - 0.5) * .pi, n = SIMD3(cos(a) * cos(e), sin(e), -sin(a) * cos(e))
            return (n, n)
        }
    }
    /// A rod with round ends, lying along x.
    static func rod(length: Float, radius r: Float) -> Solid {
        Solid(48, 60) { u, v in
            let a = u * 2 * .pi, total = length + .pi * r, s = v * total - .pi * r / 2
            var x = min(max(s, 0), length) - length / 2, k: Float = 1, nx: Float = 0
            if s < 0 { let e = s / r; nx = sin(e); k = cos(e); x += nx * r }
            if s > length { let e = (s - length) / r; nx = sin(e); k = cos(e); x += nx * r }
            let n = SIMD3(nx, -sin(a) * k, cos(a) * k)
            return (SIMD3(x, n.y * r, n.z * r), n)
        }
    }
    /// A unit cube with softly worn edges.
    static func block(worn r: Float) -> Solid {
        var s = Solid()
        let k = 0.5 - r, steps: [Float] = [-0.5, -k - r * 0.3, -k, k, k + r * 0.3, 0.5]
        for axis in 0..<3 {
            for side in [Float(-1), 1] {
                let base = UInt32(s.positions.count), u = (axis + 1) % 3, v = (axis + 2) % 3
                for a in steps {
                    for b in steps {
                        var p = SIMD3<Float>.zero
                        p[axis] = 0.5 * side
                        p[u] = a
                        p[v] = b
                        let c = simd_clamp(p, SIMD3(repeating: -k), SIMD3(repeating: k)), n = simd_normalize(p - c)
                        s.positions.append(c + n * r)
                        s.normals.append(n)
                    }
                }
                let w = UInt32(steps.count)
                for i in 0..<w - 1 {
                    for j in 0..<w - 1 {
                        let q = base + i * w + j
                        s.indices += side > 0 ? [q, q + w, q + w + 1, q, q + w + 1, q + 1] : [q, q + w + 1, q + w, q, q + 1, q + w + 1]
                    }
                }
            }
        }
        return s
    }
    /// A broken lump with flat faces.
    static func chip(seed: UInt64) -> Solid {
        var dice = Dice(seed: seed)
        var s = Solid(6, 4) { u, v in
            let a = u * 2 * .pi, e = (v - 0.5) * .pi
            return (SIMD3(cos(a) * cos(e), sin(e), -sin(a) * cos(e)), .zero)
        }
        var push: [Int: Float] = [:]
        for i in s.positions.indices {
            let p = s.positions[i], key = Int((p.x * 7).rounded()) * 10_000 + Int((p.y * 7).rounded()) * 100 + Int((p.z * 7).rounded())
            let k = push[key] ?? dice.range(0.62, 1.12)
            push[key] = k
            s.positions[i] = p * k
        }
        var flat = Solid()
        for t in stride(from: 0, to: s.indices.count, by: 3) {
            let p = (0..<3).map { s.positions[Int(s.indices[t + $0])] }, n = simd_cross(p[1] - p[0], p[2] - p[0])
            guard simd_length(n) > 1e-5 else { continue }
            for q in p {
                flat.indices.append(UInt32(flat.positions.count))
                flat.positions.append(q)
                flat.normals.append(simd_normalize(n))
            }
        }
        return flat
    }
}

/// A way for one plate to break: straight cracks between scattered points.
struct Fracture {
    struct Piece {
        let ring: [SIMD2<Float>]
        let centre: SIMD2<Float>
        let half: SIMD2<Float>
        let area: Float
    }
    let pieces: [Piece]

    init(seed: UInt64, half h: Float, pieces count: Int) {
        var dice = Dice(seed: seed)
        var points: [SIMD2<Float>] = []
        while points.count < count {  // closer together near the middle, where the blow lands
            let a = dice.range(0, 2 * .pi), r = h * 1.25 * powf(dice.unit(), 0.72), p = SIMD2(cos(a) * r, sin(a) * r)
            if abs(p.x) < h, abs(p.y) < h, points.allSatisfy({ simd_distance($0, p) > h * 0.24 }) { points.append(p) }
        }
        pieces = points.map { p in
            var ring = [SIMD2(-h, -h), SIMD2(h, -h), SIMD2(h, h), SIMD2(-h, h)]
            for q in points where q != p {
                let n = q - p, limit = simd_dot((p + q) / 2, n)
                var next: [SIMD2<Float>] = []
                for i in ring.indices {
                    let a = ring[i], b = ring[(i + 1) % ring.count], da = simd_dot(a, n) - limit, db = simd_dot(b, n) - limit
                    if da <= 0 { next.append(a) }
                    if (da < 0) != (db < 0) { next.append(a + (b - a) * (da / (da - db))) }
                }
                ring = next
            }
            var area: Float = 0, c = SIMD2<Float>.zero
            for i in ring.indices {
                let a = ring[i], b = ring[(i + 1) % ring.count], k = a.x * b.y - a.y * b.x
                area += k / 2
                c += (a + b) * k / 6
            }
            c /= area
            let far = ring.reduce(SIMD2<Float>.zero) { simd_max($0, simd_abs($1 - c)) }
            return Piece(ring: ring, centre: c, half: far * 0.86, area: area)
        }
    }
}
