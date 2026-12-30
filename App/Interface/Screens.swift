import Foundation
import GameCore
import simd

/// What is written on each screen, in points of the 1728 by 1117 design.
extension Director {
    func write(_ s: Scene, isLive: Bool) {
        let w = canvas.window
        if screen == .map || screen == .journeyDone, let map = pictures.get(screen == .map ? "map-day" : "map-night") {
            canvas.picture(map, mapBox)
            let edge: Ink = screen == .map ? Ink(0x140802, 0.42) : Ink(0x040412, 0.62)
            canvas.glow(w, edge.faded(0), edge, reach: [1.5, 1.45], at: [0.53, 0.53])
        }
        if dim > 0.003 { canvas.shade(w, Ink(0x14090A, 0.40 * dim), Ink(0x14090A, 0.40 * dim)) }

        let alpha = smooth(0, 1, shown)
        if screen == .play { playing(s, isLive: isLive && sheets.isEmpty) }
        canvas.group(alpha: alpha, shift: [0, canvas.isStill ? 0 : (1 - alpha) * 14], live: isLive) {
            if let top = sheets.last {
                switch top {
                case .paused: canvas.isUpright ? uprightPaused() : paused()
                case .strike: canvas.isUpright ? uprightStrike() : strike()
                case .help: canvas.isUpright ? uprightHelp() : help()
                case .settings: canvas.isUpright ? uprightChoices() : choices()
                case .startOver: canvas.isUpright ? uprightStartOver() : startOverSheet()
                }
                return
            }
            switch screen {
            case .title: canvas.isUpright ? uprightTitle() : title()
            case .map: canvas.isUpright ? uprightMap() : map()
            case .stages(let w): canvas.isUpright ? uprightStages(w) : stages(w, s)
            case .play: break
            case .levelDone: canvas.isUpright ? uprightLevelDone() : levelDone()
            case .wonderDone: canvas.isUpright ? uprightWonderDone() : wonderDone()
            case .journeyDone: canvas.isUpright ? uprightJourneyDone() : journeyDone()
            }
        }
        if veil > 0 { canvas.shade(w.grown(2), Ink(0x080302, smooth(0, 1, veil)), Ink(0x080302, smooth(0, 1, veil))) }
    }

    var left: Float { canvas.window.x + edges.left }
    var right: Float { canvas.window.x + canvas.window.w - edges.right }
    var upper: Float { canvas.window.y + edges.top }
    var lower: Float { canvas.window.y + canvas.window.h - edges.bottom }
    func number(_ n: Int) -> String { n.formatted(.number) }
    func time(_ seconds: Int) -> String { "\(seconds / 60):" + String(format: "%02d", seconds % 60) }
    func plural(_ n: Int, _ one: String, _ many: String) -> String { "\(number(n)) \(n == 1 ? one : many)" }

    // MARK: Title

    func logo(middle x: Float, _ y: Float, _ w: Float) {
        guard let t = pictures.get("logo") else { return }
        let b = Box(x - w / 2, y, w, w * Float(t.height) / Float(t.width))
        canvas.halo(t, density: Float(t.width) / w, b, blur: 22, Ink(0x0E0414, 0.55), drop: 10)
        canvas.picture(t, b)
    }
    private func title() {
        let w = canvas.window
        canvas.shade(Box(w.x, w.y, w.w * 0.58, w.h), Ink(0x120824, 0.52), Ink(0x120824, 0), .right)
        logo(middle: 510, 48, 800)

        let n = progress.next, wonder = progress.wonder, waits = wonder.rawValue >= Self.ready
        let sub = progress.isComplete || waits ? nil : "\(wonder.place), level \(n % Wonder.levels + 1)"
        if canvas.button("go", progress.isFresh ? "Begin the journey" : "Continue", 330, 520, .gold, sub: sub, isDefault: true) {
            let goesToMap = progress.isComplete || waits
            turn(dark: true, toMap: goesToMap) { if goesToMap { self.showMap() } else { self.showStages(wonder) } }
        }
        if canvas.button("map", "Journey map", 330, 622) { turn(dark: true, toMap: true) { self.showMap() } }
        if canvas.button("help", "How to play", 330, 702) { open(.help) }
        if canvas.button("settings", "Settings", 330, 782) { open(.settings) }
        if let onQuit, canvas.button("quit", "Quit", 330, 862) { onQuit() }  // only a Mac app is quit by its own button
    }

