import Testing
@testable import GameCore

private func run(_ b: Board, _ seconds: Float) { for _ in 0..<Int(seconds * 240) { b.step(1 / 240) } }
@discardableResult private func settle(_ b: Board, limit: Float = 30) -> Bool {
    for _ in 0..<Int(limit * 240) { b.step(1 / 240); if b.isCalm { return true } }
    return false
}
/// A board with no matches and no accidents: diagonal stripes.
private func stripes() -> [[RuneKind]] {
    (0..<8).map { r in (0..<8).map { c in RuneKind.plain[(c + r * 2) % 6] } }
}

@Suite struct BoardTests {
    @Test func dealsAFairBoard() {
        for seed in 0..<40 {
            var level = Level.preview
            level.seed = UInt64(seed)
            let b = Board(level: level)
            #expect(b.possibleMove() != nil)
            #expect(settle(b))
            #expect(b.score == 0, "nothing may match before the first move")
        }
    }

    /// Its clock begins again, or it would stand still after a day. A star or a line that was about to appear is gone with the old board.
    @Test func aNewDealStartsAfresh() {
        let b = Board(level: .preview)
        run(b, 10)
        var k = stripes()
        for c in 2..<6 where c != 3 { k[3][c] = .sun }
        k[4][3] = .sun
        k[3][3] = .moon
        b.place(k)
        settle(b)
        b.swap(b.rune(at: 3, 3)!, b.rune(at: 3, 4)!)
        while !b.takeEvents().contains(where: { if case .matched = $0 { true } else { false } }) { b.step(1 / 240) }
        b.deal(.preview)
        #expect(b.time == 0)
        #expect(settle(b))
        var lines = 0
        b.forEachRune { if $0.isLine || $0.kind == .star { lines += 1 } }
        #expect(lines == 0 && b.isSettled && b.possibleMove() != nil)
    }

    @Test func refusesASwapThatMatchesNothing() {
        let b = Board(level: .preview)
        settle(b)
        b.place(stripes())
        settle(b)
        let a = b.rune(at: 3, 3)!, c = b.rune(at: 4, 3)!
        b.swap(a, c)
        #expect(settle(b))
        #expect(b.rune(at: 3, 3) === a && b.rune(at: 4, 3) === c)
    }

    @Test func fourInARowMakesALineRune() {
        let b = Board(level: .preview)
        settle(b)
        var k = stripes()
        k[7] = [.moon, .sun, .sun, .eye, .sun, .ankh, .lotus, .ankh]
        k[6] = [.eye, .scarab, .ankh, .sun, .lotus, .moon, .scarab, .eye]
        b.place(k)
        settle(b)
        b.swap(b.rune(at: 3, 0)!, b.rune(at: 3, 1)!)
        run(b, 0.6)
        var lines = 0
        b.forEachRune { if $0.isLine { lines += 1 } }
        #expect(lines == 1)
    }

    @Test func fiveInARowMakesAStar() {
        let b = Board(level: .preview)
        settle(b)
        var k = stripes()
        k[7] = [.sun, .sun, .eye, .sun, .sun, .ankh, .lotus, .ankh]
        k[6] = [.eye, .scarab, .sun, .ankh, .lotus, .moon, .scarab, .eye]
        b.place(k)
        settle(b)
        b.swap(b.rune(at: 2, 0)!, b.rune(at: 2, 1)!)
        run(b, 0.6)
        var stars = 0
        b.forEachRune { if $0.kind == .star { stars += 1 } }
        #expect(stars == 1)
    }

    @Test func sameSeedSameGame() {
        func play() -> Int {
            let b = Board(level: .preview)
            settle(b)
            for _ in 0..<12 { guard let m = b.possibleMove() else { break }; b.swap(m.0, m.1); settle(b) }
            return b.score
        }
        #expect(play() == play())
    }

    @Test func aPatientPlayerFinishes() {
        for seed in [1, 7, 42] {
            var level = Level.preview
            level.seed = UInt64(seed)
            let b = Board(level: level)
            settle(b)
            var moves = 0
            while !b.isCleared && moves < 600 {
                guard let m = b.possibleMove() else { run(b, 0.5); moves += 1; continue }
                b.swap(m.0, m.1)
                #expect(settle(b), "the board must always come to rest")
                moves += 1
            }
            #expect(b.isCleared, "seed \(seed): \(b.tilesLeft) tiles left after \(moves) moves")
            #expect(b.keystonesOut == 2)
            print("seed", seed, "finished in", moves, "moves, score", b.score)
        }
    }

    @Test func aTurnEndsBeforeTheNextBegins() {
        let b = Board(level: .preview)
        settle(b)
        for _ in 0..<20 {
            guard let first = b.possibleMove() else { break }
            b.swap(first.0, first.1)
            _ = b.takeEvents()
            while !b.isSettled {  // nothing the player does counts until the board has come to rest
                if let m = b.possibleMove() {
                    b.swap(m.0, m.1)
                    b.drag(m.0, towards: SIMD2(m.1.column - m.0.column, m.1.row - m.0.row), amount: 0.5)
                    b.endDrag(commit: true)
                }
                #expect(!b.takeEvents().contains { if case .swapped = $0 { true } else { false } })
                b.step(1 / 240)
            }
            settle(b)
            #expect(!b.takeEvents().contains { if case .matched = $0 { true } else { false } }, "the chain had already run out")
        }
    }

    @Test func everyTurnStartsItsOwnChain() {
        let b = Board(level: .preview)
        settle(b)
        for _ in 0..<30 {
            guard !b.isCleared, let m = b.possibleMove() else { break }
            let first = m.0.kind == .star || m.1.kind == .star ? 3 : 1  // a star counts for three
            _ = b.takeEvents()
            b.swap(m.0, m.1)
            settle(b)
            let events = b.takeEvents()
            let combos = events.compactMap { if case .matched(_, let combo, _) = $0 { combo } else { nil } }
            #expect(combos.first == first, "a turn began with a chain of \(combos.first ?? 0)")
            let runes = events.compactMap { if case .matched(_, _, let runes) = $0 { runes } else { nil } }
            let taken = runes.first ?? 0
            #expect(first == 3 ? taken == 2 : taken >= 3, "it took \(taken) runes")
        }
    }

    @Test func swappingAtAnyMomentIsSafe() {
        let b = Board(level: .preview)
        settle(b)
        for i in 0..<2000 {  // swap whenever anything can be swapped, calm or not
            if i % 7 == 0, let m = b.possibleMove() { b.swap(m.0, m.1) }
            run(b, 0.03)
            for c in 0..<8 { for r in 0..<8 { if let q = b.rune(at: c, r) { #expect(q.column == c && q.row == r) } } }
            if b.isCleared { break }
        }
        #expect(settle(b))
    }
}
