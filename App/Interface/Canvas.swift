import Metal
import simd

/// One flat thing on the screen, drawn over the finished picture.
struct Flat {
    var data: FlatData
    var picture: MTLTexture?
}

struct Box {
    var x: Float, y: Float, w: Float, h: Float
    init(_ x: Float, _ y: Float, _ w: Float, _ h: Float) { (self.x, self.y, self.w, self.h) = (x, y, w, h) }
    var middle: SIMD2<Float> { SIMD2(x + w / 2, y + h / 2) }
    func contains(_ p: SIMD2<Float>) -> Bool { p.x >= x && p.y >= y && p.x < x + w && p.y < y + h }
    func grown(_ d: Float) -> Box { Box(x - d, y - d, w + 2 * d, h + 2 * d) }
}

/// Colours, written as they look and kept as light.
struct Ink {
    var light: SIMD4<Float>
    init(_ hex: UInt32, _ alpha: Float = 1) {
        func part(_ s: UInt32) -> Float {
            let c = Float((hex >> s) & 255) / 255
            return c <= 0.04045 ? c / 12.92 : powf((c + 0.055) / 1.055, 2.4)
        }
        light = SIMD4(part(16), part(8), part(0), alpha)
    }
    func faded(_ a: Float) -> Ink {
        var i = self
        i.light.w *= a
        return i
    }
    static let cream = Ink(0xFFE9C4), sand = Ink(0xE8C48F), pale = Ink(0xF0D5A4), gold = Ink(0xFFCF7A), dark = Ink(0x331803), white = Ink(0xFFFFFF)
    static let shadow = Ink(0x140802, 0.65), night = Ink(0x010A1C, 0.9), line = Ink(0xD9A24A)
}

/// The interface is written down anew for every frame, in points of a design that is fitted into the window: 1728 by 1117 where
/// the window is wide, 620 by 1344 where it stands upright, as a phone does.
/// What has to be remembered between frames, such as how far a button is pressed, is kept here by name.
final class Canvas {
    static let wide = SIMD2<Float>(1728, 1117), upright = SIMD2<Float>(620, 1344)
    /// Whether the game starts on an upright screen. Set before anything is carved.
    static var startsUpright = false
    static func design(for window: SIMD2<Float>) -> SIMD2<Float> { window.x < window.y ? upright : wide }

    enum Role: Equatable { case button, toggle(Bool), slider(Float) }
    struct Item {
        let id: String
        let label: String
        let box: Box
        let role: Role
        let isEnabled: Bool
        let isDefault: Bool
        let isCancel: Bool
    }
    enum Key { case tab(back: Bool), enter, space, escape, left, right, up, down }

    let kit: KitBaker
    let words: Lettering

    private(set) var flats: [Flat] = []
    /// Everything that can be used on the screen, as of the last frame.
    private(set) var items: [Item] = []
    private var coming: [Item] = []

    private(set) var pixels = SIMD2<Float>(1, 1)
    private(set) var scale: Float = 1
    /// The design in use.
    private(set) var size = Canvas.wide
    var isUpright: Bool { size.x < size.y }
    private var origin = SIMD2<Float>.zero
    private var dt: Float = 0
    private var clock: Float = 0

    // what surrounds the things being written down just now
    private(set) var alpha: Float = 1
    private var shift = SIMD2<Float>.zero
    private var zoom: Float = 1
    private var isLive = true

    // hands
    private var pointer: SIMD2<Float>?
    private var wentDown = false, wentUp = false
    private(set) var active: String?
    private var focus: String?
    private var showsFocus = false
    private var fired: String?
    private var nudge: (id: String, by: Float)?
    private var keys: [Key] = []

    private struct Feel { var hover: Float = 0, press: Float = 0, on: Float = -1 }
    private var feels: [String: Feel] = [:]
    /// What a hand has just done, for whoever answers with a sound.
    enum Touch { case hover, press(String), turn(isOn: Bool), slide(String) }
    var onTouch: ((Touch) -> Void)?
    private var hovering: String?
    /// Nothing slides or grows for people who prefer it that way.
    var isStill = false
    /// Fingers do the pointing: they are nowhere until they touch, and need more room than a mouse.
    var isTouched = false
    /// The least width and height of anything that can be pressed, whatever size it is drawn.
    var leastTouch: Float = 0

    init(kit: KitBaker, words: Lettering) {
        self.kit = kit
        self.words = words
    }

