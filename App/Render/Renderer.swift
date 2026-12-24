import GameCore
import Metal
import QuartzCore
import simd

/// Memory for the numbers of one frame, handed out piece by piece.
private final class Arena {
    let buffer: MTLBuffer
    private var used = 0
    init(_ device: MTLDevice, bytes: Int) { buffer = device.makeBuffer(length: bytes, options: .storageModeShared)! }
    func reset() { used = 0 }
    func push<T>(_ list: [T]) -> Int {
        let start = (used + 255) & ~255, bytes = MemoryLayout<T>.stride * list.count
        precondition(start + bytes <= buffer.length, "frame arena is full")
        list.withUnsafeBytes { if let p = $0.baseAddress { (buffer.contents() + start).copyMemory(from: p, byteCount: bytes) } }
        used = start + bytes
        return start
    }
    func push<T>(_ value: T) -> Int { push([value]) }
}

final class Renderer {
    static let framesInFlight = 3

    let device: MTLDevice
    private let queue: MTLCommandQueue
    private let arenas: [Arena]
    private let ready = DispatchSemaphore(value: framesInFlight)
    private var frameIndex = 0

    // carved once at the start
    private var tiles: [Carving] = []
    private var slabs: [Carving] = []
    private var floor, frame, paving, quarry: Carving!
    private var grain: (stone: MTLTexture, metal: MTLTexture)!
    private var reflections: MTLTexture!       // every hour
    private var reflectionsNow: MTLTexture!    // the present one
    private var reflectionMips: [MTLTexture] = []
    private var mixedFor = SIMD3<Float>(-1, -1, -1)
    private var drifts: MTLTexture!
    private let clouds: MTLTexture

    private let plate, keystonePlate, slabPlate, floorPlate, templeMesh, groundMesh, rod, ball, block: Mesh
    private let plateShadow, keystoneShadow, templeShadow: Mesh
    private let chipShapes: [Mesh]
    let fractures: [Fracture]
    private let shardMeshes: [[Mesh]]

    private let carvedPipeline, groundPipeline, stonePipeline, chipPipeline, tubePipeline, gemPipeline: MTLRenderPipelineState
    private let contactPipeline, groundContactPipeline, particlePipeline, backgroundPipeline, blurPipeline, domePipeline, shaftPipeline: MTLRenderPipelineState
    private let carvedShadow, stoneShadow: MTLRenderPipelineState
    private let grade, gradeForFile: MTLRenderPipelineState
    private let bloomDown, bloomUp, shadeFind, shadeSmooth, scatter, march, smoothClouds, mixHours: MTLComputePipelineState
    private let solid, readOnly: MTLDepthStencilState

    // sized with the window
    private var size = SIMD2<Int>.zero
    private var colourMS, depthMS, colour, depth, sky, skyBlurA, skyBlurB, shafts, shadeA, shadeB: MTLTexture!
    private var glow: [MTLTexture] = []
    private let shadowMap, air, haze, cloudsRaw, cloudsSmooth, noInterface: MTLTexture
    private var scattered: Float = 100
    private var cloudBand = 0
    private var cloudsReady = false

    /// How far past paper white the display can go at the moment.
    var headroom: Float = 1
    private(set) var gpuTime: Double = 0
    private let timeLock = NSLock()

    /// Set on measuring runs only.
    var clock: PassClock?

    static let shadowSize = 4096
    private static let hdr = MTLPixelFormat.rgba16Float

