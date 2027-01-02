import Foundation
import GameCore
import simd

/// The living world: the board, the stones that fall out of it, the people who carry them, the wonder they build,
/// the light of the day and everything that sparkles.
final class Game {
    let board: Board
    let stones = RigidWorld(ground: Place.ground)
    private(set) var site: Site
    private(set) var crew: Crew
    /// The pyramid and the other six are built in different ways, and so they are drawn in different ways.
    private enum Model {
        case pyramid(Worksite, SiteModel), wonder(Craneyard, WonderModel)
        var site: Site {
            switch self {
            case .pyramid(let s, _): s
            case .wonder(let s, _): s
            }
        }
    }
    private var model: Model
    private(set) var particles = Particles()
    private var chips: [Chip] = []
    private var time: Float = 0
    /// Another number whenever anything may have moved. While it stays the same, so does the picture.
    private(set) var moment = 0

    /// 0 sunrise, 1 deep night. It follows the work, unless it is set by hand.
    var hour: Float = 0.05
    var heldHour: Float?

    private struct Fragment {
        let body: Body
        let slab: Int
        let pattern: Int
        let piece: Int
        let life: Float
    }
    private var fragments: [Fragment] = []
    private struct Stone {
        let body: Body
        let vary: Float
        let tint: SIMD3<Float>
    }
    private var blocks: [Stone] = []
    private struct Leaving {
        var at: SIMD3<Float>
        let seed: Float
        var age: Float = 0
        var body: Body?
    }
    private var keystones: [Leaving] = []
    /// Keystones that have found their place of honour.
    private var plaques: [(slot: Int, seed: Float)] = []
    private var golden: Body?

    /// Where the evening of a level has got to.
    private enum Stage { case playing, lastStones, celebration(since: Float), strike(since: Float) }
    private var stage = Stage.playing
    /// The same for whoever watches: how long the last stage has lasted.
    enum Phase { case playing, building, cheering(Float), striking(Float) }
    var phase: Phase {
        switch stage {
        case .playing: .playing
        case .lastStones: .building
        case .celebration(let since): .cheering(time - since)
        case .strike(let since): .striking(time - since)
        }
    }
    /// Which of the forty-nine levels is being played, and on which journey.
    private(set) var number: Int
    private(set) var lap = 0
    /// Which of the seven levels of this wonder that is.
    var layer: Int { number % Wonder.levels }
    var wonder: Wonder { Journey.wonder(of: number) }
    private var level: Level
    /// Goes on to the next level by itself, or tries again after a strike.
    var runsItself = true
    /// Nothing happens yet: the crew waits, the sun stands still and the runes stay where they are.
    var isWaiting = false
    /// How many seconds of patience are left.
    var secondsLeft: Int { Int((patience * level.patience).rounded()) }
    var shakes = true
    var isCalm = false { didSet { moment += 1 } }
    private var broken = 0
    /// How much of a tile each cell still shows, following the board, one column after the other.
    private var covers = Array(repeating: Float(0), count: 64)
    private var stonesMade = 0
    private var joy: Float = 0
    /// How long ago Ra was called.
    private(set) var sinceWrath: Float = 100
    /// Shows in golden light what this level is going to bring.
    var showsNext = false
    /// The list of levels stands beside the wonder.
    var showsLevels = false
    /// 0 open, 1 closed: the short dark between two days.
    private var curtain: Float = 0
    private var aspect: Float = 0
    /// How far to the side the forecourt can be seen.
    private var halfWidth: Float = 10
    private var emberClock: Float = 0

    /// The lights of whatever happens on the board.
    private var flares = Flares()
    /// How much each tile glows from within: it heats up under a rune that is about to burst, and what is left of it cools down again.
    private var heat = Array(repeating: Float(0), count: 64)
    /// The bridges of light that a star has thrown so far.
    private var arcs = (from: SIMD3<Float>.zero, count: 0, at: Float(-10))
    /// One kind of rune after the other twinkles.
    private var twinkle = (kind: 0, wait: Float(3))
    private var bloomClock: Float = 0

    private var shake: Float = 0
    private var pointer = SIMD2<Float>.zero
    private var isLeaning = false
    private var sway = SIMD2<Float>.zero
    private var gems = SIMD4<Float>.zero
    private var patience: Float = 1
    private var shownPatience: Float = 1

    var autoplay = false
    /// How long it looks at the board before each move.
    var thinks: Float = 0.4
    private var nextMove: Float = 1.2
    /// How long before a stone moves a finger is on the screen already.
    private static let reach: Float = 0.12
    private let fractures: [Fracture]
    /// Chance, for whatever stones do: with the same seed a level goes, and sounds, the same again.
    private var dice: Dice
    var sound: Sound?
    /// Hears of every sound as it is made, and how loud it is meant to be, for whoever wants it to be felt as well.
    var onRing: ((Sound.Name, Float) -> Void)?
    /// Time is only being skipped: nobody hears what happens in it.
    private var isSkipping = false
    /// The rune that was moved last.
    private var moved: SIMD2<Float>?
    private var hinted: Rune?
    private var charge = 0
    private var starAt: Float = -100
    private var matchAt: Float = -100
    /// When the last tile broke, the golden stone was set, and somebody in the crew was last heard.
    private var lastTileAt: Float = -100
    private var capstoneAt: Float = -100
    private var voiceAt: Float = -100
    /// Seconds until the crew grumbles again, and until the crane creaks.
    private var grumbleIn: Float = 1
    private var creakIn: Float = 2
    /// How far the wheel of the crane had turned, and how fast it goes: 0...1.
    private var wheelTurn: Float = 0
    private var wheelSpeed: Float = 0

    static let colours: [SIMD3<Float>] = [
        [1, 0.42, 0.05], [0.06, 0.25, 1], [0.05, 0.8, 0.32], [1, 0.06, 0.08], [0.55, 0.15, 1], [0.85, 0.92, 1], [1, 0.75, 0.3], [0.9, 0.7, 0.45],
    ]
    private static let spark = SIMD3<Float>(3.2, 2, 0.8)
    private static let gold = SIMD3<Float>(1, 0.70, 0.28)
    private static let dust = SIMD3<Float>(0.78, 0.56, 0.34)
    private static let limestone = SIMD3<Float>(0.95, 0.74, 0.51)

    init(number: Int = 0, fractures: [Fracture], seed: UInt64 = .random(in: 0...UInt64.max)) {
        level = Journey.level(number)
        board = Board(level: level)
        self.fractures = fractures
        dice = Dice(seed: seed)
        self.number = number
        model = Self.model(for: number)
        site = model.site
        stones.fixed = [Fixed(centre: [0, -4.95, -0.2], half: [5.3, 0.6, 0.62])]  // the sill of the temple
        crew = Crew(site: site, stones: stones)
        site.begin(layer: layer, loads: loads)
    }
    private static func model(for number: Int) -> Model {
        let layer = number % Wonder.levels
        let wonder = Journey.wonder(of: number)
        if wonder != .giza, let book = Wonders.book, let plan = book[wonder] {
            return .wonder(Craneyard(plan, layer: layer), WonderModel(book, plan))
        }
        let pyramid = Worksite(layer: layer)
        return .pyramid(pyramid, SiteModel(pyramid, Wonders.book))
    }
    /// The crew moves on to another wonder.
    private func moveOn() {
        model = Self.model(for: number)
        site = model.site
        crew = Crew(site: site, stones: stones)
        wheelTurn = 0
        settleDown()
    }

    /// How many blocks come out of the board in this level: one for every layer of tile, as many as the crew can carry in the time.
    private var loads: Int { min(max(board.tilesTotal + board.keystonesTotal, 18), 34) }

    /// Fits the site and the crew into what a window of this shape can see.
    func fit(aspect a: Float) {
        guard a != aspect else { return }
        aspect = a
        settleDown()
    }
    private func settleDown() {
        guard aspect > 0 else { return }
        let distance = Self.distance(aspect), half = Self.height(aspect) / 2 * aspect
        halfWidth = half
        switch model {
        case .pyramid:
            let spread = (distance + 19) / distance, x = clamp(half * spread - 5.6, 5.45 * spread + 2.3, 5.45 * spread + 5.8)
            site.place(centre: [x, Place.ground, -19], turn: 0.25, foot: [min(half * 1.22, x - 1.4), Place.ground, -6.6])
        case .wonder:  // straight on, with room for the crane before it
            let spread = (distance + 21.5) / distance, x = clamp(half * spread - 6.0, 5.45 * spread + 1.9, 5.45 * spread + 5.2)
            site.place(centre: [x, Place.ground, -21.5], turn: -0.05, foot: [min(half * 1.22, x - 1.4), Place.ground, -6.6])
        }
        crew.fit(halfWidth: half)
    }

    // MARK: Time

    /// The player thinks: nothing happens on the board, and nobody touches it. The crew goes on working, and broken pieces may still roll out,
    /// as long as none moves farther in a second than from one tile to the next.
    var isAtRest: Bool {
        guard case .playing = stage, !(autoplay && nextMove < Self.reach) else { return false }
        return board.isSettled && hold == nil && turned >= 1 && flares.isEmpty
            && stones.bodies.allSatisfy { $0.isAsleep || simd_length_squared($0.velocity) < 1 } && chips.allSatisfy { simd_length_squared($0.velocity) < 1 }
    }

