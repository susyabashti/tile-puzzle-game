import Foundation

/// Keeps the picture at the pace of the display. When frames come late because the GPU has too much to do, it draws them
/// as much smaller as it takes; when there is room again it goes back, step by step.
struct Governor {
    private static let steps = Quality.sizes

    /// How large the picture may get at best. Less saves battery.
    var most: Float = 1
    var scale: Float { Self.steps[step] * most }
    /// Every size so far and when it was chosen.
    private(set) var history: [(scale: Float, at: Double)]

    private var step: Int
    private var clock = 0.0
    private var settling = Quality.isHeld ? 0.5 : 1.5
    private var frames = 0, late = 0, busy = 0.0, passed = 0.0
    private var calm = 0.0
    private var grewAt = -100.0
    /// How long all must go well before the next try at a bigger picture. A try that fails makes the next wait longer.
    private var wait = 4.0

    init() {
        step = max(Quality.firstSize, Self.largest)
        history = [(Self.steps[step], 0)]
    }
    /// Menus show other things than a level does, so each has a size of its own, and a level begins with the one that the last level kept up.
    private var isLevel = false, other = Quality.firstSize
    mutating func enter(level: Bool) {
        guard Quality.isHeld, level != isLevel else { return }
        isLevel = level
        let last = step
        change(to: max(other, Self.largest))
        settling = 0.1
        other = last
        (frames, late, busy, passed) = (0, 0, 0, 0)
    }
    /// Pictures were left out on purpose. Then the chip slows down as well, and takes a moment to come back, which says nothing about the size.
    mutating func rest() {
        settling = max(settling, 0.8)
        (frames, late, busy, passed) = (0, 0, 0, 0)
    }
    /// The largest size that the device can keep up without getting hotter.
    private static var largest: Int { Quality.isHeld ? Quality.sizesByHeat[Heat.level] : 0 }

    mutating func add(refresh: Double, wanted: Double, gpu: Double) {
        clock += refresh
        if settling > 0 { settling -= refresh; return }
        frames += 1
        // a single frame that something else held up says nothing about the size
        busy += min(gpu, wanted * 3)
        passed += min(refresh, wanted * 3)
        if refresh > wanted * 1.4 { late += 1 }
        // a phone that begins too large is seen to stutter, so there a few frames in a row are enough
        guard frames >= 60 || (passed > 0.7 && late >= 8) || (Quality.isHeld && late >= 6 && late * 4 >= frames * 3) else { return }
        let largest = Self.largest
        // frames that wait for each other seem to take longer than they do, but never longer than from one to the next
        let mean = min(busy, passed) / Double(frames)
        if late >= 4, mean > wanted * 0.6, step + 1 < Self.steps.count {
            if clock - grewAt < 12 { wait = min(wait * 2.5, 120) }
            let fits = Self.steps[step] * Float((wanted * 0.9 / mean).squareRoot())
            change(to: max(step + 1, Self.steps.firstIndex { $0 <= fits } ?? Self.steps.count - 1))
        } else if step < largest {
            change(to: largest)
        } else if late <= 1 {
            calm += passed
            if step > largest, calm > wait {
                let more = Double(Self.steps[step - 1] / Self.steps[step])
                if mean * more * more < wanted * (Quality.isHeld ? 0.8 : 0.9) {  // what runs without a break also gets hot
                    grewAt = clock
                    change(to: step - 1)
                }
            }
        } else {
            calm = 0
        }
        (frames, late, busy, passed) = (0, 0, 0, 0)
    }
    private mutating func change(to new: Int) {
        step = new
        calm = 0
        settling = 0.4
        history.append((scale, clock))
    }
}
