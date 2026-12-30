import AVFoundation

/// Reads the sounds that come with the app. A file that is missing is simply not there: nobody hears it, and nothing breaks.
enum SoundFiles {
    /// One take, or one round of a loop, kept in memory as whole numbers. It is never given back: a sound stays for as long as the game runs.
    struct Take {
        let samples: UnsafePointer<Int16>
        /// How many frames it is long. A frame has one sample for each channel, one behind the other.
        let count: Int
        let channels: Int
        let rate: Double

        /// Brings it back at once if the system had to put it aside, so that the audio thread never waits for the disk.
        func fetch() {
            let page = Int(getpagesize()), first = Int(bitPattern: samples), start = first / page * page, length = first - start + count * channels * 2
            guard let p = UnsafeMutableRawPointer(bitPattern: start), mlock(p, length) == 0 else { return }
            munlock(p, length)
        }
    }

    /// The sheet that lies beside each sound.
    private struct Sheet: Decodable {
        let takes: [[Int]]?
        let steps: [Int]?
        let loop: [Int]?
    }
    /// Silence before and after everything, for those who read a little past the ends.
    private static let margin = 4

    static func url(_ name: String, _ kind: String) -> URL? {
        if let u = Bundle.main.url(forResource: name, withExtension: kind) { return u }
        for folder in ["Sounds", "Music"] {
            if let u = Bundle.main.url(forResource: name, withExtension: kind, subdirectory: folder) { return u }
        }
        return nil
    }

    /// All takes of a sound. The burst of a match has some for every step of a chain; all others have one step.
    static func takes(_ name: String) -> [[Take]] {
        guard let found = sheet(name), let places = found.takes, let whole = read(name, "flac") else { return [] }
        let all = places.compactMap { cut(whole, $0) }
        guard let steps = found.steps, !steps.contains(where: { $0 < 1 }), steps.reduce(0, +) == all.count else { return all.isEmpty ? [] : [all] }
        var from = 0
        return steps.map { n -> [Take] in
            defer { from += n }
            return Array(all[from..<from + n])
        }
    }
    static func loop(_ name: String) -> Take? {
        guard let place = sheet(name)?.loop, let whole = read(name, "m4a", isAlwaysHeard: true) else { return nil }
        return cut(whole, place)
    }

    private static func sheet(_ name: String) -> Sheet? {
        guard let u = url(name, "json"), let data = try? Data(contentsOf: u) else { return nil }
        return try? JSONDecoder().decode(Sheet.self, from: data)
    }
    /// `place` says where it begins and how long it is.
    private static func cut(_ whole: Take, _ place: [Int]) -> Take? {
        guard place.count == 2, place[0] >= 0, place[1] > 0, place[0] + place[1] <= whole.count else { return nil }
        return Take(samples: whole.samples + place[0] * whole.channels, count: place[1], channels: whole.channels, rate: whole.rate)
    }
    private static func read(_ name: String, _ kind: String, isAlwaysHeard: Bool = false) -> Take? {
        guard let u = url(name, kind), let file = try? AVAudioFile(forReading: u, commonFormat: .pcmFormatInt16, interleaved: true) else { return nil }
        let format = file.processingFormat, channels = Int(format.channelCount), length = Int(file.length)
        guard length > 0, let part = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 65_536) else { return nil }
        let size = (length + 2 * margin) * channels
        /// Hands over the samples, stretch by stretch, and gives back how many frames there were.
        func unpack(_ put: (_ from: UnsafePointer<Int16>, _ at: Int, _ count: Int) -> Bool) -> Int {
            var at = 0
            file.framePosition = 0
            while at < length {
                do { try file.read(into: part) } catch { break }
                let n = min(Int(part.frameLength), length - at)
                guard n > 0, let from = part.int16ChannelData?[0], put(from, (margin + at) * channels, n * channels) else { break }
                at += n
            }
            return at
        }
        var room = isAlwaysHeard ? nil : aside(size) { put in unpack(put) == length }, count = length
        if room == nil {
            let list = UnsafeMutablePointer<Int16>.allocate(capacity: size)
            list.initialize(repeating: 0, count: size)
            count = unpack { from, at, n in
                (list + at).update(from: from, count: n)
                return true
            }
            room = UnsafePointer(list)
        }
        guard count > 0, let room else { return nil }
        return Take(samples: room + margin * channels, count: count, channels: channels, rate: format.sampleRate)
    }

    /// Unpacked, all hits take about 100 MB, and most of them are not heard for minutes. So they lie in files without a name, which are gone
    /// as soon as the game is, and are only mapped: the system keeps them in memory while there is room, and may drop what nobody
    /// has listened to for a while. Nothing if there is no room on the disk either.
    private static func aside(_ size: Int, _ fill: ((_ from: UnsafePointer<Int16>, _ at: Int, _ count: Int) -> Bool) -> Bool) -> UnsafePointer<Int16>? {
        var name = Array(FileManager.default.temporaryDirectory.appendingPathComponent("sound.XXXXXX").path.utf8CString)
        let f = mkstemp(&name)
        guard f >= 0 else { return nil }
        unlink(name)
        defer { close(f) }
        guard fill({ from, at, n in pwrite(f, from, n * 2, off_t(at * 2)) == n * 2 }), ftruncate(f, off_t(size * 2)) == 0,
            let p = mmap(nil, size * 2, PROT_READ, MAP_SHARED, f, 0), p != MAP_FAILED
        else { return nil }
        return UnsafePointer(p.bindMemory(to: Int16.self, capacity: size))
    }
}
