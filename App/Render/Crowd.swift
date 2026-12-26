import Foundation
import GameCore
import Metal
import simd

/// Draws the people: 20 figures from one file, each with a face, a body and clothes of their own.
final class Crowd {
    /// Everybody in one frame, one after the other.
    struct Load {
        /// How finely each is drawn, 0 the finest; nothing for those outside of the picture.
        var levels: [Int?] = []
        var shadowLevel = 3
        var people = 0, bones = 0, shapes = 0, flesh = 0
        var tools: [(tool: Crew.Tool, at: Int, count: Int)] = []
    }

    /// The beginning of People.pack: who there is, and where in the file their points and pictures are.
    private struct Contents: Decodable {
        struct Block: Decodable { var at: Int, count: Int }
        struct Picture: Decodable { var at: Int, format: String, width: Int, height: Int, slices: Int, levels: Int }
        struct Person: Decodable {
            var vertices: [Int], levels: [[Int]]
            var head: Int32, body: Int32, wear: Int32
            var skin: SIMD3<Float>, dye: SIMD3<Float>, linen: SIMD3<Float>
            var scale: Float, girth: Float, ball: Float
            /// For every section of the body that a shape touches: first point, how many, its first entry in the list of moves, metres to the step, and the section.
            var targets: [[Double]?]
            var eyes: [SIMD3<Float>]
            /// Edges of the lids above and below the middle of the eye, and half their width.
            var lids: SIMD3<Float>
            var life: Figure
        }
        var blocks: [String: Block], textures: [String: Picture]
        var people: [Person]
    }
    private static let file: (contents: Contents, data: Data, start: Int) = {
        let data = try! Data(contentsOf: Bundle.main.url(forResource: "People", withExtension: "pack")!, options: .mappedIfSafe)
        let length = data.withUnsafeBytes { Int($0.loadUnaligned(fromByteOffset: 8, as: UInt32.self)) }
        return (try! JSONDecoder().decode(Contents.self, from: data[16..<16 + length]), data, 16 + length)
    }()
    /// What brings them to life, for `Crew`.
    static let figures = file.contents.people.map { p in
        var f = p.life
        (f.scale, f.girth) = (p.scale, p.girth)
        return f
    }

    private static let kilts = file.contents.people.map { p in
        let r = p.life.kilt?.rest ?? Array(repeating: 0, count: Life.clothCount * 3)
        return (0..<Life.clothCount).map { SIMD3(r[$0 * 3], r[$0 * 3 + 1], r[$0 * 3 + 2]) }
    }

    private let vertices, indices, moves, bodies: MTLBuffer
    private let pictures: [MTLTexture]
    private let tools: [Crew.Tool: Mesh]
    private let person, personShadow, painted, paintedShadow: MTLRenderPipelineState

    init(_ kit: PipelineKit) throws {
        let (contents, data, start) = Self.file
        func buffer(_ name: String, _ size: Int) -> MTLBuffer {
            let b = contents.blocks[name]!
            return data.withUnsafeBytes { kit.device.makeBuffer(bytes: $0.baseAddress! + start + b.at, length: b.count * size, options: .storageModeShared)! }
        }
        vertices = buffer("vertices", 28)
        indices = buffer("indices", 2)
        moves = buffer("morphs", 6)
        bodies = contents.people.map(Self.body).withUnsafeBytes { kit.device.makeBuffer(bytes: $0.baseAddress!, length: $0.count, options: .storageModeShared)! }
        pictures = ["headColour", "headDetail", "headFinish", "folds", "bodyColour", "bodyDetail", "bodyFinish", "wearColour", "wearDetail", "wearFinish"].map { name in
            data.withUnsafeBytes { Self.picture(contents.textures[name]!, $0.baseAddress! + start, kit.device) }
        }
        tools = [
            .chisel: Props.chisel().mesh(kit.device), .mallet: Props.mallet().mesh(kit.device), .sign: Props.sign().mesh(kit.device),
            .stretcher: Props.stretcher().mesh(kit.device),
        ]
        person = try kit.scene("personVertex", "personFragment")
        personShadow = try kit.shadow("personShadow")
        painted = try kit.scene("paintedVertex", "paintedFragment")
        paintedShadow = try kit.shadow("paintedShadow")
    }