    // MARK: Journey map

    /// The picture of the map is as wide as the wide design, and reaches past it at the top and the bottom for squarer windows.
    private static let mapSize = SIMD2<Float>(1728, 1436), aboveMap: Float = 114
    /// Where the names stand on the map, in the wide design.
    static let spots: [SIMD2<Float>] = [[978, 1015], [1566, 742], [462, 124], [166, 548], [590, 530], [832, 672], [616, 856]]
    /// Where the picture of the map lies. A window that is too narrow for all of it shows what `mapMiddle` says.
    var mapBox: Box {
        let w = canvas.window, k = max(w.w / Self.mapSize.x, w.h / Self.mapSize.y), s = Self.mapSize * k
        let x = clamp(w.middle.x - mapMiddle * k, w.x + w.w - s.x, w.x), y = clamp(w.middle.y - (Self.aboveMap + Canvas.wide.y / 2) * k, w.y + w.h - s.y, w.y)
        return Box(x, y, s.x, s.y)
    }
    private func onMap(_ p: SIMD2<Float>) -> SIMD2<Float> {
        let b = mapBox, k = b.w / Self.mapSize.x
        return SIMD2(b.x, b.y) + SIMD2(p.x, p.y + Self.aboveMap) * k
    }

    private func map() {
        if canvas.round("back", .back, "Back to the title screen", left + 32, upper + 32, isCancel: true) { turn(dark: true) { self.showTitle() } }
        if canvas.round("settings", .sliders, "Settings", right - 96, upper + 32) { open(.settings) }
        let head = onMap([1010, 88])
        canvas.text("The Journey", head.x - 310, head.y, 620, size: 62, .cream, .middle, height: 1.05, cast: .soft(.night))
        canvas.text("\(progress.built) of \(Journey.count) levels built", head.x - 310, head.y + 70, 620, size: 24, .pale, .middle, cast: .soft(.night))
        if progress.lap > 0 { canvas.text("The second journey", head.x - 310, head.y + 102, 620, size: 21, .gold, .middle, cast: .soft(.night)) }

        names()

        // the wonder that is next
        let now = progress.wonder, x = right - 492, y = lower - 337, isReady = now.rawValue < Self.ready, stages = progress.stagesBuilt(of: now)
        canvas.halo(.mapPanel, Box(x, y, 460, 312), blur: 14, Ink(0x180800, 0.5), drop: 8)
        canvas.part(.mapPanel, x, y)
        canvas.text(now.name, x + 30, y + 54, 400, size: now.name.count > 26 ? 25 : 28, .cream, .middle)
        canvas.text(isReady ? "Level \(min(stages + 1, 7)) of \(Wonder.levels)" : "Its builders are still on their way", x + 44, y + 94, 372, size: 21, .sand, .middle)
        for i in 0..<Wonder.levels {
            canvas.part(.medal(i < stages ? .built : i == stages && isReady ? .now : .ahead), x + 77 + Float(i) * 45, y + 136, 36, 36)
        }
        let to = isReady ? now : .giza
        if canvas.button("go", isReady ? "Go to \(now.place)" : "Back to Giza", x + 110, y + 196, .goldSmall, isDefault: true) { turn(dark: true) { self.showStages(to) } }
    }

    /// The name of every wonder, where it stands on the map.
    func names() {
        let now = progress.wonder
        for w in Wonder.allCases {
            let at = onMap(Self.spots[w.rawValue]), isBuilt = progress.isBuilt(w), isReady = w.rawValue < Self.ready
            if w == now, isReady, !isBuilt {
                let size = Canvas.measures(.goldSmall, isUpright: canvas.isUpright)
                if canvas.button("wonder\(w.rawValue)", w.place, at.x - size.x / 2, at.y - size.y / 2, .goldSmall) { turn(dark: true) { self.showStages(w) } }
                continue
            }
            let b = Box(at.x - 115, at.y - 29, 230, 58), wide = canvas.width(w.place, size: 22), start = at.x - (wide + 30) / 2
            func draw(_ dy: Float, _ bright: Float) {
                canvas.shape(Box(b.x + 6, b.y + 8, b.w - 12, b.h), Ink(0x1E0A00, 0.42), corner: 26, soft: 9)
                canvas.part(.label, b.x, b.y + dy, bright: bright)
                canvas.icon(isBuilt ? .check : .lock, middle: [start + 11, at.y + dy], size: 22, line: 1.9, isBuilt ? .gold : Ink(0xD9B778))
                canvas.text(w.place, start + 30, at.y - 22 * 1.25 / 2 + dy, wide + 4, size: 22, isBuilt ? .cream : Ink(0xE6D3B0), cast: .soft(Ink(0x020618, 0.8)))
            }
            if isBuilt, isReady {
                if canvas.custom("wonder\(w.rawValue)", "\(w.place), built", b, corner: 28, draw) { turn(dark: true) { self.showStages(w) } }
            } else {
                draw(0, 1)
            }
        }
    }

