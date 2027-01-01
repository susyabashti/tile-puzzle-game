import Foundation

/// The seven wonders, in the order they are built.
public enum Wonder: Int, CaseIterable, Codable, Sendable {
    case giza, babylon, ephesus, olympia, halicarnassus, rhodes, alexandria

    public static let levels = 7

    public var place: String {
        ["Giza", "Babylon", "Ephesus", "Olympia", "Halicarnassus", "Rhodes", "Alexandria"][rawValue]
    }
    public var name: String {
        [
            "The Great Pyramid of Giza", "The Hanging Gardens of Babylon", "The Temple of Artemis at Ephesus", "The Statue of Zeus at Olympia",
            "The Mausoleum at Halicarnassus", "The Colossus of Rhodes", "The Lighthouse of Alexandria",
        ][rawValue]
    }
    /// For big letters.
    public var title: String {
        ["The Great Pyramid", "The Hanging Gardens", "The Temple of Artemis", "The Statue of Zeus", "The Mausoleum", "The Colossus", "The Lighthouse"][rawValue]
    }
    /// What each level adds to it.
    public var stages: [Stage] {
        let s: [String] = [
            ["The foundation", "The first courses+", "The queen\u{2019}s chamber", "The grand gallery", "The king\u{2019}s chamber", "The upper courses+", "The golden capstone"],
            ["The lower vaults+", "The first terrace", "The great gate", "The second terrace", "The golden roof", "The waterfalls+", "The hanging gardens+"],
            ["The marble steps+", "The front columns+", "The goddess Artemis", "The side columns+", "The long beams+", "The pediment", "The golden ornaments+"],
            ["The temple floor", "The marble columns+", "The temple walls+", "The cedar throne", "The golden backrest", "The ivory Zeus", "The thunderbolt"],
            ["The marble court", "The golden gate", "The battle frieze", "The colonnade", "The stepped roof", "The great statues+", "The golden chariot"],
            ["The harbour mole", "The marble drum", "The beacons+", "The bronze legs+", "The golden body", "The mighty arms+", "The crown of rays"],
            ["The harbour rock", "The fortress", "The long ramp", "The square tower", "The octagon", "The great fire", "The golden dome"],
        ][rawValue]
        return s.map { $0.hasSuffix("+") ? Stage(name: String($0.dropLast()), isPlural: true) : Stage(name: $0, isPlural: false) }
    }
    public struct Stage: Sendable {
        public let name: String
        let isPlural: Bool
        public var whenBuilt: String { name + (isPlural ? " are built" : " is built") }
    }
    public var next: Wonder? { Wonder(rawValue: rawValue + 1) }
}

/// Forty-nine levels, and how hard each of them is.
public enum Journey {
    public static let count = Wonder.allCases.count * Wonder.levels

    public static func wonder(of level: Int) -> Wonder { Wonder(rawValue: min(max(level / Wonder.levels, 0), 6))! }

    /// `lap` 0 is the first journey. Whoever has built everything sets out again, to harder boards and less patient workers.
    public static func level(_ index: Int, lap: Int = 0) -> Level {
        let i = min(max(index, 0), count - 1), plan = plans[i]
        var level = Level(
            rows: plan.rows.split(separator: " ").map(String.init), keystones: plan.keystones.map { (column: $0.0, row: $0.1) },
            patience: patience[min(max(lap, 0), 1)][i], seed: UInt64(i + 1) &* 7_919)
        guard lap > 0 else { return level }
        var dice = Dice(seed: UInt64(i + 1) &* 104_729)
        let more: Float = min(0.25 + 0.15 * Float(lap), 0.7)
        for r in 0..<Board.size { for c in 0..<Board.size where level.tiles[r][c] == 1 && dice.unit() < more { level.tiles[r][c] = 2 } }
        let free = (0..<Board.size).filter { c in !plan.keystones.contains { $0.0 == c } }
        level.keystones.append((column: free[dice.below(free.count)], row: 7))
        level.patience *= powf(0.92, Float(lap - 1))
        level.grace *= 0.72
        return level
    }

