import Foundation
import GameCore
import simd

/// The parts that only an upright screen needs.
extension Part {
    static let largeRound = Part.pill(72, 72, .lapis)
    static let uprightWrath = Part.words(["WRATH", "OF RA"], size: 111, 600, 240)
    static let playPanel = Part.panel(588, 122, seed: 2, rim: 0.11, hasLine: false), nextPanel = Part.panel(588, 200, seed: 7, hasLine: false)
    static let levelPanel = Part.panel(588, 520, seed: 8), pausePanel = Part.panel(588, 766, seed: 4), strikePanel = Part.panel(588, 470, seed: 6), scorePanel = Part.panel(588, 604, seed: 3), tallPanel = Part.panel(588, 1210, seed: 5)

    /// A heading in two lines, broken where they come out most alike, and as large as the screen is wide.
    private static func tallHeading(_ s: String) -> Part {
        let words = s.uppercased().split(separator: " ").map(String.init), font = Fonts.title(size: 88)
        let ways = (1..<max(words.count, 2)).map { [words[..<$0].joined(separator: " "), words[$0...].joined(separator: " ")] }
        func width(_ lines: [String]) -> CGFloat { lines.map { Fonts.line($0, font, tracking: 6).width }.max() ?? 1 }
        let lines = ways.min { width($0) < width($1) } ?? words
        return .words(lines, size: min(88, (88 * 556 / Float(width(lines))).rounded(.down)), 600, 200)
    }
    static let uprightWonders: [Part] = Wonder.allCases.map { .tallHeading($0.title) }
    static let uprightAllSeven = Part.tallHeading("All seven wonders")

    /// Everything that is needed sooner or later on an upright screen, but for the headings that are made on the day.
    static let allUpright: [Part] = [.uprightWrath] + (0..<7).map(Part.rune) + [
        .playPanel, .nextPanel, .levelPanel, .pausePanel, .strikePanel, .scorePanel, .tallPanel, .label, .slab, .keystone,
        .medal(.built), .medal(.now), .medal(.ahead), .largeRound, .knob, .trough(92, 46), .trough(320, 24), .filling(300, 14),
        .button(400, 92, .gold), .button(400, 72, .lapis), .button(234, 72, .gold, seed: 3), .button(222, 72, .lapis, seed: 3),
    ]
}

/// What is written on each screen that is held upright, in points of the 620 by 1344 design. Whatever belongs together stands in
/// one column in the middle; a tablet only shows more of the world beside it.
extension Director {
    /// Where the first line of a screen begins: beside the camera of a phone, not under it.
    private var brow: Float { max(upper - 8, canvas.window.y + 28) }
    /// Where the last panel ends, just above the bar one swipes to go home.
    private var foot: Float { canvas.window.y + canvas.window.h - max(edges.bottom - 12, 24) }
    private func darken(_ height: Float, _ ink: UInt32, _ a: Float) {
        let w = canvas.window
        canvas.shade(Box(w.x, w.y, w.w, height), Ink(ink, a), Ink(ink, 0))
    }
    private func darkenBelow(_ height: Float, _ ink: UInt32, _ a: Float) {
        let w = canvas.window
        canvas.shade(Box(w.x, w.y + w.h - height, w.w, height), Ink(ink, 0), Ink(ink, a))
    }
    /// A panel across the whole column.
    private func panel(_ p: Part, _ y: Float) {
        canvas.halo(p, Box(16, y, p.width, p.height), blur: 16, Ink(0x100500, 0.55), drop: 10)
        canvas.part(p, 16, y)
    }
    private func words(_ p: Part, _ y: Float, _ shadow: Ink) {
        let b = Box(10, y, p.width, p.height)
        canvas.halo(p, b, blur: 18, shadow, drop: 9)
        canvas.picture(canvas.kit.texture(p), b)
    }

    // MARK: Before a level