    private static func body(_ p: Contents.Person) -> BodyData {
        var b = BodyData()
        let legs = p.life.legs, places = [legs.thigh, legs.shin].flatMap { [SIMD4($0.y0, $0.y1, $0.a.x, $0.a.y), SIMD4($0.b.x, $0.b.y, 0, 0)] }
        withUnsafeMutableBytes(of: &b.legPlaces) { to in places.withUnsafeBytes { to.copyMemory(from: $0) } }
        withUnsafeMutableBytes(of: &b.legShape) { to in (legs.thigh.r + legs.shin.r).withUnsafeBytes { to.copyMemory(from: $0) } }
        b.eyes = (SIMD4(p.eyes[0], p.ball), SIMD4(p.eyes[1], p.ball))
        (b.skin, b.dye, b.linen) = (p.skin, p.dye, p.linen)
        b.lidWidth = p.lids.z
        if let k = p.life.kilt?.rest { b.kiltStep = 3 / (k[1] - k[10]) }
        b.first = Int32(p.vertices[0])
        (b.head, b.body, b.wear) = (p.head, p.body, p.wear)
        return b
    }

    private static let formats: [String: MTLPixelFormat] = [
        "astc_4x4_srgb": .astc_4x4_srgb, "astc_5x5_srgb": .astc_5x5_srgb, "astc_6x6_srgb": .astc_6x6_srgb, "astc_8x8_srgb": .astc_8x8_srgb,
        "astc_4x4_ldr": .astc_4x4_ldr, "astc_5x5_ldr": .astc_5x5_ldr, "astc_6x6_ldr": .astc_6x6_ldr, "astc_8x8_ldr": .astc_8x8_ldr,
    ]
    /// A stack of pictures with all their sizes, straight from the file.
    private static func picture(_ p: Contents.Picture, _ blocks: UnsafeRawPointer, _ device: MTLDevice) -> MTLTexture {
        let d = MTLTextureDescriptor()
        d.textureType = .type2DArray
        d.pixelFormat = formats[p.format]!
        (d.width, d.height, d.arrayLength, d.mipmapLevelCount) = (p.width, p.height, p.slices, p.levels)
        d.usage = .shaderRead
        d.storageMode = .shared
        let t = device.makeTexture(descriptor: d)!, side = p.format.dropFirst(5).first!.wholeNumberValue!
        var at = blocks + p.at
        for slice in 0..<p.slices {
            for level in 0..<p.levels {
                let w = max(p.width >> level, 1), h = max(p.height >> level, 1), row = (w + side - 1) / side * 16, all = (h + side - 1) / side * row
                t.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: level, slice: slice, withBytes: at, bytesPerRow: row, bytesPerImage: all)
                at += all
            }
        }
        return t
    }

    /// Far away cloth has no weight: a kilt goes with the thighs, its front with one that is raised and its back with one that is behind.
    private static func drape(_ kilt: [SIMD3<Float>], _ hips: Bone, _ left: Bone, _ right: Bone, into flesh: inout [SIMD4<Float>]) {
        func place(_ p: SIMD3<Float>, _ b: Bone) -> SIMD3<Float> { b.x * p.x + b.y * p.y + b.z * p.z + b.t }
        for (i, p) in kilt.enumerated() {
            let a = Float(i / 4) * .pi / 6, own = clamp(0.5 + sin(a)), low: Float = [0, 0.6, 0.9, 1][i % 4], at = place(p, hips)
            func go(_ thigh: Bone) -> SIMD3<Float> {
                (place(p, thigh) - at) * (smooth(-0.3, 0.5, simd_dot(thigh.y, hips.z) < 0 ? cos(a) : -cos(a)) * low)
            }
            flesh.append(SIMD4(go(left) * own + go(right) * (1 - own), 0))
        }
    }

    /// How hard a man works, 0...1, as his swollen muscles tell it: whichever is more, arms and back or legs. At rest they are at a tenth.
    private static func strain(_ targets: Life.Targets) -> Float {
        var most: Float = 0.1
        for k in 0..<8 where targets.index[k] == 18 || targets.index[k] == 19 { most = max(most, targets.weight[k]) }
        return clamp((most - 0.1) / 0.75)
    }

    /// How finely somebody is drawn, going by their height in pixels.
    private static func fineness(_ who: Contents.Person, at: SIMD3<Float>, _ camera: Camera, _ tall: Int) -> (level: Int?, isClose: Bool) {
        let p = camera.view * SIMD4(at + SIMD3(0, 0.75, 0), 1), half = -p.z * tan(camera.fov / 2)
        let pixels = 0.72 * who.scale / max(half, 0.01) * Float(tall), isInside = half > 0 && abs(p.x) < half * camera.aspect + 1.3 && abs(p.y) < half + 1.3
        return (isInside ? (pixels > 330 ? 0 : pixels > 180 ? 1 : 2) : nil, pixels > 330)
    }
    /// The same people in the same poses, as the camera of another scene sees them.
    func load(_ same: Load, seenIn scene: Scene, tall: Int) -> Load {
        var out = same
        out.levels = scene.people.enumerated().map { Self.fineness(Self.file.contents.people[$0.offset], at: $0.element.at, scene.camera, tall).level }
        return out
    }

    /// `tall`: the height of the picture in pixels.
    func load(_ scene: Scene, _ arena: Arena, tall: Int) -> Load {
        var out = Load()
        guard !scene.people.isEmpty else { return out }
        let all = Self.file.contents.people
        var people: [PersonData] = [], bones: [Bone] = [], shapes: [ShapeData] = [], flesh: [SIMD4<Float>] = []
        var parts = [[ShapeData]](repeating: [], count: 12), helpers = [Bone](repeating: .zero, count: Skeleton.helperCount)
        for (i, one) in scene.people.enumerated() {
            let who = all[i], life = one.life, fine = Self.fineness(who, at: one.at, scene.camera, tall)
            out.levels.append(fine.level)
            if fine.isClose { out.shadowLevel = 2 }

            var d = PersonData()
            d.gaze = life.eyes
            d.folds = life.folds
            // how wet, the time for what runs down, how hard he strains, how much dust lies on him: a king is washed every morning
            d.sweat = SIMD4(life.wet, scene.time, Self.strain(life.targets), who.life.king ? 0.12 : 1)
            d.bones = Int32(bones.count)
            bones += scene.bones[i * Skeleton.boneCount..<(i + 1) * Skeleton.boneCount]
            // what dangles; before the first step in life it just follows
            for k in 0..<Life.mostSwings {
                let parent = k < who.life.swings.count ? who.life.swings[k].parent : 0
                bones.append(k < life.swingCount && life.swings[k].y != .zero ? life.swings[k] : bones[Int(d.bones) + parent])
            }
            helpers.withUnsafeMutableBufferPointer { to in
                scene.bones.withUnsafeBufferPointer { Skeleton.helpers($0.baseAddress! + i * Skeleton.boneCount, into: to.baseAddress!) }
            }
            bones += helpers
            d.flesh = Int32(flesh.count)
            flesh += UnsafeBufferPointer(start: life.jiggle, count: Life.jiggleCount)
            if life.cloth[3] != .zero {
                flesh += UnsafeBufferPointer(start: life.cloth, count: Life.clothCount)
            } else {
                Self.drape(Self.kilts[i], bones[Int(d.bones)], bones[Int(d.bones) + 11], bones[Int(d.bones) + 14], into: &flesh)
            }
            var lids = SIMD2(who.lids.x, who.lids.y + 0.0028 * life.folds.z)
            /// A point looks only at the shapes of its own section, so they are kept apart.
            func add(_ n: Int, _ w: Float) {
                guard let t = who.targets[n] else { return }
                for at in stride(from: 0, to: t.count, by: 5) {
                    var s = ShapeData()
                    (s.first, s.count, s.entry) = (Int32(t[at]), Int32(t[at + 1]), Int32(t[at + 2]))
                    (s.amount, s.turn) = (Float(t[at + 3]) * w, w / 100)
                    parts[Int(t[at + 4])].append(s)
                }
            }
            for k in parts.indices { parts[k].removeAll(keepingCapacity: true) }
            for k in 0..<8 where life.targets.weight[k] > 0 {
                let n = Int(life.targets.index[k]), w = life.targets.weight[k]
                switch n {  // where that leaves the lids, for the shade they throw
                case 0: lids.x -= 0.0118 * w
                case 3: lids += SIMD2(0.0012, 0.0023) * w
                case 4: lids.x -= 0.0031 * w
                default: break
                }
                add(n, w)
            }
            for k in 0..<who.targets.count - Life.firstOfBody where life.body[k] > 0.004 { add(Life.firstOfBody + k, life.body[k]) }
            d.lids = SIMD4(lowHalf: lids, highHalf: lids)
            withUnsafeMutableBytes(of: &d.shapeStarts) { to in
                let starts = to.bindMemory(to: Int32.self)
                for k in starts.indices {
                    starts[k] = Int32(shapes.count)
                    if k < parts.count { shapes += parts[k] }
                }
            }
            people.append(d)
        }
        out.people = arena.push(people)
        out.bones = arena.push(bones)
        out.shapes = arena.push(shapes)
        out.flesh = arena.push(flesh)
        for (tool, list) in scene.tools where !list.isEmpty { out.tools.append((tool, arena.push(list), list.count)) }
        return out
    }

    /// People, then tools. Shadows are drawn of everybody, and of simpler bodies.
    func draw(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, shadow: Bool = false) {
        guard !load.levels.isEmpty else { return }
        e.setRenderPipelineState(shadow ? personShadow : person)
        e.setVertexBuffer(vertices, offset: 0, index: 0)
        e.setVertexBuffer(memory, offset: load.people, index: 1)
        e.setVertexBuffer(memory, offset: load.bones, index: 3)
        e.setVertexBuffer(bodies, offset: 0, index: 5)
        e.setVertexBuffer(moves, offset: 0, index: 6)
        e.setVertexBuffer(memory, offset: load.shapes, index: 7)
        e.setVertexBuffer(memory, offset: load.flesh, index: 8)
        if !shadow {
            e.setFragmentBuffer(memory, offset: load.people, index: 1)
            e.setFragmentBuffer(bodies, offset: 0, index: 5)
            for (i, t) in pictures.enumerated() { e.setFragmentTexture(t, index: 8 + i) }
        }
        for (i, level) in load.levels.enumerated() {
            guard let level = shadow ? load.shadowLevel : level else { continue }
            let who = Self.file.contents.people[i], part = who.levels[level]
            if !shadow { e.setCullMode(level < 2 ? .back : .none) }  // cloth has an inside of its own, except on the simplest bodies
            e.drawIndexedPrimitives(
                type: .triangle, indexCount: part[1], indexType: .uint16, indexBuffer: indices, indexBufferOffset: part[0] * 2, instanceCount: 1,
                baseVertex: who.vertices[0], baseInstance: i)
        }
        e.setCullMode(.none)
        e.setRenderPipelineState(shadow ? paintedShadow : painted)
        for t in load.tools {
            if let mesh = tools[t.tool] { e.draw(mesh, memory, at: t.at, count: t.count) }
        }
    }
}
