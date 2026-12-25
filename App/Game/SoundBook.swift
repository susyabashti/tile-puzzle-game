import GameCore

/// Every sound of `Tools/sounds/CATALOGUE.md`: its file, where in the mix it belongs, and what happens when many come at once.
extension Sound {
    enum Name: Int, CaseIterable {
        case crack, shatter, rubble, pebble, stoneFall, stoneSet, lift, boulder, keystoneFree, chisel, slide, refuse, land, shuffle, bodyFall, step, creak
        case matchSun, matchEye, matchScarab, matchAnkh, matchLotus, matchMoon, flourish
        case popSun, popEye, popScarab, popAnkh, popLotus, popMoon
        case born, bornStar, beam, star, arc, gem1, gem2, gem3, gem4, wrath, bolt, lastTile, hint
        case levelStart, levelClear, capstone, wonderDone, warning, walkout
        case press, back, hover, opens, closes, turnsOn, turnsOff, tick
        case cheer, cheerBig, gasp, grumble, effort

        /// The burst when runes of one kind meet, in the voice of that kind. A star that meets a star is as bright as the sun.
        static func match(_ kind: RuneKind) -> Name { (kind.isPlain ? Name(rawValue: Name.matchSun.rawValue + kind.rawValue) : nil) ?? .matchSun }
        /// What one kind of rune adds as it bursts.
        static func pop(_ kind: RuneKind) -> Name? { kind.isPlain ? Name(rawValue: Name.popSun.rawValue + kind.rawValue) : nil }
        /// The ruby that has just filled up, 1 to 4.
        static func gem(_ n: Int) -> Name { Name(rawValue: Name.gem1.rawValue + min(max(n, 1), 4) - 1) ?? .gem1 }
    }

    /// Sounds that are made louder and softer together.
    enum Bus: Int, CaseIterable {
        case stone, magic, crew, air, interface, stingers, music

        /// How many of its sounds can be heard at once.
        var voices: Int {
            switch self {
            case .stone: 16
            case .magic: 22
            case .crew: 10
            case .interface: 4
            case .stingers: 3
            case .air, .music: 0
            }
        }
        /// How much of it goes through the hall of the temple. Stingers and music bring their own.
        var echo: Float {
            switch self {
            case .stone: 0.20
            case .magic: 0.26
            case .crew: 0.24
            case .air, .interface, .stingers, .music: 0
            }
        }
    }

    /// What to do when a sound is wanted again before it is over.
    enum Manner {
        /// Each is played as it comes.
        case single
        /// Several at once are one, a little louder.
        case merges
        /// Several at once roll: the first is heard at once, and the others follow closely, softer and softer.
        case rolls
        /// Only the first of a burst, and one more when the burst is big.
        case sparse
    }

    /// How far the music, and the air with the crew, step back for something big, in dB, and how many seconds they take to come back.
    struct Dip {
        let music: Float
        let rest: Float
        let release: Float
    }

    /// What every further step of a chain adds, in dB: to the sound itself, and to the room that the music makes for it.
    struct Growth {
        var level: Float = 0
        var music: Float = 0
    }

    struct Entry {
        let file: String
        let bus: Bus
        /// Its loudest moment in LUFS. The softer it is, the sooner it makes room for others.
        let level: Float
        var manner = Manner.single
        /// It has a pitch that fits the music, and keeps it.
        var isTuned = false
        /// How many a second are enough. None: as many as there are.
        var most: Float = 0
        var dip: Dip?
        var growth = Growth()

        /// How many may come at once after a quiet moment.
        var reserve: Float { max(3, most * 0.4) }
        /// How many within a few seconds nobody minds. After that it gets softer.
        var ease: Float { max(5, most * 1.5) }
        /// How much its level may stray to either side, in dB.
        var stray: Float { bus == .stingers ? 0 : isTuned ? 0.5 : 1.5 }
    }

