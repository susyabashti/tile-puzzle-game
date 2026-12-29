import Foundation
import GameCore
import Metal
import simd

/// Draws the people: 20 figures from one file, each with a face, a body and clothes of their own.
final class Crowd {
    /// Everybody in one frame, one after the other.
    struct Load {
        /// How finely each is drawn, 0 the finest and `plain` the simplest; nothing for those outside of the picture.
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
    /// For people who are small on the screen: about half of the triangles of level 2, on the same points, so that the paint still fits.
    /// Tools/people/plainer.py makes them. Level 3 has fewer yet, but its skin and clothes come out torn; it only throws shadows.
    private static let plain = 4
    private static let plainCorners: Data = {
        let d = try! Data(contentsOf: Bundle.main.url(forResource: "PeoplePlain", withExtension: "idx")!)
        precondition(d.count > 8 + tables.people.count * 8 && d.prefix(8).elementsEqual("PLAIN001".utf8), "PeoplePlain.idx is not what it should be")
        return d
    }()
    /// Where the corners of somebody's plain body begin in that file, and how many there are.
    private static let plainParts: [(at: Int, count: Int)] = plainCorners.withUnsafeBytes { file in
        let people = tables.people.count
        return (0..<people).map { i in
            let at = Int(file.loadUnaligned(fromByteOffset: 8 + i * 8, as: UInt32.self)), count = Int(file.loadUnaligned(fromByteOffset: 12 + i * 8, as: UInt32.self))
            return (8 + people * 8 + at * 2, count)
        }
    }
    /// What brings them to life, for `Crew`.
    static let figures = file.contents.people.map { p in
        var f = p.life
        (f.scale, f.girth) = (p.scale, p.girth)
        return f
    }

    /// What every picture needs of each of them, out of the big description.
    private struct One {
        let scale: Float, lids: SIMD3<Float>, isKing: Bool
        /// The bone that each dangling thing hangs from.
        let parents: SIMD4<Int32>
        /// Where in `starts` the shapes of this person begin, and how many of them belong to the body.
        let shapes: Int, bodyShapes: Int
    }
    /// The people and their shapes in flat tables, in memory that stays: shape n of a person moves the runs from `starts[shapes + n]` up to the next start.
    private struct Tables {
        let people: UnsafeBufferPointer<One>, starts: UnsafeBufferPointer<Int32>
        /// A run of points each, with metres to the step as `amount`, and which section of the body it belongs to.
        let runs: UnsafeBufferPointer<ShapeData>, sections: UnsafeBufferPointer<UInt8>
        /// The kilts, 48 points to a person.
        let kilts: UnsafeBufferPointer<SIMD3<Float>>
        /// For each point of a kilt how much of it goes with the left thigh, and how far it goes with a thigh that is raised, or behind.
        let drapes: UnsafeBufferPointer<SIMD3<Float>>

        init(_ all: [Contents.Person]) {
            func fixed<T>(_ list: [T]) -> UnsafeBufferPointer<T> {
                let p = UnsafeMutableBufferPointer<T>.allocate(capacity: list.count)
                _ = p.initialize(from: list)
                return UnsafeBufferPointer(p)
            }
            var people: [One] = [], starts: [Int32] = [0], runs: [ShapeData] = [], sections: [UInt8] = []
            for p in all {
                var parents = SIMD4<Int32>.zero
                for (k, s) in p.life.swings.prefix(Life.mostSwings).enumerated() { parents[k] = Int32(s.parent) }
                people.append(One(scale: p.scale, lids: p.lids, isKing: p.life.king, parents: parents, shapes: starts.count - 1, bodyShapes: p.targets.count - Life.firstOfBody))
                for t in p.targets.map({ $0 ?? [] }) {
                    for at in stride(from: 0, to: t.count, by: 5) {
                        var s = ShapeData()
                        (s.first, s.count, s.entry, s.amount) = (Int32(t[at]), Int32(t[at + 1]), Int32(t[at + 2]), Float(t[at + 3]))
                        runs.append(s)
                        precondition(t[at + 4] < 12, "a body has twelve sections")
                        sections.append(UInt8(t[at + 4]))
                    }
                    starts.append(Int32(runs.count))
                }
            }
            (self.people, self.starts, self.runs, self.sections) = (fixed(people), fixed(starts), fixed(runs), fixed(sections))
            kilts = fixed(all.flatMap { p in
                let r = p.life.kilt?.rest ?? Array(repeating: 0, count: Life.clothCount * 3)
                return (0..<Life.clothCount).map { SIMD3(r[$0 * 3], r[$0 * 3 + 1], r[$0 * 3 + 2]) }
            })
            drapes = fixed((0..<Life.clothCount).map { i in
                let a = Float(i / 4) * .pi / 6, low: Float = [0, 0.6, 0.9, 1][i % 4]
                return SIMD3(clamp(0.5 + sin(a)), smooth(-0.3, 0.5, cos(a)) * low, smooth(-0.3, 0.5, -cos(a)) * low)
            })
        }
    }
    private static let tables = Tables(file.contents.people)

