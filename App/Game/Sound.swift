import AVFoundation
import AudioToolbox
import GameCore
import QuartzCore

/// Everything that is heard. The game says what happened, how hard and where; once in every frame it is decided here which take is
/// played for it, when, and at whose expense. The takes were made by `Tools/sounds` and are listed in its catalogue.
final class Sound {
    // MARK: What others set

    var isMuted = false
    /// 0...1, as the player set them.
    var effects: Float = 0.85
    var musicVolume: Float = 0.7
    /// How close the workers are to losing their patience, 0...1.
    var tension: Float = 0
    /// The world is only seen from far away, behind a menu, and not heard, but for its air.
    var isAway = false
    /// Nothing: no air and no music.
    var surroundings: Surroundings?
    /// For measuring: every take just as it was made, and a loop alone.
    var isExact = false
    var only: Loop?
    /// Hears about everything that is played, or why not. Only for recordings.
    var onPlay: ((String) -> Void)?

    // MARK: What is remembered

    private struct Request {
        let name: Name
        let step: Int
        let volume: Float
        let side: Float
        let pitch: Float
        let after: Float
    }
    /// The takes of one sound, or of one step of it, and the order in which they come.
    private struct Bag {
        let takes: [SoundFiles.Take]
        private var order: [Int]
        private var next = 0

        init(_ t: [SoundFiles.Take]) {
            takes = t
            order = Array(t.indices)
        }
        /// Every take once, in any order, and then all of them again, but never the same one twice in a row.
        mutating func draw(_ dice: inout Dice) -> Int {
            if next == 0 || next >= order.count {
                let before = next == 0 ? -1 : order[order.count - 1]
                order.shuffle(using: &dice)
                if order.count > 1, order[0] == before { order.swapAt(0, order.count - 1) }
                next = 0
            }
            next += 1
            return order[next - 1]
        }
    }
    /// What is known about one sound between two times it is heard. Moments are frames of the desk's clock.
    private final class Memory {
        let entry: Entry
        /// One for each step of a chain; most sounds have one step.
        var bags: [Bag] = []
        /// When it began last, and how many have rolled along since.
        var last = -1_000_000
        var rolled = 0
        var burst = -1_000_000
        var inBurst = 0
        /// How many are wanted in this frame.
        var together = 0
        /// How many more may come just now, and how often it was heard lately.
        var credit: Float
        var heat: Float = 0
        private var asOf = 0

        init(_ e: Entry) {
            entry = e
            credit = e.reserve
        }
        func catchUp(_ now: Int) {
            let seconds = Float(now - asOf) / Float(MixingDesk.rate)
            asOf = now
            credit = min(credit + seconds * entry.most, entry.reserve)
            heat *= expf(-seconds / 3.5)
        }
    }
    private struct Seat {
        var begin = 0
        var end = 0
        var weight: Float = 0
    }
    /// Something big is heard, and others step back for it.
    private struct Hold {
        let dip: Dip
        let strength: Float
        let from: Int
        let until: Int
    }
    /// Tiles that broke at nearly the same time.
    private struct Ruin {
        var count = 0
        var first = 0
        var last = 0
        var side: Float = 0
    }

    private let engine = AVAudioEngine()
    private let desk = MixingDesk()
    private let music: Music
    private let air: Air
    private let isOffline: Bool
    private var dice: Dice
    private let memories = Name.allCases.map { Memory(Sound.entry($0)) }
    private var seats: [Seat]
    /// Where the seats of each bus begin.
    private let firstSeat: [Int]
    private var waiting: [Request] = []
    private var holds: [Hold] = []
    private var ruin = Ruin()
    private var musicDip: Float = 0
    private var restDip: Float = 0
    private var release: Float = 0.5
    private var softer: Float = 1
    private var told: [Float]
    private var retry: Float = 0
    private var lastUpdate: CFTimeInterval = 0
    private var watcher: NSObjectProtocol?
    private var pulse: Timer?