    /// A match and the stone that breaks under it are two layers of one blow, and equally strong. With every step of a chain it grows, and the music makes more room.
    private static func match(_ kind: String) -> Entry {
        Entry(
            file: "match_" + kind, bus: .magic, level: -17.5, manner: .merges, isTuned: true, dip: Dip(music: 2.2, rest: 0, release: 0.35), growth: Growth(level: 0.2, music: 0.3))
    }

    static func entry(_ n: Name) -> Entry {
        switch n {
        case .crack: Entry(file: "crack", bus: .stone, level: -20, manner: .rolls)
        case .shatter: Entry(file: "break", bus: .stone, level: -18, manner: .rolls)
        case .rubble: Entry(file: "rubble", bus: .stone, level: -24)
        case .pebble: Entry(file: "pebble", bus: .stone, level: -33, manner: .rolls, most: 14)
        case .stoneFall: Entry(file: "stone_fall", bus: .stone, level: -22, manner: .rolls, most: 12)
        case .boulder: Entry(file: "boulder", bus: .stone, level: -17, manner: .merges, dip: Dip(music: 5, rest: 3, release: 0.5))
        case .keystoneFree: Entry(file: "keystone_free", bus: .stone, level: -19, manner: .merges)
        case .slide: Entry(file: "slide", bus: .stone, level: -29)
        case .refuse: Entry(file: "refuse", bus: .stone, level: -27)
        case .land: Entry(file: "land", bus: .stone, level: -33, manner: .rolls, most: 16)
        case .shuffle: Entry(file: "shuffle", bus: .stone, level: -22)

        case .stoneSet: Entry(file: "stone_set", bus: .crew, level: -28, manner: .rolls, most: 6)
        case .lift: Entry(file: "lift", bus: .crew, level: -34, manner: .rolls, most: 5)
        case .chisel: Entry(file: "chisel", bus: .crew, level: -34, most: 6)
        case .bodyFall: Entry(file: "body_fall", bus: .crew, level: -28)
        case .step: Entry(file: "step", bus: .crew, level: -41, most: 5)
        case .creak: Entry(file: "creak", bus: .crew, level: -36)
        case .cheer: Entry(file: "cheer", bus: .crew, level: -27, manner: .merges)
        case .cheerBig: Entry(file: "cheer_big", bus: .crew, level: -20, manner: .merges)
        case .gasp: Entry(file: "gasp", bus: .crew, level: -33, manner: .merges)
        case .grumble: Entry(file: "grumble", bus: .crew, level: -31, manner: .merges)
        case .effort: Entry(file: "effort", bus: .crew, level: -38, most: 3)

        case .matchSun: match("sun")
        case .matchEye: match("eye")
        case .matchScarab: match("scarab")
        case .matchAnkh: match("ankh")
        case .matchLotus: match("lotus")
        case .matchMoon: match("moon")
        case .flourish: Entry(file: "flourish", bus: .magic, level: -19, manner: .merges, isTuned: true, dip: Dip(music: 3.5, rest: 0, release: 0.4))
        case .popSun: Entry(file: "pop_sun", bus: .magic, level: -21, manner: .sparse, isTuned: true)
        case .popEye: Entry(file: "pop_eye", bus: .magic, level: -21, manner: .sparse, isTuned: true)
        case .popScarab: Entry(file: "pop_scarab", bus: .magic, level: -21, manner: .sparse, isTuned: true)
        case .popAnkh: Entry(file: "pop_ankh", bus: .magic, level: -21, manner: .sparse, isTuned: true)
        case .popLotus: Entry(file: "pop_lotus", bus: .magic, level: -21, manner: .sparse, isTuned: true)
        case .popMoon: Entry(file: "pop_moon", bus: .magic, level: -21, manner: .sparse, isTuned: true)
        case .born: Entry(file: "born", bus: .magic, level: -19, manner: .merges, isTuned: true)
        case .bornStar: Entry(file: "born_star", bus: .magic, level: -17, manner: .merges, isTuned: true, dip: Dip(music: 5, rest: 2, release: 0.6))
        case .beam: Entry(file: "beam", bus: .magic, level: -14, manner: .merges, dip: Dip(music: 6, rest: 4, release: 0.6))
        case .star: Entry(file: "star", bus: .magic, level: -14, manner: .merges, isTuned: true, dip: Dip(music: 7, rest: 5, release: 0.8))
        case .arc: Entry(file: "arc", bus: .magic, level: -26, isTuned: true, most: 40)  // up to sixteen at once
        case .gem1, .gem2, .gem3, .gem4: Entry(file: "gem_\(n.rawValue - Name.gem1.rawValue + 1)", bus: .magic, level: -21, manner: .merges, isTuned: true)
        case .wrath: Entry(file: "wrath", bus: .magic, level: -12, manner: .merges, isTuned: true, dip: Dip(music: 9, rest: 6, release: 0.9))
        case .bolt: Entry(file: "bolt", bus: .magic, level: -19)
        case .lastTile: Entry(file: "last_tile", bus: .magic, level: -16, manner: .merges, isTuned: true, dip: Dip(music: 7, rest: 5, release: 0.9))
        case .hint: Entry(file: "hint", bus: .magic, level: -30, manner: .merges, isTuned: true)

        case .levelStart: Entry(file: "level_start", bus: .stingers, level: -23, manner: .merges, isTuned: true, dip: Dip(music: 5, rest: 3, release: 0.8))
        case .levelClear: Entry(file: "level_clear", bus: .stingers, level: -16, manner: .merges, isTuned: true, dip: Dip(music: 9, rest: 4, release: 0.9))
        case .capstone: Entry(file: "capstone", bus: .stingers, level: -17, manner: .merges, isTuned: true, dip: Dip(music: 8, rest: 5, release: 0.9))
        case .wonderDone: Entry(file: "wonder_done", bus: .stingers, level: -14, manner: .merges, isTuned: true, dip: Dip(music: 9, rest: 3, release: 0.9))
        case .warning: Entry(file: "warning", bus: .stingers, level: -20, manner: .merges, isTuned: true, dip: Dip(music: 6, rest: 4, release: 0.6))
        case .walkout: Entry(file: "walkout", bus: .stingers, level: -16, manner: .merges, isTuned: true, dip: Dip(music: 9, rest: 6, release: 0.9))

        case .press: Entry(file: "ui_press", bus: .interface, level: -31)
        case .back: Entry(file: "ui_back", bus: .interface, level: -32)
        case .hover: Entry(file: "ui_hover", bus: .interface, level: -44, most: 8)
        case .opens: Entry(file: "ui_open", bus: .interface, level: -31)
        case .closes: Entry(file: "ui_close", bus: .interface, level: -31)
        case .turnsOn: Entry(file: "ui_on", bus: .interface, level: -31)
        case .turnsOff: Entry(file: "ui_off", bus: .interface, level: -31)
        case .tick: Entry(file: "ui_tick", bus: .interface, level: -36, most: 14)
        }
    }

    /// Sounds that go round and round.
    enum Loop: Int, CaseIterable {
        case day, night, river, sea, town, fire, wheel, protest, tension

        var file: String {
            switch self {
            case .day: "air_day"
            case .night: "air_night"
            case .river: "river"
            case .sea: "sea"
            case .town: "town"
            case .fire: "fire"
            case .wheel: "wheel"
            case .protest: "protest"
            case .tension: "tension"
            }
        }
        var bus: Bus {
            switch self {
            case .protest: .crew
            case .tension: .music
            default: .air
            }
        }
        /// How many seconds it takes to come up, or to go.
        var pace: Float {
            switch self {
            case .wheel: 0.5
            case .protest: 1.2
            case .tension: 1.5
            default: 3
            }
        }
    }
}
