import Foundation

/// What there is to know about one person's body to bring it to life: soft places, the shape of the legs, the kilt and whatever
/// dangles. Part of the resource file. All in the rest pose, in metres.
public struct Figure: Codable, Sendable {
    /// One bone of the left leg; the right one mirrors it. From height `y0` down to `y1` its middle goes from `a` to `b` (x and z),
    /// and `r` holds how thick it is at 8 heights in 12 directions, front first, then outwards.
    public struct Leg: Codable, Sendable {
        public var y0: Float, y1: Float
        public var a: SIMD2<Float>, b: SIMD2<Float>
        public var r: [Float]
    }
    public struct Legs: Codable, Sendable { public var thigh: Leg, shin: Leg }
    /// Twelve strands from front to left and round, each with four points from the belt to the hem.
    public struct Kilt: Codable, Sendable { public var rest: [Float] }
    /// Something that hangs from a bone.
    public struct Swing: Codable, Sendable {
        public var parent: Int
        public var pivot: Vec3, down: Vec3
        public var length: Float
        /// 0 hangs free, 1 hardly moves.
        public var stiff: Float
        public var damp: Float
        /// How far it can turn, in radians.
        public var cone: Float
        /// The side on which something is in its way, such as the chest.
        public var off: Vec3?
    }
    public var seed: Int
    public var king: Bool
    /// Bone, x, y, z, how soft, and which kind of flesh.
    public var points: [[Float]]
    public var legs: Legs
    public var kilt: Kilt?
    public var swings: [Swing]
    /// How tall and how wide against the others. The file has these next to the figure, so whoever reads it sets them.
    public var scale: Float = 1
    public var girth: Float = 1

    private enum CodingKeys: String, CodingKey { case seed, king, points, legs, kilt, swings }
}

/// What somebody is doing, as far as it shows in the face, the breath and the hands.
struct Doing {
    /// 0 is lying down, 1 is all that somebody can give.
    var effort: Float = 0.08
    /// How much weight is on the arms.
    var load: Float = 0
    /// Nothing: the face follows from the effort.
    var mood: Life.Mood?
    /// How loud somebody talks or shouts just now.
    var voice: Float = 0
    var isUnconscious = false
    /// Fists round a handle, left and right, and both hands under a stone.
    var grip = SIMD2<Float>.zero
    var hold: Float = 0
    /// What there is to look at.
    var sight: Vec3?
    /// Whether anybody can see details.
    var isNear = true
    /// The height of the ground, where cloth comes to lie.
    var ground: Float
}

/// Faces, gaze, breath, sweat, soft flesh, a kilt and hanging things for one person. Everything that moves by its own weight does so in
/// the world, so whatever the body does gets there by itself: starting, stopping, turning, steps, and stones that are heavy.
public final class Life {
    /// Whole faces, in the order of the resource file, and last the calm one, which is how the face was sculpted.
    enum Mood: Int, CaseIterable { case concentrating, effort, teeth, exhausted, relief, content, joy, pride, stern, surprise, calm }

    /// The shapes in use, the lids first and then what matters most: numbers as in the resource file, and how much of each. The rest is zero.
    public struct Targets: Sendable {
        public var index = SIMD8<UInt32>.zero
        public var weight = SIMD8<Float>.zero
    }

    // MARK: What the shader needs

    public private(set) var targets = Targets()
    /// How much of each shape that belongs to the joints and muscles, left and right in turn. They come after the first 24 of the file.
    public private(set) var body = SIMD64<Float>.zero
    public static let firstOfBody = BodyShape.first
    /// How far the eyes turn in the head, in radians: down and to the person's left for the left eye, then for the right one.
    public private(set) var eyes = SIMD4<Float>.zero
    /// Creases on the forehead, between the brows, round eyes and mouth, and blood in the cheeks.
    public private(set) var folds = SIMD4<Float>.zero
    /// 0 is dry, 1 dripping with sweat.
    public private(set) var wet: Float = 0
    /// How far the 13 soft places are from where the bones have them, in the world.
    public let jiggle: UnsafePointer<SIMD4<Float>>
    /// The same for the kilt: 12 strands with 4 points each, belt first.
    public let cloth: UnsafePointer<SIMD4<Float>>
    /// Four bones after the 17 for what dangles, `swingCount` of them in use.
    public let swings: UnsafePointer<Bone>
    public let swingCount: Int
    public static let jiggleCount = 13, clothCount = Kilt.strands * Kilt.levels, mostSwings = 4

    // MARK: Inside

    private let isAnimated: Bool
    private let isKing: Bool
    /// Some smile when there is no reason to, and some sweat sooner than others.
    private let isCheerful: Bool
    private let sweats: Float

    private var time: Float
    private var dice: Dice
    private(set) var breath = Breath()
    private(set) var face: Face
    private let flesh: Flesh
    private let kilt: Kilt?
    private var pendulums: [Pendulum]
    /// The bones of the last frame, and those of the moment in between that is worked out.
    private let last: Room<Bone>, now: Room<Bone>
    private let dangling: Room<Bone>
    private var isFresh = true

    private var effort: Float = 0
    /// How warm the work has made them, and how long the day has been.
    private(set) var heat: Float = 0
    private var toil: Float = 0
    /// Grip left and right, hold left and right, a little behind what is asked for.
    private var hands = SIMD4<Float>.zero
    private var strain: Float = 0
    /// The muscles as they are now: they take a moment to tighten.
    private var flexed = SIMD64<Float>.zero
    /// The shapes of face, breath and hands by their numbers in the resource file: how much of each is asked for, and how far it has been let in.
    private static let shapeCount = 24
    private let wanted = Room(shapeCount, Float(0)), shares = Room(shapeCount, Float(0))

    private enum Stage { case work, busy, spent, eased, rest }
    private var stage = Stage.rest
    /// How long until the face changes by itself.
    private var story: Float = 0

    init(_ figure: Figure?) {
        isAnimated = figure != nil
        isKing = figure?.king ?? false
        dice = Dice(seed: UInt64(truncatingIfNeeded: figure?.seed ?? 0))
        time = dice.range(0, 100)
        isCheerful = dice.unit() < 0.3
        sweats = dice.range(0.85, 1.1)
        breath.phase = dice.unit()
        face = Face(&dice)
        flesh = Flesh(figure?.points ?? [])
        kilt = figure.flatMap { f in f.kilt.flatMap { Kilt($0, f.legs) } }
        pendulums = (figure?.swings ?? []).prefix(Self.mostSwings).map(Pendulum.init)
        swingCount = pendulums.count
        last = Room(Skeleton.boneCount, .zero)
        now = Room(Skeleton.boneCount, .zero)
        dangling = Room(Self.mostSwings, .zero)
        jiggle = UnsafePointer(flesh.shown.at)
        noCloth = Room(kilt == nil ? Self.clothCount : 0, .zero)
        cloth = UnsafePointer(kilt?.shown.at ?? noCloth.at)
        swings = UnsafePointer(dangling.at)
    }
    private let noCloth: Room<SIMD4<Float>>

    /// Rested and dry, and everything hangs still. For a new day, or for somebody who is suddenly elsewhere.
    func startFresh() {
        (effort, heat, toil, wet, story) = (0, 0, 0, 0, 0)
        breath.need = 0
        isFresh = true
    }