    // MARK: A wonder and its seven levels

    private func stages(_ w: Wonder, _ s: Scene) {
        let win = canvas.window, first = w.rawValue * Wonder.levels, built = progress.stagesBuilt(of: w), isDone = progress.isBuilt(w)
        canvas.shade(Box(win.x, win.y, win.w, 420), Ink(0x060E24, 0.55), Ink(0x060E24, 0))
        let p = (0...7).map { i in
            let c = game.corners(i)
            return (left: canvas.point(onScreen: s.camera.project(c.left)), right: canvas.point(onScreen: s.camera.project(c.right)), back: canvas.point(onScreen: s.camera.project(c.back)))
        }
        if !isDone, w == .giza { outline(p, built: built) }

        if canvas.round("back", .back, "Back to the journey map", left + 32, upper + 32, isCancel: true) { turn(dark: true, toMap: true) { self.showMap() } }
        canvas.text(w.name, left + 124, upper + 34, 900, size: 50, .cream, height: 1.15, cast: .soft(Ink(0x040A1E, 0.85)))

        // the levels stand along the edge of the wonder, from its foot to its tip
        let foot = p[0].back, tip = p[7].back
        var last = foot.y + 40
        for i in 0..<Wonder.levels {
            let y = min((p[i].back.y + p[i + 1].back.y) / 2 - 2, last - 71), x = mix(foot.x, tip.x, clamp((foot.y - y) / max(foot.y - tip.y, 1)))
            last = y
            stage(w, i, SIMD2(x, y), state: i < built ? .built : i == built ? .now : .ahead)
        }

        let level = Journey.level(first + chosen, lap: progress.lap), x = left + 36, y = upper + 102
        canvas.halo(.stagePanel, Box(x, y, 500, 512), blur: 14, Ink(0x180800, 0.5), drop: 8)
        canvas.part(.stagePanel, x, y)
        canvas.text("Level \(chosen + 1)", x + 56, y + 66, 388, size: 24, .sand, .middle)
        canvas.text(w.stages[chosen].name, x + 40, y + 96, 420, size: 34, .cream, .middle, height: 1.15)
        canvas.part(.slab, x + 66, y + 162, 54, 54)
        let tiles = level.tiles.joined().reduce(0, +), keys = level.keystones.count
        goal(x, y + 168, number(tiles), tiles == 1 ? "tile to break" : "tiles to break")
        canvas.part(.keystone, x + 66, y + 228, 54, 54)
        goal(x, y + 234, number(keys), keys == 1 ? "keystone to drop" : "keystones to drop")
        canvas.icon(.glass, middle: [x + 93, y + 321], size: 54, line: 1.5, .gold)
        goal(x, y + 300, time(Int(level.patience.rounded())), "of patience")
        if canvas.button("go", "Start building", x + 70, y + 378, .gold, sub: progress.best(first + chosen).map { "Your best: \(number($0))" }, isDefault: true) {
            let n = first + chosen
            turn(dark: true) { self.play(n) }
        }
    }
    private func goal(_ x: Float, _ y: Float, _ n: String, _ what: String) {
        canvas.text(n, x + 140, y, 120, size: 34, .cream, .left, .number, height: 1.1)
        canvas.text(what, x + 222, y + 7, 240, size: 21, .pale)
    }
    private func stage(_ w: Wonder, _ i: Int, _ at: SIMD2<Float>, state: Part.Stage) {
        let b = Box((at.x - 312).rounded(), (at.y - 33).rounded(), 346, 66), isChosen = i == chosen, name = w.stages[i].name
        let ink: Ink = isChosen ? .dark : state == .ahead ? Ink(0xD8C6A6) : .cream
        let clicked = canvas.custom("stage\(i)", "Level \(i + 1), \(name)", b, corner: 30, isEnabled: state != .ahead) { dy, bright in
            canvas.shape(Box(b.x + 6, b.y + 13, 306, 54), Ink(0x180800, 0.42), corner: 26, soft: 9)
            canvas.part(isChosen ? .chosenPlate : .plate, b.x, b.y + 5 + dy, bright: bright)
            canvas.text(name, b.x + 18, b.y + 33 - 21 * 1.25 / 2 + dy, 252, size: 21, ink, .middle, cast: isChosen ? .pressed : .soft(Ink(0x020618, 0.8)))
            canvas.part(.medal(state), b.x + 278, b.y + dy, 66, 66, bright: bright)
            let digit: Ink = state == .built ? Ink(0x3D1D04) : state == .now ? Ink(0xFFF4DA) : Ink(0x2C1A0C)
            canvas.text("\(i + 1)", b.x + 278, b.y + 33 - 27 * 1.25 / 2 + dy, 66, size: 27, digit, .middle, .numberBold, cast: state == .now ? .soft(Ink(0x5A1400, 0.9)) : .pressed)
        }
        if clicked { chosen = i }
    }
    /// What is still to be built, as a surveyor would draw it; the next level is filled in.
    private func outline(_ p: [(left: SIMD2<Float>, right: SIMD2<Float>, back: SIMD2<Float>)], built: Int) {
        guard built < 7 else { return }
        let a = p[built + 1], tip = p[7]  // the next courses themselves stand there in golden light
        func line(_ u: SIMD2<Float>, _ v: SIMD2<Float>) {
            canvas.line(u + SIMD2(0, 1.5), v + SIMD2(0, 1.5), Ink(0x3C1800, 0.35), width: 3.4, dash: (9, 17))
            canvas.line(u, v, Ink(0xFFE2A0), width: 2.4, dash: (9, 17))
        }
        for i in built + 1..<7 {
            line(p[i].back, p[i].left)
            line(p[i].left, p[i].right)
        }
        line(a.back, tip.left)
        line(a.left, tip.left)
        line(a.right, tip.left)
    }

