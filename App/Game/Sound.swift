import AVFoundation

/// Stone, chime and crumble sounds, all made here from tones and filtered noise.
final class Sound {
    enum Name: Hashable {
        case press, swap, refuse, land, drop, crumble, tink, blast, thud, win
        case match(Int)
    }

    private let engine = AVAudioEngine()
    private let room = AVAudioUnitReverb()
    private let bus = AVAudioMixerNode()
    private var voices: [AVAudioPlayerNode] = []
    private var next = 0
    private var bank: [Name: [AVAudioPCMBuffer]] = [:]
    private var lastPlayed: [Name: CFTimeInterval] = [:]
    private let format = AVAudioFormat(standardFormatWithSampleRate: 48_000, channels: 1)!

    init?() {
        engine.attach(bus)
        engine.attach(room)
        room.loadFactoryPreset(.mediumHall)
        room.wetDryMix = 16
        engine.connect(bus, to: room, format: format)
        engine.connect(room, to: engine.mainMixerNode, format: nil)
        for _ in 0..<28 {
            let v = AVAudioPlayerNode()
            engine.attach(v)
            engine.connect(v, to: bus, format: format)
            voices.append(v)
        }
        bus.outputVolume = 0.42
        build()
        do { try engine.start() } catch { return nil }
        voices.forEach { $0.play() }
    }

    var isMuted = false { didSet { settle() } }
    /// 0...1, as the player set them.
    var effects: Float = 0.85 { didSet { settle() } }
    var music: Float = 0.7 { didSet { settle() } }
    /// The world is only seen from far away, behind a menu, and not heard.
    var isAway = false
    private func settle() { bus.outputVolume = isMuted ? 0 : 0.42 / 0.85 * effects }

    /// `isNear` is for sounds of the interface, which are heard whatever the world is doing.
    func play(_ name: Name, volume: Float = 1, isNear: Bool = false) {
        let key: Name
        if case .match(let n) = name { key = .match(min(max(n, 0), 10)) } else { key = name }
        guard volume > 0.03, isNear || !isAway, engine.isRunning, let takes = bank[key], let take = takes.randomElement() else { return }
        let now = CACurrentMediaTime()
        if let last = lastPlayed[key], now - last < 0.028 { return }  // a whole row landing is one sound, not eight
        lastPlayed[key] = now
        let v = voices[next]
        next = (next + 1) % voices.count
        v.volume = volume
        v.scheduleBuffer(take, at: nil, options: .interrupts)
    }

    // MARK: Making the sounds

    private struct Sketch {
        static let rate: Float = 48_000
        var samples: [Float]
        init(_ seconds: Float) { samples = [Float](repeating: 0, count: Int(seconds * Self.rate)) }

        enum Wave { case sine, triangle }
        mutating func tone(_ f: Float, at t: Float, _ a: Float, _ d: Float, _ wave: Wave = .sine, to end: Float? = nil) {
            var phase: Float = 0
            let start = Int(t * Self.rate), n = min(samples.count - start, Int((d + 0.05) * Self.rate))
            guard n > 0 else { return }
            for i in 0..<n {
                let s = Float(i) / Self.rate, u = min(1, s / 0.3)
                let hz = end.map { f * powf($0 / f, u) } ?? f
                phase += hz / Self.rate
                phase -= phase.rounded(.down)
                let w = wave == .sine ? sinf(phase * 2 * .pi) : 1 - 4 * abs(phase - 0.5)
                samples[start + i] += w * min(1, s / 0.004) * a * powf(0.0001 / a, max(0, s - 0.004) / d)
            }
        }
        mutating func hiss(at t: Float, _ f: Float, _ q: Float, _ a: Float, _ d: Float, to end: Float? = nil) {
            var low: Float = 0, band: Float = 0
            let start = Int(t * Self.rate), n = min(samples.count - start, Int(d * Self.rate))
            guard n > 0 else { return }
            for i in 0..<n {
                let s = Float(i) / Self.rate, hz = end.map { f * powf($0 / f, s / d) } ?? f
                let k = 2 * sinf(.pi * min(hz, 7600) / Self.rate), noise = Float.random(in: -1...1)
                low += k * band
                let high = noise - low - band / q
                band += k * high
                samples[start + i] += band / q * a * powf(0.0001 / a, s / d) * min(1, s / 0.001)
            }
        }
    }

