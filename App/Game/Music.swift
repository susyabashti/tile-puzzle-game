import AVFoundation
import GameCore

/// Harp, reed flute, hand drums and a low drone, played from notes written here. Every part is a loop of its own length,
/// so that the whole comes round again only after many minutes.
final class Music {
    private enum Part: Int, CaseIterable { case drone, harp, flute, drums, urgent }

    private let mixer = AVAudioMixerNode()
    private let hall = AVAudioUnitReverb()
    private let players = Part.allCases.map { _ in AVAudioPlayerNode() }
    private let format = AVAudioFormat(standardFormatWithSampleRate: Double(Tape.rate), channels: 2)!
    private var isReady = false

    /// 0...1
    var volume: Float = 0.7 { didSet { mixer.outputVolume = volume * 0.62 } }
    /// How close the workers are to losing their patience. The drums know it first.
    var tension: Float = 0 {
        didSet { if tension != oldValue { players[Part.urgent.rawValue].volume = tension * tension } }
    }

    init(_ engine: AVAudioEngine) {
        engine.attach(mixer)
        engine.attach(hall)
        hall.loadFactoryPreset(.largeHall2)
        hall.wetDryMix = 30
        for p in players {
            engine.attach(p)
            engine.connect(p, to: mixer, format: format)
        }
        engine.connect(mixer, to: hall, format: format)
        engine.connect(hall, to: engine.mainMixerNode, format: nil)
        players[Part.urgent.rawValue].volume = 0
        mixer.outputVolume = volume * 0.62
        DispatchQueue.global(qos: .utility).async { [weak self] in
            let tapes = [Score.drone(), Score.harp(), Score.flute(), Score.drums(), Score.urgent()]
            DispatchQueue.main.async { self?.start(tapes, engine) }
        }
    }

    private func start(_ tapes: [Tape], _ engine: AVAudioEngine) {
        guard engine.isRunning else { return }
        let begin = AVAudioTime(hostTime: mach_absolute_time() + AVAudioTime.hostTime(forSeconds: 0.25))
        for (p, t) in zip(players, tapes) {
            let b = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(t.count))!
            b.frameLength = b.frameCapacity
            t.left.withUnsafeBufferPointer { b.floatChannelData![0].update(from: $0.baseAddress!, count: t.count) }
            t.right.withUnsafeBufferPointer { b.floatChannelData![1].update(from: $0.baseAddress!, count: t.count) }
            p.scheduleBuffer(b, at: nil, options: .loops)
            p.play(at: begin)
        }
        isReady = true
    }
}

/// A loop being recorded. Whatever rings on past its end is heard at its beginning.
private struct Tape {
    static let rate: Float = 48_000
    /// Four beats to a bar, 66 to the minute.
    static let beat = 43_200
    var left: [Float], right: [Float]
    var count: Int { left.count }

    init(bars: Int) {
        left = [Float](repeating: 0, count: bars * 4 * Self.beat)
        right = left
    }
    /// `at` is in beats, `side` runs from -1 on the left to 1 on the right.
    mutating func add(_ sound: [Float], at: Float, late: Float = 0, side: Float = 0, _ gain: Float) {
        let a = (side + 1) * .pi / 4, l = cosf(a) * gain, r = sinf(a) * gain, n = count
        var k = Int(at * Float(Self.beat) + late * Self.rate) % n
        if k < 0 { k += n }
        for s in sound {
            left[k] += s * l
            right[k] += s * r
            k += 1
            if k == n { k = 0 }
        }
    }
}

/// The notes, and the instruments that play them. The mode is an old one: D, E flat, F sharp, G, A, B flat, C.
private enum Score {
    private static func hz(_ midi: Float) -> Float { 440 * powf(2, (midi - 69) / 12) }

    /// Eight bars that everybody shares: root, third and fifth of each.
    private static let chords: [(Float, Float, Float)] = [(38, 42, 45), (38, 42, 45), (43, 46, 50), (38, 42, 45), (36, 39, 43), (38, 42, 45), (39, 43, 46), (38, 42, 45)]