    // MARK: Playing

    private func playing(_ s: Scene, isLive: Bool) {
        let w = game.number / Wonder.levels, wonder = Wonder(rawValue: w) ?? .giza, a = smooth(0, 1, hud), b = game.board
        if settings.marks, sheets.isEmpty { marks(s) }
        if canvas.isUpright { return uprightPlaying(wonder, isLive: isLive, a) }
        canvas.group(alpha: a, shift: [canvas.isStill ? 0 : (a - 1) * 60, 0], live: isLive && a > 0.6) {
            let x = left + 28, y = upper + 28
            canvas.halo(.hudPanel, Box(x, y, 320, 446), blur: 14, Ink(0x180800, 0.5), drop: 8)
            canvas.part(.hudPanel, x, y)
            canvas.paragraph(wonder.name, x + 52, y + 56, 232, size: 24, .cream, height: 1.18)
            canvas.text("Level \(game.layer + 1)" + (game.lap > 0 ? ", second journey" : ""), x + 52, y + 118, 230, size: 20, .sand)
            canvas.text("Score", x + 52, y + 160, 220, size: 19, .sand)
            canvas.text(number(Int(score.rounded())), x + 52, y + 180, 230, size: 48, .cream, .left, .number, height: 1.1)
            canvas.part(.slab, x + 50, y + 254, 58, 58)
            canvas.text(number(b.tilesLeft), x + 122, y + 252, 150, size: 34, .cream, .left, .number, height: 1.05)
            canvas.text(b.tilesLeft == 1 ? "tile to break" : "tiles to break", x + 122, y + 287, 170, size: 19, .sand)
            canvas.part(.keystone, x + 50, y + 326, 58, 58)
            canvas.text("\(b.keystonesOut) of \(b.keystonesTotal)", x + 122, y + 324, 150, size: 34, .cream, .left, .number, height: 1.05)
            canvas.text(b.keystonesTotal == 1 ? "keystone" : "keystones", x + 122, y + 359, 150, size: 19, .sand)
        }
        canvas.group(alpha: a, shift: [canvas.isStill ? 0 : (1 - a) * 60, 0], live: isLive && a > 0.6) {
            if canvas.round("hint", .hint, "Show a move", right - 252, upper + 32) { b.showHint() }
            if canvas.round("sound", settings.isMuted ? .mute : .sound, settings.isMuted ? "Sound on" : "Sound off", right - 174, upper + 32) { settings.isMuted.toggle() }
            if canvas.round("pause", .pause, "Pause", right - 96, upper + 32, isCancel: true) { open(.paused) }
        }
        if case .building = game.phase, sheets.isEmpty, a < 0.05 {
            canvas.group(live: isLive) {
                if canvas.button("skip", "Skip", right - 272, lower - 94, .small, isCancel: true) { hurry() }
            }
        }
        wrath()
    }
    func wrath() {
        let t = game.sinceWrath
        guard t < 1.3, sheets.isEmpty else { return }
        let a = clamp(t / 0.16) * clamp((1.3 - t) / 0.35), grow: Float = canvas.isStill ? 1 : 1 + 0.35 * powf(1 - clamp(t / 0.28), 3) + 0.02 * t
        canvas.group(alpha: a, zoom: grow, live: false) {
            let words = canvas.isUpright ? Part.uprightWrath : .wrath, b = canvas.isUpright ? Box(10, 668, 600, 240) : Box(437, 452, 854, 180)
            canvas.glow(canvas.isUpright ? Box(-60, 560, 740, 460) : Box(300, 380, 1132, 320), Ink(0x260C02, 0.6), Ink(0x260C02, 0))
            canvas.halo(words, b, blur: 30, Ink(0x1E0800, 0.95), strength: 1.7)
            canvas.halo(words, b, blur: 7, Ink(0xFF8A1E, 0.8))
            canvas.picture(canvas.kit.texture(words), b)
        }
    }
    /// One to six dots in a corner of every rune.
    private func marks(_ s: Scene) {
        let cell = canvas.window.h / Game.height(canvas.window.w / canvas.window.h)
        for m in game.marks() {
            let at = canvas.point(onScreen: s.camera.project(m.at)), n = m.kind + 1, k = cell / 85, columns = min(n, 3), rows = (n + 2) / 3
            let w = (Float(columns) * 8 + 6) * k, h = (Float(rows) * 8 + 6) * k, x = at.x + 31 * k - w, y = at.y + 31 * k - h
            canvas.shape(Box(x, y, w, h), Ink(0x140A04, 0.82), corner: 5 * k)
            for i in 0..<n { canvas.shape(Box(x + (Float(i % 3) * 8 + 4.5) * k, y + (Float(i / 3) * 8 + 4.5) * k, 5 * k, 5 * k), .cream, corner: 2.5 * k) }
        }
    }