    func uprightTitle() {
        darken(560, 0x120824, 0.5)
        darkenBelow(584, 0x120814, 0.45)
        logo(middle: 310, brow + 14, 600)
        let n = progress.next, wonder = progress.wonder, goesToMap = progress.isComplete || wonder.rawValue >= Self.ready, y = foot - 404
        let sub = goesToMap ? nil : "\(wonder.place), level \(n % Wonder.levels + 1)"
        if canvas.button("go", progress.isFresh ? "Begin the journey" : "Continue", 110, y, .gold, sub: sub, isDefault: true) {
            turn(dark: true, toMap: goesToMap) { if goesToMap { self.showMap() } else { self.showStages(wonder) } }
        }
        if canvas.button("map", "Journey map", 110, y + 112) { turn(dark: true, toMap: true) { self.showMap() } }
        if canvas.button("help", "How to play", 110, y + 198) { open(.help) }
        if canvas.button("settings", "Settings", 110, y + 284) { open(.settings) }
    }

    func uprightMap() {
        names()
        darken(210, 0x060E24, 0.6)
        darkenBelow(334, 0x281204, 0.85)
        if canvas.round("back", .back, "Back to the title screen", left + 24, brow, isCancel: true) { turn(dark: true) { self.showTitle() } }
        if canvas.round("settings", .sliders, "Settings", right - 96, brow) { open(.settings) }
        canvas.text("The Journey", 110, brow + 4, 400, size: 44, .cream, .middle, height: 1.05, cast: .soft(.night))
        canvas.text("\(progress.built) of \(Journey.count) levels built", 110, brow + 52, 400, size: 21, .pale, .middle, cast: .soft(.night))
        if progress.lap > 0 { canvas.text("The second journey", 110, brow + 80, 400, size: 20, .gold, .middle, cast: .soft(.night)) }

        let now = progress.wonder, isReady = now.rawValue < Self.ready, y = foot - 206
        panel(.nextPanel, y)
        canvas.paragraph(now.title, 64, y + 44, 230, size: 29, .cream, height: 1.12)
        canvas.text(isReady ? "Level \(min(progress.stagesBuilt(of: now) + 1, Wonder.levels)) of \(Wonder.levels)" : "Not ready yet", 64, y + 122, 230, size: 22, .sand)
        let to = isReady ? now : .giza
        let goes = isReady ? "Go to \(now.place)" : "Back to Giza"
        if canvas.button("go", canvas.width(goes, size: 26) < 200 ? goes : "Go there", 324, y + 64, .goldSmall, isDefault: true) { turn(dark: true) { self.showStages(to) } }
    }

    func uprightStages(_ w: Wonder) {
        let first = w.rawValue * Wonder.levels, built = progress.stagesBuilt(of: w), level = Journey.level(first + chosen, lap: progress.lap)
        darken(330, 0x060E24, 0.6)
        if canvas.round("back", .back, "Back to the journey map", left + 24, brow, isCancel: true) { turn(dark: true, toMap: true) { self.showMap() } }
        canvas.text(w.title, left + 112, brow + 4, 480, size: 38, .cream, height: 1.1, cast: .soft(Ink(0x040A1E, 0.85)))
        canvas.text(w.place, left + 112, brow + 50, 400, size: 24, .pale, cast: .soft(Ink(0x040A1E, 0.9)))

        let y = foot - 530
        panel(.levelPanel, y)
        for i in 0..<Wonder.levels { medal(w, i, Box(70 + Float(i) * 69.7, y + 46, 62, 62), i < built ? .built : i == built ? .now : .ahead) }
        canvas.text(w.stages[chosen].name, 60, y + 122, 500, size: 37, .cream, .middle, height: 1.15)
        func goal(_ i: Float, _ n: String, _ what: String) {
            canvas.text(n, 60 + i * 170, y + 262, 160, size: 36, .cream, .middle, .number, height: 1.05)
            canvas.text(what, 60 + i * 170, y + 299, 160, size: 21, .pale, .middle)
        }
        let tiles = level.tiles.joined().reduce(0, +), keys = level.keystones.count
        canvas.part(.slab, 109, y + 192, 62, 62)
        goal(0, number(tiles), "tiles")
        canvas.part(.keystone, 279, y + 192, 62, 62)
        goal(1, number(keys), keys == 1 ? "keystone" : "keystones")
        canvas.icon(.glass, middle: [480, y + 223], size: 60, line: 1.5, .gold)
        goal(2, time(Int(level.patience.rounded())), "patience")
        if canvas.button("go", "Start building", 110, y + 372, .gold, sub: progress.best(first + chosen).map { "Your best: \(number($0))" }, isDefault: true) {
            let n = first + chosen
            turn(dark: true) { self.play(n) }
        }
    }
    /// One of the seven levels. The chosen one shines.
    private func medal(_ w: Wonder, _ i: Int, _ b: Box, _ state: Part.Stage) {
        if i == chosen { canvas.shape(b.grown(-3), Ink(0xFFC45C, 0.85), corner: 28, soft: 15) }
        let clicked = canvas.custom("stage\(i)", "Level \(i + 1), \(w.stages[i].name)", b, corner: 31, isEnabled: state != .ahead) { dy, bright in
            canvas.part(.medal(state), b.x, b.y + dy, b.w, b.h, bright: bright)
            let ink: Ink = state == .built ? Ink(0x3D1D04) : state == .now ? Ink(0xFFF4DA) : Ink(0x2C1A0C)
            canvas.text("\(i + 1)", b.x, b.y + b.h / 2 - 26 * 1.25 / 2 + dy, b.w, size: 26, ink, .middle, .numberBold, cast: state == .now ? .soft(Ink(0x5A1400, 0.9)) : .pressed)
        }
        if clicked { chosen = i }
    }

