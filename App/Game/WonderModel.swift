import Foundation
import GameCore
import simd

/// The shapes and plans of the wonders. Reading them takes a moment, so it begins as soon as the app does.
enum Wonders {
    static let book: WonderBook? = {
        func file(_ name: String) -> Data? { Bundle.main.url(forResource: name, withExtension: "pack").flatMap { try? Data(contentsOf: $0, options: .mappedIfSafe) } }
        guard let land = file("Wonders"), let buildings = file("Buildings") else { return nil }
        return WonderBook(land: land, buildings: buildings)
    }()
}

/// One of those six and the yard in front of it, as things to draw.
struct WonderScene {
    /// Copies of one shape. The fourth value of a tint is the height up to which it can be seen, for a statue that is still rising.
    struct Run {
        var shape: Int
        /// Which stone; nothing when the shape has its own colours.
        var stuff: Int?
        /// Not all of it is there yet.
        var isRising = false
        var instances: [InstanceData]
    }
    var standing: [Run] = []
    var yard: [Run] = []
    /// What the next level will bring, shown before it starts. The first two values of a tint are the heights between which it can be seen.
    var next: [Run] = []
}

/// Turns the pieces that are up, the crane and its ropes into things to draw.
final class WonderModel {
    private let book: WonderBook, plan: WonderPlan
    private(set) var scene = WonderScene()
    /// Pieces that share a shape, or that are courses of one and the same thing.
    private struct Group {
        let shape: Int
        let isRising: Bool
        var pieces: [Int] = []
    }
    private var groups: [Group] = []
    private let turns: [simd_quatf]
    private var shown = -1, isSettling = false
    private var shownCasing: Float = -1
    private var shownPlace = SIMD4<Float>(repeating: .infinity)
    /// What the yard is made of, in the order it is drawn: the stones last, and all else in the book's own colours. The shapes are looked up once, by their names.
    private enum Part: Int { case axle, beam, hook, mast, tray, wheel, rope, block }
    static let partNames = ["craneAxle", "craneBeam", "craneHook", "craneMast", "craneTray", "craneWheel", "rope", "block"]
    private var parts: [WonderScene.Run]

    init(_ book: WonderBook, _ plan: WonderPlan) {
        (self.book, self.plan) = (book, plan)
        turns = plan.pieces.map { let t = WonderPlan.Piece.turned($0.turn); return simd_quatf(vector: SIMD4(t.v, t.w)) }
        parts = Self.partNames.map { name in
            WonderScene.Run(shape: book.shapes.firstIndex { $0.name == name } ?? -1, stuff: name == "block" ? Self.limestone : nil, instances: [])
        }
        struct Key: Hashable { let shape: Int; let at: SIMD3<Float>? }
        var known: [Key: Int] = [:]
        for (i, p) in plan.pieces.enumerated() {
            let k = Key(shape: p.shape, at: p.part == nil ? nil : p.at)
            let g = known[k] ?? groups.count
            if g == groups.count {
                known[k] = g
                groups.append(Group(shape: p.shape, isRising: p.part != nil))
            }
            groups[g].pieces.append(i)
        }
    }

    func update(_ site: Craneyard, showsNext: Bool = false) {
        let place = SIMD4(site.centre, site.turn), base = simd_float4x4.translation(site.centre) * .yawed(site.turn)
        if place != shownPlace || site.changes != shown || isSettling || site.casing != shownCasing {
            (shownPlace, shown, shownCasing) = (place, site.changes, site.casing)
            isSettling = site.ages.contains { $0 >= 0 && $0 < 0.6 }
            scene.standing = standing(site, base)
        }
        yard(site, base)
        scene.next = showsNext ? next(site, base) : []
    }

    private func next(_ site: Craneyard, _ base: simd_float4x4) -> [WonderScene.Run] {
        var out: [WonderScene.Run] = []
        for g in groups {
            let shape = book.shapes[g.shape]
            var list: [InstanceData] = []
            for i in g.pieces where plan.pieces[i].stage == site.layer && site.ages[i] < 0 {
                let p = plan.pieces[i], l = p.part.map { mix(shape.low.y, shape.high.y, $0.from) } ?? -1e6, h = p.part.map { mix(shape.low.y, shape.high.y, $0.to) } ?? 1e6
                if g.isRising, !list.isEmpty {  // one statue, whole
                    list[0].tint.x = min(list[0].tint.x, l)
                    list[0].tint.y = max(list[0].tint.y, h)
                    continue
                }
                list.append(InstanceData(base * .translation(p.at) * .rotation(turns[i]) * .scale(p.size), tint: [l, h, 0]))
            }
            if !list.isEmpty { out.append(WonderScene.Run(shape: g.shape, isRising: g.isRising, instances: list)) }
        }
        return out
    }

    // MARK: The wonder

    /// Overshoots a little before it settles.
    private static func spring(_ u: Float) -> Float { 1 + 2.4 * powf(u - 1, 3) + 1.4 * powf(u - 1, 2) }