    // MARK: Over the game

    private func paused() {
        let x: Float = 614, y: Float = 206
        canvas.halo(.menuPanel, Box(x, y, 500, 664), blur: 18, Ink(0x100500, 0.6), drop: 10)
        canvas.part(.menuPanel, x, y)
        canvas.text("Paused", x + 50, y + 62, 400, size: 52, .cream, .middle, height: 1.1)
        canvas.text("\(Journey.wonder(of: game.number).place), level \(game.layer + 1)", x + 50, y + 124, 400, size: 22, .sand, .middle)
        if canvas.button("resume", "Resume", x + 70, y + 176, .gold, isDefault: true, isCancel: true) { close() }
        if canvas.button("again", "Start again", x + 70, y + 276) { again() }
        if canvas.button("help", "How to play", x + 70, y + 354) { open(.help) }
        if canvas.button("settings", "Settings", x + 70, y + 432) { open(.settings) }
        if canvas.button("leave", "Leave level", x + 70, y + 510) { leave() }
    }
    func again() {
        let n = game.number
        turn(dark: true) { self.play(n) }
    }
    func leave() {
        let n = game.number
        turn(dark: true) { self.showStages(Journey.wonder(of: n), stage: n % Wonder.levels) }
    }

    private func strike() {
        let w = canvas.window, b = game.board, keys = b.keystonesTotal - b.keystonesOut
        canvas.shade(Box(w.x, w.y, w.w * 0.75, w.h), Ink(0x180814, 0.55), Ink(0x180814, 0), .right)
        let x = left + 76, y: Float = 216
        canvas.halo(.lowPanel, Box(x, y, 700, 480), blur: 18, Ink(0x100500, 0.6), drop: 10)
        canvas.part(.lowPanel, x, y)
        canvas.text("The workers are on strike", x + 70, y + 68, 560, size: 44, .cream, .middle, height: 1.12)
        let away = [b.tilesLeft > 0 ? plural(b.tilesLeft, "tile", "tiles") : nil, keys > 0 ? plural(keys, "keystone", "keystones") : nil].compactMap { $0 }.joined(separator: " and ")
        canvas.paragraph("They ran out of patience waiting for stone. You were \(away) away.", x + 100, y + 136, 500, size: 24, .pale, .middle)
        if canvas.button("again", "Try again", x + 170, y + 238, .gold, isDefault: true) { again() }
        if canvas.button("leave", "Leave level", x + 170, y + 338, isCancel: true) { leave() }
    }