    /// One frame. `bones` are the 17 of this person in the world.
    func step(_ dt: Float, _ bones: UnsafePointer<Bone>, _ doing: Doing) {
        guard isAnimated, dt > 0 else { return }
        time += dt
        effort += (doing.effort - effort) * ease(dt, 0.5)
        heat += (doing.effort - heat) * ease(dt, doing.effort > heat ? 22 : 45)
        toil += (doing.effort - toil) * ease(dt, 150)
        breath.step(dt, max(effort, heat * 0.55))
        let sweat = smooth(0.12, 0.85, (heat + 0.3 * toil) * sweats)
        wet += (sweat - wet) * ease(dt, sweat > wet ? 5 : 30)
        chooseMood(dt, doing)
        let grasp = SIMD4(doing.grip.x, doing.grip.y, doing.hold, doing.hold)
        hands += (grasp - hands) * ease(dt, 0.07)

        guard doing.isNear else { return keepStill(bones) }
        let isNew = isFresh
        if isNew { hands = grasp }
        move(dt, bones, doing.ground)
        face.step(dt, bones[4], breath, doing, &dice)
        eyes = face.eyes
        folds = face.folds
        folds.w = clamp(heat * 0.8 + effort * 0.25)
        flex(isNew ? 1 : dt, bones, doing)
        mixTargets(isNew ? 1 : dt)
    }

    // MARK: Weight

    /// Flesh, cloth and hanging things. A step is never longer than 1/40 s and a frame never has more than two of them: when more time
    /// than that goes by at once, the body takes everything along for the first part of the way.
    private func move(_ dt: Float, _ bones: UnsafePointer<Bone>, _ ground: Float) {
        let hip = bones[0].point(Skeleton.pelvis), before = last.at[0].point(Skeleton.pelvis)
        // nobody gets this far on their own legs
        if length(hip - before) > max(0.12, 8 * dt) { isFresh = true }
        if isFresh {
            last.at.update(from: bones, count: Skeleton.boneCount)
            flesh.settle(bones)
            kilt?.settle(bones)
            let scale = length(bones[0].y)
            for _ in 0..<24 { kilt?.step(Self.longest, bones, wind * scale, ground, scale, time) }  // somebody may well be sitting
            for i in pendulums.indices { pendulums[i].settle(bones) }
            isFresh = false
        }
        let real = min(dt, 2 * Self.longest), skipped = 1 - real / dt, steps = real > Self.longest * 0.72 ? 2 : 1, h = real / Float(steps)
        if skipped > 0 {
            for b in 0..<Skeleton.boneCount { now.at[b] = Bone.between(last.at[b], bones[b], skipped) }
            flesh.follow(now.at)
            kilt?.follow(last.at, now.at)
            for i in pendulums.indices { pendulums[i].follow(last.at, now.at) }
        }
        let scale = length(bones[0].y), breeze = wind * scale
        for i in 1...steps {
            let k = skipped + (1 - skipped) * Float(i) / Float(steps)
            if i == steps {
                now.at.update(from: bones, count: Skeleton.boneCount)
            } else {
                for b in 0..<Skeleton.boneCount { now.at[b] = Bone.between(last.at[b], bones[b], k) }
            }
            kilt?.step(h, now.at, breeze, ground, scale, time - real + h * Float(i))
            for p in pendulums.indices { dangling.at[p] = pendulums[p].step(h, now.at, breeze, scale) }
        }
        flesh.step(real, bones, scale)
        last.at.update(from: bones, count: Skeleton.boneCount)
    }
    private static let longest: Float = 1 / 40
    /// A light breeze, in metres per second, which comes and goes.
    private var wind: Vec3 { Vec3(0.5 * (1 + 0.5 * noise(time * 0.35, 9)), 0, 0.3 * (1 + 0.5 * noise(time * 0.3, 8))) }

    /// For those who are too far away for anything but their shape: the clothes hang as they were made, and nobody blinks.
    private func keepStill(_ bones: UnsafePointer<Bone>) {
        if !isFresh {
            flesh.clear()
            kilt?.clear()
            isFresh = true
        }
        for i in pendulums.indices { dangling.at[i] = bones[pendulums[i].parent] }
        eyes = .zero
        face.keepStill()
        folds = face.folds
        folds.w = clamp(heat * 0.8 + effort * 0.25)
        strain = 0
        flexed = .zero
        body = Bends(bones).shapes(load: hands.z, effort: effort, grip: SIMD2(hands.x, hands.y), hold: hands.z)
        mixTargets(1)
    }

    // MARK: Moods

    /// Unless something special goes on, the face tells how hard the work is, and changes now and then.
    private func chooseMood(_ dt: Float, _ doing: Doing) {
        story -= dt
        let isTired = doing.effort < 0.5 && breath.need > 0.42, was = stage
        if doing.effort > 0.6 {
            stage = .work
        } else if isTired {
            stage = .spent
        } else if doing.effort > 0.25 {
            stage = .busy
        } else {
            stage = breath.need > 0.24 && (was == .spent || was == .eased) ? .eased : .rest
        }
        if let mood = doing.mood {
            story = 2.5  // it takes a while to wear off
            return face.set(mood, &dice)
        }
        guard stage != was || story < 0 else { return }
        let mood: Mood
        switch stage {
        case .work: mood = pick(.effort, .effort, .teeth, .effort, .concentrating)
        case .busy: mood = isKing ? pick(.calm, .pride, .pride, .calm, .pride) : pick(.calm, .concentrating, .calm, .calm, .concentrating)
        case .spent: mood = .exhausted
        case .eased: mood = .relief
        case .rest: mood = isKing ? pick(.pride, .calm, .calm, .stern, .pride) : pick(.calm, .calm, .content, .concentrating, isCheerful ? .joy : .content)
        }
        face.set(mood, &dice)
        story = stage == .work ? dice.range(1.8, 4.5) : dice.range(3.5, 8)
    }
    /// One of these, and rather not the same again.
    private func pick(_ a: Mood, _ b: Mood, _ c: Mood, _ d: Mood, _ e: Mood) -> Mood {
        func one() -> Mood {
            switch dice.below(5) {
            case 0: a
            case 1: b
            case 2: c
            case 3: d
            default: e
            }
        }
        let first = one()
        return first == face.mood ? one() : first
    }

    // MARK: Shapes

    /// Skin follows the joints at once, muscles tighten with the weight they bear, and a loaded arm trembles a little.
    private func flex(_ dt: Float, _ b: UnsafePointer<Bone>, _ doing: Doing) {
        strain += (clamp(0.10 + 0.30 * effort + 0.55 * doing.load) - strain) * ease(dt, 0.09)
        let shapes = Bends(b).shapes(load: doing.load, effort: effort, grip: SIMD2(hands.x, hands.y), hold: hands.z), now = ease(dt, 0.07), shake = 1 + 0.05 * strain * noise(time * 9, 5)
        // eight at a time: the compiler takes wider vectors apart and works out one number after the other
        withUnsafeBytes(of: shapes) { shapes in
            withUnsafeMutableBytes(of: &flexed) { flexed in
                withUnsafeMutableBytes(of: &body) { body in
                    let shapes = shapes.bindMemory(to: SIMD8<Float>.self), flexed = flexed.bindMemory(to: SIMD8<Float>.self), body = body.bindMemory(to: SIMD8<Float>.self)
                    for k in 0..<(BodyShape.allCases.count * 2 + 7) / 8 {
                        flexed[k] += (shapes[k] - flexed[k]) * now
                        body[k] = (flexed[k] * shake).clamped(lowerBound: .zero, upperBound: .one)
                    }
                }
            }
        }
        for i in 0..<BodyShape.biceps.rawValue * 2 { body[i] = shapes[i] }
        for i in 0..<2 { body[BodyShape.relax.rawValue * 2 + i] = shapes[BodyShape.relax.rawValue * 2 + i] }
    }

