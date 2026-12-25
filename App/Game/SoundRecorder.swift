import AVFoundation
import GameCore
import Metal

/// Writes what one would hear to files, without a loudspeaker and without a picture, and says how loud it is.
struct SoundRecorder {
    let options: LaunchOptions
    init(_ options: LaunchOptions) { self.options = options }

    func run() {
        sayWhatIsMissing()
        do {
            if let folder = options.soundsFolder { try list(in: folder) }
            if let file = options.recording { try play(to: file) }
        } catch { print("could not record:", error) }
        fflush(stdout)
    }

    /// Whatever the app was built without is not heard, and nothing else happens.
    private func sayWhatIsMissing() {
        let takes = Sound.Name.allCases.map { Sound.entry($0).file }, loops = Sound.Loop.allCases.map(\.file)
        var lost = takes.filter { SoundFiles.url($0, "flac") == nil || SoundFiles.url($0, "json") == nil }
        lost += loops.filter { SoundFiles.url($0, "m4a") == nil || SoundFiles.url($0, "json") == nil }
        for piece in Music.relatives.keys.sorted() { lost += [piece + "_bed", piece + "_beat"].filter { SoundFiles.url($0, "m4a") == nil } }
        if SoundFiles.url("music", "json") == nil { lost.append("music.json") }
        if !lost.isEmpty { print("missing: " + lost.joined(separator: ", ")) }
    }

    /// A sound file being written: every frame of the game is followed by the 800 frames of sound that belong to it.
    private final class Tape {
        static let pace: Float = 1 / 60
        private let sound: Sound
        private let file: AVAudioFile
        private let buffer: AVAudioPCMBuffer
        private(set) var meter = LoudnessMeter()

        init(_ sound: Sound, _ url: URL) throws {
            let settings: [String: Any] = [
                AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: MixingDesk.rate, AVNumberOfChannelsKey: 2, AVLinearPCMBitDepthKey: 24, AVLinearPCMIsFloatKey: false,
            ]
            file = try AVAudioFile(forWriting: url, settings: settings)
            guard let stereo = AVAudioFormat(standardFormatWithSampleRate: MixingDesk.rate, channels: 2), let b = AVAudioPCMBuffer(pcmFormat: stereo, frameCapacity: 800) else {
                throw CocoaError(.fileWriteUnknown)
            }
            buffer = b
            self.sound = sound
        }
        func turn() throws {
            sound.update(Self.pace)
            try sound.render(800, into: buffer)
            guard buffer.frameLength > 0 else { return }
            meter.add(buffer)
            try file.write(from: buffer)
        }
        func turn(for seconds: Double) throws { for _ in 0..<Int((seconds * 60).rounded(.up)) { try turn() } }
    }

    /// A level that plays itself.
    private func play(to url: URL) throws {
        guard let device = MTLCreateSystemDefaultDevice(), let renderer = try? Renderer(device: device, output: .bgra8Unorm_srgb) else { return print("no renderer") }
        let sound = Sound(isOffline: true)
        guard sound.isRunning else { return print("no sound engine") }
        sound.musicVolume = options.hasMusic ? 0.7 : 0
        sound.onPlay = { print($0) }
        let game = Game(number: options.number ?? 0, fractures: renderer.fractures, seed: 7)
        game.sound = sound
        game.runsItself = false
        game.autoplay = true
        game.heldHour = options.hour
        game.fit(aspect: Float(options.width) / Float(options.height))
        let tape = try Tape(sound, url)
        sound.play(.levelStart)
        for _ in 0..<Int(options.recordedSeconds * 60) {
            game.update(Tape.pace)
            sound.surroundings = game.surroundings
            try tape.turn()
        }
        print(String(format: "level %d of %@, %.0f s: ", game.number + 1, game.wonder.place, options.recordedSeconds) + tape.meter.words)
    }

