#if os(macOS)
import AppKit
import QuartzCore

/// The game in a window of the Mac.
final class GameView: NSView {
    private let metal = CAMetalLayer()
    private let stage: Stage
    private var director: Director { stage.director }
    private var canvas: Canvas { stage.canvas }

    init(frame: NSRect, options: LaunchOptions) throws {
        stage = try Stage(on: metal, options: options)
        super.init(frame: frame)
        wantsLayer = true
        layerContentsRedrawPolicy = .never
        stage.display = { [weak self] in
            let s = self?.window?.screen
            return Stage.Display(fastest: s?.maximumFramesPerSecond ?? 120, headroom: Float(s?.maximumExtendedDynamicRangeColorComponentValue ?? 1))
        }
        stage.onFrame = { [weak self] in self?.tellWhatIsThere() }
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
        stage.start()
    }

    // MARK: What the player has chosen

    private func apply(_ s: Settings) {
        stage.apply(s)
        if let w = window, stage.meter == nil, w.styleMask.contains(.fullScreen) != s.isFullScreen { w.toggleFullScreen(nil) }
    }
    /// The window was made to fill the screen, or stopped doing so, by some other way than the settings.
    func fillsScreen(_ on: Bool) { director.settings.isFullScreen = on }
    func pause() { director.pause() }
    var startsFullScreen: Bool { director.settings.isFullScreen }

    // MARK: Size

    private func fit() { stage.fit(bounds.size, scale: window?.backingScaleFactor ?? 2, edges: Edges(top: Float(safeAreaInsets.top) * 0.8)) }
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

    // MARK: Hands

    /// 0...1 from the top left.
    private func place(_ e: NSEvent) -> SIMD2<Float> {
        let p = convert(e.locationInWindow, from: nil)
        return SIMD2(Float(p.x / bounds.width), 1 - Float(p.y / bounds.height))
    }
    override func mouseDown(with e: NSEvent) { stage.press(place(e)) }
    override func mouseDragged(with e: NSEvent) { stage.drag(place(e)) }
    override func mouseUp(with e: NSEvent) { stage.release() }
    override func mouseMoved(with e: NSEvent) { stage.point(at: place(e)) }
    override func mouseExited(with e: NSEvent) { stage.point(at: nil) }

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
            case "h" where director.isPlaying: stage.game.board.showHint()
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
#endif