    func update(_ frame: Float) {
        let dt = min(frame, 1 / 20)
        guard dt > 0 else { return }
        time += dt
        moment += 1
        if autoplay { playByItself(dt) }
        applyDrag()

        // the board moves in fine steps, always ending exactly at the moment the frame is shown
        let steps = max(1, Int((dt * 240 - 0.01).rounded(.up)))
        for _ in 0..<steps { board.step(dt / Float(steps)) }
        for e in board.takeEvents() { answer(e) }

        let stoneSteps = max(1, Int((dt * 120 - 0.01).rounded(.up)))
        for _ in 0..<stoneSteps { stones.step(dt / Float(stoneSteps)) }
        for i in stones.takeImpacts() { landed(i) }

        crew.update(dt, mood: mood)
        for e in crew.takeEvents() { answer(e) }

        particles.update(dt)
        chips.update(dt)
        updateLoose(dt)
        updateCovers(dt)
        ambience(dt)

        shake *= exp(-7 * dt)
        ease(&sway.x, to: pointer.x, rate: 3.6, dt)
        ease(&sway.y, to: pointer.y, rate: 3.6, dt)
        for i in 0..<4 { ease(&gems[i], to: i < board.charge ? 1 : 0, rate: 6, dt) }
        ease(&shownPatience, to: patience, rate: 5, dt)
        joy = max(0, joy - dt)
        sinceWrath += dt
        turned = min(1, turned + dt / turning)
        followTheDay(dt)
        murmur(dt)
    }

    // MARK: The course of a level

    private var mood: Crew.Mood {
        switch stage {
        case .strike: return .strike
        case .celebration: return .cheer
        case .lastStones: return .work
        case .playing: return joy > 0 ? .cheer : patience < 0.25 ? .grumble : .work
        }
    }

    private func followTheDay(_ dt: Float) {
        // the sun moves as the wonder grows
        var goal = 0.07 + 0.79 * site.progress, pace = dt * 0.02
        warn()
        switch stage {
        case .playing where isWaiting: goal = hour
        case .playing:
            patience -= dt / level.patience
            if patience <= 0 {
                patience = 0
                board.isLocked = true
                stage = .strike(since: time)
                ring(.walkout)
            }
        case .strike(let since):
            goal = hour
            if runsItself, time - since > 9 { darken(dt, then: number) }
        case .lastStones:
            crew.isLate = true
            crew.rush = clamp(1 + Float(site.loads - site.loadsLaid) / 16, 1, 1.45)
            guard site.isBuilt, !crew.isBusy else { break }  // the last block is up
            if site.needsCapstone {
                if golden == nil { golden = stones.add(.capstone, at: [0, -2, 0.9], half: SIMD3(0.226, 0.153, 0.226), velocity: [0.4, 3, 3], spin: [0, 1.5, 0]) }
                break
            }
            crew.rush = 1
            crew.isLate = false
            crew.celebrate(true)
            stage = .celebration(since: time)
            rejoice()
        case .celebration(let since):
            goal = 1
            pace = dt * 0.06
            // the ramp only goes once nobody is on it
            if site.isTopLayer, crew.isDown || time - since > 12 { site.finish() }
            if runsItself, time - since > (site.isTopLayer ? 17 : 9) { darken(dt, then: (number + 1) % Journey.count) }
        }
        hour += min(max(goal - hour, -dt), pace)
        if !isDarkening { curtain = max(0, curtain - dt / 1.2) }
        isDarkening = false
    }
    private var isDarkening = false

    /// The drums grow restless as patience runs out, and a horn sounds when there is little left.
    private func warn() {
        guard let sound else { return }
        var t: Float = 0
        if case .playing = stage, !isWaiting { t = (smooth(0.34, 0.10, patience) * 20).rounded() / 20 }
        if t != sound.tension { sound.tension = t }
        if patience > 0.30 { isWarned = false }
        if t > 0, patience < 0.20, !isWarned {
            isWarned = true
            ring(.warning)
        }
    }
    private var isWarned = false

    /// Darkness, and then a new morning for this level or the next.
    private func darken(_ dt: Float, then next: Int) {
        isDarkening = true
        curtain += dt
        if curtain >= 1 {
            curtain = 1
            begin(next)
        }
    }

    func begin(_ next: Int, lap: Int = 0) {
        let isElsewhere = Journey.wonder(of: next) != wonder
        number = next
        self.lap = lap
        level = Journey.level(next, lap: lap)
        level.seed = UInt64.random(in: 0...UInt64.max)
        isWaiting = false
        showsNext = false
        showsLevels = false
        hold = nil
        board.deal(level)
        board.isLocked = false
        stones.removeAll()
        blocks = []
        fragments = []
        keystones = []
        plaques = []
        golden = nil
        if isElsewhere { moveOn() }
        updateCovers(1)
        site.begin(layer: layer, loads: loads)
        crew.reset()
        crew.fit(halfWidth: halfWidth)
        stage = .playing
        broken = 0
        stonesMade = 0
        patience = 1
        shownPatience = 1
        joy = 0
        sinceWrath = 100
        hour = 0.05
        (moved, hinted, charge) = (nil, nil, 0)
        (lastTileAt, capstoneAt) = (-100, -100)
        // seconds get coarser the more of them a number has to hold, so the clock starts again now and then, between two levels
        if time > 3600 {
            (time, starAt, matchAt, voiceAt) = (0, -100, -100, -100)
            arcs.at = -10
        }
    }
    /// The wonder that begins with this level, finished, in the peace of the night.
    func showFinished(_ first: Int, lap: Int) {
        begin(first + Wonder.levels - 1, lap: lap)
        site.complete()
        rest(hour: 1)
    }
    /// The board stands still, and the crew waits in front of the wonder.
    func rest(hour h: Float) {
        isWaiting = true
        hour = h
        crew.celebrate(true, atOnce: true)
    }
    /// Lets some time pass at once.
    func skip(_ seconds: Float) {
        isSkipping = true
        for _ in 0..<Int(seconds * 60) { update(1 / 60) }
        isSkipping = false
    }
    /// Some of what is to pass at once, in steps as long as those of a slow display. The caller decides how many of them fit between two pictures.
    func stride() {
        isSkipping = true
        update(1 / 30)
        isSkipping = false
    }
    /// The crew brings up everything that is still lying about. Each call is one stride of it, and says whether there is more to do.
    func strideToEnd() -> Bool {
        if case .building = phase { stride() }
        if case .building = phase { return true }
        if case .cheering = phase { rejoice() }
        return false
    }
    /// Plays by itself to the end of the level, for pictures. Nobody loses patience.
    func playToEnd() {
        autoplay = true
        isSkipping = true
        for _ in 0..<400 * 60 {
            if case .cheering = phase { break }
            patience = max(patience, 0.3)
            update(1 / 60)
        }
        isSkipping = false
        autoplay = false
    }
    /// The crew goes back to work and has all its patience again.
    func persuade() {
        guard case .strike = stage else { return }
        patience = 1
        board.isLocked = false
        stage = .playing
    }
    /// Stones and people that are where nobody can be: under the ground, or far away.
    var strays: Int {
        func isLost(_ p: SIMD3<Float>) -> Bool { !(abs(p.x) < 60 && abs(p.z) < 60 && p.y > Place.ground - 0.6 && p.y < 30) }
        return blocks.filter { isLost($0.body.position) }.count + crew.places.filter(isLost).count
    }
    /// The time is up.
    func loseHeart() { patience = 0 }

    /// Follows the tiles as they break, a moment behind.
    private func updateCovers(_ dt: Float) {
        let layers = board.layers
        for c in 0..<8 { for r in 0..<8 { covers[c * 8 + r] += clamp((layers[c][r] > 0 ? 1 : 0) - covers[c * 8 + r], -dt * 5, dt * 5) } }
    }
    private func updateLoose(_ dt: Float) {
        fragments.removeAll { f in
            guard f.body.age > f.life else { return false }
            stones.remove(f.body)
            return true
        }
        for i in keystones.indices where keystones[i].body == nil {
            keystones[i].age += dt
            let u = clamp(keystones[i].age / 0.30), k = u * u * (3 - 2 * u)
            keystones[i].at.z = mix(0.02, 1.15, k)
            if u >= 1 {
                let body = stones.add(.keystone, at: keystones[i].at, half: SIMD3(0.44, 0.44, 0.16) * Self.keystoneSize, velocity: [0, 0, 0.5], spin: [-0.8, 0, 0], bounce: 0.1)
                body.tag = i
                keystones[i].body = body
            }
        }
    }
    /// A keystone shrinks a little on its way out, so that one worker can carry it.
    private static let keystoneSize: Float = 0.54

    // MARK: Hands

    private struct Hold {
        let rune: Rune
        let from: SIMD2<Float>
        var now: SIMD2<Float>
        var direction: SIMD2<Int>?
        var isSpent = false
        let began: Float
    }
    private var hold: Hold?

