import Foundation

/// Things that happened on the board, for the world, the effects and the sound to answer.
public enum BoardEvent {
    case swapped
    case refused
    /// `runes` is how many of one kind came together, or 2 when a star was used on that kind.
    case matched(kind: RuneKind, combo: Int, runes: Int)
    /// A match that fell into place by itself: the second or a later one of a chain.
    case chained(combo: Int, at: SIMD2<Float>)
    case popped(kind: RuneKind, at: SIMD2<Float>, combo: Int)
    case tileBroken(column: Int, row: Int, finished: Bool, last: Bool)
    case bareMatch(at: SIMD2<Float>)
    case born(kind: RuneKind, at: SIMD2<Float>)
    case landed(kind: RuneKind, at: SIMD2<Float>, speed: Float)
    case beam(kind: RuneKind, at: SIMD2<Float>)
    case arc(kind: RuneKind, from: SIMD2<Float>, to: SIMD2<Float>)
    case wrath
    case struck(at: SIMD2<Float>)
    case keystoneOut(seed: Float, at: SIMD2<Float>, speed: Float)
    case redrawn
    case cleared
}

/// The rules and the motion of the board. A turn ends when the last rune has landed and the last chain has run out; only then
/// can the next two runes be swapped.
public final class Board {
    public static let size = 8
    private let n = Board.size

    public private(set) var grid: [[Rune?]]
    public private(set) var layers: [[Int]]
    public private(set) var time: Float = 0
    public private(set) var score = 0
    public private(set) var charge = 0
    public private(set) var keystonesTotal = 0
    public private(set) var keystonesOut = 0
    public private(set) var tilesTotal = 0
    public private(set) var isCleared = false
    public private(set) var hint: (Rune, Rune)?
    public var isLocked = false
    public var hovered: Rune?
    public var selected: Rune?
    public var hintsEnabled = true

    private var events: [BoardEvent] = []
    private var dice: Dice
    private var nextID = 0
    private var idle: Float = 0
    private var dirty = true
    private var wrathAt: [(time: Float, column: Int, row: Int)] = []

    private struct Swap {
        let a, b: Rune
        let fromA, fromB: SIMD2<Float>
        var progress: Float
        var speed: Float
        var goal: Float
        var accepted: Bool
        var isDrag: Bool
    }
    private var swaps: [Swap] = []

    public init(level: Level) {
        dice = Dice(seed: level.seed)
        grid = Array(repeating: Array(repeating: nil, count: n), count: n)
        layers = Array(repeating: Array(repeating: 0, count: n), count: n)
        deal(level)
    }

    // MARK: Setting up

    public func deal(_ level: Level) {
        dice = Dice(seed: level.seed)
        // left to run on, it would get coarser and coarser and stand still after a day
        time = 0
        swaps = []
        births = []
        wrathAt = []
        events = []
        hint = nil
        selected = nil
        hovered = nil
        isCleared = false
        score = 0
        charge = 0
        keystonesOut = 0
        keystonesTotal = level.keystones.count
        for c in 0..<n { for r in 0..<n { layers[c][r] = level.tiles[n - 1 - r][c] } }
        tilesTotal = layers.joined().reduce(0, +)
        repeat {
            for c in 0..<n { for r in 0..<n { grid[c][r] = nil } }
            for c in 0..<n {
                for r in 0..<n {
                    let isKey = level.keystones.contains { $0.column == c && $0.row == r }
                    grid[c][r] = make(isKey ? .keystone : freshKind(c, r), column: c, row: r, y: Float(r))
                }
            }
        } while possibleMove() == nil
        for c in 0..<n {  // the runes rain in, column by column
            for r in 0..<n {
                guard let rune = grid[c][r] else { continue }
                rune.y = Float(r) + Float(n) + 1 + Float(r) * 0.35
                rune.state = .falling
                rune.delay = 0.035 * Float(c) + 0.02 * Float(r) + 0.05
            }
        }
        dirty = true
    }

    private func make(_ kind: RuneKind, column: Int, row: Int, y: Float) -> Rune {
        nextID += 1
        return Rune(id: nextID, kind: kind, column: column, row: row, y: y, seed: dice.unit())
    }

