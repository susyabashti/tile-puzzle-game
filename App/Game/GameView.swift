import AppKit
import Metal
import QuartzCore

/// The window onto the game: it hands every refresh of the display to the renderer and every touch to the board.
final class GameView: NSView, CAMetalDisplayLinkDelegate {
    private let metal = CAMetalLayer()
    private let renderer: Renderer
    private let game: Game
    private var link: CAMetalDisplayLink?
    private var lastShown: CFTimeInterval = 0
    private var camera = Game.camera(aspect: 1.5)
    private var isPaused = false
    private let meter: FrameMeter?

    init(frame: NSRect, options: LaunchOptions) throws {
        guard let device = MTLCreateSystemDefaultDevice() else { throw CocoaError(.featureUnsupported) }
        renderer = try Renderer(device: device, output: .rgba16Float)
        game = Game(layer: options.layer, fractures: renderer.fractures)
        game.heldHour = options.hour
        game.autoplay = options.plays
        game.sound = Sound()
        meter = options.measure.map { FrameMeter(seconds: $0) }
        if meter != nil { renderer.clock = PassClock(device, frames: Renderer.framesInFlight) }
        super.init(frame: frame)
        wantsLayer = true
        layerContentsRedrawPolicy = .never
        metal.device = device
        metal.pixelFormat = .rgba16Float
        metal.colorspace = CGColorSpace(name: CGColorSpace.extendedLinearSRGB)
        metal.wantsExtendedDynamicRangeContent = true
        metal.framebufferOnly = true
        metal.maximumDrawableCount = 3
    }
    @available(*, unavailable) required init?(coder: NSCoder) { fatalError() }

    override func makeBackingLayer() -> CALayer { metal }
    override var acceptsFirstResponder: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    func start() {
        fit()
        let l = CAMetalDisplayLink(metalLayer: metal)
        l.delegate = self
        l.preferredFrameLatency = 2
        l.preferredFrameRateRange = CAFrameRateRange(minimum: 60, maximum: 120, preferred: 120)
        l.add(to: .main, forMode: .common)
        link = l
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

    // MARK: Size

    private func fit() {
        let scale = window?.backingScaleFactor ?? 2
        metal.contentsScale = scale
        metal.drawableSize = CGSize(width: (bounds.width * scale).rounded(), height: (bounds.height * scale).rounded())
    }
    override func setFrameSize(_ s: NSSize) {
        super.setFrameSize(s)
        fit()
    }
    override func viewDidChangeBackingProperties() {
        super.viewDidChangeBackingProperties()
        fit()
    }
    override func updateTrackingAreas() {
        super.updateTrackingAreas()
        trackingAreas.forEach(removeTrackingArea)
        addTrackingArea(NSTrackingArea(rect: bounds, options: [.mouseMoved, .mouseEnteredAndExited, .activeInKeyWindow, .inVisibleRect], owner: self))
    }

    // MARK: Every refresh

    func metalDisplayLink(_ link: CAMetalDisplayLink, needsUpdate update: CAMetalDisplayLink.Update) {
        let shown = update.targetPresentationTimestamp, dt = lastShown > 0 ? shown - lastShown : 1 / 120
        lastShown = shown
        let began = CACurrentMediaTime()
        if !isPaused { game.update(Float(dt)) }
        let t = update.drawable.texture
        renderer.governor.add(refresh: dt, wanted: 1 / Double(max(window?.screen?.maximumFramesPerSecond ?? 120, 60)), gpu: renderer.lastGPUTime())
        renderer.fit(t.width, t.height)
        renderer.headroom = Float(min(max(window?.screen?.maximumExtendedDynamicRangeColorComponentValue ?? 1, 1), 2.5))
        let scene = game.scene(aspect: Float(t.width) / Float(t.height))
        camera = scene.camera
        renderer.draw(scene, to: update.drawable)
        if let meter, meter.add(refresh: dt, cpu: CACurrentMediaTime() - began, gpu: renderer.lastGPUTime()) {
            finishMeasuring()
        }
    }

    // MARK: Hands

    private func place(_ e: NSEvent) -> SIMD2<Float> {
        let p = convert(e.locationInWindow, from: nil)
        return SIMD2(Float(p.x / bounds.width) * 2 - 1, Float(p.y / bounds.height) * 2 - 1)
    }
    override func mouseDown(with e: NSEvent) { game.press(place(e), camera) }
    override func mouseDragged(with e: NSEvent) { game.move(place(e), camera) }
    override func mouseUp(with e: NSEvent) { game.release() }
    override func mouseMoved(with e: NSEvent) { game.point(at: place(e), camera) }
    override func mouseExited(with e: NSEvent) { game.point(at: nil, camera) }

    override func keyDown(with e: NSEvent) {
        switch e.charactersIgnoringModifiers {
        case "h": game.board.showHint()
        case "r": game.begin(game.layer)
        case "n": game.begin((game.layer + 1) % 7)
        case "p", " ": isPaused.toggle()
        case "[": game.heldHour = max(0, (game.heldHour ?? game.hour) - 0.02)
        case "]": game.heldHour = min(1, (game.heldHour ?? game.hour) + 0.02)
        case "0": game.heldHour = nil
        default: super.keyDown(with: e)
        }
    }
}

/// Counts how long frames take, and says so at the end.
final class FrameMeter {
    let seconds: Double
    private var refresh: [Double] = [], cpu: [Double] = [], gpu: [Double] = []
    private var skipped = 0

    init(seconds: Double) { self.seconds = seconds }

    /// Returns true when the time is up.
    func add(refresh r: Double, cpu c: Double, gpu g: Double) -> Bool {
        skipped += 1
        if skipped < 60 { return false }  // the first frames are busy with starting up
        refresh.append(r)
        cpu.append(c)
        gpu.append(g)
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
        print("late frames:", refresh.filter { $0 > 1 / 100 }.count)
    }
}
