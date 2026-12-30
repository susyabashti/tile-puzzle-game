import Foundation
import GameCore
import Metal
import MetalKit
import QuartzCore
import simd

/// Foundation has a `Progress` too.
typealias Progress = GameCore.Progress

/// Leads from screen to screen: what the world does behind each of them, and what a level leaves behind when it is over.
/// What the screens look like is in Screens.swift.
final class Director {
    enum Screen: Equatable { case title, map, stages(Wonder), play, levelDone, wonderDone, journeyDone }
    /// What lies over a screen.
    enum Sheet { case paused, strike, help, settings, startOver }

    /// How many of the wonders can be built.
    static let ready = Wonders.book == nil ? 1 : Wonder.allCases.count

    let game: Game
    let canvas: Canvas
    let sound: Sound?
    let pictures: Pictures
    private(set) var screen = Screen.title
    private(set) var sheets: [Sheet] = []
    private(set) var progress: Progress
    var settings: Settings {
        didSet {
            guard settings != oldValue else { return }
            if keeps { Store.write(settings, "settings") }
            settle()
            if oldValue.isMuted, !settings.isMuted { sound?.play(.turnsOn) }
        }
    }
    /// The window does what the settings ask of it.
    var onSettings: ((Settings) -> Void)?
    var onQuit: (() -> Void)?
    /// Music or a podcast from another app goes on while one plays; the game's own music keeps out of its way.
    var isOtherSoundPlaying = false {
        didSet { if isOtherSoundPlaying != oldValue { sound?.musicVolume = isOtherSoundPlaying ? 0 : settings.music } }
    }
    /// How much of each edge belongs to the system, in points of the design.
    var edges = Edges()

    /// What a finished level brought in.
    struct Outcome {
        var number = 0
        var stone = 0
        var seconds = 0
        var isBest = false
        /// Built for the first time.
        var isNew = false
        var total: Int { stone + seconds * 100 }
    }
    var result = Outcome()

    private let keeps: Bool
    private let options: LaunchOptions
    // the change from one screen to the next
    private var pending: (() -> Void)?
    /// What the world has to catch up with while it is dark, stride by stride, so that hands and sounds are never kept waiting for it.
    /// Each call is one stride, and says whether there is more to do.
    private var chore: (() -> Bool)?
    private var isDark = false, leadsToMap = false
    private(set) var veil: Float = 1
    private(set) var shown: Float = 0
    // what eases along with it
    private(set) var dim: Float = 0
    private(set) var soft: Float = 0
    private(set) var hud: Float = 0
    var score: Float = 0
    /// The stage that is chosen on the screen of a wonder.
    var chosen = 0
    /// Where the journey map is cut off at the sides: what lies in the middle, and how fast it is being pushed along.
    var mapMiddle: Float = 0
    private var mapSpeed: Float = 0
    private var isRecorded = false

    /// `keeps` is false for tests and pictures, which neither read nor write what the player has saved.
    init(game: Game, canvas: Canvas, sound: Sound?, device: MTLDevice, options: LaunchOptions, keeps: Bool) {
        (self.game, self.canvas, self.sound, self.options, self.keeps) = (game, canvas, sound, options, keeps)
        pictures = Pictures(device)
        settings = keeps ? Store.read("settings", as: Settings.self) ?? Settings() : Settings()
        settings.isMuted = settings.isMuted || options.measure != nil  // still mixed, so that it costs the same
        progress = keeps ? Store.read("progress", as: Progress.self) ?? Progress() : Progress()
        game.sound = sound
        canvas.onTouch = { [weak self] in self?.answer($0) }
        settle()
    }

    private func settle() {
        game.board.hintsEnabled = settings.hints
        game.shakes = settings.shake
        game.isCalm = settings.lessMotion
        canvas.isStill = settings.lessMotion
        sound?.isMuted = settings.isMuted
        sound?.effects = settings.effects
        sound?.musicVolume = isOtherSoundPlaying ? 0 : settings.music
        onSettings?(settings)
    }
    private func save() { if keeps { Store.write(progress, "progress") } }

    // MARK: From screen to screen