    // MARK: Playing

    func uprightPlaying(_ wonder: Wonder, isLive: Bool, _ a: Float) {
        let b = game.board, away: Float = canvas.isStill ? 0 : 1 - a
        canvas.group(alpha: a, shift: [0, -60 * away], live: isLive && a > 0.6) {
            darken(brow + 162, 0x060E24, 0.72)
            // on a tablet the picture of the wonder is low, and the words stand before bright sand instead of the sky
            if canvas.window.w > 700 { canvas.shape(Box(left + 24, brow + 12, 330, 56), Ink(0x060E24, 0.55), corner: 28, soft: 44) }
            canvas.text(wonder.title, left + 28, brow + 8, 390, size: 30, .cream, height: 1.15, cast: .soft(Ink(0x040A1E, 0.85)))
            canvas.text("Level \(game.layer + 1)" + (game.lap > 0 ? ", second journey" : ""), left + 28, brow + 45, 390, size: 22, .pale, cast: .soft(Ink(0x040A1E, 0.9)))
            if canvas.round("hint", .hint, "Show a move", right - 184, brow) { b.showHint() }
            if canvas.round("pause", .pause, "Pause", right - 96, brow, isCancel: true) { open(.paused) }
        }
        canvas.group(alpha: a, shift: [0, 60 * away], live: false) {
            let y = foot - 122
            panel(.playPanel, y)
            canvas.text("Score", 60, y + 29, 170, size: 20, .sand)
            canvas.text(number(Int(score.rounded())), 60, y + 50, 180, size: 38, .cream, .left, .number, height: 1.05)
            canvas.part(.slab, 248, y + 34, 54, 54)
            canvas.text(number(b.tilesLeft), 314, y + 30, 90, size: 36, .cream, .left, .number, height: 1.05)
            canvas.text(b.tilesLeft == 1 ? "tile" : "tiles", 314, y + 66, 90, size: 20, .sand, height: 1.1)
            canvas.part(.keystone, 404, y + 34, 54, 54)
            canvas.text("\(b.keystonesOut) of \(b.keystonesTotal)", 468, y + 30, 110, size: 36, .cream, .left, .number, height: 1.05)
            canvas.text(b.keystonesTotal == 1 ? "keystone" : "keystones", 468, y + 66, 110, size: 20, .sand, height: 1.1)
        }
        if case .building = game.phase, sheets.isEmpty, a < 0.05 {
            canvas.group(live: isLive) { if canvas.button("skip", "Skip", right - 246, foot - 78, .small, isCancel: true) { hurry() } }
        }
        wrath()
    }

    // MARK: Over the game

