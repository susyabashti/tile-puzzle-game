import Foundation
import Metal
import QuartzCore

/// What a Mac window and the screen of a phone or tablet have in common: it hands every refresh of the display to the renderer,
/// and every touch to the interface or the board.
final class Stage: NSObject, CAMetalDisplayLinkDelegate {
    /// How the display is doing just now, as the view on it knows.
    struct Display {
        var fastest = 120
        /// How many times brighter than white it can shine.
        var headroom: Float = 1
    }

    let game: Game
    let director: Director
    let meter: FrameMeter?
    private let diary: Diary?
    var display: () -> Display = { Display() }
    /// Called after every frame.
    var onFrame: (() -> Void)?
    var canvas: Canvas { renderer.canvas }

    private let metal: CAMetalLayer
    private let renderer: Renderer
    private var link: CAMetalDisplayLink?
    private var lastShown: CFTimeInterval = 0
    private var camera = Game.camera(aspect: 1.5)
    private var isFast = true
    /// How long nothing has happened, and how many pictures a second are enough because of it.
    private var rested = 0.0, resting: Int?
    private var isInLevel = false {
        didSet { if isInLevel != oldValue { setPace() } }  // it changes in the dark, where nobody sees that it holds up a picture
    }
    /// Whether every second picture is left out while the player thinks, how long that has been so, and whether the last one was left out.
    private let savesPictures: Bool
    private var thought = 0.0, isLeftOut = false

    init(on layer: CAMetalLayer, options: LaunchOptions) throws {
        guard let device = MTLCreateSystemDefaultDevice() else { throw CocoaError(.featureUnsupported) }
        metal = layer
        Canvas.startsUpright = layer.bounds.width < layer.bounds.height
        renderer = try Renderer(device: device, output: .rgba16Float)
        game = Game(number: options.number ?? 0, fractures: renderer.fractures)
        meter = options.measure.map { FrameMeter(seconds: $0, goal: 1 / Double(Quality.levelFrames)) }
        diary = Diary(options)
        savesPictures = options.isCalm ?? Quality.savesPictures
        if meter != nil { renderer.clock = PassClock(device, frames: Renderer.framesInFlight) }
        director = Director(game: game, canvas: renderer.canvas, sound: Sound(), device: device, options: options, keeps: options.measure == nil)
        super.init()
        metal.device = device
        metal.pixelFormat = .rgba16Float
        metal.colorspace = CGColorSpace(name: CGColorSpace.extendedLinearSRGB)
        metal.framebufferOnly = true
        metal.maximumDrawableCount = 3
    }

    /// Call when the layer has its size.
    func start() {
        let s = metal.drawableSize
        game.fit(aspect: Float(s.width / max(s.height, 1)))
        director.begin()
        let l = CAMetalDisplayLink(metalLayer: metal)
        l.delegate = self
        l.preferredFrameLatency = 2
        l.add(to: .main, forMode: .common)
        link = l
        apply(director.settings)
        if let meter {  // a covered window gets no refreshes, so do not wait for them for ever
            DispatchQueue.main.asyncAfter(deadline: .now() + meter.seconds + 12) { [weak self] in self?.finishMeasuring() }
        }
    }
    private func finishMeasuring() {
        print("\(Int(metal.drawableSize.width)) x \(Int(metal.drawableSize.height)), headroom \(renderer.headroom)")
        print("drawn at", renderer.governor.history.map { String(format: "%.0f%% after %.1f s", $0.scale * 100, $0.at) }.joined(separator: ", "))
        meter?.report()
        renderer.clock?.report()
        fflush(stdout)
        exit(0)
    }

    /// Nothing is drawn while nobody can see it.
    var isAsleep = false {
        didSet {
            link?.isPaused = isAsleep
            lastShown = 0
        }
    }