    func point(at screen: SIMD2<Float>?, _ camera: Camera) {
        if !isLeaning { pointer = screen ?? .zero }
        board.hovered = isWaiting || board.isLocked ? nil : screen.flatMap { rune(under: $0, camera) }
    }
    private func spot(_ screen: SIMD2<Float>, _ camera: Camera) -> SIMD2<Float> {
        let r = camera.ray(screen), t = (0.2 - camera.position.z) / r.z, p = camera.position + r * t
        return SIMD2(p.x + Place.half, p.y + Place.half)
    }
    private func rune(under screen: SIMD2<Float>, _ camera: Camera) -> Rune? {
        let p = spot(screen, camera)
        return board.rune(at: Int(p.x.rounded()), Int(p.y.rounded()))
    }
    func press(_ screen: SIMD2<Float>, _ camera: Camera) {
        guard !isWaiting, !board.isLocked, view == .board, let r = rune(under: screen, camera), r.kind != .keystone else { return }
        moved = r.place
        if let s = board.selected, s !== r, board.isSettled, abs(s.column - r.column) + abs(s.row - r.row) == 1 {
            board.swap(s, r)
            board.selected = nil
            return
        }
        let p = spot(screen, camera)
        hold = Hold(rune: r, from: p, now: p, began: time)
        board.selected = r
    }
    func move(_ screen: SIMD2<Float>, _ camera: Camera) {
        if !isLeaning { pointer = screen }
        hold?.now = spot(screen, camera)
    }
    func release() {
        guard let h = hold else { return }
        hold = nil
        if h.isSpent { return }
        guard let d = h.direction else { return }  // a tap leaves the rune selected
        let along = amount(h, d), quick = time - h.began < 0.25
        board.endDrag(commit: along > (quick ? 0.16 : 0.34))
        board.selected = nil
    }
    /// The hold ends and nothing was meant by it.
    func forget() {
        guard let h = hold else { return }
        hold = nil
        if !h.isSpent, h.direction != nil { board.endDrag(commit: false) }
        board.selected = nil
    }
    /// The camera follows how the device is held (-1...1) and no longer the pointer.
    func lean(_ p: SIMD2<Float>) {
        isLeaning = true
        pointer = p
    }
    private func amount(_ h: Hold, _ d: SIMD2<Int>) -> Float { simd_dot(h.now - h.from, SIMD2(Float(d.x), Float(d.y))) }

    /// The runes follow the hand; past the halfway point they are swapped.
    private func applyDrag() {
        guard var h = hold, !h.isSpent else { return }
        let d = h.now - h.from
        if max(abs(d.x), abs(d.y)) > 0.10 {
            let flat = abs(d.x) > abs(d.y) * (h.direction.map { $0.x != 0 ? 0.7 : 1.4 } ?? 1)
            h.direction = flat ? SIMD2(d.x > 0 ? 1 : -1, 0) : SIMD2(0, d.y > 0 ? 1 : -1)
        }
        if let way = h.direction {
            let along = amount(h, way)
            board.drag(h.rune, towards: way, amount: along)
            if along > 0.46 {
                board.endDrag(commit: true)
                board.selected = nil
                h.isSpent = true
            }
        }
        hold = h
    }

    private func playByItself(_ dt: Float) {
        guard !isWaiting else { return }
        nextMove -= dt
        if thinks > 0.4, !board.isSettled { nextMove = thinks }  // only what lies still can be thought about
        guard nextMove <= 0, board.isSettled, !board.isLocked, let m = board.possibleMove() else { return }
        nextMove = thinks
        moved = m.0.place
        board.swap(m.0, m.1)
    }

    // MARK: What is heard

    /// Lets something be heard from where it happens: to the left or to the right, and softer the farther it is away.
    private func ring(_ name: Sound.Name, step: Int = 0, at p: SIMD3<Float>? = nil, volume: Float = 1, pitch: Float = 1, after: Float = 0) {
        guard !isSkipping else { return }
        onRing?(name, volume)
        guard let sound else { return }
        if let p {
            sound.play(name, step: step, volume: volume * nearness(p), side: lens.project(p).x, pitch: pitch, after: after)
        } else {
            sound.play(name, step: step, volume: volume, pitch: pitch, after: after)
        }
    }
    /// 1 for whatever happens on the board, seen from where the camera stands while playing. The work at the wonder is about half as loud from there.
    private func nearness(_ p: SIMD3<Float>) -> Float { clamp(powf(max(30.8, isUpright ? Self.distance(aspect) : 0) / max(simd_distance(p, lens.position), 1), 1.5), 0.15, 1.15) }

    /// A star is spent. It is heard once, however many bridges it throws.
    private func ringStar(_ p: SIMD3<Float>) {
        guard time - starAt > 0.6 else { return }
        starAt = time
        ring(.star, at: p)
    }
    /// The crew is glad about something on the board, but not all the time.
    private func cheer(_ volume: Float, after: Float = 0.2) {
        guard time - voiceAt > 7 else { return }
        voiceAt = time
        ring(.cheer, volume: volume, after: after)
    }
    private func gasp() {
        guard time - voiceAt > 7 else { return }
        voiceAt = time
        ring(.gasp, at: SIMD3<Float>(any(-6, 6), Place.ground + 1, 3), after: any(0.15, 0.35))
    }
    /// The level is built, or the whole wonder.
    private func rejoice() {
        voiceAt = time
        guard site.isTopLayer else { return ring(.cheer) }
        let wait = max(0, 2.6 - (time - capstoneAt))  // the gong of the golden stone first
        ring(.wonderDone, after: wait)
        ring(.cheerBig, after: wait + 1.2)
    }
    /// What is heard because something goes on, and not because something happened.
    private func murmur(_ dt: Float) {
        if let h = board.hint {
            if h.0 !== hinted { ring(.hint, at: world(h.0.place)) }
            hinted = h.0
        } else {
            hinted = nil
        }
        if board.charge > charge { ring(.gem(board.charge), at: Place.sockets[min(board.charge, 4) - 1], after: 0.12) }
        charge = board.charge

        var speed: Float = 0
        if case .wonder(let yard, _) = model {
            speed = clamp(abs(yard.wheelTurn - wheelTurn) / dt / 0.9)
            wheelTurn = yard.wheelTurn
        }
        ease(&wheelSpeed, to: speed, rate: 6, dt)
        creakIn -= dt * wheelSpeed
        if creakIn < 0 {
            creakIn = any(1.5, 4.5)
            ring(.creak, at: site.world(SIMD3<Float>(2.2, 3.2, site.extent.front + 1)))
        }
        grumbleIn = mood == .grumble && !isWaiting ? grumbleIn - dt : max(grumbleIn, 1)
        if grumbleIn < 0 {
            grumbleIn = any(6, 11)
            ring(.grumble, at: SIMD3<Float>(any(-6, 7), Place.ground + 1, 3))
        }
    }
    /// Where we are and what goes on there, for the air and the music.
    var surroundings: Surroundings {
        let now = heldHour ?? hour, fire = clamp(Hour.at(now).hour.fire / 4.2)
        let mood: Surroundings.Mood = switch stage {
        case .playing: isWaiting ? .viewing : .playing
        case .lastStones: .building
        case .celebration: .feast
        case .strike: .strike
        }
        return Surroundings(place: wonder, hour: now, fire: fire, wheel: wheelSpeed * nearness(site.centre), mood: mood)
    }

    // MARK: What the board does to the world

    private func world(_ p: SIMD2<Float>, _ z: Float = 0.5) -> SIMD3<Float> { SIMD3(p.x - Place.half, p.y - Place.half, z) }
    private func any(_ a: Float, _ b: Float) -> Float { dice.range(a, b) }
    private func around(_ a: Float) -> SIMD2<Float> { SIMD2(cos(a), sin(a)) }

    private func answer(_ event: BoardEvent) {
        switch event {
        case .swapped: ring(.slide, at: moved.map { world($0) })
        case .refused: ring(.refuse, at: moved.map { world($0) })
        case .matched(let kind, let combo, let runes):
            ring(.match(kind), step: combo - 1, volume: matchAt == time ? 0.7 : 1)  // two at once share the moment
            matchAt = time
            if runes > 3 { ring(.flourish, volume: runes > 4 ? 1 : 0.8) }
        case .chained(let combo, let at):
            if combo > 3 { cheer(0.6 + 0.1 * Float(min(combo, 7) - 3)) }
            let k = Float(min(combo, 6))
            particles.chain(combo, at: world(at, 0.62))
            flares.add(Flare(at: world(at, 1.1), colour: Radiance.gold, strength: 4 + 1.6 * k, reach: 2.6 + 0.5 * k, life: 0.5))
            if combo > 3 { lightTemple(Radiance.gold, 2 + 0.8 * k) }
        case .popped(let kind, let at, let combo):
            burst(kind, world(at), combo)
            if let name = Sound.Name.pop(kind) { ring(name, at: world(at)) }
            if kind == .star { ringStar(world(at)) }  // two stars at once throw no bridges
        case .tileBroken(let c, let r, let isBare, let isLast):
            patience = min(1, patience + level.grace / level.patience)
            broken += 1
            crew.lookUp()
            if any(0, 1) < 0.03 { gasp() }
            breakTile(c, r, isBare: isBare)
            if isLast { lastTile(world(SIMD2(Float(c), Float(r)), 0)) }
        case .bareMatch: break
        case .born(let kind, let at):
            particles.birth(kind, at: world(at, 0.7))
            flares.add(Flare(at: world(at, 0.95), colour: Radiance.of(kind), strength: 6, reach: 2.4, life: 0.5))
            ring(kind == .star ? .bornStar : .born, at: world(at))
        case .landed(let kind, let at, let speed):
            ring(.land, at: world(at), volume: clamp(speed / 15))
            if speed > 4 { particles.landing(at: world(at, 0.42), hard: clamp((speed - 3) / 12)) }
            if kind == .keystone, speed > 4 {
                shake = max(shake, 0.35)
                ring(.boulder, at: world(at), volume: clamp(speed / 15, 0.3, 0.9))
                puff(world(at + SIMD2(0, -0.4)), 5, 0.4)
            }
        case .beam(let kind, let at): beam(kind, world(at, 0.62))
        case .arc(let kind, let from, let to): arc(kind, world(from), world(to))
        case .wrath:
            sinceWrath = 0
            particles.callRa(from: Place.sockets)
            flares.add(Flare(at: Particles.ra + [0, 0, 0.35], colour: Radiance.gold, strength: 14, reach: 6, life: 1.6, fadeIn: 0.4))
            lightTemple(Radiance.molten, 7)
            shake = max(shake, 0.4)
            ring(.wrath)
        case .struck(let at):
            particles.strike(at: world(at, 0.6))
            flares.add(Flare(at: world(at, 1.0), colour: Radiance.gold, strength: 7, reach: 2.2, delay: 0.08, life: 0.36))
            shake = max(shake, 0.25)
            ring(.bolt, at: world(at))
        case .keystoneOut(let seed, let at, _):
            keystones.append(Leaving(at: world(at, 0.02), seed: seed))
            particles.keystoneLeaves(at: world(at, 0))
            flares.add(Flare(at: world(at, 1.4), colour: Radiance.gold, strength: 13, reach: 5, life: 1.0, fadeIn: 0.08))
            patience = min(1, patience + 20 / level.patience)
            joy = 2.2
            ring(.keystoneFree, at: world(at))
            cheer(0.7, after: 0.5)
        case .redrawn:
            ring(.shuffle)
            sweep([0.75, 0.88, 1], 7, from: 4.4, to: -4.4)
        case .cleared:
            ring(.levelClear, after: max(0, 1.2 - (time - lastTileAt)))  // the breath after the last tile is held first
            particles.triumph()
            sweep(Radiance.gold, 13, from: -4.8, to: 5.2)
            lightTemple(Radiance.gold, 9)
            stage = .lastStones
        }
    }

