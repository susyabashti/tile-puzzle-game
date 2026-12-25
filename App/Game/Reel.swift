import AVFoundation
import Synchronization

/// One piece of music, read a few seconds ahead from its two files: the bed, and the beat that comes and goes. Both lie side by side on
/// one tape, so they can never drift apart. One thread fills it and another empties it; neither ever waits for the other.
final class Reel: @unchecked Sendable {
    /// Frames on the tape, more than five seconds, and how many are read at once. Both are powers of two.
    private static let length = 262_144, part = 16_384
    private static let scale: Float = 1 / 32_768
    private enum Stage { static let empty = 0, threading = 1, running = 2, stopping = 3 }

    /// Four samples for each frame: the bed left and right, the beat left and right.
    private let tape: UnsafeMutablePointer<Int16>
    private let stage = Atomic<Int>(0), filled = Atomic<Int>(0), used = Atomic<Int>(0)
    private let isAtEnd = Atomic<Bool>(false)
    private var files: [AVAudioFile] = []

    init() {
        tape = UnsafeMutablePointer<Int16>.allocate(capacity: Self.length * 4)
        tape.initialize(repeating: 0, count: Self.length * 4)
    }
    deinit { tape.deallocate() }

    // MARK: On the main thread

    /// Nothing is on it, or it has run to its end.
    var isEmpty: Bool { stage.load(ordering: .acquiring) == Stage.empty }
    /// Keeps it for the piece that `thread` is going to put on.
    func reserve() { stage.store(Stage.threading, ordering: .releasing) }
    func stop() { if stage.load(ordering: .acquiring) == Stage.running { stage.store(Stage.stopping, ordering: .releasing) } }

    // MARK: Where files are read

    /// Puts a piece on. Without its files the reel is empty again at once.
    func thread(_ piece: String) {
        files = []
        for name in [piece + "_bed", piece + "_beat"] {
            guard let u = SoundFiles.url(name, "m4a"), let f = try? AVAudioFile(forReading: u, commonFormat: .pcmFormatInt16, interleaved: true) else { continue }
            files.append(f)
        }
        guard !files.isEmpty else {
            stage.store(Stage.empty, ordering: .releasing)
            return
        }
        filled.store(0, ordering: .relaxed)
        used.store(0, ordering: .relaxed)
        isAtEnd.store(false, ordering: .relaxed)
        fill()
        stage.store(Stage.running, ordering: .releasing)
    }
    /// Reads on, as far as there is room.
    func refill() { if stage.load(ordering: .acquiring) == Stage.running { fill() } }

    private func fill() {
        while !isAtEnd.load(ordering: .relaxed) {
            let n = filled.load(ordering: .relaxed)
            guard Self.length - (n - used.load(ordering: .acquiring)) >= Self.part else { return }
            let at = tape + (n & (Self.length - 1)) * 4
            at.update(repeating: 0, count: Self.part * 4)
            var most = 0
            for (i, f) in files.enumerated() { most = max(most, copy(f, to: at + i * 2)) }
            filled.store(n + most, ordering: .releasing)
            if most < Self.part { isAtEnd.store(true, ordering: .releasing) }
        }
    }
    /// The next part of one file, or as much as is left of it.
    private func copy(_ f: AVAudioFile, to at: UnsafeMutablePointer<Int16>) -> Int {
        let channels = Int(f.processingFormat.channelCount), second = channels > 1 ? 1 : 0
        guard let part = AVAudioPCMBuffer(pcmFormat: f.processingFormat, frameCapacity: AVAudioFrameCount(Self.part)) else { return 0 }
        var n = 0
        while n < Self.part, f.framePosition < f.length {
            do { try f.read(into: part, frameCount: AVAudioFrameCount(Self.part - n)) } catch { break }
            let read = Int(part.frameLength)
            guard read > 0, let from = part.int16ChannelData?[0] else { break }
            for i in 0..<read {
                at[(n + i) * 4] = from[i * channels]
                at[(n + i) * 4 + 1] = from[i * channels + second]
            }
            n += read
        }
        return n
    }

    // MARK: On the audio thread

    /// Adds the next `n` frames.
    func pour(_ n: Int, _ left: UnsafeMutablePointer<Float>, _ right: UnsafeMutablePointer<Float>, bed: (from: Float, step: Float), beat: (from: Float, step: Float)) {
        let now = stage.load(ordering: .acquiring)
        if now == Stage.stopping { stage.store(Stage.empty, ordering: .releasing) }
        guard now == Stage.running else { return }
        // in this order: once the end has been seen, everything before it has been filled
        let isOver = isAtEnd.load(ordering: .acquiring)
        let first = used.load(ordering: .relaxed), m = min(n, filled.load(ordering: .acquiring) - first)
        var a = bed.from, b = beat.from
        for i in 0..<m {
            a += bed.step
            b += beat.step
            let s = tape + ((first + i) & (Self.length - 1)) * 4
            left[i] += (Float(s[0]) * a + Float(s[2]) * b) * Self.scale
            right[i] += (Float(s[1]) * a + Float(s[3]) * b) * Self.scale
        }
        used.store(first + m, ordering: .releasing)
        if m < n, isOver { stage.store(Stage.empty, ordering: .releasing) }
    }
}