    func uprightPaused() {
        let y = canvas.window.middle.y - 383
        panel(.pausePanel, y)
        canvas.text("Paused", 60, y + 56, 500, size: 50, .cream, .middle, height: 1.1)
        canvas.text("\(Journey.wonder(of: game.number).place), level \(game.layer + 1)", 60, y + 114, 500, size: 23, .sand, .middle)
        if canvas.button("resume", "Resume", 110, y + 166, .gold, isDefault: true, isCancel: true) { close() }
        if canvas.button("again", "Start again", 110, y + 278) { again() }
        if canvas.button("help", "How to play", 110, y + 364) { open(.help) }
        if canvas.button("settings", "Settings", 110, y + 450) { open(.settings) }
        if canvas.button("leave", "Leave level", 110, y + 536) { leave() }
        if canvas.round("sound", settings.isMuted ? .mute : .sound, settings.isMuted ? "Sound on" : "Sound off", 188, y + 632) { settings.isMuted.toggle() }
        canvas.text(settings.isMuted ? "Sound is off" : "Sound is on", 272, y + 653, 200, size: 23, .pale)
    }

    func uprightStrike() {
        let b = game.board, keys = b.keystonesTotal - b.keystonesOut, y = canvas.window.middle.y - 84  // the crew with its signs is seen below it
        let away = [b.tilesLeft > 0 ? plural(b.tilesLeft, "tile", "tiles") : nil, keys > 0 ? plural(keys, "keystone", "keystones") : nil].compactMap { $0 }.joined(separator: " and ")
        panel(.strikePanel, y)
        canvas.paragraph("The workers are\non strike", 56, y + 50, 508, size: 42, .cream, .middle, height: 1.12)
        canvas.paragraph("They ran out of patience waiting for stone. You were \(away) away.", 76, y + 152, 468, size: 23, .pale, .middle, height: 1.28)
        if canvas.button("again", "Try again", 110, y + 250, .gold, isDefault: true) { again() }
        if canvas.button("leave", "Leave level", 110, y + 354, isCancel: true) { leave() }
    }

    func uprightStartOver() {
        let y = canvas.window.middle.y - 235
        panel(.strikePanel, y)
        canvas.text("Start the journey over?", 56, y + 54, 508, size: 40, .cream, .middle, height: 1.12)
        canvas.paragraph("Every wonder goes back to bare ground, and all scores are forgotten. This cannot be undone.", 80, y + 112, 460, size: 23, .pale, .middle, height: 1.28)
        if canvas.button("keep", "Keep my journey", 110, y + 240, .gold, isDefault: true, isCancel: true) { close() }
        if canvas.button("over", "Start over", 110, y + 348) { turn(dark: true) { self.startOver() } }
    }

    // MARK: When something is finished

    func uprightLevelDone() {
        let r = result, stages = Journey.wonder(of: r.number).stages, i = r.number % Wonder.levels, y = foot - 614
        darken(260, 0x060E24, 0.45)
        panel(.scorePanel, y)
        canvas.text("Level \(i + 1) complete", 56, y + 54, 508, size: 46, .cream, .middle, height: 1.1)
        canvas.text(stages[i].whenBuilt, 56, y + 108, 508, size: 24, .sand, .middle)
        func row(_ dy: Float, _ what: String, _ n: String) {
            canvas.text(what, 84, y + dy, 330, size: 25, .pale)
            canvas.text(n, 286, y + dy - 4, 250, size: 31, .cream, .right, .number)
        }
        row(158, "Tiles and keystones", number(r.stone))
        row(202, "Patience left, \(time(r.seconds))", number(r.seconds * 100))
        canvas.rule(84, y + 250, 452)
        canvas.text("Score", 84, y + 270, 200, size: 28)
        canvas.text(number(r.total), 236, y + 258, 300, size: 52, .cream, .right, .number, height: 1.1)
        if r.isBest { canvas.text(r.isNew ? "Built for the first time" : "Your best yet", 84, y + 318, 452, size: 22, .gold, .right) }
        if canvas.button("next", "Next level", 110, y + 372, .gold, sub: i + 1 < stages.count ? stages[i + 1].name : nil, isDefault: true) {
            turn(dark: true) { self.showStages(Journey.wonder(of: r.number), stage: min(i + 1, Wonder.levels - 1)) }
        }
        if canvas.button("map", "Journey map", 110, y + 480, isCancel: true) { turn(dark: true, toMap: true) { self.showMap() } }
    }