    func apply(_ s: Settings) {
        isFast = s.isFast
        metal.wantsExtendedDynamicRangeContent = s.hasHDR
        if Quality.isLight {  // without light beyond white, half the memory does for every pixel of the screen, and half the traffic
            metal.pixelFormat = s.hasHDR ? .rgba16Float : .bgra8Unorm_srgb
            metal.colorspace = CGColorSpace(name: s.hasHDR ? CGColorSpace.extendedLinearSRGB : CGColorSpace.sRGB)
        }
        renderer.governor.most = s.isFinest ? 1 : 0.75
        setPace()
    }
    /// How many pictures a second are aimed for.
    private var fastest: Int { !isFast ? 60 : isInLevel ? Quality.levelFrames : Quality.mostFrames }
    private func setPace() {
        let top = Float(resting ?? fastest)
        link?.preferredFrameRateRange = CAFrameRateRange(minimum: min(60, top), maximum: top, preferred: top)
    }
    /// While nothing moves behind a menu but the crew and the clouds, a phone or tablet shows fewer pictures and stays cooler. The first touch ends that.
    /// Fast displays can show 40 a second evenly, all others only 30. Never during a level: the change itself holds up one picture for 40 ms.
    private func rest(_ dt: Double, on display: Display) {
        guard Quality.isHeld else { return }
        rested = director.isCalmMenu ? rested + dt : 0
        pace(rested > 1.5 ? (display.fastest > 100 ? 40 : 30) : nil)
    }
    /// While the player thinks, only the crew and the clouds move. Then a phone or tablet draws every second picture, which halves the work of both of its
    /// chips. The display keeps its pace, so nothing is held up when that begins or ends, and the first touch ends it at once.
    /// On an iPad Pro that saves a fifth of the battery used in a level; one picture may come late after some pauses, by one step of calm.
    private func isSpared() -> Bool {
        guard savesPictures, thought > 0.1, !isLeftOut else {
            isLeftOut = false
            return false
        }
        isLeftOut = true
        return true
    }
    private func pace(_ few: Int?) {
        guard few != resting else { return }
        resting = few
        setPace()
    }

    /// The size of the view in points, how many pixels there are to a point, and how much of each edge belongs to the system.
    func fit(_ size: CGSize, scale: CGFloat, edges: Edges) {
        metal.contentsScale = scale
        metal.drawableSize = CGSize(width: (size.width * scale).rounded(), height: (size.height * scale).rounded())
        let design = Canvas.design(for: SIMD2(Float(size.width), Float(size.height)))
        let points = min(Float(size.width) / design.x, Float(size.height) / design.y)
        director.edges = points > 0 ? Edges(top: edges.top / points, left: edges.left / points, bottom: edges.bottom / points, right: edges.right / points) : Edges()
        canvas.leastTouch = canvas.isTouched && points > 0 ? 44 / points : 0
    }

    func metalDisplayLink(_ link: CAMetalDisplayLink, needsUpdate update: CAMetalDisplayLink.Update) {
        let wasThinking = isLeftOut
        if isSpared() { return }
        let shown = update.targetPresentationTimestamp, dt = lastShown > 0 ? shown - lastShown : 1 / 120
        lastShown = shown
        let began = CACurrentMediaTime(), t = update.drawable.texture, display = display()
        rest(dt, on: display)
        isInLevel = director.screen == .play
        renderer.governor.enter(level: isInLevel)
        thought = director.isPlaying && game.isAtRest ? thought + dt : 0
        if wasThinking {
            renderer.governor.rest()
        } else if renderer.drewWorld, resting == nil {  // the pace at rest says nothing about what the GPU can manage
            let isSlow = ProcessInfo.processInfo.isLowPowerModeEnabled  // then the system itself holds the display back
            renderer.governor.add(refresh: dt, wanted: 1 / Double(max(min(display.fastest, fastest, isSlow ? 60 : fastest), 20)), gpu: renderer.lastGPUTime())
        }
        renderer.fit(t.width, t.height)
        renderer.headroom = metal.wantsExtendedDynamicRangeContent ? min(max(display.headroom, 1), 2.5) : 1
        let scene = director.frame(Float(dt), width: t.width, height: t.height)
        camera = scene.camera
        renderer.draw(scene, to: update.drawable)
        onFrame?()
        let work = CACurrentMediaTime() - began - renderer.waited
        diary?.add(refresh: dt, cpu: work, gpu: renderer.lastGPUTime(), size: renderer.governor.scale) { director.whereabouts }
        if let meter, meter.add(refresh: dt, cpu: work, gpu: renderer.lastGPUTime(), isDouble: wasThinking) { finishMeasuring() }
    }