    /// How much each shape matters when there are too many: hands on things first, small stuff last.
    private static let ranks: Room<Float> = {
        let r = Room(shapeCount, Float(2))  // moods
        for (i, x) in [(2, 1.5), (3, 0.5), (4, 0.5), (15, 0.7), (16, 0.5), (17, 0.5), (18, 0.6), (20, 4), (21, 4), (22, 4), (23, 4)] as [(Int, Float)] { r.at[i] = x }
        return r
    }()
    private func mixTargets(_ dt: Float) {
        let all = wanted.at, shares = shares.at, ranks = Self.ranks.at
        withUnsafeBytes(of: face.shapes) { all.update(from: $0.bindMemory(to: Float.self).baseAddress!, count: Self.shapeCount) }
        all[17] = breath.air
        all[18] = strain * (1 + 0.05 * strain * noise(time * 9, 5))
        for i in 0..<4 { all[20 + i] = hands[i] }
        for i in 0..<Self.shapeCount { all[i] = clamp(all[i]) }

        // two places are kept for the lids, so that a blink never pushes anything out: which six of the others matter most?
        let places = 6, change = dt / 0.08
        var order = SIMD8<UInt32>.zero, best = SIMD8<Float>.zero, isWanted: UInt32 = 0
        for i in 2..<24 where all[i] > 0.004 {
            // whoever has a place defends it
            let score = all[i] * ranks[i] * (shares[i] > 0 ? 1.15 : 1)
            var at = places
            while at > 0, score > best[at - 1] {
                (best[at], order[at]) = (best[at - 1], order[at - 1])
                at -= 1
            }
            if at < places { (best[at], order[at]) = (score, UInt32(i)) }
        }
        for k in 0..<places where best[k] > 0 { isWanted |= 1 << order[k] }
        // nothing ever jumps: a shape gives up its place little by little, and the next one waits for it
        var taken = 0
        for i in 2..<24 where shares[i] > 0 {
            shares[i] = all[i] > 0.004 ? clamp(shares[i] + (isWanted >> UInt32(i) & 1 == 1 ? change : -change)) : 0
            if shares[i] > 0 { taken += 1 }
        }
        for k in 0..<places where best[k] > 0 && shares[Int(order[k])] == 0 && taken < places {
            shares[Int(order[k])] = all[Int(order[k])] < 0.1 ? 1 : min(change, 1)
            taken += 1
        }

        var out = Targets(), n = 0
        func add(_ i: Int, _ k: Float) {
            guard k > 0.001 else { return }
            (out.index[n], out.weight[n]) = (UInt32(i), k)
            n += 1
        }
        add(0, all[0])
        add(1, all[1])
        for k in 0..<places where best[k] > 0 { add(Int(order[k]), all[Int(order[k])] * shares[Int(order[k])]) }
        for i in 2..<24 where isWanted >> UInt32(i) & 1 == 0 { add(i, all[i] * shares[i]) }
        targets = out
    }
}

// MARK: - Breath

/// How full the lungs are, and how badly they are needed.
struct Breath {
    var phase: Float = 0
    /// 0...1
    private(set) var air: Float = 0
    /// In is above zero, out below.
    private(set) var flow: Float = 0
    /// How much out of breath, 0...1.
    var need: Float = 0

    mutating func step(_ dt: Float, _ effort: Float) {
        need += (effort - need) * ease(dt, effort > need ? 7 : 16)
        phase += dt * mix(0.22, 0.62, need)
        phase -= phase.rounded(.down)
        // in, out, and a pause that gets lost when somebody pants
        let inhale = mix(0.38, 0.46, need), out = 1 - inhale - mix(0.14, 0, need), was = air
        let full = phase < inhale ? 0.5 - 0.5 * cos(.pi * phase / inhale) : phase < inhale + out ? 0.5 + 0.5 * cos(.pi * (phase - inhale) / out) : 0
        air = full * mix(0.38, 1, need)
        flow += ((air - was) / dt * 0.5 - flow) * ease(dt, 0.05)
    }
}

// MARK: - Face

/// Moods that fade into each other, lids that blink, and eyes that jump from one thing to the next whatever the head does.
struct Face {
    private(set) var mood = Life.Mood.calm
    /// The mood that comes next, and when: not everybody is equally quick.
    private var next: (mood: Life.Mood, wait: Float)?
    private var weights = SIMD16<Float>.zero, speeds = SIMD16<Float>.zero
    private var pace: Float = 0.2
    private var time: Float
    /// How strong this person's feelings show.
    private let lively: Float

    private(set) var blink: Float = 0
    private var blinkAt: Float = -1
    private var nextBlink: Float
    private var depth: Float = 1
    /// Seconds for which the eyes stay closed, and how far they are.
    private var closedFor: Float = 0, closed: Float = 0

    /// Where the eyes go, in the world: a place, or with w = 0 a direction. Then where they come from, as angles in the head.
    private var aim = SIMD4<Float>(0, 0, 1, 0)
    private var from = SIMD2<Float>.zero, gaze = SIMD2<Float>.zero
    private var jump: Float = 1
    private var stay: Float = 0
    private var tremor = SIMD2<Float>.zero, tremorIn: Float = 0
    private var voice: Float = 0

    private(set) var eyes = SIMD4<Float>.zero
    private(set) var folds = SIMD4<Float>.zero
    /// How much of each target the face needs, by the numbers of the resource file.
    private(set) var shapes = SIMD32<Float>.zero

    init(_ dice: inout Dice) {
        weights[Life.Mood.calm.rawValue] = 1
        time = dice.range(0, 100)
        lively = dice.range(0.88, 1)
        nextBlink = dice.range(0.6, 3.6)
    }

    /// For each mood: creases on the forehead, between the brows, and round eyes and mouth; and how far the lids hang.
    private static let creases: [SIMD4<Float>] = [
        [0, 0.52, 0.09, 0], [0, 1, 0.52, 0], [0, 1, 0.88, 0], [0.36, 0.16, 0.04, 0.17], [0.39, 0, 0.10, 0.20], [0.09, 0, 0.42, 0],
        [0.23, 0, 0.87, 0], [0.13, 0, 0.04, 0.02], [0, 0.84, 0.14, 0], [1, 0, 0, 0], [0.02, 0, 0, 0],
    ]

