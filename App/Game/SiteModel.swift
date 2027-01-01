import GameCore
import simd

/// What the worksite looks like: every laid stone, the earth ramp, the capstone. The finished pyramid closes around it at the end.
struct SiteScene {
    /// False while the crew builds something else.
    var isThere = false
    var stones: [InstanceData] = []
    /// Place and normal of every corner of the ramp, three to a triangle.
    var ramp: [Float] = []
    var sleepers: [InstanceData] = []
    var kerb: [InstanceData] = []
    /// Sand and rubble inside the walls of the courses that can be seen into.
    var sand: [simd_float4x4] = []
    /// How far the ramp has sunk into the ground.
    var rampDrop: Float = 0
    /// From the site's own space to the world.
    var base = matrix_identity_float4x4
    /// Golden capstones: the one in its place, and one on its way there.
    var capstones: [simd_float4x4] = []
    /// The stones are hidden under the casing.
    var isCased = false
    var showsSurveyLine = true
    /// It is taken away before the building gets so high that only the end of its beam can be seen.
    var showsCrane = true
    /// What the next level will bring, shown before it starts. The first two values of a tint are the heights between which it can be seen.
    var nextStones: [InstanceData] = []
    var nextCapstone: InstanceData?
}

final class SiteModel {
    private struct Look {
        let shift: SIMD3<Float>
        let tint: SIMD3<Float>
        let vary: Float
    }
    private let looks: [Look]
    /// The platform, the gate with its statues, the casing: everything but the stones.
    private let parts: WonderPlan?, shapes: [WonderBook.Shape]
    /// What of them is there, and the golden outline of what is not.
    private(set) var finery = WonderScene()
    private(set) var scene = SiteScene()
    private var shownStones = -1
    private var shownRamp: Float = -1
    private var shownPlace = SIMD4<Float>(repeating: .infinity), shownFinery = SIMD2<Float>(repeating: -1)

    init(_ site: Worksite, _ book: WonderBook?) {
        (parts, shapes) = (book?[.giza], book?.shapes ?? [])
        var dice = Dice(seed: 4242)
        looks = site.slots.map { s in
            let k = 0.84 + dice.unit() * 0.30, w = (dice.unit() - 0.5) * 0.10, at = s.at
            return Look(
                shift: SIMD3((dice.unit() - 0.5) * 0.022, 0, (dice.unit() - 0.5) * 0.022), tint: SIMD3(0.88, 0.69, 0.47) * k * SIMD3(1 - w, 1, 1 + w),
                vary: abs(at.x * 0.371 + at.y * 0.713 + at.z * 0.517).truncatingRemainder(dividingBy: 1))
        }
    }

    func update(_ site: Worksite, showsNext: Bool = false) {
        let place = SIMD4(site.centre, site.turn), moved = place != shownPlace
        shownPlace = place
        scene.isThere = true
        scene.base = .translation(site.centre) * .yawed(site.turn)

        let settling = site.plan.contains { site.slots[$0].isLaid && site.slots[$0].age < 0.4 }, uncovered = courses(site)
        let standing = (site.plan.lowerBound * 1000 + site.laid) * 100 + uncovered
        if moved || settling || standing != shownStones {
            shownStones = settling ? -1 : standing
            scene.stones = stones(site, upTo: uncovered)
        }
        let height = Worksite.height(after: site.rampLevel)
        if height < 0.05 || site.rampSunk >= 1 {  // no ramp yet, or no more
            shownRamp = -1
            scene.ramp.removeAll()
            scene.sleepers.removeAll()
            scene.kerb.removeAll()
        } else if moved || site.rampLevel != shownRamp {
            shownRamp = site.rampLevel
            buildRamp(site)
        }
        scene.sand = (0..<Worksite.courses).compactMap { c in
            let core = Worksite.core(c), full = site.fill(c)
            // under a finished course nobody sees it
            guard core > 0, full > 0.01, !(site.fill(min(c + 1, Worksite.courses - 1)) >= 1 && c + 1 < Worksite.courses) else { return nil }
            let high = full * Worksite.height(c)
            return scene.base * .place(SIMD3(0, Worksite.floor(c) + high / 2 - 0.02, 0), size: SIMD3(2 * core + 0.02, high, 2 * core + 0.02))
        }
        scene.rampDrop = site.rampSunk * (height + 0.6)

        scene.capstones = []
        if site.capstone > 0 {
            let u = site.capstone, k = mix(Self.carriedCapstone, 1, Self.spring(u)), ease = u * u * (3 - 2 * u)
            scene.capstones.append(scene.base * .translation([0, Worksite.summitHeight, 0]) * .yawed((1 - ease) * .pi) * .scale(SIMD3(repeating: k)))
        }
        scene.isCased = site.casing >= 1
        scene.showsSurveyLine = site.casing <= 0
        scene.showsCrane = site.layer < 2

        let whole = SIMD3<Float>(-9, 99, 0)
        scene.nextStones = !showsNext ? [] : site.plan.map { InstanceData(scene.base * .place(site.slots[$0].at, size: Self.size(site.slots[$0].course, gap: 0.03)), tint: whole) }
        scene.nextCapstone = nil
        if showsNext, site.layer == Wonder.levels - 1 {
            scene.nextCapstone = InstanceData(scene.base * .translation([0, Worksite.summitHeight, 0]), tint: whole)
        }
        let now = SIMD2(Float(site.layer), site.casing)
        if moved || now != shownFinery {
            shownFinery = now
            finery.standing = parts.map { self.standing(site, $0) } ?? []
        }
    }