    func uprightWonderDone() {
        let wonder = Journey.wonder(of: result.number), y = foot - 214
        darken(460, 0x030618, 0.5)
        darkenBelow(484, 0x030618, 0.65)
        words(Part.uprightWonders[wonder.rawValue], brow + 32, Ink(0x000210, 0.85))
        canvas.paragraph("Finished at last.\n\(Wonder.levels) levels, \(number(progress.points(for: wonder))) points.", 40, brow + 234, 540, size: 27, .cream, .middle, cast: .soft(Ink(0x000210, 0.95)))
        let goes = progress.isComplete ? "See the whole journey" : wonder.next.map { "Travel to \($0.place)" } ?? "Journey map"
        if canvas.button("go", goes, 110, y, .gold, isDefault: true) { turn(dark: true, toMap: true) { self.showMap() } }
        if canvas.button("again", "Build it again", 110, y + 110, isCancel: true) { turn(dark: true) { self.showStages(wonder, stage: 0) } }
    }

    func uprightJourneyDone() {
        let y = foot - 480
        darken(420, 0x000210, 0.6)
        if canvas.round("back", .back, "Back to the title screen", left + 24, brow, isCancel: true) { turn(dark: true) { self.celebrated() } }
        words(.uprightAllSeven, brow + 72, Ink(0x000210, 0.95))
        canvas.text("All \(Journey.count) levels built, \(number(progress.points)) points", 40, brow + 276, 540, size: 25, .pale, .middle, cast: .soft(Ink(0x000210)))
        panel(.strikePanel, y)
        canvas.text("The second journey", 56, y + 70, 508, size: 40, .cream, .middle, height: 1.1)
        canvas.paragraph("The same seven wonders, with harder boards and less patient workers.", 80, y + 136, 460, size: 24, .pale, .middle)
        if canvas.button("go", "Set out again", 110, y + 290, .gold, isDefault: true) { turn(dark: true) { self.setOutAgain() } }
    }

    // MARK: How to play

    func uprightHelp() {
        let y = canvas.window.middle.y - 576
        panel(.tallPanel, y)
        canvas.text("How to play", 60, y + 54, 500, size: 44, .cream, .middle, height: 1.1)
        /// `picture` draws around the middle of the card.
        func card(_ i: Int, _ head: String, _ words: String, _ picture: (Float, Float) -> Void) {
            let x = 64 + Float(i % 2) * 248, top = y + 122 + Float(i / 2) * 232
            picture(x + 122, top + 60)
            canvas.text(head, x, top + 116, 244, size: 25, .cream, .middle, height: 1.15)
            canvas.paragraph(words, x + 6, top + 148, 232, size: 19, .pale, .middle, height: 1.25)
        }
        func rune(_ k: Int, _ x: Float, _ y: Float) { canvas.part(.rune(k), x - 33, y - 33, 66, 66) }
        func shine(_ x: Float, _ y: Float) { canvas.shape(Box(x - 36, y - 36, 72, 72), Ink(0xFFAA3C, 0.75), corner: 22, soft: 22) }
        func framed(_ name: String, _ x: Float, _ y: Float, _ w: Float, _ h: Float) {
            let b = Box(x - w / 2, y - h / 2, w, h)
            canvas.shape(b.grown(2), Ink.line, corner: 4)
            if let t = pictures.get(name) { canvas.picture(t, b) }
        }
        card(0, "Match three", "Slide a rune to line up three or more of its kind.") { x, y in for i in -1...1 { rune(2, x + Float(i) * 70, y) } }
        card(1, "Break the stone", "Matches crack the tiles beneath. Break them all.") { x, y in canvas.part(.slab, x - 43, y - 43, 86, 86) }
        card(2, "Feed the workers", "Broken tiles fall as blocks for them to build with.") { x, y in framed("carrying", x, y, 192, 94) }
        card(3, "Drop the keystones", "Clear the runes below until they fall out.") { x, y in
            canvas.part(.keystone, x - 63, y - 43, 86, 86)
            canvas.icon(.arrowDown, middle: [x + 53, y], size: 32, line: 2.4, .gold)
        }
        card(4, "Four in a row", "Makes a line rune. It clears a row and a column.") { x, y in
            shine(x, y)
            rune(0, x, y)
            canvas.icon(.arrowLeft, middle: [x - 64, y], size: 32, line: 2.4, .gold)
            canvas.icon(.arrowRight, middle: [x + 64, y], size: 32, line: 2.4, .gold)
        }
        card(5, "Five in a row", "Makes a star rune. It clears every rune of one kind.") { x, y in
            shine(x, y)
            rune(6, x, y)
        }
        card(6, "Wrath of Ra", "Use four special runes and Ra strikes nine tiles.") { x, y in framed("gems", x, y, 212, 48) }
        card(7, "Mind their patience", "When the gold sand is gone, the workers strike.") { x, y in framed("sand", x, y, 224, 17) }
        if canvas.button("done", "Got it", 110, y + 1066, .gold, isDefault: true, isCancel: true) { close() }
    }