    // MARK: A frame

    /// Where a point of the picture (-1...1, up is up) lies in the design.
    func point(onScreen p: SIMD2<Float>) -> SIMD2<Float> { (SIMD2(p.x * 0.5 + 0.5, 0.5 - p.y * 0.5) * pixels - origin) / scale }
    /// The whole window, in points of the design.
    var window: Box { Box(-origin.x / scale, -origin.y / scale, pixels.x / scale, pixels.y / scale) }

    func begin(width: Int, height: Int, _ dt: Float) {
        pixels = SIMD2(Float(width), Float(height))
        size = Self.design(for: pixels)
        scale = min(pixels.x / size.x, pixels.y / size.y)
        origin = (pixels - size * scale) / 2
        self.dt = dt
        clock += dt
        flats.removeAll(keepingCapacity: true)
        coming.removeAll(keepingCapacity: true)
        (alpha, shift, zoom, isLive) = (1, .zero, 1, true)
        words.tidy()
        useKeys()
    }
    func end() {
        items = coming
        if wentUp {
            active = nil
            if isTouched { pointer = nil }  // a finger that is lifted points at nothing
        }
        (wentDown, wentUp, fired, nudge) = (false, false, nil, nil)
        let over = pointer.flatMap { p in items.last { $0.isEnabled && $0.box.contains(p) } }?.id
        if over != hovering {
            hovering = over
            if over != nil, !isTouched { onTouch?(.hover) }
        }
        if let f = focus, !items.contains(where: { $0.id == f }) { focus = nil }
        if feels.count > 80 { feels = feels.filter { f in items.contains { $0.id == f.key } } }
    }

    /// Everything written in `body` fades, moves and grows together. Only a live group answers to hands.
    func group(alpha a: Float = 1, shift s: SIMD2<Float> = .zero, zoom z: Float = 1, live: Bool = true, _ body: () -> Void) {
        guard a > 0.003 else { return }
        let before = (alpha, shift, zoom, isLive)
        alpha *= a
        shift += s
        zoom *= z
        isLive = isLive && live
        body()
        (alpha, shift, zoom, isLive) = before
    }

    /// From points of the design to pixels.
    private func place(_ p: SIMD2<Float>) -> SIMD2<Float> { ((p - size / 2) * zoom + size / 2 + shift) * scale + origin }
    private func place(_ b: Box) -> SIMD4<Float> {
        let a = place(SIMD2(b.x, b.y)), k = scale * zoom
        return SIMD4(a.x, a.y, b.w * k, b.h * k)
    }

    // MARK: Hands

    /// A point in the window, 0...1 from the top left, or nil when the pointer is elsewhere.
    func point(at p: SIMD2<Float>?) { pointer = p.map { ($0 * pixels - origin) / scale } }
    func press() {
        wentDown = true
        showsFocus = false
    }
    func letGo() { wentUp = true }

    private var isHeld = false
    private var held: SIMD2<Float>?
    private var travelled: Float = 0
    /// How far whatever lies beneath the buttons has been dragged since the last frame, or nil while nobody holds it. A press that
    /// has come some way is no longer meant for the button where it began. Ask before the buttons are written down.
    func drag() -> SIMD2<Float>? {
        if wentDown { (isHeld, held, travelled) = (true, nil, 0) }
        defer { if wentUp { isHeld = false } }
        guard isHeld, let p = pointer else { return nil }
        let d = p - (held ?? p)
        held = p
        travelled += simd_length(d)
        guard travelled > 14 else { return .zero }
        active = nil
        wentDown = false
        return d
    }
    /// Whether the interface wants this press, or the board may have it.
    func covers(_ p: SIMD2<Float>) -> Bool {
        let q = (p * pixels - origin) / scale
        return items.contains { $0.box.grown(max(0, (leastTouch - min($0.box.w, $0.box.h)) / 2)).contains(q) }
    }
    func key(_ k: Key) { keys.append(k) }
    /// For assistive technology.
    func fire(_ id: String) { fired = id }
    func nudge(_ id: String, by d: Float) { nudge = (id, d) }