    // MARK: When something is finished

    private func levelDone() {
        let x = right - 670, y = upper + 50, r = result, stages = Journey.wonder(of: r.number).stages, i = r.number % Wonder.levels
        canvas.halo(.donePanel, Box(x, y, 620, 644), blur: 18, Ink(0x100500, 0.6), drop: 10)
        canvas.part(.donePanel, x, y)
        canvas.text("Level \(i + 1) complete", x + 60, y + 66, 500, size: 48, .cream, .middle, height: 1.1)
        canvas.text(stages[i].whenBuilt, x + 60, y + 126, 500, size: 24, .sand, .middle)
        func row(_ dy: Float, _ what: String, _ n: String) {
            canvas.text(what, x + 72, y + dy, 300, size: 24, .pale)
            canvas.text(n, x + 320, y + dy - 5, 228, size: 30, .cream, .right, .number)
        }
        row(188, "Tiles and keystones", number(r.stone))
        row(234, "Patience left, \(time(r.seconds))", number(r.seconds * 100))
        canvas.rule(x + 72, y + 282, 476)
        canvas.text("Score", x + 72, y + 302, 200, size: 28)
        canvas.text(number(r.total), x + 250, y + 288, 298, size: 54, .cream, .right, .number, height: 1.1)
        if r.isBest { canvas.text(r.isNew ? "Built for the first time" : "Your best yet", x + 72, y + 348, 476, size: 22, .gold, .right) }
        if canvas.button("next", "Next level", x + 130, y + 400, .gold, sub: i + 1 < stages.count ? stages[i + 1].name : nil, isDefault: true) {
            turn(dark: true) { self.showStages(Journey.wonder(of: r.number), stage: min(i + 1, Wonder.levels - 1)) }
        }
        if canvas.button("map", "Journey map", x + 130, y + 498, isCancel: true) { turn(dark: true, toMap: true) { self.showMap() } }
    }

    private func wonderDone() {
        let w = canvas.window, wonder = Journey.wonder(of: result.number), b = Box(214, w.y + 44, 1300, 170), words = Part.wonders[wonder.rawValue]
        // the pyramid leaves room above it; the others reach up to their names
        let y = wonder == .giza ? w.y + 278 : lower - 106
        canvas.shade(Box(w.x, w.y, w.w, 460), Ink(0x030618, 0.45), Ink(0x030618, 0))
        if wonder != .giza { canvas.shade(Box(w.x, w.y + w.h - 200, w.w, 200), Ink(0x030618, 0), Ink(0x030618, 0.6)) }
        canvas.halo(words, b, blur: 18, Ink(0x000210, 0.8), drop: 8)
        canvas.picture(canvas.kit.texture(words), b)
        canvas.text("Finished at last. \(Wonder.levels) levels, \(number(progress.points(for: wonder))) points.", 364, w.y + 206, 1000, size: 30, .cream, .middle, cast: .soft(Ink(0x000210, 0.95)))
        let goes = progress.isComplete ? "See the whole journey" : wonder.next.map { "Travel to \($0.place)" } ?? "Journey map"
        if canvas.button("go", goes, 492, y, .gold, isDefault: true) { turn(dark: true, toMap: true) { self.showMap() } }
        if canvas.button("again", "Build it again", 876, y + 9, isCancel: true) { turn(dark: true) { self.showStages(wonder, stage: 0) } }
    }