    // MARK: What the crew does

    private func answer(_ event: Crew.Event) {
        switch event {
        case .lifted(let b):
            ring(.lift, at: b.position)
            if b.role != .block || any(0, 1) < 0.25 { ring(.effort, at: b.position, after: 0.08) }
            puff(b.position - [0, b.half.y, 0], 2, 0.6, tint: 0.9)
        case .handedOver(let b):
            ring(.stoneSet, at: b.position, volume: 0.9)
            puff(b.position - [0, b.half.y, 0], 1, 0.4, tint: 0.95)
        case .laid(let b, let slot, let at):
            ring(.stoneSet, at: at)
            puff(at + [0, 0.1, 0.3], 3, 0.6, tint: 0.95)
            if b === golden {
                golden = nil
                shake = max(shake, 0.5)
                capstoneAt = time
                ring(.capstone)
                for _ in 0..<26 {
                    let a = around(any(0, 6.28)), v = any(1, 5)
                    particles.add(Particle(at: at + [0, 0.5, 0.3], velocity: SIMD3(a.x * v, a.y * v + 1, 0), gravity: 1.5, drag: 1.5, size: 0.30, endSize: 0.03, colour: Self.spark, life: any(1, 2)))
                }
                particles.add(Particle(at: at + [0, 0.5, 0.5], size: 1, endSize: 9, colour: Self.spark, opacity: 0.9, life: 1.3))
            }
            if let slot, let i = keystones.firstIndex(where: { $0.body === b }) {
                plaques.append((slot, keystones[i].seed))
                particles.add(Particle(at: at + [0, 0, 0.6], size: 0.8, endSize: 2.4, colour: Self.spark * 0.7, opacity: 0.8, life: 0.9, fadeIn: 0.05))
            }
            keystones.removeAll { $0.body === b }
            blocks.removeAll { $0.body === b }
        case .tapped(let at):
            ring(.chisel, at: at)
            for _ in 0..<3 {
                particles.add(Particle(kind: .dust, at: at, velocity: [any(-0.7, 0.7), any(0.7, 1.7), any(0, 1)], gravity: 5, size: 0.05, endSize: 0.02, colour: light(on: Self.dust), opacity: 0.9, life: 0.4, fadeIn: 0.01))
            }
        case .fainted(let at):
            ring(.gasp, at: at)
            ring(.bodyFall, at: at)
            for _ in 0..<14 {
                let a = any(0, 2 * .pi), v = any(0.3, 1.1)
                particles.add(Particle(
                    kind: .dust, at: at + [any(-0.6, 0.6), 0.06, any(-0.15, 0.15)], velocity: [cos(a) * v, any(0.1, 0.5), sin(a) * v * 0.6], size: 0.2, endSize: any(0.6, 1.1),
                    colour: light(on: Self.dust), opacity: 0.4, life: any(0.8, 1.6)))
            }
        case .stepped(let at):
            if nearness(at) > 0.75 { ring(.step, at: at) }
            particles.add(Particle(kind: .dust, at: at + [0, 0.05, 0], velocity: [0, 0.15, 0], size: 0.10, endSize: 0.35, colour: light(on: Self.dust), opacity: 0.28, life: 0.8))
        }
    }

    /// A bar of light runs over the whole board, from one height to another.
    private func sweep(_ colour: SIMD3<Float>, _ strength: Float, from low: Float, to high: Float) {
        let speed = (high - low) / 0.95
        flares.add(Flare(at: [0, low, 1.0], along: [4.6, 0, 0], colour: colour, strength: strength, reach: 2.6, velocity: [0, speed, 0], life: 1.2, fadeIn: 0.05))
    }
    /// Light runs up both sides of the temple.
    private func lightTemple(_ colour: SIMD3<Float>, _ strength: Float, delay: Float = 0) {
        for x in [Float(-4.6), 4.6] {
            flares.add(Flare(
                at: [x, 0, 1.0], along: [0, 4.5, 0], from: [x, -4.5, 1.0], growth: 0.35, colour: colour, strength: strength, reach: 1.9, delay: delay, life: 0.8, fadeIn: 0.05))
        }
    }
    private func lastTile(_ p: SIMD3<Float>) {
        lastTileAt = time
        ring(.lastTile)
        particles.lastTile(at: p)
        flares.add(Flare(at: p + [0, 0, 1.5], colour: Radiance.water, strength: 16, reach: 8.5, delay: 0.08, life: 1.0, fadeIn: 0.12))
        lightTemple(Radiance.water, 9, delay: 0.25)
    }

    /// A rune is spent: the sign of its kind, light on its neighbours, and pieces of the stone and gold it was made of.
    private func burst(_ kind: RuneKind, _ p: SIMD3<Float>, _ combo: Int) {
        let c = Self.colours[kind.rawValue], chain = Float(min(max(combo, 1), 6) - 1)
        particles.burst(kind, at: p, combo: combo)
        flares.add(Flare(at: p + [0, 0, 0.4], colour: Radiance.of(kind), strength: 8 + chain, reach: 2.7 + 0.15 * chain, life: 0.44))
        for i in 0..<11 {
            let a = around(any(0, 6.28)), v = any(0.8, 3.4), isGold = i % 3 == 0, s = any(0.035, 0.085) * (isGold ? 0.8 : 1)
            chips.append(Chip(
                at: p + SIMD3(a * any(0.05, 0.3), any(-0.35, 0)), velocity: SIMD3(a.x * v, a.y * v + 1.6, any(1.6, 5.2)),
                size: SIMD3(s * any(0.8, 1.7), s, s * any(0.5, 1)), colour: isGold ? Self.gold : c * 0.8 + 0.02, metal: isGold ? 1 : 0, roughness: isGold ? 0.26 : 0.12,
                glow: isGold ? 0 : 0.9, life: any(0.9, 1.7)))
        }
    }

    private func puff(_ p: SIMD3<Float>, _ n: Int, _ spread: Float = 0.3, tint: Float = 1) {
        for _ in 0..<n {
            let a = around(any(0, 6.28)), v = any(0.4, 1.8)
            particles.add(Particle(
                kind: .dust, at: p + SIMD3(a * 0.3 * spread, 0), velocity: SIMD3(a.x * v * spread, a.y * v * spread * 0.8 + 0.5, any(0, 0.9)), gravity: -0.12, drag: 2.2,
                size: any(0.35, 0.7), endSize: any(1.0, 1.9), angle: any(0, 6.28), turning: any(-0.6, 0.6), colour: light(on: Self.dust) * tint, opacity: any(0.28, 0.5), life: any(0.7, 1.5), fadeIn: 0.05))
        }
    }
    /// Dust has no surface to light, so it borrows its brightness from the hour.
    private func light(on c: SIMD3<Float>) -> SIMD3<Float> {
        let h = Hour.at(heldHour ?? hour).hour
        return c * h.dust * mix(.one, h.key, 0.55)
    }

    private static func turnOf(_ c: Int, _ r: Int) -> (slab: Int, quarter: Int) { ((c * 5 + r * 3) % 3, (c * 7 + r * 11) % 4) }
    /// Every tile where it lies, one column after the other. Only its glow and its layers ever change.
    private static let tiles: [(slab: Int, tile: InstanceData)] = (0..<64).map { i in
        let c = i / 8, r = i % 8, look = turnOf(c, r), at = SIMD3(Float(c) - Place.half, Float(r) - Place.half, Place.floor)
        return (look.slab, InstanceData(.translation(at) * .tilt([0, 0, Float(look.quarter) * .pi / 2]), vary: Float((c * 13 + r * 7) % 11)))
    }

