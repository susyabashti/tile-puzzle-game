import CoreGraphics
import Foundation

/// Rune artwork. Every symbol is drawn as vector paths, then turned into distance fields that the carving uses
/// for its height, its normals and its outline.
struct Glyph {
    static let size = 512
    /// Bottom row first: silhouette, engraved lines, raised parts, inflation.
    let fields: [Float]
    /// The silhouette alone.
    let outline: [Float]
}

private let turn = CGFloat.pi * 2

/// A pen that draws in a 100-unit square around the origin, y pointing down.
private struct Pen {
    let c: CGContext
    typealias P = (CGFloat, CGFloat)

    private func path(_ points: [P]) {
        c.beginPath()
        for (i, p) in points.enumerated() { i == 0 ? c.move(to: CGPoint(x: p.0, y: p.1)) : c.addLine(to: CGPoint(x: p.0, y: p.1)) }
        c.closePath()
    }
    func fill(_ points: [P]) { path(points); c.fillPath() }
    func blob(_ points: [P], _ r: CGFloat) {
        c.setLineWidth(r * 2)
        path(points)
        c.drawPath(using: .fillStroke)
    }
    func disc(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat) { oval(x, y, r, r) }
    func oval(_ x: CGFloat, _ y: CGFloat, _ a: CGFloat, _ b: CGFloat) { c.fillEllipse(in: CGRect(x: x - a, y: y - b, width: 2 * a, height: 2 * b)) }
    func ring(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat, _ w: CGFloat, _ a0: CGFloat = 0, _ a1: CGFloat = turn) {
        c.setLineWidth(w)
        c.beginPath()
        c.addArc(center: CGPoint(x: x, y: y), radius: r, startAngle: a0, endAngle: a1, clockwise: false)
        c.strokePath()
    }
    func line(_ w: CGFloat, _ p: CGFloat...) {
        c.setLineWidth(w)
        c.beginPath()
        c.move(to: CGPoint(x: p[0], y: p[1]))
        for i in stride(from: 2, to: p.count, by: 2) { c.addLine(to: CGPoint(x: p[i], y: p[i + 1])) }
        c.strokePath()
    }
    private func bends(_ b: [CGFloat]) {
        c.move(to: CGPoint(x: b[0], y: b[1]))
        for i in stride(from: 2, to: b.count, by: 6) {
            c.addCurve(to: CGPoint(x: b[i + 4], y: b[i + 5]), control1: CGPoint(x: b[i], y: b[i + 1]), control2: CGPoint(x: b[i + 2], y: b[i + 3]))
        }
    }
    func curve(_ w: CGFloat, _ b: CGFloat...) {
        c.setLineWidth(w)
        c.beginPath()
        bends(b)
        c.strokePath()
    }
    func shape(_ b: CGFloat...) {
        c.beginPath()
        bends(b)
        c.closePath()
    }
    func dots(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat, _ n: Int, _ s: CGFloat) {
        for i in 0..<n {
            let a = (CGFloat(i) + 0.5) * turn / CGFloat(n)
            disc(x + cos(a) * r, y + sin(a) * r, s)
        }
    }
    func turned(_ a: CGFloat, _ body: () -> Void) {
        c.saveGState()
        c.rotate(by: a)
        body()
        c.restoreGState()
    }
    func mirrored(_ body: () -> Void) {
        body()
        c.saveGState()
        c.scaleBy(x: -1, y: 1)
        body()
        c.restoreGState()
    }
    func erasing(_ body: () -> Void) {
        c.setBlendMode(.destinationOut)
        body()
        c.setBlendMode(.normal)
    }