    private func freshKind(_ c: Int, _ r: Int) -> RuneKind {
        while true {
            let k = RuneKind.plain[dice.below(6)]
            if c > 1, grid[c - 1][r]?.kind == k, grid[c - 2][r]?.kind == k { continue }
            if r > 1, grid[c][r - 1]?.kind == k, grid[c][r - 2]?.kind == k { continue }
            return k
        }
    }

    // MARK: Reading the board

    public var tilesLeft: Int { layers.joined().reduce(0, +) }
    public var isCalm: Bool {
        guard swaps.isEmpty, wrathAt.isEmpty, !dirty else { return false }
        for column in grid { for cell in column { if cell?.state != .resting { return false } } }
        return true
    }
    /// Whether the next turn may begin. A refused swap that is still springing back holds nobody up.
    public var isSettled: Bool {
        guard wrathAt.isEmpty, births.isEmpty, !dirty || !swaps.isEmpty, !swaps.contains(where: \.accepted) else { return false }
        for column in grid { for cell in column { if cell?.state != .resting && cell?.state != .swapping { return false } } }
        return true
    }
    public func rune(at column: Int, _ row: Int) -> Rune? {
        column >= 0 && row >= 0 && column < n && row < n ? grid[column][row] : nil
    }
    public func forEachRune(_ body: (Rune) -> Void) {
        for column in grid { for cell in column { if let cell { body(cell) } } }
    }
    public func takeEvents() -> [BoardEvent] {
        defer { events = [] }
        return events
    }

    // MARK: Playing

    private func canMove(_ r: Rune) -> Bool { r.state == .resting && r.kind != .keystone }

    /// A drag moves both runes with the hand. `amount` is how far along the way, 0...1.
    public func drag(_ a: Rune, towards direction: SIMD2<Int>, amount: Float) {
        guard !isLocked else { return }
        if let i = swaps.firstIndex(where: { $0.a === a && $0.isDrag }) {
            let s = swaps[i]
            if rune(at: a.column + direction.x, a.row + direction.y) === s.b {
                swaps[i].goal = min(max(amount, 0), 0.5)
                return
            }
            release(i)
        }
        guard isSettled, canMove(a), let b = rune(at: a.column + direction.x, a.row + direction.y), canMove(b) else { return }
        begin(a, b, goal: min(max(amount, 0), 0.5), accepted: false, isDrag: true)
    }

    /// Lets go of a drag: far enough and it becomes a swap, otherwise both runes spring back.
    public func endDrag(commit: Bool) {
        guard let i = swaps.firstIndex(where: { $0.isDrag }) else { return }
        if commit { settle(i) } else { release(i) }
    }

    private func release(_ i: Int) {
        swaps[i].isDrag = false
        swaps[i].accepted = false
        swaps[i].goal = 0
    }

    public func swap(_ a: Rune, _ b: Rune) {
        guard !isLocked, abs(a.column - b.column) + abs(a.row - b.row) == 1 else { return }
        if let i = swaps.firstIndex(where: { $0.isDrag && $0.a === a && $0.b === b }) { settle(i); return }
        guard isSettled, canMove(a), canMove(b) else {
            a.squashSpeed -= 5
            return
        }
        begin(a, b, goal: 0, accepted: false, isDrag: true)
        settle(swaps.count - 1)
    }

    private func begin(_ a: Rune, _ b: Rune, goal: Float, accepted: Bool, isDrag: Bool) {
        // a new turn: nothing is left of the chains of the one before
        forEachRune { $0.chain = 0 }
        spawnChain = Array(repeating: 0, count: n)
        a.state = .swapping
        b.state = .swapping
        swaps.append(Swap(a: a, b: b, fromA: SIMD2(a.x, a.y), fromB: SIMD2(b.x, b.y), progress: 0, speed: 0, goal: goal, accepted: accepted, isDrag: isDrag))
        hint = nil
        idle = 0
        selected = nil
    }

