import GameCore
import simd

/// Everything the renderer needs to know to draw one frame. The game fills it in; the renderer only reads it.
struct Scene {
    struct Shard {
        var slab: Int
        var pattern: Int
        var piece: Int
        var instance: InstanceData
    }

    var camera: Camera
    /// What an upright picture shows above the temple: the wonder, as another camera sees it.
    struct Above {
        var camera: Camera
        /// How much of the picture it takes, from the top.
        var share: Float
    }
    var above: Above?
    /// The same camera without the sway that follows the pointer, so sun and moon stay put.
    var steadyCamera: Camera
    /// Where the moon stands when the hour alone does not decide it.
    var moon: SIMD3<Float>?
    var hour: Float = 0
    var time: Float = 0
    /// How far one sees before the air begins to show.
    var clearAir: Float = 26
    var runes: [[InstanceData]] = Array(repeating: [], count: 8)
    var slabs: [[InstanceData]] = Array(repeating: [], count: 3)
    var shards: [Shard] = []
    var blocks: [InstanceData] = []
    var chips: [InstanceData] = []
    /// x, y, z and size of the soft shadow under each rune.
    var contacts: [SIMD4<Float>] = []
    /// The same under things that lie on the ground: x, z, half width and strength.
    var groundContacts: [SIMD4<Float>] = []
    var particles: [ParticleData] = []
    /// Everybody's skeletons, one after the other, where they are, and what faces, flesh and clothes are doing.
    var bones: [Bone] = []
    var people: [(at: SIMD3<Float>, life: Life)] = []
    var tools: [Crew.Tool: [InstanceData]] = [:]
    /// The pyramid and its ramp, or one of the other wonders and its crane.
    var site = SiteScene()
    var wonder: WonderScene?
    /// Where in the world this is.
    var place = Wonder.giza
    /// The outermost points of the wonder, so that the shadows take in all of it.
    var reach: [SIMD3<Float>] = []
    /// Bowls of fire: where they stand, how big they are, and how brightly each burns just now (0...1).
    var bowls: [(at: SIMD3<Float>, size: Float, burning: Float)] = []
    /// The four fires that light things around them: place and strength.
    var lights: [SIMD4<Float>] = []
    /// The lights of whatever is happening on the board, no more than a surface can look at.
    var flares: [Flare] = []
    /// Bowls that light the scene without being seen.
    var hiddenBowls: Set<Int> = []
    /// The temple with the board, and what lies on the forecourt. They go when the finished wonder is seen from beyond them.
    var showsTemple = true
    var patience: Float = 1
    var alarm: Float = 0
    var gems: SIMD4<Float> = .zero
    var fade: Float = 0
    /// How far out of focus everything lies, behind a menu.
    var soften: Float = 0
    /// Set while the world stands still behind a menu: two scenes with the same number look the same, but for `fade`.
    var moment: Int?
    /// Set when the interface hides all of the world, so none of it needs to be drawn.
    var isHidden = false
    /// The interface.
    var flats: [Flat] = []

    /// Ready for the next picture: everything that comes one by one is gone, but the lists keep their memory, so that filling them again takes none.
    mutating func clear() {
        for i in runes.indices { runes[i].removeAll(keepingCapacity: true) }
        for i in slabs.indices { slabs[i].removeAll(keepingCapacity: true) }
        var i = tools.startIndex
        while i != tools.endIndex {
            tools.values[i].removeAll(keepingCapacity: true)
            tools.formIndex(after: &i)
        }
        shards.removeAll(keepingCapacity: true)
        blocks.removeAll(keepingCapacity: true)
        chips.removeAll(keepingCapacity: true)
        contacts.removeAll(keepingCapacity: true)
        groundContacts.removeAll(keepingCapacity: true)
        particles.removeAll(keepingCapacity: true)
        people.removeAll(keepingCapacity: true)
        reach.removeAll(keepingCapacity: true)
        bowls.removeAll(keepingCapacity: true)
        lights.removeAll(keepingCapacity: true)
        flares.removeAll(keepingCapacity: true)
        (moon, site, wonder) = (nil, SiteScene(), nil)
    }
}

extension Scene {
    /// What another camera sees once the temple is out of the way: neither the board nor anything that happens on it or before it.
    func beyondTemple(_ camera: Camera) -> Scene {
        func isBeyond(_ i: InstanceData) -> Bool { i.model.columns.3.z < Place.behind }
        var s = self
        s.camera = camera
        s.above = nil
        s.showsTemple = false
        s.runes = runes.map { $0.filter(isBeyond) }  // the keystones that are set in the wonder stay
        s.slabs = slabs.map { _ in [] }
        s.shards = []
        s.contacts = []
        s.blocks = blocks.filter(isBeyond)
        s.chips = chips.filter(isBeyond)
        s.particles = particles.filter { $0.positionSize.z < Place.behind }
        for (i, b) in bowls.enumerated() where b.at.z > Place.behind { s.hiddenBowls.insert(i) }  // those that stand by the temple
        return s
    }
}

extension InstanceData {
    init(_ model: simd_float4x4, glow: Float = 0, line: Bool = false, vary: Float = 0, opacity: Float = 1, tint: SIMD3<Float> = .one) {
        self.init(model: model, effect: SIMD4(glow, line ? 1 : 0, vary, opacity), tint: SIMD4(tint, 1))
    }
}

extension simd_float4x4 {
    /// Scaled, then turned, then moved: what multiplying the three gives, without all the zeros and ones in them.
    static func placed(_ at: SIMD3<Float>, _ turn: simd_float4x4, _ size: SIMD3<Float>) -> simd_float4x4 {
        let none = SIMD4<Float>.zero  // added, it turns -0 into 0, as the products do
        return simd_float4x4(turn.columns.0 * size.x + none, turn.columns.1 * size.y + none, turn.columns.2 * size.z + none, SIMD4(at, 1))
    }
}

/// Where things stand. One unit is one cell of the board.
enum Place {
    static let half: Float = 3.5
    static let floor: Float = -0.1
    static let ground: Float = -5.55
    /// Whatever is further back stands behind the temple.
    static let behind: Float = -3
    /// Half of what the temple is wide. A picture that is no wider shows nothing beside it.
    static let wall: Float = 5
    static let tube = SIMD3<Float>(0, 4.77, 0.38)
    static let tubeLength: Float = 6.76
    static let tubeRadius: Float = 0.15
    static let sockets: [SIMD3<Float>] = [-1.38, -0.46, 0.46, 1.38].map { SIMD3($0, -4.86, 0.33) }
    static let gemRadius: Float = 0.225
}
