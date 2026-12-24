import Foundation
import Metal

/// Times every pass on the GPU, for measuring runs only.
final class PassClock {
    private static let room = 32
    private let buffers: [MTLCounterSampleBuffer]
    private var names: [[String]]
    private var totals: [String: (seconds: Double, count: Int)] = [:]
    private var order: [String] = []
    private var frame = 0
    private let lock = NSLock()

    init?(_ device: MTLDevice, frames: Int) {
        guard device.supportsCounterSampling(.atStageBoundary),
              let set = device.counterSets?.first(where: { $0.name == MTLCommonCounterSet.timestamp.rawValue }) else { return nil }
        let d = MTLCounterSampleBufferDescriptor()
        d.counterSet = set
        d.storageMode = .shared
        d.sampleCount = Self.room * 2
        let made = (0..<frames).compactMap { _ in try? device.makeCounterSampleBuffer(descriptor: d) }
        guard made.count == frames else { return nil }
        buffers = made
        names = Array(repeating: [], count: frames)
    }

    func begin(_ frame: Int) {
        self.frame = frame
        names[frame] = []
    }
    private func next(_ name: String) -> Int? {
        guard names[frame].count < Self.room else { return nil }
        names[frame].append(name)
        return names[frame].count * 2 - 2
    }
    func time(_ d: MTLRenderPassDescriptor, _ name: String) {
        guard let i = next(name), let a = d.sampleBufferAttachments[0] else { return }
        a.sampleBuffer = buffers[frame]
        a.startOfVertexSampleIndex = i
        a.endOfVertexSampleIndex = MTLCounterDontSample
        a.startOfFragmentSampleIndex = MTLCounterDontSample
        a.endOfFragmentSampleIndex = i + 1
    }
    func time(_ d: MTLComputePassDescriptor, _ name: String) {
        guard let i = next(name), let a = d.sampleBufferAttachments[0] else { return }
        a.sampleBuffer = buffers[frame]
        a.startOfEncoderSampleIndex = i
        a.endOfEncoderSampleIndex = i + 1
    }

    /// Call when the GPU is done with a frame.
    func collect(_ frame: Int) {
        let list = names[frame]
        guard !list.isEmpty, let data = try? buffers[frame].resolveCounterRange(0..<list.count * 2) else { return }
        let stamps = data.withUnsafeBytes { Array($0.bindMemory(to: MTLCounterResultTimestamp.self)) }
        lock.lock()
        defer { lock.unlock() }
        for (i, name) in list.enumerated() {
            let a = stamps[i * 2].timestamp, b = stamps[i * 2 + 1].timestamp
            guard a != MTLCounterErrorValue, b != MTLCounterErrorValue, b > a else { continue }
            if totals[name] == nil { order.append(name) }
            totals[name, default: (0, 0)].seconds += Double(b - a) * 1e-9
            totals[name]!.count += 1
        }
    }
    func report() {
        lock.lock()
        defer { lock.unlock() }
        for n in order { print(String(format: "  %@ %.2f ms", n.padding(toLength: 12, withPad: " ", startingAt: 0), totals[n]!.seconds / Double(totals[n]!.count) * 1000)) }
    }
}