    /// Seconds the workers wait, on the first journey and on the second. Measured: TuningTests plays every level 24 times. A person needs
    /// about a quarter more moves than that, and some three seconds to find each one. Every broken tile and every keystone buys time, and
    /// what is left to spare shrinks from three quarters at Giza to a sixth at Alexandria. The second journey never gives more than nine tenths of the first.
    private static let patience: [[Float]] = [
        [
            165, 200, 195, 225, 165, 240, 155,
            215, 265, 230, 170, 215, 270, 215,
            205, 210, 170, 210, 235, 205, 175,
            195, 165, 195, 145, 200, 180, 125,
            180, 225, 175, 175, 180, 155, 100,
            155, 175, 160, 140, 145, 100, 100,
            105, 150, 100, 105, 100, 115, 105,
        ],
        [
            145, 145, 170, 200, 145, 180, 135,
            190, 190, 170, 150, 170, 150, 145,
            140, 155, 150, 155, 115, 175, 140,
            160, 140, 175, 130, 145, 160, 95,
            130, 140, 130, 115, 125, 130, 90,
            135, 115, 115, 120, 115, 90, 90,
            90, 135, 90, 90, 85, 85, 90,
        ],
    ]

    /// Stone under each cell, rows from the top down: `#` is one layer, `@` two, `.` none. Keystones are (column, row from the bottom).
    private static let plans: [(rows: String, keystones: [(Int, Int)])] = [
        // Giza: steps and pyramids
        ("........ ........ ........ ........ ........ ..####.. .######. .######.", [(3, 5)]),
        ("........ ........ ........ ...##... ..####.. .######. .######. ########", [(2, 6)]),
        ("........ ........ ...##... ..####.. ..####.. .######. ######## ########", [(2, 6), (5, 7)]),
        ("........ ##....## ##....## ##.##.## ##.##.## ##.##.## ######## ########", [(3, 6), (4, 7)]),
        ("...##... ..####.. ..#..#.. .##..##. .##..##. ##.##.## ######## ########", [(2, 6), (5, 6)]),
        ("........ .######. ######## ##....## ##.##.## ##.##.## ######## .######.", [(1, 6), (6, 7)]),
        ("...##... ..####.. ..####.. .######. .######. ######## ######## ########", [(3, 6), (4, 7), (1, 7)]),
        // Babylon: terraces and hanging vines
        ("........ ######## #..##..# #..##..# ...##... ..####.. .######. ########", [(3, 6), (6, 7)]),
        ("#.#.#.#. #.#.#.#. ######## .#.#.#.# .#.#.#.# ######## ######## ........", [(2, 6), (5, 7)]),
        ("######.. ######.. ..####.. ..###### ....#### ....#### ######## ########", [(1, 6), (6, 7)]),
        ("##....## ###..### .######. ..####.. ..####.. .######. ######## ##.##.##", [(3, 6), (4, 7)]),
        ("######## #......# #.####.# #.#..#.# #.#..#.# #.####.# #......# ########", [(2, 6), (5, 6), (3, 7)]),
        ("..####.. .######. ###..### ##....## ##....## ###..### ######## ..####..", [(1, 6), (6, 6), (4, 7)]),
        ("#..##..# ######## ######## ..####.. ..####.. ######## ######## #..##..#", [(1, 7), (3, 6), (6, 7)]),
        // Ephesus: columns and pediments
        ("...##... .######. ######## #.#..#.# #.#..#.# #.#..#.# ######## ########", [(3, 6), (4, 7)]),
        ("######## ######## ##.##.## ##.##.## ##.##.## ##.##.## ######## ........", [(2, 6), (5, 7)]),
        ("..#..#.. .######. .######. ######## ######## .######. .######. ..#..#..", [(1, 6), (6, 7)]),
        ("##....## ######## ##.##.## ##.##.## ######## ##....## ######## ##....##", [(3, 7), (4, 6), (0, 7)]),
        ("...##... ..####.. .######. ###..### ###..### .######. ######## ########", [(2, 7), (5, 7), (3, 6)]),
        ("######## #.####.# #.####.# ##.##.## ##.##.## #.####.# #.####.# ########", [(1, 7), (6, 7), (4, 6)]),
        ("..####.. ######## ######## ##.##.## ##.##.## ######## ######## ########", [(0, 6), (7, 6), (3, 7)]),
        // Olympia: the throne, and the first doubled stones
        ("...##... ..####.. ..####.. .##@@##. .##@@##. ######## ######## ########", [(2, 7), (5, 7)]),
        ("#......# ##....## ###..### ##@@@@## ##@@@@## ###..### ######## ########", [(3, 7), (4, 6)]),
        (".##..##. ######## ##@##@## .######. ..#@@#.. .######. ######## ########", [(1, 7), (6, 7), (3, 6)]),
        ("######## #@@@@@@# #@....@# #@.##.@# #@.##.@# #@....@# #@@@@@@# ########", [(3, 7), (4, 7)]),
        ("..####.. .#@##@#. ######## ##@@@@## ######## .######. ..@@@@.. ..@@@@..", [(2, 6), (5, 6), (0, 6)]),
        ("@@....@@ @@@..@@@ .@@##@@. ..####.. ..####.. .@@##@@. @@@..@@@ @@....@@", [(1, 7), (6, 7), (3, 6)]),
        ("..@@@@.. .######. ##@@@@## ##@@@@## ######## ######## ######## @@@@@@@@", [(2, 7), (5, 7), (0, 6)]),
        // Halicarnassus: tiers of a tomb
        ("...@@... ..@##@.. .@####@. @######@ #.#..#.# #.#..#.# ######## @@@@@@@@", [(3, 7), (4, 6)]),
        ("@@@@@@@@ @......@ ######## #.#..#.# #.#..#.# ######## @......@ @@@@@@@@", [(2, 7), (5, 7), (3, 6)]),
        ("@.@..@.@ ######## .#@@@@#. .#@..@#. .#@..@#. .#@@@@#. ######## @.@..@.@", [(1, 6), (6, 6), (4, 7)]),
        ("..####.. .#@@@@#. #@@..@@# #@....@# #@....@# #@@..@@# .#@@@@#. ..####..", [(3, 7), (4, 7), (1, 6)]),
        ("@@@@.... @##@.... @##@@@@. @@@@##@. .@##@@@@ .@@@@##@ ....@##@ ....@@@@", [(1, 7), (2, 6), (6, 4)]),
        ("#@#@#@#@ @#@#@#@# #@#..@#@ @#....@# #@....#@ @#@..#@# #@#@#@#@ @#@#@#@#", [(1, 7), (3, 7), (6, 6)]),
        ("...@@... ..@@@@.. .@@##@@. @@####@@ @@####@@ ######## @@@@@@@@ @@@@@@@@", [(2, 7), (4, 7), (6, 6)]),
        // Rhodes: the harbour and the giant
        ("...@@... ...@@... .######. #.@@@@.# ..@@@@.. ..@..@.. .@@..@@. @@@..@@@", [(3, 7), (4, 6), (2, 6)]),
        ("@@....@@ @##..##@ .@####@. ######## ######## .@####@. @##..##@ @@....@@", [(1, 7), (6, 7), (3, 6)]),
        ("#..@@..# ##@@@@## .@@..@@. @@.##.@@ @@.##.@@ .@@..@@. ##@@@@## #..@@..#", [(2, 7), (5, 7), (3, 6)]),
        ("@@@@@@@@ #......# #.@@@@.# #.@##@.# #.@##@.# #.@@@@.# #......# @@@@@@@@", [(1, 7), (3, 7), (6, 7)]),
        (".@@..@@. @@@@@@@@ @@####@@ .@####@. ..@##@.. ..@##@.. ...@@... ...@@...", [(1, 6), (3, 7), (6, 6)]),
        ("@#@##@#@ @#@##@#@ @#@##@#@ @@@##@@@ ..@@@@.. @@@@@@@@ ##....## @@@@@@@@", [(0, 7), (3, 6), (7, 7), (4, 7)]),
        ("..@@@@.. ..@@@@.. @@@##@@@ @@####@@ .@@##@@. .@@..@@. @@@..@@@ @@@@@@@@", [(1, 7), (3, 7), (5, 6), (6, 7)]),
        // Alexandria: the tower of light
        ("...@@... ..@@@@.. ...##... ...##... ..@##@.. ..####.. .@@##@@. @@@@@@@@", [(3, 7), (4, 6), (2, 7)]),
        ("@..@@..@ .@.@@.@. ..@@@@.. @@@##@@@ @@@##@@@ ..@@@@.. .@.@@.@. @..@@..@", [(1, 7), (3, 7), (6, 7)]),
        ("@@@@@@@@ @@....@@ @.@@@@.@ @.@##@.@ @.@##@.@ @.@@@@.@ @@....@@ @@@@@@@@", [(2, 7), (5, 7), (4, 6)]),
        ("##@@@@## #@@..@@# @@.##.@@ @.#@@#.@ @.#@@#.@ @@.##.@@ #@@..@@# ##@@@@##", [(1, 7), (4, 7), (6, 6), (3, 6)]),
        ("...@@... ..@@@@.. ..@##@.. .@@##@@. .@####@. @@####@@ @@@##@@@ @@@@@@@@", [(0, 6), (2, 7), (5, 7), (7, 6)]),
        ("@@@##@@@ @##@@##@ @#@@@@#@ #@@..@@# #@@..@@# @#@@@@#@ @##@@##@ @@@##@@@", [(1, 7), (3, 7), (4, 6), (6, 7)]),
        ("@@@@@@@@ @@@@@@@@ @@@##@@@ @@####@@ @@####@@ @@@##@@@ @@@@@@@@ @@@@@@@@", [(1, 7), (3, 7), (4, 7), (6, 7)]),
    ]
}