    func petal(_ p: (angle: CGFloat, length: CGFloat, width: CGFloat), then draw: () -> Void) {
        c.saveGState()
        c.translateBy(x: 0, y: 29)
        c.rotate(by: p.angle)
        let w = p.width, l = p.length
        shape(0, 0, -w * 1.05, -l * 0.28, -w * 1.1, -l * 0.66, 0, -l, w * 1.1, -l * 0.66, w * 1.05, -l * 0.28, 0, 0)
        draw()
        c.restoreGState()
    }
    func teardrop(_ top: CGFloat, _ w: CGFloat, _ bottom: CGFloat) {
        shape(0, bottom, -w * 0.55, bottom - 9, -w * 1.32, top + 24, -w * 0.92, top + 11,
              -w * 0.62, top - 1, -w * 0.3, top, 0, top,
              w * 0.3, top, w * 0.62, top - 1, w * 0.92, top + 11,
              w * 1.32, top + 24, w * 0.55, bottom - 9, 0, bottom)
        c.fillPath()
    }
}

private struct Artwork {
    let silhouette: (Pen) -> Void
    let engraved: (Pen) -> Void
    let raised: (Pen) -> Void
}

private let petals: [(angle: CGFloat, length: CGFloat, width: CGFloat)] = [(-1.13, 50, 17), (1.13, 50, 17), (-0.56, 62, 19), (0.56, 62, 19), (0, 72, 18)]

