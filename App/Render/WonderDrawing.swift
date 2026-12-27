import Foundation
import GameCore
import Metal
import simd

/// The shapes of the wonder that can be seen, as meshes, and the land around it. All others stay in the file, however many
/// wonders there are.
final class WonderShapes {
    let materials: [StoneMaterial]
    private let device: MTLDevice
    /// By their number in the book.
    private var meshes: [Mesh?] = []
    private var place = Wonder.giza
    private var land: Country?

    init(_ device: MTLDevice) {
        self.device = device
        materials = (Wonders.book?.stuffs ?? []).map { StoneMaterial.cut(scale: $0.scale, bump: $0.bump, dust: $0.dust, rough: $0.roughness, tone: $0.tone, pits: $0.pits) }
    }

    subscript(_ shape: Int) -> Mesh { meshes[shape]! }

    /// Goes to a wonder, and gives back the land around it; nothing for Giza, which has its own. The way there leads through
    /// darkness, so nobody sees the picture wait while the shapes are made on several cores.
    func country(_ w: Wonder) -> Country? {
        guard w != place else { return land }
        (place, land, meshes) = (w, nil, [])
        guard w != .giza, let book = Wonders.book, let region = book.region(w) else { return nil }
        let wanted = Self.shapes(of: w, in: book), cells = Quality.isLight ? Self.cells(of: w, in: book) : []
        var out = [Mesh?](repeating: nil, count: book.shapes.count), around: Country?
        out.withUnsafeMutableBufferPointer { p in
            withUnsafeMutablePointer(to: &around) { q in
                let shape = UncheckedPointer(p.baseAddress!), land = UncheckedPointer(q), device = device
                DispatchQueue.concurrentPerform(iterations: wanted.count + 1) { i in
                    if i == 0 { land.p.pointee = Country(region, in: book, device) } else { shape.p[wanted[i - 1]] = Self.mesh(book.shapes[wanted[i - 1]], in: book.data, cell: cells.isEmpty ? nil : cells[wanted[i - 1]], device) }
                }
            }
        }
        (land, meshes) = (around, out)
        return land
    }
    /// What the wonder is built of, what stands and sails around it, and the yard with its crane. The largest come first, so that
    /// no core is left alone with one at the end.
    private static func shapes(of w: Wonder, in book: WonderBook) -> [Int] {
        var isWanted = book.shapes.map { WonderModel.partNames.contains($0.name) }
        for p in book[w]?.pieces ?? [] { isWanted[p.shape] = true }
        if let r = book.region(w) {
            for p in r.close + r.away { isWanted[p.shape] = true }
            for s in r.ships { isWanted[s.shape] = true }
        }
        return isWanted.indices.filter { isWanted[$0] }.sorted { book.shapes[$0].corners > book.shapes[$1].corners }
    }

    /// How close together points may be in each shape before nobody can tell them apart on a phone: a share of a pixel where it stands
    /// largest and nearest. Olympia alone has more than a million triangles on the land around it, and Ephesus as many in its temple.
    static func cells(of w: Wonder, in book: WonderBook) -> [SIMD3<Float>] {
        var out = [SIMD3<Float>](repeating: SIMD3(repeating: .infinity), count: book.shapes.count)
        func use(_ shape: Int, _ size: SIMD3<Float>, _ cell: Float) { out[shape] = simd_min(out[shape], cell / simd_max(simd_abs(size), SIMD3(repeating: 1e-3))) }
        for (i, s) in book.shapes.enumerated() where WonderModel.partNames.contains(s.name) { use(i, .one, Quality.nearCell) }
        for p in book[w]?.pieces ?? [] { use(p.shape, p.size, Quality.nearCell) }
        if let r = book.region(w) {
            for p in r.close { use(p.shape, p.size, Quality.nearCell) }
            for p in r.away { use(p.shape, p.size, Quality.awayCell) }
            for s in r.ships { use(s.shape, SIMD3(repeating: s.size), Quality.awayCell) }
        }
        return out
    }

