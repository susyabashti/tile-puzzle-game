import Foundation
import GameCore
import Metal
import simd

/// The six wonders after the pyramid: every shape of the book as a mesh, drawn as often as the wonder needs it.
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
    }

    private let stone, painted, risingStone, risingPainted: MTLRenderPipelineState
    private let stoneShadow, paintedShadow, risingStoneShadow, risingPaintedShadow: MTLRenderPipelineState
    private let maker: Maker
    private let materials: [StoneMaterial]

    /// Makes the meshes on several cores while the rest of the app gets going.
    private final class Maker: @unchecked Sendable {
        private let done = DispatchGroup()
        private var list: [Mesh] = []
        var meshes: [Mesh] {
            done.wait()
            return list
        }
        init(_ device: MTLDevice) {
            DispatchQueue.global(qos: .userInitiated).async(group: done) { [self] in
                guard let book = Wonders.book else { return }
                var out = [Mesh?](repeating: nil, count: book.shapes.count)
                out.withUnsafeMutableBufferPointer { p in
                    let place = UncheckedPointer(p.baseAddress!)
                    DispatchQueue.concurrentPerform(iterations: book.shapes.count) { place.p[$0] = WonderDrawing.mesh(book.shapes[$0], in: book.data, device) }
                }
                list = out.compactMap { $0 }
            }
        }
    }

    init(_ kit: PipelineKit) throws {
        stone = try kit.scene("stoneVertex", "stoneFragment", blend: .over)
        painted = try kit.scene("paintedVertex", "paintedFragment")
        risingStone = try kit.scene("risingStoneVertex", "stoneFragment", blend: .over)
        risingPainted = try kit.scene("risingPaintedVertex", "paintedFragment")
        stoneShadow = try kit.shadow("stoneShadow")
        paintedShadow = try kit.shadow("paintedShadow")
        risingStoneShadow = try kit.shadow("risingStoneShadow")
        risingPaintedShadow = try kit.shadow("risingPaintedShadow")
        maker = Maker(kit.device)
        materials = (Wonders.book?.stuffs ?? []).map { StoneMaterial.cut(scale: $0.scale, bump: $0.bump, dust: $0.dust, rough: $0.roughness, tone: $0.tone, pits: $0.pits) }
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

    // MARK: Drawing

    func load(_ s: WonderScene, _ arena: Arena) -> Load {
        Load(runs: (s.standing + s.yard).map { Load.Run(shape: $0.shape, stuff: $0.stuff, isRising: $0.isRising, offset: arena.push($0.instances), count: $0.instances.count) })
    }

    func draw(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, quarry: Carving) {
        guard !load.runs.isEmpty else { return }
        let meshes = maker.meshes
        e.set(quarry)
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

    func shadow(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer) {
        guard !load.runs.isEmpty else { return }
        let meshes = maker.meshes
        for (pipeline, isStone, isRising) in [(stoneShadow, true, false), (paintedShadow, false, false), (risingStoneShadow, true, true), (risingPaintedShadow, false, true)] {
            e.setRenderPipelineState(pipeline)
            for r in load.runs where r.isRising == isRising && (r.stuff != nil) == isStone { e.draw(meshes[r.shape], memory, at: r.offset, count: r.count) }
        }
    }
}
