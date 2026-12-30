import Foundation
#if canImport(UIKit)
import UIKit
#endif

/// Notes twice a second how smoothly the game runs, wherever the player happens to be, so that one can see what they felt.
///
/// With `--diary` it prints its lines. On an iPhone or iPad it also writes them to a file `diary.txt` among the app's own documents, but
/// only if somebody has put a file of that name there from a Mac. Nothing ever leaves the device by itself.
final class Diary {
    private static let span = 0.5, most = 4 << 20
    private let prints: Bool
    private var file: FileHandle?
    private var written = 0
    private var time = 0.0, passed = 0.0
    private var refresh: [Double] = [], cpu: [Double] = [], gpu: [Double] = []

    init?(_ options: LaunchOptions) {
        prints = options.keepsDiary
        #if os(iOS)
        UIDevice.current.isBatteryMonitoringEnabled = true
        file = try? FileHandle(forWritingTo: URL.documentsDirectory.appending(path: "diary.txt"))
        written = file.flatMap { try? Int($0.seekToEnd()) } ?? 0
        #endif
        if !prints, file == nil { return nil }
        refresh.reserveCapacity(64)
        cpu.reserveCapacity(64)
        gpu.reserveCapacity(64)
        say("started \(Date.now.formatted(.iso8601))")
    }

    /// `place` is only asked for when a line is due.
    func add(refresh r: Double, cpu c: Double, gpu g: Double, size: Float, _ place: () -> String) {
        time += r
        passed += r
        refresh.append(r)
        cpu.append(c)
        gpu.append(g)
        guard passed >= Self.span else { return }
        func look(_ v: [Double]) -> (middle: Double, worst: Double) {
            let s = v.sorted()
            return (s[s.count / 2] * 1000, s[s.count - 1] * 1000)
        }
        let shown = look(refresh), work = look(cpu), drawn = look(gpu)
        say(String(format: "%7.1f s  %5.1f a second, longest %5.1f  cpu %4.1f %5.1f  gpu %5.1f %5.1f  %2.0f%%  ",
            time, Double(refresh.count) / passed, shown.worst, work.middle, work.worst, drawn.middle, drawn.worst, size * 100) + "\(place()), heat \(Heat.now)\(power)")
        passed = 0
        refresh.removeAll(keepingCapacity: true)
        cpu.removeAll(keepingCapacity: true)
        gpu.removeAll(keepingCapacity: true)
    }

    /// The battery's level tells what a run costs, and charging warms the phone as well. iOS rounds the level.
    private var power: String {
        #if os(iOS)
        let device = UIDevice.current
        let state = switch device.batteryState {
        case .unplugged: ""
        case .charging: ", charging"
        case .full: ", full and on power"
        default: ", power unknown"
        }
        return device.batteryLevel < 0 ? state : String(format: ", battery %.0f%%", device.batteryLevel * 100) + state
        #else
        return ""
        #endif
    }
    private func say(_ line: String) {
        if prints {
            print(line)
            fflush(stdout)
        }
        guard let file, written < Self.most else { return }
        let bytes = Data((line + "\n").utf8)
        written += bytes.count
        try? file.write(contentsOf: bytes)
    }
}