    /// The slab under a rune cracks into its own pieces, and the blocks the crew will use come out of it.
    private func breakTile(_ c: Int, _ r: Int, isBare: Bool) {
        let look = Self.turnOf(c, r), centre = world(SIMD2(Float(c), Float(r)), Place.floor)
        let q = simd_quatf(angle: Float(look.quarter) * .pi / 2, axis: [0, 0, 1])
        let pattern = dice.below(fractures.count)
        for (i, piece) in fractures[pattern].pieces.enumerated() {
            let from = q.act(SIMD3(piece.centre, 0.05)), out = simd_length(SIMD2(from.x, from.y)) > 0.01 ? simd_normalize(SIMD2(from.x, from.y)) : .zero
            let small = 1 - min(1, piece.area / 0.16), v = SIMD3(out * any(0.6, 2.6), 0) + [any(-0.5, 0.5), any(-0.6, 1.4), any(3.2, 5.6) + small * 1.6]
            let body = stones.add(
                .shard, at: centre + from, half: [piece.half.x, piece.half.y, 0.05], turn: Turn(v: q.imag, w: q.real), velocity: v,
                spin: [any(-6, 6), any(-6, 6), any(-3, 3)], bounce: 0.22)
            fragments.append(Fragment(body: body, slab: look.slab, pattern: pattern, piece: i, life: any(1.4, 2.3)))
        }
        for _ in 0..<5 {
            let s = any(0.025, 0.055)
            chips.append(Chip(
                at: centre + [any(-0.4, 0.4), any(-0.4, 0.4), 0.15], velocity: [any(-2.4, 2.4), any(0.6, 4), any(2, 5)], size: [s * any(1, 1.6), s, s],
                colour: Self.limestone * any(0.5, 0.75), life: any(1.0, 1.8)))
        }
        // as many blocks as the wonder needs, spread evenly over all the tiles
        let done = Float(broken) / Float(max(board.tilesTotal, 1)), due = Int((Float(site.loads - board.keystonesTotal) * done).rounded())
        let corners: [SIMD2<Float>] = [[-0.25, -0.24], [0.25, 0.24], [0.25, -0.24], [-0.25, 0.24]]
        for i in 0..<max(0, due - stonesMade) {
            let o = corners[i % 4], half = SIMD3<Float>(0.211 * any(0.95, 1.03), 0.174, 0.191 * any(0.95, 1.03))
            let body = stones.add(
                .block, at: centre + [o.x, o.y, 0.42 + Float(i / 4) * 0.45], half: half, turn: Turn(axis: [any(-1, 1), any(-1, 1), any(-1, 1)], angle: any(-0.25, 0.25)),
                velocity: [o.x * any(0.4, 5), any(0.9, 2.6), any(3.0, 4.6)], spin: [any(-4, 4), any(-3, 3), any(-4, 4)], bounce: 0.16)
            blocks.append(Stone(body: body, vary: any(0, 1), tint: Self.limestone * any(0.93, 1.05)))
        }
        stonesMade = max(stonesMade, due)
        puff(centre + [0, 0, 0.35], 3, 0.8)
        particles.tileBreaks(at: centre, isBare: isBare)
        flares.add(Flare(at: centre + [0, 0, 0.75], colour: Radiance.molten, strength: 6, reach: 2.3, life: 0.38, fadeIn: 0.02))
        if isBare {  // then the clear blue under it lights up
            flares.add(Flare(at: centre + [0, 0, 0.6], colour: Radiance.water, strength: 6, reach: 2.0, delay: 0.10, life: 0.8, fadeIn: 0.12))
        }
        shake = max(shake, 0.10)
        ring(isBare ? .shatter : .crack, at: centre)
    }

    private func landed(_ i: Impact) {
        switch i.role {
        case .block where i.speed > 2.2:
            ring(.stoneFall, at: i.at, volume: clamp(i.speed / 11))
            if i.onGround, i.speed > 3.5 { puff(i.at, 3, 0.9, tint: 0.9) }
        case .keystone where i.speed > 2.5:
            ring(.boulder, at: i.at, volume: clamp(i.speed / 9))
            shake = max(shake, clamp(i.speed / 11))
            puff(i.at, 14, 1.8, tint: 0.95)
        case .capstone where i.speed > 2: ring(.stoneFall, at: i.at, volume: clamp(i.speed / 8), pitch: 1.12)
        // a small piece rings higher than a big one
        case .shard where i.speed > 2: ring(.pebble, at: i.at, volume: clamp(i.speed / 9), pitch: clamp(powf(0.21 / max(i.size, 0.05), 0.6), 0.82, 1.28))
        default: break
        }
    }

    private func beam(_ kind: RuneKind, _ p: SIMD3<Float>) {
        ring(.beam, at: p)
        shake = max(shake, 0.45)
        particles.beams(kind, at: p)
        let c = Radiance.of(kind), z: Float = 1.0, half: Float = 4.4
        flares.add(Flare(at: [0, p.y, z], along: [half, 0, 0], from: [p.x, p.y, z], colour: c, strength: 9, reach: 2.4, life: 0.6, fadeIn: 0.03))
        flares.add(Flare(at: [p.x, 0, z], along: [0, half, 0], from: [p.x, p.y, z], colour: c, strength: 9, reach: 2.4, life: 0.6, fadeIn: 0.03))
    }
    private func arc(_ kind: RuneKind, _ a: SIMD3<Float>, _ b: SIMD3<Float>) {
        let isFirst = arcs.from != a || time - arcs.at > 0.4
        arcs = (from: a, count: isFirst ? 0 : arcs.count + 1, at: isFirst ? time : arcs.at)
        particles.arc(kind, from: a, to: b, order: arcs.count)
        ring(.arc, at: b, after: 0.018 * Float(arcs.count))
        if isFirst { ringStar(a) }
        if isFirst { flares.add(Flare(at: a + [0, 0, 0.6], colour: [1, 0.88, 0.70], strength: 9, reach: 3.2, life: 0.6)) }
        flares.add(Flare(at: b + [0, 0, 0.5], colour: Radiance.of(kind), strength: 5, reach: 2.0, delay: 0.10 + 0.018 * Float(arcs.count), life: 0.4))
        shake = max(shake, 0.3)
    }

    private typealias Fire = (at: SIMD3<Float>, size: Float, burning: Float)
    /// The four bowls of fire: two by the temple, and two at the wonder that burn up when night falls.
    private func lightBowls(_ out: inout [Fire]) {
        let fire = Hour.at(heldHour ?? hour).hour.fire, finished: Float = site.casing > 0.3 ? 2.0 : 1.43
        let r = site.extent.half + 1.0
        let late = clamp((fire - 1.6) / 2) * finished
        func light(_ at: SIMD3<Float>, _ size: Float, _ burning: Float) { out.append((at, size, burning * flicker(at.x))) }
        light([-6.45, Place.ground, 0.55], 1, 1)
        light([halfWidth + 1.25, Place.ground, 0.10], 1, 1)
        light(site.world([-r, 0, 3.2]), 0.66, late)
        light(site.world([r, 0, 3.2]), 0.66, late)
    }
    private func flicker(_ x: Float) -> Float { 0.95 + 0.20 * sin(time * 11 + x) + 0.13 * sin(time * 23.7 + x * 2) }

    /// The flames of the wonder itself, on its altars and in the hands of its statues, once what holds them is up. A great fire burns by day as well.
    private func eachTorch(_ use: (Fire) -> Void) {
        let fires: [WonderPlan.Fire], fire = Hour.at(heldHour ?? hour).hour.fire
        switch model {
        case .wonder(let yard, _): fires = yard.plan.fires.filter { $0.stage < yard.layer || ($0.stage == yard.layer && yard.isBuilt) }
        case .pyramid: fires = site.casing > 0.9 ? Wonders.book?[.giza]?.fires ?? [] : []
        }
        for f in fires {
            let byDay: Float = f.size > 0.8 ? 0.6 : 0, finished: Float = site.casing > 0.3 ? 1.2 : 1, at = site.world(f.at)
            let burning = max(clamp((fire - 1.6) / 2), byDay) * finished * flicker(at.x + at.z)
            if burning > 0 { use((at, f.size, burning)) }
        }
    }
    /// The fires that light things around them. A great one takes the place of the bowls at the wonder.
    private func lights(_ out: inout [SIMD4<Float>], _ bowls: [Fire]) {
        for b in bowls { out.append(SIMD4(b.at + SIMD3<Float>(0, 3.0, 0.9) * b.size, b.size * b.burning)) }
        var isPale = site.casing > 0.3
        if case .wonder = model { isPale = true }
        if isPale { for i in 2..<out.count { out[i].w *= 0.6 } }  // marble and gold throw back more of it than limestone
        var great: Fire?
        eachTorch { if $0.size > great?.size ?? 0.8 { great = $0 } }
        if let great { out[3] = SIMD4(great.at + SIMD3<Float>(0, great.size * 0.6, 0.5), great.burning * (great.size > 1 ? 1.1 : 0.7)) }
    }

    /// The bowl in front on the right only lends its light when the camera goes past it, and so does the one behind the list of levels.
    private var hiddenBowls: Set<Int> { view == .board ? [] : showsLevels ? Self.nearBowls : Self.frontBowl }
    private static let frontBowl: Set<Int> = [1], nearBowls: Set<Int> = [1, 2]
    /// The same fires while time moves on, kept so that their memory is.
    private var bowls: [Fire] = []

