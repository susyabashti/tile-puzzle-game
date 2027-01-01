import GameCore
import Metal
import simd

/// Draws the building site and everything on the forecourt around it.
final class SiteDrawing {
    /// Things of stone that share a shape and a way of being cut.
    fileprivate struct Run {
        var mesh: Mesh
        var material: StoneMaterial
        var memory: MTLBuffer
        var offset = 0
        var count = 1
        var isPainted = false
        /// Belongs to the temple at Giza; the other wonders have columns of their own.
        var isEgyptian = false
    }
    fileprivate struct Thing {
        var mesh: Mesh
        var memory: MTLBuffer
        var offset = 0
        var count = 1
        /// Stands by the board, where shadows are finest.
        var isNear = false
    }
    struct Load {
        fileprivate var stones: [Run] = []
        fileprivate var ramp = 0, rampCount = 0, rampPlace = 0
        fileprivate var painted: [Thing] = []
        fileprivate var capstones: Thing?
        /// What the next level brings.
        fileprivate var nextStones, nextCapstone: Thing?
        fileprivate var fixed: [Run] = []

        /// Empty again, but the lists keep their memory.
        fileprivate mutating func clear() {
            stones.removeAll(keepingCapacity: true)
            painted.removeAll(keepingCapacity: true)
            fixed.removeAll(keepingCapacity: true)
            (ramp, rampCount, rampPlace, capstones, nextStones, nextCapstone) = (0, 0, 0, nil, nil, nil)
        }
    }

    private let device: MTLDevice
    private let stone, paintedStone, painted, built: MTLRenderPipelineState
    private let ghostStone, ghostBuilt, ghostStoneDepth, ghostBuiltDepth: MTLRenderPipelineState
    private let stoneShadow, paintedShadow, builtShadow: MTLRenderPipelineState
    /// The golden top, and a plainer one for its shadow.
    private let capstone: (mesh: Mesh, plain: Mesh)?
    private let block, bed, sleeper, crane, line, bowl, coals: Mesh
    private var fixed: [Run] = []
    private var fixedPainted: [Thing] = []
    /// The last frame's list, whose memory is filled again.
    private var last = Load()

    init(_ kit: PipelineKit) throws {
        device = kit.device
        stone = try kit.scene("stoneVertex", "stoneFragment")
        paintedStone = try kit.scene("paintedStoneVertex", "stoneFragment")
        painted = try kit.scene("paintedVertex", "paintedFragment")
        built = try kit.scene("builtVertex", "builtFragment")
        ghostStone = try kit.scene("ghostStoneVertex", "ghostFragment", blend: .over)
        ghostBuilt = try kit.scene("ghostBuiltVertex", "ghostFragment", blend: .over)
        ghostStoneDepth = try kit.scene("ghostStoneVertex", "ghostFragment", blend: .hidden)
        ghostBuiltDepth = try kit.scene("ghostBuiltVertex", "ghostFragment", blend: .hidden)
        stoneShadow = try kit.shadow("stoneShadow")
        paintedShadow = try kit.shadow("paintedShadow")
        builtShadow = try kit.shadow("builtShadow")
        block = Solid.block(worn: 0.045).mesh(device)
        bed = Solid.block(worn: 0.01).mesh(device)
        // stored where it stands on the pyramid, but it is carried there first: its foot goes to the ground
        capstone = Wonders.book.flatMap { book in
            book[.giza]?.pieces.first { $0.stage == 4 }.map { p in
                let s = book.shapes[p.shape], pair = WonderShapes.built(s, in: book, kit.device), low = SIMD3((s.low.x + s.high.x) / 2, s.low.y, (s.low.z + s.high.z) / 2)
                func grounded(_ m: Mesh) -> Mesh { var m = m; for k in 0..<3 { m.box[k] -= low[k] }; return m }
                return (grounded(pair.mesh), grounded(pair.plain))
            }
        }
        sleeper = Props.sleeper().mesh(device)
        crane = Props.crane().mesh(device)
        line = Props.surveyLine(Worksite.platformHalf + 0.25).mesh(device)
        bowl = Props.bowl().mesh(device)
        coals = Props.coals().mesh(device)
        furnish()
    }

    /// Water for the crew: across, towards the eye, size.
    static let jars: [SIMD3<Float>] = [[-9.0, 0.7, 0.95], [-8.45, 0.45, 0.75], [-9.55, 0.35, 0.8], [8.9, 0.75, 0.9], [9.45, 1.1, 0.7]]