    /// Points, corners and moves are drawn straight from the file, and `places` says where each begins in it.
    private let mapped, bodies, plainer: MTLBuffer
    private let places: (vertices: Int, indices: Int, moves: Int)
    private let pictures: [MTLTexture]
    private let tools: [Crew.Tool: Mesh]
    private let person, personShadow, painted, paintedShadow: MTLRenderPipelineState

    init(_ kit: PipelineKit) throws {
        let (contents, data, start) = Self.file
        func place(_ name: String, _ size: Int) -> Range<Int> { let b = contents.blocks[name]!; return start + b.at..<start + b.at + b.count * size }
        let points = place("vertices", 28), corners = place("indices", 2), moves = place("morphs", 6)
        places = (points.lowerBound, corners.lowerBound, moves.lowerBound)
        mapped = Self.begin(of: data, upTo: max(points.upperBound, corners.upperBound, moves.upperBound), kit.device)
        bodies = contents.people.map(Self.body).withUnsafeBytes { kit.device.makeBuffer(bytes: $0.baseAddress!, length: $0.count, options: .storageModeShared)! }
        plainer = Self.plainCorners.withUnsafeBytes { kit.device.makeBuffer(bytes: $0.baseAddress!, length: $0.count, options: .storageModeShared)! }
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

    /// The beginning of a file as a buffer. The file is mapped and stays so for good, so there is nothing to copy, and the system
    /// may drop those pages and read them again whenever memory is short.
    private static func begin(of data: Data, upTo end: Int, _ device: MTLDevice) -> MTLBuffer {
        data.withUnsafeBytes { file in
            let page = Int(getpagesize()), whole = (end + page - 1) / page * page, first = file.baseAddress!
            if Int(bitPattern: first) % page == 0, whole <= (file.count + page - 1) / page * page,
                let b = device.makeBuffer(bytesNoCopy: UnsafeMutableRawPointer(mutating: first), length: whole, options: .storageModeShared, deallocator: nil) { return b }
            return device.makeBuffer(bytes: first, length: end, options: .storageModeShared)!
        }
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
    private static func drape(_ kilt: Int, _ hips: Bone, _ left: Bone, _ right: Bone, into flesh: UnsafeMutablePointer<SIMD4<Float>>) {
        func place(_ p: SIMD3<Float>, _ b: Bone) -> SIMD3<Float> { b.x * p.x + b.y * p.y + b.z * p.z + b.t }
        let isLeftUp = simd_dot(left.y, hips.z) < 0, isRightUp = simd_dot(right.y, hips.z) < 0, all = tables
        for i in 0..<Life.clothCount {
            let p = all.kilts[kilt + i], d = all.drapes[i], at = place(p, hips)
            let goesLeft = (place(p, left) - at) * (isLeftUp ? d.y : d.z), goesRight = (place(p, right) - at) * (isRightUp ? d.y : d.z)
            flesh[i] = SIMD4(goesLeft * d.x + goesRight * (1 - d.x), 0)
        }
    }

    /// How hard a man works, 0...1, as his swollen muscles tell it: whichever is more, arms and back or legs. At rest they are at a tenth.
    private static func strain(_ targets: Life.Targets) -> Float {
        var most: Float = 0.1
        for k in 0..<8 where targets.index[k] == 18 || targets.index[k] == 19 { most = max(most, targets.weight[k]) }
        return clamp((most - 0.1) / 0.75)
    }

    /// What `load` returned last. Its lists are filled again, unless somebody still holds them.
    private var last = Load()
    /// Where the next run goes in each of somebody's lists of shapes.
    private let next = UnsafeMutableBufferPointer<Int32>.allocate(capacity: 16)

    /// How finely somebody is drawn, going by their height in pixels.
    /// `p`: the middle of the body as the camera sees it, `wide`: the tangent of half its angle.
    private static func fineness(_ scale: Float, _ p: SIMD4<Float>, _ wide: Float, _ aspect: Float, _ tall: Int) -> (level: Int?, isClose: Bool) {
        let half = -p.z * wide, pixels = 0.72 * scale / max(half, 0.01) * Float(tall)
        let isInside = half > 0 && abs(p.x) < half * aspect + 1.3 && abs(p.y) < half + 1.3
        return (isInside ? (pixels > 330 ? 0 : pixels > 180 ? 1 : pixels < Quality.plainPeople ? plain : 2) : nil, pixels > 330)
    }
    /// The same people in the same poses, as the camera of another scene sees them.
    func load(_ same: Load, seenIn scene: Scene, tall: Int) -> Load {
        var out = same
        let view = scene.camera.view, wide = tan(scene.camera.fov / 2)
        for i in scene.people.indices {
            out.levels[i] = Self.fineness(Self.tables.people[i].scale, view * SIMD4(scene.people[i].at + SIMD3(0, 0.75, 0), 1), wide, scene.camera.aspect, tall).level
        }
        return out
    }

    /// `tall`: the height of the picture in pixels.
    func load(_ scene: Scene, _ arena: Arena, tall: Int) -> Load {
        fill(&last, scene, arena, tall)
        return last
    }
    private func fill(_ out: inout Load, _ scene: Scene, _ arena: Arena, _ tall: Int) {
        out.levels.removeAll(keepingCapacity: true)
        out.tools.removeAll(keepingCapacity: true)
        out.shadowLevel = 3
        guard !scene.people.isEmpty else { return }
        let n = scene.people.count, all = Self.tables, view = scene.camera.view, wide = tan(scene.camera.fov / 2)
        precondition(n <= all.people.count && scene.bones.count >= n * Skeleton.boneCount, "more people than there are figures")
        let boneCount = Skeleton.boneCount + Life.mostSwings + Skeleton.helperCount, fleshCount = Life.jiggleCount + Life.clothCount
        let people = arena.room(for: n, PersonData.self), bones = arena.room(for: n * boneCount, Bone.self), flesh = arena.room(for: n * fleshCount, SIMD4<Float>.self)
        (out.people, out.bones, out.flesh) = (people.at, bones.at, flesh.at)
        for i in 0..<n {
            let who = all.people[i], one = scene.people[i], life = one.life, targets = life.targets, fine = Self.fineness(who.scale, view * SIMD4(one.at + SIMD3(0, 0.75, 0), 1), wide, scene.camera.aspect, tall)
            out.levels.append(fine.level)
            if fine.isClose, !Quality.isLight { out.shadowLevel = 2 }

            let to = bones.list + i * boneCount, soft = flesh.list + i * fleshCount
            scene.bones.withUnsafeBufferPointer { to.update(from: $0.baseAddress! + i * Skeleton.boneCount, count: Skeleton.boneCount) }
            // what dangles; before the first step in life it just follows
            for k in 0..<Life.mostSwings { to[Skeleton.boneCount + k] = k < life.swingCount && life.swings[k].y != .zero ? life.swings[k] : to[Int(who.parents[k])] }
            Skeleton.helpers(to, into: to + Skeleton.boneCount + Life.mostSwings)
            soft.update(from: life.jiggle, count: Life.jiggleCount)
            if life.cloth[3] != .zero {
                (soft + Life.jiggleCount).update(from: life.cloth, count: Life.clothCount)
            } else {
                Self.drape(i * Life.clothCount, to[0], to[11], to[14], into: soft + Life.jiggleCount)
            }

            var d = PersonData()
            d.gaze = life.eyes
            d.folds = life.folds
            // how wet, the time for what runs down, how hard he strains, how much dust lies on him: a king is washed every morning
            d.sweat = SIMD4(life.wet, scene.time, Self.strain(targets), who.isKing ? 0.12 : 1)
            (d.bones, d.flesh) = (Int32(i * boneCount), Int32(i * fleshCount))
            var lids = SIMD2(who.lids.x, who.lids.y + 0.0028 * d.folds.z)
            for k in 0..<8 where targets.weight[k] > 0 {
                let w = targets.weight[k]
                switch targets.index[k] {  // where that leaves the lids, for the shade they throw
                case 0: lids.x -= 0.0118 * w
                case 3: lids += SIMD2(0.0012, 0.0023) * w
                case 4: lids.x -= 0.0031 * w
                default: break
                }
            }
            d.lids = SIMD4(lowHalf: lids, highHalf: lids)
            people.list[i] = d
        }
        out.shapes = shapes(scene, people.list, arena)
        for (tool, list) in scene.tools where !list.isEmpty { out.tools.append((tool, arena.push(list), list.count)) }
    }

    /// Lists what every shape in use moves. A point looks only at the shapes of its own section of the body, so each person has a list for every section.
    private func shapes(_ scene: Scene, _ people: UnsafeMutablePointer<PersonData>, _ arena: Arena) -> Int {
        let all = Self.tables, next = next
        /// Every run of points that somebody's shapes move just now, and how strong the shape is.
        func eachRun(_ i: Int, _ use: (Int, Float) -> Void) {
            let life = scene.people[i].life, targets = life.targets, who = all.people[i]
            func each(_ n: Int, _ w: Float) { for run in Int(all.starts[who.shapes + n])..<Int(all.starts[who.shapes + n + 1]) { use(run, w) } }
            for k in 0..<8 where targets.weight[k] > 0 { each(Int(targets.index[k]), targets.weight[k]) }
            withUnsafeBytes(of: life.body) { body in
                let body = body.bindMemory(to: Float.self)
                for k in 0..<who.bodyShapes where body[k] > 0.004 { each(Life.firstOfBody + k, body[k]) }
            }
        }
        var count = 0
        for i in scene.people.indices { eachRun(i) { _, _ in count += 1 } }
        let out = arena.room(for: count, ShapeData.self)
        var begins = Int32(0)
        for i in scene.people.indices {
            // how long each list gets, then where it begins, then what is in it
            next.update(repeating: 0)
            eachRun(i) { run, _ in next[Int(all.sections[run])] += 1 }
            for k in next.indices { (next[k], begins) = (begins, begins + next[k]) }
            withUnsafeMutableBytes(of: &people[i].shapeStarts) { $0.copyMemory(from: UnsafeRawBufferPointer(next)) }
            eachRun(i) { run, w in
                let k = Int(all.sections[run])
                var s = all.runs[run]
                (s.amount, s.turn) = (s.amount * w, w / 100)
                out.list[Int(next[k])] = s
                next[k] += 1
            }
        }
        return out.at
    }

    /// People, then tools. Shadows are drawn of everybody, and of simpler bodies.
    func draw(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, shadow: Bool = false) {
        guard !load.levels.isEmpty else { return }
        e.setRenderPipelineState(shadow ? personShadow : person)
        e.setVertexBuffer(memory, offset: load.people, index: 1)
        e.setVertexBuffer(memory, offset: load.bones, index: 3)
        e.setVertexBuffer(bodies, offset: 0, index: 5)
        e.setVertexBuffer(mapped, offset: places.moves, index: 6)
        e.setVertexBuffer(memory, offset: load.shapes, index: 7)
        e.setVertexBuffer(memory, offset: load.flesh, index: 8)
        if !shadow {
            e.setFragmentBuffer(memory, offset: load.people, index: 1)
            e.setFragmentBuffer(bodies, offset: 0, index: 5)
            for (i, t) in pictures.enumerated() { e.setFragmentTexture(t, index: 8 + i) }
        }
        for (i, level) in load.levels.enumerated() {
            guard let level = shadow ? load.shadowLevel : level else { continue }
            let who = Self.file.contents.people[i], isPlain = level == Self.plain
            let part = isPlain ? Self.plainParts[i] : (at: places.indices + who.levels[level][0] * 2, count: who.levels[level][1])
            if !shadow { e.setCullMode(level < 2 ? .back : .none) }  // cloth has an inside of its own, except on the simplest bodies
            // Not with a `baseVertex`: the virtual graphics chip of macOS 26 tears everybody apart whose points begin beyond 65535.
            e.setVertexBuffer(mapped, offset: places.vertices + who.vertices[0] * 28, index: 0)
            e.drawIndexedPrimitives(
                type: .triangle, indexCount: part.count, indexType: .uint16, indexBuffer: isPlain ? plainer : mapped, indexBufferOffset: part.at, instanceCount: 1,
                baseVertex: 0, baseInstance: i)
        }
        e.setCullMode(.none)
        e.setRenderPipelineState(shadow ? paintedShadow : painted)
        for t in load.tools {
            if let mesh = tools[t.tool] { e.draw(mesh, memory, at: t.at, count: t.count) }
        }
    }
}