    // MARK: Settings

    func uprightChoices() {
        var s = settings
        let y = canvas.window.middle.y - 576, x: Float = 84
        panel(.tallPanel, y)
        canvas.text("Settings", 60, y + 54, 500, size: 44, .cream, .middle, height: 1.1)
        func head(_ dy: Float, _ t: String) {
            canvas.text(t, x, y + dy, 452, size: 23, .gold)
            canvas.rule(x, y + dy + 34, 452, fades: .right)
        }
        func words(_ dy: Float, _ t: String, _ sub: String) {
            canvas.text(t, x, y + dy, 370, size: 26, .cream, height: 1.2)
            canvas.text(sub, x, y + dy + 31, 370, size: 20, .sand, height: 1.2)
        }
        func toggle(_ id: String, _ dy: Float, _ t: String, _ sub: String, _ on: inout Bool) {
            words(dy, t, sub)
            _ = canvas.toggle(id, t, x + 360, y + dy + (sub.isEmpty ? -6 : 2), &on)
        }
        func slider(_ id: String, _ dy: Float, _ t: String, _ v: inout Float) {
            words(dy, t, "")
            _ = canvas.slider(id, t, x + 132, y + dy - 6, &v)
        }
        head(118, "Sound")
        slider("music", 174, "Music", &s.music)
        slider("effects", 234, "Effects", &s.effects)
        head(300, "Play")
        toggle("hints", 354, "Hints", "Shows a move after a pause", &s.hints)
        #if os(iOS)
        toggle("taps", 430, "Vibration", "You feel the stone break", &s.taps)
        #else
        toggle("full", 430, "Full screen", "The game and nothing else", &s.isFullScreen)
        #endif
        toggle("shake", 506, "Screen shake", "", &s.shake)
        toggle("calm", 564, "Less motion", "Calmer camera and effects", &s.lessMotion)
        toggle("marks", 640, "Marks on runes", "Tells them apart without colour", &s.marks)
        head(722, "Picture")
        let isPhone = canvas.isTouched && canvas.window.w < 700, up: Float = isPhone ? 76 : 0
        if !isPhone { toggle("fast", 776, "Up to 120 frames a second", Quality.isHeld ? "In menus, levels keep a steady 60" : "Smoothest where the screen can do it", &s.isFast) }  // a phone always aims at 60
        toggle("hdr", 852 - up, "HDR light", "Brighter sun, gold and fire", &s.hasHDR)
        toggle("fine", 928 - up, "Highest detail", "Turn off to save battery", &s.isFinest)
        if s != settings { settings = s }
        let asks = screen != .play
        if asks, canvas.button("over", "Start over", 80, y + 1064, .small) { open(.startOver) }
        if canvas.button("done", "Done", asks ? 306 : 193, y + 1064, .goldSmall, isDefault: true, isCancel: true) { close() }
    }
}