    // MARK: Harp

    /// A plucked string: a burst of noise that runs round and round, and loses its edge on the way.
    private static func pluck(_ f: Float, _ seconds: Float, soft: Float, rings long: Float, _ dice: inout Dice) -> [Float] {
        let period = Tape.rate / f, damping: Float = 0.42, whole = Int(period - damping - 0.1), part = period - damping - Float(whole), c = (1 - part) / (1 + part)
        var line = [Float](repeating: 0, count: whole), low: Float = 0, mean: Float = 0
        for i in 0..<whole {
            low += (dice.unit() * 2 - 1 - low) * (1 - soft)
            line[i] = low
            mean += low / Float(whole)
        }
        let raw = line, finger = max(1, Int(Float(whole) * 0.23))
        for i in 0..<whole { line[i] = raw[i] - mean - 0.75 * (raw[(i + whole - finger) % whole] - mean) }
        let loudest = max(line.map(abs).max() ?? 1, 0.001), keep = powf(10, -3 * period / (Tape.rate * long)), n = Int(seconds * Tape.rate), tail = Int(0.08 * Tape.rate)
        var out = [Float](repeating: 0, count: n), before: Float = 0, heldIn: Float = 0, held: Float = 0, k = 0
        for i in 0..<n {
            let x = line[k], mellow = x + (before - x) * damping
            before = x
            held = c * mellow + heldIn - c * held
            heldIn = mellow
            line[k] = held * keep
            k += 1
            if k == whole { k = 0 }
            out[i] = x / loudest * min(1, Float(n - i) / Float(tail)) * min(1, Float(i) / 40)
        }
        return out
    }

    static func harp() -> Tape {
        var t = Tape(bars: 16), dice = Dice(seed: 77)
        // steps of the chord for every half beat, from the lowest string up; -1 is a rest
        let patterns = [[0, 2, 3, 4, 5, 4, 3, 2], [0, 2, 4, 3, 5, -1, 4, -1], [0, -1, 2, 3, 4, -1, 5, 6], [0, 2, 3, 5, 4, -1, -1, -1], [0, 1, 2, 4, 3, 5, 4, 6], [0, -1, 2, -1, 3, 4, 5, -1]]
        let order = [1, 0, 2, 3, 1, 4, 2, 3, 5, 0, 4, 3, 1, 2, 4, 3]
        for bar in 0..<16 {
            let (a, b, c) = chords[bar % 8], strings = [a, c, a + 12, b + 12, c + 12, a + 24, b + 24, c + 24]
            for (i, s) in patterns[order[bar]].enumerated() where s >= 0 {
                let f = hz(strings[s]), strong: Float = i == 0 ? 1 : i == 4 ? 0.8 : 0.62
                t.add(pluck(f, s < 2 ? 4.2 : 3.2, soft: 0.52, rings: s < 2 ? 7 : 5, &dice), at: Float(bar * 4) + Float(i) / 2, late: dice.range(0, 0.018), side: -0.25 + Float(s) * 0.09,
                    0.30 * strong * dice.range(0.82, 1.08))
            }
            if bar % 8 == 7 {  // a hand drawn across the strings leads back to the beginning
                for (i, m) in [Float(62), 63, 66, 67, 69, 70, 72, 74].enumerated() {
                    t.add(pluck(hz(m), 2.4, soft: 0.45, rings: 4, &dice), at: Float(bar * 4) + 2.6, late: Float(i) * 0.075, side: -0.1 + Float(i) * 0.08, 0.10 + 0.012 * Float(i))
                }
            }
        }
        return t
    }

    // MARK: Flute

