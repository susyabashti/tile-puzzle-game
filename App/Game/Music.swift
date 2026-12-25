import Foundation
import GameCore

/// Which piece is played, and how much of its drums. Every wonder has its own piece. When one has ended there is only the air for a
/// while, and then it comes again, or a related one.
final class Music {
    private struct Piece: Decodable { let wonders: [String]? }
    private struct Deck {
        var piece = ""
        var level: Float = 0
        var goal: Float = 0
        /// What the desk was told last.
        var told = SIMD2<Float>(-1, -1)
    }

    private let desk: MixingDesk
    private let isOffline: Bool
    private let queue = DispatchQueue(label: "music", qos: .userInitiated)
    private var reader: DispatchSourceTimer?
    /// The piece of each wonder, by the name of its place.
    private var homes: [String: String] = [:]
    /// What is played in turn with a piece, so that it does not go on for ever.
    static let relatives = ["nile": "lighthouse", "terraces": "nile", "marble": "harbour", "harbour": "marble", "lighthouse": "nile"]

    private var decks = [Deck(), Deck()]
    /// The deck with the piece that belongs here, if one is playing.
    private var playing: Int?
    private var own = ""
    /// How many pieces have been played at this place.
    private var played = 0
    /// Seconds until the next one begins.
    private var rest: Float = 0.4
    /// How long we have been where another piece belongs.
    private var elsewhere: Float = 0
    private var beat: Float = 0
    private var hush: Float = 1
    private var dice: Dice

    init(_ desk: MixingDesk, isOffline: Bool, seed: UInt64) {
        self.desk = desk
        self.isOffline = isOffline
        dice = Dice(seed: seed)
        if let u = SoundFiles.url("music", "json"), let data = try? Data(contentsOf: u), let pieces = try? JSONDecoder().decode([String: Piece].self, from: data) {
            for (name, p) in pieces { for w in p.wonders ?? [] { homes[w.lowercased()] = name } }
        }
        guard !isOffline else { return }
        let timer = DispatchSource.makeTimerSource(queue: queue), reels = desk.reels
        timer.schedule(deadline: .now() + 0.5, repeating: 0.5)
        timer.setEventHandler { for r in reels { r.refill() } }
        timer.resume()
        reader = timer
    }
    deinit { reader?.cancel() }

    /// Without a loudspeaker nobody waits for the files: they are read between two frames.
    func readOn() { for r in desk.reels { r.refill() } }

    // MARK: Every frame

    func update(_ dt: Float, _ s: Surroundings, tension: Float) {
        settle(dt, s)
        for i in decks.indices { fade(i, dt) }
        if playing == nil {
            rest -= dt
            if rest <= 0, let i = decks.indices.first(where: { decks[$0].goal == 0 && desk.reels[$0].isEmpty }) { begin(i) }
        } else if let i = playing, desk.reels[i].isEmpty {  // it has come to its end
            (decks[i].level, decks[i].goal) = (0, 0)
            playing = nil
            played += 1
            rest = dice.range(12, 25)
        }

        let calm: Float = isOnTheRoad(s) || s.mood == .paused ? 0 : tension
        beat += clamp(drums(s.mood) * (1 - 0.8 * calm) - beat, -dt / 3, dt / 3)
        hush += clamp((s.mood == .strike ? 0.35 : 1) - hush, -dt / 2, dt / 3)
        for i in decks.indices {
            let bed = decks[i].level * hush, wanted = SIMD2<Float>(bed, bed * beat)
            guard wanted != decks[i].told, desk.tell(.reelLevels(i, bed: wanted.x, beat: wanted.y)) else { continue }
            decks[i].told = wanted
        }
    }

    /// The title and the map belong to no wonder: there the journey itself is played.
    private func isOnTheRoad(_ s: Surroundings) -> Bool { s.mood == .menu }
    private func drums(_ mood: Surroundings.Mood) -> Float {
        switch mood {
        case .menu, .paused, .strike: 0
        case .playing: 1
        case .building: 0.5
        case .viewing, .feast: 0.3
        }
    }

    /// Another place has another piece. Whoever only passes through the map does not interrupt anything.
    private func settle(_ dt: Float, _ s: Surroundings) {
        let place = isOnTheRoad(s) ? Wonder.giza : s.place, wanted = homes[place.place.lowercased()] ?? "nile"
        elsewhere = wanted == own ? 0 : elsewhere + dt
        guard wanted != own else { return }
        guard own.isEmpty || elsewhere > (isOnTheRoad(s) ? 3 : 0.6) else { return }
        (own, elsewhere, played) = (wanted, 0, 0)
        rest = min(rest, 0.8)
        guard let i = playing, decks[i].piece != wanted else { return }
        decks[i].goal = 0
        playing = nil
        rest = 0.8
    }
    private func fade(_ i: Int, _ dt: Float) {
        decks[i].level += clamp(decks[i].goal - decks[i].level, -dt / 2.5, dt / 2.5)
        if decks[i].goal == 0, decks[i].level == 0 { desk.reels[i].stop() }
    }
    private func begin(_ i: Int) {
        let other = Self.relatives[own] ?? own, piece = played % 2 == 1 && SoundFiles.url(other + "_bed", "m4a") != nil ? other : own
        // every piece begins in silence by itself
        decks[i] = Deck(piece: piece, level: 1, goal: 1, told: decks[i].told)
        playing = i
        let reel = desk.reels[i]
        reel.reserve()
        if isOffline { reel.thread(piece) } else { queue.async { reel.thread(piece) } }
    }
}