    mutating func set(_ mood: Life.Mood, _ dice: inout Dice) {
        guard mood != next?.mood ?? self.mood else { return }
        next = mood == self.mood ? nil : (mood, dice.range(0.02, 0.30))
    }
    private mutating func turnTo(_ mood: Life.Mood, _ dice: inout Dice) {
        self.mood = mood
        next = nil
        pace = dice.range(0.13, 0.25)  // from one to the other in 0.25 to 0.5 s
        // the eyes react first, often with a blink
        switch mood {
        case .relief: closedFor = 1.15
        case .surprise: nextBlink = max(nextBlink, dice.range(0.7, 1.6))
        default: if dice.unit() < 0.6 { nextBlink = min(nextBlink, dice.range(0.02, 0.4)) }
        }
    }

    mutating func step(_ dt: Float, _ skull: Bone, _ breath: Breath, _ doing: Doing, _ dice: inout Dice) {
        time += dt
        if let n = next {
            next = (n.mood, n.wait - dt)
            if n.wait < dt { turnTo(n.mood, &dice) }
        }
        // damped so that it never swings past the mark
        var goal = SIMD16<Float>.zero
        goal[mood.rawValue] = 1
        let w = 2 / pace, x = weights - goal, q = (speeds + x * w) * dt, e = exp(-w * dt)
        speeds = (speeds - q * w) * e
        weights = goal + (x + q) * e

        look(dt, skull, doing.sight, &dice)
        moveLids(dt, doing.isUnconscious, &dice)
        voice += (doing.voice - voice) * ease(dt, 0.06)
        shape(breath)
    }
    /// Seen from far away: the mood and nothing else.
    mutating func keepStill() {
        if let n = next { (mood, next) = (n.mood, nil) }
        weights = .zero
        weights[mood.rawValue] = 1
        speeds = .zero
        (blink, blinkAt, closed, gaze, jump, stay) = (0, -1, 0, .zero, 1, 0)
        shapes = .zero
        let isAwake = mood != .calm
        if isAwake { shapes[5 + mood.rawValue] = lively }
        folds = isAwake ? Self.creases[mood.rawValue] : .zero
        folds.w = 0
    }

    // MARK: Eyes

    private static let middle = Vec3(0, 1.608, 0.088)
    /// How far up, down and aside the eyes go of their own accord.
    private static let up: Float = -0.30, down: Float = 0.24, aside: Float = 0.46

    private static func size(_ a: SIMD2<Float>) -> Float { (a.x * a.x + a.y * a.y).squareRoot() }

    /// Eyes rest on something, whatever the head does meanwhile, then jump. A long jump often comes with a blink.
    private mutating func look(_ dt: Float, _ skull: Bone, _ sight: Vec3?, _ dice: inout Dice) {
        let x = unit(skull.x), y = unit(skull.y), z = unit(skull.z), eye = skull.point(Self.middle)
        func angles(_ q: SIMD4<Float>) -> SIMD2<Float> {
            let v = Vec3(q.x, q.y, q.z) - eye * q.w, a = Vec3(dot(v, x), dot(v, y), dot(v, z))
            return SIMD2(-atan2(a.y, (a.x * a.x + a.z * a.z).squareRoot()), atan2(a.x, a.z))
        }
        func isInReach(_ a: SIMD2<Float>, _ more: Float) -> Bool { a.x > Self.up - more && a.x < Self.down + more && abs(a.y) < Self.aside + more }

        stay -= dt
        var to = angles(aim)
        if stay <= 0 || (jump >= 1 && !isInReach(to, 0.08)) {
            from = gaze
            jump = 0
            let place = sight.map { angles(SIMD4($0, 1)) }
            if let sight, let place, isInReach(place, 0.05), dice.unit() < 0.72 {
                let far = length(sight - eye) * 0.02
                aim = SIMD4(sight + Vec3(dice.normal(), dice.normal(), dice.normal()) * min(far, 0.3), 1)
                stay = dice.range(0.7, 3.2)
            } else {
                var a: SIMD2<Float>
                if dice.unit() < 0.45 {
                    a = gaze + SIMD2(dice.normal() * 0.03, dice.normal() * 0.045)
                    stay = dice.range(0.35, 1.2)
                } else {
                    let isBusy = mood == .effort || mood == .teeth
                    a = SIMD2(dice.normal() * 0.075 - 0.03, dice.normal() * (isBusy ? 0.10 : 0.20))
                    stay = dice.range(0.6, 2.6)
                }
                a = SIMD2(clamp(a.x, Self.up, Self.down), clamp(a.y, -Self.aside, Self.aside))
                aim = SIMD4(x * (sin(a.y) * cos(a.x)) - y * sin(a.x) + z * (cos(a.y) * cos(a.x)), 0)
            }
            to = angles(aim)
            if Self.size(to - from) > 0.26, dice.unit() < 0.6 { nextBlink = min(nextBlink, 0.02) }
        }
        jump = min(1, jump + dt / (0.022 + 0.11 * Self.size(to - from)))
        gaze = from + (to - from) * smooth(jump)

        tremorIn -= dt
        if tremorIn < 0 {
            tremorIn = 0.55
            tremor = SIMD2(dice.normal() * 0.004, dice.normal() * 0.005)
        }
        // both meet at what they look at
        let near = aim.w > 0 ? length(Vec3(aim.x, aim.y, aim.z) - eye) / max(length(skull.y), 0.01) : 3.3, meet = min(0.033 / max(near, 0.3), 0.08)
        let pitch = clamp(gaze.x + tremor.x, -0.36, 0.32), yaw = gaze.y + tremor.y
        eyes = SIMD4(pitch, clamp(yaw - meet, -0.5, 0.5), pitch, clamp(yaw + meet, -0.5, 0.5))
    }

    /// Lids close in 0.07 s and open in 0.19 s, every few seconds, now and then twice.
    private mutating func moveLids(_ dt: Float, _ isUnconscious: Bool, _ dice: inout Dice) {
        closedFor = isUnconscious ? 0.4 : max(0, closedFor - dt)
        closed += clamp((closedFor > 0.2 ? 1 : 0) - closed, -dt / 0.25, dt / 0.12)
        nextBlink -= dt
        if nextBlink <= 0, blinkAt < 0 {
            blinkAt = 0
            depth = dice.unit() < 0.12 ? dice.range(0.6, 0.8) : dice.range(0.93, 1)
        }
        guard blinkAt >= 0 else { return }
        blinkAt += dt
        let open = 0.19 * (1 + 0.2 * weights[Life.Mood.exhausted.rawValue])
        blink = depth * (blinkAt < 0.07 ? smooth(blinkAt / 0.07) : 1 - smooth(clamp((blinkAt - 0.10) / open)))
        if blinkAt > 0.10 + open {
            blink = 0
            blinkAt = -1
            let usual: Float = mood == .concentrating ? 5.5 : mood == .exhausted ? 2.4 : 3.6
            nextBlink = dice.unit() < 0.13 ? 0.12 : clamp(usual * exp(dice.normal() * 0.5), 0.7, 11)
        }
    }

    // MARK: Shapes