    private func useKeys() {
        guard !keys.isEmpty else { return }
        let k = keys.removeFirst(), usable = items.filter(\.isEnabled)
        let here = usable.first { $0.id == focus }
        func go(to i: Item?) {
            guard let i else { return }
            focus = i.id
            showsFocus = true
            onTouch?(.hover)
        }
        func towards(_ d: SIMD2<Float>) {
            guard let here, showsFocus else { return go(to: usable.first(where: \.isDefault) ?? usable.first) }
            var best: Item?, least = Float.infinity
            for i in usable where i.id != here.id {
                let v = i.box.middle - here.box.middle, along = simd_dot(v, d), aside = simd_length(v - d * along)
                guard along > 4 else { continue }
                if along + aside * 2.5 < least { (best, least) = (i, along + aside * 2.5) }
            }
            go(to: best)
        }
        switch k {
        case .tab(let back):
            guard !usable.isEmpty else { return }
            guard showsFocus, let at = usable.firstIndex(where: { $0.id == focus }) else { return go(to: back ? usable.last : usable.first) }
            go(to: usable[(at + (back ? usable.count - 1 : 1)) % usable.count])
        case .enter: fired = showsFocus && here != nil ? focus : usable.first(where: \.isDefault)?.id
        case .space: if showsFocus, here != nil { fired = focus }
        case .escape: fired = usable.last(where: \.isCancel)?.id
        case .left, .right:
            let d: Float = if case .left = k { -1 } else { 1 }
            if let here, showsFocus, case .slider = here.role { nudge = (here.id, d * 0.05) } else { towards([d, 0]) }
        case .up: towards([0, -1])
        case .down: towards([0, 1])
        }
    }

    /// Writes down something that can be pressed, and tells how it feels and whether it was pressed just now.
    private func touch(_ id: String, _ label: String, _ box: Box, role: Role = .button, isEnabled: Bool = true, isDefault: Bool = false, isCancel: Bool = false) -> (feel: Feel, clicked: Bool) {
        guard isLive else { return (Feel(), false) }
        let a = place(SIMD2(box.x, box.y)), k = scale * zoom, seen = Box((a.x - origin.x) / scale, (a.y - origin.y) / scale, box.w * k / scale, box.h * k / scale)
        coming.append(Item(id: id, label: label, box: seen, role: role, isEnabled: isEnabled, isDefault: isDefault, isCancel: isCancel))
        var f = feels[id] ?? Feel()
        let room = seen.grown(max(0, (leastTouch - min(seen.w, seen.h)) / 2)), inside = isEnabled && pointer.map(room.contains) ?? false
        if inside, wentDown {
            active = id
            focus = id
        }
        var clicked = false
        if fired == id, isEnabled {
            clicked = true
            f.press = 1
        }
        if case .button = role, isEnabled, fired == id || (inside && wentDown) { onTouch?(.press(id)) }
        if wentUp, active == id, inside { clicked = true }
        ease(&f.hover, to: inside && (active == nil || active == id) ? 1 : 0, rate: 16, dt)
        ease(&f.press, to: active == id && inside ? 1 : 0, rate: active == id ? 40 : 14, dt)
        feels[id] = f
        return (f, clicked)
    }
    private func ring(_ id: String, _ box: Box, _ corner: Float) {
        guard showsFocus, focus == id else { return }
        shape(box.grown(5), Ink(0xFFD27A), corner: corner + 5, line: 3)
    }

    // MARK: Pictures and shades