    private func standing(_ site: Craneyard, _ base: simd_float4x4) -> [WonderScene.Run] {
        // the colours come down over it from the top
        let sweep = mix(plan.top + 1.6, -1.4, smooth(0, 1, site.casing)), isSweeping = site.casing > 0 && site.casing < 1
        func look(_ i: Int) -> (tint: SIMD3<Float>, glow: Float) {
            let p = plan.pieces[i], height = (p.low.y + p.high.y) / 2, done = site.casing >= 1 ? 1 : clamp((height - sweep) / 1.2)
            let near = (height - sweep - 0.4) / 0.6
            return (mix(SIMD3(0.80, 0.77, 0.72), .one, done), isSweeping ? 0.40 * exp(-near * near) : 0)
        }
        var out: [WonderScene.Run] = []
        for g in groups {
            var list: [InstanceData] = [], isShort = false
            let shape = book.shapes[g.shape]
            if g.isRising {
                var top: Float = 0
                for i in g.pieces where site.ages[i] >= 0 {
                    guard let p = plan.pieces[i].part else { continue }
                    top = max(top, mix(p.from, p.to, smooth(0, 0.6, site.ages[i])))
                }
                guard top > 0, let i = g.pieces.last else { continue }
                let p = plan.pieces[i], l = look(i)
                var statue = InstanceData(base * .translation(p.at) * .rotation(turns[i]) * .scale(p.size), glow: l.glow, tint: l.tint)
                isShort = top < 0.999
                statue.tint.w = isShort ? mix(shape.low.y, shape.high.y, top) : 1e6
                list = [statue]
            } else {
                list.reserveCapacity(g.pieces.count)
                for i in g.pieces where site.ages[i] >= 0 {
                    let p = plan.pieces[i], l = look(i), age = site.ages[i], grow = age < 0.3 ? mix(0.70, 1, Self.spring(age / 0.3)) : 1
                    list.append(InstanceData(base * .translation(p.at) * .rotation(turns[i]) * .scale(p.size * grow), glow: l.glow, tint: l.tint))
                }
            }
            if !list.isEmpty { out.append(WonderScene.Run(shape: g.shape, isRising: isShort, instances: list)) }
        }
        return out
    }

    // MARK: The yard

    private static let limestone = 0
    private var stone: SIMD3<Float> { book.stuffs[Self.limestone].raw }

    private func yard(_ site: Craneyard, _ base: simd_float4x4) {
        // the lists keep their memory from one picture to the next
        scene.yard.removeAll(keepingCapacity: true)
        for i in parts.indices { parts[i].instances.removeAll(keepingCapacity: true) }
        let raw = stone
        func put(_ part: Part, _ m: simd_float4x4) { parts[part.rawValue].instances.append(InstanceData(m)) }
        func lay(_ m: simd_float4x4, vary: Float, tint: SIMD3<Float>) { parts[Part.block.rawValue].instances.append(InstanceData(m, vary: vary, tint: tint)) }

        // whoever brought a keystone set it down on the ground: it stands in a row with the others, framed in stone
        for h in site.honours { lay(base * .place(h.at + [0, 0.29, 0], size: [0.64, 0.58, 0.32]), vary: 0.2 + 0.15 * Float(h.slot % 5), tint: raw * 1.08) }

        if site.gone < 1 {
            for (i, s) in site.slabs.enumerated() {
                let left = 1 - smooth(0, 1, site.gone)
                lay(base * .place(s + [0, 0.08 * left, 0], turn: [0, Float(i) * 0.5 - 0.1, 0], size: SIMD3(0.92, 0.16, 0.62) * left), vary: 0.3 + 0.4 * Float(i), tint: raw)
            }
            // when it is no longer needed it is lowered and taken away
            let down = smooth(0, 1, site.gone), sunk = base * .translation([0, -down * 3.7, 0]), pivot = site.mast + [0, Craneyard.pivot, 0]
            var tip = site.tip
            tip.y = mix(tip.y, 0.4, smooth(0, 0.8, site.gone))
            put(.mast, sunk * .translation(site.mast))
            let y = simd_normalize(tip - pivot), x = simd_normalize(simd_cross(y, [0, 1, 0])), z = simd_cross(x, y), l = site.beam / 12
            put(.beam, sunk * simd_float4x4(SIMD4(x, 0), SIMD4(y * l, 0), SIMD4(z, 0), SIMD4(pivot, 1)))
            let wheel = site.wheelPlace
            put(.axle, sunk * .translation([wheel.x, 0, wheel.z]))
            put(.wheel, sunk * .translation(wheel) * .rotation(simd_quatf(angle: -site.wheelTurn, axis: [0, 0, 1])))

            func rope(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ r: Float) {
                let d = b - a, l = simd_length(d)
                guard l > 0.01 else { return }
                put(.rope, sunk * .translation(a) * .rotation(simd_quatf(from: [0, 1, 0], to: d / l)) * .scale([2 * max(r, Quality.thinnestRope), l, 2 * max(r, Quality.thinnestRope)]))
            }
            let under = pivot + z * (z.y < 0 ? 0.16 : -0.16)
            rope(wheel + [0, 0.12, -0.96], under, 0.020)
            rope(under, tip, 0.020)
            if site.gone <= 0 {
                let hook = site.hook
                put(.hook, base * .translation(hook))
                rope(hook + [0, 0.42, 0], tip, 0.020)
                for t in site.trayPlaces {
                    let place = simd_float4x4.translation(t.at) * .yawed(t.turn)
                    put(.tray, base * place)
                    guard t.hangs else { continue }
                    for x in [Float(-0.60), 0.60] {
                        for z in [Float(-0.48), 0.48] {
                            let ring = place * SIMD4(x, 0.17, z, 1)
                            rope(SIMD3(ring.x, ring.y, ring.z), hook + [0, 0.02, 0], 0.013)
                        }
                    }
                }
            }
        }
        for p in parts where p.shape >= 0 && !p.instances.isEmpty { scene.yard.append(p) }
    }
}
