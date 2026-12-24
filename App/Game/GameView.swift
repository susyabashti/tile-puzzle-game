import AppKit
import Metal
import QuartzCore

/// The window onto the game: it hands every refresh of the display to the renderer, and every touch to the interface or the board.
final class GameView: NSView, CAMetalDisplayLinkDelegate {
    private let metal = CAMetalLayer()
    private let renderer: Renderer
    private let game: Game
    private let director: Director
    private var link: CAMetalDisplayLink?
    private var lastShown: CFTimeInterval = 0
    private var camera = Game.camera(aspect: 1.5)
    private let meter: FrameMeter?

    init(frame: NSRect, options: LaunchOptions) throws {
        guard let device = MTLCreateSystemDefaultDevice() else { throw CocoaError(.featureUnsupported) }
        renderer = try Renderer(device: device, output: .rgba16Float)
        game = Game(number: options.number ?? 0, fractures: renderer.fractures)
        meter = options.measure.map { FrameMeter(seconds: $0) }
        if meter != nil { renderer.clock = PassClock(device, frames: Renderer.framesInFlight) }
        director = Director(game: game, canvas: renderer.canvas, sound: Sound(), device: device, options: options, keeps: options.measure == nil)
        super.init(frame: frame)
        wantsLayer = true
        layerContentsRedrawPolicy = .never
        metal.device = device
        metal.pixelFormat = .rgba16Float
        metal.colorspace = CGColorSpace(name: CGColorSpace.extendedLinearSRGB)
        metal.framebufferOnly = true
        metal.maximumDrawableCount = 3
        director.onSettings = { [weak self] in self?.apply($0) }
        director.onQuit = { NSApp.terminate(nil) }
        apply(director.settings)
    }
    @available(*, unavailable) required init?(coder: NSCoder) { fatalError() }