    /// Fades out, does something, and fades in again; through darkness when the world changes as well.
    func turn(dark: Bool = false, toMap: Bool = false, _ then: @escaping () -> Void) {
        guard pending == nil, chore == nil else { return }
        pending = then
        (isDark, leadsToMap) = (dark, toMap)
    }
    func open(_ s: Sheet) {
        turn {
            self.sheets.append(s)
            self.sound?.play(.opens)
        }
    }
    func close() {
        turn {
            _ = self.sheets.popLast()
            self.sound?.play(.closes)
        }
    }

    func begin() {
        for p in Canvas.startsUpright ? Part.allUpright : Part.all { _ = canvas.kit.texture(p) }  // before anybody asks for them
        let first = options.number ?? progress.next
        if options.measure != nil, let wanted = options.screen {
            arrange(wanted)  // and it stays there, to see what a menu costs
        } else if options.startsInMenu {
            showTitle()
            DispatchQueue.main.asyncAfter(deadline: .now() + 8) { [self] in turn(dark: true) { self.showStages(Journey.wonder(of: first)) } }
            DispatchQueue.main.asyncAfter(deadline: .now() + 12) { [self] in turn(dark: true) { self.play(first) } }
        } else if options.measure != nil || options.number != nil || options.plays {
            play(first)
        } else {
            showTitle()
        }
    }

    /// The board plays by itself, far out of sight, so that the crew always has something to build behind the menu.
    func showTitle() {
        (screen, sheets) = (.title, [])
        if progress.isComplete, !progress.isCelebrated { canvas.kit.expect(.lastHeading(isUpright: canvas.isUpright)) }
        sound?.isAway = true
        game.runsItself = true
        game.autoplay = true
        game.heldHour = 0.07
        game.begin(Journey.wonder(of: min(progress.next, Journey.count - 1)).rawValue * Wonder.levels + 5)  // where the journey has got to
        game.look(at: .wonder(aside: 0.22))
        catchUp(strides: 18 * 30) { [game = self.game] in
            game.stride()
            return true
        }
    }
    func showMap() {
        (screen, sheets) = (progress.isComplete && !progress.isCelebrated ? .journeyDone : .map, [])
        sound?.isAway = true
        (mapMiddle, mapSpeed) = (Self.spots[progress.wonder.rawValue].x, 0)
    }
    func showStages(_ w: Wonder, stage: Int? = nil) {
        (screen, sheets) = (.stages(w), [])
        let first = w.rawValue * Wonder.levels, built = progress.stagesBuilt(of: w)
        chosen = stage ?? min(built, Wonder.levels - 1)
        game.runsItself = false
        game.autoplay = false
        game.heldHour = nil
        if progress.isBuilt(w) {
            game.showFinished(first, lap: progress.lap)
        } else {
            game.begin(first + built, lap: progress.lap)
            game.rest(hour: 0.30)
            game.showsNext = true
        }
        game.showsLevels = true
        game.look(at: .wonder(aside: 0.205))
        sound?.isAway = true
    }
    func play(_ number: Int) {
        (screen, sheets) = (.play, [])
        game.runsItself = options.measure != nil
        game.autoplay = options.plays
        game.thinks = options.thinks
        game.heldHour = options.hour
        game.begin(number, lap: progress.lap)
        game.look(at: .board)
        canvas.kit.forget(Part.isForTheDay)
        if game.site.isTopLayer { canvas.kit.expect(.heading(of: Journey.wonder(of: number), isUpright: canvas.isUpright)) }
        if number == Journey.count - 1 { canvas.kit.expect(.lastHeading(isUpright: canvas.isUpright)) }
        (hud, score, isRecorded) = (0, 0, false)
        sound?.isAway = false
        isAnnounced = false
    }
    func startOver() {
        progress = Progress()
        save()
        showTitle()
    }
    func setOutAgain() {
        progress.isCelebrated = true
        progress.setOutAgain()
        save()
        showMap()
    }
    func celebrated() {
        progress.isCelebrated = true
        save()
        showTitle()
    }
    /// Stops the game when the window loses the player's attention.
    func pause() {
        guard screen == .play, sheets.isEmpty, pending == nil, case .playing = game.phase, !game.autoplay else { return }
        sheets = [.paused]
        shown = 0
        listen(0)  // this may be the last thing that happens before the window is hidden
    }
    /// The crew has brought up what was still lying about: straight on to the celebration.
    func hurry() { turn(dark: true) { self.catchUp(strides: 120 * 30) { [game = self.game] in game.strideToEnd() } } }