    private func flames(_ dt: Float) {
        emberClock += dt
        let h = Hour.at(heldHour ?? hour).hour, hiddenBowls = hiddenBowls
        bowls.removeAll(keepingCapacity: true)
        lightBowls(&bowls)
        while emberClock > 0.05 {
            emberClock -= 0.05
            for (i, b) in bowls.enumerated() where b.burning > 0.25 && !hiddenBowls.contains(i) {
                let k = b.size, on = min(1, b.burning), top = b.at + [0, 2.05 * k, 0]
                particles.add(Particle(
                    kind: .flame, at: top + [any(-0.25, 0.25) * k, 0.67 * k, 0.3 * k], velocity: [0, 0.8 * k, 0], size: any(1.15, 1.65) * k * min(1, 0.4 + on), aspect: 1.45,
                    colour: [2.6, 1, 1], opacity: 0.55, life: 0.55, fadeIn: 0.12))
                if any(0, 1) < 0.3 {
                    particles.add(Particle(
                        at: top + [any(-0.3, 0.3) * k, 0.55 * k, 0.4], velocity: [any(-0.4, 0.4), any(1.6, 3.2) * k, 0], drag: 0.3, size: 0.09 * k, endSize: 0.02, colour: [4, 1.6, 0.4], life: any(1.1, 2.1)))
                }
            }
            eachTorch { t in
                let k = t.size, on = min(1, 0.4 + t.burning)
                particles.add(Particle(
                    kind: .flame, at: t.at + [any(-0.10, 0.10) * k, 0.38 * k, 0.1 * k], velocity: [0, 0.5 * k, 0], size: any(0.8, 1.15) * k * on, aspect: 1.45,
                    colour: [2.6, 1, 1], opacity: 0.55, life: 0.55, fadeIn: 0.12))
                if any(0, 1) < 0.2 * k {
                    particles.add(Particle(
                        at: t.at + [any(-0.15, 0.15) * k, 0.5 * k, 0.1], velocity: [any(-0.3, 0.3), any(1.0, 2.2) * k, 0], drag: 0.3, size: 0.07 * k, endSize: 0.02, colour: [4, 1.6, 0.4], life: any(1.0, 2.0)))
                }
            }
        }
        eachTorch { t in
            guard any(0, 1) < dt * 8 else { return }
            particles.add(Particle(at: t.at + [0, 0.4 * t.size, 0], size: 3.4 * t.size, colour: [1.1, 0.42, 0.1], opacity: (0.05 + 0.04 * h.fire) * min(1, t.burning), life: 0.4, fadeIn: 0.15))
        }
        for (i, b) in bowls.enumerated() where b.burning > 0.3 && !hiddenBowls.contains(i) && any(0, 1) < dt * 8 {
            particles.add(Particle(at: b.at + [0, 2.8 * b.size, 0], size: 3.6 * b.size, colour: [1.1, 0.42, 0.1], opacity: 0.05 + 0.03 * h.fire, life: 0.4, fadeIn: 0.15))
        }
    }

    private func ambience(_ dt: Float) {
        flames(dt)
        flares.update(dt)
        festival(dt)
        let cooling = exp(-5.5 * dt)
        for i in heat.indices { heat[i] *= cooling }
        board.forEachRune { r in
            if r.state == .popping, board.time > r.popAt { heat[r.column * 8 + r.row] = max(heat[r.column * 8 + r.row], clamp((board.time - r.popAt) / 0.12)) }
            guard seesBoard, r.y < 7.6, r.state != .popping else { return }
            let p = world(r.place)
            if r.kind == .star, any(0, 1) < dt * 9 {
                let a = around(any(0, 6.28)) * 0.4
                particles.add(Particle(at: p + SIMD3(a, 0), velocity: [0, 0.4, 0], size: 0.14, endSize: 0.02, colour: Self.spark, life: 0.7))
            }
            guard r.isLine else { return }
            let c = Radiance.of(r.kind)
            if any(0, 1) < dt * 11 { particles.add(Particle(at: [p.x, p.y, 0.08], size: 2.0, colour: c * 1.7 + 0.1, opacity: 0.22, life: 0.5, fadeIn: 0.2)) }
            if any(0, 1) < dt * 14 {
                let v: Float = Bool.random() ? 1.6 : -1.6, upright = Bool.random()
                particles.add(Particle(
                    kind: .spark, at: p, velocity: upright ? [0, v, 0] : [v, 0, 0], size: 0.28, endSize: 0.05, aspect: 0.22, colour: c * 2 + 0.5, life: 0.36, alongPath: true))
            }
        }
        for k in keystones {  // gold dust falls off a keystone on its way down
            guard let b = k.body, b.age < 1.1, !b.isHeld, any(0, 1) < dt * 45 else { continue }
            particles.add(Particle(
                at: b.position + [any(-0.25, 0.25), any(-0.2, 0.25), any(0, 0.2)], velocity: b.velocity * 0.25, gravity: 1.5, drag: 1, size: any(0.10, 0.18), endSize: 0.02, colour: Self.spark, life: any(0.4, 0.8), fadeIn: 0.02))
        }
        if seesBoard, !isWaiting { glitter(dt) }
        if any(0, 1) < dt * 8 {  // motes in the light
            let h = Hour.at(heldHour ?? hour).hour
            particles.add(Particle(
                at: [any(-10, 10), any(-5, 2), any(1, 6)], velocity: [0.12, 0.06, 0], size: any(0.10, 0.24), colour: h.motes, opacity: mix(0.08, 0.16, h.night), life: 4, fadeIn: 1.2))
        }
    }

    /// Gold and gems catch the light, here and there; and every few seconds all runes of one kind twinkle, one after the other.
    private func glitter(_ dt: Float) {
        if any(0, 1) < dt * 3.4 {
            let at = world(SIMD2(Float(Int.random(in: 0...7)), Float(Int.random(in: 0...7))), 0.34), out = SIMD3<Float>(Bool.random() ? 0.36 : -0.36, Bool.random() ? 0.36 : -0.36, 0)
            particles.add(Particle(
                kind: .glint, at: at + out, size: 0.2, endSize: any(0.7, 1.2), angle: any(-0.2, 0.2), turning: 0.5, colour: [2.6, 2.0, 1.1], opacity: any(0.6, 1), life: any(0.5, 0.9), fadeIn: 0.22))
        }
        twinkle.wait -= dt
        guard twinkle.wait <= 0 else { return }
        twinkle = (kind: (twinkle.kind + 1) % 6, wait: any(2.6, 4.2))
        let c = Radiance.of(RuneKind.plain[twinkle.kind])
        board.forEachRune { r in
            guard r.kind.rawValue == twinkle.kind, r.state == .resting, r.y < 7.6 else { return }
            let late = 0.05 * (r.x + 7 - r.y), p = world(r.place)
            particles.add(Particle(at: p, size: 1.0, endSize: 1.5, colour: c * 1.5, opacity: 0.30, life: 0.7, fadeIn: 0.25, delay: late))
            particles.add(Particle(kind: .glint, at: p + [-0.20, 0.22, 0], size: 0.3, endSize: 1.15, turning: 0.8, colour: c * 1.2 + 1.3, opacity: 0.9, life: 0.6, fadeIn: 0.2, delay: late))
        }
    }

    /// While the crew cheers, petals rain on it, and flowers of light open above what it has built.
    private func festival(_ dt: Float) {
        guard case .celebration(let since) = stage, time - since < (site.isTopLayer ? 12 : 6) else { return }
        let half = site.extent.half
        if any(0, 1) < dt * 16 { particles.petal(at: site.world([any(-half - 2, half + 2), any(3, 7), site.extent.front + any(0.5, 4)]), size: 0.42) }
        bloomClock -= dt
        guard bloomClock <= 0 else { return }
        bloomClock = site.isTopLayer ? 0.75 : 1.1  // slow enough for every eye
        let kind = RuneKind.plain[Int.random(in: 0..<6)], at = site.world([any(-half, half), site.tall + any(-1.6, 0.9), any(0, 2)])
        particles.bloom(at: at, kind)
        flares.add(Flare(at: at + [0, 0, 1.5], colour: Radiance.of(kind), strength: 48, reach: 9, life: 0.95, fadeIn: 0.06))
    }

    /// The lights that burn as long as there is a reason: two wander over the board and let gold and gems play, the others belong to runes.
    private func steadyFlares(_ out: inout [Flare]) {
        guard seesBoard else { return }
        let t: Float = time * (isCalm ? 0.3 : 1)
        func wander(_ rate: Float, _ start: Float) -> Float { 3.1 * sin(t * rate + start) }
        out.append(Flare.steady(at: [wander(0.37, 0), wander(0.29, 1), 1.2], colour: [1, 0.78, 0.46], strength: 1.8, reach: 3.3))
        out.append(Flare.steady(at: [wander(0.31, 2.4), wander(0.41, 1.6), 1.2], colour: [0.42, 0.62, 1], strength: 1.5, reach: 3.1))
        guard !isWaiting else { return }
        if let r = board.selected { out.append(Flare.steady(at: world(r.place, 0.85 + r.lift), colour: Radiance.of(r.kind), strength: 2.2, reach: 1.9)) }
        var others = 0
        func shimmer(_ late: Float) -> Float { 0.6 + 0.4 * cos(time * 1.3 - late) }
        board.forEachRune { r in
            guard others < 3, r.isLine || r.kind == .star, r.y < 7.6, r.state != .popping else { return }
            others += 1
            let beat: Float = 0.75 + 0.25 * sin(time * 3.2 + r.seed * 6)
            let c: SIMD3<Float> = r.kind == .star ? [shimmer(0), shimmer(2.1), shimmer(4.2)] : Radiance.of(r.kind)
            out.append(Flare.steady(at: world(r.place, 0.8 + r.lift), colour: c, strength: 2.0 * beat, reach: 1.8))
        }
    }

    /// What shows the player where to look: the rune that is chosen, the two that a hint points at, and stars that wait.
    private func signs(_ out: inout [ParticleData]) {
        guard seesBoard, !isWaiting else { return }
        func rim(_ r: Rune, _ colour: SIMD3<Float>, _ opacity: Float) {
            out.append(ParticleData(.cell, at: world(r.place, 0.10 + r.lift), size: 1.5, colour: colour, opacity: opacity, seed: r.seed))
        }
        if let r = board.selected { rim(r, Radiance.of(r.kind) * 2.2 + 0.5, 1) }
        if let pair = board.hint {
            let breath: Float = 0.70 + 0.30 * sin(board.time * 5), way: Float = time * 0.8, u: Float = way - way.rounded(.down)
            rim(pair.0, Radiance.gold * 2.6, breath)
            rim(pair.1, Radiance.gold * 2.6, breath)
            // a spark goes from the one to the other, the way they want to move
            let at = mix(world(pair.0.place, 0.75), world(pair.1.place, 0.75), smooth(0.1, 0.9, u))
            out.append(ParticleData(.glint, at: at, size: 1.1, colour: Radiance.gold * 2.4 + 0.3, opacity: sin(u * .pi)))
        }
        board.forEachRune { r in
            guard r.kind == .star, r.y < 7.6, r.state != .popping else { return }
            out.append(ParticleData(.star, at: world(r.place, 0.5 + r.lift), size: 1.3 + 0.1 * sin(time * 2.3), angle: 0.25 * time, colour: .one, opacity: 0.45, seed: time * 0.2))
        }
    }