    /// Notes as (pitch, beats); 0 is a breath. Eight bars each, over the chords above.
    private static let first: [(Float, Float)] = [
        (0, 2), (62, 1), (66, 1), (69, 3), (67, 0.5), (69, 0.5), (70, 2), (69, 1), (67, 1), (66, 3), (0, 1), (67, 2), (63, 1), (60, 1), (62, 1), (63, 0.5), (62, 0.5), (69, 2),
        (70, 1.5), (69, 0.5), (67, 1), (63, 1), (62, 3), (0, 1),
    ]
    private static let second: [(Float, Float)] = [
        (0, 3), (69, 0.5), (72, 0.5), (74, 3), (72, 0.5), (70, 0.5), (74, 1), (70, 1), (67, 1), (69, 0.5), (70, 0.5), (69, 3), (0, 1), (72, 1.5), (70, 0.5), (67, 1), (75, 1),
        (74, 2), (72, 0.5), (69, 1.5), (70, 1), (67, 1), (63, 0.5), (66, 0.5), (67, 1), (66, 1), (62, 2), (0, 1),
    ]

    /// Breath across the end of a reed: a few overtones, air around the note, and a tremble that comes late.
    private static func breathe(_ notes: [(Float, Float)], into t: inout Tape, from start: Float, _ dice: inout Dice) {
        var beat = start, phase: Float = 0, pitch: Float = 0, loud: Float = 0, low: Float = 0, band: Float = 0
        var at = Int(start * Float(Tape.beat))
        for (i, note) in notes.enumerated() {
            let n = Int(note.1 * Float(Tape.beat)), isBreath = note.0 == 0, last = i + 1 == notes.count || notes[i + 1].0 == 0, target = isBreath ? pitch : note.0
            if pitch == 0 || loud < 0.02 { pitch = target - 0.6 }
            var out = [Float](repeating: 0, count: n)
            let swell = dice.range(0.85, 1.05)
            for k in 0..<n {
                let s = Float(k) / Tape.rate, left = Float(n - k) / Tape.rate
                pitch += (target - pitch) * 0.00045
                let wants: Float = isBreath || (last && left < 0.30) ? 0 : swell * (0.80 + 0.20 * min(1, s / 0.9))
                loud += (wants - loud) * (wants > loud ? 0.00022 : 0.00012)
                if loud < 0.0004, isBreath { continue }
                let tremble = min(1, max(0, s - 0.35) / 0.8), f = hz(pitch + 0.17 * tremble * sinf(2 * .pi * 4.9 * s))
                phase += f / Tape.rate
                phase -= phase.rounded(.down)
                let p = phase * 2 * .pi, tone = sinf(p) + (0.24 + 0.16 * loud) * sinf(2 * p + 0.4) + 0.15 * loud * sinf(3 * p + 1.1) + 0.05 * sinf(4 * p)
                let kf = 2 * sinf(.pi * min(f * 1.02, 7000) / Tape.rate), air = dice.unit() * 2 - 1
                low += kf * band
                let high = air - low - band * 0.12
                band += kf * high
                out[k] = loud * (tone * (0.9 + 0.1 * sinf(2 * .pi * 4.9 * s + 1) * tremble) + band * 0.10 + air * 0.012)
            }
            t.add(out, at: 0, late: Float(at) / Tape.rate, side: 0.22, 0.105)
            at += n
            beat += note.1
        }
    }
    static func flute() -> Tape {
        var t = Tape(bars: 24), dice = Dice(seed: 31)
        breathe(first, into: &t, from: 0, &dice)
        breathe(second, into: &t, from: 64, &dice)  // the harp has the eight bars between to itself
        return t
    }

    // MARK: Hand drums