    private func settle(_ i: Int) {
        let s = swaps[i]
        swaps[i].isDrag = false
        exchange(s.a, s.b)
        let kinds = kinds, good = s.a.kind == .star || s.b.kind == .star || makesRun(s.a, kinds) || makesRun(s.b, kinds)
        if good {
            swaps[i].accepted = true
            swaps[i].goal = 1
            swaps[i].speed = max(swaps[i].speed, 3)
            events.append(.swapped)
        } else {
            exchange(s.a, s.b)
            swaps[i].goal = 0
            swaps[i].speed += (0.46 - swaps[i].progress) * 19  // a firm nudge that comes straight back
            events.append(.refused)
        }
    }

    private func exchange(_ a: Rune, _ b: Rune) {
        let (c, r, u, v) = (a.column, a.row, b.column, b.row)
        grid[c][r] = b
        grid[u][v] = a
        (b.column, b.row, a.column, a.row) = (c, r, u, v)
    }

    /// The kind of rune in each cell, column by column, or nothing where it cannot match.
    private var kinds: [RuneKind?] {
        (0..<n * n).map { i in
            guard let q = grid[i / n][i % n], q.kind.isPlain, q.state != .popping else { return nil }
            return q.kind
        }
    }
    /// How many cells of one kind lie one after the other from here in one direction.
    private func reach(_ kind: RuneKind, _ c: Int, _ r: Int, _ dx: Int, _ dy: Int, _ kinds: [RuneKind?]) -> Int {
        var count = 0, c = c + dx, r = r + dy
        while c >= 0, r >= 0, c < n, r < n, kinds[c * n + r] == kind { count += 1; c += dx; r += dy }
        return count
    }
    private func makesRun(_ q: Rune, _ kinds: [RuneKind?]) -> Bool {
        func along(_ dx: Int, _ dy: Int) -> Int { reach(q.kind, q.column, q.row, dx, dy, kinds) + reach(q.kind, q.column, q.row, -dx, -dy, kinds) }
        return q.kind.isPlain && (along(1, 0) >= 2 || along(0, 1) >= 2)
    }

    public func showHint() {
        hint = possibleMove()
        idle = 0
    }

    /// The most useful move on the board, the way a good player would see it, or nothing when no move is left.
    public func possibleMove() -> (Rune, Rune)? {
        var best: (Rune, Rune)?, most = -Float.infinity
        // how much it helps to clear a cell: what lies there itself, what it lets sink, and what it brings into line. Column by column
        var worth = [Float](repeating: 0, count: n * n)
        for c in 0..<n {
            for r in 0..<n {
                if layers[c][r] > 0 {
                    worth[c * n + r] += 30
                    for below in 0...r { worth[c * n + below] += 3 }
                    if c > 0 { for below in 0...r { worth[(c - 1) * n + below] += 1 } }
                    if c < n - 1 { for below in 0...r { worth[(c + 1) * n + below] += 1 } }
                }
                if grid[c][r]?.kind == .keystone { for below in 0..<r { worth[c * n + below] += 9 } }
            }
        }
        var kinds = kinds, cells: [Int] = []
        for c in 0..<n {
            for r in 0..<n {
                for dy in 0...1 {
                    guard let a = rune(at: c, r), let b = rune(at: c + 1 - dy, r + dy), a.kind != .keystone, b.kind != .keystone, a.kind != b.kind || a.kind == .star else { continue }
                    var value: Float = 0
                    if a.kind == .star || b.kind == .star {
                        let other = a.kind == .star ? b.kind : a.kind
                        forEachRune { if $0.kind == other || other == .star { value += worth[$0.column * n + $0.row] } }
                    } else {
                        let from = c * n + r, to = (c + 1 - dy) * n + r + dy
                        kinds.swapAt(from, to)
                        // in a fixed order: a set would add the same numbers up differently each time, and break ties at random
                        cells.removeAll(keepingCapacity: true)
                        value += Float(max(addRuns(of: a.kind, at: to, kinds, to: &cells) - 3, 0)) * 12
                        value += Float(max(addRuns(of: b.kind, at: from, kinds, to: &cells) - 3, 0)) * 12
                        kinds.swapAt(from, to)
                        for at in cells {
                            value += worth[at] + Float(n - at % n) * 0.3
                            let q = at == to ? a : at == from ? b : grid[at / n][at % n]
                            if q?.isLine == true { for i in 0..<n { value += worth[at / n * n + i] + worth[i * n + at % n] } }
                        }
                        if cells.isEmpty { continue }
                    }
                    if value > most {
                        best = (a, b)
                        most = value
                    }
                }
            }
        }
        return best
    }
    /// Adds the cells of the runs of three or more that a rune of this kind would be part of here, but for those that are there already.
    /// Returns how many cells the runs have.
    private func addRuns(of kind: RuneKind, at: Int, _ kinds: [RuneKind?], to cells: inout [Int]) -> Int {
        var count = 0
        for dy in 0...1 {
            let dx = 1 - dy, ahead = reach(kind, at / n, at % n, dx, dy, kinds), behind = reach(kind, at / n, at % n, -dx, -dy, kinds)
            guard ahead + behind >= 2 else { continue }
            count += count > 0 ? ahead + behind : ahead + behind + 1  // the rune itself lies in both runs
            for i in 0...ahead + behind {
                let cell = at + (i <= ahead ? i : ahead - i) * (dx * n + dy)
                if !cells.contains(cell) { cells.append(cell) }
            }
        }
        return count
    }