    /// What never moves: steps, jars, timber, the colonnade.
    private func furnish() {
        let y = Place.ground
        func run(_ mesh: Mesh, _ m: StoneMaterial, _ list: [InstanceData], painted: Bool = false, egyptian: Bool = false) {
            fixed.append(Run(mesh: mesh, material: m, memory: device.buffer(list), count: list.count, isPainted: painted, isEgyptian: egyptian))
        }

        let step = Solid.block(worn: 0.03).mesh(device), pale = SIMD3<Float>(0.80, 0.62, 0.41)
        var steps: [InstanceData] = []
        for i in 0..<7 { steps.append(InstanceData(.place([Float(i - 3) * 1.76, y + 0.06, -0.12], size: [1.74, 0.13, 2.6]), vary: 0.37, tint: pale)) }
        for i in 0..<6 { steps.append(InstanceData(.place([(Float(i) - 2.5) * 1.92, y + 0.19, -0.2], size: [1.90, 0.13, 2.0]), vary: 0.37, tint: pale)) }
        run(step, StoneMaterial.cut(scale: 0.8, bump: 0.35, dust: 0, tone: 0.6, pits: 0.5), steps)

        let clay: [SIMD3<Float>] = [[0.52, 0.24, 0.12], [0.60, 0.33, 0.17], [0.40, 0.19, 0.10]]
        run(Props.jar().mesh(device), StoneMaterial.cut(scale: 5, bump: 0.35, dust: 0, rough: 0.85), Self.jars.enumerated().map { i, j in
            InstanceData(.place([j.x, y, j.y], turn: [0, Float(i) * 1.7, 0], size: SIMD3(repeating: j.z)), vary: 0.37, tint: clay[i % 3])
        })

        let columns = [SIMD2<Float>(-12.4, -6.5), SIMD2(-14.6, -12.5), SIMD2(-16.8, -18.5)].map { InstanceData(.place([$0.x, y, $0.y], turn: [0, 0.3, 0]), vary: 0.37) }
        run(Props.column().mesh(device), StoneMaterial.cut(scale: 1.2, bump: 1, dust: 0.1), columns, painted: true, egyptian: true)
        run(step, StoneMaterial.cut(scale: 1.1, bump: 1, dust: 0.35),
            [InstanceData(.place([-14.6, y + 9.75, -12.5], turn: [0, atan2(2.2, 6), 0], size: [1.7, 1.1, 15.6]), vary: 0.37, tint: [0.66, 0.49, 0.32])], egyptian: true)

        fixedPainted.append(Thing(mesh: Props.logs().mesh(device), memory: device.buffer([InstanceData(.translation([-9.6, y, -1.3]))])))
    }

    func load(_ s: SiteScene, bowls: [(at: SIMD3<Float>, size: Float, heat: Float)], goldGlow: Float, forecourt: Bool, _ arena: Arena) -> Load {
        last.clear()
        fill(&last, s, bowls, goldGlow, forecourt, arena)
        return last
    }
    private func fill(_ out: inout Load, _ s: SiteScene, _ bowls: [(at: SIMD3<Float>, size: Float, heat: Float)], _ goldGlow: Float, _ forecourt: Bool, _ arena: Arena) {
        let memory = arena.buffer
        func run(_ mesh: Mesh, _ m: StoneMaterial, _ list: some Collection<InstanceData>) {
            if !list.isEmpty { out.stones.append(Run(mesh: mesh, material: m, memory: memory, offset: arena.push(each: list), count: list.count)) }
        }
        func paint(_ mesh: Mesh, _ list: some Collection<InstanceData>, near: Bool = false) {
            if !list.isEmpty { out.painted.append(Thing(mesh: mesh, memory: memory, offset: arena.push(each: list), count: list.count, isNear: near)) }
        }

        paint(bowl, bowls.lazy.map { InstanceData(.place($0.at, size: SIMD3(repeating: $0.size))) }, near: true)
        paint(coals, bowls.lazy.map { InstanceData(.place($0.at, size: SIMD3(repeating: $0.size)), glow: $0.heat) }, near: true)
        for r in fixed where r.isEgyptian ? s.isThere : forecourt { out.fixed.append(r) }
        if forecourt { out.painted += fixedPainted }
        if let capstone, !s.capstones.isEmpty {
            let list = s.capstones.map { InstanceData($0, glow: goldGlow) }
            out.capstones = Thing(mesh: capstone.mesh, memory: memory, offset: arena.push(list), count: list.count)
        }
        guard s.isThere else { return }

        let limestone = SIMD3<Float>(0.88, 0.69, 0.47), wide = 2 * Worksite.half(0) + 0.9
        if !s.isCased { run(block, StoneMaterial.cut(scale: 2.3, bump: 1.1, dust: 0.35, tone: 0.65, worn: true), s.stones) }
        let ground = InstanceData(s.base * .scale([wide, 0.10, wide]), vary: 0.37, tint: limestone * 0.92)
        run(bed, StoneMaterial.cut(scale: 1.1, bump: 1, dust: 0.8), (0...s.sand.count).lazy.map { $0 == 0 ? ground : InstanceData(s.sand[$0 - 1], vary: 0.61, tint: [0.62, 0.45, 0.28]) })
        run(block, StoneMaterial.cut(scale: 3, bump: 1, dust: 0.35, worn: true), s.kerb.lazy.map { var k = $0; k.model.columns.3.y -= s.rampDrop; return k })
        paint(sleeper, s.sleepers.lazy.map { var k = $0; k.model.columns.3.y -= s.rampDrop; return k })
        if !s.ramp.isEmpty {
            out.ramp = arena.push(s.ramp)
            out.rampCount = s.ramp.count / 6
            out.rampPlace = arena.push(InstanceData(.translation([0, -s.rampDrop, 0]), vary: 0.37, tint: [0.40, 0.27, 0.16]))
        }
        if s.showsCrane { paint(crane, CollectionOfOne(InstanceData(s.base * .translation([5.2, 0, -6.2])))) }
        if s.showsSurveyLine { paint(line, CollectionOfOne(InstanceData(s.base))) }
        if !s.nextStones.isEmpty { out.nextStones = Thing(mesh: block, memory: memory, offset: arena.push(s.nextStones), count: s.nextStones.count) }
        if let c = s.nextCapstone, let capstone { out.nextCapstone = Thing(mesh: capstone.plain, memory: memory, offset: arena.push(c)) }
    }

