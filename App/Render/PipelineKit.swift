import Metal

/// Makes the pipelines that every part of the renderer needs.
struct PipelineKit {
    /// `hidden` leaves nothing but depth.
    enum Blend { case none, over, hidden }

    let device: MTLDevice
    let library: MTLLibrary

    func function(_ name: String, ground: Bool = false) throws -> MTLFunction {
        let c = MTLFunctionConstantValues()
        var g = ground
        c.setConstantValue(&g, type: .bool, index: 0)
        var isLight = Quality.isLight
        c.setConstantValue(&isLight, type: .bool, index: 1)
        var spares = Quality.spares.reduce(UInt32(0)) { $0 | $1.bit }
        c.setConstantValue(&spares, type: .uint, index: 2)
        return try library.makeFunction(name: name, constantValues: c)
    }

    func render(_ v: String, _ f: String, _ format: MTLPixelFormat, samples: Int = 1, depth: Bool = false, blend: Blend = .none, ground: Bool = false) throws -> MTLRenderPipelineState {
        let d = MTLRenderPipelineDescriptor()
        d.label = f
        d.vertexFunction = try function(v)
        d.fragmentFunction = try function(f, ground: ground)
        d.rasterSampleCount = samples
        let a = d.colorAttachments[0]!
        a.pixelFormat = format
        if blend == .over {
            a.isBlendingEnabled = true
            a.sourceRGBBlendFactor = .one
            a.sourceAlphaBlendFactor = .one
            a.destinationRGBBlendFactor = .oneMinusSourceAlpha
            a.destinationAlphaBlendFactor = .oneMinusSourceAlpha
        }
        if blend == .hidden { a.writeMask = [] }
        if depth { d.depthAttachmentPixelFormat = .depth32Float }
        return try device.makeRenderPipelineState(descriptor: d)
    }
    /// Something that stands in the scene: multisampled, in high range, with depth.
    func scene(_ v: String, _ f: String, blend: Blend = .none, ground: Bool = false) throws -> MTLRenderPipelineState {
        try render(v, f, Quality.picture, samples: Quality.samples, depth: true, blend: blend, ground: ground)
    }
    func shadow(_ v: String) throws -> MTLRenderPipelineState {
        let d = MTLRenderPipelineDescriptor()
        d.label = v
        d.vertexFunction = try function(v)
        d.depthAttachmentPixelFormat = Quality.shadowFormat
        return try device.makeRenderPipelineState(descriptor: d)
    }
    func compute(_ name: String) throws -> MTLComputePipelineState {
        try device.makeComputePipelineState(function: function(name))
    }
}

/// Memory for the numbers of one frame, handed out piece by piece.
final class Arena {
    let buffer: MTLBuffer
    private var used = 0

    init(_ device: MTLDevice, bytes: Int) { buffer = device.makeBuffer(length: bytes, options: .storageModeShared)! }

    func reset() { used = 0 }
    func push<T>(_ list: [T]) -> Int {
        let start = take(MemoryLayout<T>.stride * list.count)
        list.withUnsafeBytes { if let p = $0.baseAddress { (buffer.contents() + start).copyMemory(from: p, byteCount: $0.count) } }
        return start
    }
    /// Things that are only made as they are written.
    func push<L: Collection>(each list: L) -> Int {
        let (at, place) = room(for: list.count, L.Element.self)
        for (i, e) in list.enumerated() { (place + i).initialize(to: e) }
        return at
    }
    /// Room for so many, to be written in place.
    func room<T>(for count: Int, _ type: T.Type) -> (at: Int, list: UnsafeMutablePointer<T>) {
        let start = take(MemoryLayout<T>.stride * count)
        return (start, (buffer.contents() + start).bindMemory(to: type, capacity: count))
    }
    private func take(_ bytes: Int) -> Int {
        let start = (used + 255) & ~255
        precondition(start + bytes <= buffer.length, "frame arena is full")
        used = start + bytes
        return start
    }
    func push<T>(_ value: T) -> Int {
        let (at, one) = room(for: 1, T.self)
        one.initialize(to: value)
        return at
    }
}

extension MTLRenderCommandEncoder {
    /// Draws copies of a mesh; `memory` holds one `InstanceData` for each, starting at `offset`.
    func draw(_ mesh: Mesh, _ memory: MTLBuffer, at offset: Int = 0, count: Int = 1) {
        guard count > 0 else { return }
        setVertexBuffer(mesh.vertices, offset: 0, index: 0)
        setVertexBuffer(memory, offset: offset, index: 1)
        drawIndexedPrimitives(type: .triangle, indexCount: mesh.count, indexType: .uint32, indexBuffer: mesh.indices, indexBufferOffset: 0, instanceCount: count)
    }
    func set(_ surface: Carving) {
        setFragmentTexture(surface.relief, index: 0)
        setFragmentTexture(surface.colour, index: 1)
        setFragmentTexture(surface.finish, index: 2)
    }
}