    override func makeBackingLayer() -> CALayer { metal }
    override var acceptsFirstResponder: Bool { true }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    func start() {
        fit()
        game.fit(aspect: Float(bounds.width / max(bounds.height, 1)))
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

    // MARK: What the player has chosen

    private var isFast = true
    private func apply(_ s: Settings) {
        isFast = s.isFast
        metal.wantsExtendedDynamicRangeContent = s.hasHDR
        renderer.governor.most = s.isFinest ? 1 : 0.75
        let top: Float = s.isFast ? 120 : 60
        link?.preferredFrameRateRange = CAFrameRateRange(minimum: min(60, top), maximum: top, preferred: top)
        if let w = window, meter == nil, w.styleMask.contains(.fullScreen) != s.isFullScreen { w.toggleFullScreen(nil) }
    }
    /// The window was made to fill the screen, or stopped doing so, by some other way than the settings.
    func fillsScreen(_ on: Bool) { director.settings.isFullScreen = on }
    func pause() { director.pause() }
    var startsFullScreen: Bool { director.settings.isFullScreen }

    // MARK: Size

    private func fit() {
        let scale = window?.backingScaleFactor ?? 2
        metal.contentsScale = scale
        metal.drawableSize = CGSize(width: (bounds.width * scale).rounded(), height: (bounds.height * scale).rounded())
        let points = min(bounds.width / CGFloat(Canvas.size.x), bounds.height / CGFloat(Canvas.size.y))
        director.top = points > 0 ? Float(safeAreaInsets.top / points) * 0.8 : 0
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
        let began = CACurrentMediaTime(), t = update.drawable.texture, screen = window?.screen
        renderer.governor.add(refresh: dt, wanted: 1 / Double(isFast ? max(screen?.maximumFramesPerSecond ?? 120, 60) : 60), gpu: renderer.lastGPUTime())
        renderer.fit(t.width, t.height)
        renderer.headroom = metal.wantsExtendedDynamicRangeContent ? Float(min(max(screen?.maximumExtendedDynamicRangeColorComponentValue ?? 1, 1), 2.5)) : 1
        let scene = director.frame(Float(dt), width: t.width, height: t.height)
        camera = scene.camera
        renderer.draw(scene, to: update.drawable)
        tellWhatIsThere()
        if let meter, meter.add(refresh: dt, cpu: CACurrentMediaTime() - began, gpu: renderer.lastGPUTime()) {
            finishMeasuring()
        }
    }

    // MARK: Hands

    /// The same place for the interface (0...1 from the top left) and for the world (-1...1, up is up).
    private func place(_ e: NSEvent) -> (flat: SIMD2<Float>, world: SIMD2<Float>) {
        let p = convert(e.locationInWindow, from: nil), x = Float(p.x / bounds.width), y = Float(p.y / bounds.height)
        return (SIMD2(x, 1 - y), SIMD2(x * 2 - 1, y * 2 - 1))
    }
    private var canvas: Canvas { renderer.canvas }

    override func mouseDown(with e: NSEvent) {
        let p = place(e)
        canvas.point(at: p.flat)
        canvas.press()
        if director.isPlaying, !canvas.covers(p.flat) { game.press(p.world, camera) }
    }
    override func mouseDragged(with e: NSEvent) {
        let p = place(e)
        canvas.point(at: p.flat)
        game.move(p.world, camera)
    }
    override func mouseUp(with e: NSEvent) {
        canvas.letGo()
        game.release()
    }
    override func mouseMoved(with e: NSEvent) {
        let p = place(e)
        canvas.point(at: p.flat)
        game.point(at: p.world, camera)
    }
    override func mouseExited(with e: NSEvent) {
        canvas.point(at: nil)
        game.point(at: nil, camera)
    }

    override func keyDown(with e: NSEvent) {
        guard e.modifierFlags.intersection([.command, .control, .option]).isEmpty else { return super.keyDown(with: e) }
        switch e.keyCode {
        case 48: canvas.key(.tab(back: e.modifierFlags.contains(.shift)))
        case 36, 76: canvas.key(.enter)
        case 49: canvas.key(.space)
        case 53: canvas.key(.escape)
        case 123: canvas.key(.left)
        case 124: canvas.key(.right)
        case 125: canvas.key(.down)
        case 126: canvas.key(.up)
        default:
            switch e.charactersIgnoringModifiers {
            case "h" where director.isPlaying: game.board.showHint()
            case "p" where director.isPlaying: canvas.key(.escape)
            case "m": director.settings.isMuted.toggle()
            default: super.keyDown(with: e)
            }
        }
    }

    // MARK: For VoiceOver and other helpers

    private final class Handle: NSAccessibilityElement {
        var act: (() -> Void)?
        var turn: ((Float) -> Void)?
        override func accessibilityPerformPress() -> Bool {
            guard let act else { return false }
            act()
            return true
        }
        override func accessibilityPerformIncrement() -> Bool {
            turn?(0.05)
            return turn != nil
        }
        override func accessibilityPerformDecrement() -> Bool {
            turn?(-0.05)
            return turn != nil
        }
    }
    private var told: [String] = []
    private func tellWhatIsThere() {
        let now = canvas.items.map(\.id)
        guard now != told else { return }
        told = now
        NSAccessibility.post(element: self, notification: .layoutChanged)
    }
    override func isAccessibilityElement() -> Bool { false }
    override func accessibilityRole() -> NSAccessibility.Role? { .group }
    override func accessibilityChildren() -> [Any]? {
        let k = bounds.width / CGFloat(max(canvas.window.w, 1)), w = canvas.window
        return canvas.items.map { i in
            let h = Handle()
            let r = NSRect(x: CGFloat(i.box.x - w.x) * k, y: bounds.height - CGFloat(i.box.y + i.box.h - w.y) * k, width: CGFloat(i.box.w) * k, height: CGFloat(i.box.h) * k)
            h.setAccessibilityParent(self)
            h.setAccessibilityLabel(i.label)
            h.setAccessibilityEnabled(i.isEnabled)
            h.setAccessibilityFrameInParentSpace(r)
            switch i.role {
            case .button: h.setAccessibilityRole(.button)
            case .toggle(let on):
                h.setAccessibilityRole(.checkBox)
                h.setAccessibilityValue(on ? 1 : 0)
            case .slider(let v):
                h.setAccessibilityRole(.slider)
                h.setAccessibilityValue(Int((v * 100).rounded()))
                h.turn = { [weak self] in self?.canvas.nudge(i.id, by: $0) }
            }
            h.act = { [weak self] in self?.canvas.fire(i.id) }
            return h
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