    /// Places come as shares of the shape's own box, colours as square roots, everything in a byte or two.
    private static func mesh(_ s: WonderBook.Shape, in data: Data, cell: SIMD3<Float>?, _ device: MTLDevice) -> Mesh {
        data.withUnsafeBytes { file in
            let places = file.baseAddress! + s.places, normals = file.baseAddress! + s.normals, paint = file.baseAddress! + s.paint, corners = file.baseAddress! + s.indices
            let size = s.high - s.low, wide = s.isPainted ? 11 : 6
            let vertices = [Float](unsafeUninitializedCapacity: s.points * wide) { out, count in
                for i in 0..<s.points {
                    let p = SIMD3<Float>(
                        Float(places.loadUnaligned(fromByteOffset: i * 6, as: UInt16.self)), Float(places.loadUnaligned(fromByteOffset: i * 6 + 2, as: UInt16.self)),
                        Float(places.loadUnaligned(fromByteOffset: i * 6 + 4, as: UInt16.self)))
                    let at = s.low + size * (p / 65_535), to = out.baseAddress! + i * wide
                    let n = SIMD3<Float>(
                        Float(normals.load(fromByteOffset: i * 3, as: Int8.self)), Float(normals.load(fromByteOffset: i * 3 + 1, as: Int8.self)),
                        Float(normals.load(fromByteOffset: i * 3 + 2, as: Int8.self))) / 127
                    (to[0], to[1], to[2]) = (at.x, at.y, at.z)
                    (to[3], to[4], to[5]) = (n.x, n.y, n.z)
                    guard s.isPainted else { continue }
                    for k in 0..<5 {
                        let v = Float(paint.load(fromByteOffset: i * 5 + k, as: UInt8.self)) / 255
                        to[6 + k] = k < 3 ? v * v : v
                    }
                }
                count = s.points * wide
            }
            let indices = [UInt32](unsafeUninitializedCapacity: s.corners) { out, count in
                for i in 0..<s.corners {
                    out[i] = s.hasWideIndices ? corners.loadUnaligned(fromByteOffset: i * 4, as: UInt32.self) : UInt32(corners.loadUnaligned(fromByteOffset: i * 2, as: UInt16.self))
                }
                count = s.corners
            }
            if let cell, s.corners > 3_000 {  // a drum of a column or a block has nothing to spare
                let plain = Simplify.merge(vertices, wide: wide, indices, cell: cell)
                return Mesh(vertices: device.buffer(plain.vertices), indices: device.buffer(plain.indices), count: plain.indices.count)
            }
            return Mesh(vertices: device.buffer(vertices), indices: device.buffer(indices), count: s.corners)
        }
    }
}

/// The six wonders after the pyramid, and what stands by the board there.
final class WonderDrawing {
    struct Load {
        fileprivate struct Run {
            var shape: Int
            var stuff: Int?
            var isRising: Bool
            var offset: Int
            var count: Int
        }
        fileprivate var runs: [Run] = []
        fileprivate var ghosts: [Run] = []
    }

    private let stone, painted, risingStone, risingPainted: MTLRenderPipelineState
    private let ghostStone, ghostPainted, ghostStoneDepth, ghostPaintedDepth: MTLRenderPipelineState
    private let stoneShadow, paintedShadow, risingStoneShadow, risingPaintedShadow: MTLRenderPipelineState
    private let shapes: WonderShapes
    /// The last frame's list, whose memory is filled again.
    private var last = Load()