    private mutating func shape(_ breath: Breath) {
        var s = SIMD32<Float>.zero, f = SIMD4<Float>.zero
        for i in 0..<Life.Mood.calm.rawValue where weights[i] > 0.001 {
            // no face stands still
            let k = weights[i] * lively * (0.96 + 0.04 * noise(time * 0.5, 20 + i))
            s[5 + i] = k
            f += Self.creases[i] * k
        }
        let lids = f.w, shut = max(blink, smooth(closed)), lid = shut * (1 - lids)
        s[0] = lid
        s[1] = 4 * lid * (1 - lid)
        s[3] = clamp(-eyes.x / 0.36) * 0.9 * (1 - 0.8 * shut)
        s[4] = clamp(eyes.x / 0.32) * 0.9 * (1 - 0.7 * shut)

        // through the mouth when the nose is not enough, and words
        let isFree = mood == .exhausted || mood == .calm || mood == .relief || mood == .content, pants = isFree ? smooth(0.25, 0.9, breath.need) : 0
        let words = voice * (0.40 + 0.30 * noise(time * 7, 41))
        s[2] = max(0, pants * (0.045 + 0.10 * breath.air) + words)
        s[15] = (weights[Life.Mood.effort.rawValue] * 0.7 + weights[Life.Mood.teeth.rawValue]) * 0.8 + 0.35 * breath.need * breath.air + 0.4 * voice * voice
        s[16] = pants * max(0, -breath.flow) * breath.need * 0.7
        shapes = s

        f.x += 0.10 * s[3]  // the brows go up with the eyes
        f.w = 0
        folds = f.clamped(lowerBound: .zero, upperBound: .one)
    }
}

// MARK: - Soft flesh

/// A damped spring for each soft place. The spring is worked out exactly, so it does not care how long a frame takes.
final class Flesh {
    /// Swings per second, how soon they die away (1 is at once), and how far it can go in metres: belly, breast, arm, thigh, calf, seat, flank.
    private static let kinds: [(Float, Float, Float)] = [
        (4.3, 0.30, 0.017), (5.4, 0.32, 0.009), (6.6, 0.32, 0.006), (6.2, 0.30, 0.009), (7.6, 0.30, 0.0065), (5.4, 0.30, 0.010), (5.0, 0.30, 0.009),
    ]
    private let count: Int
    /// Where they are in the rest pose, on which bone, and of which kind.
    private let rest: Room<SIMD4<Float>>, bone: Room<Int>, kind: Room<Int>
    private let was: Room<Vec3>, drift: Room<Vec3>, off: Room<Vec3>, speed: Room<Vec3>
    let shown: Room<SIMD4<Float>>

    init(_ points: [[Float]]) {
        let n = Life.jiggleCount, isWhole = points.count == n && points.allSatisfy { $0.count >= 6 }
        count = isWhole ? n : 0
        (rest, bone, kind) = (Room(n, .zero), Room(n, 0), Room(n, 0))
        (was, drift, off, speed) = (Room(n, .zero), Room(n, .zero), Room(n, .zero), Room(n, .zero))
        shown = Room(n, .zero)
        for (i, p) in points.enumerated() where isWhole {
            rest.at[i] = SIMD4(p[1], p[2], p[3], 0)
            bone.at[i] = min(max(Int(p[0]), 0), Skeleton.boneCount - 1)
            kind.at[i] = min(max(Int(p[5]), 0), Self.kinds.count - 1)
        }
    }

    private func place(_ i: Int, _ bones: UnsafePointer<Bone>) -> Vec3 { bones[bone.at[i]].point(Vec3(rest.at[i].x, rest.at[i].y, rest.at[i].z)) }

    func settle(_ bones: UnsafePointer<Bone>) {
        for i in 0..<count { (was.at[i], drift.at[i], off.at[i], speed.at[i]) = (place(i, bones), .zero, .zero, .zero) }
    }
    func clear() { for i in 0..<count { shown.at[i] = .zero } }
    /// The bones have moved on and took it along.
    func follow(_ bones: UnsafePointer<Bone>) { for i in 0..<count { was.at[i] = place(i, bones) } }

    func step(_ dt: Float, _ bones: UnsafePointer<Bone>, _ scale: Float) {
        for i in 0..<count {
            let (hz, damp, most) = Self.kinds[kind.at[i]], w = 2 * .pi * hz, a = damp * w, b = w * (1 - damp * damp).squareRoot()
            let e = exp(-a * dt), c = e * cos(b * dt), s = e * sin(b * dt) / b
            // when the bone changes its speed the flesh does not know yet
            let now = place(i, bones), move = (now - was.at[i]) / dt, x = off.at[i], v = speed.at[i] - (move - drift.at[i])
            off.at[i] = x * (c + a * s) + v * s
            speed.at[i] = v * (c - a * s) - x * (w * w * s)
            (was.at[i], drift.at[i]) = (now, move)
            let l = length(off.at[i]), far = most * scale
            shown.at[i] = SIMD4(l > 1e-6 ? off.at[i] * (far * tanh(l / far) / l) : off.at[i], 0)
        }
    }
}

// MARK: - The kilt

/// Strands from the belt to the hem, neighbours tied together. The legs push them out.
final class Kilt {
    static let strands = 12, levels = 4
    private static let count = strands * levels
    /// How strongly the cut of the cloth holds it in shape, from the belt down, per second squared.
    private static let cut: SIMD4<Float> = [0, 6170, 294, 109]
    /// The same where it lies on a bent thigh, how much of the thigh's way it takes, and how far towards the knee it is spread.
    private static let lap: SIMD4<Float> = [0, 6170, 2500, 1500], hold: SIMD4<Float> = [0, 0.9, 1, 1], spread: SIMD4<Float> = [0, 0.50, 0.70, 0.92]
    /// Between two bent thighs it hangs down from the belt like an apron: how far forward, and how far down.
    private static let ahead: SIMD4<Float> = [0, 0.09, 0.15, 0.19], falls: SIMD4<Float> = [0, 0.02, 0.10, 0.20]
    /// When somebody sits down or squats low, the back goes under the thighs: how much of the thigh's way it takes, and how far towards the knee.
    private static let seat: SIMD4<Float> = [0, 0.35, 1, 1], under: SIMD4<Float> = [0, -0.05, 0.10, 0.36]
    private static let gap: Float = 0.015

    /// One bone of one leg as it stands.
    private struct Limb {
        let shape: Shape
        var bone = Bone.zero
        /// How far this leg's thigh is raised, 1 when squatting or sitting, and how far the back of the cloth is under it when they sit.
        var bent: Float = 0, low: Float = 0
        /// The same as `bent` from the first bend on when both legs bend at once, as nobody walks like that: the cloth stays on the thigh all the way.
        var rides: Float = 0
    }
    private struct Shape {
        /// How high its upper end is, and how far below that the lower one.
        let y0: Float, tall: Float
        /// Its middle at the upper end, and the way from there to the middle at the lower one.
        let a: SIMD2<Float>, way: SIMD2<Float>
        /// Cloth further out than this does not touch it.
        let reach: Float
        /// 1 for the left leg, -1 for the right one.
        let side: Float
        /// Where in `thick` it begins.
        let first: Int
    }
    /// All four of them side by side, as every point of the cloth is held against all four: the way back into the rest pose, where their shape is known.
    private struct Legs {
        /// Where the bones are, and their axes over their length squared.
        var t = Four(), x = Four(), y = Four(), z = Four()
        /// What stands in their shapes.
        var y0 = SIMD4<Float>.zero, tall = SIMD4<Float>.zero, side = SIMD4<Float>.zero, a = (x: SIMD4<Float>.zero, z: SIMD4<Float>.zero), way = (x: SIMD4<Float>.zero, z: SIMD4<Float>.zero)
        /// The square of how far out they reach, and a hair more.
        var reach = SIMD4<Float>.zero
    }
    /// One vector for each of the four.
    private struct Four {
        var x = SIMD4<Float>.zero, y = SIMD4<Float>.zero, z = SIMD4<Float>.zero
        subscript(q: Int) -> Vec3 {
            get { Vec3(x[q], y[q], z[q]) }
            set { (x[q], y[q], z[q]) = (newValue.x, newValue.y, newValue.z) }
        }
        @inline(__always) func dot(_ dx: SIMD4<Float>, _ dy: SIMD4<Float>, _ dz: SIMD4<Float>) -> SIMD4<Float> { x * dx + y * dy + z * dz }
    }
    /// How thick the thigh is, and then the shin.
    private let thick: Room<Float>
    /// Left thigh and shin, right thigh and shin.
    private let limbs: Room<Limb>
    private let four = Room(1, Legs())

