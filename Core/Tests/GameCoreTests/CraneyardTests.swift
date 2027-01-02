import Foundation
import Testing
@testable import GameCore

@Suite struct CraneyardTests {
    private static let book: WonderBook? = {
        var root = URL(fileURLWithPath: #filePath)
        for _ in 0..<4 { root.deleteLastPathComponent() }
        func file(_ name: String) -> Data? { try? Data(contentsOf: root.appendingPathComponent("App/Resources/\(name).pack")) }
        guard let land = file("Wonders"), let buildings = file("Buildings") else { return nil }
        return WonderBook(land: land, buildings: buildings)
    }()
    private static let wonders = Wonder.allCases.filter { $0 != .giza }

    @Test func thePackHoldsSixWondersOfSevenLevels() throws {
        let book = try #require(Self.book)
        // the pyramid's stones are laid by hand; here is what comes with them, in the order SiteModel knows
        let giza = try #require(book[.giza])
        #expect(giza.stages[..<5].allSatisfy { !$0.isEmpty } && giza.pieces.allSatisfy { $0.stage < 5 && $0.part == nil })
        #expect(abs(giza.top - Worksite.apex) < 0.02 && abs(giza.half - Worksite.platformHalf) < 0.02 && abs(giza.front - Worksite.platformFront) < 0.02)
        // its steps stay inside the casing
        for p in giza.pieces where p.stage == 3 { #expect(p.low.y > Worksite.floor(2) - 0.1 && p.high.x > Worksite.half(2)) }
        for w in Self.wonders {
            let plan = try #require(book[w])
            #expect(plan.stages.allSatisfy { !$0.isEmpty })
            #expect(plan.stages.last!.upperBound == plan.pieces.count)
            #expect(plan.pieces.filter(\.isLast).count == 1 && plan.pieces.last!.isLast)
            let low = plan.pieces.map(\.low.y).min()!, high = plan.pieces.map(\.high.y).max()!, side = plan.pieces.map { max($0.high.x, -$0.low.x) }.max()!, front = plan.pieces.map(\.high.z).max()!
            print("crane: \(w) from \(low) to \(high) high (\(plan.top)), \(side) to the side (\(plan.half)), \(front) to the front (\(plan.front)), \(plan.pieces.count) pieces")
            #expect(low > -1.3 && high < plan.top + 0.6 && side < 5.6 && front < plan.front + 0.3)
        }
    }

    @Test func everyWonderHasALandOfItsOwn() throws {
        let book = try #require(Self.book)
        #expect(book.region(.giza) == nil)
        for w in Self.wonders {
            let land = try #require(book.region(w))
            #expect(land.away.count > 100 && land.close.count > 10 && !land.lamps.isEmpty)
            #expect(land.low < land.level && land.high > 0 && land.across > 100 && land.down > 100)
            #expect(land.covers + (land.across + 1) * (land.down + 1) * 3 <= book.data.count)
            for p in land.close + land.away { #expect((p.stuff != nil || book.shapes[p.shape].isPainted) && !book.shapes[p.shape].isBuilt) }
            for s in land.ships {
                // it sails on without a jump and never leaves its water
                var last = s.place(after: 0)
                #expect(abs(last.x - s.at.x) < 1.5)
                for i in 1..<40_000 {
                    let now = s.place(after: Float(i) * 0.1)
                    #expect(now.x > s.from - 0.01 && now.x < s.to + 0.01)
                    #expect(abs(now.x - last.x) < abs(s.speed) * 0.1 + 0.002)
                    let turned = abs(now.turn - last.turn).truncatingRemainder(dividingBy: 2 * Float.pi)
                    #expect(min(turned, 2 * Float.pi - turned) < 0.05)
                    last = now
                }
            }
        }
    }

    /// Every block that falls ends up in the wonder, by way of the trays, and the crane never jumps.
    @Test(arguments: wonders) func everyBlockGoesUp(_ w: Wonder) throws {
        let plan = try #require(Self.book?[w])
        for layer in [0, 3, 6] {
            let stones = RigidWorld(ground: -5.55)
            stones.fixed = [Fixed(centre: Vec3(0, -4.95, -0.2), half: Vec3(5.3, 0.6, 0.62))]
            let site = Craneyard(plan, layer: layer)
            site.place(centre: Vec3(11.2, -5.55, -21.5), turn: -0.05, foot: Vec3(9.7, -5.55, -6.6))
            let crew = Crew(site: site, stones: stones), loads = 40, keys = 3
            site.begin(layer: layer, loads: loads)
            crew.fit(halfWidth: 10)
            var dice = Dice(seed: 11), made = 0, laid = 0, handed = 0, clock: Float = 0, story = "", fastest: Float = 0, lowest: Float = 9, wheel = 0
            var last = site.trayPlaces.map(\.at), lastTip = site.tip, tipSpeed: Float = 0
            while !(made == loads && site.isBuilt && !crew.isBusy), clock < 260 {
                if made < loads, clock > Float(made) * 2 {
                    let n = made
                    if n % 13 == 5, n / 13 < keys {
                        stones.add(.keystone, at: Vec3(-1, 0, 1.1), half: Vec3(0.29, 0.29, 0.11), velocity: Vec3(0, 0, 0.5)).tag = n
                    } else {
                        stones.add(.block, at: Vec3(dice.range(-3.5, 3.5), dice.range(-3, 3), 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(dice.range(-1, 1), 2, 3.8))
                    }
                    made += 1
                }
                stones.step(1 / 120)
                stones.step(1 / 120)
                crew.update(1 / 60, mood: .work)
                clock += 1 / 60
                for e in crew.takeEvents() {
                    if case .laid = e { laid += 1 }
                    if case .handedOver = e { handed += 1 }
                }
                let now = site.trayPlaces.map(\.at)
                for (a, b) in zip(now, last) { fastest = max(fastest, length(a - b) * 60); lowest = min(lowest, a.y) }
                last = now
                tipSpeed = max(tipSpeed, length(site.tip - lastTip) * 60)
                lastTip = site.tip
                if let t = site.treader(0), t.speed > 0 { wheel += 1 }
                if Int(clock * 60) % 1200 == 0 { story += " \(Int(clock))s:\(site.loadsLaid)" }
            }
            print("crane: \(w) \(layer): \(Int(clock)) s," + story + ", trays up to \(fastest) fast, beam \(tipSpeed), wheel busy \(wheel / 60) s, handed over \(handed), laid \(laid), left \(crew.waiting)")
            for t in crew.workers where t.load != nil { print("crane: worker \(t.index) \(t.task) step \(t.step) of \(t.path.count) at \(site.local(t.at)) slot \(t.slot ?? -1)") }
            #expect(site.isBuilt && laid == loads && handed == loads - keys && crew.waiting == 0)
            #expect(site.honours.count == keys)
            #expect(site.ages.enumerated().allSatisfy { ($0.element >= 0) == (plan.pieces[$0.offset].stage <= layer) })
            #expect(fastest < 9 && lowest > -0.01)
            #expect(clock < 195)
        }
    }

    @Test func aStrikeStopsTheCrane() throws {
        let plan = try #require(Self.book?[.ephesus]), stones = RigidWorld(ground: -5.55), site = Craneyard(plan, layer: 2)
        site.place(centre: Vec3(11.2, -5.55, -21.5), turn: -0.05, foot: Vec3(9.7, -5.55, -6.6))
        let crew = Crew(site: site, stones: stones)
        site.begin(layer: 2, loads: 12)
        for i in 0..<12 { stones.add(.block, at: Vec3(Float(i) * 0.6 - 3, -2, 0.42), half: Vec3(0.21, 0.174, 0.19), velocity: Vec3(0, 1, 3.8)) }
        func run(_ seconds: Int, _ mood: Crew.Mood) { for _ in 0..<seconds * 60 { stones.step(1 / 120); stones.step(1 / 120); crew.update(1 / 60, mood: mood) } }
        var waited = 0
        while !site.trayPlaces.contains(where: { $0.at.y > 2 }), waited < 40 { run(1, .work); waited += 1 }
        run(2, .strike)
        let before = site.trayPlaces.map(\.at.y), laid = site.loadsLaid
        run(5, .strike)
        #expect(zip(before, site.trayPlaces.map(\.at.y)).allSatisfy { abs($0 - $1) < 0.01 } && site.loadsLaid == laid)
        run(90, .work)
        #expect(site.isBuilt && !crew.isBusy)
        site.finish()
        crew.celebrate(true)
        run(9, .cheer)
        #expect(site.casing == 1 && site.gone == 1)
    }

    /// In front of a finished wonder nobody stands in anybody else's place.
    @Test(arguments: [Wonder.babylon, .ephesus, .rhodes]) func everybodyHasAPlaceAtTheFeast(_ wonder: Wonder) throws {
        let plan = try #require(Self.book?[wonder]), stones = RigidWorld(ground: -5.55), site = Craneyard(plan, layer: Wonder.levels - 1)
        site.place(centre: Vec3(11.2, -5.55, -21.5), turn: -0.05, foot: Vec3(9.7, -5.55, -6.6))
        let crew = Crew(site: site, stones: stones)
        site.complete()
        crew.celebrate(true, atOnce: true)
        for _ in 0..<60 { crew.update(1 / 60, mood: .cheer) }
        var closest: Float = 100
        for i in 0..<crew.count {
            for j in 0..<i {
                let a = crew.place(i), b = crew.place(j)
                closest = min(closest, length(Vec3(a.x - b.x, 0, a.z - b.z)))
            }
        }
        print("crew: at the feast of \(wonder) the closest two stand \(closest) apart")
        #expect(closest > 0.5)
    }

    /// Each version of a building is plainer than the one before, and uses no point that a device does not load.
    @Test func plainerVersionsUseFewerPoints() throws {
        let book = try #require(Self.book)
        for w in Wonder.allCases {
            let plan = try #require(book[w])
            #expect(plan.pieces.allSatisfy { book.shapes[$0.shape].isBuilt })
        }
        var all = [0, 0, 0]
        for s in book.shapes where s.isBuilt {
            #expect(s.levels.count == 3 && s.places + s.points * WonderBook.pointSize <= book.buildings.count)
            for (i, l) in s.levels.enumerated() {
                all[i] += l.corners / 3
                #expect(l.corners % 3 == 0 && l.points <= (i == 0 ? s.points : s.levels[i - 1].points))
                let most = book.buildings.withUnsafeBytes { file in
                    (0..<l.corners).reduce(0) { max($0, l.hasWideIndices ? Int(file.loadUnaligned(fromByteOffset: l.indices + $1 * 4, as: UInt32.self)) : Int(file.loadUnaligned(fromByteOffset: l.indices + $1 * 2, as: UInt16.self))) }
                }
                #expect(most < max(l.points, 1))
            }
        }
        print("buildings: \(all) different triangles for Mac, tablet, phone")
        #expect(all[0] > all[1] && all[1] > all[2])
    }
}