    // MARK: Hands. Places are 0...1 from the top left.

    /// The same place in the world: -1...1, up is up.
    private func world(_ p: SIMD2<Float>) -> SIMD2<Float> { SIMD2(p.x * 2 - 1, 1 - p.y * 2) }

    func press(_ p: SIMD2<Float>) {
        rested = 0
        thought = 0
        pace(nil)
        canvas.point(at: p)
        canvas.press()
        if director.isPlaying, !canvas.covers(p) { game.press(world(p), camera) }
    }
    func drag(_ p: SIMD2<Float>) {
        canvas.point(at: p)
        game.move(world(p), camera)
    }
    func release() {
        canvas.letGo()
        game.release()
    }
    /// The system took the finger away, so nothing was meant by it.
    func forget() {
        canvas.point(at: nil)
        canvas.letGo()
        game.forget()
    }
    func point(at p: SIMD2<Float>?) {
        canvas.point(at: p)
        game.point(at: p.map(world), camera)
    }
}

/// How much of each edge belongs to the system: window buttons, a camera, the bar one swipes to go home.
struct Edges: Equatable {
    var top: Float = 0
    var left: Float = 0
    var bottom: Float = 0
    var right: Float = 0
}

/// Counts how long frames take, and says so at the end.
final class FrameMeter {
    let seconds: Double
    private var refresh: [Double] = [], cpu: [Double] = [], gpu: [Double] = []
    private var skipped = 0, late = 0, doubles = 0
    private let goal: Double
    private let heat = Heat.now

    /// `goal`: how long a frame should take.
    init(seconds: Double, goal: Double) { (self.seconds, self.goal) = (seconds, goal) }

    /// Returns true when the time is up. `isDouble`: the picture before this one was left out on purpose.
    func add(refresh r: Double, cpu c: Double, gpu g: Double, isDouble: Bool) -> Bool {
        skipped += 1
        if skipped < 60 { return false }  // the first frames are busy with starting up
        refresh.append(r)
        cpu.append(c)
        gpu.append(g)
        if r > goal * (isDouble ? 2.2 : 1.2) { late += 1 }
        if isDouble { doubles += 1 }
        return refresh.reduce(0, +) >= seconds
    }
    func report() {
        guard !refresh.isEmpty else { return print("no frames were shown") }
        func line(_ name: String, _ v: [Double]) {
            let s = v.sorted(), at: (Double) -> Double = { s[min(s.count - 1, Int(Double(s.count) * $0))] * 1000 }
            print(String(format: "%@  median %.2f ms, 95%% %.2f, 99%% %.2f, worst %.2f", name, at(0.5), at(0.95), at(0.99), at(1)))
        }
        print(String(format: "%d frames in %.1f s, %.1f per second", refresh.count, refresh.reduce(0, +), Double(refresh.count) / refresh.reduce(0, +)))
        line("refresh", refresh)
        line("cpu    ", cpu)
        line("gpu    ", gpu)
        print("late frames: \(late)" + (doubles > 0 ? ", and \(doubles) left out on purpose" : ""))
        print("heat: \(heat) at first, \(Heat.now) at the end")
    }
}

/// How the device itself judges its temperature. A hot chip is slowed down, so figures from one say little.
enum Heat {
    /// 0 cool, 1 a little warm, 2 hot, 3 too hot.
    static var level: Int {
        switch ProcessInfo.processInfo.thermalState {
        case .nominal: 0
        case .fair: 1
        case .serious: 2
        default: 3
        }
    }
    static var now: String {
        switch ProcessInfo.processInfo.thermalState {
        case .nominal: "none"
        case .fair: "a little"
        case .serious: "much"
        default: "too much"
        }
    }
}