    /// Call it only in the dark, which then lasts until this is done.
    private func catchUp(strides: Int, _ stride: @escaping () -> Bool) {
        var left = strides
        chore = {
            left -= 1
            return stride() && left > 0
        }
    }
    /// Does as much of it as fits into this time.
    private func work(for seconds: Double) {
        let end = CACurrentMediaTime() + seconds
        while let stride = chore, CACurrentMediaTime() < end { if !stride() { chore = nil } }
    }

    /// Where the player is, in a few words, for the diary.
    var whereabouts: String {
        let at = switch screen {
        case .play: "level \(game.number + 1), hour " + String(format: "%.2f", game.hour)
        default: "\(screen)"
        }
        return sheets.last.map { at + ", \($0)" } ?? at
    }
    var isPlaying: Bool { screen == .play && sheets.isEmpty && pending == nil && veil < 0.5 }
    /// A menu in front of the slowly moving world, or a level that stands still, with nothing coming or going.
    var isCalmMenu: Bool {
        guard pending == nil, veil <= 0, shown >= 1 else { return false }
        if screen == .play, sheets == [.paused] { return true }
        guard sheets.isEmpty else { return false }
        return switch screen {
        case .title, .stages, .levelDone, .wonderDone: true
        default: false
        }
    }
    private var isWorldMoving: Bool {
        switch screen {
        case .map, .journeyDone: false
        case .play: sheets.isEmpty || sheets.last == .strike
        default: true
        }
    }
    private var hidesWorld: Bool { screen == .map || screen == .journeyDone }

    // MARK: Every frame

    func frame(_ dt: Float, width: Int, height: Int) -> Scene {
        let calm = min(dt, 1 / 20), aspect = Float(width) / Float(height)
        turnPage(calm)
        if isWorldMoving, chore == nil { game.update(dt) }
        follow(calm)
        var s = game.scene(aspect: aspect)
        canvas.begin(width: width, height: height, calm)
        // the maps are large, and only seen on the way from one wonder to the next
        if hidesWorld || (pending != nil && leadsToMap) {
            pictures.expect(progress.isComplete && !progress.isCelebrated ? "map-night" : "map-day")
        } else {
            pictures.forget("map-day")
            pictures.forget("map-night")
        }
        if screen != .title { pictures.forget("logo") }
        if hidesWorld, sheets.isEmpty, mapBox.w > canvas.window.w + 1 { pushMap(calm) }
        write(s, isLive: pending == nil && shown > 0.4 && veil < 0.4)
        canvas.end()
        listen(calm)
        s.flats = canvas.flats
        s.soften = soft
        s.moment = isWorldMoving || soft < 1 ? nil : game.moment
        s.isHidden = hidesWorld || veil >= 1
        return s
    }

    /// The map follows the finger, and glides on when it is let go.
    private func pushMap(_ dt: Float) {
        guard dt > 0 else { return }
        if let d = canvas.drag() {
            mapMiddle -= d.x
            mapSpeed = mix(mapSpeed, -d.x / dt, 0.35)
        } else {
            mapMiddle += mapSpeed * dt
            mapSpeed *= canvas.isStill ? 0 : exp(-4 * dt)
        }
        let b = mapBox, k = b.w / Canvas.wide.x, half = canvas.window.w / k / 2, middle = clamp(mapMiddle, min(half, Canvas.wide.x / 2), max(Canvas.wide.x - half, Canvas.wide.x / 2))
        if middle != mapMiddle { (mapMiddle, mapSpeed) = (middle, 0) }
    }