    // MARK: Time

    public func step(_ dt: Float) {
        time += dt
        moveSwaps(dt)
        finishPops()
        collapse()
        fall(dt)
        letKeystonesOut()
        strikeWrath()
        if dirty { findRuns() }
        springs(dt)
        if isCalm {
            idle += dt
            if !isCleared && tilesLeft == 0 && keystonesOut == keystonesTotal {
                isCleared = true
                isLocked = true
                events.append(.cleared)
            } else if !isCleared && charge >= 4 {
                releaseWrath()
            } else if !isCleared && idle > 0.1 && idle < 0.1 + dt * 1.5 && possibleMove() == nil {
                redraw()
            }
            if hintsEnabled && idle > 7 && hint == nil && !isLocked { hint = possibleMove() }
        } else {
            idle = 0
        }
    }

    private func moveSwaps(_ dt: Float) {
        guard !swaps.isEmpty else { return }
        var done: [Int] = []
        for i in swaps.indices {
            var s = swaps[i]
            // stiff while the hand holds it, a touch springy when it is let go
            let k: Float = s.isDrag ? 1500 : s.accepted ? 620 : 520
            let damping: Float = s.isDrag ? 2 * k.squareRoot() : 2 * k.squareRoot() * (s.accepted ? 0.74 : 0.80)
            s.speed += ((s.goal - s.progress) * k - s.speed * damping) * dt
            s.progress += s.speed * dt
            let d = s.fromB - s.fromA
            let u = s.progress
            s.a.x = s.fromA.x + d.x * u
            s.a.y = s.fromA.y + d.y * u
            s.b.x = s.fromB.x - d.x * u
            s.b.y = s.fromB.y - d.y * u
            let arch = sin(min(max(u, 0), 1) * .pi)
            s.a.lift += ((0.14 + 0.24 * arch) - s.a.lift) * min(1, dt * 26)
            s.b.lift += (-0.02 * arch - s.b.lift) * min(1, dt * 26)
            let lean = min(max(s.speed, -9), 9) * 0.055 * (0.35 + arch)
            s.a.tilt.y += (d.x * lean - s.a.tilt.y) * min(1, dt * 24)
            s.a.tilt.x += (-d.y * lean - s.a.tilt.x) * min(1, dt * 24)
            s.b.tilt.y += (-d.x * lean * 0.6 - s.b.tilt.y) * min(1, dt * 24)
            s.b.tilt.x += (d.y * lean * 0.6 - s.b.tilt.x) * min(1, dt * 24)
            swaps[i] = s
            if s.accepted && u >= 1 { done.append(i) }
            if !s.accepted && !s.isDrag && abs(s.speed) < 0.25 && abs(u) < 0.012 { done.append(i) }
        }
        for i in done.reversed() {
            let s = swaps.remove(at: i)
            let d = s.fromB - s.fromA
            for (q, sign) in [(s.a, Float(1)), (s.b, Float(-1))] {  // what is left of the motion carries on as a small spring
                q.state = .resting
                q.restTime = 1
                q.chain = 0
                q.x = Float(q.column)
                q.y = Float(q.row)
                q.push = .zero
                q.pushSpeed = d * sign * s.speed * (s.accepted ? 0.55 : 0.3)
                if s.accepted { q.squashSpeed -= 2.2 }
            }
            dirty = true
            guard s.accepted else { continue }
            if s.a.kind == .star || s.b.kind == .star {
                let star = s.a.kind == .star ? s.a : s.b, other = star === s.a ? s.b : s.a
                useStar(star, on: other)
            } else {
                findRuns(preferring: [s.a, s.b])
            }
        }
    }