    init(_ kit: PipelineKit, _ shapes: WonderShapes) throws {
        self.shapes = shapes
        stone = try kit.scene("stoneVertex", "stoneFragment", blend: .over)
        painted = try kit.scene("paintedVertex", "paintedFragment")
        risingStone = try kit.scene("risingStoneVertex", "stoneFragment", blend: .over)
        risingPainted = try kit.scene("risingPaintedVertex", "paintedFragment")
        ghostStone = try kit.scene("ghostStoneVertex", "ghostFragment", blend: .over)
        ghostPainted = try kit.scene("ghostPaintedVertex", "ghostFragment", blend: .over)
        ghostStoneDepth = try kit.scene("ghostStoneVertex", "ghostFragment", blend: .hidden)
        ghostPaintedDepth = try kit.scene("ghostPaintedVertex", "ghostFragment", blend: .hidden)
        stoneShadow = try kit.shadow("stoneShadow")
        paintedShadow = try kit.shadow("paintedShadow")
        risingStoneShadow = try kit.shadow("risingStoneShadow")
        risingPaintedShadow = try kit.shadow("risingPaintedShadow")
    }

    // MARK: Drawing

    func load(_ s: WonderScene, _ arena: Arena) -> Load {
        func run(_ r: WonderScene.Run) -> Load.Run { Load.Run(shape: r.shape, stuff: r.stuff, isRising: r.isRising, offset: arena.push(r.instances), count: r.instances.count) }
        last.runs.removeAll(keepingCapacity: true)
        last.ghosts.removeAll(keepingCapacity: true)
        for r in s.standing { last.runs.append(run(r)) }
        for r in s.yard { last.runs.append(run(r)) }
        for r in s.next { last.ghosts.append(run(r)) }
        return last
    }

    /// The next level's work in golden light. Only what lies in front shines, so its depth comes first.
    func drawGhosts(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, solid: MTLDepthStencilState, readOnly: MTLDepthStencilState) {
        guard !load.ghosts.isEmpty else { return }
        for (depth, stone, painted) in [(solid, ghostStoneDepth, ghostPaintedDepth), (readOnly, ghostStone, ghostPainted)] {
            e.setDepthStencilState(depth)
            for isStone in [true, false] {
                e.setRenderPipelineState(isStone ? stone : painted)
                for r in load.ghosts where (r.stuff != nil) == isStone { e.draw(shapes[r.shape], memory, at: r.offset, count: r.count) }
            }
        }
    }

    func draw(_ load: Load, by country: Country?, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, quarry: Carving) {
        guard !load.runs.isEmpty else { return }
        let materials = shapes.materials
        e.set(quarry)
        if let country {
            e.setRenderPipelineState(stone)
            for r in country.close {
                guard let stuff = r.stuff else { continue }
                var m = materials[stuff]
                e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
                e.draw(shapes[r.shape], r.memory, count: r.count)
            }
            e.setRenderPipelineState(painted)
            for r in country.close where r.stuff == nil { e.draw(shapes[r.shape], r.memory, count: r.count) }
        }
        for isRising in [false, true] {
            e.setRenderPipelineState(isRising ? risingStone : stone)
            for r in load.runs where r.isRising == isRising {
                guard let stuff = r.stuff else { continue }
                var m = materials[stuff]
                e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
                e.draw(shapes[r.shape], memory, at: r.offset, count: r.count)
            }
            e.setRenderPipelineState(isRising ? risingPainted : painted)
            for r in load.runs where r.isRising == isRising && r.stuff == nil { e.draw(shapes[r.shape], memory, at: r.offset, count: r.count) }
        }
    }

    func shadow(_ load: Load, by country: Country?, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer) {
        guard !load.runs.isEmpty else { return }
        if let country {
            for isStone in [true, false] {
                e.setRenderPipelineState(isStone ? stoneShadow : paintedShadow)
                for r in country.close where (r.stuff != nil) == isStone { e.draw(shapes[r.shape], r.memory, count: r.count) }
            }
        }
        for (pipeline, isStone, isRising) in [(stoneShadow, true, false), (paintedShadow, false, false), (risingStoneShadow, true, true), (risingPaintedShadow, false, true)] {
            e.setRenderPipelineState(pipeline)
            for r in load.runs where r.isRising == isRising && (r.stuff != nil) == isStone { e.draw(shapes[r.shape], memory, at: r.offset, count: r.count) }
        }
    }
}