    private let rest = Room(count, Vec3.zero)
    private let at = Room(count, Vec3.zero), speed = Room(count, Vec3.zero)
    /// Where the cut of the cloth has it, and where it was a step ago.
    private let home = Room(count, Vec3.zero), was = Room(count, Vec3.zero)
    /// How long the cloth is to the point above and to the next strand. Measured in the world, as the hips may be wide.
    private let up = Room(count, Float(0)), across = Room(count, Float(0))
    /// The shortest and the longest that both of them may be just now.
    private let limits = Room(count, SIMD4<Float>.zero)
    /// How much of each strand lies on a bent thigh.
    private let laid = Room(strands, Float(0))
    /// The way out of each limb for each strand, to the left and to the front: a strand stays on its own side of a leg.
    private let out = Room(strands, (x: SIMD4<Float>.zero, z: SIMD4<Float>.zero))
    let shown = Room(count, SIMD4<Float>.zero)

    init?(_ k: Figure.Kilt, _ legs: Figure.Legs) {
        guard k.rest.count == Self.count * 3, legs.thigh.r.count == 96, legs.shin.r.count == 96 else { return nil }
        func limb(_ q: Int) -> Limb {
            let isShin = q & 1 == 1, l = isShin ? legs.shin : legs.thigh, isLeft = q < 2
            return Limb(shape: Shape(y0: l.y0, tall: l.y0 - l.y1, a: l.a, way: l.b - l.a, reach: l.r.max()! + Self.gap, side: isLeft ? 1 : -1, first: isShin ? 96 : 0))
        }
        limbs = Room(4, limb(0))
        for q in 0..<4 {
            let l = limb(q), g = l.shape
            limbs.at[q] = l
            (four.at[0].y0[q], four.at[0].tall[q], four.at[0].side[q], four.at[0].reach[q]) = (g.y0, g.tall, g.side, g.reach * g.reach * 1.0001)
            (four.at[0].a.x[q], four.at[0].a.z[q], four.at[0].way.x[q], four.at[0].way.z[q]) = (g.a.x, g.a.y, g.way.x, g.way.y)
        }
        thick = Room(192, 0)
        for (i, r) in (legs.thigh.r + legs.shin.r).enumerated() { thick.at[i] = r }
        for i in 0..<Self.count { rest.at[i] = Vec3(k.rest[i * 3], k.rest[i * 3 + 1], k.rest[i * 3 + 2]) }
    }

    func settle(_ bones: UnsafePointer<Bone>) {
        let n = Self.strands, m = Self.levels
        for i in 0..<Self.count { (at.at[i], home.at[i], speed.at[i]) = (bones[0].point(rest.at[i]), bones[0].point(rest.at[i]), .zero) }
        for s in 0..<n {
            for l in 0..<m {
                let i = s * m + l
                up.at[i] = l > 0 ? length(at.at[i] - at.at[i - 1]) : 0
                across.at[i] = length(at.at[(s + 1) % n * m + l] - at.at[i])
            }
        }
    }
    func clear() { for i in 0..<Self.count { shown.at[i] = .zero } }
    /// The hips have moved on and took it along.
    func follow(_ from: UnsafePointer<Bone>, _ to: UnsafePointer<Bone>) {
        let a = from[0], x = a.x / dot(a.x, a.x), y = a.y / dot(a.y, a.y), z = a.z / dot(a.z, a.z)
        func moved(_ p: Vec3) -> Vec3 {
            let d = p - a.t
            return to[0].point(Vec3(dot(x, d), dot(y, d), dot(z, d)))
        }
        for i in 0..<Self.count { (at.at[i], home.at[i]) = (moved(at.at[i]), moved(home.at[i])) }
    }