    private static func size(_ course: Int, gap: Float) -> SIMD3<Float> { SIMD3(Worksite.stone(course) - gap, Worksite.height(course) - gap * 0.75, Worksite.stone(course) - gap) }

    /// The levels after which the platform gets its paint and gold, and the obelisks stand. All else comes at the very end: the casing slides down
    /// from the top with a bright edge, and the gate, the kings and the sphinxes rise before it, once the ramp is out of their way.
    private static let platformAfter = 1, obelisksAfter = 3
    private func standing(_ site: Worksite, _ plan: WonderPlan) -> [WonderScene.Run] {
        plan.pieces.indices.compactMap { i in
            let p = plan.pieces[i], t = WonderPlan.Piece.turned(p.turn), shape = shapes[p.shape]
            var one = InstanceData(scene.base * .translation(p.at) * .rotation(simd_quatf(vector: SIMD4(t.v, t.w))) * .scale(p.size)), isRising = false
            one.tint.w = 1e6
            switch p.stage {
            case 0: if site.layer < Self.platformAfter { return nil }
            case 1: if site.layer < Self.obelisksAfter { return nil }
            case 4: return nil  // the capstone, which somebody carries up
            default:
                guard site.casing > 0 else { return nil }
                guard site.casing < 1 else { break }
                isRising = true
                if p.stage == 3 {
                    one.tint.w = Self.edge(of: shape, site.casing)
                    (one.effect.y, one.effect.z) = (1, 2.2)
                } else {
                    let up = smooth(0.35, 1, site.casing)
                    guard up > 0 else { return nil }
                    one.tint.w = mix(shape.low.y, shape.high.y + 0.1, up)
                    one.effect.z = 1.6
                }
            }
            return WonderScene.Run(shape: p.shape, isRising: isRising, instances: [one])
        }
    }

    /// How many courses, from the ground, the casing has not closed over yet.
    private func courses(_ site: Worksite) -> Int {
        guard site.casing > 0, let p = parts?.pieces.first(where: { $0.stage == 3 }) else { return Worksite.courses }
        let edge = Self.edge(of: shapes[p.shape], site.casing)
        return (0..<Worksite.courses).count { Worksite.floor($0) < edge }
    }
    /// How low the casing has come.
    private static func edge(of shape: WonderBook.Shape, _ casing: Float) -> Float { mix(shape.high.y + 0.1, shape.low.y - 0.1, smooth(0, 1, casing)) }

    /// The capstone is small in the arms of whoever brings it, and grows into its place.
    static let carriedCapstone: Float = 0.20

    /// Overshoots a little before it settles.
    private static func spring(_ u: Float) -> Float { 1 + 2.4 * powf(u - 1, 3) + 1.4 * powf(u - 1, 2) }