    private func journeyDone() {
        let words = Part.allSeven, top = canvas.window.y, b = Box(560, top + 62, 900, 118)
        canvas.halo(words, b, blur: 14, Ink(0x000210, 0.95), drop: 6)
        canvas.picture(canvas.kit.texture(words), b)
        canvas.text("All \(Journey.count) levels built, \(number(progress.points)) points", 610, top + 176, 800, size: 26, .pale, .middle, cast: .soft(Ink(0x000210)))
        let x = right - 532, y = lower - 371
        canvas.halo(.secondPanel, Box(x, y, 500, 346), blur: 14, Ink(0x000008, 0.6), drop: 8)
        canvas.part(.secondPanel, x, y)
        canvas.text("The second journey", x + 50, y + 58, 400, size: 34, .cream, .middle, height: 1.1)
        canvas.paragraph("The same seven wonders, with harder boards and less patient workers.", x + 56, y + 106, 388, size: 21, .pale, .middle)
        if canvas.button("go", "Set out again", x + 70, y + 204, .gold, isDefault: true) { turn(dark: true) { self.setOutAgain() } }
        if canvas.round("back", .back, "Back to the title screen", left + 32, upper + 32, isCancel: true) { turn(dark: true) { self.celebrated() } }
    }

    // MARK: How to play

    private func help() {
        let x: Float = 204, y: Float = 100
        canvas.halo(.widePanel, Box(x, y, 1320, 900), blur: 18, Ink(0x100500, 0.6), drop: 10)
        canvas.part(.widePanel, x, y)
        canvas.text("How to play", x + 160, y + 58, 1000, size: 50, .cream, .middle, height: 1.1)
        func card(_ i: Int, _ head: String, _ words: String, _ picture: (Float, Float) -> Void) {
            let cx = x + 62 + Float(i % 4) * 302, cy = y + 142 + Float(i / 4) * 316
            picture(cx, cy)
            canvas.text(head, cx + 8, cy + 122, 274, size: 26, .cream, .middle, height: 1.15)
            canvas.paragraph(words, cx + 12, cy + 160, 266, size: 20, .pale, .middle, height: 1.32)
        }
        func rune(_ k: Int, _ rx: Float, _ ry: Float) { canvas.part(.rune(k), rx, ry, 72, 72) }
        func shine(_ cx: Float, _ cy: Float) { canvas.shape(Box(cx + 104, cy + 23, 82, 82), Ink(0xFFAA3C, 0.75), corner: 24, soft: 24) }
        func framed(_ name: String, _ b: Box) {
            canvas.shape(b.grown(2), Ink.line, corner: 4)
            if let t = pictures.get(name) { canvas.picture(t, b) }
        }
        card(0, "Match three", "Swap two neighbours to line up three or more of the same rune.") { cx, cy in for i in 0..<3 { rune(2, cx + 33 + Float(i) * 76, cy + 28) } }
        card(1, "Break the stone", "Matches crack the tiles beneath them. Break every tile to finish the level.") { cx, cy in canvas.part(.slab, cx + 98, cy + 16, 94, 94) }
        card(2, "Feed the workers", "Broken tiles fall as blocks. The workers carry them away and build.") { cx, cy in framed("carrying", Box(cx + 45, cy + 14, 200, 98)) }
        card(3, "Drop the keystones", "Clear the runes under a keystone until it falls out of the board.") { cx, cy in
            canvas.part(.keystone, cx + 78, cy + 16, 94, 94)
            canvas.icon(.arrowDown, middle: [cx + 203, cy + 63], size: 34, line: 2.4, .gold)
        }
        card(4, "Four in a row", "Makes a line rune. It clears its whole row and column.") { cx, cy in
            shine(cx, cy)
            rune(0, cx + 109, cy + 28)
            canvas.icon(.arrowLeft, middle: [cx + 73, cy + 64], size: 34, line: 2.4, .gold)
            canvas.icon(.arrowRight, middle: [cx + 217, cy + 64], size: 34, line: 2.4, .gold)
        }
        card(5, "Five in a row", "Makes a star rune. It clears every rune of the kind you swap it with.") { cx, cy in
            shine(cx, cy)
            rune(6, cx + 109, cy + 28)
        }
        card(6, "Wrath of Ra", "Use four special runes and Ra strikes nine tiles at once.") { cx, cy in framed("gems", Box(cx + 35, cy + 38, 220, 50)) }
        card(7, "Mind their patience", "The gold sand is running out. When it is gone, the workers strike.") { cx, cy in framed("sand", Box(cx + 25, cy + 40, 240, 18.5)) }
        if canvas.button("done", "Got it", x + 480, y + 754, .gold, isDefault: true, isCancel: true) { close() }
    }

