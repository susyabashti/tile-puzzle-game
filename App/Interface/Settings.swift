import Foundation

/// What the player has chosen. Kept between games.
struct Settings: Codable, Equatable {
    var isFullScreen = true
    var isFast = true
    var hasHDR = true
    var isFinest = true
    var music: Float = 0.7
    var effects: Float = 0.85
    var isMuted = false
    var hints = true
    var shake = true
    var lessMotion = false
    var marks = false
    /// Whether a phone taps the hand when stones break.
    var taps = true

    init() {}
    /// Whatever an older version did not know yet stays as it is by default.
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        func read<T: Decodable>(_ key: CodingKeys, _ value: inout T) throws { if let v = try c.decodeIfPresent(T.self, forKey: key) { value = v } }
        try read(.isFullScreen, &isFullScreen)
        try read(.isFast, &isFast)
        try read(.hasHDR, &hasHDR)
        try read(.isFinest, &isFinest)
        try read(.music, &music)
        try read(.effects, &effects)
        try read(.isMuted, &isMuted)
        try read(.hints, &hints)
        try read(.shake, &shake)
        try read(.lessMotion, &lessMotion)
        try read(.marks, &marks)
        try read(.taps, &taps)
    }
}

/// The few things that outlive a game.
enum Store {
    static func read<T: Decodable>(_ key: String, as kind: T.Type) -> T? {
        UserDefaults.standard.data(forKey: key).flatMap { try? JSONDecoder().decode(kind, from: $0) }
    }
    static func write<T: Encodable>(_ value: T, _ key: String) {
        if let d = try? JSONEncoder().encode(value) { UserDefaults.standard.set(d, forKey: key) }
    }
}
