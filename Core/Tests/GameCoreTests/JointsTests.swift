import Foundation
import Testing
@testable import GameCore

@Suite struct JointsTests {
    private func helpers(_ b: [Bone]) -> [Bone] {
        var out = [Bone](repeating: .zero, count: Skeleton.helperCount)
        out.withUnsafeMutableBufferPointer { to in b.withUnsafeBufferPointer { Skeleton.helpers($0.baseAddress!, into: to.baseAddress!) } }
        return out
    }
    private func solve(_ pose: Pose, _ root: Skeleton.Root = .init(at: Vec3(3, -5, 1), yaw: 0.7, scale: 0.8)) -> [Bone] {
        var b = [Bone](repeating: .zero, count: Skeleton.boneCount)
        b.withUnsafeMutableBufferPointer { _ = Skeleton.solve(pose, root, girth: 1, into: $0.baseAddress!) }
        return b
    }

    @Test func helpersOfABodyAtRestDoNothing() {
        for h in helpers([Bone](repeating: Bone(x: Vec3(1, 0, 0), y: Vec3(0, 1, 0), z: Vec3(0, 0, 1), t: .zero), count: Skeleton.boneCount)) {
            for p in [Vec3(0.3, 1.2, 0), Vec3(-0.1, 0.4, 0.05), Vec3(0.02, 1.4, -0.1)] { #expect(length(h.point(p) - p) < 1e-4) }
        }
    }

    /// Skin that hangs on two bones that belong together must not tear: both leave the joint between them where it is.
    @Test func helpersMeetInTheJoints() {
        for k in 0..<240 {
            let b = solve(Acting.walk(phase: Float(k) * 0.05, speed: 0.5 + Float(k % 7) * 0.4, load: Float(k % 3) * 0.5)), h = helpers(b)
            for (i, m) in [(0, Float(1)), (1, -1)] {
                let own = { (p: Vec3) in Vec3(p.x * m, p.y, p.z) }, n = i * 11, a = 5 + i * 3, l = 11 + i * 3
                for (helper, bone, joint) in [(0, a, Skeleton.shoulder), (1, a, Skeleton.shoulder), (2, a, Skeleton.shoulder), (3, a, Skeleton.shoulder), (2, a, Skeleton.elbow), (3, a, Skeleton.elbow), (4, a, Skeleton.elbow), (5, a, Skeleton.elbow),
                                              (6, a + 1, Skeleton.wrist), (7, a + 1, Skeleton.wrist), (6, a + 1, Skeleton.elbow), (8, l, Skeleton.hip), (9, l, Skeleton.knee), (10, l, Skeleton.knee)] {
                    #expect(length(h[n + helper].point(own(joint)) - b[bone].point(own(joint))) < 0.012, "\(helper) of \(i)")
                }
            }
        }
    }

    @Test func musclesFollowTheWorkWithoutJumps() {
        let life = Life(plainFigure(3))
        var doing = Doing(ground: -5), last = SIMD64<Float>.zero, most: Float = 0, bent: Float = 0, still: Float = 1
        for k in 0..<3600 {
            let load: Float = k / 600 % 2 == 1 ? 1 : 0
            (doing.load, doing.hold, doing.effort) = (load, load, load * 0.7)
            solve(Acting.walk(phase: Float(k) * 0.03, speed: 1.2, load: load)).withUnsafeBufferPointer { life.step(1 / 60, $0.baseAddress!, doing) }
            let s = life.body
            #expect(s.min() >= 0 && s.max() <= 1)
            for i in BodyShape.biceps.rawValue * 2..<BodyShape.allCases.count * 2 where k > 0 { most = max(most, abs(s[i] - last[i])) }  // the first ones go with the joints, however fast those are
            last = s
            let n = BodyShape.relax.rawValue * 2, b = BodyShape.biceps.rawValue * 2
            if k % 600 == 599 { if load > 0 { bent = s[b]; #expect(s[n] < 0.05) } else { still = s[b]; #expect(s[n] > 0.9) } }  // hands that hold keep their grip
        }
        print("joints: no muscle changes by more than \(most) in a frame, biceps \(still) free and \(bent) with a stone")
        #expect(most < 0.25 && bent > still + 0.3)
    }

    @Test func bendingCostsLittle() {
        let poses = (0..<20).map { solve(Acting.walk(phase: Float($0) * 0.3, speed: 1.2, load: 0.5)) }
        var out = [Bone](repeating: .zero, count: Skeleton.helperCount), sum = SIMD64<Float>.zero
        let from = DispatchTime.now().uptimeNanoseconds, times = 500
        for _ in 0..<times {
            for b in poses {
                b.withUnsafeBufferPointer { b in
                    out.withUnsafeMutableBufferPointer { Skeleton.helpers(b.baseAddress!, into: $0.baseAddress!) }
                    sum += Bends(b.baseAddress!).shapes(load: 0.5, effort: 0.5, grip: .zero, hold: 1)
                }
            }
        }
        let each = Double(DispatchTime.now().uptimeNanoseconds - from) / 1e6 / Double(times)
        print("joints: \(each) ms for the bends of 20 people")
        #expect(sum.max() > 0 && each < 5)
    }
}