    // MARK: Settings

    private func choices() {
        var s = settings
        let x: Float = 204, y: Float = 100, l = x + 100, r = x + 716
        canvas.halo(.widePanel, Box(x, y, 1320, 900), blur: 18, Ink(0x100500, 0.6), drop: 10)
        canvas.part(.widePanel, x, y)
        canvas.text("Settings", x + 160, y + 58, 1000, size: 50, .cream, .middle, height: 1.1)
        func head(_ hx: Float, _ hy: Float, _ t: String) {
            canvas.text(t, hx, y + hy, 504, size: 23, .gold)
            canvas.rule(hx, y + hy + 34, 504, fades: .right)
        }
        func words(_ hx: Float, _ hy: Float, _ t: String, _ sub: String) {
            canvas.text(t, hx, y + hy, 380, size: 25, .cream, height: 1.2)
            canvas.text(sub, hx, y + hy + 31, 380, size: 19, .sand)
        }
        func toggle(_ id: String, _ hx: Float, _ hy: Float, _ t: String, _ sub: String, _ on: inout Bool) {
            words(hx, hy, t, sub)
            _ = canvas.toggle(id, t, hx + 412, y + hy - 2, &on)
        }
        func slider(_ id: String, _ hy: Float, _ t: String, _ v: inout Float) {
            words(r, hy, t, "")
            _ = canvas.slider(id, t, r + 184, y + hy - 6, &v)
        }
        head(l, 150, "Picture")
        #if os(macOS)
        toggle("full", l, 212, "Full screen", "", &s.isFullScreen)
        #else
        toggle("taps", l, 212, "Vibration", "", &s.taps)
        #endif
        let up: Float = Quality.isHeld ? 92 : 0  // what is held in the hands never aims for more than 60
        if !Quality.isHeld { toggle("fast", l, 280, "Up to 120 frames a second", "Smoothest on a ProMotion display", &s.isFast) }
        toggle("hdr", l, 372 - up, "HDR light", "Brighter sun, gold and fire", &s.hasHDR)
        toggle("fine", l, 464 - up, "Highest detail", "Turn off to save battery", &s.isFinest)
        head(r, 150, "Sound")
        slider("music", 214, "Music", &s.music)
        slider("effects", 282, "Effects", &s.effects)
        head(r, 356, "Play")
        toggle("hints", r, 418, "Hints", "Shows a move after a pause", &s.hints)
        toggle("shake", r, 510, "Screen shake", "", &s.shake)
        toggle("calm", r, 578, "Less motion", "Calmer camera and effects", &s.lessMotion)
        toggle("marks", r, 670, "Marks on runes", "Tells them apart without colour", &s.marks)
        if s != settings { settings = s }
        if screen != .play, canvas.button("over", "Start the journey over", l, y + 652) { open(.startOver) }
        if canvas.button("done", "Done", x + 480, y + 754, .gold, isDefault: true, isCancel: true) { close() }
    }
    private func startOverSheet() {
        let x: Float = 514, y: Float = 300
        canvas.halo(.lowPanel, Box(x, y, 700, 480), blur: 18, Ink(0x100500, 0.6), drop: 10)
        canvas.part(.lowPanel, x, y)
        canvas.text("Start the journey over?", x + 70, y + 68, 560, size: 44, .cream, .middle, height: 1.12)
        canvas.paragraph("Every wonder goes back to bare ground, and all scores are forgotten. This cannot be undone.", x + 90, y + 136, 520, size: 24, .pale, .middle)
        if canvas.button("keep", "Keep my journey", x + 170, y + 238, .gold, isDefault: true, isCancel: true) { close() }
        if canvas.button("over", "Start over", x + 170, y + 338) { turn(dark: true) { self.startOver() } }
    }
}
