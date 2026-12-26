import Foundation
import GameCore
import Metal
import simd

/// Every shape of the book as a mesh, and the countries put together from them. They are made on several cores while the rest of
/// the app gets going.
final class WonderShapes: @unchecked Sendable {
    let materials: [StoneMaterial]
    private let done = DispatchGroup()
    private var list: [Mesh] = []
    private var lands: [Wonder: Country] = [:]
    var meshes: [Mesh] {
        done.wait()
        return list
    }
    /// The land around a wonder; nothing for Giza, which has its own.
    func country(_ w: Wonder) -> Country? {
        guard w != .giza else { return nil }
        done.wait()
        return lands[w]
    }

    init(_ device: MTLDevice) {
        materials = (Wonders.book?.stuffs ?? []).map { StoneMaterial.cut(scale: $0.scale, bump: $0.bump, dust: $0.dust, rough: $0.roughness, tone: $0.tone, pits: $0.pits) }
        DispatchQueue.global(qos: .userInitiated).async(group: done) { [self] in
            guard let book = Wonders.book else { return }
            let wonders = Wonder.allCases, n = book.shapes.count
            var out = [Mesh?](repeating: nil, count: n), places = [Country?](repeating: nil, count: wonders.count)
            out.withUnsafeMutableBufferPointer { p in
                places.withUnsafeMutableBufferPointer { q in
                    let shape = UncheckedPointer(p.baseAddress!), land = UncheckedPointer(q.baseAddress!)
                    DispatchQueue.concurrentPerform(iterations: n + wonders.count) { i in
                        if i < wonders.count {
                            land.p[i] = book.region(wonders[i]).map { Country($0, in: book, device) }
                        } else {
                            shape.p[i - wonders.count] = Self.mesh(book.shapes[i - wonders.count], in: book.data, device)
                        }
                    }
                }
            }
            list = out.compactMap { $0 }
            for (w, land) in zip(wonders, places) { lands[w] = land }
        }
    }

    /// Places come as shares of the shape's own box, colours as square roots, everything in a byte or two.
    private static func mesh(_ s: WonderBook.Shape, in data: Data, _ device: MTLDevice) -> Mesh {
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
        let meshes = shapes.meshes
        for (depth, stone, painted) in [(solid, ghostStoneDepth, ghostPaintedDepth), (readOnly, ghostStone, ghostPainted)] {
            e.setDepthStencilState(depth)
            for isStone in [true, false] {
                e.setRenderPipelineState(isStone ? stone : painted)
                for r in load.ghosts where (r.stuff != nil) == isStone { e.draw(meshes[r.shape], memory, at: r.offset, count: r.count) }
            }
        }
    }

    func draw(_ load: Load, by country: Country?, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, quarry: Carving) {
        guard !load.runs.isEmpty else { return }
        let meshes = shapes.meshes, materials = shapes.materials
        e.set(quarry)
        if let country {
            e.setRenderPipelineState(stone)
            for r in country.close {
                guard let stuff = r.stuff else { continue }
                var m = materials[stuff]
                e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
                e.draw(meshes[r.shape], r.memory, count: r.count)
            }
            e.setRenderPipelineState(painted)
            for r in country.close where r.stuff == nil { e.draw(meshes[r.shape], r.memory, count: r.count) }
        }
        for isRising in [false, true] {
            e.setRenderPipelineState(isRising ? risingStone : stone)
            for r in load.runs where r.isRising == isRising {
                guard let stuff = r.stuff else { continue }
                var m = materials[stuff]
                e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
                e.draw(meshes[r.shape], memory, at: r.offset, count: r.count)
            }
            e.setRenderPipelineState(isRising ? risingPainted : painted)
            for r in load.runs where r.isRising == isRising && r.stuff == nil { e.draw(meshes[r.shape], memory, at: r.offset, count: r.count) }
        }
    }

    func shadow(_ load: Load, by country: Country?, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer) {
        guard !load.runs.isEmpty else { return }
        let meshes = shapes.meshes
        if let country {
            for isStone in [true, false] {
                e.setRenderPipelineState(isStone ? stoneShadow : paintedShadow)
                for r in country.close where (r.stuff != nil) == isStone { e.draw(meshes[r.shape], r.memory, count: r.count) }
            }
        }
        for (pipeline, isStone, isRising) in [(stoneShadow, true, false), (paintedShadow, false, false), (risingStoneShadow, true, true), (risingPaintedShadow, false, true)] {
            e.setRenderPipelineState(pipeline)
            for r in load.runs where r.isRising == isRising && (r.stuff != nil) == isStone { e.draw(meshes[r.shape], memory, at: r.offset, count: r.count) }
        }
    }
}