    private static func deep(_ dice: inout Dice, low: Float = 64) -> [Float] {
        var phase: Float = 0
        return (0..<Int(0.62 * Tape.rate)).map { i in
            let s = Float(i) / Tape.rate, f = low * (1 + 0.85 * expf(-s * 34))
            phase += f / Tape.rate
            return sinf(2 * .pi * phase) * expf(-s * 7.5) * min(1, s / 0.002) + (dice.unit() * 2 - 1) * 0.10 * expf(-s * 90)
        }
    }
    /// Fingers on the rim.
    private static func sharp(_ dice: inout Dice) -> [Float] {
        var low: Float = 0, band: Float = 0
        let k = 2 * sinf(.pi * dice.range(2100, 2700) / Tape.rate), skin = dice.range(300, 345)
        return (0..<Int(0.20 * Tape.rate)).map { i in
            let s = Float(i) / Tape.rate, noise = dice.unit() * 2 - 1
            low += k * band
            band += k * (noise - low - band * 0.55)
            return (band * 0.55 * expf(-s * 42) + sinf(2 * .pi * skin * s) * 0.42 * expf(-s * 34)) * min(1, s / 0.0008)
        }
    }
    /// The little bells of a tambourine.
    private static func bells(_ dice: inout Dice) -> [Float] {
        let tones = (0..<5).map { _ in dice.range(5200, 9800) }
        return (0..<Int(0.16 * Tape.rate)).map { i in
            let s = Float(i) / Tape.rate
            return tones.reduce(Float(0)) { $0 + sinf(2 * .pi * $1 * s) } * 0.2 * expf(-s * 30) * min(1, s / 0.001)
        }
    }

    static func drums() -> Tape {
        var t = Tape(bars: 8), dice = Dice(seed: 12)
        let bar = "D.t.D.t.", full = "Dt.tD.t.", turn = "Dt.tD.tt", open = "D...D..."
        for (b, p) in [open, bar, full, bar, full, bar, full, turn].enumerated() {
            for (i, c) in p.enumerated() {
                let at = Float(b * 4) + Float(i) / 2, late = dice.range(0, 0.012)
                switch c {
                case "D": t.add(deep(&dice), at: at, late: late, side: -0.06, i == 0 ? 0.30 : 0.23)
                case "t": t.add(sharp(&dice), at: at, late: late, side: 0.16, dice.range(0.075, 0.115))
                default: if dice.unit() < 0.45 { t.add(sharp(&dice), at: at, late: late, side: 0.10, 0.028) }
                }
                if b > 0, i % 2 == 1 { t.add(bells(&dice), at: at, late: late, side: 0.42, dice.range(0.010, 0.020)) }
            }
        }
        return t
    }
    /// The heart beats faster.
    static func urgent() -> Tape {
        var t = Tape(bars: 4), dice = Dice(seed: 5)
        for i in 0..<64 {
            let at = Float(i) / 4
            if i % 4 == 0 { t.add(deep(&dice, low: 58), at: at, side: -0.1, 0.40) }
            if i % 4 == 3 { t.add(deep(&dice, low: 70), at: at, side: 0.1, 0.24) }
            if i % 2 == 0 { t.add(sharp(&dice), at: at, side: 0.2, i % 8 == 4 ? 0.13 : 0.06) }
        }
        return t
    }

    // MARK: Drone

    static func drone() -> Tape {
        var t = Tape(bars: 5)
        let n = t.count, long = Float(n) / Tape.rate
        // every pitch and every swell comes round exactly at the end of the loop
        for (f, gain, side, turns) in [(Float(36.71), Float(0.30), Float(0), Float(1)), (73.42, 0.34, -0.3, 2), (73.55, 0.26, 0.3, 3), (110, 0.16, -0.15, 1), (146.83, 0.09, 0.25, 2), (220, 0.028, -0.4, 3)] {
            let rounds = Double((f * long).rounded()), l = cosf((side + 1) * .pi / 4), r = sinf((side + 1) * .pi / 4)
            for i in 0..<n {
                let p = Float((Double(i) * rounds / Double(n)).truncatingRemainder(dividingBy: 1)) * 2 * .pi, swell = 0.72 + 0.28 * sinf(2 * .pi * turns * Float(i) / Float(n) + side * 5)
                let s = (sinf(p) + 0.30 * sinf(2 * p) + 0.12 * sinf(3 * p)) * swell * gain * 0.34
                t.left[i] += s * l
                t.right[i] += s * r
            }
        }
        return t
    }
}
