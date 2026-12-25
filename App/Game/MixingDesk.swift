import AVFoundation
import Synchronization

/// Adds up everything that sounds, on the audio thread: the takes being played, the loops of the air, and the music.
///
/// It takes the place of a player node for every voice. Each hit begins at an exact frame and at its own pitch, a voice that has to
/// make room fades instead of clicking, and everything goes on where it was when the engine stops and starts again. It also counts the
/// time that all sounds are measured by, so that a recording made without a loudspeaker is the same as what is heard.
///
/// The game talks to it only through `tell`. Nothing in here waits, and nothing asks for memory once it has begun.
final class MixingDesk: @unchecked Sendable {
    static let rate: Double = 48_000
    /// How many frames are kept for the engine to come and get, how many are made at once, and how many orders can wait. The first and the last are powers of two.
    private static let length = 16_384, slice = 512, room = 1_024
    /// Voices that had to make room and are fading away.
    private static let tails = 8
    private static let scale: Float = 1 / 32_768

    /// One take being played.
    struct Voice {
        var samples: UnsafePointer<Int16>
        var count: Int
        var channels: Int
        /// The frame of the desk's clock at which it is first heard.
        var begin: Int
        /// How far it goes on in the take with each frame: 1 is the pitch it was made at.
        var step: Double
        var left: Float
        var right: Float
        var bus: Int
        var place: Double = 0
        var fade: Float = 1
        /// How much of it goes with each frame, once it has to make room.
        var fading: Float = 0
    }
    enum Order {
        case play(Voice, seat: Int)
        case level(bus: Int, Float)
        case loop(Int, SoundFiles.Take)
        case loopLevel(Int, Float)
        case reelLevels(Int, bed: Float, beat: Float)
    }

    /// A level on its way to where it was told to go, so that nothing ever jumps.
    private struct Level {
        var now: Float = 0
        var goal: Float = 0
        /// Where it stands, and how far it goes with each of the next `n` frames.
        mutating func move(_ n: Int) -> (from: Float, step: Float) {
            let from = now
            now += (goal - now) * (1 - expf(-Float(n) / 480))
            if abs(goal - now) < 0.00001 { now = goal }
            return (from, (now - from) / Float(n))
        }
    }
    private struct Round {
        var samples: UnsafePointer<Int16>
        var count = 0
        var channels = 1
        var at = 0
        var bus = 0
        var level = Level()
    }

    /// Both decks of the music.
    let reels = [Reel(), Reel()]

    private let seats: Int
    private let nothing: UnsafeMutablePointer<Int16>
    private let voices: UnsafeMutablePointer<Voice>
    private let rounds: UnsafeMutablePointer<Round>
    private let levels: UnsafeMutablePointer<Level>
    private let echoes: UnsafeMutablePointer<Float>
    /// Two for each reel: its bed and its beat.
    private let reelLevels: UnsafeMutablePointer<Level>
    /// Left and right of every bus, one slice long.
    private let sums: UnsafeMutablePointer<Float>
    /// Left and right of what is heard at once, then left and right of what goes through the hall.
    private let tape: UnsafeMutablePointer<Float>
    /// What the filters before the hall remember: two for each side.
    private let filters: UnsafeMutablePointer<Float>
    private var made = 0
    private var straight = 0, hall = 0

    private let orders: UnsafeMutablePointer<Order>
    private let given = Atomic<Int>(0), obeyed = Atomic<Int>(0), clock = Atomic<Int>(0)

    init() {
        func space<T>(_ n: Int, _ x: T) -> UnsafeMutablePointer<T> {
            let p = UnsafeMutablePointer<T>.allocate(capacity: n)
            p.initialize(repeating: x, count: n)
            return p
        }
        let buses = Sound.Bus.allCases, loops = Sound.Loop.allCases
        seats = buses.reduce(0) { $0 + $1.voices }
        let silence = space(16, Int16(0))
        nothing = silence
        let voice = Voice(samples: silence, count: 0, channels: 1, begin: 0, step: 1, left: 0, right: 0, bus: 0)
        voices = space(seats + Self.tails, voice)
        rounds = space(loops.count, Round(samples: silence))
        levels = space(buses.count, Level())
        echoes = space(buses.count, Float(0))
        reelLevels = space(reels.count * 2, Level())
        sums = space(buses.count * 2 * Self.slice, Float(0))
        tape = space(4 * Self.length, Float(0))
        filters = space(4, Float(0))
        orders = space(Self.room, Order.level(bus: 0, 0))
        for b in buses { echoes[b.rawValue] = b.echo }
        for l in loops { rounds[l.rawValue].bus = l.bus.rawValue }
    }
    deinit {
        nothing.deallocate()
        voices.deallocate()
        rounds.deallocate()
        levels.deallocate()
        echoes.deallocate()
        reelLevels.deallocate()
        sums.deallocate()
        tape.deallocate()
        filters.deallocate()
        orders.deallocate()
    }