    // MARK: Matching

    private func isSolid(_ q: Rune?) -> Rune? {
        guard let q, q.state == .resting, q.kind.isPlain, q.restTime >= 0.035 else { return nil }
        return q
    }

    private func findRuns(preferring moved: [Rune] = []) {
        dirty = false
        var runs: [[Rune]] = []
        for vertical in [false, true] {
            for a in 0..<n {
                var b = 0
                while b < n {
                    let at: (Int) -> Rune? = { i in vertical ? self.grid[a][i] : self.grid[i][a] }
                    guard let first = isSolid(at(b)) else {
                        if let q = at(b), q.state != .resting || q.restTime < 0.035 { dirty = true }
                        b += 1
                        continue
                    }
                    var end = b + 1
                    while end < n, let q = isSolid(at(end)), q.kind == first.kind { end += 1 }
                    if end - b >= 3 {
                        // one more of the same kind is about to land beside it: wait, and make the bigger match
                        let coming = [b - 1, end].contains { i in
                            guard i >= 0, i < n, let q = at(i) else { return false }
                            return q.kind == first.kind && q.state == .falling && abs(q.y - Float(q.row)) < 2.5
                        }
                        if coming { dirty = true } else { runs.append((b..<end).compactMap(at)) }
                    }
                    b = end
                }
            }
        }
        guard !runs.isEmpty else { return }

        // runs that cross are one match
        var groups: [[[Rune]]] = []
        for run in runs {
            let ids = Set(run.map(\.id))
            var joined = [run]
            groups.removeAll { g in
                guard g.contains(where: { $0.contains { ids.contains($0.id) } }) else { return false }
                joined += g
                return true
            }
            groups.append(joined)
        }

        for group in groups {
            var cells: [Rune] = []
            var seen = Set<Int>()
            for q in group.joined() where seen.insert(q.id).inserted { cells.append(q) }
            let combo = (cells.map(\.chain).max() ?? 0) + 1
            let longest = group.max { $0.count < $1.count }!
            var spot: Rune?
            if longest.count >= 4 || group.count > 1 {
                let crossing = cells.first { q in group.filter { $0.contains { $0 === q } }.count > 1 }
                spot = moved.first { m in cells.contains { $0 === m } } ?? crossing ?? longest[longest.count / 2]
            }
            events.append(.matched(kind: longest[0].kind, combo: combo, runes: cells.count))
            var hit = Set<Int>()
            let centre = spot.map { SIMD2($0.x, $0.y) } ?? cells.reduce(SIMD2<Float>.zero) { $0 + SIMD2($1.x, $1.y) } / Float(cells.count)
            if combo > 1 { events.append(.chained(combo: combo, at: centre)) }
            for q in cells { collect(q, &hit, from: centre, combo: combo) }
            if let spot {
                let kind: RuneKind = longest.count >= 5 ? .star : spot.kind
                births.append(Birth(column: spot.column, row: spot.row, kind: kind, isLine: kind != .star, at: time + 0.17))
                for q in cells { q.mergeInto = SIMD2(spot.x, spot.y) }
            }
        }
    }

    private struct Birth { let column, row: Int; let kind: RuneKind; let isLine: Bool; let at: Float }
    private var births: [Birth] = []

