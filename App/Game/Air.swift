import Foundation
import GameCore

/// Where we are and what goes on there, as far as the air and the music have to know.
struct Surroundings {
    enum Mood { case menu, paused, viewing, playing, building, feast, strike }
    var place = Wonder.giza
    /// 0 sunrise, 1 deep night.
    var hour: Float = 0.3
    /// How high the fires burn, 0...1.
    var fire: Float = 0.3
    /// How fast the wheel of the crane turns, 0...1, and less when it is far away.
    var wheel: Float = 0
    var mood = Mood.menu
}

/// The air of a place: wind and birds or crickets, water, a town far away, fire. Loops that come and go slowly. A loop is read when it
/// is first wanted, and stays.
final class Air {
    private let desk: MixingDesk
    private let isOffline: Bool
    private let queue = DispatchQueue(label: "air", qos: .userInitiated)
    private struct State {
        var isAsked = false
        var isThere = false
        var take: SoundFiles.Take?
        var level: Float = 0
        var told: Float = 0
    }
    private var states = Sound.Loop.allCases.map { _ in State() }
    private var striking: Float = 0

    init(_ desk: MixingDesk, isOffline: Bool) {
        self.desk = desk
        self.isOffline = isOffline
    }

    /// `only` is for listening to a single loop.
    func update(_ dt: Float, _ s: Surroundings?, tension: Float, isAway: Bool, only: Sound.Loop? = nil) {
        striking = s?.mood == .strike && !isAway ? striking + dt : 0
        for loop in Sound.Loop.allCases {
            var goal: Float = loop == only ? 1 : 0
            if let s { goal = wanted(loop, s, tension) }
            move(loop, to: goal, dt)
        }
    }

    private func wanted(_ loop: Sound.Loop, _ s: Surroundings, _ tension: Float) -> Float {
        let dusk = smooth(0.66, 0.80, s.hour), day = cosf(dusk * .pi / 2), night = sinf(dusk * .pi / 2)
        switch loop {
        case .day: return day
        case .night: return night
        case .river:
            switch s.place {
            case .giza: return 1
            case .babylon: return 0.9
            default: return 0
            }
        case .sea:
            switch s.place {
            case .halicarnassus, .rhodes, .alexandria: return 1
            case .ephesus: return 0.45
            default: return 0
            }
        case .town:
            switch s.place {
            case .babylon, .ephesus, .alexandria: return day * 0.9
            default: return 0
            }
        case .fire: return 0.35 + 0.65 * s.fire
        case .wheel: return s.wheel
        // first they throw everything down; and after a while even the angriest get hoarse
        case .protest: return striking < 2.6 ? 0 : striking < 14 ? 1 : 0.5
        case .tension: return s.mood == .playing ? tension : 0
        }
    }

    private func move(_ loop: Sound.Loop, to goal: Float, _ dt: Float) {
        let i = loop.rawValue
        if goal > 0, !states[i].isAsked {
            states[i].isAsked = true
            ask(loop)
        }
        if !states[i].isThere, let take = states[i].take { states[i].isThere = desk.tell(.loop(i, take)) }
        guard states[i].isThere else { return }
        states[i].level += clamp(goal - states[i].level, -dt / loop.pace, dt / loop.pace)
        let level = states[i].level
        if level != states[i].told, desk.tell(.loopLevel(i, level)) { states[i].told = level }
    }
    private func ask(_ loop: Sound.Loop) {
        let i = loop.rawValue, file = loop.file
        if isOffline {
            states[i].take = SoundFiles.loop(file)
            return
        }
        queue.async { [weak self] in
            let take = SoundFiles.loop(file)
            DispatchQueue.main.async { self?.states[i].take = take }
        }
    }
}