    // MARK: On the main thread

    /// The frame that will be made next. Every sound is timed by this clock.
    var now: Int { clock.load(ordering: .acquiring) }

    /// Returns false when too many orders are waiting, because nobody has listened for a while.
    @discardableResult func tell(_ o: Order) -> Bool {
        let n = given.load(ordering: .relaxed)
        guard n - obeyed.load(ordering: .acquiring) < Self.room else { return false }
        orders[n & (Self.room - 1)] = o
        given.store(n + 1, ordering: .releasing)
        return true
    }

    // MARK: On the audio thread

    enum Stream { case straight, hall }

    /// Hands over the next frames of one of the two streams. Whichever is asked for first makes them for both.
    func pour(_ stream: Stream, _ frames: Int, into list: UnsafeMutableAudioBufferListPointer) {
        var from = stream == .straight ? straight : hall
        if from + frames > made { make(from + frames - made) }
        from = max(from, made - Self.length)
        let first = tape + (stream == .straight ? 0 : 2 * Self.length)
        var out = 0
        while out < frames {
            let at = (from + out) & (Self.length - 1), n = min(frames - out, Self.length - at)
            for c in 0..<min(list.count, 2) {
                guard let data = list[c].mData else { continue }
                (data.assumingMemoryBound(to: Float.self) + out).update(from: first + c * Self.length + at, count: n)
            }
            out += n
        }
        if stream == .straight { straight = from + frames } else { hall = from + frames }
    }

    private func make(_ frames: Int) {
        var left = frames
        while left > 0 {
            listen()
            let at = made & (Self.length - 1), n = min(left, Self.slice, Self.length - at)
            mix(at, n)
            made += n
            left -= n
        }
        clock.store(made, ordering: .releasing)
    }

    private func listen() {
        let last = given.load(ordering: .acquiring)
        var n = obeyed.load(ordering: .relaxed)
        guard n != last else { return }
        while n != last {
            obey(orders[n & (Self.room - 1)])
            n += 1
        }
        obeyed.store(n, ordering: .releasing)
    }
    private func obey(_ o: Order) {
        switch o {
        case .play(let v, let seat):
            if voices[seat].count > 0, voices[seat].begin < made { fadeOut(voices[seat]) }
            voices[seat] = v
        case .level(let bus, let x): levels[bus].goal = x
        case .loop(let i, let take):
            rounds[i].samples = take.samples
            rounds[i].count = take.count
            rounds[i].channels = take.channels
        case .loopLevel(let i, let x): rounds[i].level.goal = x
        case .reelLevels(let i, let bed, let beat):
            reelLevels[i * 2].goal = bed
            reelLevels[i * 2 + 1].goal = beat
        }
    }
    /// Whoever loses a seat to somebody else is gone after five milliseconds.
    private func fadeOut(_ v: Voice) {
        var i = seats
        while i < seats + Self.tails - 1, voices[i].count > 0 { i += 1 }
        voices[i] = v
        voices[i].fading = 1 / 240
    }