    /// Takes a rune and everything its power reaches. Pops ripple outwards from where it began.
    private func collect(_ q: Rune, _ hit: inout Set<Int>, from centre: SIMD2<Float>, combo: Int, wait: Float = 0) {
        guard q.kind != .keystone, q.state == .resting || q.state == .falling, hit.insert(q.id).inserted else { return }
        let d = SIMD2(q.x, q.y) - centre
        let away = (d * d).sum().squareRoot()
        q.state = .popping
        q.popAt = time + wait + away * 0.022
        q.popEnd = q.popAt + 0.13
        q.chain = combo
        if q.isLine && !q.spent {
            q.spent = true
            use()
            events.append(.beam(kind: q.kind, at: SIMD2(q.x, q.y)))
            for i in 0..<n {
                if let o = grid[i][q.row] { collect(o, &hit, from: SIMD2(q.x, q.y), combo: combo, wait: wait + 0.04) }
                if let o = grid[q.column][i] { collect(o, &hit, from: SIMD2(q.x, q.y), combo: combo, wait: wait + 0.04) }
            }
        }
        if q.kind == .star && !q.spent {
            q.spent = true
            use()
            sweep(from: q, kind: RuneKind.plain[dice.below(6)], &hit, combo: combo)
        }
    }

    private func use() { charge = min(4, charge + 1) }

    private func sweep(from q: Rune, kind: RuneKind, _ hit: inout Set<Int>, combo: Int) {
        var order = 0
        forEachRune { o in
            guard o.kind == kind, o.state == .resting || o.state == .falling, o.y < Float(n) else { return }
            events.append(.arc(kind: kind, from: SIMD2(q.x, q.y), to: SIMD2(o.x, o.y)))
            collect(o, &hit, from: SIMD2(o.x, o.y), combo: combo, wait: 0.10 + 0.018 * Float(order))
            order += 1
        }
    }

    private func useStar(_ star: Rune, on other: Rune) {
        var hit: Set<Int> = [star.id]
        star.state = .popping
        star.spent = true
        star.popAt = time
        star.popEnd = time + 0.3
        use()
        events.append(.matched(kind: other.kind, combo: 3, runes: 2))
        if other.kind == .star {  // two stars: everything goes
            other.spent = true
            use()
            forEachRune { o in if o !== star { collect(o, &hit, from: SIMD2(star.x, star.y), combo: 3, wait: 0.08) } }
        } else {
            sweep(from: star, kind: other.kind, &hit, combo: 2)
        }
    }

    private func finishPops() {
        var gone: [Rune] = []
        forEachRune { if $0.state == .popping && time >= $0.popEnd { gone.append($0) } }
        for q in gone {
            grid[q.column][q.row] = nil
            let at = SIMD2(q.x, q.y)
            events.append(.popped(kind: q.kind, at: at, combo: q.chain))
            score += 10 * max(1, q.chain)
            let place = SIMD2(Float(q.column), Float(q.row))
            if !crack(q.column, q.row) { events.append(.bareMatch(at: place)) }
            shock(at: at, strength: 1 + 0.35 * Float(min(q.chain, 5) - 1))
            for r in 0..<n where r > q.row { if let above = grid[q.column][r] { above.chain = max(above.chain, q.chain) } }
            spawnChain[q.column] = max(spawnChain[q.column], q.chain)
            dirty = true
        }
        births.removeAll { b in
            guard time >= b.at, grid[b.column][b.row]?.state != .popping else { return false }
            if grid[b.column][b.row] == nil {
                let q = make(b.kind, column: b.column, row: b.row, y: Float(b.row))
                q.isLine = b.isLine
                q.bornAt = time
                q.squashSpeed = 5
                grid[b.column][b.row] = q
                events.append(.born(kind: b.kind, at: SIMD2(q.x, q.y)))
            }
            return true
        }
    }
    private var spawnChain = [Int](repeating: 0, count: Board.size)

    @discardableResult
    private func crack(_ c: Int, _ r: Int) -> Bool {
        guard layers[c][r] > 0 else { return false }
        layers[c][r] -= 1
        score += 50
        events.append(.tileBroken(column: c, row: r, finished: layers[c][r] == 0, last: tilesLeft == 0))
        return true
    }