/// How far the player has come. Kept between games.
public struct Progress: Codable, Equatable, Sendable {
    /// 0 on the first journey; one more for each time all seven wonders have been built.
    public private(set) var lap = 0
    /// How many levels of this journey are built.
    public private(set) var built = 0
    private var best: [Int: Int] = [:]
    /// Whether the end of the journey has been celebrated.
    public var isCelebrated = false

    public init() {}

    public var isFresh: Bool { lap == 0 && built == 0 }
    public var isComplete: Bool { built >= Journey.count }
    /// The level to play next.
    public var next: Int { min(built, Journey.count - 1) }
    public var wonder: Wonder { Journey.wonder(of: next) }

    public func isOpen(_ level: Int) -> Bool { level >= 0 && level < Journey.count && level <= built }
    public func isBuilt(_ level: Int) -> Bool { level < built }
    public func isBuilt(_ wonder: Wonder) -> Bool { built >= (wonder.rawValue + 1) * Wonder.levels }
    /// How many of its seven levels stand.
    public func stagesBuilt(of wonder: Wonder) -> Int { min(max(built - wonder.rawValue * Wonder.levels, 0), Wonder.levels) }
    public func best(_ level: Int) -> Int? { best[lap * Journey.count + level] }
    public func points(for wonder: Wonder) -> Int { (0..<Wonder.levels).reduce(0) { $0 + (best(wonder.rawValue * Wonder.levels + $1) ?? 0) } }
    public var points: Int { (0..<Journey.count).reduce(0) { $0 + (best($1) ?? 0) } }

    /// Returns whether this was the best score so far.
    @discardableResult public mutating func finish(_ level: Int, score: Int) -> Bool {
        if level == built { built += 1 }
        let key = lap * Journey.count + level, isBest = score > best[key] ?? 0
        if isBest { best[key] = score }
        return isBest
    }
    /// The same seven wonders again, harder.
    public mutating func setOutAgain() {
        guard isComplete else { return }
        lap += 1
        built = 0
        isCelebrated = false
    }
}
