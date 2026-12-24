import Foundation

/// Keeps the picture at the pace of the display. When frames come late because the GPU has too much to do, it draws them
/// a little smaller; when there is room again it goes back.
struct Governor {
    private static let steps: [Float] = [1, 0.92, 0.84, 0.76, 0.68]

    /// Always draws at full size, whatever it costs.
    var isFixed = false { didSet { if isFixed { step = 0 } } }
    /// How large the picture may get at best. Less saves battery.
    var most: Float = 1
    var scale: Float { Self.steps[step] * most }
    /// Every size so far and when it was chosen.
    private(set) var history: [(scale: Float, at: Double)] = [(1, 0)]

    private var step = 0
    private var clock = 0.0
    private var settling = 1.5
    private var frames = 0, late = 0, busy = 0.0
    private var calm = 0.0
    private var grewAt = -100.0
    /// How long all must go well before the next try at a bigger picture. A try that fails makes the next wait longer.
    private var wait = 4.0

    mutating func add(refresh: Double, wanted: Double, gpu: Double) {
        clock += refresh
        if isFixed { return }
        if settling > 0 { settling -= refresh; return }
        frames += 1
        busy += gpu
        if refresh > wanted * 1.4 { late += 1 }
        guard frames >= 60 else { return }
        let mean = busy / Double(frames)
        if late >= 4, mean > wanted * 0.6, step + 1 < Self.steps.count {
            if clock - grewAt < 12 { wait = min(wait * 2.5, 120) }
            change(to: step + 1)
        } else if late <= 1 {
            calm += Double(frames) * wanted
            if step > 0, calm > wait {
                let more = Double(Self.steps[step - 1] / Self.steps[step])
                if mean * more * more < wanted * 0.9 {
                    grewAt = clock
                    change(to: step - 1)
                }
            }
        } else {
            calm = 0
        }
        (frames, late, busy) = (0, 0, 0)
    }
    private mutating func change(to new: Int) {
        step = new
        calm = 0
        settling = 0.4
        history.append((scale, clock))
    }
}
