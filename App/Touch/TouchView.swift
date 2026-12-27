#if os(iOS)
import AVFoundation
import CoreMotion
import QuartzCore
import UIKit

/// The game on the screen of an iPhone or iPad.
final class TouchView: UIView {
    override class var layerClass: AnyClass { CAMetalLayer.self }
    private var stage: Stage!
    private var director: Director { stage.director }
    private var canvas: Canvas { stage.canvas }
    private let tilt = Tilt()
    private let taps = Taps()
    private let mayShine: Bool
    private var finger: UITouch?

    init(frame: CGRect, options: LaunchOptions) throws {
        mayShine = options.hasHDR
        super.init(frame: frame)
        stage = try Stage(on: layer as! CAMetalLayer, options: options)
        isOpaque = true
        isMultipleTouchEnabled = false
        canvas.isTouched = true
        stage.display = { [weak self] in
            let s = self?.window?.windowScene?.screen
            return Stage.Display(fastest: s?.maximumFramesPerSecond ?? 60, headroom: Float(s?.currentEDRHeadroom ?? 1))
        }
        stage.onFrame = { [weak self] in self?.everyFrame() }
        director.onSettings = { [weak self] in self?.apply($0) }
        stage.game.onRing = { [weak self] in self?.taps.feel($0, $1) }
        apply(director.settings)
        addGestureRecognizer(UIHoverGestureRecognizer(target: self, action: #selector(hover)))
        for name in [AVAudioSession.silenceSecondaryAudioHintNotification, UIApplication.didBecomeActiveNotification] {
            NotificationCenter.default.addObserver(self, selector: #selector(listen), name: name, object: nil)
        }
        listen()
    }
    @available(*, unavailable) required init?(coder: NSCoder) { fatalError() }

    func start() {
        fit()
        stage.start()
        apply(director.settings)
        tilt.start()
    }
    func pause() {
        finger = nil
        stage.forget()
        director.pause()
    }
    /// Nothing may be drawn once the app is out of sight.
    func sleep(_ on: Bool) {
        stage.isAsleep = on
        if on { tilt.stop() } else { tilt.start() }
    }

    private func apply(_ s: Settings) {
        var s = s
        s.hasHDR = s.hasHDR && mayShine
        stage.apply(s)
        taps.isOn = s.taps
    }
    /// Whether the player has music of their own on. The first of the two notes may come on any thread.
    @objc nonisolated private func listen() {
        DispatchQueue.main.async { [weak self] in
            self?.director.isOtherSoundPlaying = AVAudioSession.sharedInstance().secondaryAudioShouldBeSilencedHint
        }
    }
    private var isPlaying = false
    private func everyFrame() {
        if director.isPlaying != isPlaying {
            isPlaying.toggle()
            UIApplication.shared.isIdleTimerDisabled = isPlaying  // one may think about a move for longer than the screen would stay on
        }
        stage.game.lean(director.settings.lessMotion ? .zero : tilt.lean(window?.windowScene?.interfaceOrientation ?? .portrait))
        tellWhatIsThere()
    }

    // MARK: Size

    private func fit() {
        let e = safeAreaInsets
        stage.fit(bounds.size, scale: window?.windowScene?.screen.nativeScale ?? 2, edges: Edges(top: Float(e.top), left: Float(e.left), bottom: Float(e.bottom), right: Float(e.right)))
    }
    override func layoutSubviews() {
        super.layoutSubviews()
        fit()
    }
    override func safeAreaInsetsDidChange() {
        super.safeAreaInsetsDidChange()
        fit()
    }
    override func didMoveToWindow() {
        super.didMoveToWindow()
        fit()
    }

    // MARK: Hands

    /// 0...1 from the top left.
    private func place(_ p: CGPoint) -> SIMD2<Float> { SIMD2(Float(p.x / max(bounds.width, 1)), Float(p.y / max(bounds.height, 1))) }

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard finger == nil, let t = touches.first else { return }
        finger = t
        let p = place(t.location(in: self))
        if canvas.covers(p) { taps.press() }
        stage.press(p)
    }
    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let t = finger, touches.contains(t) else { return }
        stage.drag(place(t.location(in: self)))
    }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let t = finger, touches.contains(t) else { return }
        finger = nil
        stage.drag(place(t.location(in: self)))
        stage.release()
    }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let t = finger, touches.contains(t) else { return }
        finger = nil
        stage.forget()
    }
    /// A trackpad or a pencil that hovers.
    @objc private func hover(_ g: UIHoverGestureRecognizer) {
        guard finger == nil else { return }
        switch g.state {
        case .began, .changed: stage.point(at: place(g.location(in: self)))
        default: stage.point(at: nil)
        }
    }

    // MARK: A keyboard

    override var canBecomeFirstResponder: Bool { true }
    override func pressesBegan(_ presses: Set<UIPress>, with event: UIPressesEvent?) {
        var rest = presses
        for p in presses {
            guard let k = p.key, k.modifierFlags.intersection([.command, .control, .alternate]).isEmpty, use(k) else { continue }
            rest.remove(p)
        }
        if !rest.isEmpty { super.pressesBegan(rest, with: event) }
    }
    private func use(_ k: UIKey) -> Bool {
        switch k.keyCode {
        case .keyboardTab: canvas.key(.tab(back: k.modifierFlags.contains(.shift)))
        case .keyboardReturnOrEnter, .keypadEnter: canvas.key(.enter)
        case .keyboardSpacebar: canvas.key(.space)
        case .keyboardEscape: canvas.key(.escape)
        case .keyboardLeftArrow: canvas.key(.left)
        case .keyboardRightArrow: canvas.key(.right)
        case .keyboardDownArrow: canvas.key(.down)
        case .keyboardUpArrow: canvas.key(.up)
        default:
            switch k.charactersIgnoringModifiers {
            case "h" where director.isPlaying: stage.game.board.showHint()
            case "p" where director.isPlaying: canvas.key(.escape)
            case "m": director.settings.isMuted.toggle()
            default: return false
            }
        }
        return true
    }

    // MARK: For VoiceOver and other helpers

    private final class Handle: UIAccessibilityElement {
        var act: (() -> Void)?
        var turn: ((Float) -> Void)?
        override func accessibilityActivate() -> Bool {
            act?()
            return act != nil
        }
        override func accessibilityIncrement() { turn?(0.05) }
        override func accessibilityDecrement() { turn?(-0.05) }
    }
    private var told: [String] = []
    private func tellWhatIsThere() {
        guard UIAccessibility.isVoiceOverRunning || UIAccessibility.isSwitchControlRunning else { return }
        let now = canvas.items.map(\.id)
        guard now != told else { return }
        told = now
        UIAccessibility.post(notification: .layoutChanged, argument: nil)
    }
    override var isAccessibilityElement: Bool {
        get { false }
        set {}
    }
    override var accessibilityElements: [Any]? {
        get {
            let w = canvas.window, k = bounds.width / CGFloat(max(w.w, 1))
            return canvas.items.map { i in
                let h = Handle(accessibilityContainer: self)
                h.accessibilityLabel = i.label
                h.accessibilityFrameInContainerSpace = CGRect(x: CGFloat(i.box.x - w.x) * k, y: CGFloat(i.box.y - w.y) * k, width: CGFloat(i.box.w) * k, height: CGFloat(i.box.h) * k)
                switch i.role {
                case .button: h.accessibilityTraits = .button
                case .toggle(let on):
                    h.accessibilityTraits = .toggleButton
                    h.accessibilityValue = on ? "1" : "0"
                case .slider(let v):
                    h.accessibilityTraits = .adjustable
                    h.accessibilityValue = Int((v * 100).rounded()).formatted(.percent)
                    h.turn = { [weak self] in self?.canvas.nudge(i.id, by: $0) }
                }
                if !i.isEnabled { h.accessibilityTraits.insert(.notEnabled) }
                h.act = { [weak self] in self?.canvas.fire(i.id) }
                return h
            }
        }
        set {}
    }
}