    private func add(_ place: SIMD4<Float>, _ colour: SIMD4<Float>, _ colour2: SIMD4<Float> = .zero, shape: SIMD4<Float> = .zero, kind: Int32, window: SIMD4<Float> = [0, 0, 1, 1], _ picture: MTLTexture? = nil) {
        var d = FlatData()
        d.place = place
        d.window = window
        d.colour = colour
        d.colour2 = colour2
        d.shape = shape
        d.kind = kind
        d.colour.w *= alpha
        d.colour2.w *= alpha
        flats.append(Flat(data: d, picture: picture))
    }
    func picture(_ t: MTLTexture, _ box: Box, bright: Float = 1, _ a: Float = 1, window: SIMD4<Float> = [0, 0, 1, 1]) {
        add(place(box), SIMD4(bright, bright, bright, a), kind: 0, window: window, t)
    }
    /// A carved part, at its own size unless another is given.
    func part(_ p: Part, _ x: Float, _ y: Float, _ w: Float? = nil, _ h: Float? = nil, bright: Float = 1, _ a: Float = 1) {
        picture(kit.texture(p), Box(x, y, w ?? p.width, h ?? p.height), bright: bright, a)
    }
    /// What lies under or shines around a carved part: its outline, `blur` points out of focus.
    func halo(_ p: Part, _ box: Box, blur: Float, _ ink: Ink, drop: Float = 0, strength: Float = 1) {
        halo(kit.texture(p), density: kit.scale, box, blur: blur, ink, drop: drop, strength: strength)
    }
    /// The same for any picture with a clear edge, which has `density` pixels to a point.
    func halo(_ t: MTLTexture, density: Float, _ box: Box, blur: Float, _ ink: Ink, drop: Float = 0, strength: Float = 1) {
        let m = blur * 2, big = Box(box.x - m, box.y - m + drop, box.w + 2 * m, box.h + 2 * m)
        let per = SIMD2(1 / box.w, 1 / box.h), step = blur * 0.5
        add(place(big), ink.light, shape: SIMD4(max(0, log2(step * density)), step * per.x, step * per.y, strength), kind: 5,
            window: SIMD4(-m * per.x, -m * per.y, 1 + 2 * m * per.x, 1 + 2 * m * per.y), t)
    }
    /// A box with round corners, filled or drawn as a line, soft at the edge if wanted.
    func shape(_ box: Box, _ ink: Ink, corner: Float = 0, soft: Float = 0, line: Float = 0) {
        let k = scale * zoom, big = box.grown(soft + 1)
        add(place(big), ink.light, shape: SIMD4(corner * k, soft * k, (soft + 1) * k, line * k), kind: 1)
    }
    /// A line, whole or dashed (how long a dash is, and a dash with its gap).
    func line(_ a: SIMD2<Float>, _ b: SIMD2<Float>, _ ink: Ink, width: Float, dash: (on: Float, every: Float) = (0, 0)) {
        let k = scale * zoom, p = place(a), q = place(b), m = width * k + 1, low = simd_min(p, q) - m, high = simd_max(p, q) + m, middle = (low + high) / 2
        add(SIMD4(low, high - low), ink.light, SIMD4(dash.every * k, dash.on * k, width * k, 1), shape: SIMD4(p - middle, q - middle), kind: 6)
    }
    enum Direction { case down, right, middle }
    /// One colour running into another.
    func shade(_ box: Box, _ from: Ink, _ to: Ink, _ d: Direction = .down) {
        add(place(box), from.light, to.light, shape: d == .down ? [0, 1, 0, 0] : [1, 0, d == .middle ? 1 : 0, 0], kind: 2)
    }
    /// Out from the middle to the edge of the box, or past it when `reach` is more than one.
    func glow(_ box: Box, _ from: Ink, _ to: Ink, reach: SIMD2<Float> = [1, 1], at: SIMD2<Float> = [0.5, 0.5]) {
        add(place(box), from.light, to.light, shape: SIMD4(at, reach / 2), kind: 3)
    }
    func rule(_ x: Float, _ y: Float, _ w: Float, fades: Direction = .middle) {
        shade(Box(x, y, w, 2), Ink.line.faded(fades == .middle ? 0.12 : 1), Ink.line.faded(fades == .middle ? 1 : 0.1), fades)
    }

    // MARK: Words

    enum Align { case left, middle, right }
    enum Cast { case soft(Ink), pressed, none }

    /// One line of text. `y` is the top of a line that is `height` times as tall as the letters.
    func text(_ s: String, _ x: Float, _ y: Float, _ w: Float, size: Float, _ ink: Ink = .cream, _ align: Align = .left, _ face: Fonts.Face = .title, height: Float = 1.25, cast: Cast = .soft(.shadow)) {
        guard !s.isEmpty else { return }
        let k = scale, word = words.word(s, face, size: size * k), up = words.baseline(face, size: size, height: size * height)
        let long = word.width / k, left = align == .left ? x : align == .right ? x + w - long : x + (w - long) / 2
        var at = place(SIMD2(left, y + up))
        if zoom == 1 { at = SIMD2(at.x.rounded(), at.y.rounded()) }
        let t = word.picture, wide = Float(t.width), high = Float(t.height)
        var second = SIMD4<Float>.zero, shape = SIMD4<Float>.zero
        switch cast {
        case .none: break
        case .soft(let i):
            second = i.light
            shape = SIMD4(0, max(1.5, size * 0.075) * k / high, 0, 0)
        case .pressed:
            second = Ink(0xFFE8B2, 0.75).light
            shape = SIMD4(0, k / high, 1, 0)
        }
        add(SIMD4(at.x - word.left * zoom, at.y - word.baseline * zoom, wide * zoom, high * zoom), ink.light, second, shape: shape, kind: 4, t)
    }
    /// Text that runs over as many lines as it needs. Returns how many.
    @discardableResult func paragraph(_ s: String, _ x: Float, _ y: Float, _ w: Float, size: Float, _ ink: Ink = .cream, _ align: Align = .left, height: Float = 1.35, cast: Cast = .soft(.shadow)) -> Int {
        let list = words.lines(s, .title, size: size, width: w)
        for (i, l) in list.enumerated() { text(l, x, y + Float(i) * size * height, w, size: size, ink, align, height: height, cast: cast) }
        return list.count
    }
    func width(_ s: String, size: Float, _ face: Fonts.Face = .title) -> Float { words.word(s, face, size: size * scale).width / scale }