    /// Every sound alone, all of its takes one after the other, and eight seconds of every loop.
    private func list(in folder: URL) throws {
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let sound = Sound(isOffline: true)
        guard sound.isRunning else { return print("no sound engine") }
        sound.isExact = true
        for name in Sound.Name.allCases {
            let e = Sound.entry(name), lengths = sound.lengths(of: name)
            guard let longest = lengths.map({ $0.seconds }).max() else {
                print(e.file.padding(toLength: 14, withPad: " ", startingAt: 0) + "missing")
                continue
            }
            let tape = try Tape(sound, folder.appendingPathComponent(e.file + ".wav"))
            for take in lengths {
                sound.play(name, step: take.step, isNear: true)
                try tape.turn(for: longest + 0.6)
            }
            print(e.file.padding(toLength: 14, withPad: " ", startingAt: 0) + String(format: "%2d takes, meant to be %.0f LUFS: ", lengths.count, e.level) + tape.meter.words)
        }
        for loop in Sound.Loop.allCases {
            let tape = try Tape(sound, folder.appendingPathComponent(loop.file + ".wav"))
            sound.only = loop
            try tape.turn(for: 8)
            sound.only = nil
            try tape.turn(for: 3.5)
            print(loop.file.padding(toLength: 14, withPad: " ", startingAt: 0) + "loop: " + tape.meter.words)
        }
    }
}

/// How loud something is, measured the way the catalogue does it (ITU-R BS.1770): the loudest 0.4 seconds, and the whole without its pauses.
struct LoudnessMeter {
    private struct Filter {
        let b: (Double, Double, Double)
        let a: (Double, Double)
        var one = 0.0
        var two = 0.0
        mutating func pass(_ x: Double) -> Double {
            let y = b.0 * x + one
            one = b.1 * x - a.0 * y + two
            two = b.2 * x - a.1 * y
            return y
        }
    }
    private static let head = Filter(b: (1.53512485958697, -2.69169618940638, 1.19839281085285), a: (-1.69065929318241, 0.73248077421585))
    private static let low = Filter(b: (1, -2, 1), a: (-1.99004745483398, 0.99007225036621))

    private var heads = [LoudnessMeter.head, LoudnessMeter.head]
    private var lows = [LoudnessMeter.low, LoudnessMeter.low]
    /// The power of every hundredth of a second.
    private var powers: [Double] = []
    private var power = 0.0
    private var count = 0
    private(set) var peak: Float = 0

    init() {}

    mutating func add(_ buffer: AVAudioPCMBuffer) {
        guard let sides = buffer.floatChannelData else { return }
        let channels = min(Int(buffer.format.channelCount), 2)
        for i in 0..<Int(buffer.frameLength) {
            for c in 0..<channels {
                let x = sides[c][i]
                peak = max(peak, abs(x))
                let y = lows[c].pass(heads[c].pass(Double(x)))
                power += y * y
            }
            count += 1
            if count == 480 {
                powers.append(power / 480)
                (power, count) = (0, 0)
            }
        }
    }
    private static func loudness(_ power: Double) -> Double { -0.691 + 10 * log10(max(power, 1e-12)) }

    /// The mean power of every 0.4 seconds, a hundredth of a second apart.
    private var moments: [Double] {
        let all = powers + [Double](repeating: 0, count: max(0, 40 - powers.count))
        var sum = all[0..<40].reduce(0, +), out = [sum / 40]
        for i in 40..<max(all.count, 40) {
            sum += all[i] - all[i - 40]
            out.append(max(sum, 0) / 40)
        }
        return out
    }
    var loudest: Double { Self.loudness(moments.max() ?? 0) }
    var whole: Double {
        let heard = moments.filter { Self.loudness($0) > -70 }
        guard !heard.isEmpty else { return -99 }
        let mean = heard.reduce(0, +) / Double(heard.count), gated = heard.filter { $0 > mean / 10 }
        return Self.loudness(gated.reduce(0, +) / Double(gated.count))
    }
    var words: String { String(format: "peak %.1f dBFS, loudest 0.4 s %.1f LUFS, whole %.1f LUFS", 20 * log10(max(peak, 1e-6)), loudest, whole) }
}