    /// `isOffline` is for recordings: nothing is heard, `render` gives back what would be, and the same game always sounds the same.
    init(isOffline: Bool = false) {
        self.isOffline = isOffline
        let seed: UInt64 = isOffline ? 1 : UInt64.random(in: 0...UInt64.max)
        dice = Dice(seed: seed)
        music = Music(desk, isOffline: isOffline, seed: seed &+ 1)
        air = Air(desk, isOffline: isOffline)
        var first: [Int] = [], total = 0
        for b in Bus.allCases {
            first.append(total)
            total += b.voices
        }
        firstSeat = first
        seats = Array(repeating: Seat(), count: total)
        told = Array(repeating: -1, count: Bus.allCases.count)
        waiting.reserveCapacity(Self.crowd)
        connect()
        load()
        start()
        guard !isOffline else { return }
        // headphones come and go: the engine stops then, and wants to be started again
        watcher = NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: engine, queue: .main) { [weak self] _ in self?.start() }
        // no frames are drawn while the game is hidden, but it goes on sounding
        pulse = Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { [weak self] _ in self?.goOn() }
    }
    deinit {
        pulse?.invalidate()
        if let watcher { NotificationCenter.default.removeObserver(watcher) }
        engine.stop()
    }

    // MARK: The engine

    /// Everything leaves the desk in two streams: what is heard at once, and what goes through the open hall of the temple first.
    /// At the very end a limiter keeps the loudest moments one decibel below full scale.
    private func connect() {
        let stereo = AVAudioFormat(standardFormatWithSampleRate: MixingDesk.rate, channels: 2)!, desk = self.desk
        let straight = AVAudioSourceNode(format: stereo) { _, _, frames, list in
            desk.pour(.straight, Int(frames), into: UnsafeMutableAudioBufferListPointer(list))
            return noErr
        }
        let far = AVAudioSourceNode(format: stereo) { _, _, frames, list in
            desk.pour(.hall, Int(frames), into: UnsafeMutableAudioBufferListPointer(list))
            return noErr
        }
        let hall = AVAudioUnitReverb(), sum = AVAudioMixerNode()
        let limiter = AVAudioUnitEffect(audioComponentDescription: AudioComponentDescription(
            componentType: kAudioUnitType_Effect, componentSubType: kAudioUnitSubType_PeakLimiter, componentManufacturer: kAudioUnitManufacturer_Apple,
            componentFlags: 0, componentFlagsMask: 0))
        let nodes: [AVAudioNode] = [straight, far, hall, sum, limiter]
        for n in nodes { engine.attach(n) }
        hall.loadFactoryPreset(.mediumChamber)
        hall.wetDryMix = 100
        AudioUnitSetParameter(limiter.audioUnit, AudioUnitParameterID(kLimiterParam_AttackTime), kAudioUnitScope_Global, 0, 0.004, 0)
        AudioUnitSetParameter(limiter.audioUnit, AudioUnitParameterID(kLimiterParam_DecayTime), kAudioUnitScope_Global, 0, 0.05, 0)
        AudioUnitSetParameter(limiter.audioUnit, AudioUnitParameterID(kLimiterParam_PreGain), kAudioUnitScope_Global, 0, 1, 0)
        engine.connect(straight, to: sum, format: stereo)
        engine.connect(far, to: hall, format: stereo)
        engine.connect(hall, to: sum, format: stereo)
        engine.connect(sum, to: limiter, format: stereo)
        engine.connect(limiter, to: engine.mainMixerNode, format: stereo)
        engine.mainMixerNode.outputVolume = Self.gain(-1)
    }
    private func start() {
        guard !engine.isRunning else { return }
        do {
            if isOffline, !engine.isInManualRenderingMode {
                let stereo = AVAudioFormat(standardFormatWithSampleRate: MixingDesk.rate, channels: 2)!
                try engine.enableManualRenderingMode(.offline, format: stereo, maximumFrameCount: 4_096)
            }
            try engine.start()
        } catch {
            retry = 2  // there may be nothing to play on just now
        }
    }
    var isRunning: Bool { engine.isRunning }

    private func load() {
        let files = memories.map(\.entry.file)
        if isOffline {
            for (m, f) in zip(memories, files) { m.bags = SoundFiles.takes(f).map { Bag($0) } }
            return
        }
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            let takes = files.map { SoundFiles.takes($0) }
            DispatchQueue.main.async {
                guard let self else { return }
                for (m, t) in zip(self.memories, takes) { m.bags = t.map { Bag($0) } }
            }
        }
    }

    // MARK: Playing

    /// More than this in one frame is only noise.
    private static let crowd = 160

    /// `side` runs from -1 at the left edge of the picture to 1 at the right, and `after` is how many seconds to wait.
    /// Buttons are heard whatever the world is doing, and so is everything that `isNear`.
    func play(_ name: Name, step: Int = 0, volume: Float = 1, side: Float = 0, pitch: Float = 1, after: Float = 0, isNear: Bool = false) {
        guard volume.isFinite, volume > 0.03, waiting.count < Self.crowd else { return }
        guard isNear || !isAway || memories[name.rawValue].entry.bus == .interface else { return }
        waiting.append(Request(name: name, step: max(step, 0), volume: volume, side: side.isFinite ? clamp(side, -1, 1) : 0, pitch: clamp(pitch, 0.5, 2), after: max(after, 0)))
    }

    /// Once in every frame, in menus too.
    func update(_ dt: Float) {
        lastUpdate = CACurrentMediaTime()
        guard engine.isRunning else {
            waiting.removeAll(keepingCapacity: true)
            retry -= dt
            if retry <= 0, !isOffline { start() }
            return
        }
        let now = desk.now
        for r in waiting { memories[r.name.rawValue].together += 1 }
        waiting.sort { $0.volume > $1.volume }  // when there are too many, the hardest hits are heard
        for r in waiting { begin(r, now) }
        for r in waiting { memories[r.name.rawValue].together = 0 }
        waiting.removeAll(keepingCapacity: true)
        slideAfterRuin(now)

        stepBack(dt, now)
        let heard = surroundings
        air.update(dt, heard, tension: tension, isAway: isAway, only: only)
        if let heard { music.update(dt, heard, tension: tension) }
        ease(&softer, to: isAway || heard?.mood == .paused ? 0.5 : 1, rate: 2, dt)
        setLevels()
    }
    private func goOn() {
        let since = CACurrentMediaTime() - lastUpdate
        if since > 0.25 { update(Float(min(since, 0.5))) }
    }

    /// Hits closer together than this, in frames, belong to one roll or are one sound.
    private static let window = Sound.frames(0.055)

    private func begin(_ r: Request, _ now: Int) {
        let m = memories[r.name.rawValue], e = m.entry
        if r.name == .crack || r.name == .shatter { addRuin(r, now) }
        guard !m.bags.isEmpty else { return }
        m.catchUp(now)
        // a soft hit needs more left in reserve than a hard one
        let needed: Float = 1 + (1 - min(r.volume, 1)) * (e.reserve - 1) * 0.7
        if e.most > 0, m.credit < needed { return report("thinned", r, now) }

        var at = now + Self.frames(r.after), volume = r.volume
        switch e.manner {
        case .single: break
        case .merges:
            if at - m.last < Self.window { return report("merged", r, now) }
            volume *= 1 + 0.12 * Float(min(max(m.together, 1), 4) - 1)
        case .sparse:
            if now - m.burst > Self.frames(0.3) { (m.burst, m.inBurst) = (now, 0) }
            m.inBurst += 1
            guard m.inBurst == 1 || m.inBurst == 5 else { return report("merged", r, now) }
        case .rolls:
            if at - m.last < Self.window {
                guard m.rolled < 5 else { return report("merged", r, now) }
                at = max(at, m.last + Self.frames(dice.range(0.025, 0.045)))
                volume *= Self.gain(-1.5 * Float(m.rolled))
            } else {
                m.rolled = 0
            }
        }
        if !isExact {
            let weary = min(4, max(0, m.heat - e.ease) / e.ease * 2.7)
            volume *= Self.gain(dice.range(-e.stray, e.stray) - weary)
        }
        let weight = volume * Self.gain(e.level + e.growth.level * Float(min(r.step, 8)))
        guard let place = seat(on: e.bus, for: weight, now) else { return report("dropped", r, now) }

        let bag = min(r.step, m.bags.count - 1), n = m.bags[bag].draw(&dice), take = m.bags[bag].takes[n]
        let sway: Float = isExact || e.isTuned ? 1 : dice.range(0.96, 1.04)
        let step = Double(r.pitch * sway) * take.rate / MixingDesk.rate, end = at + Int(Double(take.count) / step)
        let sides = Self.sides(r.side, isWide: take.channels > 1)
        take.fetch()
        let voice = MixingDesk.Voice(
            samples: take.samples, count: take.count, channels: take.channels, begin: at, step: step, left: sides.left * volume, right: sides.right * volume, bus: e.bus.rawValue)
        guard desk.tell(.play(voice, seat: place)) else { return report("dropped", r, now) }
        seats[place] = Seat(begin: at, end: end + 512, weight: weight)
        m.last = at
        m.rolled += 1
        m.credit -= 1
        m.heat += 1
        if let d = e.dip {
            // a melody is left alone until it is nearly over; after a blow the music comes back while it still dies away
            let long = e.bus == .stingers ? (end - at) * 3 / 4 : (end - at) / 2
            let deep = Dip(music: d.music + e.growth.music * Float(r.step), rest: d.rest, release: d.release)
            holds.append(Hold(dip: deep, strength: min(1, r.volume), from: at, until: at + long))
        }
        report("played", r, now, take: n, volume: volume, delay: at - now)
    }

    /// A free seat, or the one of whoever matters least by now, unless the newcomer matters even less.
    private func seat(on bus: Bus, for weight: Float, _ now: Int) -> Int? {
        var best = -1, least = weight
        for i in firstSeat[bus.rawValue]..<(firstSeat[bus.rawValue] + bus.voices) {
            let s = seats[i]
            if s.end <= now { return i }
            let left = Float(s.end - now) / Float(max(s.end - s.begin, 1)), matters = s.weight * min(left, 1)
            if matters < least { (best, least) = (i, matters) }
        }
        return best < 0 ? nil : best
    }

    /// Both sides together are equally strong wherever it is, and nothing is ever heard on one side only.
    private static func sides(_ side: Float, isWide: Bool) -> (left: Float, right: Float) {
        let a = (1 + side * (isWide ? 0.3 : 0.6)) * .pi / 4, whole: Float = isWide ? 1.4142 : 1
        return (cosf(a) * whole, sinf(a) * whole)
    }
    private static func frames(_ seconds: Float) -> Int { Int(Double(seconds) * MixingDesk.rate) }
    private static func gain(_ decibels: Float) -> Float { powf(10, decibels / 20) }

    // MARK: Rubble

    private func addRuin(_ r: Request, _ now: Int) {
        if ruin.count < 3, now - ruin.first > Self.frames(0.25) { ruin = Ruin(count: 0, first: now, last: now, side: 0) }
        ruin.count += 1
        ruin.last = now
        ruin.side += r.side
    }
    /// Three tiles or more leave a slide of rubble behind them, the more the louder.
    private func slideAfterRuin(_ now: Int) {
        guard ruin.count >= 3, now - ruin.last > Self.frames(0.12) || now - ruin.first > Self.frames(0.5) else { return }
        let n = Float(ruin.count)
        begin(Request(name: .rubble, step: 0, volume: min(0.62 + 0.06 * n, 1.2), side: ruin.side / n, pitch: 1, after: 0), now)
        ruin = Ruin()
    }

    // MARK: Levels

    private func stepBack(_ dt: Float, _ now: Int) {
        holds.removeAll { $0.until < now }
        var most: Float = 0, rest: Float = 0, back = release
        for h in holds where h.from <= now {
            let deep = h.dip.music * h.strength
            if deep > most { (most, back) = (deep, h.dip.release) }
            rest = max(rest, h.dip.rest * h.strength)
        }
        if most > musicDip * 0.9 { release = back }  // a small one on the way back from a big one does not hurry it
        ease(&musicDip, to: most, rate: most > musicDip ? 65 : 2.2 / release, dt)
        ease(&restDip, to: rest, rate: rest > restDip ? 65 : 2.2 / release, dt)
    }

    /// The sliders are where they were made to be when everything sounds as the catalogue has it.
    private func setLevels() {
        let whole = isMuted ? 0 : Self.curve(effects / 0.85), rest = Self.gain(-restDip)
        for bus in Bus.allCases {
            let goal: Float = switch bus {
            case .stone, .magic, .interface, .stingers: whole
            case .crew: whole * rest
            case .air: whole * rest * softer
            case .music: isMuted ? 0 : Self.curve(musicVolume / 0.7) * Self.gain(1 - musicDip)
            }
            let i = bus.rawValue
            guard abs(goal - told[i]) > 0.0002 || (goal == 0 && told[i] != 0), desk.tell(.level(bus: i, goal)) else { continue }
            told[i] = goal
        }
    }
    /// A slider feels even when its lower half is softer than half.
    private static func curve(_ x: Float) -> Float { x * x }

    // MARK: Recording

    /// How long each take of a sound is, in seconds.
    func lengths(of name: Name) -> [(step: Int, seconds: Double)] {
        memories[name.rawValue].bags.enumerated().flatMap { i, bag in bag.takes.map { (step: i, seconds: Double($0.count) / $0.rate) } }
    }

    /// The next stretch of what one would hear. Offline only.
    func render(_ frames: AVAudioFrameCount, into buffer: AVAudioPCMBuffer) throws {
        music.readOn()
        _ = try engine.renderOffline(frames, to: buffer)
    }

    private func report(_ what: String, _ r: Request, _ now: Int, take: Int = -1, volume: Float = 0, delay: Int = 0) {
        guard let onPlay else { return }
        let m = memories[r.name.rawValue], bag = m.bags.isEmpty ? nil : m.bags[min(r.step, m.bags.count - 1)], name = m.entry.file.padding(toLength: 14, withPad: " ", startingAt: 0)
        var line = String(format: "%8.3f  ", Double(now) / MixingDesk.rate) + what.padding(toLength: 8, withPad: " ", startingAt: 0) + name
        line += String(format: " asked %.2f  side %+.2f  pitch %.2f", r.volume, r.side, r.pitch)
        if m.bags.count > 1 { line += String(format: "  step %2d", r.step + 1) }
        if take >= 0 { line += String(format: "  take %2d of %2d  volume %.2f  after %3.0f ms", take + 1, bag?.takes.count ?? 0, volume, Double(delay) / MixingDesk.rate * 1000) }
        onPlay(line)
    }
}