    private func turnPage(_ dt: Float) {
        if let then = pending {
            shown = max(0, shown - dt / 0.14)
            if isDark { veil = min(1, veil + dt / 0.38) }
            if shown <= 0, !isDark || veil >= 1 {
                pending = nil
                then()
            }
        } else if chore != nil {
            veil = 1
            work(for: 0.010)
        } else {
            veil = max(0, veil - dt / 0.8)
            if veil < 0.5 { shown = min(1, shown + dt / 0.24) }
        }
        let top = sheets.last, isMenu = top != nil && top != .strike
        ease(&dim, to: isMenu ? 1 : 0, rate: 9, dt)
        ease(&soft, to: isMenu ? 1 : 0, rate: 9, dt)
        if soft < 0.004 { soft = 0 } else if isMenu, soft > 0.996 { soft = 1 }
        let isUp = if screen == .play, sheets.isEmpty, case .playing = game.phase { true } else { false }
        ease(&hud, to: isUp && veil < 0.3 ? 1 : 0, rate: 7, dt)
        score += (Float(game.board.score) - score) * (1 - exp(-9 * dt))
    }

    /// Keeps up with how the level goes.
    private func follow(_ dt: Float) {
        guard screen == .play, sheets.isEmpty, !game.runsItself else { return }
        switch game.phase {
        case .playing: break
        case .building: fly(.wonder(aside: game.site.isTopLayer ? 0 : -0.20), over: 3)
        case .cheering(let t):
            // when the whole wonder is done, step back and see it from its foot to its tip
            fly(game.site.isTopLayer ? .finished : .wonder(aside: -0.20), over: game.site.isTopLayer ? 5 : 3)
            record()
            let isSeen = game.site.isTopLayer ? t > 14 || (t > 8 && game.site.casing > 0.6) : t > 2.6
            if isSeen { turn { self.screen = self.game.site.isTopLayer ? .wonderDone : .levelDone } }
        case .striking(let t):
            fly(.crew, over: 2)
            if t > 2.4 {
                turn {
                    self.sheets = [.strike]
                    self.sound?.play(.opens)
                }
            }
        }
    }
    private func fly(_ v: Game.View, over seconds: Float) {
        guard game.view != v else { return }
        game.look(at: v, over: settings.lessMotion ? 0 : seconds)
    }
    private func record() {
        guard !isRecorded else { return }
        isRecorded = true
        let n = game.number
        result = Outcome(number: n, stone: game.board.score, seconds: game.secondsLeft, isNew: !progress.isBuilt(n))
        result.isBest = progress.finish(n, score: result.total)
        save()
    }

    // MARK: What is heard

    /// Buttons that lead back to where one came from.
    private static let waysBack: Set<String> = ["back", "done", "keep", "resume", "leave"]
    private func answer(_ touch: Canvas.Touch) {
        guard let sound else { return }
        switch touch {
        case .hover: sound.play(.hover)
        case .press(let id): sound.play(Self.waysBack.contains(id) ? .back : .press)
        case .turn(let isOn): sound.play(isOn ? .turnsOn : .turnsOff)
        case .slide(let id):
            sound.play(.tick)
            if id == "effects" { sound.play(.stoneFall, volume: 0.7, isNear: true) }  // so loud will it be
        }
    }
    /// Whether the call at the beginning of a level has been heard. It waits until there is something to see.
    private var isAnnounced = true
    private func listen(_ dt: Float) {
        guard let sound else { return }
        if !isAnnounced, screen == .play, veil < 0.6 {
            isAnnounced = true
            sound.play(.levelStart)
        }
        var s = game.surroundings
        switch screen {
        case .title, .map, .journeyDone: s.mood = .menu
        case .stages, .levelDone, .wonderDone: s.mood = .viewing
        case .play: if !sheets.isEmpty, sheets.last != .strike { s.mood = .paused }
        }
        sound.surroundings = s
        sound.update(dt)
    }

    // MARK: Pictures of every screen

    static let names = ["title", "map", "stages", "play", "wrath", "paused", "strike", "level-done", "wonder-done", "journey-done", "help", "settings"]