    /// Runes next to a burst are pushed away a little and swing back.
    private func shock(at p: SIMD2<Float>, strength: Float) {
        forEachRune { q in
            guard q.state == .resting else { return }
            let d = SIMD2(q.x, q.y) - p
            let l = (d * d).sum().squareRoot()
            guard l > 0.1, l < 2.6 else { return }
            let k = strength * 1.15 * (1 - l / 2.6) * (1 - l / 2.6)
            q.jolt(d / l * k, spin: (q.seed - 0.5) * k * 2.4)
        }
    }

    // MARK: Falling

    private func collapse() {
        for c in 0..<n {
            var order = 0
            for r in 1..<n {
                guard let q = grid[c][r], q.state == .resting || q.state == .falling else { continue }
                var to = r
                while to > 0, grid[c][to - 1] == nil, !births.contains(where: { $0.column == c && $0.row == to - 1 }) { to -= 1 }
                guard to != r else { continue }
                grid[c][r] = nil
                grid[c][to] = q
                q.row = to
                if q.state == .resting {
                    q.state = .falling
                    q.fallSpeed = 0
                    q.delay = min(0.10, 0.014 * Float(order))
                }
                order += 1
            }
            // new runes come in from above, one behind the other
            var above = Float(n) - 0.2
            for r in 0..<n { if let q = grid[c][r] { above = max(above, q.y + 1.06) } }
            var r = n - 1
            while r >= 0, grid[c][r] == nil, !births.contains(where: { $0.column == c && $0.row == r }) { r -= 1 }
            guard r < n - 1 else { spawnChain[c] = 0; continue }
            for row in (r + 1)..<n {
                let q = make(RuneKind.plain[dice.below(6)], column: c, row: row, y: above)
                q.state = .falling
                q.delay = min(0.10, 0.014 * Float(order))
                q.chain = spawnChain[c]
                grid[c][row] = q
                above += 1.06
                order += 1
            }
            spawnChain[c] = 0
        }
    }

    private func fall(_ dt: Float) {
        for c in 0..<n {
            var floorY: Float = -100
            var floorSpeed: Float = 0
            for r in 0..<n {
                guard let q = grid[c][r] else { continue }
                defer {
                    floorY = q.y + 1
                    floorSpeed = q.state == .falling ? q.fallSpeed : 0
                }
                if q.state == .resting { q.restTime += dt }
                guard q.state == .falling else { continue }
                if q.delay > 0 { q.delay -= dt; continue }
                q.fallSpeed = min(q.fallSpeed + 52 * dt, 19)
                q.y -= q.fallSpeed * dt
                if q.y < floorY {  // rides on the rune below it
                    q.y = floorY
                    q.fallSpeed = min(q.fallSpeed, floorSpeed)
                }
                let home = Float(q.row)
                guard q.y <= home else { continue }
                let speed = q.fallSpeed
                q.y = home
                q.fallSpeed = 0
                q.state = .resting
                q.restTime = 0
                dirty = true
                if speed > 2 {
                    q.squashSpeed -= speed * 0.62
                    q.pushSpeed.y += speed * 0.16
                    q.tiltSpeed.z += (q.seed - 0.5) * speed * 0.20
                    // the blow travels down through the runes it landed on
                    var pass = speed * 0.32, below = r - 1
                    while below >= 0, let o = grid[c][below], o.state == .resting, pass > 0.4 {
                        o.squashSpeed -= pass
                        pass *= 0.52
                        below -= 1
                    }
                    events.append(.landed(kind: q.kind, at: SIMD2(q.x, q.y), speed: speed))
                }
            }
        }
    }

    private func letKeystonesOut() {
        for c in 0..<n {
            guard let q = grid[c][0], q.kind == .keystone, q.state == .resting, q.restTime > 0.10 else { continue }
            grid[c][0] = nil
            keystonesOut += 1
            score += 500
            events.append(.keystoneOut(seed: q.seed, at: SIMD2(q.x, q.y), speed: 0))
            crack(c, 0)
            dirty = true
        }
    }

    // MARK: Wrath of Ra and new runes

