import Foundation
import GameCore
import Metal
import simd

/// A carved surface: its shape, its colour and its finish, ready to be lit.
struct Carving {
    let relief: MTLTexture   // normal, height, occlusion
    let colour: MTLTexture
    let finish: MTLTexture   // roughness, metal, glass
    let domain: Float
    /// The level of detail at which one texel is about as big as one step of the mesh.
    let displacementLod: Float
    /// How many of the finest levels are not there.
    let dropped: Int
}

/// Carves every surface on the GPU, once, when the game starts.
final class Baker {
    enum Kind: Int32 { case keystone = 7, slab, floor, frame, paving, quarry }

    private let device: MTLDevice
    private let queue: MTLCommandQueue
    private let height, occlusion, colour, detail, room, prefilter, driftNoise: MTLComputePipelineState
    private let blank: MTLTexture
    /// Where a surface lies while it is being carved. The next one of the same size may lie there as well, since the GPU does one after the other.
    private struct Bench { let size: Int, rough, relief, colour, finish: MTLTexture }
    private var bench: Bench?
    private var last: MTLCommandBuffer?

    init(device: MTLDevice, library: MTLLibrary, queue: MTLCommandQueue) throws {
        self.device = device
        self.queue = queue
        func make(_ name: String) throws -> MTLComputePipelineState { try device.makeComputePipelineState(function: library.makeFunction(name: name)!) }
        height = try make("bakeHeight")
        occlusion = try make("bakeOcclusion")
        colour = try make("bakeColour")
        detail = try make("bakeDetail")
        room = try make("paintRoom")
        prefilter = try make("prefilterEnvironment")
        driftNoise = try make("bakeDrift")
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false)
        blank = device.makeTexture(descriptor: d)!
        blank.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: [UInt8(0), 0, 0, 255], bytesPerRow: 4)
    }

    private func texture(_ size: Int, _ format: MTLPixelFormat, mips: Bool) -> MTLTexture {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: size, height: size, mipmapped: mips)
        d.usage = [.shaderRead, .shaderWrite]
        d.storageMode = .private
        return device.makeTexture(descriptor: d)!
    }

    /// Waits until the bench is free and clears it, so that two large surfaces never need their room at the same time.
    func tidy() {
        last?.waitUntilCompleted()
        (last, bench) = (nil, nil)
    }
    private func bench(_ size: Int) -> Bench {
        if let b = bench, b.size == size { return b }
        tidy()
        let b = Bench(
            size: size, rough: texture(size, .rgba16Float, mips: false), relief: texture(size, .rgba16Float, mips: true), colour: texture(size, .rgba8Unorm, mips: true),
            finish: texture(size, .rgba8Unorm, mips: true))
        bench = b
        return b
    }
    /// Copies what was carved to where it will stay: without its finest levels, if so wanted, and where only shaders look at it.
    /// The GPU keeps such a texture compressed and reads less memory for it.
    private func keep(_ textures: [MTLTexture], dropping n: Int = 0, _ c: MTLCommandBuffer, in places: [MTLTexture]) {
        let b = c.makeBlitCommandEncoder()!
        for (from, to) in zip(textures, places) {
            b.copy(from: from, sourceSlice: 0, sourceLevel: n, to: to, destinationSlice: 0, destinationLevel: 0, sliceCount: 1, levelCount: to.mipmapLevelCount)
            b.optimizeContentsForGPUAccess(texture: to)
        }
        b.endEncoding()
    }
    private func place(for t: MTLTexture, dropping n: Int = 0) -> MTLTexture {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: t.pixelFormat, width: t.width >> n, height: t.height >> n, mipmapped: true)
        d.usage = .shaderRead
        d.storageMode = .private
        d.squeeze(on: device)
        return device.makeTexture(descriptor: d)!
    }

    /// Carves a surface with `size` texels along each side and keeps it without the `dropped` finest levels.
    func carve(kind: Int32, size: Int, domain: Float = 1, seed: Float = 0, glyph: MTLTexture? = nil, ink: MTLTexture? = nil, dropping dropped: Int = 0) -> Carving {
        var u = BakeUniforms()
        u.kind = kind
        u.domain = domain
        u.seed = seed
        u.pixel = 1 / Float(size)
        u.glyphSize = Float(Glyph.size)
        u.inkSize = Float(ink?.width ?? 1)
        let b = bench(size), carved = [b.relief, b.colour, b.finish], kept = carved.map { place(for: $0, dropping: dropped) }
        submit { [self, u] c in
            let e = c.makeComputeCommandEncoder()!
            withUnsafeBytes(of: u) { e.setBytes($0.baseAddress!, length: MemoryLayout<BakeUniforms>.stride, index: 0) }
            run(e, height, [glyph ?? blank, ink ?? blank, b.rough], size, size)
            run(e, occlusion, [b.rough, b.relief], size, size)
            run(e, colour, [glyph ?? blank, ink ?? blank, b.colour, b.finish], size, size)
            e.endEncoding()
            finishMips(c, carved)
            keep(carved, dropping: dropped, c, in: kept)
        }
        return Carving(relief: kept[0], colour: kept[1], finish: kept[2], domain: domain, displacementLod: log2(Float(size) / (domain > 2 ? 224 : 64)) - Float(dropped) + Quality.smoother, dropped: dropped)
    }

    /// Close-up grain: stone in one texture, metal in the other.
    func grain(size: Int) -> (stone: MTLTexture, metal: MTLTexture) {
        var u = BakeUniforms()
        u.domain = 2
        u.pixel = 1 / Float(size)
        let made = [texture(size, .rgba8Unorm, mips: true), texture(size, .rgba8Unorm, mips: true)], kept = made.map { place(for: $0) }
        submit { [self, u] c in
            let e = c.makeComputeCommandEncoder()!
            withUnsafeBytes(of: u) { e.setBytes($0.baseAddress!, length: MemoryLayout<BakeUniforms>.stride, index: 0) }
            run(e, detail, made, size, size)
            e.endEncoding()
            finishMips(c, made)
            keep(made, c, in: kept)
        }
        return (kept[0], kept[1])
    }

    /// Wide, slow noise for sand and dust.
    func drift(size: Int = 1024) -> MTLTexture {
        let t = texture(size, .r16Float, mips: true), kept = place(for: t)
        submit { [self] c in
            let e = c.makeComputeCommandEncoder()!
            run(e, driftNoise, [t], size, size)
            e.endEncoding()
            finishMips(c, [t])
            keep([t], c, in: [kept])
        }
        return kept
    }

    func texture(glyph: Glyph) -> MTLTexture {
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: Glyph.size, height: Glyph.size, mipmapped: false)
        let t = device.makeTexture(descriptor: d)!
        let half = glyph.fields.map { Float16($0) }
        t.replace(region: MTLRegionMake2D(0, 0, Glyph.size, Glyph.size), mipmapLevel: 0, withBytes: half, bytesPerRow: Glyph.size * 8)
        return t
    }
    func inscription(size: Int) -> MTLTexture {
        let c = Inscription.draw(size: size)
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: size, height: size, mipmapped: false)
        let t = device.makeTexture(descriptor: d)!
        t.replace(region: MTLRegionMake2D(0, 0, size, size), mipmapLevel: 0, withBytes: c.data!, bytesPerRow: size * 4)
        return t
    }

    /// The reflections of every hour, one cube each, blurrier in every mip.
    func reflections(hours: Int, face: Int = Quality.reflections) -> MTLTexture {
        let d = MTLTextureDescriptor()
        d.textureType = .typeCubeArray
        d.pixelFormat = .rgba16Float
        d.width = face
        d.height = face
        d.arrayLength = hours
        d.mipmapLevelCount = 6
        d.usage = [.shaderRead, .shaderWrite, .pixelFormatView]
        d.storageMode = .private
        let cube = device.makeTexture(descriptor: d)!
        let flat = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: 2048, height: 1024, mipmapped: true)
        flat.usage = [.shaderRead, .shaderWrite]
        flat.storageMode = .private
        for hour in 0..<hours {
            let map = device.makeTexture(descriptor: flat)!, mips = d.mipmapLevelCount
            submit { [self] c in
                var h = UInt32(hour)
                let e = c.makeComputeCommandEncoder()!
                e.setBytes(&h, length: 4, index: 0)
                run(e, room, [map], map.width, map.height)
                e.endEncoding()
                finishMips(c, [map])
                let f = c.makeComputeCommandEncoder()!
                for mip in 0..<mips {
                    let size = face >> mip
                    var info = SIMD4<UInt32>(UInt32(size), h, UInt32(mip), UInt32(mips))
                    let view = cube.makeTextureView(pixelFormat: .rgba16Float, textureType: .typeCubeArray, levels: mip..<mip + 1, slices: 0..<hours * 6)!
                    f.setBytes(&info, length: 16, index: 0)
                    run(f, prefilter, [map, view], size, size, 6)
                }
                f.endEncoding()
            }
        }
        return cube
    }

    /// Everything is carved once, so what the GPU could not finish, because it was reset for example, is done again.
    private func submit(tries: Int = 60, _ encode: @escaping (MTLCommandBuffer) -> Void) {
        let c = queue.makeCommandBuffer()!
        encode(c)
        c.addCompletedHandler { [self] c in
            guard let error = c.error else { return }
            print("Carving failed:", error)
            // an app that was sent to the background may not carve, and needs a while to come back
            if tries > 1 { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { [self] in submit(tries: tries - 1, encode) } }
        }
        if tries == 60 { last = c }
        c.commit()
    }
    private func run(_ e: MTLComputeCommandEncoder, _ p: MTLComputePipelineState, _ textures: [MTLTexture], _ w: Int, _ h: Int, _ depth: Int = 1) {
        e.setComputePipelineState(p)
        for (i, t) in textures.enumerated() { e.setTexture(t, index: i) }
        let tw = p.threadExecutionWidth
        e.dispatchThreads(MTLSize(width: w, height: h, depth: depth), threadsPerThreadgroup: MTLSize(width: tw, height: p.maxTotalThreadsPerThreadgroup / tw, depth: 1))
    }
    private func finishMips(_ c: MTLCommandBuffer, _ textures: [MTLTexture]) {
        let b = c.makeBlitCommandEncoder()!
        for t in textures { b.generateMipmaps(for: t) }
        b.endEncoding()
    }
}

