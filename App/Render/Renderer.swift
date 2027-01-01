import GameCore
import Metal
import QuartzCore
import simd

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
    private let contactPipeline, groundContactPipeline, particlePipeline, backgroundPipeline, blurPipeline, domePipeline, shaftPipeline, boardPipeline: MTLRenderPipelineState
    private let carvedShadow, stoneShadow: MTLRenderPipelineState
    /// The pipelines of the last pass: to the screen, or to a file.
    private struct Ending { let grade, show, flat: MTLRenderPipelineState }
    private let toScreen, toFile: Ending
    private let gradeSmall: MTLRenderPipelineState
    /// Only where the world is drawn smaller than the screen, and only on a phone: a Mac has the pixels.
    private var upscaler: Upscaler?
    private let bloomDown, bloomUp, shadeFind, shadeSmooth, scatter, march, smoothClouds, mixHours: MTLComputePipelineState
    private let solid, readOnly: MTLDepthStencilState
    private let crowd: Crowd
    private let yard: SiteDrawing
    private let wonders: WonderDrawing
    private let shapes: WonderShapes
    private let landscape: Landscape
    /// The interface is written on this.
    let canvas: Canvas

    // sized with the window
    private var size = SIMD2<Int>.zero
    private var colourMS, depthMS, colour, depth, skyMS, skyDepthMS, sky, skyBlur, shafts, shadeA, shadeB, softA, softB: MTLTexture!
    private var glow: [MTLTexture] = []
    private let shadowMap, air, haze, cloudsRaw: MTLTexture
    /// Two of these are shown, the older giving way to the newer, while the third is made band by band. So no edge between bands ever shows.
    private let cloudSets: [MTLTexture]
    private var scattered: Float = 100
    private var cloudBand = 0
    /// What one frame has drawn and the next may use again, on a phone.
    private struct Kept {
        /// Where the light came from.
        var light: SIMD3<Float>?
        /// How the two shadow maps were drawn.
        var shadows: [(matrix: simd_float4x4, softness: Float, place: Wonder)?] = [nil, nil]
        /// Where everything on the board was then, and how it leaned.
        var board: [SIMD4<Float>] = []
        /// How the cameras saw the distance.
        var distance: [Seen] = []
        struct Seen {
            var view: simd_float4x4
            var frame: SIMD2<Float>, shown: SIMD2<Float>
            var isWalled: Bool
            var place: Wonder
        }
    }
    private var kept = Kept()
    /// Counts the frames, for what is drawn in every other one of them.
    private var turn = 0
    /// The hour moves on, and with it all shadows. Then none of them may wait for the next frame, or they move in jerks.
    private var isTurning = false
    /// The picture that is still there from the frame before, blurred for a menu, and how it was graded.
    private var still: (moment: Int, grade: GradeUniforms)?
    private var cloudsReady = false
    /// The sets of clouds that are shown, and the hours they were made for.
    private var older = (set: 0, hour: Float(0)), newer = (set: 0, hour: Float(0))
    /// What the set in the making is made for, all of it, and the hour of the last frame.
    private var cloudLook = SkyUniforms(), cloudHour: Float = 0, lastHour: Float = 0

    /// How far past paper white the display can go at the moment.
    var headroom: Float = 1
    private(set) var gpuTime: Double = 0
    /// Whether the last frame had the world in it. Those with nothing but a menu say nothing about how large a picture the GPU can manage.
    private(set) var drewWorld = false
    /// How long the processor stood still before the last frame, because the GPU was not done with an earlier one.
    private(set) var waited = 0.0
    private let timeLock = NSLock()

    var governor = Governor()

    /// Set on measuring runs only.
    var clock: PassClock?
    /// Left out on measuring runs, to find out what each part costs.
    enum Part: String, CaseIterable {
        case people, peopleShadows = "people's shadows", site, runes, temple, ground, small = "chips, sparks, contacts", fires = "firelight"
        case nearShadows = "near shadows", farShadows = "far shadows", land, distance, lens
    }
    var leftOut: Set<Part> = [] { didSet { kept = Kept() } }

    static let shadowSize = Quality.shadows
    private static let hdr = MTLPixelFormat.rgba16Float  // for what compute shaders write

    init(device: MTLDevice, output: MTLPixelFormat, progress: (Float) -> Void = { _ in }) throws {
        self.device = device
        queue = device.makeCommandQueue()!
        let library = try device.makeDefaultLibrary(bundle: .main)
        arenas = (0..<Self.framesInFlight).map { _ in Arena(device, bytes: 4 << 20) }

        // ---- pipelines ----
        let kit = PipelineKit(device: device, library: library)
        carvedPipeline = try kit.scene("carvedVertex", "carvedFragment")
        groundPipeline = try kit.scene("carvedVertex", "carvedFragment", blend: .over, ground: true)
        // nothing solid is ever blended: the chip would have to work out every stone that others hide
        stonePipeline = try kit.scene("stoneVertex", "stoneFragment")
        chipPipeline = try kit.scene("stoneVertex", "chipFragment")
        tubePipeline = try kit.scene("plainVertex", "tubeFragment")
        gemPipeline = try kit.scene("plainVertex", "gemFragment")
        contactPipeline = try kit.scene("contactVertex", "contactFragment", blend: .over)
        particlePipeline = try kit.scene("particleVertex", "particleFragment", blend: .over)
        groundContactPipeline = try kit.scene("groundContactVertex", "contactFragment", blend: .over)
        backgroundPipeline = try kit.scene("farVertex", "backgroundFragment")
        shaftPipeline = try kit.render("screenVertex", "shaftFragment", .r16Float)
        blurPipeline = try kit.render("screenVertex", "blurFragment", Quality.picture)
        domePipeline = try kit.scene("domeVertex", "domeFragment")
        boardPipeline = try kit.scene("boardVertex", "boardFragment")
        func ending(_ format: MTLPixelFormat) throws -> Ending {
            Ending(
                grade: try kit.render("screenVertex", "gradeFragment", format), show: try kit.render("screenVertex", "showFragment", format),
                flat: try kit.render("flatVertex", "flatFragment", format, blend: .over))
        }
        toScreen = try ending(output)
        toFile = try ending(.bgra8Unorm_srgb)
        gradeSmall = try kit.render("screenVertex", "gradeFragment", Upscaler.format)
        carvedShadow = try kit.shadow("carvedShadow")
        stoneShadow = try kit.shadow("stoneShadow")
        bloomDown = try kit.compute("bloomDown")
        bloomUp = try kit.compute("bloomUp")
        shadeFind = try kit.compute("contactShade")
        shadeSmooth = try kit.compute("contactSmooth")
        scatter = try kit.compute("scatterSky")
        march = try kit.compute("marchClouds")
        smoothClouds = try kit.compute("smoothClouds")
        mixHours = try kit.compute("mixHours")
        let words = WordShapes(SevenWonders.Part.headings, scale: 2)
        crowd = try Crowd(kit)
        yard = try SiteDrawing(kit)
        shapes = WonderShapes(device)
        wonders = try WonderDrawing(kit, shapes)
        landscape = try Landscape(kit, shapes)
        func state(_ compare: MTLCompareFunction, write: Bool) -> MTLDepthStencilState {
            let d = MTLDepthStencilDescriptor()
            d.depthCompareFunction = compare
            d.isDepthWriteEnabled = write
            return device.makeDepthStencilState(descriptor: d)!
        }
        solid = state(.less, write: true)
        readOnly = state(.lessEqual, write: false)

        // ---- shapes ----
        func plateMesh(_ h: Float, _ r: Float, _ n: Int, isBacked: Bool = false) -> Mesh {
            let o = Outline(from: SIMD2(-0.5, -0.5), to: SIMD2(0.5, 0.5), cells: n, n) { roundedBox($0, $1, h, h, r) }
            return (isBacked ? o.backed() : o).mesh(device)
        }
        plate = plateMesh(0.434, 0.085, Quality.plate)
        keystonePlate = plateMesh(0.455, 0.05, Quality.keystone, isBacked: true)
        plateShadow = plateMesh(0.434, 0.085, Quality.plateShadow)
        keystoneShadow = plateMesh(0.455, 0.05, Quality.plateShadow)
        slabPlate = plateMesh(0.492, 0.03, Quality.slab)
        floorPlate = Outline(from: SIMD2(-0.5, -0.5), to: SIMD2(0.5, 0.5), cells: 6, 6) { _, _ in -1 }.mesh(device)
        templeMesh = Outline(from: SIMD2(-6, -6), to: SIMD2(6, 6), cells: Quality.temple, Quality.temple, field: templeOutline).mesh(device)
        templeShadow = Outline(from: SIMD2(-6, -6), to: SIMD2(6, 6), cells: Quality.templeShadow, Quality.templeShadow, field: templeOutline).mesh(device)
        groundMesh = Outline(from: SIMD2(-48, -69), to: SIMD2(56, 35), cells: 13, 13) { _, _ in -1 }.mesh(device)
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
        let maps = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: Quality.shadowFormat, width: Self.shadowSize, height: Self.shadowSize, mipmapped: false)
        maps.textureType = .type2DArray
        maps.arrayLength = 2
        maps.usage = [.renderTarget, .shaderRead]
        maps.storageMode = .private
        shadowMap = device.makeTexture(descriptor: maps)!
        air = target(Self.hdr, Quality.air.0, Quality.air.1, [.shaderRead, .shaderWrite])
        haze = target(Self.hdr, Quality.air.0, Quality.air.1, [.shaderRead, .shaderWrite])
        cloudsRaw = target(Self.hdr, Quality.clouds.0, Quality.clouds.1, [.shaderRead, .shaderWrite])
        cloudSets = (0..<3).map { _ in target(Self.hdr, Quality.clouds.0, Quality.clouds.1, [.shaderRead, .shaderWrite]) }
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
        let artwork = glyphs.map { baker.texture(glyph: $0!) }
        // the largest first, while there is room for its bench
        frame = baker.carve(kind: Baker.Kind.frame.rawValue, size: 3072, domain: 12, ink: baker.inscription(size: 4096), dropping: Quality.droppedOfTemple)
        paving = baker.carve(kind: Baker.Kind.paving.rawValue, size: 2048, domain: 8)
        quarry = baker.carve(kind: Baker.Kind.quarry.rawValue, size: 1024, domain: 4)
        for i in 0..<8 { tiles.append(baker.carve(kind: Int32(i), size: 1024, seed: Float(i) * 7.3, glyph: artwork[i], dropping: Quality.droppedOfTiles)) }
        for i in 0..<3 { slabs.append(baker.carve(kind: Baker.Kind.slab.rawValue, size: 1024, seed: 3 + Float(i) * 11.7, dropping: Quality.droppedOfTiles)) }
        floor = baker.carve(kind: Baker.Kind.floor.rawValue, size: 512)
        baker.tidy()
        progress(0.8)
        reflections = baker.reflections(hours: Hour.all.count)
        drifts = baker.drift()
        let cube = MTLTextureDescriptor.textureCubeDescriptor(pixelFormat: Self.hdr, size: reflections.width, mipmapped: true)
        cube.mipmapLevelCount = reflections.mipmapLevelCount
        cube.usage = [.shaderRead, .shaderWrite, .pixelFormatView]
        cube.storageMode = .private
        reflectionsNow = device.makeTexture(descriptor: cube)!
        canvas = Canvas(kit: try KitBaker(kit, queue: queue, glyphs: artwork, words: words, scale: 2), words: Lettering(device))
        reflectionMips = (0..<cube.mipmapLevelCount).map { reflectionsNow.makeTextureView(pixelFormat: Self.hdr, textureType: .typeCube, levels: $0..<$0 + 1, slices: 0..<6)! }
        progress(1)
    }

    // MARK: Size

    /// Draws for a display of this many pixels, a little smaller when the GPU cannot keep up.
    func fit(_ w: Int, _ h: Int) {
        let k = governor.scale
        resize(Int((Float(w) * k).rounded()), Int((Float(h) * k).rounded()))
    }

    func resize(_ w: Int, _ h: Int) {
        guard w > 0, h > 0, size != SIMD2(w, h) else { return }
        size = SIMD2(w, h)
        still = nil
        kept = Kept()
        clock?.note("resized", ahead: true)
        func target(_ format: MTLPixelFormat, _ w: Int, _ h: Int, _ usage: MTLTextureUsage, samples: Int = 1) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: max(w, 2), height: max(h, 2), mipmapped: false)
            d.usage = usage
            d.storageMode = samples > 1 ? .memoryless : .private
            if samples > 1 { d.textureType = .type2DMultisample; d.sampleCount = samples }
            return device.makeTexture(descriptor: d)!
        }
        let hdr = Quality.picture
        colourMS = target(hdr, w, h, .renderTarget, samples: Quality.samples)
        depthMS = target(.depth32Float, w, h, .renderTarget, samples: Quality.samples)
        colour = target(hdr, w, h, [.renderTarget, .shaderRead])
        depth = target(.depth32Float, w, h, [.renderTarget, .shaderRead])
        let bw = Quality.isLight ? w / 2 : w * 5 / 8, bh = Quality.isLight ? h / 2 : h * 5 / 8  // the distance is a little out of focus anyway
        skyMS = target(hdr, bw, bh, .renderTarget, samples: Quality.samples)
        skyDepthMS = target(.depth32Float, bw, bh, .renderTarget, samples: Quality.samples)
        sky = target(hdr, bw, bh, [.renderTarget, .shaderRead])
        skyBlur = target(hdr, bw, bh, [.renderTarget, .shaderRead])
        shafts = target(.r16Float, w / Quality.shafts, h / Quality.shafts, [.renderTarget, .shaderRead])
        softA = target(hdr, w / 4, h / 4, [.renderTarget, .shaderRead])
        softB = target(hdr, w / 4, h / 4, [.renderTarget, .shaderRead])
        shadeA = target(.r8Unorm, w / Quality.contactShade, h / Quality.contactShade, [.shaderRead, .shaderWrite])
        shadeB = target(.r8Unorm, w / Quality.contactShade, h / Quality.contactShade, [.shaderRead, .shaderWrite])
        glow = (Quality.firstGlow...6).map { target(Self.hdr, w >> $0, h >> $0, [.shaderRead, .shaderWrite]) }
    }

    // MARK: Light

    /// The board and the ground before it, in fine detail.
    private static let nearBounds: [SIMD3<Float>] = [
        [-5.5, 5.5, 0.6], [5.5, 5.5, 0.6], [-5.5, -5.55, -1.3], [5.5, -5.55, -1.3], [-5.5, 5.5, -1.2], [5.5, 5.5, -1.2],
        [-8, Place.ground, 5], [8, Place.ground, 5], [-8, Place.ground, -2], [8, Place.ground, -2],
    ]
    /// Everything else that throws or catches a shadow.
    private static let farBounds: [SIMD3<Float>] = [
        [-18, Place.ground, -28], [22, Place.ground, -28], [-15, Place.ground, 7], [15, Place.ground, 7], [-5.5, 5.5, 0.6], [5.5, 5.5, 0.6],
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

    /// The same around the board, but with points that keep their places on it while the light turns. Otherwise the points of the map run
    /// across everything that stands still, and with as few looks at them as a phone or tablet takes, the edges of shadows flicker.
    /// It looks along the light and is laid out on the plane of the board, turned a little, so that long level edges cross its rows.
    private static let nearAxes = (across: SIMD2<Float>(cos(.pi / 12), sin(.pi / 12)), down: SIMD2<Float>(sin(.pi / 12), -cos(.pi / 12)))
    private static func onBoard(_ axis: SIMD2<Float>, _ light: SIMD3<Float>) -> SIMD3<Float> {
        SIMD3(axis, -(axis.x * light.x + axis.y * light.y) / light.z)
    }
    /// How large it is: enough for every hour, since it may not change with the light. Between two hours it never takes more than at them.
    private static let nearSize: SIMD2<Float> = Hour.all.reduce(SIMD2(repeating: 0)) { most, h in
        func wide(_ axis: SIMD2<Float>) -> Float {
            let places = nearBounds.map { simd_dot($0, onBoard(axis, h.direction)) }
            return (places.max()! - places.min()! + 0.2) * (1 + 2 / Float(shadowSize))
        }
        return simd_max(most, SIMD2(wide(nearAxes.across), wide(nearAxes.down)))
    }
    private static func steady(_ view: simd_float4x4, _ light: SIMD3<Float>) -> simd_float4x4 {
        func row(_ axis: SIMD2<Float>, _ size: Float) -> SIMD4<Float> {
            let a = onBoard(axis, light), point = size / Float(shadowSize), low = nearBounds.map { simd_dot($0, a) }.min()! - 0.1
            return SIMD4(a, -(low / point).rounded(.down) * point) / size
        }
        let old = view.transpose
        return simd_float4x4(rows: [row(nearAxes.across, nearSize.x), row(nearAxes.down, nearSize.y), old.columns.2, old.columns.3])
    }

    private func uniforms(_ scene: Scene, _ hour: (hour: Hour, from: Int, to: Int, mix: Float), sun: SIMD3<Float>, moon: SIMD3<Float>, in country: Country?) -> FrameUniforms {
        let h = hour.hour
        var u = FrameUniforms()
        Self.look(&u, through: scene.camera)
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
        u.fogStart = scene.clearAir
        u.sunDirection = h.moon > 0.6 ? moon : sun
        u.dust = h.dust
        u.groundHeight = Place.ground
        u.dustColour = country?.dust ?? Country.gizaSand
        u.ripples = country?.ripples ?? 1
        u.meadow = country?.meadow ?? .zero
        u.viewport = SIMD2(Float(size.x), Float(size.y))
        let near = Self.shadowView(u.lightDirection, Self.nearBounds), far = Self.shadowView(u.lightDirection, Self.farBounds + scene.reach)
        u.shadow = (Quality.isLight ? Self.steady(near.matrix, u.lightDirection) : near.matrix, far.matrix)
        (u.nearAcross, u.nearDown) = (near.matrix.transpose.columns.0, near.matrix.transpose.columns.1)
        u.shadowSoftness = SIMD2(near.softness, far.softness)
        u.shadowTexel = 1 / Float(Self.shadowSize)
        var lights = [SIMD4<Float>](repeating: .zero, count: 4)
        for (i, l) in scene.lights.prefix(4).enumerated() { lights[i] = SIMD4(l.x, l.y, l.z, l.w * h.fire * 0.74) }
        u.fires = (lights[0], lights[1], lights[2], lights[3])
        u.fireColour = [1, 0.61, 0.34]
        setFlares(scene.flares, h, &u)
        u.skinLight = h.skin
        return u
    }

    /// On a phone the shadows of the whole site are drawn in every other frame, and lie as they were in between. So do those around
    /// the board, in the frames between, but only while nothing on it moves: a rune that comes down would stand in its own old shadow.
    /// While the light turns, both are drawn every time.
    private func turnShadows(_ u: inout FrameUniforms, _ scene: Scene) -> (near: Bool, far: Bool) {
        isTurning = kept.light.map { simd_distance($0, u.lightDirection) > 1e-5 } ?? false
        kept.light = u.lightDirection
        guard Quality.isLight else { return (true, true) }
        var draws = (near: true, far: true)
        if let old = kept.shadows[1], old.place == scene.place, turn % 2 == 1, !isTurning {
            (u.shadow.1, u.shadowSoftness.y) = (old.matrix, old.softness)
            draws.far = false
        } else {
            kept.shadows[1] = (u.shadow.1, u.shadowSoftness.y, scene.place)
        }
        if let old = kept.shadows[0], old.place == scene.place, turn % 2 == 0, !isTurning, rests(scene) {
            (u.shadow.0, u.shadowSoftness.x) = (old.matrix, old.softness)
            draws.near = false
        } else {
            kept.shadows[0] = (u.shadow.0, u.shadowSoftness.x, scene.place)
            kept.board.removeAll(keepingCapacity: true)
            for list in scene.runes { for i in list { kept.board.append(Self.pose(i)) } }
            for list in scene.slabs { for i in list { kept.board.append(Self.pose(i)) } }
        }
        return draws
    }
    private static func pose(_ i: InstanceData) -> SIMD4<Float> { i.model.columns.3 + SIMD4(0, 0, 0, i.model.columns.0.x + i.model.columns.2.x + i.model.columns.2.y) }
    /// Whether everything on the board lies as it did when its shadows were drawn.
    private func rests(_ scene: Scene) -> Bool {
        guard scene.shards.isEmpty, scene.blocks.isEmpty, scene.chips.isEmpty else { return false }
        var k = 0
        func isSame(_ list: [InstanceData]) -> Bool {
            for i in list {
                guard k < kept.board.count, simd_length_squared(Self.pose(i) - kept.board[k]) < 1e-4 else { return false }
                k += 1
            }
            return true
        }
        return scene.runes.allSatisfy(isSame) && scene.slabs.allSatisfy(isSame) && k == kept.board.count
    }

    /// On a phone the distance is drawn in every other frame as well, as long as the light stays and no camera has moved by more than a pixel of it.
    private func keepsDistance(_ panes: [Pane]) -> Bool {
        guard Quality.isLight else { return false }
        if turn % 2 == 0, !isTurning, panes.count == kept.distance.count, zip(panes, kept.distance).allSatisfy({ isSeenAlike($0, $1) }) { return true }
        kept.distance = panes.map { Kept.Seen(view: $0.scene.camera.projection * $0.scene.camera.view, frame: $0.frame, shown: $0.shown, isWalled: $0.isWalled, place: $0.scene.place) }
        return false
    }

    private func isSeenAlike(_ new: Pane, _ old: Kept.Seen) -> Bool {
        guard new.frame == old.frame, new.shown == old.shown, new.isWalled == old.isWalled, new.scene.place == old.place else { return false }
        let moved: simd_float4x4 = old.view * (new.scene.camera.projection * new.scene.camera.view).inverse
        for i in 0..<4 {  // the corners of the picture, far away
            let corner = SIMD4<Float>(i & 1 == 0 ? -1 : 1, i & 2 == 0 ? -1 : 1, 0.9995, 1), p = moved * corner
            if max(abs(p.x / p.w - corner.x), abs(p.y / p.w - corner.y)) > 2 / Float(sky.width) { return false }
        }
        return true
    }

    private static func look(_ u: inout FrameUniforms, through cam: Camera) {
        u.view = cam.view
        u.projection = cam.projection
        u.viewProjection = cam.projection * cam.view
        u.inverseViewProjection = u.viewProjection.inverse
        u.camera = cam.position
        u.near = cam.near
        u.far = cam.far
    }

    private func setFlares(_ flares: [Flare], _ h: Hour, _ u: inout FrameUniforms) {
        var places = [SIMD4<Float>](repeating: .zero, count: Flare.most), bars = places, colours = places
        let strength: Float = mix(1, 0.62, h.night)  // the eye is wide open at night
        for (i, f) in flares.prefix(Flare.most).enumerated() {
            let bar = f.bar, long = simd_length_squared(bar)
            places[i] = SIMD4(f.place, f.reach)
            bars[i] = SIMD4(bar, long > 1e-4 ? 1 / long : 0)
            colours[i] = SIMD4(f.colour * (f.power * strength), 0)
        }
        u.flareCount = SIMD4(Float(min(flares.count, Flare.most)), 0, 0, 0)
        u.flarePlaces = (places[0], places[1], places[2], places[3], places[4], places[5], places[6], places[7])
        u.flareBars = (bars[0], bars[1], bars[2], bars[3], bars[4], bars[5], bars[6], bars[7])
        u.flareColours = (colours[0], colours[1], colours[2], colours[3], colours[4], colours[5], colours[6], colours[7])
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
        m.dropped = Float(c.dropped)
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
        let began = CACurrentMediaTime()
        ready.wait()
        waited = CACurrentMediaTime() - began
        let c = queue.makeCommandBuffer()!
        encode(scene, into: c, output: drawable.texture, ending: drawable.texture.pixelFormat == .bgra8Unorm_srgb ? toFile : toScreen, headroom: headroom)
        c.present(drawable)
        c.addCompletedHandler { [ready, clock, frameIndex, weak self] c in
            self?.record(c.gpuEndTime - c.gpuStartTime)
            clock?.collect(frameIndex, from: c.gpuStartTime, to: c.gpuEndTime)
            ready.signal()
        }
        c.commit()
    }

    /// Draws the same frame again and again as fast as the GPU can, and returns the seconds each one took.
    func pace(_ scene: Scene, width: Int, height: Int, frames: Int) -> Double {
        fit(width, height)
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: width, height: height, mipmapped: false)
        d.usage = [.renderTarget]
        d.storageMode = .private
        let t = device.makeTexture(descriptor: d)!
        var began = 0.0, last: MTLCommandBuffer?
        for i in 0..<frames + 30 {  // the first ones get the GPU up to speed
            ready.wait()
            let c = queue.makeCommandBuffer()!
            encode(scene, into: c, output: t, ending: toScreen, headroom: 2)
            c.addCompletedHandler { [ready] _ in ready.signal() }
            c.commit()
            if i == 29 {
                c.waitUntilCompleted()
                began = CACurrentMediaTime()
            }
            last = c
        }
        last?.waitUntilCompleted()
        return (CACurrentMediaTime() - began) / Double(frames)
    }
    /// Draws one frame after the other, each alone, so that the clock can tell the passes apart.
    func timePasses(_ scene: Scene, width: Int, height: Int, frames: Int) {
        fit(width, height)
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: width, height: height, mipmapped: false)
        d.usage = [.renderTarget]
        d.storageMode = .private
        let t = device.makeTexture(descriptor: d)!
        for _ in 0..<frames {
            let c = queue.makeCommandBuffer()!
            encode(scene, into: c, output: t, ending: toScreen, headroom: 2)
            c.commit()
            c.waitUntilCompleted()
            clock?.collect(frameIndex)
        }
    }

    /// Draws one frame into memory, for pictures and tests. One that follows the last may use what is left of that, as in a window.
    func picture(_ scene: Scene, width: Int, height: Int, follows: Bool = false) -> CGImage {
        fit(width, height)
        ready.wait()
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm_srgb, width: width, height: height, mipmapped: false)
        d.usage = [.renderTarget]
        d.storageMode = .shared
        let t = device.makeTexture(descriptor: d)!, c = queue.makeCommandBuffer()!
        if !follows {
            cloudsReady = false
            kept = Kept()
        }
        encode(scene, into: c, output: t, ending: toFile, headroom: 1)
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

    private func encode(_ scene: Scene, into c: MTLCommandBuffer, output: MTLTexture, ending: Ending, headroom: Float) {
        frameIndex = (frameIndex + 1) % Self.framesInFlight
        let arena = arenas[frameIndex], memory = arena.buffer
        arena.reset()
        clock?.begin(frameIndex)
        drewWorld = false
        if scene.isHidden { return finish(scene, c, output, ending, nil, arena) }
        if var s = still, s.moment == scene.moment {  // nothing has moved behind the menu, so only the menu is drawn
            (s.grade.fade, s.grade.headroom) = (scene.fade, headroom)
            return finish(scene, c, output, ending, s.grade, arena)
        }

        drewWorld = true
        turn += 1
        var scene = scene
        if !leftOut.isEmpty { strip(&scene) }
        let hour = Hour.at(scene.hour), h = hour.hour, places = heavens(scene.hour)
        let sun = scene.steadyCamera.ray(places.sun), moon = scene.moon ?? scene.steadyCamera.ray(places.moon)
        let country = shapes.country(scene.place)
        var frameUniforms = uniforms(scene, hour, sun: sun, moon: moon, in: country)
        let draws = turnShadows(&frameUniforms, scene)
        var skyLook = skyUniforms(h, time: scene.time, sun: sun, moon: moon)
        let frameAt = arena.push(frameUniforms)

        updateReflections(c, hour)
        updateSky(c, &skyLook, hour: scene.hour)
        // out there the moon takes over little by little, or all shadows would jump at once
        let farUniforms = Landscape.uniforms(h, towards: simd_normalize(mix(sun, moon, smooth(0.5, 0.7, h.moon))), in: country)
        landscape.shadows(c, farUniforms, arena, depth: solid, in: country)
        let list = drawList(scene, h, arena)
        clock?.note("\(scene.shards.count) shards, \(scene.chips.count) chips, \(scene.particles.count) sparks, \(scene.flares.count) flares, \(scene.people.count) people, at \(Int(governor.scale * 100)) %")
        var panes = [Pane(scene: scene, list: list, frameAt: frameAt)]
        if let above = scene.above {  // the wonder has the top of the picture, the board the rest
            let share = clamp(above.share), beyond = scene.beyondTemple(above.camera)
            var u = frameUniforms
            Self.look(&u, through: above.camera)
            panes[0].shown.x = share
            if scene.camera.halfWidth < Place.wall { wallOff(&panes[0], h, arena) }
            panes.insert(Pane(scene: beyond, list: drawList(beyond, h, arena, tall: Int(Float(size.y) * share), like: list), frameAt: arena.push(u), frame: [0, share], shown: [0, share]), at: 0)
            panes.removeAll { $0.rows(of: size.y / 4).isEmpty }
        }
        for which in 0..<2 where !leftOut.contains(which == 0 ? .nearShadows : .farShadows) && (which == 0 ? draws.near : draws.far) { shadows(c, list, memory, frameAt, which, in: country) }

        var g = GradeUniforms()
        let lamp = h.moon > 0.6 ? moon : sun, sky = panes[0], at = sky.scene.camera.project(sky.scene.camera.position + lamp * 330)
        g.sunOnScreen = SIMD2(at.x * 0.5 + 0.5, mix(sky.frame.x, sky.frame.y, 0.5 - at.y * 0.5))
        g.lift = h.grade.lift
        g.gain = h.grade.gain
        g.bloom = h.grade.bloom * (6 / Float(glow.count))  // as bright with one glow fewer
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
        g.soften = scene.soften
        if !leftOut.contains(.distance), !keepsDistance(panes) { background(c, skyLook, farUniforms, &g, arena, panes, in: country) }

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
        e.setFragmentTexture(grain.stone, index: 3)
        e.setFragmentTexture(grain.metal, index: 4)
        e.setFragmentTexture(reflectionsNow, index: 5)
        e.setFragmentTexture(shadowMap, index: 6)
        e.setDepthStencilState(solid)
        for pane in panes {
            pane.open(e, memory, size)
            drawSolids(pane, e, memory, in: country)
        }

        // the sky fills what is left, then the ground fades into it
        Pane.openAll(e, size)
        e.setDepthStencilState(readOnly)
        e.setRenderPipelineState(backgroundPipeline)
        e.setFragmentBytes(&g, length: MemoryLayout<GradeUniforms>.stride, index: 0)
        e.setFragmentTexture(self.sky, index: 0)
        e.setFragmentTexture(shafts, index: 1)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        for pane in panes {
            pane.open(e, memory, size)
            drawGroundAndAir(pane, e, memory, arena, in: country)
        }
        e.endEncoding()

        if !leftOut.contains(.lens) { lens(c, g, memory, panes) }
        if scene.soften > 0 { soften(c) }
        still = leftOut.isEmpty ? scene.moment.map { ($0, g) } : nil
        finish(scene, c, output, ending, g, arena)
    }

    /// Everything that hides what is behind it.
    private func drawSolids(_ pane: Pane, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, in country: Country?) {
        let scene = pane.scene, list = pane.list
        e.setRenderPipelineState(carvedPipeline)
        for item in list.carved where !(leftOut.contains(.temple) && item.mesh.vertices === templeMesh.vertices) { draw(item, e, memory, shading: true) }
        crowd.draw(list.crowd, e, memory)

        e.setRenderPipelineState(tubePipeline)
        var state = SIMD4<Float>(scene.patience, scene.alarm, Place.tubeLength / 2 + Place.tubeRadius, Quality.sand), lit = scene.gems
        e.setFragmentBytes(&state, length: 16, index: 3)
        if list.gemCount > 0 { e.draw(rod, memory, at: list.tube) }
        e.setRenderPipelineState(gemPipeline)
        e.setFragmentBytes(&lit, length: 16, index: 3)
        if list.gemCount > 0 { e.draw(ball, memory, at: list.gems, count: list.gemCount) }

        if list.blockCount > 0 {
            e.setRenderPipelineState(stonePipeline)
            setStone(e)
            e.draw(block, memory, at: list.blocks, count: list.blockCount)
        }
        if !leftOut.contains(.site) {
            yard.draw(list.yard, e, memory, quarry: quarry)
            wonders.draw(list.wonder, by: country, e, memory, quarry: quarry)
        }
        e.setRenderPipelineState(chipPipeline)
        for (i, run) in list.chips.enumerated() { e.draw(chipShapes[i], memory, at: run.at, count: run.count) }
    }
    /// The ground, which fades into the distance, and everything one can see through.
    private func drawGroundAndAir(_ pane: Pane, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, _ arena: Arena, in country: Country?) {
        let scene = pane.scene, list = pane.list
        e.setDepthStencilState(solid)
        e.setRenderPipelineState(groundPipeline)
        e.setFragmentTexture(drifts, index: 7)
        if !leftOut.contains(.ground) { drawGround(e, memory, arena, in: country) }
        wonders.drawGhosts(list.wonder, e, memory, solid: solid, readOnly: readOnly)
        yard.drawGhosts(list.yard, e, memory, solid: solid, readOnly: readOnly)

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
    }

    /// Grades the picture at the size it was drawn and makes it larger. False where that cannot be done; then the last pass does both.
    private func enlarge(_ g: inout GradeUniforms, _ c: MTLCommandBuffer, to full: SIMD2<Int>) -> Bool {
        guard Quality.isLight, size.x < full.x else { return false }
        if upscaler?.fits(from: size, to: full) != true {
            upscaler = Upscaler(device, from: size, to: full)
            clock?.note("new upscaler")
        }
        guard let upscaler else { return false }
        g.span = g.headroom
        let p = MTLRenderPassDescriptor()
        p.colorAttachments[0].texture = upscaler.small
        p.colorAttachments[0].loadAction = .dontCare
        p.colorAttachments[0].storeAction = .store
        clock?.time(p, "Small grade")
        let e = c.makeRenderCommandEncoder(descriptor: p)!
        e.label = "Small grade"
        e.setRenderPipelineState(gradeSmall)
        e.setFragmentBytes(&g, length: MemoryLayout<GradeUniforms>.stride, index: 0)
        for (i, t) in [colour, glow[0], shadeB, softB].enumerated() { e.setFragmentTexture(t, index: i) }
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        e.endEncoding()
        upscaler.run(c)
        return true
    }

    /// The last pass: the picture through the lens, if there is one, and the interface over it.
    private func finish(
        _ scene: Scene, _ c: MTLCommandBuffer, _ output: MTLTexture, _ ending: Ending, _ g: GradeUniforms?, _ arena: Arena
    ) {
        var g = g
        var isEnlarged = false
        if var graded = g {
            isEnlarged = enlarge(&graded, c, to: SIMD2(output.width, output.height))
            g = graded
        }
        let last = MTLRenderPassDescriptor()
        last.colorAttachments[0].texture = output
        last.colorAttachments[0].loadAction = g == nil ? .clear : .dontCare
        last.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1)
        last.colorAttachments[0].storeAction = .store
        clock?.time(last, "Grade")
        let f = c.makeRenderCommandEncoder(descriptor: last)!
        f.label = "Grade"
        if var g {
            f.setRenderPipelineState(isEnlarged ? ending.show : ending.grade)
            f.setFragmentBytes(&g, length: MemoryLayout<GradeUniforms>.stride, index: 0)
            let pictures: [MTLTexture?] = isEnlarged ? [upscaler?.large] : [colour, glow[0], shadeB, softB]
            for (i, t) in pictures.enumerated() { f.setFragmentTexture(t, index: i) }
            f.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        }
        if !scene.flats.isEmpty {
            var viewport = SIMD2(Float(output.width), Float(output.height))
            f.setRenderPipelineState(ending.flat)
            f.setVertexBuffer(arena.buffer, offset: arena.push(scene.flats.map(\.data)), index: 0)
            f.setVertexBytes(&viewport, length: 8, index: 1)
            var from = 0
            while from < scene.flats.count {  // neighbours with the same picture go together
                let picture = scene.flats[from].picture
                var to = from + 1
                while to < scene.flats.count, scene.flats[to].picture === picture { to += 1 }
                f.setFragmentTexture(picture ?? softB, index: 0)
                f.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: to - from, baseInstance: from)
                from = to
            }
        }
        f.endEncoding()
    }

    /// The picture far out of focus, for behind the menus.
    private func soften(_ c: MTLCommandBuffer) {
        let w = Float(softA.width), h = Float(softA.height)
        for (from, to, d) in [(colour!, softA!, SIMD2(1 / w, 0)), (softA!, softB!, SIMD2(0, 1 / h)), (softB!, softA!, SIMD2(2.4 / w, 0)), (softA!, softB!, SIMD2(0, 2.4 / h))] as [(MTLTexture, MTLTexture, SIMD2<Float>)] {
            let p = MTLRenderPassDescriptor()
            p.colorAttachments[0].texture = to
            p.colorAttachments[0].loadAction = .dontCare
            p.colorAttachments[0].storeAction = .store
            let e = c.makeRenderCommandEncoder(descriptor: p)!
            e.label = "Menu blur"
            var d = d
            e.setRenderPipelineState(blurPipeline)
            e.setFragmentBytes(&d, length: 8, index: 0)
            e.setFragmentTexture(from, index: 0)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            e.endEncoding()
        }
    }

    private func strip(_ scene: inout Scene) {
        if leftOut.contains(.people) { scene.people = [] }
        if leftOut.contains(.runes) { scene.runes = scene.runes.map { _ in [] } }
        if leftOut.contains(.fires) { for i in scene.bowls.indices { scene.bowls[i].burning = 0 }; scene.lights = []; scene.flares = [] }
        if leftOut.contains(.small) {
            scene.chips = []
            scene.particles = []
            scene.contacts = []
            scene.groundContacts = []
        }
    }

    // MARK: What to draw

    /// Which of the shadow maps something is in: the one around the board, the one of the whole site.
    private enum Casts { case everywhere, near, far, nowhere }
    private struct Item {
        var mesh: Mesh
        var look: Carving
        var material: Int
        var instances: Int
        var count: Int
        var casts = Casts.everywhere
        var shadowMesh: Mesh?  // a plainer shape will do
    }
    private struct DrawList {
        var carved: [Item] = []
        var tube = 0, gems = 0, gemCount = 0, blocks = 0, blockCount = 0
        var chips: [(at: Int, count: Int)] = []
        var crowd = Crowd.Load()
        var yard = SiteDrawing.Load()
        var wonder = WonderDrawing.Load()
    }

    /// The picture, or the part of it that one camera has.
    private struct Pane {
        var scene: Scene
        var list: DrawList
        /// Where the numbers about its camera lie.
        var frameAt: Int
        /// Where the camera's view begins and ends, and where what shows of it does, from the top of the picture (0...1).
        var frame = SIMD2<Float>(0, 1), shown = SIMD2<Float>(0, 1)
        /// The temple reaches from side to side, so nothing of what lies behind it can be seen here, neither the wonder nor the land.
        var isWalled = false

        func rows(of height: Int) -> Range<Int> {
            let from = Int((shown.x * Float(height)).rounded())
            return from..<max(from, Int((shown.y * Float(height)).rounded()))
        }
        /// From here on, everything is drawn through this camera and only where it shows.
        func open(_ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, _ size: SIMD2<Int>) {
            let tall = Double(size.y), rows = self.rows(of: size.y)
            e.setViewport(MTLViewport(originX: 0, originY: Double(frame.x) * tall, width: Double(size.x), height: Double(frame.y - frame.x) * tall, znear: 0, zfar: 1))
            e.setScissorRect(MTLScissorRect(x: 0, y: rows.lowerBound, width: size.x, height: rows.count))
            e.setVertexBuffer(memory, offset: frameAt, index: 2)
            e.setFragmentBuffer(memory, offset: frameAt, index: 2)
        }
        static func openAll(_ e: MTLRenderCommandEncoder, _ size: SIMD2<Int>) {
            e.setViewport(MTLViewport(originX: 0, originY: 0, width: Double(size.x), height: Double(size.y), znear: 0, zfar: 1))
            e.setScissorRect(MTLScissorRect(x: 0, y: 0, width: size.x, height: size.y))
        }
    }

    /// Leaves out what the temple hides. The shadows still need all of it, so they have a list of their own.
    private func wallOff(_ pane: inout Pane, _ h: Hour, _ arena: Arena) {
        pane.isWalled = true
        pane.list.wonder = WonderDrawing.Load()
        var carried = SiteScene()
        carried.capstones = pane.scene.site.capstones
        pane.list.yard = loadYard(pane.scene, carried, h, arena)
        for i in pane.scene.people.indices where pane.scene.people[i].at.z < Place.behind { pane.list.crowd.levels[i] = nil }
    }

    private func loadYard(_ scene: Scene, _ site: SiteScene, _ h: Hour, _ arena: Arena) -> SiteDrawing.Load {
        let low = clamp(1 - abs(h.sunElevation - 0.06) / 0.2)  // gold catches fire when the sun is low
        return yard.load(site, bowls: scene.bowls.enumerated().filter { !scene.hiddenBowls.contains($0.offset) }.map(\.element).map { ($0.at, $0.size, $0.burning * (1.6 + 1.0 * h.fire)) }, goldGlow: 0.06 + 0.42 * h.night + 0.25 * low, forecourt: scene.showsTemple, arena)
    }

    /// `other` has the same people and the same wonder, seen by another camera; `tall` is the height of that camera's picture in pixels.
    private func drawList(_ scene: Scene, _ h: Hour, _ arena: Arena, tall: Int? = nil, like other: DrawList? = nil) -> DrawList {
        var out = DrawList()
        out.crowd = other.map { crowd.load($0.crowd, seenIn: scene, tall: tall ?? size.y) } ?? crowd.load(scene, arena, tall: tall ?? size.y)
        if let other { out.wonder = other.wonder } else if let w = scene.wonder { out.wonder = wonders.load(w, arena) }
        out.yard = loadYard(scene, scene.site, h, arena)
        let gemFine = SIMD4<Float>(1.5, 1, 0.2, 0), stoneFine = SIMD4<Float>(1, 0.8, 0.6, 0.95)
        // The floor of the board lets no light through. On a phone it says so in both maps, since the ground right behind the temple is still
        // in the near one, or dotted lines of light would lie there: the gaps between the runes are narrower than the points of the maps.
        let inFront = Quality.isLight && scene.showsTemple ? Casts.near : .everywhere
        // front to back, so hidden pixels cost nothing
        for i in 0..<8 where !scene.runes[i].isEmpty {
            let look = tiles[i]
            let m = i == 7
                ? Self.material(look, environment: 0.85, fine: stoneFine, polish: 0.28, patina: 1, glow: 3)
                : Self.material(look, coat: 1, environment: 1.35, fine: gemFine, polish: 0.20, patina: 0.42, depth: 0.10, glow: i == 6 ? 2 : 1)
            out.carved.append(Item(mesh: i == 7 ? keystonePlate : plate, look: look, material: arena.push(m), instances: arena.push(scene.runes[i]), count: scene.runes[i].count,
                casts: i < 7 ? inFront : .everywhere, shadowMesh: i == 7 ? keystoneShadow : plateShadow))
        }
        let glazeFine = SIMD4<Float>(1, 0.8, 0.12, 0.22)
        let slabMaterials = slabs.map { arena.push(Self.material($0, coat: 1, environment: 1.1, fine: glazeFine, polish: 0.28, patina: 0.5, glow: 4)) }
        for s in scene.shards {
            out.carved.append(Item(mesh: shardMeshes[s.pattern][s.piece], look: slabs[s.slab], material: slabMaterials[s.slab], instances: arena.push(s.instance), count: 1))
        }
        if scene.showsTemple { out.carved.append(Item(
            mesh: templeMesh, look: frame, material: arena.push(Self.material(frame, base: -1.1, environment: 1.05, fine: stoneFine, polish: 0.24, patina: 0.7)),
            instances: arena.push(InstanceData(matrix_identity_float4x4)), count: 1, shadowMesh: templeShadow)) }
        for i in 0..<3 where !scene.slabs[i].isEmpty {
            out.carved.append(Item(mesh: slabPlate, look: slabs[i], material: slabMaterials[i], instances: arena.push(scene.slabs[i]), count: scene.slabs[i].count, casts: inFront))
        }
        let cells = (0..<64).map { InstanceData(.translation([Float($0 % 8) - Place.half, Float($0 / 8) - Place.half, Place.floor])) }
        if scene.showsTemple { out.carved.append(Item(
            mesh: floorPlate, look: floor, material: arena.push(Self.material(floor, base: -0.02, coat: 0.6, environment: 1.2, fine: SIMD4(1, 1, 0.2, 0), polish: 0.26, patina: 0.5)),
            instances: arena.push(cells), count: 64, casts: Quality.isLight ? .everywhere : .nowhere)) }

        out.tube = arena.push(InstanceData(.translation(Place.tube)))
        out.gemCount = scene.showsTemple ? 4 : 0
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
            e.set(item.look)
        }
        e.draw(item.mesh, memory, at: item.instances, count: item.count)
    }
    private func setStone(_ e: MTLRenderCommandEncoder) {
        var m = StoneMaterial.cut(scale: 3.2, bump: 1, dust: 0.1, tone: 0.8, worn: true)
        e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
        e.set(quarry)
    }
    private func drawGround(_ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, _ arena: Arena, in country: Country?) {
        var m = Self.material(paving, environment: 1, fine: SIMD4(1.1, 1, 1.2, 0.9), polish: 0.3, patina: 1)
        m.displaced = 0
        if let country { m.tint = country.paving }
        // lying flat, with a little of the sand's own height hidden under the temple
        let lie = simd_float4x4.translation([0, Place.ground - 1, 1]) * .rotation(simd_quatf(angle: -.pi / 2, axis: [1, 0, 0]))
        draw(Item(mesh: groundMesh, look: paving, material: arena.push(m), instances: arena.push(InstanceData(lie)), count: 1), e, memory, shading: true)
    }

    // MARK: Passes

    private func compute(_ c: MTLCommandBuffer, _ name: String) -> MTLComputeCommandEncoder {
        let d = MTLComputePassDescriptor()
        clock?.time(d, name)
        let e = c.makeComputeCommandEncoder(descriptor: d)!
        e.label = name
        return e
    }

    private func updateReflections(_ c: MTLCommandBuffer, _ hour: (hour: Hour, from: Int, to: Int, mix: Float)) {
        let want = SIMD3(Float(hour.from), Float(hour.to), hour.mix)
        if want.x == mixedFor.x, want.y == mixedFor.y, abs(want.z - mixedFor.z) < Quality.reflectionStep { return }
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

    private func updateSky(_ c: MTLCommandBuffer, _ look: inout SkyUniforms, hour: Float) {
        defer { look.cloudShare = Float(cloudBand) / Float(Quality.cloudBands) }
        // A level begins at dawn, wherever the menu was. Then what was begun for another hour is of no use.
        if abs(hour - lastHour) > 0.02 { cloudBand = 0 }
        lastHour = hour
        let isLate = abs(hour - older.hour) > 0.001 || abs(hour - newer.hour) > 0.001
        if Quality.isLight, cloudsReady, !isLate, turn % 2 == 1, abs(look.sunElevation - scattered) <= Quality.airStep { return }  // nobody sees a cloud move
        var u = look
        let e = compute(c, "Sky")
        func run(_ p: MTLComputePipelineState, _ textures: [MTLTexture], _ w: Int, _ h: Int) {
            e.setComputePipelineState(p)
            e.setBytes(&u, length: MemoryLayout<SkyUniforms>.stride, index: 0)
            for (i, t) in textures.enumerated() { e.setTexture(t, index: i) }
            let tw = p.threadExecutionWidth
            e.dispatchThreads(MTLSize(width: w, height: h, depth: 1), threadsPerThreadgroup: MTLSize(width: tw, height: p.maxTotalThreadsPerThreadgroup / tw, depth: 1))
        }
        if abs(u.sunElevation - scattered) > Quality.airStep {
            scattered = u.sunElevation
            run(scatter, [air, haze], air.width, air.height)
        }
        // Clouds drift slowly, so each frame makes one band of the next set of them, and more while the light turns.
        // All bands of a set are made for the same moment.
        if !cloudsReady { cloudBand = 0 }
        if cloudBand == 0 { (cloudLook, cloudHour) = (look, hour) }
        u = cloudLook
        let height = cloudsRaw.height / Quality.cloudBands, left = Quality.cloudBands - cloudBand
        let bands = !cloudsReady ? left : min(isLate ? Quality.cloudRush : 1, left), making = (0..<3).first { $0 != older.set && $0 != newer.set }!
        let first = cloudBand * height, end = first + bands * height
        u.firstRow = UInt32(first)
        run(march, [clouds, cloudsRaw], cloudsRaw.width, bands * height)
        // smoothing looks two rows ahead, so it stays two rows behind
        let from = max(first - 2, 0), to = bands == left ? cloudsRaw.height : end - 2
        u.firstRow = UInt32(from)
        run(smoothClouds, [cloudsRaw, cloudSets[making]], cloudsRaw.width, to - from)
        cloudBand += bands
        if cloudBand == Quality.cloudBands {
            cloudBand = 0
            older = cloudsReady ? newer : (making, cloudHour)
            newer = (making, cloudHour)
        }
        cloudsReady = true
        e.endEncoding()
    }

    private func shadows(_ c: MTLCommandBuffer, _ list: DrawList, _ memory: MTLBuffer, _ frameAt: Int, _ which: Int, in country: Country?) {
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
        for item in list.carved where item.casts == .everywhere || item.casts == (which == 0 ? .near : .far) {
            var i = item
            i.mesh = item.shadowMesh ?? item.mesh
            draw(i, e, memory, shading: false)
        }
        e.setRenderPipelineState(stoneShadow)
        if list.gemCount > 0 {
            e.draw(rod, memory, at: list.tube)
            e.draw(ball, memory, at: list.gems, count: list.gemCount)
        }
        e.draw(block, memory, at: list.blocks, count: list.blockCount)
        for (i, run) in list.chips.enumerated() { e.draw(chipShapes[i], memory, at: run.at, count: run.count) }
        if !leftOut.contains(.peopleShadows) { crowd.draw(list.crowd, e, memory, shadow: true) }
        if !leftOut.contains(.site) {
            yard.shadow(list.yard, e, memory, nearOnly: which == 0)
            if which == 1 { wonders.shadow(list.wonder, by: country, e, memory) }
        }
        e.endEncoding()
    }

    private func background(_ c: MTLCommandBuffer, _ look: SkyUniforms, _ far: FarUniforms, _ g: inout GradeUniforms, _ arena: Arena, _ panes: [Pane], in country: Country?) {
        let p = MTLRenderPassDescriptor()
        p.colorAttachments[0].texture = skyMS
        p.colorAttachments[0].resolveTexture = sky
        let isWalled = panes.contains { $0.isWalled }
        p.colorAttachments[0].loadAction = isWalled ? .clear : .dontCare
        p.colorAttachments[0].clearColor = MTLClearColor(red: Double(look.horizon.x), green: Double(look.horizon.y), blue: Double(look.horizon.z), alpha: 1)
        p.colorAttachments[0].storeAction = .multisampleResolve
        p.depthAttachment.texture = skyDepthMS
        p.depthAttachment.loadAction = .clear
        p.depthAttachment.clearDepth = 1
        p.depthAttachment.storeAction = .dontCare
        clock?.time(p, "Distance")
        let e = c.makeRenderCommandEncoder(descriptor: p)!
        e.label = "Distance"
        var u = look
        e.setFragmentTexture(reflectionsNow, index: 5)
        let tipGlow = 0.10 + 0.6 * clamp(1 - abs(look.sunElevation - 0.06) / 0.25) * (1 - look.night)
        for pane in panes where !pane.isWalled {
            pane.open(e, arena.buffer, [sky.width, sky.height])
            e.setFragmentBytes(&u, length: MemoryLayout<SkyUniforms>.stride, index: 0)
            e.setDepthStencilState(solid)
            if pane.scene.showsTemple {
                e.setRenderPipelineState(boardPipeline)
                e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            }
            if !leftOut.contains(.land) { landscape.draw(e, far, time: look.time, tipGlow: tipGlow, quarry: quarry, air: air, haze: haze, arena, in: country) }
            e.setDepthStencilState(readOnly)
            e.setRenderPipelineState(domePipeline)
            e.setFragmentTexture(air, index: 0)
            e.setFragmentTexture(haze, index: 1)
            e.setFragmentTexture(cloudSets[older.set], index: 2)
            e.setFragmentTexture(cloudSets[newer.set], index: 3)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            landscape.drawLamps(e, far, in: country)
        }
        e.endEncoding()

        func pass(_ target: MTLTexture, _ label: String, _ body: (MTLRenderCommandEncoder) -> Void) {
            let p = MTLRenderPassDescriptor()
            p.colorAttachments[0].texture = target
            p.colorAttachments[0].loadAction = isWalled ? .clear : .dontCare
            p.colorAttachments[0].storeAction = .store
            clock?.time(p, label)
            let e = c.makeRenderCommandEncoder(descriptor: p)!
            e.label = label
            if isWalled, let open = panes.first(where: { !$0.isWalled }) {  // and two rows more, for what looks a little further
                let rows = open.rows(of: target.height).clamped(to: 0..<target.height), from = max(rows.lowerBound - 2, 0)
                e.setScissorRect(MTLScissorRect(x: 0, y: from, width: target.width, height: min(rows.upperBound + 2, target.height) - from))
            }
            body(e)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            e.endEncoding()
        }
        pass(shafts, "Shafts") { e in
            e.setRenderPipelineState(shaftPipeline)
            e.setFragmentBytes(&g, length: MemoryLayout<GradeUniforms>.stride, index: 0)
            e.setFragmentTexture(sky, index: 0)
        }
        // a touch of depth of field: the distance is a little softer than the board. Across, and then down on the way back
        let k = 0.45 * Float(sky.height) / 700
        for (from, to, d) in [(sky!, skyBlur!, SIMD2(k / Float(sky.width), 0)), (skyBlur!, sky!, SIMD2(0, k / Float(sky.height)))] {
            pass(to, "Soften") { e in
                var d = d
                e.setRenderPipelineState(blurPipeline)
                e.setFragmentBytes(&d, length: 8, index: 0)
                e.setFragmentTexture(from, index: 0)
            }
        }
    }

    private func lens(_ c: MTLCommandBuffer, _ g: GradeUniforms, _ memory: MTLBuffer, _ panes: [Pane]) {
        let e = compute(c, "Lens")
        func run(_ p: MTLComputePipelineState, _ textures: [MTLTexture], _ out: MTLTexture, rows: Int? = nil) {
            e.setComputePipelineState(p)
            for (i, t) in textures.enumerated() { e.setTexture(t, index: i) }
            let tw = p.threadExecutionWidth
            e.dispatchThreads(MTLSize(width: out.width, height: rows ?? out.height, depth: 1), threadsPerThreadgroup: MTLSize(width: tw, height: p.maxTotalThreadsPerThreadgroup / tw, depth: 1))
        }
        var from = colour!
        for (i, t) in glow.enumerated() {
            var threshold = i == 0 ? g.threshold : 0
            e.setBytes(&threshold, length: 4, index: 0)
            run(bloomDown, [from, t], t)
            from = t
        }
        for i in stride(from: glow.count - 1, to: 0, by: -1) { run(bloomUp, [glow[i], glow[i - 1]], glow[i - 1]) }
        func shade(_ p: MTLComputePipelineState, _ textures: [MTLTexture], _ out: MTLTexture) {
            for pane in panes {
                let rows = pane.rows(of: out.height)
                var part = SIMD4(lowHalf: pane.frame, highHalf: pane.shown), first = UInt32(rows.lowerBound)
                e.setBuffer(memory, offset: pane.frameAt, index: 0)
                e.setBytes(&part, length: 16, index: 1)
                e.setBytes(&first, length: 4, index: 2)
                run(p, textures, out, rows: rows.count)
            }
        }
        shade(shadeFind, [depth, shadeA], shadeA)
        shade(shadeSmooth, [shadeA, depth, shadeB], shadeB)
        e.endEncoding()
    }
}