    func step(_ dt: Float, _ bones: UnsafePointer<Bone>, _ wind: Vec3, _ ground: Float, _ scale: Float, _ time: Float) {
        let n = Self.strands, m = Self.levels, p = at.at, v = speed.at, t = home.at, o = was.at, hips = bones[0], strand = Self.strand.at
        // whoever bends over a stone lets the back hang, however low they get
        let sits = smooth(0.70, 0.90, unit(hips.y).y)
        func lifted(_ thigh: Int) -> Float { atan2(-dot(bones[thigh].y, hips.z), dot(bones[thigh].y, hips.y)) }
        let (l, r) = (lifted(11), lifted(14)), both = smooth(0.10, 0.35, min(l, r))
        for q in 0..<4 {
            let thigh = 11 + (q >> 1) * 3, b = bones[thigh + (q & 1)], bent = smooth(0.35, -0.20, dot(unit(bones[thigh].y), unit(hips.y))), down = unit(bones[thigh].y).y
            (four.at[0].t[q], four.at[0].x[q], four.at[0].y[q], four.at[0].z[q]) = (b.t, b.x / dot(b.x, b.x), b.y / dot(b.y, b.y), b.z / dot(b.z, b.z))
            limbs.at[q] = Limb(
                shape: limbs.at[q].shape, bone: b, bent: bent,
                low: max(smooth(0.50, -0.30, down), smooth(0.35, 0.65, min(l, r)) * smooth(0.92, 0.10, down)) * sits, rides: max(bent, both * smooth(0.12, 0.50, q < 2 ? l : r)))
        }
        // where the knees point, on the level
        let knees = unit(bones[11].y) + unit(bones[14].y), forward = unit(Vec3(-knees.x, 0, -knees.z) + unit(hips.z) * 0.2)
        let left = unit(hips.x), front = unit(hips.z), blow = length(wind), fall = Vec3(0, -9.81 * scale * dt, 0), drag: Float = 2.2 * dt, low = ground + 0.01 * scale
        for s in 0..<n {
            let i = s * m, turn = Float(s), way = strand[s], other = strand[way.mirrored]
            // gusts run round him, and the cloth flaps in them
            let gust = 0.65 + 0.55 * noise(time * 0.55 + turn * 0.13, 71) + 0.25 * noise(time * 2.3 + turn * 0.6, 72), flap = 0.5 * noise(time * 3.1 + turn * 0.9, 73) * blow
            let air = wind * gust + (left * way.sine + front * way.cosine) * flap
            t[i] = hips.point(rest.at[i])
            p[i] = t[i]
            // when somebody squats or sits, the front lies on the thighs and goes with them
            let round = way.around, share = clamp(0.5 + round.x), side: Float = round.x > 0 ? 1 : -1, mine = side > 0 ? way : other
            let lap = smooth(-0.3, 0.5, round.y), over = mix(limbs.at[2].rides, limbs.at[0].rides, share) * lap, folds = mix(limbs.at[2].bent, limbs.at[0].bent, share), below = mix(limbs.at[2].low, limbs.at[0].low, share) * (1 - lap)
            let on = over + below, back = below / max(on, 1e-4), still = exp(-60 * dt * on), cut = Self.cut + (Self.lap - Self.cut) * on, keep = cut * (dt * dt) / (cut * (dt * dt) + 1)
            laid.at[s] = on
            // it slides from the front of the leg to where it lies in a lap
            let slid = folds * over / max(on, 1e-4) + back * on
            let l = Self.between(way.around, way.lapped, slid), r = Self.between(other.around, other.lapped, slid)
            out.at[s] = (x: SIMD4(l.x, l.x, r.x, r.x), z: SIMD4(l.y, l.y, r.y, r.y))
            let e = Self.between(mine.fronts, mine.lapped, folds), angle = on > 0 ? Self.angle(e) : 0
            for l in 1..<m {
                let j = i + l
                let r = rest.at[j], before = t[j]
                t[j] = hips.point(r)
                if on > 0 {
                    if s == 0 {
                        t[j] += (p[i] + (forward * Self.ahead[l] - Vec3(0, Self.falls[l], 0)) * scale - t[j]) * (on * mix(folds, 1, back))
                    } else {
                        // round the thigh: from its inside over the top to its outside, and below it
                        let g = limbs.at[0].shape, down = mix(mix((g.y0 - r.y) / g.tall, Self.spread[l], folds), Self.under[l], back), c = g.a + g.way * down
                        let takes = mix(Self.hold[l] * mix(0.4 + 0.2 * Float(l), 1, folds), Self.seat[l], back)
                        let far = thickness(0, clamp(down), angle) + Self.gap + (share == 0.5 ? 0.030 * back : 0), y = g.y0 - g.tall * down, x = c.x + e.x * far, z = c.y + e.y * far
                        let on = share == 0.5 ? (bones[11].point(Vec3(x, y, z)) + bones[14].point(Vec3(-x, y, z))) * 0.5 : bones[side > 0 ? 11 : 14].point(Vec3(x * side, y, z))
                        t[j] += (on - t[j]) * (laid.at[s] * takes)
                    }
                }
                // what lies on a leg goes where the leg goes, and is not dragged behind
                p[j] += (t[j] - before) * on
                o[j] = p[j]
                v[j] = v[j] * still + (air - v[j]) * Vec3(drag, drag * 0.5, drag) + fall
                p[j] += v[j] * dt
                p[j] += (t[j] - p[j]) * keep[l]
            }
        }
        for s in 0..<n {
            for l in 1..<m {
                // stiff when it hangs, but in a lap it folds, and folds open up
                let i = s * m + l, r = up.at[i], w = across.at[i], folds = 1.6 * max(laid.at[s], laid.at[(s + 1) % n])
                limits.at[i] = SIMD4(r * mix(0.92, 0.3, laid.at[s]), r * 1.05, w * 0.72, w * (1.08 + 0.14 * Float(l) + folds))
            }
        }
        for _ in 0..<4 {
            for s in 0..<n { for l in 1..<m { tie(s * m + l, s < n - 1 ? (s + 1) * m + l : l, isTop: l == 1) } }
            for s in 0..<n { for l in 1..<m { push(s, s * m + l) } }
        }
        // cloth does not stretch, and rubs where it lies on skin, which keeps folds from trembling
        let rub = 1 - exp(-60 * dt)
        for s in 0..<n {
            for l in 1..<m {
                let i = s * m + l
                p[i] += (o[i] - p[i]) * (rub * laid.at[s])
                p[i].y = max(p[i].y, low)
                let d = p[i] - p[i - 1], far = length(d), most = up.at[i] * 1.08
                if far > most { p[i] = p[i - 1] + d * (most / far) }
            }
        }
        let most = 6 * scale
        for i in 0..<Self.count where i % m > 0 {
            v[i] = ((p[i] - o[i]) / dt).clamped(lowerBound: Vec3(repeating: -most), upperBound: Vec3(repeating: most))
            shown.at[i] = SIMD4(p[i] - hips.point(rest.at[i]), 0)
        }
    }

    /// Keeps a point at its distance from the one above and from the one beside it, `j`.
    @inline(__always) private func tie(_ i: Int, _ j: Int, isTop: Bool) {
        let p = at.at, may = limits.at[i], d = p[i] - p[i - 1], far = max(length(d), 1e-6), e = (clamp(far, may.x, may.y) - far) / far
        p[i] += d * (isTop ? e : e * 0.7)
        if !isTop { p[i - 1] -= d * (e * 0.3) }

        let a = p[j] - p[i], wide = max(length(a), 1e-6), f = (clamp(wide, may.z, may.w) - wide) / wide * 0.35
        p[j] += a * f
        p[i] -= a * f
    }

    /// Point `i` of strand `s` out of the thighs and shins, one after the other. All four are looked at together, as most points touch none of them.
    @inline(__always) private func push(_ s: Int, _ i: Int) {
        let g = four.at, own = out.at[s]
        var p = at.at[i], q = 0
        search: while q < 4 {
            let x = p.x - g.pointee.t.x, y = p.y - g.pointee.t.y, z = p.z - g.pointee.t.z, t = (g.pointee.y0 - g.pointee.y.dot(x, y, z)) / g.pointee.tall
            let fromX = g.pointee.x.dot(x, y, z) * g.pointee.side - (g.pointee.a.x + g.pointee.way.x * t), fromZ = g.pointee.z.dot(x, y, z) - (g.pointee.a.z + g.pointee.way.z * t)
            let out = fromX * own.x + fromZ * own.z, touches = (t .>= 0) .& (t .<= 1) .& ((out .< 0) .| (fromX * fromX + fromZ * fromZ .< g.pointee.reach))
            guard any(touches) else { break }
            while q < 4 {
                defer { q += 1 }
                guard touches[q], let way = way(out: limbs.at + q, s, t[q], SIMD2(fromX[q], fromZ[q]), SIMD2(own.x[q], own.z[q]), out[q]) else { continue }
                p += way
                continue search  // the others see it where it is now
            }
        }
        at.at[i] = p
    }
    /// The way out of one limb for a point that lies at height `t`, 0...1, and `from` its middle.
    @inline(__always) private func way(out b: UnsafePointer<Limb>, _ s: Int, _ t: Float, _ from: SIMD2<Float>, _ own: SIMD2<Float>, _ out: Float) -> Vec3? {
        let g = b.pointee.shape
        // the folds of the groin and the knee give way
        let firm = 1 - b.pointee.bent * max(0, 1 - t / 0.35)
        var to = from
        // when the leg has slipped out past a strand, that is brought back outside on its own side
        if out < 0 {
            let mine = g.side > 0 || s == 0 ? s : Self.strands - s, aside = to - own * out, w = Self.size(aside), r = (thickness(g.first, t, Float(mine)) + Self.gap) * firm
            // unless it is far behind, as the back of a shin is for cloth that lies on the thigh
            if w < r { to += own * (smooth(r, r * 0.55, w) * smooth(-2.2 * r, -1.3 * r, out) * 0.5 * ((r * r - w * w).squareRoot() - out)) }
        }
        let far = Self.size(to)
        if far < g.reach {
            let r = (thickness(g.first, t, Self.angle(to)) + Self.gap) * firm
            if far < r { to = far > 1e-5 ? to * (r / far) : own * r }
        }
        let move = to - from
        return move == .zero ? nil : b.pointee.bone.x * (move.x * g.side) + b.pointee.bone.z * move.y
    }
    @inline(__always) private static func size(_ a: SIMD2<Float>) -> Float { (a.x * a.x + a.y * a.y).squareRoot() }
    /// From one direction towards another.
    @inline(__always) private static func between(_ a: SIMD2<Float>, _ b: SIMD2<Float>, _ k: Float) -> SIMD2<Float> {
        let c = a + (b - a) * k
        return c / size(c)
    }
    /// A direction as `thickness` wants it, -6...6.
    @inline(__always) private static func angle(_ a: SIMD2<Float>) -> Float { atan2(a.x, a.y) / (2 * .pi) * 12 }