    private func add(_ name: Name, _ seconds: Float, takes: Int = 1, _ draw: (inout Sketch) -> Void) {
        for _ in 0..<takes {
            var s = Sketch(seconds)
            draw(&s)
            let b = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(s.samples.count))!
            b.frameLength = b.frameCapacity
            s.samples.withUnsafeBufferPointer { b.floatChannelData![0].update(from: $0.baseAddress!, count: $0.count) }
            bank[name, default: []].append(b)
        }
    }
    private func any(_ a: Float, _ b: Float) -> Float { .random(in: a...b) }

    private func build() {
        let scale: [Float] = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24]
        func pitch(_ n: Int) -> Float { 523.25 * powf(2, scale[n] / 12) }
        add(.press, 0.12, takes: 3) { s in
            s.hiss(at: 0, 2300 * self.any(0.95, 1.05), 3, 0.34, 0.035)
            s.tone(360, at: 0, 0.10, 0.05, .triangle)
            s.tone(1180, at: 0.004, 0.03, 0.06)
        }
        add(.swap, 0.2, takes: 3) { s in
            s.hiss(at: 0, 2600 * self.any(0.94, 1.06), 3, 0.5, 0.05)
            s.tone(420, at: 0, 0.12, 0.05, .triangle)
            s.hiss(at: 0.09, 1900, 3, 0.35, 0.05)
        }
        add(.refuse, 0.3) { s in
            s.hiss(at: 0, 700, 2, 0.5, 0.08)
            s.tone(150, at: 0, 0.25, 0.12)
            s.tone(120, at: 0.1, 0.2, 0.12)
        }
        for n in 0..<11 {
            add(.match(n), 1.1) { s in
                let f = pitch(n)
                for (i, m) in [Float(1), 2, 3.01, 5.4].enumerated() { s.tone(f * m, at: Float(i) * 0.012, [0.2, 0.09, 0.05, 0.025][i], [0.9, 0.6, 0.35, 0.2][i]) }
                s.tone(f * 1.5, at: 0.07, 0.09, 0.7)
            }
        }
        add(.crumble, 0.45, takes: 5) { s in
            for i in 0..<6 { s.hiss(at: Float(i) * 0.035 + self.any(0, 0.02), self.any(900, 2500), 1.5, 0.28, 0.12, to: 300) }
            for _ in 0..<5 { s.tone(self.any(1700, 3200), at: self.any(0.05, 0.3), 0.02, 0.05, .triangle) }
        }
        add(.land, 0.08, takes: 6) { s in s.hiss(at: 0, self.any(1500, 2200), 4, 0.16, 0.035) }
        add(.drop, 0.2, takes: 6) { s in
            s.hiss(at: 0, self.any(420, 580), 1.4, 0.34, 0.10, to: 170)
            s.tone(self.any(120, 150), at: 0, 0.22, 0.10)
        }
        add(.tink, 0.14, takes: 6) { s in
            let v = self.any(0.02, 0.045)
            s.tone(self.any(2350, 2850), at: 0, v, 0.07, .triangle)
            s.tone(self.any(3900, 4500), at: 0, v * 0.5, 0.04)
            s.hiss(at: 0, 3400, 4, v * 1.6, 0.025)
        }
        add(.blast, 1.4) { s in
            s.hiss(at: 0, 300, 0.8, 0.7, 0.5, to: 4000)
            s.tone(70, at: 0, 0.4, 0.4)
            s.tone(pitch(3), at: 0.05, 0.15, 1.2)
        }
        add(.thud, 0.6, takes: 2) { s in
            s.tone(95, at: 0, 0.9, 0.45, to: 38)
            s.hiss(at: 0, 260, 0.8, 0.9, 0.25, to: 90)
        }
        add(.win, 2.3) { s in for (i, n) in [0, 2, 4, 5, 7].enumerated() { s.tone(pitch(n), at: Float(i) * 0.11, 0.18, 1.6) } }
    }
}