    private func releaseWrath() {
        charge = 0
        events.append(.wrath)
        var cells: [(Int, Int, Float)] = []
        forEachRune { q in
            guard q.kind != .keystone else { return }
            cells.append((q.column, q.row, (layers[q.column][q.row] > 0 ? 1 : 0) + dice.unit() * 0.9))
        }
        cells.sort { $0.2 > $1.2 }
        for (i, cell) in cells.prefix(9).enumerated() {
            wrathAt.append((time + 0.55 + 0.075 * Float(i), cell.0, cell.1))
        }
    }

    private func strikeWrath() {
        while let next = wrathAt.first, time >= next.time {
            wrathAt.removeFirst()
            events.append(.struck(at: SIMD2(Float(next.column), Float(next.row))))
            guard let q = grid[next.column][next.row] else { continue }
            var hit = Set<Int>()
            collect(q, &hit, from: SIMD2(q.x, q.y), combo: 2)
        }
    }

    private func redraw() {
        events.append(.redrawn)
        repeat {
            forEachRune { if $0.kind.isPlain { $0.kind = RuneKind.plain[dice.below(6)] } }
        } while hasRun() || possibleMove() == nil
        forEachRune { q in
            q.squashSpeed = -6
            q.tiltSpeed.y = 14
            q.bornAt = time + 0.02 * Float(q.column + q.row)
        }
        hint = nil
    }
    private func hasRun() -> Bool {
        var found = false
        let kinds = kinds
        forEachRune { if makesRun($0, kinds) { found = true } }
        return found
    }

    // MARK: Springs

    private func springs(_ dt: Float) {
        let swing = min(1, dt * 16)
        forEachRune { q in
            // offsets: about 7 hertz, dies away in a quarter of a second
            q.pushSpeed += (-q.push * 1500 - q.pushSpeed * 34) * dt
            q.push += q.pushSpeed * dt
            if q.row == 0 || grid[q.column][q.row - 1]?.state == .resting { q.push.y = max(q.push.y, -0.05) }
            q.squashSpeed += (-q.squash * 640 - q.squashSpeed * 19) * dt
            q.squash = min(max(q.squash + q.squashSpeed * dt, -0.26), 0.26)
            if q.state != .swapping {
                q.tiltSpeed += (-q.tilt * 420 - q.tiltSpeed * 21) * dt
                q.tilt += q.tiltSpeed * dt
                let up: Float = q === selected ? 0.17 : q === hovered && q.state == .resting ? 0.07 : 0
                q.lift += (up - q.lift) * swing
            }
            let hinted = hint.map { $0.0 === q || $0.1 === q } ?? false
            if hinted { q.tilt.z += (sin(time * 9) * 0.09 - q.tilt.z) * min(1, dt * 14) }
            if q.state == .popping {
                let u = min(max((time - q.popAt) / max(q.popEnd - q.popAt, 0.01), 0), 1)
                q.glow = max(q.glow, u)
                if let m = q.mergeInto {
                    let k = u * u * 0.9
                    q.x += (m.x - q.x) * k * min(1, dt * 60)
                    q.y += (m.y - q.y) * k * min(1, dt * 60)
                }
            } else {
                let goal: Float = hinted ? 0.28 + 0.2 * sin(time * 5) : q === selected ? 0.22 : q === hovered ? 0.07 : 0
                q.glow += (goal - q.glow) * min(1, dt * 12)
            }
        }
    }

    // MARK: For tests and previews

    public func place(_ kinds: [[RuneKind]], layers newLayers: [[Int]]? = nil) {
        for c in 0..<n {
            for r in 0..<n { grid[c][r] = make(kinds[n - 1 - r][c], column: c, row: r, y: Float(r)) }
        }
        forEachRune { $0.restTime = 1 }
        if let newLayers { for c in 0..<n { for r in 0..<n { layers[c][r] = newLayers[n - 1 - r][c] } } }
        keystonesTotal = kinds.joined().filter { $0 == .keystone }.count
        keystonesOut = 0
        dirty = true
    }
    public func makeLine(_ q: Rune) { q.isLine = true }
    public func makeStar(_ q: Rune) { q.kind = .star; q.isLine = false }
    public func setCharge(_ v: Int) { charge = v }
    public func breakTile(_ c: Int, _ r: Int) { while layers[c][r] > 0 { crack(c, r) } }
}