    /// What never changes about a strand.
    private struct Strand {
        /// Its direction, seen from above: to the left, and to the front.
        let around: SIMD2<Float>
        /// The same on a raised thigh: the front strand hangs down between the two, and the next ones go over it to its outside.
        let lapped: SIMD2<Float>
        /// The same on a leg that has only begun to bend: seen from its own middle, not from the middle of the hips.
        let fronts: SIMD2<Float>
        /// Where the wind lifts it.
        let sine: Float, cosine: Float
        /// The one in its place on the other side.
        let mirrored: Int
    }
    private static let strand: Room<Strand> = {
        func way(_ a: Float) -> SIMD2<Float> { SIMD2(sin(a), cos(a)) }
        func strand(_ s: Int) -> Strand {
            let a = Float(s) / Float(strands) * 2 * .pi, around = way(Float(s) * .pi / 6), isFront = s < 4
            return Strand(
                around: around, lapped: isFront ? way([-1.55, -0.80, 0.25, 1.05][s]) : around, fronts: isFront ? way([-0.90, 0.05, 0.75, 1.45][s]) : around,
                sine: sin(a), cosine: cos(a), mirrored: (strands - s) % strands)
        }
        let all = Room(strands, strand(0))
        for s in 1..<strands { all.at[s] = strand(s) }
        return all
    }()
    /// How thick a leg is at height `t`, 0...1, in direction `a`, 12 all round.
    @inline(__always) private func thickness(_ first: Int, _ t: Float, _ a: Float) -> Float {
        let h = t * 7, m = min(Int(h), 6), d = a < 0 ? a + 12 : a, whole = Int(d), n = whole < 12 ? whole : 0, k = n < 11 ? n + 1 : 0, r = thick.at + (first + m * 12), w = d - Float(whole)
        return mix(mix(r[n], r[k], w), mix(r[12 + n], r[12 + k], w), h - Float(m))
    }
}

// MARK: - Hanging things

/// A weight on a string, tied to a bone.
struct Pendulum {
    private let d: Figure.Swing
    let parent: Int
    private var at = Vec3.zero, speed = Vec3.zero

    init(_ d: Figure.Swing) {
        self.d = d
        parent = min(max(d.parent, 0), Skeleton.boneCount - 1)
    }

    mutating func settle(_ bones: UnsafePointer<Bone>) { (at, speed) = (bones[parent].point(d.pivot + d.down * d.length), .zero) }
    /// The bone has moved on and took it along.
    mutating func follow(_ from: UnsafePointer<Bone>, _ to: UnsafePointer<Bone>) { at += to[parent].point(d.pivot) - from[parent].point(d.pivot) }

    /// Returns the bone it hangs on, turned about the knot.
    mutating func step(_ dt: Float, _ bones: UnsafePointer<Bone>, _ wind: Vec3, _ scale: Float) -> Bone {
        let bone = bones[parent], knot = bone.point(d.pivot), rest = bone.point(d.pivot + d.down * d.length) - knot, long = max(length(rest), 1e-5), r = rest / long
        let pull = d.stiff * 900, slow = d.damp + 0.7 * pull.squareRoot(), was = at
        // the damping as a share that can never be more than all of it
        speed = (speed + ((knot + rest - at) * pull + wind * (0.5 * slow) + Vec3(0, -9.81 * scale, 0)) * dt) / (1 + slow * dt)
        at += speed * dt
        var e = unit(at - knot)
        if let off = d.off {
            let f = unit(bone.x * off.x + bone.y * off.y + bone.z * off.z), inside = dot(e, f) - dot(r, f)
            if inside < 0 { e -= f * inside }
        }
        e = unit(e)
        let along = clamp(dot(e, r), -1, 1)
        if along < cos(d.cone) {
            let side = e - r * along, l = length(side)
            e = r * cos(d.cone) + (l > 1e-5 ? side / l : square(bone.x, to: r)) * sin(d.cone)
        }
        at = knot + e * long
        speed = (at - was) / dt

        // the shortest turn from the one direction to the other
        let a = cross(r, e), k = dot(r, e), f = 1 / (1 + max(k, -0.999))
        func turned(_ v: Vec3) -> Vec3 { v * k + cross(a, v) + a * (dot(a, v) * f) }
        return Bone(x: turned(bone.x), y: turned(bone.y), z: turned(bone.z), t: knot + turned(bone.t - knot))
    }
}

// MARK: - Small things

/// Room for numbers that stays in one place, so that nothing has to be made anew from frame to frame.
final class Room<T> {
    let at: UnsafeMutablePointer<T>
    private let count: Int

    init(_ count: Int, _ value: T) {
        self.count = count
        at = .allocate(capacity: count)
        at.initialize(repeating: value, count: count)
    }
    deinit {
        at.deinitialize(count: count)
        at.deallocate()
    }
}

extension Bone {
    @inline(__always) func point(_ p: Vec3) -> Vec3 { x * p.x + y * p.y + z * p.z + t }
    @inline(__always) static func between(_ a: Bone, _ b: Bone, _ k: Float) -> Bone { Bone(x: mix(a.x, b.x, k), y: mix(a.y, b.y, k), z: mix(a.z, b.z, k), t: mix(a.t, b.t, k)) }
}

private extension Dice {
    /// Around zero, seldom more than two.
    mutating func normal() -> Float { (-2 * log(max(unit(), 1e-7))).squareRoot() * cos(2 * .pi * unit()) }
}

/// The share of the way that something goes in `dt` when it takes about `tau` seconds.
@inline(__always) private func ease(_ dt: Float, _ tau: Float) -> Float { 1 - exp(-dt / tau) }

/// Smooth and random over time, -1...1.
private func noise(_ t: Float, _ seed: Int) -> Float {
    func hash(_ i: Int) -> Float {
        var x = UInt32(truncatingIfNeeded: i &* 374_761_393 &+ seed &* 668_265_263)
        x = (x ^ (x >> 13)) &* 1_274_126_177
        return Float((x ^ (x >> 16)) >> 8) / Float(1 << 23) - 1
    }
    let i = t.rounded(.down)
    return mix(hash(Int(i)), hash(Int(i) + 1), smooth(t - i))
}
