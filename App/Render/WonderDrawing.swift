import Foundation
import GameCore
import Metal
import simd

/// The shapes of the wonder that can be seen, as meshes, and the land around it. All others stay in the file, however many
/// wonders there are.
final class WonderShapes {
    let materials: [StoneMaterial]
    private let device: MTLDevice
    /// By their number in the book. Buildings also have a plainer one, for shadows and for the golden outline of what comes next.
    private var meshes: [Mesh?] = [], plain: [Mesh?] = []
    private var place = Wonder.giza
    private var land: Country?

    init(_ device: MTLDevice) {
        self.device = device
        materials = (Wonders.book?.stuffs ?? []).map { StoneMaterial.cut(scale: $0.scale, bump: $0.bump, dust: $0.dust, rough: $0.roughness, tone: $0.tone, pits: $0.pits) }
    }

    subscript(_ shape: Int) -> Mesh { meshes[shape]! }
    func plain(_ shape: Int) -> Mesh { plain[shape] ?? meshes[shape]! }

    /// Goes to a wonder, and gives back the land around it; nothing for Giza, whose land is drawn elsewhere. The way there leads through
    /// darkness, so nobody sees the picture wait while the shapes are made on several cores.
    func country(_ w: Wonder) -> Country? {
        guard w != place || meshes.isEmpty else { return land }
        (place, land, meshes, plain) = (w, nil, [], [])
        guard let book = Wonders.book else { return nil }
        let wanted = Self.shapes(of: w, in: book), cells = Quality.isHeld ? Self.cells(of: w, in: book) : []
        var out = [(mesh: Mesh, plain: Mesh?)?](repeating: nil, count: book.shapes.count), around: Country?
        out.withUnsafeMutableBufferPointer { p in
            withUnsafeMutablePointer(to: &around) { q in
                let shape = UncheckedPointer(p.baseAddress!), land = UncheckedPointer(q), device = device
                DispatchQueue.concurrentPerform(iterations: wanted.count + 1) { i in
                    guard i > 0 else { land.p.pointee = book.region(w).map { Country($0, in: book, device) }; return }
                    let n = wanted[i - 1], s = book.shapes[n]
                    shape.p[n] = s.isBuilt ? Self.built(s, in: book, device) : (Self.mesh(s, in: book.data, cell: cells.isEmpty ? nil : cells[n], device), nil)
                }
            }
        }
        (land, meshes, plain) = (around, out.map { $0?.mesh }, out.map { $0?.plain })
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

    /// How close together points may be in each shape before nobody can tell them apart on a phone or tablet: a share of a pixel where it stands
    /// largest and nearest. Olympia alone has more than a million triangles on the land around it, and Ephesus as many in its temple.
    static func cells(of w: Wonder, in book: WonderBook) -> [SIMD3<Float>] {
        var out = [SIMD3<Float>](repeating: SIMD3(repeating: .infinity), count: book.shapes.count)
        func use(_ shape: Int, _ size: SIMD3<Float>, _ cell: Float) { out[shape] = simd_min(out[shape], cell / simd_max(simd_abs(size), SIMD3(repeating: 1e-3))) }
        for (i, s) in book.shapes.enumerated() where WonderModel.partNames.contains(s.name) { use(i, .one, Quality.nearCell) }
        if let r = book.region(w) {
            for p in r.close { use(p.shape, p.size, Quality.nearCell) }
            for p in r.away { use(p.shape, p.size, Quality.awayCell) }
            for s in r.ships { use(s.shape, SIMD3(repeating: s.size), Quality.awayCell) }
        }
        return out
    }

    /// A building goes to the graphics chip just as it lies in the file, as many points of it as this device draws.
    static func built(_ s: WonderBook.Shape, in book: WonderBook, _ device: MTLDevice) -> (mesh: Mesh, plain: Mesh) {
        book.buildings.withUnsafeBytes { file in
            let fine = s.levels[Quality.building], size = s.high - s.low
            func buffer(_ from: Int, _ bytes: Int) -> MTLBuffer { device.makeBuffer(bytes: file.baseAddress! + from, length: max(bytes, 4), options: .storageModeShared)! }
            let points = buffer(s.places, fine.points * WonderBook.pointSize)
            func mesh(_ l: WonderBook.Level) -> Mesh {
                Mesh(vertices: points, indices: buffer(l.indices, l.corners * (l.hasWideIndices ? 4 : 2)), count: l.corners, hasNarrowIndices: !l.hasWideIndices, box: [s.low.x, s.low.y, s.low.z, size.x, size.y, size.z])
            }
            let first = mesh(fine)
            return (first, Quality.buildingShadow == Quality.building ? first : mesh(s.levels[Quality.buildingShadow]))
        }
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

/// The wonders, and what stands by the board there. The pyramid's own stones and its ramp are drawn in SiteDrawing.
final class WonderDrawing {
    struct Load {
        fileprivate struct Run {
            /// A building's shape, one with colours of its own, or stone; and whether all of it is there.
            enum Form: Int { case built, rising, painted, stone }
            var form: Form
            var shape: Int
            var stuff: Int?
            var offset: Int
            var count: Int
        }
        fileprivate var runs: [Run] = []
        fileprivate var ghosts: [Run] = []
    }

    private let stone, painted, built, risingBuilt, ghost, ghostDepth: MTLRenderPipelineState
    private let stoneShadow, paintedShadow, builtShadow, risingBuiltShadow: MTLRenderPipelineState
    private let shapes: WonderShapes
    private let isBuilt: [Bool]
    /// The last frame's list, whose memory is filled again.
    private var last = Load()

    init(_ kit: PipelineKit, _ shapes: WonderShapes) throws {
        self.shapes = shapes
        isBuilt = Wonders.book?.shapes.map(\.isBuilt) ?? []
        stone = try kit.scene("stoneVertex", "stoneFragment")
        painted = try kit.scene("paintedVertex", "paintedFragment")
        built = try kit.scene("builtVertex", "builtFragment")
        risingBuilt = try kit.scene("risingBuiltVertex", "builtFragment")
        ghost = try kit.scene("ghostBuiltVertex", "ghostFragment", blend: .over)
        ghostDepth = try kit.scene("ghostBuiltVertex", "ghostFragment", blend: .hidden)
        stoneShadow = try kit.shadow("stoneShadow")
        paintedShadow = try kit.shadow("paintedShadow")
        builtShadow = try kit.shadow("builtShadow")
        risingBuiltShadow = try kit.shadow("risingBuiltShadow")
    }

    // MARK: Drawing

    func load(_ s: WonderScene, _ arena: Arena) -> Load {
        func run(_ r: WonderScene.Run) -> Load.Run {
            Load.Run(form: isBuilt[r.shape] ? (r.isRising ? .rising : .built) : r.stuff == nil ? .painted : .stone, shape: r.shape, stuff: r.stuff, offset: arena.push(r.instances), count: r.instances.count)
        }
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
        for (depth, pipeline) in [(solid, ghostDepth), (readOnly, ghost)] {
            e.setDepthStencilState(depth)
            e.setRenderPipelineState(pipeline)
            for r in load.ghosts { e.draw(shapes.plain(r.shape), memory, at: r.offset, count: r.count) }
        }
    }

    func draw(_ load: Load, by country: Country?, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, quarry: Carving) {
        guard !load.runs.isEmpty else { return }
        e.set(quarry)
        func set(_ stuff: Int) {
            var m = shapes.materials[stuff]
            e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
        }
        e.setRenderPipelineState(stone)
        for r in country?.close ?? [] {
            guard let stuff = r.stuff else { continue }
            set(stuff)
            e.draw(shapes[r.shape], r.memory, count: r.count)
        }
        for r in load.runs where r.form == .stone {
            set(r.stuff!)
            e.draw(shapes[r.shape], memory, at: r.offset, count: r.count)
        }
        e.setRenderPipelineState(painted)
        for r in country?.close ?? [] where r.stuff == nil { e.draw(shapes[r.shape], r.memory, count: r.count) }
        for (form, pipeline) in [(Load.Run.Form.painted, painted), (.built, built), (.rising, risingBuilt)] {
            e.setRenderPipelineState(pipeline)
            for r in load.runs where r.form == form { e.draw(shapes[r.shape], memory, at: r.offset, count: r.count) }
        }
    }

    func shadow(_ load: Load, by country: Country?, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer) {
        guard !load.runs.isEmpty else { return }
        for isStone in [true, false] {
            e.setRenderPipelineState(isStone ? stoneShadow : paintedShadow)
            for r in country?.close ?? [] where (r.stuff != nil) == isStone { e.draw(shapes[r.shape], r.memory, count: r.count) }
        }
        for (form, pipeline) in [(Load.Run.Form.stone, stoneShadow), (.painted, paintedShadow), (.built, builtShadow), (.rising, risingBuiltShadow)] {
            e.setRenderPipelineState(pipeline)
            for r in load.runs where r.form == form { e.draw(shapes.plain(r.shape), memory, at: r.offset, count: r.count) }
        }
    }
}
