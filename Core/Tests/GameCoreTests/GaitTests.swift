import Testing
@testable import GameCore

@Suite struct GaitTests {
    /// While the sole is flat it stays where it is on the ground, at every speed.
    @Test func feetDoNotSlide() {
        for (speed, load) in [(Float(0.5), Float(0)), (0.9, 0), (1.4, 0), (1.9, 0), (1.3, 1), (1.7, 1)] {
            let g = Gait.walking(speed, load), step: Float = 0.01
            #expect(abs(g.rate * g.length - speed) < 0.001)
            var worst: Float = 0
            for i in 16..<30 {
                let u = Float(i) * step * g.duty / 0.5
                let a = Acting.walk(phase: u, speed: speed, load: load).leftFoot, b = Acting.walk(phase: u + 0.001, speed: speed, load: load).leftFoot
                worst = max(worst, abs((b.at.z - a.at.z) / 0.001 * g.rate + speed) / speed)
            }
            print("gait: at \(speed) m/s \(Int(g.rate * 120)) steps a minute of \(g.length / 2) m, sliding \(worst)")
            #expect(worst < 0.12)
        }
    }

    /// People take between 90 and 150 steps a minute, and nothing jumps from one moment to the next.
    @Test func theWalkIsHumanAndSmooth() {
        for speed in [Float(1.1), 1.4, 1.6] {
            let steps = Gait.walking(speed, 0).rate * 120
            #expect(steps > 90 && steps < 150)
        }
        let running = Gait.running(3).rate * 120
        #expect(running > 150 && running < 185)
        for run in [Float(0), 0.5, 1] {
            var last = Acting.walk(phase: 0, speed: 2, load: 0, run: run), most: Float = 0, lowest: Float = 1
            for i in 1...400 {
                let p = Acting.walk(phase: Float(i) / 200, speed: 2, load: 0, run: run)
                for (a, b) in [(p.leftFoot.at, last.leftFoot.at), (p.rightFoot.at, last.rightFoot.at), (p.leftHand.at, last.leftHand.at), (p.hip, last.hip)] {
                    most = max(most, length(a - b))
                }
                lowest = min(lowest, p.leftFoot.at.y, p.rightFoot.at.y)
                last = p
            }
            print("gait: run \(run), most in one two-hundredth of a cycle \(most) m, lowest ankle \(lowest)")
            #expect(most < 0.06 && lowest > 0.05)
        }
    }

    /// The arm swings with the leg of the other side.
    @Test func armsSwingAgainstTheLegs() {
        var together: Float = 0
        for i in 0..<50 {
            let p = Acting.walk(phase: Float(i) / 50, speed: 1.4, load: 0)
            together += (p.leftFoot.at.z - p.rightFoot.at.z) * (p.leftHand.at.z - p.rightHand.at.z)
        }
        #expect(together < 0)
    }

    /// Stepping from one stand to another, one foot is always on the ground.
    @Test func oneFootStaysDown() {
        let a = Acting.walk(phase: 0.02, speed: 1.4, load: 0), b = Pose()
        for i in 0...50 {
            let p = Pose.stepping(a, b, Float(i) / 50)
            #expect(min(p.leftFoot.at.y, p.rightFoot.at.y) < 0.135)
        }
        #expect(length(Pose.stepping(a, b, 1).leftFoot.at - b.leftFoot.at) < 0.001)
    }
}
