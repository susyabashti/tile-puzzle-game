import Foundation
import GameCore
import Metal
import simd

/// Draws the people: one sculpted body in several levels of detail, bent by everyone's own bones.
final class Crowd {
    /// Everybody in one frame. `bones` holds all skeletons one after the other.
    struct Load {
        var bones = 0
        var groups: [(detail: Int, people: Int, count: Int)] = []
        var tools: [(tool: Crew.Tool, at: Int, count: Int)] = []
    }

    private let vertices: MTLBuffer
    private let indices: MTLBuffer
    private var details: [(first: Int, count: Int)] = []
    private let tools: [Crew.Tool: Mesh]
    private let body, bodyShadow, painted, paintedShadow: MTLRenderPipelineState

    init(_ kit: PipelineKit) throws {
        guard let url = Bundle.main.url(forResource: "Worker", withExtension: "mesh") else { throw CocoaError(.fileNoSuchFile) }
        let data = try Data(contentsOf: url)
        func word(_ i: Int) -> Int { data.withUnsafeBytes { Int($0.loadUnaligned(fromByteOffset: i * 4, as: UInt32.self)) } }
        let points = word(0), levels = word(1), head = 8 + levels * 4
        var first = 0
        for i in 0..<levels {
            details.append((first, word(2 + i)))
            first += word(2 + i)
        }
        vertices = data.withUnsafeBytes { kit.device.makeBuffer(bytes: $0.baseAddress! + head, length: points * 20, options: .storageModeShared)! }
        indices = data.withUnsafeBytes { kit.device.makeBuffer(bytes: $0.baseAddress! + head + points * 20, length: first * 2, options: .storageModeShared)! }
        tools = [
            .staff: Props.staff().mesh(kit.device), .chisel: Props.chisel().mesh(kit.device),
            .mallet: Props.mallet().mesh(kit.device), .sign: Props.sign().mesh(kit.device),
            .stretcher: Props.stretcher().mesh(kit.device),
        ]
        body = try kit.scene("bodyVertex", "bodyFragment")
        bodyShadow = try kit.shadow("bodyShadow")
        painted = try kit.scene("paintedVertex", "paintedFragment")
        paintedShadow = try kit.shadow("paintedShadow")
    }

    func load(_ scene: Scene, _ arena: Arena) -> Load {
        var out = Load()
        guard !scene.people.isEmpty else { return out }
        out.bones = arena.push(scene.bones)
        // far away people need fewer triangles
        let near = scene.people.filter { $0.isNear }.map { $0.data }, far = scene.people.filter { !$0.isNear }.map { $0.data }
        if !near.isEmpty { out.groups.append((1, arena.push(near), near.count)) }
        if !far.isEmpty { out.groups.append((2, arena.push(far), far.count)) }
        for (tool, list) in scene.tools where !list.isEmpty { out.tools.append((tool, arena.push(list), list.count)) }
        return out
    }

    /// Bodies, then tools. For a shadow map every body gets simpler.
    func draw(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, shadow: Bool = false) {
        guard !load.groups.isEmpty else { return }
        e.setRenderPipelineState(shadow ? bodyShadow : body)
        e.setVertexBuffer(vertices, offset: 0, index: 0)
        e.setVertexBuffer(memory, offset: load.bones, index: 3)
        for g in load.groups {
            let d = details[min(g.detail + (shadow ? 1 : 0), details.count - 1)]
            e.setVertexBuffer(memory, offset: g.people, index: 1)
            e.drawIndexedPrimitives(type: .triangle, indexCount: d.count, indexType: .uint16, indexBuffer: indices, indexBufferOffset: d.first * 2, instanceCount: g.count)
        }
        e.setRenderPipelineState(shadow ? paintedShadow : painted)
        for t in load.tools { e.draw(tools[t.tool]!, memory, at: t.at, count: t.count) }
    }
}