private let artworks: [Artwork] = [
    // Sun
    Artwork(
        silhouette: { p in
            for i in 0..<8 {
                let l: CGFloat = i % 2 == 1 ? 36 : 43
                p.turned(CGFloat(i) * turn / 8) { p.blob([(-6.5, -17), (6.5, -17), (1.2, -l), (-1.2, -l)], 2.4) }
            }
            p.disc(0, 0, 25)
        },
        engraved: { p in
            p.ring(0, 0, 22, 1.5)
            p.ring(0, 0, 16.2, 1.2)
            p.dots(0, 0, 19.1, 24, 0.85)
            for i in 0..<8 {
                let a = CGFloat(i) * turn / 8 - turn / 4, l: CGFloat = i % 2 == 1 ? 32 : 39
                p.line(1, cos(a) * 26, sin(a) * 26, cos(a) * l, sin(a) * l)
            }
        },
        raised: { $0.disc(0, 0, 13.5) }),
    // Eye of Horus
    Artwork(
        silhouette: { p in
            p.c.setLineWidth(6)
            p.shape(-43, -1, -26, -23, 10, -27, 39, -3, 16, 15, -20, 17, -43, -1)
            p.c.drawPath(using: .fillStroke)
            p.curve(9, -42, -15, -24, -39, 14, -43, 43, -21)
            p.c.beginPath()
            p.c.move(to: CGPoint(x: -42, y: -14))
            p.c.addCurve(to: CGPoint(x: 40, y: -20), control1: CGPoint(x: -24, y: -36), control2: CGPoint(x: 14, y: -40))
            p.c.addLine(to: CGPoint(x: 39, y: -3))
            p.c.addLine(to: CGPoint(x: -43, y: -1))
            p.c.closePath()
            p.c.fillPath()
            p.blob([(-11, 10), (-1, 11), (-7, 38), (-11, 36)], 2.6)
            p.curve(7.5, 9, 9, 13, 26, 26, 38, 36, 31, 42, 26, 37, 17, 30, 21)
        },
        engraved: { p in
            p.curve(2.2, -46, -6, -26, -28, 12, -32, 44, -8)
            p.ring(-3, -4, 13.6, 1.7)
            for i in 0..<15 {
                let u = CGFloat(i) / 14, x = -36 + u * 70, y = -20 - sin(u * 3.1) * 12.5 + u * 1.5
                p.line(0.8, x, y - 2.6, x + 2.6, y + 3.6)
            }
            p.curve(1, -36, 1, -20, 11.5, 14, 10, 31, -1.5)
            for i in 0..<4 { p.line(0.9, -11, 16 + CGFloat(i) * 5, -4, 17.5 + CGFloat(i) * 5) }
            for i in 0..<12 {
                let a = (CGFloat(i) + 0.5) * turn / 12
                p.line(0.8, -3 + cos(a) * 10.4, -4 + sin(a) * 10.4, -3 + cos(a) * 12.4, -4 + sin(a) * 12.4)
            }
        },
        raised: { $0.disc(-3, -4, 9.5) }),
    // Scarab
    Artwork(
        silhouette: { p in
            p.mirrored {
                p.line(6.4, -13, -20, -29, -26, -26, -42)
                p.line(6.4, -18, 4, -38, -1, -43, 13)
                p.line(6.4, -16, 20, -35, 25, -33, 43)
            }
            p.oval(0, 12, 24, 30)
            p.oval(0, -17, 20, 14)
            p.oval(0, -31, 12, 9)
        },
        engraved: { p in
            p.line(1.8, 0, -6, 0, 41)
            p.curve(2, -24, 0, -14, -9, 14, -9, 24, 0)
            p.curve(1.8, -15, -27, -8, -21, 8, -21, 15, -27)
            p.mirrored {
                p.curve(0.9, -5, -3.5, -6, 12, -6, 26, -4, 38)
                p.curve(0.9, -10, -1.5, -12, 12, -12, 25, -8.5, 35)
                p.curve(0.9, -15, 0.8, -18, 11, -18, 22, -14, 30)
                p.line(0.9, -5, -38, -3.4, -33)
                p.line(0.9, -9, -35.5, -6, -31.5)
                p.line(0.9, -23.5, -24.5, -28.4, -21.5)
                p.line(0.9, -31, -0.5, -30, 4.2)
                p.line(0.9, -28, 21.5, -28.5, 26)
            }
        },
        raised: { $0.oval(0, -15.5, 11.5, 6) }),
    // Ankh
    Artwork(
        silhouette: { p in
            p.teardrop(-46, 22, 6)
            p.erasing { p.teardrop(-34, 10.5, -6) }
            p.mirrored { p.blob([(2, -1), (-31, -5), (-31, 13), (2, 9)], 2.6) }
            p.blob([(-5.5, 2), (5.5, 2), (10, 43), (-10, 43)], 2.6)
        },
        engraved: { p in
            p.mirrored {
                p.line(1.4, -26.5, -8, -26.5, 17)
                p.line(1.4, -23.5, -8, -23.5, 17)
                p.line(0.9, -20, 4, -10.5, 4)
                for i in 0..<9 {
                    let a = -1.9 + CGFloat(i) * 0.40, x = -sin(a + 1.9) * 15.6, y = -26 - cos(a + 1.9) * 14.5
                    if y < -14 { p.line(0.8, x * 0.86, y * 0.97 - 0.6, x * 1.12, y * 1.04 + 1) }
                }
            }
            p.line(1.4, -14, 38, 14, 38)
            p.line(1.4, -14, 34.6, 14, 34.6)
            p.line(0.9, 0, 15, 0, 31)
            p.mirrored { p.line(0.9, -3.6, 15, -4.8, 31) }
        },
        raised: { $0.disc(0, 4, 6.6) }),
    // Lotus
    Artwork(
        silhouette: { p in
            for q in petals { p.petal(q) { p.c.fillPath() } }
            p.blob([(-10, 26), (10, 26), (5, 40), (-5, 40)], 3)
        },
        engraved: { p in
            for q in petals {
                p.erasing { p.petal(q) { p.c.fillPath() } }
                p.petal(q) { p.c.setLineWidth(1.7); p.c.strokePath() }
                p.c.saveGState()
                p.c.translateBy(x: 0, y: 29)
                p.c.rotate(by: q.angle)
                let l = q.length, w = q.width
                for k in [CGFloat(-0.5), 0, 0.5] {
                    p.curve(0.9, k * 6, -l * 0.42, k * w * 1.1, -l * 0.6, k * w * 0.85, -l * 0.74, k * w * 0.35, -l * 0.86)
                }
                p.c.restoreGState()
            }
            p.curve(1.6, -15, 27, -6, 33, 6, 33, 15, 27)
            p.line(1, -8, 35.5, 8, 35.5)
        },
        raised: { $0.teardrop(-14, 6.2, 18) }),
    // Moon
    Artwork(
        silhouette: { p in
            p.disc(0, 4, 41)
            p.erasing { p.disc(0, -17, 33.5) }
            p.disc(0, -5, 23)
        },
        engraved: { p in
            p.ring(0, -5, 23, 2, 0.12, .pi - 0.12)
            p.ring(0, -5, 16.6, 1.2)
            p.dots(0, -5, 19.7, 22, 0.85)
            p.ring(0, 2.5, 34.5, 1, 0.42, .pi - 0.42)
            for i in 0..<11 {
                let a = 0.62 + CGFloat(i) * (.pi - 1.24) / 10
                p.disc(cos(a) * 30.6, 1 + sin(a) * 30.6, 0.9)
            }
        },
        raised: { $0.disc(0, -5, 13.6) }),
    // Star
    Artwork(
        silhouette: { p in
            p.blob((0..<16).map { i in
                let r: CGFloat = i % 2 == 1 ? 24 : 42, a = CGFloat(i) * turn / 16 - turn / 4
                return (cos(a) * r, sin(a) * r)
            }, 2.6)
        },
        engraved: { p in
            for i in 0..<8 {
                let a = (CGFloat(i) + 0.5) * turn / 8, b = a - turn / 16
                p.line(1.4, cos(a) * 16, sin(a) * 16, cos(a) * 27, sin(a) * 27)
                p.line(0.9, cos(b) * 20, sin(b) * 20, cos(b) * 37, sin(b) * 37)
            }
            p.ring(0, 0, 15.8, 1.6)
            p.dots(0, 0, 13, 16, 0.8)
        },
        raised: { $0.disc(0, 0, 10) }),
    // Keystone: a pyramid under a sun
    Artwork(
        silhouette: { p in
            p.blob([(0, -16), (33, 32), (-33, 32)], 3)
            p.disc(0, -32, 8)
        },
        engraved: { p in
            let courses: [(CGFloat, [CGFloat])] = [(24, [-26, -13, 0, 13, 26]), (14, [-19, -6.5, 6.5, 19]), (4, [-12, 0, 12]), (-5, [-5.5, 5.5])]
            for (y, xs) in courses {
                p.line(1.6, -42, y, 42, y)
                for x in xs { p.line(1.5, x, y, x, y + 10) }
            }
        },
        raised: { _ in }),
]