    private func stones(_ site: Worksite, upTo uncovered: Int) -> [InstanceData] {
        // a stone deep inside is never seen
        var isFull = [Bool](repeating: true, count: Worksite.courses + 1)
        isFull[Worksite.courses] = false
        for s in site.slots where !s.isLaid { isFull[s.course] = false }
        var out: [InstanceData] = []
        for (i, s) in site.slots.enumerated() where s.isLaid && s.course < uncovered && (s.isFront || s.column == 0 || !isFull[s.course + 1]) {
            let l = looks[i], grow = mix(0.70, 1, Self.spring(clamp(s.age / 0.30)))
            let size = Self.size(s.course, gap: 0.016) * grow, at = s.at + l.shift - SIMD3(0, (Worksite.height(s.course) - 0.012) * (1 - grow) / 2, 0)
            out.append(InstanceData(scene.base * .place(at, size: size), vary: l.vary, tint: l.tint))
        }
        return out
    }

    /// Earth piled up from the foot to the course that is being laid, with sleepers across and rubble along its edges.
    private func buildRamp(_ site: Worksite) {
        let f = site.foot, height = Worksite.height(after: site.rampLevel), dx = site.head.x - f.x, dz = site.head.z - f.z
        let l = max((dx * dx + dz * dz).squareRoot(), 0.01), side = SIMD3(-dz / l, 0, dx / l), steps = 14
        var rings: [[SIMD3<Float>]] = []
        for i in -1...steps {  // it begins under the sand, a little before the foot
            let t: Float = i < 0 ? -0.4 / l : Float(i) / Float(steps) * (1 + 0.5 / l), y: Float = i < 0 ? -0.12 : max(0.02, height * min(1, t))
            let half = 0.92 + 0.05 * sin(Float(i) * 2.3), spread = 0.42 + 0.05 * sin(Float(i) * 1.7)
            let at = SIMD3(f.x + dx * t, f.y, f.z + dz * t)
            let profile: [(Float, Float)] = [(-(half + spread * (y + 0.2)), -0.25), (-half, y), (0, y + 0.03), (half, y), (half + spread * (y + 0.2), -0.25)]
            rings.append(profile.map { at + side * $0.0 + SIMD3(0, $0.1, 0) })
        }
        var out: [Float] = []
        func triangle(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ c: SIMD3<Float>) {
            var n = simd_normalize(simd_cross(b - a, c - a))
            if n.y < 0 { n = -n }
            for p in [a, b, c] { out += [p.x, p.y, p.z, n.x, n.y, n.z] }
        }
        for i in 0...steps {
            for j in 0..<4 {
                let a = rings[i][j], b = rings[i][j + 1], c = rings[i + 1][j + 1], d = rings[i + 1][j]
                triangle(a, b, c)
                triangle(a, c, d)
            }
        }
        let end = rings[steps + 1]
        for j in 1..<4 { triangle(end[0], end[j], end[j + 1]) }
        scene.ramp = out

        let yaw = atan2(dx, dz), pitch = atan2(height, l)
        func on(_ t: Float) -> SIMD3<Float> { SIMD3(f.x + dx * t, f.y + height * t, f.z + dz * t) }
        scene.sleepers = (0..<20).map { InstanceData(.translation(on((Float($0) + 0.7) / 20.6) + [0, 0.035, 0]) * .yawed(yaw, roll: .pi / 2)) }
        scene.kerb = (0..<52).map { n in
            let i = Float(n / 2), e: Float = n % 2 == 0 ? -1 : 1, t = (i + 0.5 + (e > 0 ? 0.3 : 0)) / 26.6, r = sin(i * 12.9 + e * 4.1) * 0.5 + 0.5
            let size = SIMD3(0.17 + 0.1 * r, 0.15 + 0.09 * r, l / 26 * (0.72 + 0.2 * r))
            return InstanceData(.translation(on(t) + [0, 0.06, 0] + side * (e * (0.90 + r * 0.06))) * .yawed(yaw + (r - 0.5) * 0.7, pitch: -pitch) * .scale(size), vary: r, tint: [0.50, 0.3375, 0.20])
        }
    }
}