    // MARK: The picture

    /// The corners of the wonder where a level begins (0...6), and its tip (7): in front to the left and to the right, and behind to the left.
    func corners(_ i: Int) -> (left: SIMD3<Float>, right: SIMD3<Float>, back: SIMD3<Float>) {
        guard case .pyramid = model else {  // the others do not rise in even layers
            let up = Float(i) / Float(Wonder.levels), y = up * site.tall, h = site.extent.half * (1 - 0.45 * up)
            return (site.world([-h, y, h]), site.world([h, y, h]), site.world([-h, y, -h]))
        }
        let isTip = i >= Worksite.layers.count, course = isTip ? 0 : Worksite.layers[i].lowerBound
        let y = isTip ? Worksite.apex : Worksite.floor(course), h = isTip ? 0 : Worksite.half(course)
        return (site.world([-h, y, h]), site.world([h, y, h]), site.world([-h, y, -h]))
    }
    /// Every rune that lies still, for the marks that tell them apart without colour.
    func marks() -> [(at: SIMD3<Float>, kind: Int)] {
        var out: [(at: SIMD3<Float>, kind: Int)] = []
        board.forEachRune { r in
            guard r.y < 7.3, r.state != .popping, r.kind.rawValue < 6 else { return }
            out.append((world(r.place, 0.15 + r.lift), r.kind.rawValue))
        }
        return out
    }

    /// Where the camera stands.
    enum View: Equatable {
        case board
        /// The people in front of the board.
        case crew
        /// The building site, with the wonder this far to the right of the middle, as a share of the picture's width.
        case wonder(aside: Float)
        /// The finished wonder, whole, with the sky above it.
        case finished
    }
    private(set) var view = View.board
    /// The finished wonder is seen from beyond the temple, which is left out then.
    private var seesBoard: Bool { isUpright ? stand.open < 1 : view != .finished }
    private var from: Camera?
    private var turned: Float = 1
    private var turning: Float = 1

    /// Whether the land behind the wonder is so high that it hides the moon.
    private var hasMountains: Bool { [.ephesus, .olympia, .halicarnassus, .rhodes].contains(wonder) }

    /// Moves the camera, over some seconds, or at once.
    func look(at v: View, over seconds: Float = 0) {
        guard v != view || seconds == 0 else { return }
        from = seconds > 0 ? lens : nil
        stoodAt = stand
        turned = seconds > 0 ? 0 : 1
        turning = max(seconds, 0.01)
        view = v
    }
    private var lens = Game.camera(aspect: 1.5)

    /// `life` 0 holds the camera still.
    private func aim(life: Float = 1) -> Camera {
        let calm: Float = (isCalm ? 0.35 : 1) * life
        switch view {
        case .board: return Self.camera(aspect: aspect, sway: sway * calm, shake: shakes ? shake * calm : 0, time: time)
        case .crew:
            let x: Float = 2.8 + sway.x * 0.5 * calm, y: Float = -2.75 + sway.y * 0.3 * calm
            return Camera(position: [x, y, 20.5 * 1.547 / max(aspect, 1.2)], target: [2.8, -2.95, 0], near: 4, aspect: aspect)
        case .wonder(let aside):
            // far enough for the tallest, and in a squarer picture for the list of levels to stand beside it;
            // whatever stands nearer than the yard, such as the temple, is not in the way
            let k = max(1, (site.tall + 1.6) / 8.6), far = 25.5 * max(1, 1.547 / aspect) * k, a = -0.20 + (sway.x * 0.10 + 0.05 * sin(time * 0.12)) * calm
            let right = SIMD3<Float>(cos(a), 0, -sin(a)), out = SIMD3<Float>(sin(a), 0, cos(a)), c = site.centre - right * (aside * 0.425 * far * aspect)
            // looks down a little more when the crew in front of the wonder would lose its feet
            var low: Float = 0
            if case .wonder = model { low = max(0, tan(atan(3.5 * k / (far - site.extent.front - 6)) - .pi / 15)) * far }
            return Camera(position: c + out * far + SIMD3(0, 3.5 * k + sway.y * 0.6 * calm, 0), target: c + SIMD3(0, 3.45 * k - low, 0), near: max(8, far + c.z + 1.5), aspect: aspect)
        case .finished:
            // from the left, so that the moon stands beside it at night
            let a = -0.13 + (sway.x * 0.012 + 0.010 * sin(time * 0.12)) * calm, c = site.centre
            // its tip right under the name, its foot high enough to leave room for the buttons
            let tip = site.tall + 0.35, high = max(tip / 0.60, 15.7, 20 / aspect), far = high / 0.425, up = (tip + 0.235 * high - 2.6) / far - 0.2126
            return Camera(position: c + SIMD3(sin(a) * far, 2.6 + sway.y * 0.5 * calm, cos(a) * far), target: c + SIMD3(0, 2.6 + far * up, 0), near: 9, aspect: aspect)
        }
    }

    // An upright picture has the board below, as wide as it can be, and above its cornice a second picture of the wonder and those
    // who build it. When a level is done, the temple sinks away and the wonder has all of the screen.

    private var isUpright: Bool { aspect < 1 }
    /// How far the temple has sunk away (0...1), from how far the wonder is seen then, and how far above the ground there the middle of the screen is.
    private struct Stand { var open: Float = 0, away: Float = 58, middle: Float = -0.8 }
    private var stoodAt = Stand()
    private var stand: Stand {
        let isBoard = view == .board || view == .crew
        var to = Stand(open: isBoard ? 0 : 1, away: max(13.8 / (0.4252 * aspect), 58) * max(1, (site.tall + 1.6) / 11), middle: showsLevels ? -0.2 : runsItself ? 1.5 : -0.8)
        if view == .finished {  // as large as fits between the name and the buttons
            to.away = max(12.4 / aspect, site.tall / 0.49) / 0.4252
            to.middle = site.tall / 2 + 0.04 * to.away * 0.4252
        }
        guard turned < 1 else { return to }
        let k = turned * turned * turned * (turned * (turned * 6 - 15) + 10)
        return Stand(open: mix(stoodAt.open, to.open, k), away: mix(stoodAt.away, to.away, k), middle: mix(stoodAt.middle, to.middle, k))
    }
    /// How much of an upright picture, from the top, belongs to the wonder.
    private static func share(_ aspect: Float, open: Float) -> Float {
        let h = height(aspect)
        return mix((middle(aspect) + h / 2 - 5.42) / h, 1, open)
    }
    /// The wonder in an upright picture: near and rather close above the temple, or from further away once it fills the screen.
    private func uprightLens(_ s: Stand, life: Float) -> Camera {
        let calm: Float = (isCalm ? 0.35 : 1) * life, k = s.open, c = site.centre
        let near = 34 * max(1, (site.tall + 1.6) / 8.6), away = mix(near, s.away, k), a = mix(-0.15, -0.20, k) + (sway.x * 0.10 + 0.05 * sin(time * 0.12)) * calm
        let y = mix(3 * near / 34, s.middle, k), up = mix(3, away * 0.08, k) + sway.y * 0.6 * calm
        return Camera(position: c + SIMD3(sin(a) * away, y + up, cos(a) * away), target: c + SIMD3(0, y, 0), near: 6, aspect: aspect / Self.share(aspect, open: k))
    }

    /// How much of the world the picture shows from top to bottom, where the board is. A little more on the squarer screen of a tablet,
    /// so that there is room beside the temple. Held upright, the board reaches from side to side.
    static func height(_ aspect: Float) -> Float { aspect < 1 ? max(9.9 / max(aspect, 0.1), 16.8) : 13.1 * clamp(1.547 / aspect, 1, 1.1) }
    /// The middle of that. An upright picture ends so far below the crew that the score has room under them.
    private static func middle(_ aspect: Float) -> Float { aspect < 1 ? height(aspect) * (0.5 - 160 / 1344) - 6.4 : -0.62 }
    private static func distance(_ aspect: Float) -> Float { height(aspect) / 2 / tan(12 * .pi / 180) }
    static func camera(aspect: Float, sway: SIMD2<Float> = .zero, shake: Float = 0, time: Float = 0) -> Camera {
        let distance = distance(aspect), cy = middle(aspect), j = shake * 0.13
        return Camera(
            position: [sway.x * 1.5 + sin(time * 71) * j, cy + 0.5 + sway.y * 0.8 + cos(time * 83) * j, distance],
            target: [sin(time * 71) * j * 0.6, cy, 0], near: distance - (aspect < 1 ? 18 : 15), aspect: aspect)
    }

    /// The last picture, whose lists are filled again for the next one. The skeletons are not in it: the crew goes on moving them.
    private var made = Scene(camera: Game.camera(aspect: 1.5), steadyCamera: Game.camera(aspect: 1.5))