    /// Makes `n` frames of both streams, and puts them down at `at`.
    private func mix(_ at: Int, _ n: Int) {
        let buses = Sound.Bus.music.rawValue + 1
        sums.update(repeating: 0, count: buses * 2 * Self.slice)
        for i in 0..<(seats + Self.tails) where voices[i].count > 0 { play(voices + i, n) }
        for i in 0..<(Sound.Loop.tension.rawValue + 1) { turn(rounds + i, n) }
        let musicLeft = sums + Sound.Bus.music.rawValue * 2 * Self.slice, musicRight = musicLeft + Self.slice
        for i in 0..<reels.count {
            let bed = reelLevels[i * 2].move(n), beat = reelLevels[i * 2 + 1].move(n)
            reels[i].pour(n, musicLeft, musicRight, bed: bed, beat: beat)
        }

        let left = tape + at, right = left + Self.length, farLeft = right + Self.length, farRight = farLeft + Self.length
        left.update(repeating: 0, count: n)
        right.update(repeating: 0, count: n)
        farLeft.update(repeating: 0, count: n)
        farRight.update(repeating: 0, count: n)
        for b in 0..<buses {
            let (from, step) = levels[b].move(n), echo = echoes[b], l = sums + b * 2 * Self.slice, r = l + Self.slice
            guard from != 0 || step != 0 else { continue }
            var gain = from
            for i in 0..<n {
                gain += step
                let x = l[i] * gain, y = r[i] * gain
                left[i] += x
                right[i] += y
                farLeft[i] += x * echo
                farRight[i] += y * echo
            }
        }
        soften(farLeft, filters, n)
        soften(farRight, filters + 2, n)
    }
    /// Neither rumble nor hiss goes into the hall: it would only get muddy, or harsh. Two simple filters, at 180 Hz and at 5500 Hz.
    private func soften(_ x: UnsafeMutablePointer<Float>, _ memory: UnsafeMutablePointer<Float>, _ n: Int) {
        var low = memory[0], high = memory[1]
        for i in 0..<n {
            low += (x[i] - low) * 0.0233
            high += (x[i] - low - high) * 0.513
            x[i] = high
        }
        memory[0] = low
        memory[1] = high
    }

    private func play(_ v: UnsafeMutablePointer<Voice>, _ n: Int) {
        var voice = v.pointee
        let start = max(voice.begin - made, 0)
        guard start < n else { return }
        let left = sums + voice.bus * 2 * Self.slice, right = left + Self.slice
        let s = voice.samples, isWide = voice.channels > 1, a = voice.left * Self.scale, b = voice.right * Self.scale
        for i in start..<n {
            let k = Int(voice.place)
            guard k < voice.count, voice.fade > 0 else {
                voice.count = 0
                break
            }
            let t = Float(voice.place - Double(k))
            if isWide {
                let p = s + k * 2
                left[i] += Self.between(p[-2], p[0], p[2], p[4], t) * a * voice.fade
                right[i] += Self.between(p[-1], p[1], p[3], p[5], t) * b * voice.fade
            } else {
                let p = s + k, x = Self.between(p[-1], p[0], p[1], p[2], t) * voice.fade
                left[i] += x * a
                right[i] += x * b
            }
            voice.place += voice.step
            voice.fade -= voice.fading
        }
        v.pointee = voice
    }
    /// A smooth curve through four samples, read between the second and the third.
    @inline(__always) private static func between(_ p: Int16, _ q: Int16, _ r: Int16, _ s: Int16, _ t: Float) -> Float {
        let a = Float(p), b = Float(q), c = Float(r), d = Float(s)
        let one: Float = c - a
        let two: Float = 2 * a - 5 * b + 4 * c - d
        let three: Float = 3 * (b - c) + d - a
        return b + 0.5 * t * (one + t * (two + t * three))
    }

    /// One more stretch of a loop.
    private func turn(_ r: UnsafeMutablePointer<Round>, _ n: Int) {
        let (from, step) = r.pointee.level.move(n)
        guard r.pointee.count > 0, from != 0 || step != 0 else { return }
        let round = r.pointee, left = sums + round.bus * 2 * Self.slice, right = left + Self.slice, second = round.channels > 1 ? 1 : 0
        // one channel on two loudspeakers would be louder than it was made
        let scale = Self.scale * (round.channels > 1 ? 1 : 0.7071)
        var at = round.at, gain = from
        for i in 0..<n {
            gain += step
            let p = round.samples + at * round.channels
            left[i] += Float(p[0]) * gain * scale
            right[i] += Float(p[second]) * gain * scale
            at += 1
            if at == round.count { at = 0 }
        }
        r.pointee.at = at
    }
}