/// A tiling block of cloud noise: billows in red, wisps in green.
enum CloudNoise {
    static func make(_ device: MTLDevice, size s: Int = 64) -> MTLTexture {
        var dice = Dice(seed: 7)
        func points(_ n: Int) -> [SIMD3<Float>] { (0..<n * n * n).map { _ in SIMD3(dice.unit(), dice.unit(), dice.unit()) } }
        func values(_ n: Int) -> [Float] { (0..<n * n * n).map { _ in dice.unit() } }
        let cells = [4, 8, 16].map { (n: $0, points: points($0), values: values($0)) }

        func worley(_ p: SIMD3<Float>, _ n: Int, _ list: [SIMD3<Float>]) -> Float {
            let q = p * Float(n), i = SIMD3<Int>(Int(q.x), Int(q.y), Int(q.z))
            var nearest: Float = 9
            for a in -1...1 {
                for b in -1...1 {
                    for c in -1...1 {
                        let x = i.x + a, y = i.y + b, z = i.z + c
                        let o = list[(x + n) % n + n * ((y + n) % n + n * ((z + n) % n))]
                        nearest = min(nearest, simd_length_squared(SIMD3(Float(x), Float(y), Float(z)) + o - q))
                    }
                }
            }
            return 1 - min(1, nearest.squareRoot())
        }
        func value(_ p: SIMD3<Float>, _ n: Int, _ list: [Float]) -> Float {
            let q = p * Float(n), i = SIMD3<Int>(Int(q.x), Int(q.y), Int(q.z)), f = q - SIMD3(Float(i.x), Float(i.y), Float(i.z)), s = f * f * (3 - 2 * f)
            func at(_ a: Int, _ b: Int, _ c: Int) -> Float { list[(i.x + a) % n + n * ((i.y + b) % n + n * ((i.z + c) % n))] }
            func row(_ b: Int, _ c: Int) -> Float { mix(at(0, b, c), at(1, b, c), s.x) }
            return mix(mix(row(0, 0), row(1, 0), s.y), mix(row(0, 1), row(1, 1), s.y), s.z)
        }

        var billows = [Float](repeating: 0, count: s * s * s), wisps = billows
        billows.withUnsafeMutableBufferPointer { b in
            wisps.withUnsafeMutableBufferPointer { w in
                let b = UncheckedPointer(b.baseAddress!), w = UncheckedPointer(w.baseAddress!)
                DispatchQueue.concurrentPerform(iterations: s) { z in
                    for y in 0..<s {
                        for x in 0..<s {
                            let p = (SIMD3(Float(x), Float(y), Float(z)) + 0.5) / Float(s), k = x + s * (y + s * z)
                            let v = value(p, 4, cells[0].values) * 0.55 + value(p, 8, cells[1].values) * 0.3 + value(p, 16, cells[2].values) * 0.15
                            let w1 = worley(p, 4, cells[0].points), w2 = worley(p, 8, cells[1].points), w3 = worley(p, 16, cells[2].points)
                            b.p[k] = v * 0.62 + (w1 * 0.625 + w2 * 0.25 + w3 * 0.125) * 0.62
                            w.p[k] = w2 * 0.5 + w3 * 0.5
                        }
                    }
                }
            }
        }
        // spread the values evenly, so that the cloud cover really is the share of sky that holds cloud
        let order = billows.indices.sorted { billows[$0] < billows[$1] }
        var out = [UInt8](repeating: 0, count: s * s * s * 2)
        for (rank, k) in order.enumerated() { out[k * 2] = UInt8(255 * rank / order.count) }
        for k in wisps.indices { out[k * 2 + 1] = UInt8(clamp(wisps[k]) * 255) }

        let d = MTLTextureDescriptor()
        d.textureType = .type3D
        d.pixelFormat = .rg8Unorm
        d.width = s
        d.height = s
        d.depth = s
        let t = device.makeTexture(descriptor: d)!
        t.replace(region: MTLRegionMake3D(0, 0, 0, s, s, s), mipmapLevel: 0, slice: 0, withBytes: out, bytesPerRow: s * 2, bytesPerImage: s * s * 2)
        return t
    }
}

/// Lets several threads write to different parts of one array.
struct UncheckedPointer<T>: @unchecked Sendable {
    let p: UnsafeMutablePointer<T>
    init(_ p: UnsafeMutablePointer<T>) { self.p = p }
}
