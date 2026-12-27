import Foundation
import Metal

/// Times every pass on the GPU, for measuring runs only.
final class PassClock {
    private static let room = 32, stamps = 4
    private let buffers: [MTLCounterSampleBuffer]
    private var names: [[(name: String, hasShapes: Bool)]]
    private var totals: [String: (shapes: Double, pixels: Double, count: Int)] = [:]
    /// What happened in each frame, and in the one that comes next.
    private var notes: [[String]], ahead: [String] = []
    private var collected = 0, began: Double?
    /// The frames that took the GPU longest.
    private var worst: [(took: Double, text: String)] = []
    private var order: [String] = []
    private var frame = 0
    private let lock = NSLock()

    init?(_ device: MTLDevice, frames: Int) {
        guard device.supportsCounterSampling(.atStageBoundary),
              let set = device.counterSets?.first(where: { $0.name == MTLCommonCounterSet.timestamp.rawValue }) else { return nil }
        let d = MTLCounterSampleBufferDescriptor()
        d.counterSet = set
        d.storageMode = .shared
        d.sampleCount = Self.room * Self.stamps
        let made = (0..<frames).compactMap { _ in try? device.makeCounterSampleBuffer(descriptor: d) }
        guard made.count == frames else { return nil }
        buffers = made
        names = Array(repeating: [], count: frames)
        notes = Array(repeating: [], count: frames)
    }

    func begin(_ frame: Int) {
        lock.lock()
        defer { lock.unlock() }
        self.frame = frame
        names[frame] = []
        (notes[frame], ahead) = (ahead, [])
    }
    /// Remembers something about this frame, or about the next, in case it is one of the slowest.
    func note(_ text: String, ahead isAhead: Bool = false) {
        lock.lock()
        defer { lock.unlock() }
        if isAhead { ahead.append(text) } else { notes[frame].append(text) }
    }
    private func next(_ name: String, hasShapes: Bool) -> Int? {
        lock.lock()
        defer { lock.unlock() }
        guard names[frame].count < Self.room else { return nil }
        names[frame].append((name, hasShapes))
        return (names[frame].count - 1) * Self.stamps
    }
    func time(_ d: MTLRenderPassDescriptor, _ name: String) {
        guard let i = next(name, hasShapes: true), let a = d.sampleBufferAttachments[0] else { return }
        a.sampleBuffer = buffers[frame]
        a.startOfVertexSampleIndex = i
        a.endOfVertexSampleIndex = i + 1
        a.startOfFragmentSampleIndex = i + 2
        a.endOfFragmentSampleIndex = i + 3
    }
    func time(_ d: MTLComputePassDescriptor, _ name: String) {
        guard let i = next(name, hasShapes: false), let a = d.sampleBufferAttachments[0] else { return }
        a.sampleBuffer = buffers[frame]
        a.startOfEncoderSampleIndex = i + 2
        a.endOfEncoderSampleIndex = i + 3
    }

    /// Call when the GPU is done with a frame. `from` and `to` are when it began and ended, in seconds.
    func collect(_ frame: Int, from: Double = 0, to: Double = 0) {
        lock.lock()
        let list = names[frame], news = notes[frame]
        lock.unlock()
        guard !list.isEmpty, let data = try? buffers[frame].resolveCounterRange(0..<list.count * Self.stamps) else { return }
        let at = data.withUnsafeBytes { Array($0.bindMemory(to: MTLCounterResultTimestamp.self)) }.map { $0.timestamp }
        func span(_ i: Int) -> Double {
            let a = at[i], b = at[i + 1]
            return a == MTLCounterErrorValue || b == MTLCounterErrorValue || b <= a ? 0 : Double(b - a) * 1e-9
        }
        lock.lock()
        defer { lock.unlock() }
        for (i, (name, hasShapes)) in list.enumerated() {
            if totals[name] == nil { order.append(name) }
            totals[name, default: (0, 0, 0)].shapes += hasShapes ? span(i * Self.stamps) : 0  // or what an earlier frame left there
            totals[name]!.pixels += span(i * Self.stamps + 2)
            totals[name]!.count += 1
        }
        collected += 1
        if began == nil { began = from }
        guard to > from, worst.count < 5 || to - from > worst.last!.took else { return }
        let passes = list.enumerated().compactMap { i, pass -> String? in
            let shapes = pass.hasShapes ? span(i * Self.stamps) * 1000 : 0, pixels = span(i * Self.stamps + 2) * 1000
            return shapes + pixels < 2 ? nil : String(format: "%@ %.1f/%.1f", pass.name, shapes, pixels)
        }
        worst.append((to - from, String(format: "%.1f ms after %.2f s: ", (to - from) * 1000, from - began!) + (news + passes).joined(separator: ", ")))
        worst.sort { $0.took > $1.took }
        if worst.count > 5 { worst.removeLast() }
    }
    func report() {
        lock.lock()
        defer { lock.unlock() }
        for n in order {  // not every pass is there in every frame
            let t = totals[n]!, k = 1000 / Double(max(collected, 1))
            print(String(format: "  %@ shapes %5.2f ms, pixels %5.2f ms a frame, in %3.0f%% of them", n.padding(toLength: 12, withPad: " ", startingAt: 0), t.shapes * k, t.pixels * k, 100 * min(Double(t.count) * k / 1000, 1)))
        }
        if !worst.isEmpty { print("slowest frames of the GPU, passes as shapes/pixels:") }
        for w in worst { print("  " + w.text) }
    }
    func reset() {
        lock.lock()
        defer { lock.unlock() }
        totals = [:]
        order = []
        (worst, collected, began) = ([], 0, nil)
    }
}