    func draw(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, quarry: Carving) {
        e.set(quarry)
        func set(_ m: StoneMaterial) {
            var m = m
            e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
        }
        e.setRenderPipelineState(stone)
        for r in load.stones + load.fixed where !r.isPainted {
            set(r.material)
            e.draw(r.mesh, r.memory, at: r.offset, count: r.count)
        }
        if load.rampCount > 0 {
            set(StoneMaterial.cut(scale: 1.3, bump: 0.9, dust: 0.7, tone: 0.5))
            drawRamp(load, e, memory)
        }
        e.setRenderPipelineState(paintedStone)
        for r in load.fixed where r.isPainted {
            set(r.material)
            e.draw(r.mesh, r.memory, at: r.offset, count: r.count)
        }
        if let c = load.capstones {
            e.setRenderPipelineState(built)
            e.draw(c.mesh, c.memory, at: c.offset, count: c.count)
        }
        e.setRenderPipelineState(painted)
        for p in load.painted { e.draw(p.mesh, p.memory, at: p.offset, count: p.count) }
    }

    /// The next level's work in golden light, its depth first, as at the other wonders.
    func drawGhosts(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, solid: MTLDepthStencilState, readOnly: MTLDepthStencilState) {
        guard load.nextStones != nil || load.nextCapstone != nil else { return }
        for (depth, stone, built) in [(solid, ghostStoneDepth, ghostBuiltDepth), (readOnly, ghostStone, ghostBuilt)] {
            e.setDepthStencilState(depth)
            for (pipeline, thing) in [(stone, load.nextStones), (built, load.nextCapstone)] {
                guard let t = thing else { continue }
                e.setRenderPipelineState(pipeline)
                e.draw(t.mesh, t.memory, at: t.offset, count: t.count)
            }
        }
    }

    /// Casts shadows into the map around the board (only what stands there) or into the one for the whole site.
    func shadow(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer, nearOnly: Bool) {
        e.setRenderPipelineState(stoneShadow)
        for r in (nearOnly ? load.fixed : load.stones + load.fixed) where !r.isPainted { e.draw(r.mesh, r.memory, at: r.offset, count: r.count) }
        if load.rampCount > 0, !nearOnly { drawRamp(load, e, memory) }
        e.setRenderPipelineState(paintedShadow)
        if !nearOnly { for r in load.fixed where r.isPainted { e.draw(r.mesh, r.memory, at: r.offset, count: r.count) } }
        for p in load.painted where p.isNear || !nearOnly { e.draw(p.mesh, p.memory, at: p.offset, count: p.count) }
        if let c = load.capstones, let capstone {
            e.setRenderPipelineState(builtShadow)
            e.draw(capstone.plain, c.memory, at: c.offset, count: c.count)
        }
    }

    private func drawRamp(_ load: Load, _ e: MTLRenderCommandEncoder, _ memory: MTLBuffer) {
        e.setVertexBuffer(memory, offset: load.ramp, index: 0)
        e.setVertexBuffer(memory, offset: load.rampPlace, index: 1)
        e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: load.rampCount)
    }
}

extension StoneMaterial {
    static func cut(scale: Float, bump: Float, dust: Float, rough: Float = 1, tone: Float = 1, pits: Float = 1, worn: Bool = false) -> StoneMaterial {
        StoneMaterial(scale: scale, bump: bump, roughness: rough, environment: 1, dust: dust, tone: tone, pits: pits, worn: worn ? 1 : 0, pad3: 0, pad0: 0, pad1: 0, pad2: 0)
    }
}