    func icon(_ i: Icon, middle: SIMD2<Float>, size: Float = 28, line: Float = 1.8, _ ink: Ink = .cream, cast: Cast = .soft(Ink(0x020618, 0.8))) {
        let word = words.icon(i, size: size * scale, line: line), t = word.picture
        var at = place(middle - size / 2)
        if zoom == 1 { at = SIMD2(at.x.rounded(), at.y.rounded()) }
        var second = SIMD4<Float>.zero
        if case .soft(let s) = cast { second = s.light }
        add(SIMD4(at.x - word.left * zoom, at.y - word.left * zoom, Float(t.width) * zoom, Float(t.height) * zoom), ink.light, second, shape: SIMD4(0, 1.5 * scale / Float(t.height), 0, 0), kind: 4, t)
    }

    // MARK: Things to press

    enum Style { case gold, lapis, small, goldSmall }

    /// Moves and lights a part the way a hand would feel it, and gives back where it now is.
    private func pressed(_ f: Feel, _ b: Box) -> (box: Box, bright: Float) {
        let k = isStill ? 1 : 1 - 0.03 * f.press, up = isStill ? 0 : f.hover * (1 - f.press)
        return (Box(b.x + b.w * (1 - k) / 2, b.y + b.h * (1 - k) / 2 - up, b.w * k, b.h * k), 1 + 0.14 * f.hover - 0.10 * f.press)
    }
    /// Width, height and the size of the letters. A thumb needs more than a mouse.
    static func measures(_ s: Style, isUpright: Bool) -> SIMD3<Float> {
        switch s {
        case .gold: isUpright ? [400, 92, 32] : [360, 84, 30]
        case .lapis: isUpright ? [400, 72, 26] : [360, 66, 25]
        case .small: isUpright ? [222, 72, 24] : [240, 62, 23]
        case .goldSmall: isUpright ? [234, 72, 26] : [240, 62, 24]
        }
    }
    func button(_ id: String, _ label: String, _ x: Float, _ y: Float, _ style: Style = .lapis, sub: String? = nil, isDefault: Bool = false, isCancel: Bool = false) -> Bool {
        let measures = Self.measures(style, isUpright: isUpright)
        let w = measures.x, h = measures.y, size = measures.z
        let gold = style == .gold || style == .goldSmall, p = Part.button(w, h, gold ? .gold : .lapis, seed: w < 300 ? 3 : 1), b = Box(x, y, w, h)
        let (f, clicked) = touch(id, sub.map { "\(label), \($0)" } ?? label, b, isDefault: isDefault, isCancel: isCancel), now = pressed(f, b)
        shape(Box(b.x + 4, b.y + 8 - 3 * f.press, b.w - 8, b.h - 4), Ink(0x180800, 0.45), corner: 18, soft: 10 - 3 * f.press)
        picture(kit.texture(p), now.box, bright: now.bright)
        ring(id, b, 20)
        let ink: Ink = gold ? .dark : .cream, cast: Cast = gold ? .pressed : .soft(Ink(0x020618, 0.8)), dy = now.box.y + now.box.h / 2 - (y + h / 2)
        if let sub {
            text(label, x, y + h / 2 - size * 1.1 / 2 - 10.8 + dy, w, size: size, ink, .middle, height: 1.1, cast: cast)
            text(sub, x, y + h / 2 + size * 1.1 / 2 - 10.8 + dy, w, size: 18, gold ? Ink(0x4A2406) : .sand, .middle, height: 1.2, cast: cast)
        } else {
            text(label, x, y + h / 2 - size * 1.1 / 2 + dy, w, size: size, ink, .middle, height: 1.1, cast: cast)
        }
        return clicked
    }
    func round(_ id: String, _ i: Icon, _ label: String, _ x: Float, _ y: Float, isCancel: Bool = false) -> Bool {
        let p = isUpright ? Part.largeRound : .round, d = p.width, b = Box(x, y, d, d), (f, clicked) = touch(id, label, b, isCancel: isCancel), now = pressed(f, b)
        shape(Box(x + 4, y + 8, d - 8, d - 4), Ink(0x180800, 0.45), corner: d / 2 - 4, soft: 9)
        picture(kit.texture(p), now.box, bright: now.bright)
        ring(id, b, d / 2)
        icon(i, middle: now.box.middle, size: d * 0.4375)
        return clicked
    }
    /// Any drawing of one's own that can be pressed. `body` gets how far it is hovered and pressed.
    func custom(_ id: String, _ label: String, _ b: Box, corner: Float, isEnabled: Bool = true, isDefault: Bool = false, _ body: (_ dy: Float, _ bright: Float) -> Void) -> Bool {
        let (f, clicked) = touch(id, label, b, isEnabled: isEnabled, isDefault: isDefault), now = pressed(f, b)
        body(now.box.y + now.box.h / 2 - b.middle.y + f.press, now.bright)
        ring(id, b, corner)
        return clicked
    }
    func toggle(_ id: String, _ label: String, _ x: Float, _ y: Float, _ on: inout Bool) -> Bool {
        let b = Box(x, y, 92, 46), (f, clicked) = touch(id, label, b, role: .toggle(on))
        if clicked {
            on.toggle()
            onTouch?(.turn(isOn: on))
        }
        var u = feels[id]?.on ?? -1
        if u < 0 || isStill { u = on ? 1 : 0 } else { ease(&u, to: on ? 1 : 0, rate: 18, dt) }
        if isLive { feels[id, default: Feel()].on = u } else { u = on ? 1 : 0 }
        part(.trough(92, 46), x, y, bright: 1 + 0.12 * f.hover)
        shape(Box(x + 17, y + 19, 22, 8), Ink(0xFFB545, u), corner: 4)
        shape(Box(x + 15, y + 17, 26, 12), Ink(0xFFAA3C, 0.5 * u), corner: 6, soft: 8)
        let k = x + 4 + 44 * u
        shape(Box(k + 3, y + 6, 34, 36), Ink(0x000000, 0.5), corner: 18, soft: 5)
        picture(kit.texture(.knob), Box(k, y + 3, 40, 40), bright: mix(0.45, 1.05, u) + 0.12 * f.hover)
        ring(id, b, 23)
        return clicked
    }
    /// Returns whether the value changed.
    func slider(_ id: String, _ label: String, _ x: Float, _ y: Float, _ value: inout Float) -> Bool {
        let b = Box(x, y, 320, 44), (f, _) = touch(id, label, b, role: .slider(value)), before = value
        if isLive {
            if active == id, let p = pointer { value = clamp((p.x - x - 20) / 280) }
            if let n = nudge, n.id == id { value = clamp(value + n.by) }
        }
        part(.trough(320, 24), x, y + 10)
        let k = x + 280 * value, fill = 10 + 280 * value
        if value > 0.01 { picture(kit.texture(.filling(300, 14)), Box(x + 5, y + 15, fill, 14), window: [0, 0, fill / 300, 1]) }
        shape(Box(k + 3, y + 6, 34, 36), Ink(0x000000, 0.6), corner: 18, soft: 5)
        picture(kit.texture(.knob), Box(k, y + 2, 40, 40), bright: 1 + 0.14 * f.hover)
        ring(id, b, 22)
        if (value * 20).rounded() != (before * 20).rounded() { onTouch?(.slide(id)) }
        return value != before
    }

    /// Lets the light of the interface breathe.
    func pulse(_ rate: Float) -> Float { isStill ? 0.5 : 0.5 + 0.5 * sin(clock * rate) }
}

extension SIMD4 {
    init(_ low: SIMD2<Scalar>, _ high: SIMD2<Scalar>) { self.init(lowHalf: low, highHalf: high) }
}