extension Glyph {
    static func build(_ index: Int, scale: CGFloat) -> Glyph {
        let s = size, art = artworks[index]
        var layers = [art.silhouette, art.engraved, art.raised].map { draw in distances(coverage(scale: scale, draw), s, s).map { $0 / Float(s) } }
        layers.append(inflate(layers[0], s))
        var out = [Float](repeating: 0, count: s * s * 4)
        for j in 0..<4 { for k in 0..<s * s { out[k * 4 + j] = min(max(layers[j][k], -1), 1) } }
        return Glyph(fields: out, outline: layers[0])
    }

    /// How much of each pixel the drawing covers. Rows come out bottom first because y points down in the artwork.
    private static func coverage(scale: CGFloat, _ draw: (Pen) -> Void) -> [UInt8] {
        let s = size
        let c = CGContext(
            data: nil, width: s, height: s, bitsPerComponent: 8, bytesPerRow: s * 4, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        c.translateBy(x: CGFloat(s) / 2, y: CGFloat(s) / 2)
        c.scaleBy(x: CGFloat(s) * scale / 100, y: CGFloat(s) * scale / 100)
        c.setFillColor(red: 1, green: 1, blue: 1, alpha: 1)
        c.setStrokeColor(red: 1, green: 1, blue: 1, alpha: 1)
        c.setLineCap(.round)
        c.setLineJoin(.round)
        draw(Pen(c: c))
        let d = c.data!.assumingMemoryBound(to: UInt8.self)
        return (0..<s * s).map { d[$0 * 4 + 3] }
    }

    /// Exact distance in pixels to the edge of an antialiased mask (Felzenszwalb and Huttenlocher), negative inside.
    static func distances(_ mask: [UInt8], _ w: Int, _ h: Int) -> [Float] {
        let far = 1e12
        var outside = [Double](repeating: 0, count: w * h), inside = outside
        for k in 0..<w * h {
            let x = Double(mask[k]) / 255
            if x >= 0.995 { inside[k] = far } else if x <= 0.005 { outside[k] = far } else {
                let e = 0.5 - x
                outside[k] = e > 0 ? e * e : 0
                inside[k] = e < 0 ? e * e : 0
            }
        }
        func pass(_ f: UnsafeMutablePointer<Double>, _ d: UnsafeMutablePointer<Double>, _ v: UnsafeMutablePointer<Int>, _ z: UnsafeMutablePointer<Double>, _ s: Int, _ step: Int) {
            v[0] = 0
            z[0] = -far
            z[1] = far
            for q in 0..<s { d[q] = f[q * step] }
            var k = 0
            for q in 1..<s {
                let fq = d[q] + Double(q * q)
                var t = 0.0
                repeat {
                    let r = v[k]
                    t = (fq - d[r] - Double(r * r)) / Double(q - r) / 2
                    if t <= z[k] { k -= 1 } else { break }
                } while k > -1
                k += 1
                v[k] = q
                z[k] = t
                z[k + 1] = far
            }
            k = 0
            for q in 0..<s {
                while z[k + 1] < Double(q) { k += 1 }
                let r = v[k]
                f[q * step] = d[r] + Double((q - r) * (q - r))
            }
        }
        let n = max(w, h)
        var d = [Double](repeating: 0, count: n), z = [Double](repeating: 0, count: n + 1), v = [Int](repeating: 0, count: n)
        func run(_ field: inout [Double]) {
            field.withUnsafeMutableBufferPointer { f in
                for x in 0..<w { pass(f.baseAddress! + x, &d, &v, &z, h, w) }
                for y in 0..<h { pass(f.baseAddress! + y * w, &d, &v, &z, w, 1) }
            }
        }
        run(&outside)
        run(&inside)
        return (0..<w * h).map { Float(outside[$0].squareRoot() - inside[$0].squareRoot()) }
    }

    /// Fills the outline like a cushion: a Poisson equation solved inside it, coarse to fine.
    private static func inflate(_ sd: [Float], _ s: Int) -> [Float] {
        var last: [Float] = [], lastSize = 0
        for n in [48, 96, 192] {
            var u = [Float](repeating: 0, count: n * n)
            var inside = [Bool](repeating: false, count: n * n)
            let h2 = 4 / Float(n * n)
            for y in 1..<n - 1 {
                for x in 1..<n - 1 {
                    let sx = Int((Float(x) + 0.5) * Float(s) / Float(n)), sy = Int((Float(y) + 0.5) * Float(s) / Float(n))
                    guard sd[sy * s + sx] < 0 else { continue }
                    inside[y * n + x] = true
                    if lastSize > 0 { u[y * n + x] = last[(y >> 1) * lastSize + (x >> 1)] }
                }
            }
            for _ in 0..<70 {
                for colour in 0..<2 {
                    for y in 1..<n - 1 {
                        for x in stride(from: 1 + ((y + colour) & 1), to: n - 1, by: 2) {
                            let k = y * n + x
                            if inside[k] { u[k] += 1.7 * ((u[k - 1] + u[k + 1] + u[k - n] + u[k + n] + h2) / 4 - u[k]) }
                        }
                    }
                }
            }
            last = u
            lastSize = n
        }
        let n = lastSize
        var out = [Float](repeating: 0, count: s * s)
        for y in 0..<s {
            for x in 0..<s {
                let fx = min(Float(n) - 1.001, max(0, (Float(x) + 0.5) * Float(n) / Float(s) - 0.5))
                let fy = min(Float(n) - 1.001, max(0, (Float(y) + 0.5) * Float(n) / Float(s) - 0.5))
                let ix = Int(fx), iy = Int(fy), tx = fx - Float(ix), ty = fy - Float(iy)
                let a = last[iy * n + ix], b = last[iy * n + ix + 1], c = last[(iy + 1) * n + ix], d = last[(iy + 1) * n + ix + 1]
                out[y * s + x] = max(0, (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty)
            }
        }
        return out
    }
}