/// Moves the camera a little as the device is turned in the hand, as if one looked into a box.
private final class Tilt {
    private let motion = CMMotionManager()
    private var turned = SIMD2<Double>.zero
    private var last: TimeInterval = 0

    func start() {
        guard motion.isDeviceMotionAvailable, !motion.isDeviceMotionActive else { return }
        motion.deviceMotionUpdateInterval = 1 / 60
        motion.startDeviceMotionUpdates()
    }
    func stop() {
        motion.stopDeviceMotionUpdates()
        (turned, last) = (.zero, 0)
    }
    /// Where the eye went, -1...1. It comes back to the middle by itself, however the device is held.
    func lean(_ held: UIInterfaceOrientation) -> SIMD2<Float> {
        guard let m = motion.deviceMotion else { return .zero }
        if last > 0, m.timestamp > last {
            let dt = min(m.timestamp - last, 0.1), r = m.rotationRate
            // about the axis that points right on the screen, and the one that points up
            let (right, up) = switch held {
            case .landscapeRight: (-r.y, r.x)
            case .landscapeLeft: (r.y, -r.x)
            case .portraitUpsideDown: (-r.x, -r.y)
            default: (r.x, r.y)
            }
            turned = (turned + SIMD2(-up, right) * dt) * exp(-0.6 * dt)
        }
        last = m.timestamp
        let most = 0.35
        turned = turned.clamped(lowerBound: SIMD2(repeating: -most), upperBound: SIMD2(repeating: most))
        return SIMD2<Float>(turned / most)
    }
}

/// Lets the hand feel what happens in the stone. Only phones can.
private final class Taps {
    var isOn = true
    private let light = UIImpactFeedbackGenerator(style: .light), solid = UIImpactFeedbackGenerator(style: .rigid), heavy = UIImpactFeedbackGenerator(style: .heavy)
    private let soft = UIImpactFeedbackGenerator(style: .soft), notice = UINotificationFeedbackGenerator()
    private var last = (at: CFTimeInterval(0), strength: CGFloat(0))

    func press() { if isOn { light.impactOccurred(intensity: 0.6) } }

    func feel(_ name: Sound.Name, _ volume: Float) {
        guard isOn else { return }
        switch name {
        case .matchSun, .matchEye, .matchScarab, .matchAnkh, .matchLotus, .matchMoon: hit(light, 0.7)
        case .crack: hit(light, 0.5)
        case .shatter: hit(solid, 0.8)
        case .stoneFall, .boulder: hit(soft, CGFloat(min(volume, 1)) * 0.6)
        case .refuse: hit(soft, 0.7)
        case .born, .gem1, .gem2, .gem3, .gem4: hit(solid, 0.6)
        case .bornStar, .star, .beam: hit(heavy, 0.7)
        case .wrath, .bolt, .lastTile, .capstone: hit(heavy, 1)
        case .levelClear, .wonderDone: notice.notificationOccurred(.success)
        case .warning: notice.notificationOccurred(.warning)
        case .walkout: notice.notificationOccurred(.error)
        default: break
        }
    }
    /// Many stones break at once, and a hand can only tell so many apart: a weaker one right after another is left out.
    private func hit(_ g: UIImpactFeedbackGenerator, _ strength: CGFloat) {
        let now = CACurrentMediaTime()
        guard now - last.at > 0.06 || strength > last.strength + 0.15 else { return }
        last = (now, strength)
        g.impactOccurred(intensity: strength)
    }
}
#endif
