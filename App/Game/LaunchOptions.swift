import Foundation

/// What can be asked for on the command line, for tests and pictures:
///   --frames <folder>   write PNG pictures and quit
///   --at 1.5,3,6        when to take them, in seconds of play
///   --size 1728x1117    how big they are
///   --hour 0.7          hold the light at one time of day (0 sunrise, 1 night)
///   --day 0,0.3,0.6     then one more picture for each of these hours
///   --film 90           instead of those, this many pictures in a row, 60 to a second, while the light goes from the first of these hours to the last
///   --play              the game plays by itself
///   --view crew         those pictures stand close to the people
///   --layer 3           start with this part of the first wonder, 0 to 6
///   --level 12          start with this level, 1 to 49
///   --screen title      a screen to take pictures of, or to stay on while measuring; `all` takes one of each
///   --wonder 3          those pictures show this wonder, 1 to 7
///   --measure 20        play for this many seconds, print frame times and quit
///   --think 4           and look at the board for so long before each move, as a person does
///   --calm, --no-calm   leave out every second picture while the player thinks, or don't. Phones and tablets do it by themselves.
///   --fps 40            aim for this many pictures a second in levels
///   --full              on an iPad, or with `--tablet`, draw with all the light and shadow of a Mac, as iPads first did
///   --from-menu         on the way there, stay in the menus for a few seconds, as a player does
///   --diary             print twice a second how smoothly the game runs
///   --no-hdr            nothing shines brighter than white, on a phone or tablet, to see what that costs in heat
///   --phone             draw the way phones do, on a Mac
///   --tablet            the way iPads do
///   --share 0.54        always draw the world at this share of the screen's size
///   --trial 1           leave something out of the shaders to see what it costs: 1 the patterns of the ground, 2 the shine of fires on rough things, 3 both
///   --samples 2         look at two points of each pixel instead of four
///   --bench             draw the state at the last of `--at` over and over, say what each part of it costs, and quit
///   --busiest           with `--bench`: the moment up to then at which the most stone, sparks and light fly about
///   --rehearse          play every level (or the one of `--level`) to its end without a picture, say what went wrong, and quit
///   --lap 1             the second journey, for `--rehearse`
///   --window            stay in a window instead of filling the screen
///   --record-sound a.wav 60   let the level of `--level` play itself for this many seconds, write what one hears, print every sound, and quit
///   --no-music          leave the music out of that recording
///   --list-sounds <folder>    write every sound of the game alone, through the real mix, say how loud each is, and quit
struct LaunchOptions {
    var framesFolder: URL?
    var times: [Float] = [2]
    var width = 1728
    var height = 1117
    var hour: Float?
    var day: [Float] = []
    var film = 0
    var plays = false
    var seesCrew = false
    var number: Int?
    var screen: String?
    var wonder = 0
    var measure: Double?
    var thinks: Float = 0.4
    var isCalm: Bool?
    var startsInMenu = false
    var keepsDiary = false
    var hasHDR = true
    var bench = false
    var isBusiest = false
    var staysInWindow = false
    var rehearses = false
    var lap = 0
    var recording: URL?
    var recordedSeconds: Double = 60
    var hasMusic = true
    var soundsFolder: URL?

    /// Whether there is something to do that needs no window.
    var isErrand: Bool { framesFolder != nil || bench || rehearses || recording != nil || soundsFolder != nil }
    /// Does it, if there is.
    func runErrand() -> Bool {
        if framesFolder != nil {
            FrameWriter(self).run()
        } else if bench {
            Bench(self).run()
        } else if rehearses {
            Rehearsal(self).run()
        } else if recording != nil || soundsFolder != nil {
            SoundRecorder(self).run()
        }
        return isErrand
    }

    /// On a phone or tablet an app can only write among its own documents.
    private static func place(_ path: String, isDirectory: Bool = false) -> URL {
        #if os(macOS)
        URL(fileURLWithPath: path, isDirectory: isDirectory)
        #else
        URL.documentsDirectory.appending(path: path, directoryHint: isDirectory ? .isDirectory : .notDirectory)
        #endif
    }

    init(_ arguments: [String]) {
        var rest = arguments.dropFirst()
        while let a = rest.popFirst() {
            switch a {
            case "--frames": framesFolder = rest.popFirst().map { Self.place($0, isDirectory: true) }
            case "--at": times = rest.popFirst()?.split(separator: ",").compactMap { Float($0) } ?? times
            case "--size":
                let s = rest.popFirst()?.split(separator: "x").compactMap { Int($0) } ?? []
                if s.count == 2 { (width, height) = (s[0], s[1]) }
            case "--hour": hour = rest.popFirst().flatMap { Float($0) }
            case "--day": day = rest.popFirst()?.split(separator: ",").compactMap { Float($0) } ?? []
            case "--film": film = max(rest.popFirst().flatMap { Int($0) } ?? 0, 0)
            case "--play": plays = true
            case "--view": seesCrew = rest.popFirst() == "crew"
            case "--layer": number = min(max(rest.popFirst().flatMap { Int($0) } ?? 0, 0), 6)
            case "--level": number = min(max((rest.popFirst().flatMap { Int($0) } ?? 1) - 1, 0), 48)
            case "--screen": screen = rest.popFirst()
            case "--wonder": wonder = min(max((rest.popFirst().flatMap { Int($0) } ?? 1) - 1, 0), 6)
            case "--measure":
                measure = rest.popFirst().flatMap { Double($0) } ?? 20
                plays = true
            case "--think": thinks = max(rest.popFirst().flatMap { Float($0) } ?? 4, 0.4)
            case "--no-calm": isCalm = false
            case "--calm": isCalm = true
            case "--from-menu": startsInMenu = true
            case "--diary": keepsDiary = true
            case "--no-hdr": hasHDR = false
            case "--bench": bench = true
            case "--busiest": isBusiest = true
            case "--rehearse": rehearses = true
            case "--lap": lap = max(rest.popFirst().flatMap { Int($0) } ?? 0, 0)
            case "--window": staysInWindow = true
            case "--record-sound":
                recording = rest.popFirst().map { Self.place($0) }
                if let seconds = rest.first.flatMap({ Double($0) }) {
                    recordedSeconds = seconds
                    rest = rest.dropFirst()
                }
            case "--no-music": hasMusic = false
            case "--list-sounds": soundsFolder = rest.popFirst().map { Self.place($0, isDirectory: true) }
            default: break
            }
        }
    }
}