    /// Arranges a screen the way it would look some way into the game.
    /// "strike@3" is the strike after three seconds.
    func arrange(_ wanted: String) {
        let parts = wanted.split(separator: "@"), name = String(parts[0]), after = parts.count > 1 ? Float(parts[1]) : nil
        progress = Progress()
        let wonder = Wonder(rawValue: options.wonder) ?? .giza, first = wonder.rawValue * Wonder.levels
        func build(_ n: Int) { for i in 0..<n { progress.finish(i, score: 41_000 + i * 1_370) } }
        func settled() {
            work(for: .infinity)
            (veil, shown, pending) = (0, 1, nil)
            let isMenu = !sheets.isEmpty && sheets.last != .strike
            (dim, soft) = isMenu ? (1, 1) : (0, 0)
            hud = screen == .play && sheets.isEmpty ? 1 : 0
            score = Float(game.board.score)
        }
        func playFor(_ seconds: Float, _ n: Int) {
            play(n)
            game.autoplay = true
            game.skip(seconds)
        }
        build(first + 2)
        switch name {
        case "title": showTitle()
        case "map": showMap()
        case "stages": showStages(wonder)
        case "play": playFor(after ?? 16, first + 2)
        case "wrath":
            playFor(9, first + 2)
            game.board.setCharge(4)
            game.skip(after ?? 1.3)
        case "paused":
            playFor(12, first + 2)
            sheets = [.paused]
        case "strike":
            playFor(10, first + 2)
            game.autoplay = false
            game.loseHeart()
            game.look(at: .crew)
            game.skip(after ?? 6.5)
            sheets = after ?? 6.5 > 2.4 ? [.strike] : []
        case "level-done", "wonder-done":
            if name == "wonder-done" { build(first + 6) }
            play(first + (name == "wonder-done" ? 6 : 2))
            game.look(at: name == "wonder-done" ? .finished : .wonder(aside: -0.20))
            game.playToEnd()
            record()
            game.skip(after ?? (name == "wonder-done" ? 12 : 4))
            screen = name == "wonder-done" ? .wonderDone : .levelDone
        case "journey-done":
            build(Journey.count)
            showMap()
        case "help", "settings":
            showTitle()
            sheets = [name == "help" ? .help : .settings]
        default: break
        }
        settled()
    }
}

/// Finished pictures that come with the app.
final class Pictures {
    private let loader: MTKTextureLoader
    private var done: [String: MTLTexture] = [:]
    private var coming: Set<String> = []
    private static let onChip = NSNumber(value: MTLStorageMode.private.rawValue)
    /// Photographs are unpacked. The logo comes ready for the graphics chip, in all its sizes: see Tools/logo.
    private static let kinds: [(name: String, options: [MTKTextureLoader.Option: Any])] = [
        ("jpg", [.SRGB: true, .generateMipmaps: true, .textureStorageMode: onChip]), ("ktx", [.textureStorageMode: onChip]),
    ]
    init(_ device: MTLDevice) { loader = MTKTextureLoader(device: device) }

    private static func find(_ name: String) -> (url: URL, options: [MTKTextureLoader.Option: Any])? {
        for k in kinds {
            if let u = Bundle.main.url(forResource: name, withExtension: k.name) ?? Bundle.main.url(forResource: name, withExtension: k.name, subdirectory: "Pictures") { return (u, k.options) }
        }
        return nil
    }
    func get(_ name: String) -> MTLTexture? {
        if let t = done[name] { return t }
        coming.remove(name)
        guard let file = Self.find(name), let t = try? loader.newTexture(URL: file.url, options: file.options) else { return nil }
        done[name] = t
        return t
    }
    /// Reads pictures beside everything else, so that they are there when somebody asks for them.
    func expect(_ name: String) {
        guard done[name] == nil, coming.insert(name).inserted, let file = Self.find(name) else { return }
        loader.newTexture(URL: file.url, options: file.options) { [weak self] t, _ in
            DispatchQueue.main.async {
                guard let self, self.coming.remove(name) != nil, let t else { return }
                self.done[name] = t
            }
        }
    }
    func forget(_ name: String) {
        coming.remove(name)
        done[name] = nil
    }
}