    func scene(aspect: Float) -> Scene {
        made.clear()
        fill(&made, aspect)
        var s = made
        s.bones = crew.bones
        return s
    }
    private func fill(_ s: inout Scene, _ aspect: Float) {
        fit(aspect: aspect)
        lens = aim()
        let k = turned * turned * turned * (turned * (turned * 6 - 15) + 10)
        if turned < 1, let from {
            lens.position = mix(from.position, lens.position, k)
            lens.target = mix(from.target, lens.target, k)
            lens.near = mix(from.near, lens.near, k)
        }
        var above: Scene.Above?
        if isUpright {
            let p = stand, wonder = uprightLens(p, life: 1), share = Self.share(aspect, open: p.open), sunk = (share - Self.share(aspect, open: 0)) * Self.height(aspect)
            lens = Self.camera(aspect: aspect, sway: sway * (isCalm ? 0.35 : 1), shake: shakes ? shake * (isCalm ? 0.35 : 1) : 0, time: time)
            lens.position.y += sunk
            lens.target.y += sunk
            if p.open < 1 { above = Scene.Above(camera: wonder, share: share) } else { lens = wonder }
        }
        (s.camera, s.steadyCamera, s.above) = (lens, Self.camera(aspect: isUpright ? 1 : aspect), above)
        // no haze before the finished wonder, however far away the whole of it is seen from
        s.clearAir = mix(26, max(26, simd_distance(lens.position, site.centre) - 14), isUpright ? stand.open : view == .finished ? k : 0)
        s.hour = heldHour ?? hour
        if view == .finished, hasMountains {
            // it climbs out from behind the mountains, to the right of the name
            let low = s.steadyCamera.ray(heavens(s.hour).moon), high = isUpright ? uprightLens(stand, life: 0).ray([0.55, 0.62]) : aim(life: 0).ray([0.862, 0.72])
            s.moon = simd_normalize(mix(low, high, k))
        }
        s.time = time
        s.patience = shownPatience
        s.alarm = smooth(0.24, 0.16, patience)
        s.gems = gems
        s.fade = curtain
        switch model {
        case .pyramid(let pyramid, let m):
            m.update(pyramid, showsNext: showsNext)
            s.site = m.scene
            s.wonder = m.finery
        case .wonder(let yard, let m):
            m.update(yard, showsNext: showsNext)
            s.wonder = m.scene
        }
        s.place = Journey.wonder(of: number)
        for x in [Float(-5), 5] { for z in [Float(-5), 5] { s.reach.append(site.world([x, site.tall, z])) } }
        lightBowls(&s.bowls)
        lights(&s.lights, s.bowls)
        s.hiddenBowls = hiddenBowls
        s.showsTemple = seesBoard

        board.forEachRune { r in
            guard seesBoard, r.y < 8.05 else { return }  // still behind the lintel
            let p = r.place, lift = r.lift, at = SIMD3(p.x - Place.half, p.y - Place.half, 0.02 + lift)
            var size: Float = 1
            if r.state == .popping, board.time > r.popAt { size = 1 + 0.16 * clamp((board.time - r.popAt) / 0.12) }
            let age = board.time - r.bornAt
            if age < 0.28 { let u = clamp(age / 0.28) - 1; size *= 1 + 2.2 * u * u * u + 1.2 * u * u }
            size *= 1 - 0.115 * cover(p)  // a tile shows all round the rune that lies on it
            let squash = r.squash, shape = SIMD3(size * (1 - squash * 0.7), size * (1 + squash), size)
            s.runes[r.kind.rawValue].append(InstanceData(.placed(at, .tilt(r.tilt), shape), glow: r.glow, line: r.isLine, vary: r.seed * 10))
            let k = 0.97 / (1 + lift * 1.5)
            s.contacts.append(SIMD4(at.x + lift * 0.25, at.y - 0.05 - lift * 0.4, 0.035, k))
        }
        for k in keystones {
            if let b = k.body {
                s.runes[7].append(InstanceData(pose(b, SIMD3(repeating: Self.keystoneSize)) * .translation([0, 0, -0.12]), vary: k.seed * 10))
            } else {
                let u = clamp(k.age / 0.30)
                s.runes[7].append(InstanceData(.translation(k.at) * .scale(SIMD3(repeating: mix(1, Self.keystoneSize, u * u))), vary: k.seed * 10))
            }
        }
        for p in plaques {
            guard let at = honour(p.slot) else { continue }
            s.runes[7].append(InstanceData(.translation(at) * .yawed(site.turn) * .scale(SIMD3(0.54, 0.46, 0.5)), vary: p.seed * 10))
        }
        if let b = golden { s.site.capstones.append(pose(b, .one) * .translation([0, -b.half.y, 0]) * .scale(SIMD3(repeating: SiteModel.carriedCapstone))) }
        people(&s)
        // the last few tiles call out
        let beacon = board.tilesLeft <= 6 ? 0.22 + 0.22 * sin(time * 4.2) : 0
        let layers = board.layers, tiles = Self.tiles
        for c in 0..<8 {
            for r in 0..<8 where seesBoard && layers[c][r] > 0 {
                var (slab, tile) = tiles[c * 8 + r]
                tile.effect.x = beacon + 0.5 * heat[c * 8 + r]  // hot under a rune that bursts
                tile.effect.y = Float(layers[c][r])
                s.slabs[slab].append(tile)
            }
        }
        for f in fragments where seesBoard {
            let c = fractures[f.pattern].pieces[f.piece].centre, age = f.body.age, left = clamp((f.life - age) / 0.35), ember: Float = 0.8 * exp(-4.5 * age)
            var m = pose(f.body, SIMD3(repeating: max(left * (1 - 0.28 * clamp(age / 0.25)), 0.01)))
            m.columns.3 = m * SIMD4(-c.x, -c.y, -0.05, 1)  // it turns about its own middle
            s.shards.append(Scene.Shard(slab: f.slab, pattern: f.pattern, piece: f.piece, instance: InstanceData(m, glow: ember, vary: 1)))
        }
        // without the temple, stones do not come out of the air: they show once they lie there, and with whoever carries them
        for b in blocks where seesBoard || b.body.isHeld || b.body.position.z < -6 || (isUpright && b.body.position.y < Place.ground + 1) {
            let grow = clamp(0.55 + b.body.age * 4)
            s.blocks.append(InstanceData(pose(b.body, b.body.half * 2 * grow), vary: b.vary, tint: b.tint))
            let p = b.body.position, near = 1 - clamp((p.y - Place.ground - 0.24) / 0.9)
            if near > 0 { s.groundContacts.append(SIMD4(p.x, p.z, 0.27 * (1.5 - 0.5 * near), near * near)) }
        }
        for j in SiteDrawing.jars where seesBoard { s.groundContacts.append(SIMD4(j.x, j.y, 0.42 * j.z, 0.9)) }
        for (i, b) in s.bowls.enumerated() where !s.hiddenBowls.contains(i) { s.groundContacts.append(SIMD4(b.at.x, b.at.z, 0.55 * b.size, 0.9)) }
        for c in chips where seesBoard || c.at.z < Place.behind { s.chips.append(c.instance) }
        particles.show(in: &s.particles)
        signs(&s.particles)
        flares.show(in: &s.flares)
        if !seesBoard {  // the board that is not there does not sparkle; the bowls beside it burn on
            s.particles.removeAll { $0.positionSize.z >= Place.behind && abs($0.positionSize.x) < Place.wall + 0.6 }
            s.flares.removeAll { $0.at.z >= Place.behind }
        }
        steadyFlares(&s.flares)
        Flares.keepBrightest(&s.flares)
    }
    /// Where a keystone shows its face, once it is set. The casing of the pyramid closes over those in the steps.
    private func honour(_ slot: Int) -> SIMD3<Float>? {
        switch model {
        case .pyramid(let pyramid, let drawing): pyramid.slots[slot].course >= drawing.courses(pyramid) ? nil : pyramid.world(pyramid.slots[slot].at + [0, 0, Worksite.stone(pyramid.slots[slot].course) / 2 - 0.01])
        case .wonder(let yard, _): yard.honours.first { $0.slot == slot }.map { yard.world($0.at + [0, 0.29, 0.15]) }
        }
    }
    private func people(_ s: inout Scene) {
        if crew.figures.isEmpty { crew.figures = Crowd.figures }
        crew.isWatchedClosely = simd_distance(lens.position, site.centre) < 40
        if crew.bones[0].y == .zero { crew.update(1 / 240, mood: .work) }  // the very first picture: nobody has taken their pose yet
        for i in 0..<crew.count {
            let at = crew.place(i)
            s.people.append((at, crew.life(i)))
            if at.y < Place.ground + 0.05 { s.groundContacts.append(SIMD4(at.x, at.z, 0.27, 0.95)) }
        }
        if let l = crew.lying {
            for i in 1..<7 {
                let p = mix(l.feet, l.head, Float(i) / 6.6)
                s.groundContacts.append(SIMD4(p.x, p.z, i > 2 && i < 6 ? 0.24 : 0.17, 0.8))
            }
        }
        for p in crew.props {
            s.tools[p.tool, default: []].append(InstanceData(.placed(p.at, .rotation(simd_quatf(vector: SIMD4(p.turn.v, p.turn.w))), SIMD3(repeating: 0.8))))
        }
        for tool in s.tools.keys where s.tools[tool]!.isEmpty { s.tools[tool] = nil }
    }
    /// How much of a tile lies under this point of the board, 0...1.
    private func cover(_ p: SIMD2<Float>) -> Float {
        let x = clamp(p.x, 0, 7), y = clamp(p.y, 0, 7), c = min(Int(x), 6), r = min(Int(y), 6), u = x - Float(c), v = y - Float(r)
        let i = c * 8 + r
        return mix(mix(covers[i], covers[i + 8], u), mix(covers[i + 1], covers[i + 9], u), v)
    }
    private func pose(_ b: Body, _ size: SIMD3<Float>) -> simd_float4x4 {
        let turn = b.turn
        return .placed(b.position, .rotation(simd_quatf(vector: SIMD4(turn.v, turn.w))), size)
    }
}
