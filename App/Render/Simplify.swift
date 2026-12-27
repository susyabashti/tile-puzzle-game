import simd

/// Makes a shape plainer: points closer together than a pixel become one, and triangles that are left without a surface go.
///
/// All points of about one colour in one cell of a grid move to their middle, so windows stay on their walls and no gap opens wider
/// than a cell. Those whose normals look different ways keep a vertex each, or every edge would turn round. The grid is a flat table of keys that is asked at the place a key
/// falls on and then the next ones; it has room for twice as many as there can be.
struct Simplify {
    /// `wide`: values to a vertex; place, normal and perhaps colour come first, and whatever follows the normal is averaged. `cell`: how large a cell is, along each axis.
    static func merge(_ vertices: [Float], wide: Int, _ indices: [UInt32], cell: SIMD3<Float>) -> (vertices: [Float], indices: [UInt32]) {
        let points = vertices.count / wide
        guard cell.min() > 0, points > 0 else { return (vertices, indices) }
        var cells = Table(room: points), corners = Table(room: points)
        var middles: [SIMD4<Float>] = []  // the sum of the places in a cell, and how many
        var out: [Float] = [], shares: [Float] = [], cellOf: [UInt32] = []
        var to = [UInt32](repeating: 0, count: points)
        vertices.withUnsafeBufferPointer { v in
            for i in 0..<points {
                let at = v.baseAddress! + i * wide, p = SIMD3(at[0], at[1], at[2]), n = SIMD3(at[3], at[4], at[5])
                // 18 bits for each direction hold 262,144 cells, and a shape is no larger than some thousand. Then 6 for the colour,
                // two for each part of it, and 3 that say where the normal looks
                let q = SIMD3<Int32>((p / cell).rounded(.down)) &+ (1 << 17)
                var key = UInt64(UInt32(bitPattern: q.x) & 0x3_FFFF) | UInt64(UInt32(bitPattern: q.y) & 0x3_FFFF) << 18 | UInt64(UInt32(bitPattern: q.z) & 0x3_FFFF) << 36
                if wide >= 9 { for j in 0..<3 { key |= UInt64(min(max(at[6 + j], 0).squareRoot() * 4, 3)) << (54 + 2 * j) } }
                let c = cells.number(of: key), a = simd_abs(n)
                if c == middles.count { middles.append(.zero) }
                middles[c] += SIMD4(p, 1)
                let axis = a.x > a.y ? (a.x > a.z ? 0 : 2) : (a.y > a.z ? 1 : 2), side = UInt64(axis * 2 + (n[axis] < 0 ? 1 : 0))
                let k = corners.number(of: key | side << 60)
                if k == shares.count {
                    shares.append(0)
                    cellOf.append(UInt32(c))
                    out.append(contentsOf: repeatElement(0, count: wide))
                }
                shares[k] += 1
                for j in 3..<wide { out[k * wide + j] += at[j] }
                to[i] = UInt32(k)
            }
        }
        for k in shares.indices {
            let m = middles[Int(cellOf[k])], n = simd_normalize(SIMD3(out[k * wide + 3], out[k * wide + 4], out[k * wide + 5]) + 1e-9)
            for j in 0..<3 {
                out[k * wide + j] = m[j] / m.w
                out[k * wide + 3 + j] = n[j]
            }
            for j in 6..<max(wide, 6) { out[k * wide + j] /= shares[k] }
        }
        var left: [UInt32] = []
        left.reserveCapacity(indices.count / 2)
        for t in stride(from: 0, to: indices.count, by: 3) {
            let a = to[Int(indices[t])], b = to[Int(indices[t + 1])], c = to[Int(indices[t + 2])]
            let i = cellOf[Int(a)], j = cellOf[Int(b)], k = cellOf[Int(c)]
            if i != j, j != k, k != i { left += [a, b, c] }
        }
        return (out, left)
    }

    /// Numbers keys in the order in which they come.
    private struct Table {
        private static let empty = UInt64.max
        private var keys: [UInt64], numbers: [UInt32]
        private let mask: Int
        private var count = 0

        init(room: Int) {
            var size = 16
            while size < room * 2 { size *= 2 }
            (keys, numbers, mask) = (Array(repeating: Self.empty, count: size), Array(repeating: 0, count: size), size - 1)
        }
        mutating func number(of key: UInt64) -> Int {
            var i = Int(truncatingIfNeeded: (key &* 0x9E37_79B9_7F4A_7C15) >> 32) & mask
            while keys[i] != key {
                if keys[i] == Self.empty {
                    (keys[i], numbers[i]) = (key, UInt32(count))
                    count += 1
                    return count - 1
                }
                i = (i + 1) & mask
            }
            return Int(numbers[i])
        }
    }
}
