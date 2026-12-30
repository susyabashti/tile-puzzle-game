import Foundation
import GameCore
import Metal
import simd

/// The land around one of the six wonders after the pyramid, ready to be drawn.
final class Country {
    struct Run {
        let shape: Int
        /// Which stone; nothing when the shape has its own colours.
        let stuff: Int?
        let memory: MTLBuffer
        let count: Int
    }
    /// Places and normals of the ground, and beside them what covers it: grass, rock, fields.
    let land: Mesh
    let covers: MTLBuffer
    /// By the board, out on the land, and the lamps in the windows.
    let close, away: [Run]
    let lamps: MTLBuffer
    let lampCount: Int
    private let region: WonderRegion
    let look: CountryUniforms

    init(_ region: WonderRegion, in book: WonderBook, _ device: MTLDevice) {
        self.region = region
        (land, covers) = Self.ground(region, book.data, device)
        close = Self.runs(region.close, book, device)
        away = Self.runs(region.away, book, device)
        lampCount = region.lamps.count
        lamps = device.buffer(region.lamps.map { SIMD4($0.at + [0, Place.ground, 0], $0.strength) })
        var u = CountryUniforms()
        u.soil = region.soil
        u.darkGrass = region.darkGrass
        u.lightGrass = region.lightGrass
        u.rock = region.rock
        u.sand = region.sand
        u.level = Place.ground + region.level
        u.surf = region.surf
        look = u
    }

    // MARK: Light

    /// The dust of the place, how its paving differs from that of Giza, and how green and how combed the ground behind the board is.
    var dust: SIMD3<Float> { mix(region.soil, region.sand, 0.25) * 0.97 }
    var paving: SIMD3<Float> {
        let k = dust / Country.gizaDust
        return simd_clamp(k, SIMD3(repeating: 0.75), SIMD3(repeating: 1.25))
    }
    var meadow: SIMD4<Float> { SIMD4(mix(region.darkGrass, region.lightGrass, 0.45), region.meadow) }
    var ripples: Float { region.ripples }
    static let gizaDust = SIMD3<Float>(0.62, 0.44, 0.27)
    /// The sand round Giza: gold rather than brown.
    static let gizaSand = SIMD3<Float>(0.71, 0.54, 0.31)

    /// Where the water lies and what colour it has.
    func fill(_ u: inout FarUniforms) {
        u.sea = SIMD4(region.sea.left, region.sea.right, region.sea.back, region.sea.front)
        u.waterTint = region.water
        u.waterLevel = Place.ground + region.level
    }

    // MARK: Ships

    /// Everything that sails, one run for each kind of ship.
    func fleet(_ time: Float) -> [(shape: Int, instances: [InstanceData])] {
        var out: [(shape: Int, instances: [InstanceData])] = []
        for s in region.ships {
            let now = s.place(after: time), bob = 0.05 * sin(time * 0.9 + s.at.x), roll = 0.014 * sin(time * 0.7 + s.at.x)
            let it = InstanceData(.place([now.x, Place.ground + s.at.y + 0.06 + bob, s.at.z], turn: [roll, now.turn, roll * 0.6], size: SIMD3(repeating: s.size)))
            if let i = out.firstIndex(where: { $0.shape == s.shape }) { out[i].instances.append(it) } else { out.append((s.shape, [it])) }
        }
        return out
    }

    // MARK: Making it

    private static func ground(_ r: WonderRegion, _ data: Data, _ device: MTLDevice) -> (Mesh, MTLBuffer) {
        let nu = r.across + 1, nv = r.down + 1, points = nu * nv
        let dx = (r.right - r.left) / Float(r.across), dz = (r.back - r.front) / Float(r.down)
        var heights = [Float](repeating: 0, count: points), covers = [SIMD4<UInt8>](repeating: .zero, count: points)
        data.withUnsafeBytes { file in
            for i in 0..<points {
                heights[i] = r.low + (r.high - r.low) * Float(file.loadUnaligned(fromByteOffset: r.heights + i * 2, as: UInt16.self)) / 65_535
                let at = r.covers + i * 3
                covers[i] = SIMD4(file[at], file[at + 1], file[at + 2], 255)
            }
        }
        var vertices = [Float]()
        vertices.reserveCapacity(points * 6)
        for j in 0..<nv {
            for i in 0..<nu {
                func height(_ i: Int, _ j: Int) -> Float { heights[min(max(j, 0), nv - 1) * nu + min(max(i, 0), nu - 1)] }
                let along = (height(i + 1, j) - height(i - 1, j)) / (2 * dx), away = (height(i, j + 1) - height(i, j - 1)) / (2 * dz)
                let n = simd_normalize(SIMD3<Float>(-along, 1, -away))
                vertices.append(r.left + Float(i) * dx)
                vertices.append(Place.ground + height(i, j))
                vertices.append(r.front + Float(j) * dz)
                vertices.append(n.x)
                vertices.append(n.y)
                vertices.append(n.z)
            }
        }
        var indices = [UInt32]()
        let step = r.across % Quality.landStep == 0 && r.down % Quality.landStep == 0 ? Quality.landStep : 1
        indices.reserveCapacity(r.across * r.down * 6 / (step * step))
        for j in stride(from: 0, to: r.down, by: step) {
            for i in stride(from: 0, to: r.across, by: step) {
                let a = UInt32(j * nu + i), b = a + UInt32(step), c = a + UInt32(nu * step), d = c + UInt32(step)
                indices.append(contentsOf: [a, b, c, b, d, c])
            }
        }
        return (Mesh(vertices: device.buffer(vertices), indices: device.buffer(indices), count: indices.count), device.buffer(covers))
    }

    /// What the wind can bend.
    private static let isGreen: Set<String> = ["palm", "palm2", "oak", "oak2", "oliveFar", "umbrella", "umbrella2", "spire", "spire2", "grass", "reeds"]

    private static func runs(_ pieces: [WonderRegion.Piece], _ book: WonderBook, _ device: MTLDevice) -> [Run] {
        struct Key: Hashable { let shape, stuff: Int }
        var order: [Key] = [], lists: [Key: [InstanceData]] = [:]
        for p in pieces {
            let k = Key(shape: p.shape, stuff: p.stuff ?? -1), t = WonderPlan.Piece.turned(p.turn), name = book.shapes[p.shape].name
            let place = simd_float4x4.translation(p.at + [0, Place.ground, 0]) * .rotation(simd_quatf(vector: SIMD4(t.v, t.w))) * .scale(p.size)
            var one = InstanceData(place, vary: p.vary, tint: p.tint)
            if isGreen.contains(name) { one.effect.y = p.size.y * p.size.y * (name == "grass" || name == "reeds" ? 9 : 2) }
            if lists[k] == nil { order.append(k) }
            lists[k, default: []].append(one)
        }
        return order.map { k in
            let list = lists[k]!
            return Run(shape: k.shape, stuff: k.stuff < 0 ? nil : k.stuff, memory: device.buffer(list), count: list.count)
        }
    }
}