    init(device: MTLDevice, output: MTLPixelFormat, progress: (Float) -> Void = { _ in }) throws {
        self.device = device
        queue = device.makeCommandQueue()!
        let library = try device.makeDefaultLibrary(bundle: .main)
        arenas = (0..<Self.framesInFlight).map { _ in Arena(device, bytes: 4 << 20) }

        // ---- pipelines ----
        func function(_ name: String, ground: Bool = false) throws -> MTLFunction {
            let c = MTLFunctionConstantValues()
            var g = ground
            c.setConstantValue(&g, type: .bool, index: 0)
            return try library.makeFunction(name: name, constantValues: c)
        }
        enum Blend { case none, over }
        func pipeline(_ v: String, _ f: String, _ format: MTLPixelFormat, samples: Int = 1, depth: Bool = false, blend: Blend = .none, ground: Bool = false) throws -> MTLRenderPipelineState {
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
            if depth { d.depthAttachmentPixelFormat = .depth32Float }
            return try device.makeRenderPipelineState(descriptor: d)
        }
        func shadow(_ v: String) throws -> MTLRenderPipelineState {
            let d = MTLRenderPipelineDescriptor()
            d.label = v
            d.vertexFunction = try function(v)
            d.depthAttachmentPixelFormat = .depth32Float
            return try device.makeRenderPipelineState(descriptor: d)
        }
        func compute(_ name: String) throws -> MTLComputePipelineState { try device.makeComputePipelineState(function: library.makeFunction(name: name)!) }
        let hdr = Self.hdr
        carvedPipeline = try pipeline("carvedVertex", "carvedFragment", hdr, samples: 4, depth: true)
        groundPipeline = try pipeline("carvedVertex", "carvedFragment", hdr, samples: 4, depth: true, blend: .over, ground: true)
        stonePipeline = try pipeline("stoneVertex", "stoneFragment", hdr, samples: 4, depth: true, blend: .over)
        chipPipeline = try pipeline("stoneVertex", "chipFragment", hdr, samples: 4, depth: true, blend: .over)
        tubePipeline = try pipeline("plainVertex", "tubeFragment", hdr, samples: 4, depth: true)
        gemPipeline = try pipeline("plainVertex", "gemFragment", hdr, samples: 4, depth: true)
        contactPipeline = try pipeline("contactVertex", "contactFragment", hdr, samples: 4, depth: true, blend: .over)
        particlePipeline = try pipeline("particleVertex", "particleFragment", hdr, samples: 4, depth: true, blend: .over)
        groundContactPipeline = try pipeline("groundContactVertex", "contactFragment", hdr, samples: 4, depth: true, blend: .over)
        backgroundPipeline = try pipeline("farVertex", "backgroundFragment", hdr, samples: 4, depth: true)
        shaftPipeline = try pipeline("screenVertex", "shaftFragment", .r16Float)
        blurPipeline = try pipeline("screenVertex", "blurFragment", hdr)
        domePipeline = try pipeline("domeVertex", "domeFragment", hdr)
        grade = try pipeline("screenVertex", "gradeFragment", output)
        gradeForFile = try pipeline("screenVertex", "gradeFragment", .bgra8Unorm_srgb)
        carvedShadow = try shadow("carvedShadow")
        stoneShadow = try shadow("stoneShadow")
        bloomDown = try compute("bloomDown")
        bloomUp = try compute("bloomUp")
        shadeFind = try compute("contactShade")
        shadeSmooth = try compute("contactSmooth")
        scatter = try compute("scatterSky")
        march = try compute("marchClouds")
        smoothClouds = try compute("smoothClouds")
        mixHours = try compute("mixHours")
        func state(_ compare: MTLCompareFunction, write: Bool) -> MTLDepthStencilState {
            let d = MTLDepthStencilDescriptor()
            d.depthCompareFunction = compare
            d.isDepthWriteEnabled = write
            return device.makeDepthStencilState(descriptor: d)!
        }
        solid = state(.less, write: true)
        readOnly = state(.lessEqual, write: false)

        // ---- shapes ----
        func plateMesh(_ h: Float, _ r: Float, _ n: Int) -> Mesh {
            Outline(from: SIMD2(-0.5, -0.5), to: SIMD2(0.5, 0.5), cells: n, n) { roundedBox($0, $1, h, h, r) }.mesh(device)
        }
        plate = plateMesh(0.434, 0.085, 64)
        keystonePlate = plateMesh(0.455, 0.05, 64)
        plateShadow = plateMesh(0.434, 0.085, 20)
        keystoneShadow = plateMesh(0.455, 0.05, 20)
        slabPlate = plateMesh(0.492, 0.03, 32)
        floorPlate = Outline(from: SIMD2(-0.5, -0.5), to: SIMD2(0.5, 0.5), cells: 6, 6) { _, _ in -1 }.mesh(device)
        templeMesh = Outline(from: SIMD2(-6, -6), to: SIMD2(6, 6), cells: 420, 420, field: templeOutline).mesh(device)
        templeShadow = Outline(from: SIMD2(-6, -6), to: SIMD2(6, 6), cells: 160, 160, field: templeOutline).mesh(device)
        groundMesh = Outline(from: SIMD2(-48, -45), to: SIMD2(48, 35), cells: 12, 10) { _, _ in -1 }.mesh(device)
        rod = Solid.rod(length: Place.tubeLength, radius: Place.tubeRadius).mesh(device)
        ball = Solid.sphere().mesh(device)
        block = Solid.block(worn: 0.045).mesh(device)
        chipShapes = (0..<4).map { Solid.chip(seed: 40 + $0).mesh(device) }
        fractures = (0..<5).map { Fracture(seed: 11 + $0, half: 0.492, pieces: 9 + Int($0) % 3) }
        shardMeshes = fractures.map { $0.pieces.map { Outline(convex: $0.ring).mesh(device) } }

        // ---- fixed textures ----
        func target(_ format: MTLPixelFormat, _ w: Int, _ h: Int, _ usage: MTLTextureUsage) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: w, height: h, mipmapped: false)
            d.usage = usage
            d.storageMode = .private
            return device.makeTexture(descriptor: d)!
        }
        let maps = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: Self.shadowSize, height: Self.shadowSize, mipmapped: false)
        maps.textureType = .type2DArray
        maps.arrayLength = 2
        maps.usage = [.renderTarget, .shaderRead]
        maps.storageMode = .private
        shadowMap = device.makeTexture(descriptor: maps)!
        air = target(hdr, 256, 192, [.shaderRead, .shaderWrite])
        haze = target(hdr, 256, 192, [.shaderRead, .shaderWrite])
        cloudsRaw = target(hdr, 1600, 560, [.shaderRead, .shaderWrite])
        cloudsSmooth = target(hdr, 1600, 560, [.shaderRead, .shaderWrite])
        let one = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 1, height: 1, mipmapped: false)
        noInterface = device.makeTexture(descriptor: one)!
        noInterface.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: [UInt32(0)], bytesPerRow: 4)
        clouds = CloudNoise.make(device)

        // ---- carving ----
        let baker = try Baker(device: device, library: library, queue: queue)
        grain = baker.grain(size: 1024)
        var glyphs = [Glyph?](repeating: nil, count: 8)
        glyphs.withUnsafeMutableBufferPointer { list in
            let out = UncheckedPointer(list.baseAddress!)
            DispatchQueue.concurrentPerform(iterations: 8) { out.p[$0] = Glyph.build($0, scale: $0 == 7 ? 0.56 : 0.60) }
        }
        progress(0.3)
        for i in 0..<8 { tiles.append(baker.carve(kind: Int32(i), size: 1024, seed: Float(i) * 7.3, glyph: baker.texture(glyph: glyphs[i]!))) }
        for i in 0..<3 { slabs.append(baker.carve(kind: Baker.Kind.slab.rawValue, size: 1024, seed: 3 + Float(i) * 11.7)) }
        floor = baker.carve(kind: Baker.Kind.floor.rawValue, size: 512)
        frame = baker.carve(kind: Baker.Kind.frame.rawValue, size: 3072, domain: 12, ink: baker.inscription(size: 4096))
        paving = baker.carve(kind: Baker.Kind.paving.rawValue, size: 2048, domain: 8)
        quarry = baker.carve(kind: Baker.Kind.quarry.rawValue, size: 1024, domain: 4)
        progress(0.8)
        reflections = baker.reflections(hours: Hour.all.count)
        drifts = baker.drift()
        let cube = MTLTextureDescriptor.textureCubeDescriptor(pixelFormat: hdr, size: reflections.width, mipmapped: true)
        cube.mipmapLevelCount = reflections.mipmapLevelCount
        cube.usage = [.shaderRead, .shaderWrite, .pixelFormatView]
        cube.storageMode = .private
        reflectionsNow = device.makeTexture(descriptor: cube)!
        reflectionMips = (0..<cube.mipmapLevelCount).map { reflectionsNow.makeTextureView(pixelFormat: hdr, textureType: .typeCube, levels: $0..<$0 + 1, slices: 0..<6)! }
        progress(1)
    }

    // MARK: Size

    func resize(_ w: Int, _ h: Int) {
        guard w > 0, h > 0, size != SIMD2(w, h) else { return }
        size = SIMD2(w, h)
        func target(_ format: MTLPixelFormat, _ w: Int, _ h: Int, _ usage: MTLTextureUsage, samples: Int = 1) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: max(w, 2), height: max(h, 2), mipmapped: false)
            d.usage = usage
            d.storageMode = samples > 1 ? .memoryless : .private
            if samples > 1 { d.textureType = .type2DMultisample; d.sampleCount = samples }
            return device.makeTexture(descriptor: d)!
        }
        let hdr = Self.hdr
        colourMS = target(hdr, w, h, .renderTarget, samples: 4)
        depthMS = target(.depth32Float, w, h, .renderTarget, samples: 4)
        colour = target(hdr, w, h, [.renderTarget, .shaderRead])
        depth = target(.depth32Float, w, h, [.renderTarget, .shaderRead])
        let bw = w * 5 / 8, bh = h * 5 / 8  // the sky is a little out of focus anyway
        sky = target(hdr, bw, bh, [.renderTarget, .shaderRead])
        skyBlurA = target(hdr, bw, bh, [.renderTarget, .shaderRead])
        skyBlurB = target(hdr, bw, bh, [.renderTarget, .shaderRead])
        shafts = target(.r16Float, w / 4, h / 4, [.renderTarget, .shaderRead])
        shadeA = target(.r8Unorm, w / 2, h / 2, [.shaderRead, .shaderWrite])
        shadeB = target(.r8Unorm, w / 2, h / 2, [.shaderRead, .shaderWrite])
        glow = (1...6).map { target(hdr, w >> $0, h >> $0, [.shaderRead, .shaderWrite]) }
    }

    // MARK: Light

    /// The board and the ground before it, in fine detail.
    private static let nearBounds: [SIMD3<Float>] = [
        [-5.5, 5.5, 0.6], [5.5, 5.5, 0.6], [-5.5, -5.55, -1.3], [5.5, -5.55, -1.3], [-5.5, 5.5, -1.2], [5.5, 5.5, -1.2],
        [-8, Place.ground, 5], [8, Place.ground, 5], [-8, Place.ground, -2], [8, Place.ground, -2],
    ]
    /// Everything else that throws or catches a shadow.
    private static let farBounds: [SIMD3<Float>] = [
        [-18, Place.ground, -28], [22, Place.ground, -28], [-15, Place.ground, 7], [15, Place.ground, 7], [-5.5, 5.5, 0.6], [5.5, 5.5, 0.6], [12, 2, -19],
    ]
    /// A view from the sun that just covers some points.
    private static func shadowView(_ light: SIMD3<Float>, _ points: [SIMD3<Float>]) -> (matrix: simd_float4x4, softness: Float) {
        let z = light, x = simd_normalize(simd_cross([0, 1, 0], z)), y = simd_cross(z, x)
        var low = SIMD3<Float>(repeating: .infinity), high = -low
        for p in points {
            let q = SIMD3(simd_dot(p, x), simd_dot(p, y), simd_dot(p, z))
            low = simd_min(low, q)
            high = simd_max(high, q)
        }
        low -= SIMD3(0.1, 0.1, 0.5)
        high += SIMD3(0.1, 0.1, 0.5)
        let s = 1 / (high - low)
        // rows: across, down, away from the light, all 0...1
        let m = simd_float4x4(rows: [
            SIMD4(x * s.x, -low.x * s.x), SIMD4(-y * s.y, high.y * s.y), SIMD4(-z * s.z, high.z * s.z), SIMD4(0, 0, 0, 1),
        ])
        let texel = max(high.x - low.x, high.y - low.y) / Float(shadowSize)
        return (m, (high.z - low.z) * 0.055 / texel)
    }

    private func uniforms(_ scene: Scene, _ hour: (hour: Hour, from: Int, to: Int, mix: Float), sun: SIMD3<Float>, moon: SIMD3<Float>) -> FrameUniforms {
        let h = hour.hour, cam = scene.camera
        var u = FrameUniforms()
        u.view = cam.view
        u.projection = cam.projection
        u.viewProjection = cam.projection * cam.view
        u.inverseViewProjection = u.viewProjection.inverse
        u.camera = cam.position
        u.time = scene.time
        u.lightDirection = simd_normalize(h.direction)
        u.lightIntensity = h.keyStrength
        u.lightColour = h.key
        u.ambient = h.ambient
        u.skyColour = h.sky * h.hemisphere
        u.groundColour = h.ground * h.hemisphere
        u.night = h.night
        u.rimDirection = simd_normalize(h.rimDirection)
        u.rimColour = h.rim * h.rimStrength
        u.fogColour = h.fog
        u.fogSunColour = h.fogSun
        u.fogDensity = h.fogDensity * 2.2
        u.sunDirection = h.moon > 0.6 ? moon : sun
        u.dust = h.dust
        u.groundHeight = Place.ground
        u.dustColour = [0.62, 0.44, 0.27]
        u.viewport = SIMD2(Float(size.x), Float(size.y))
        u.near = cam.near
        u.far = cam.far
        let near = Self.shadowView(u.lightDirection, Self.nearBounds), far = Self.shadowView(u.lightDirection, Self.farBounds)
        u.shadow = (near.matrix, far.matrix)
        u.shadowSoftness = SIMD2(near.softness, far.softness)
        u.shadowTexel = 1 / Float(Self.shadowSize)
        return u
    }

    private func skyUniforms(_ h: Hour, time: Float, sun: SIMD3<Float>, moon: SIMD3<Float>) -> SkyUniforms {
        var u = SkyUniforms()
        u.sun = sun
        u.sunElevation = h.sunElevation
        u.moon = moon
        u.moonStrength = h.moon
        u.disc = h.disc
        u.discRadius = h.discRadius
        u.glow = h.sunGlow
        u.exposure = h.skyExposure
        u.warmth = h.warmth
        u.night = h.night
        u.belt = h.belt
        u.cover = h.cloudCover
        u.zenith = h.zenith
        u.time = time
        u.horizon = h.fog
        u.horizonSun = h.fogSun
        u.cloudSun = h.cloudSun
        u.cloudAmbient = h.cloudAmbient
        u.cloudLow = h.cloudLow
        u.halfWidth = 0.56
        u.bottom = -0.03
        u.top = 0.27
        u.squeeze = 1
        return u
    }

    // MARK: Materials

    private static func material(_ c: Carving, base: Float = 0, coat: Float = 0, environment: Float, fine: SIMD4<Float>, polish: Float, patina: Float, depth: Float = 0, glow: Int32 = 0) -> CarvedMaterial {
        var m = CarvedMaterial()
        m.tint = .one
        m.domain = c.domain
        m.base = base
        m.displacementLod = c.displacementLod
        m.coat = coat
        m.coatRoughness = 0.05
        m.environment = environment
        m.fineFrequency = fine.x
        m.fineMetal = fine.y
        m.fineStone = fine.z
        m.fineTone = fine.w
        m.finePolish = polish
        m.finePatina = patina
        m.depth = depth
        m.glow = glow
        m.displaced = 1
        return m
    }

    // MARK: Drawing

    /// Draws one frame. The drawable is presented when the GPU is done with it.
    func draw(_ scene: Scene, to drawable: CAMetalDrawable) {
        ready.wait()
        let c = queue.makeCommandBuffer()!
        encode(scene, into: c, output: drawable.texture, pipeline: grade, headroom: headroom)
        c.present(drawable)
        c.addCompletedHandler { [ready, clock, frameIndex, weak self] c in
            self?.record(c.gpuEndTime - c.gpuStartTime)
            clock?.collect(frameIndex)
            ready.signal()
        }
        c.commit()
    }

    /// Draws one frame into memory, for pictures and tests.
    func picture(_ scene: Scene, width: Int, height: Int) -> CGImage {
        resize(width, height)
        ready.wait()
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm_srgb, width: width, height: height, mipmapped: false)
        d.usage = [.renderTarget]
        d.storageMode = .shared
        let t = device.makeTexture(descriptor: d)!, c = queue.makeCommandBuffer()!
        cloudsReady = false
        encode(scene, into: c, output: t, pipeline: gradeForFile, headroom: 1)
        c.addCompletedHandler { [ready] _ in ready.signal() }
        c.commit()
        c.waitUntilCompleted()
        if let e = c.error { print("GPU error:", e) }
        record(c.gpuEndTime - c.gpuStartTime)
        let space = CGColorSpace(name: CGColorSpace.sRGB)!
        let bitmap = CGContext(
            data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4, space: space,
            bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
        t.getBytes(bitmap.data!, bytesPerRow: width * 4, from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
        return bitmap.makeImage()!
    }

    private func record(_ seconds: Double) {
        timeLock.lock()
        gpuTime = seconds
        timeLock.unlock()
    }
    func lastGPUTime() -> Double {
        timeLock.lock()
        defer { timeLock.unlock() }
        return gpuTime
    }

    private func encode(_ scene: Scene, into c: MTLCommandBuffer, output: MTLTexture, pipeline: MTLRenderPipelineState, headroom: Float) {
        frameIndex = (frameIndex + 1) % Self.framesInFlight
        let arena = arenas[frameIndex], memory = arena.buffer
        arena.reset()
        clock?.begin(frameIndex)

        let hour = Hour.at(scene.hour), h = hour.hour, places = heavens(scene.hour)
        let sun = scene.steadyCamera.ray(places.sun), moon = scene.steadyCamera.ray(places.moon)
        let frameUniforms = uniforms(scene, hour, sun: sun, moon: moon), skyLook = skyUniforms(h, time: scene.time, sun: sun, moon: moon)
        let frameAt = arena.push(frameUniforms)

        updateReflections(c, hour)
        updateSky(c, skyLook)
        let list = drawList(scene, arena)
        for which in 0..<2 { shadows(c, list, memory, frameAt, which) }

        var g = GradeUniforms()
        let lamp = h.moon > 0.6 ? moon : sun, at = scene.camera.project(scene.camera.position + lamp * 330)
        g.sunOnScreen = SIMD2(at.x * 0.5 + 0.5, 0.5 - at.y * 0.5)
        g.lift = h.grade.lift
        g.gain = h.grade.gain
        g.bloom = h.grade.bloom
        g.threshold = h.grade.threshold
        g.rays = h.grade.rays
        g.rayColour = h.grade.rayColour
        g.vignette = h.grade.vignette
        g.exposure = h.grade.exposure
        g.saturation = h.grade.saturation
        g.contrast = h.grade.contrast
        g.occlusion = 0.8
        g.time = scene.time
        g.fade = scene.fade
        g.headroom = headroom
        background(c, skyLook, &g, memory, frameAt)

        // ---- the main picture ----
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = colourMS
        pass.colorAttachments[0].resolveTexture = colour
        pass.colorAttachments[0].loadAction = .dontCare
        pass.colorAttachments[0].storeAction = .multisampleResolve
        pass.depthAttachment.texture = depthMS
        pass.depthAttachment.resolveTexture = depth
        pass.depthAttachment.depthResolveFilter = .min
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.clearDepth = 1
        pass.depthAttachment.storeAction = .multisampleResolve
        clock?.time(pass, "Main")
        let e = c.makeRenderCommandEncoder(descriptor: pass)!
        e.label = "Main"
        e.setFrontFacing(.counterClockwise)
        e.setVertexBuffer(memory, offset: frameAt, index: 2)
        e.setFragmentBuffer(memory, offset: frameAt, index: 2)
        e.setFragmentTexture(grain.stone, index: 3)
        e.setFragmentTexture(grain.metal, index: 4)
        e.setFragmentTexture(reflectionsNow, index: 5)
        e.setFragmentTexture(shadowMap, index: 6)
        e.setDepthStencilState(solid)
        e.setRenderPipelineState(carvedPipeline)
        for item in list.carved { draw(item, e, memory, shading: true) }

        e.setRenderPipelineState(tubePipeline)
        var state = SIMD4<Float>(scene.patience, scene.alarm, Place.tubeLength / 2 + Place.tubeRadius, 0), lit = scene.gems
        e.setFragmentBytes(&state, length: 16, index: 3)
        draw(rod, e, memory, instances: list.tube, count: 1)
        e.setRenderPipelineState(gemPipeline)
        e.setFragmentBytes(&lit, length: 16, index: 3)
        draw(ball, e, memory, instances: list.gems, count: 4)

        if list.blockCount > 0 {
            e.setRenderPipelineState(stonePipeline)
            setStone(e)
            draw(block, e, memory, instances: list.blocks, count: list.blockCount)
        }
        e.setRenderPipelineState(chipPipeline)
        for (i, run) in list.chips.enumerated() where run.count > 0 { draw(chipShapes[i], e, memory, instances: run.at, count: run.count) }

        // the sky fills what is left, then the ground fades into it
        e.setDepthStencilState(readOnly)
        e.setRenderPipelineState(backgroundPipeline)
        e.setFragmentBytes(&g, length: MemoryLayout<GradeUniforms>.stride, index: 0)
        e.setFragmentTexture(skyBlurB, index: 0)
        e.setFragmentTexture(shafts, index: 1)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        e.setDepthStencilState(solid)
        e.setRenderPipelineState(groundPipeline)
        e.setFragmentTexture(drifts, index: 7)
        drawGround(e, memory, arena)

        e.setDepthStencilState(readOnly)
        if !scene.groundContacts.isEmpty {
            e.setRenderPipelineState(groundContactPipeline)
            e.setVertexBuffer(memory, offset: arena.push(scene.groundContacts), index: 0)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: scene.groundContacts.count)
        }
        if !scene.contacts.isEmpty {
            e.setRenderPipelineState(contactPipeline)
            e.setVertexBuffer(memory, offset: arena.push(scene.contacts), index: 0)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: scene.contacts.count)
        }
        if !scene.particles.isEmpty {
            e.setRenderPipelineState(particlePipeline)
            e.setVertexBuffer(memory, offset: arena.push(scene.particles), index: 0)
            e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: scene.particles.count)
        }
        e.endEncoding()

        lens(c, g, memory, frameAt)

        let last = MTLRenderPassDescriptor()
        last.colorAttachments[0].texture = output
        last.colorAttachments[0].loadAction = .dontCare
        last.colorAttachments[0].storeAction = .store
        clock?.time(last, "Grade")
        let f = c.makeRenderCommandEncoder(descriptor: last)!
        f.label = "Grade"
        f.setRenderPipelineState(pipeline)
        f.setFragmentBytes(&g, length: MemoryLayout<GradeUniforms>.stride, index: 0)
        for (i, t) in [colour, glow[0], shadeB, noInterface].enumerated() { f.setFragmentTexture(t, index: i) }
        f.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        f.endEncoding()
    }

    // MARK: What to draw

    private struct Item {
        var mesh: Mesh
        var look: Carving
        var material: Int
        var instances: Int
        var count: Int
        var castsShadow = true
        var shadowMesh: Mesh?  // a plainer shape will do
    }
    private struct DrawList {
        var carved: [Item] = []
        var tube = 0, gems = 0, blocks = 0, blockCount = 0
        var chips: [(at: Int, count: Int)] = []
    }

    private func drawList(_ scene: Scene, _ arena: Arena) -> DrawList {
        var out = DrawList()
        let gemFine = SIMD4<Float>(1.5, 1, 0.2, 0), stoneFine = SIMD4<Float>(1, 0.8, 0.6, 0.95)
        // front to back, so hidden pixels cost nothing
        for i in 0..<8 where !scene.runes[i].isEmpty {
            let look = tiles[i]
            let m = i == 7
                ? Self.material(look, environment: 0.85, fine: stoneFine, polish: 0.28, patina: 1, glow: 3)
                : Self.material(look, coat: 1, environment: 1.28, fine: gemFine, polish: 0.26, patina: 0.62, depth: 0.10, glow: i == 6 ? 2 : 1)
            out.carved.append(Item(mesh: i == 7 ? keystonePlate : plate, look: look, material: arena.push(m), instances: arena.push(scene.runes[i]), count: scene.runes[i].count,
                shadowMesh: i == 7 ? keystoneShadow : plateShadow))
        }
        let slabMaterials = slabs.map { arena.push(Self.material($0, environment: 0.85, fine: stoneFine, polish: 0.28, patina: 1, glow: 4)) }
        for s in scene.shards {
            out.carved.append(Item(mesh: shardMeshes[s.pattern][s.piece], look: slabs[s.slab], material: slabMaterials[s.slab], instances: arena.push(s.instance), count: 1))
        }
        out.carved.append(Item(
            mesh: templeMesh, look: frame, material: arena.push(Self.material(frame, base: -1.1, environment: 0.85, fine: stoneFine, polish: 0.28, patina: 1)),
            instances: arena.push(InstanceData(matrix_identity_float4x4)), count: 1, shadowMesh: templeShadow))
        for i in 0..<3 where !scene.slabs[i].isEmpty {
            out.carved.append(Item(mesh: slabPlate, look: slabs[i], material: slabMaterials[i], instances: arena.push(scene.slabs[i]), count: scene.slabs[i].count))
        }
        let cells = (0..<64).map { InstanceData(.translation([Float($0 % 8) - Place.half, Float($0 / 8) - Place.half, Place.floor])) }
        out.carved.append(Item(
            mesh: floorPlate, look: floor, material: arena.push(Self.material(floor, base: -0.02, coat: 0.3, environment: 0.8, fine: SIMD4(1, 1, 0.2, 0), polish: 0.26, patina: 0.62)),
            instances: arena.push(cells), count: 64, castsShadow: false))

        out.tube = arena.push(InstanceData(.translation(Place.tube)))
        out.gems = arena.push(Place.sockets.map { InstanceData(.translation($0) * .scale(SIMD3(1, 1, 0.6) * Place.gemRadius)) })
        out.blockCount = scene.blocks.count
        if !scene.blocks.isEmpty { out.blocks = arena.push(scene.blocks) }
        for i in 0..<chipShapes.count {
            let mine = stride(from: i, to: scene.chips.count, by: chipShapes.count).map { scene.chips[$0] }
            out.chips.append((mine.isEmpty ? 0 : arena.push(mine), mine.count))
        }
        return out
    }

    private func draw(_ item: Item, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, shading: Bool) {
        e.setVertexBuffer(memory, offset: item.material, index: 3)
        e.setVertexTexture(item.look.relief, index: 0)
        if shading {
            e.setFragmentBuffer(memory, offset: item.material, index: 3)
            e.setFragmentTexture(item.look.relief, index: 0)
            e.setFragmentTexture(item.look.colour, index: 1)
            e.setFragmentTexture(item.look.finish, index: 2)
        }
        draw(item.mesh, e, memory, instances: item.instances, count: item.count)
    }
    private func draw(_ mesh: Mesh, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, instances: Int, count: Int) {
        e.setVertexBuffer(mesh.vertices, offset: 0, index: 0)
        e.setVertexBuffer(memory, offset: instances, index: 1)
        e.drawIndexedPrimitives(type: .triangle, indexCount: mesh.count, indexType: .uint32, indexBuffer: mesh.indices, indexBufferOffset: 0, instanceCount: count)
    }
    private func setStone(_ e: MTLRenderCommandEncoder) {
        var m = StoneMaterial(scale: 3.2, bump: 1, roughness: 1, environment: 1, dust: 0.1, tone: 1, pits: 1, worn: 1)
        e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
        e.setFragmentTexture(quarry.relief, index: 0)
        e.setFragmentTexture(quarry.colour, index: 1)
        e.setFragmentTexture(quarry.finish, index: 2)
    }
    private func drawGround(_ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, _ arena: Arena) {
        var m = Self.material(paving, environment: 1, fine: SIMD4(1.1, 1, 1.2, 0.9), polish: 0.3, patina: 1)
        m.displaced = 0
        // lying flat, with a little of the sand's own height hidden under the temple
        let lie = simd_float4x4.translation([0, Place.ground - 1, 1]) * .rotation(simd_quatf(angle: -.pi / 2, axis: [1, 0, 0]))
        draw(Item(mesh: groundMesh, look: paving, material: arena.push(m), instances: arena.push(InstanceData(lie)), count: 1), e, memory, shading: true)
    }

    // MARK: Passes

    private static let cloudBands = 20

    private func compute(_ c: MTLCommandBuffer, _ name: String) -> MTLComputeCommandEncoder {
        let d = MTLComputePassDescriptor()
        clock?.time(d, name)
        let e = c.makeComputeCommandEncoder(descriptor: d)!
        e.label = name
        return e
    }

    private func updateReflections(_ c: MTLCommandBuffer, _ hour: (hour: Hour, from: Int, to: Int, mix: Float)) {
        let want = SIMD3(Float(hour.from), Float(hour.to), hour.mix)
        if want.x == mixedFor.x, want.y == mixedFor.y, abs(want.z - mixedFor.z) < 0.002 { return }
        mixedFor = want
        let e = compute(c, "Reflections")
        e.setComputePipelineState(mixHours)
        e.setTexture(reflections, index: 0)
        for (mip, t) in reflectionMips.enumerated() {
            var u = SIMD4(want, Float(mip))
            e.setTexture(t, index: 1)
            e.setBytes(&u, length: 16, index: 0)
            e.dispatchThreads(MTLSize(width: t.width, height: t.width, depth: 6), threadsPerThreadgroup: MTLSize(width: 8, height: 8, depth: 1))
        }
        e.endEncoding()
    }

    private func updateSky(_ c: MTLCommandBuffer, _ look: SkyUniforms) {
        var u = look
        let e = compute(c, "Sky")
        func run(_ p: MTLComputePipelineState, _ textures: [MTLTexture], _ w: Int, _ h: Int) {
            e.setComputePipelineState(p)
            e.setBytes(&u, length: MemoryLayout<SkyUniforms>.stride, index: 0)
            for (i, t) in textures.enumerated() { e.setTexture(t, index: i) }
            let tw = p.threadExecutionWidth
            e.dispatchThreads(MTLSize(width: w, height: h, depth: 1), threadsPerThreadgroup: MTLSize(width: tw, height: p.maxTotalThreadsPerThreadgroup / tw, depth: 1))
        }
        if abs(u.sunElevation - scattered) > 0.0008 {
            scattered = u.sunElevation
            run(scatter, [air, haze], air.width, air.height)
        }
        // clouds drift slowly, so each frame renews one band of them
        let bands = cloudsReady ? Self.cloudBands : 1, rows = cloudsRaw.height / bands
        if !cloudsReady { cloudBand = 0 }
        u.firstRow = UInt32(cloudBand * rows)
        run(march, [clouds, cloudsRaw], cloudsRaw.width, rows)
        run(smoothClouds, [cloudsRaw, cloudsSmooth], cloudsRaw.width, rows)
        cloudBand = (cloudBand + 1) % Self.cloudBands
        cloudsReady = true
        e.endEncoding()
    }

    private func shadows(_ c: MTLCommandBuffer, _ list: DrawList, _ memory: MTLBuffer, _ frameAt: Int, _ which: Int) {
        var which = UInt32(which)
        let p = MTLRenderPassDescriptor()
        p.depthAttachment.texture = shadowMap
        p.depthAttachment.slice = Int(which)
        p.depthAttachment.loadAction = .clear
        p.depthAttachment.clearDepth = 1
        p.depthAttachment.storeAction = .store
        clock?.time(p, which == 0 ? "Shadow" : "Far shadow")
        let e = c.makeRenderCommandEncoder(descriptor: p)!
        e.label = "Shadows"
        e.setVertexBytes(&which, length: 4, index: 4)
        e.setDepthStencilState(solid)
        e.setDepthClipMode(.clamp)
        e.setDepthBias(2, slopeScale: 1.6, clamp: 0.01)
        e.setVertexBuffer(memory, offset: frameAt, index: 2)
        e.setRenderPipelineState(carvedShadow)
        for item in list.carved where item.castsShadow {
            var i = item
            i.mesh = item.shadowMesh ?? item.mesh
            draw(i, e, memory, shading: false)
        }
        e.setRenderPipelineState(stoneShadow)
        draw(rod, e, memory, instances: list.tube, count: 1)
        draw(ball, e, memory, instances: list.gems, count: 4)
        if list.blockCount > 0 { draw(block, e, memory, instances: list.blocks, count: list.blockCount) }
        for (i, run) in list.chips.enumerated() where run.count > 0 { draw(chipShapes[i], e, memory, instances: run.at, count: run.count) }
        e.endEncoding()
    }

    private func background(_ c: MTLCommandBuffer, _ look: SkyUniforms, _ g: inout GradeUniforms, _ memory: MTLBuffer, _ frameAt: Int) {
        func pass(_ target: MTLTexture, _ label: String, _ body: (MTLRenderCommandEncoder) -> Void) {
            let p = MTLRenderPassDescriptor()
            p.colorAttachments[0].texture = target
            p.colorAttachments[0].loadAction = .dontCare
            p.colorAttachments[0].storeAction = .store
            clock?.time(p, label)
            let e = c.makeRenderCommandEncoder(descriptor: p)!
            e.label = label
            body(e)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            e.endEncoding()
        }
        pass(sky, "Dome") { e in
            var u = look
            e.setRenderPipelineState(domePipeline)
            e.setVertexBuffer(memory, offset: frameAt, index: 2)
            e.setFragmentBytes(&u, length: MemoryLayout<SkyUniforms>.stride, index: 0)
            e.setFragmentTexture(air, index: 0)
            e.setFragmentTexture(haze, index: 1)
            e.setFragmentTexture(cloudsSmooth, index: 2)
        }
        pass(shafts, "Shafts") { e in
            e.setRenderPipelineState(shaftPipeline)
            e.setFragmentBytes(&g, length: MemoryLayout<GradeUniforms>.stride, index: 0)
            e.setFragmentTexture(sky, index: 0)
        }
        // a touch of depth of field: the distance is a little softer than the board
        let k = 0.6 * Float(sky.height) / 700
        for (from, to, d) in [(sky!, skyBlurA!, SIMD2(k / Float(sky.width), 0)), (skyBlurA!, skyBlurB!, SIMD2(0, k / Float(sky.height)))] {
            pass(to, "Soften") { e in
                var d = d
                e.setRenderPipelineState(blurPipeline)
                e.setFragmentBytes(&d, length: 8, index: 0)
                e.setFragmentTexture(from, index: 0)
            }
        }
    }

    private func lens(_ c: MTLCommandBuffer, _ g: GradeUniforms, _ memory: MTLBuffer, _ frameAt: Int) {
        let e = compute(c, "Lens")
        func run(_ p: MTLComputePipelineState, _ textures: [MTLTexture], _ out: MTLTexture) {
            e.setComputePipelineState(p)
            for (i, t) in textures.enumerated() { e.setTexture(t, index: i) }
            let tw = p.threadExecutionWidth
            e.dispatchThreads(MTLSize(width: out.width, height: out.height, depth: 1), threadsPerThreadgroup: MTLSize(width: tw, height: p.maxTotalThreadsPerThreadgroup / tw, depth: 1))
        }
        var from = colour!
        for (i, t) in glow.enumerated() {
            var threshold = i == 0 ? g.threshold : 0
            e.setBytes(&threshold, length: 4, index: 0)
            run(bloomDown, [from, t], t)
            from = t
        }
        for i in stride(from: glow.count - 1, to: 0, by: -1) { run(bloomUp, [glow[i], glow[i - 1]], glow[i - 1]) }
        e.setBuffer(memory, offset: frameAt, index: 0)
        run(shadeFind, [depth, shadeA], shadeA)
        run(shadeSmooth, [shadeA, depth, shadeB], shadeB)
        e.endEncoding()
    }
}
