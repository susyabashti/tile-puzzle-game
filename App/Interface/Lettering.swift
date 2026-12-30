import CoreGraphics
import CoreText
import Foundation
import Metal
import simd

extension Fonts {
    enum Face { case title, number, numberBold }

    private static let marcellus = load("Marcellus-Regular"), philosopher = load("Philosopher-Regular"), philosopherBold = load("Philosopher-Bold")

    static func face(_ f: Face, size: CGFloat) -> CTFont {
        let font: CGFont? = switch f {
        case .title: marcellus
        case .number: philosopher
        case .numberBold: philosopherBold
        }
        guard let font else { fatalError("A font is missing from the app.") }
        return CTFontCreateWithGraphicsFont(font, size, nil, nil)
    }
    static func title(size: CGFloat) -> CTFont { face(.title, size: size) }
    static func capHeight(_ f: CTFont) -> CGFloat { CTFontGetCapHeight(f) }

    struct Line {
        let line: CTLine
        let width: CGFloat
        func draw(_ c: CGContext) { CTLineDraw(line, c) }
    }
    static func line(_ s: String, _ font: CTFont, colour: CGColor = CGColor(gray: 1, alpha: 1), tracking: CGFloat = 0) -> Line {
        let l = CTLineCreateWithAttributedString(written(s, font, colour, tracking))
        return Line(line: l, width: CGFloat(CTLineGetTypographicBounds(l, nil, nil, nil)) - tracking)
    }
    fileprivate static func written(_ s: String, _ font: CTFont, _ colour: CGColor = CGColor(gray: 1, alpha: 1), _ tracking: CGFloat = 0) -> CFAttributedString {
        let a: [CFString: Any] = [kCTFontAttributeName: font, kCTForegroundColorAttributeName: colour, kCTKernAttributeName: tracking]
        return CFAttributedStringCreate(nil, s as CFString, a as CFDictionary)!
    }
}

/// Words and small drawings as pictures, made when they are first needed and forgotten when nobody has asked for a while.
final class Lettering {
    /// Red is the shape itself, green is the same shape out of focus, for its shadow.
    struct Word {
        let picture: MTLTexture
        /// In pixels: how wide the words are, and where their beginning and their baseline lie in the picture.
        let width: Float
        let left: Float
        let baseline: Float
        fileprivate(set) var used = 0
    }
    private enum Key: Hashable {
        case words(String, Fonts.Face, Int)
        case icon(Icon, Int, Int)
    }

    private let device: MTLDevice
    private var words: [Key: Word] = [:]
    private var wrapped: [String: [String]] = [:]
    private var clock = 0

    init(_ device: MTLDevice) { self.device = device }

    /// Once a frame.
    func tidy() {
        clock += 1
        guard clock % 60 == 0 else { return }
        words = words.filter { key, word in
            var frames = 1200
            if case .words(_, .number, _) = key { frames = 120 }  // a running score shows another number in every frame, and none of them twice
            return clock - word.used < frames
        }
        if wrapped.count > 200 { wrapped.removeAll() }
    }

    func word(_ s: String, _ face: Fonts.Face, size: Float) -> Word {
        let key = Key.words(s, face, Int((size * 4).rounded()))
        if words[key] == nil {
            let font = Fonts.face(face, size: CGFloat(size)), l = Fonts.line(s, font)
            let up = CTFontGetAscent(font).rounded(.up), down = CTFontGetDescent(font).rounded(.up), pad = CGFloat((size * 0.16 + 6).rounded(.up))
            let w = Int((l.width + 2 * pad).rounded(.up)), h = Int(up + down + 2 * pad)
            let t = picture(w, h, blur: max(1, Int((size * 0.075).rounded()))) { c in
                c.textPosition = CGPoint(x: pad, y: pad + down)
                l.draw(c)
            }
            words[key] = Word(picture: t, width: Float(l.width), left: Float(pad), baseline: Float(pad + up))
        }
        words[key]!.used = clock
        return words[key]!
    }
    /// How far below the top of a line of text its baseline lies, for lines that are `height` apart.
    func baseline(_ face: Fonts.Face, size: Float, height: Float) -> Float {
        let f = Fonts.face(face, size: CGFloat(size)), up = Float(CTFontGetAscent(f)), down = Float(CTFontGetDescent(f))
        return (height - up - down) / 2 + up
    }

    /// Breaks a text into lines that fit.
    func lines(_ s: String, _ face: Fonts.Face, size: Float, width: Float) -> [String] {
        let key = "\(size)|\(width)|\(s)"
        if let done = wrapped[key] { return done }
        var out: [String] = []
        for part in s.split(separator: "\n", omittingEmptySubsequences: false).map(String.init) {
            let text = part as NSString, setter = CTTypesetterCreateWithAttributedString(Fonts.written(part, Fonts.face(face, size: CGFloat(size))))
            var at = 0
            while at < text.length {
                let n = max(1, CTTypesetterSuggestLineBreak(setter, at, Double(width)))
                out.append(text.substring(with: NSRange(location: at, length: n)).trimmingCharacters(in: .whitespaces))
                at += n
            }
        }
        wrapped[key] = out
        return out
    }

    /// A line drawing in a square of `size` pixels. `line` is in the 24 units that icons are drawn in.
    func icon(_ i: Icon, size: Float, line: Float) -> Word {
        let key = Key.icon(i, Int((size * 4).rounded()), Int(line * 100))
        if words[key] == nil {
            let pad = 8, s = Int(size.rounded(.up)), k = CGFloat(size) / 24
            let t = picture(s + 2 * pad, s + 2 * pad, blur: 2) { c in
                c.translateBy(x: CGFloat(pad), y: CGFloat(pad + s))
                c.scaleBy(x: k, y: -k)
                c.setLineWidth(CGFloat(line))
                c.setLineCap(.round)
                c.setLineJoin(.round)
                i.draw(c)
            }
            words[key] = Word(picture: t, width: size, left: Float(pad), baseline: Float(pad))
        }
        words[key]!.used = clock
        return words[key]!
    }

    private func picture(_ w: Int, _ h: Int, blur: Int, _ draw: (CGContext) -> Void) -> MTLTexture {
        let c = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue)!
        c.setAllowsFontSmoothing(false)
        c.setStrokeColor(gray: 1, alpha: 1)
        c.setFillColor(gray: 1, alpha: 1)
        draw(c)
        let d = c.data!.assumingMemoryBound(to: UInt8.self)
        let soft = blurred(blurred((0..<w * h).map { Float(d[$0]) }, w, h, blur), w, h, blur)
        var out = [UInt8](repeating: 0, count: w * h * 2)
        for k in 0..<w * h {
            out[k * 2] = d[k]
            out[k * 2 + 1] = UInt8(min(255, soft[k]))
        }
        let t = device.makeTexture(descriptor: .texture2DDescriptor(pixelFormat: .rg8Unorm, width: w, height: h, mipmapped: false))!
        t.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: out, bytesPerRow: w * 2)
        return t
    }
    /// The mean over a small box, across and then down.
    private func blurred(_ v: [Float], _ w: Int, _ h: Int, _ r: Int) -> [Float] {
        func pass(_ from: [Float], _ n: Int, _ m: Int, _ step: Int, _ row: Int) -> [Float] {
            var out = from
            let k = 1 / Float(2 * r + 1)
            for j in 0..<m {
                var sum: Float = 0
                for i in -r..<n {
                    if i + r < n { sum += from[j * row + (i + r) * step] }
                    if i - r - 1 >= 0 { sum -= from[j * row + (i - r - 1) * step] }
                    if i >= 0 { out[j * row + i * step] = max(sum * k, 0) }
                }
            }
            return out
        }
        return pass(pass(v, w, h, 1, w), h, w, w, 1)
    }
}

/// The line drawings on buttons, on a square of 24 units, y downwards.
enum Icon: Hashable {
    case pause, hint, sound, mute, back, close, lock, check, sliders, next, glass, arrowRight, arrowLeft, arrowDown

    func draw(_ c: CGContext) {
        func line(_ p: (CGFloat, CGFloat)..., closed: Bool = false) {
            c.beginPath()
            c.addLines(between: p.map { CGPoint(x: $0.0, y: $0.1) })
            if closed { c.closePath() }
            c.strokePath()
        }
        func arc(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat, _ from: CGFloat, _ to: CGFloat) {  // degrees, clockwise on the screen
            c.beginPath()
            c.addArc(center: CGPoint(x: x, y: y), radius: r, startAngle: from * .pi / 180, endAngle: to * .pi / 180, clockwise: false)
            c.strokePath()
        }
        func speaker() { line((4, 9.5), (4, 14.5), (7.5, 14.5), (12, 18.5), (12, 5.5), (7.5, 9.5), closed: true) }
        switch self {
        case .pause:
            line((9, 5.5), (9, 18.5))
            line((15, 5.5), (15, 18.5))
        case .hint:
            arc(12, 9.5, 6.5, 125.6, 414.4)
            line((8.22, 14.79), (9.1, 16.6), (9.1, 17), (14.9, 17), (14.9, 16.6), (15.78, 14.79))
            line((9.6, 19.3), (14.4, 19.3))
            line((10.6, 21.5), (13.4, 21.5))
        case .sound:
            speaker()
            arc(12.06, 12, 4.2, -45.6, 45.6)
            arc(11.89, 12, 8, -44.4, 44.4)
        case .mute:
            speaker()
            line((15.5, 9.5), (20.5, 14.5))
            line((20.5, 9.5), (15.5, 14.5))
        case .back: line((14.5, 5.5), (8, 12), (14.5, 18.5))
        case .next: line((9.5, 5.5), (16, 12), (9.5, 18.5))
        case .close:
            line((6.5, 6.5), (17.5, 17.5))
            line((17.5, 6.5), (6.5, 17.5))
        case .lock:
            line((7, 11), (17, 11), (17, 19), (7, 19), closed: true)
            line((9, 11), (9, 8.5))
            arc(12, 8.5, 3, 180, 360)
            line((15, 8.5), (15, 11))
        case .check: line((5.5, 12.5), (9.7, 16.7), (18.5, 7.5))
        case .sliders:
            line((4, 7.5), (13, 7.5))
            line((17.5, 7.5), (20, 7.5))
            line((4, 16.5), (6.5, 16.5))
            line((11, 16.5), (20, 16.5))
            arc(15.2, 7.5, 2.2, 0, 360)
            arc(8.8, 16.5, 2.2, 0, 360)
        case .glass:
            line((6, 3), (18, 3))
            line((6, 21), (18, 21))
            for s in [CGFloat(1), -1] {
                func at(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: 12 + s * x, y: y) }
                c.beginPath()
                c.move(to: at(-4.5, 3))
                c.addLine(to: at(-4.5, 6.5))
                c.addCurve(to: at(0, 12), control1: at(-4.5, 9.1), control2: at(0, 10.5))
                c.addCurve(to: at(4.5, 17.5), control1: at(0, 13.5), control2: at(4.5, 14.9))
                c.addLine(to: at(4.5, 21))
                c.strokePath()
            }
            c.beginPath()
            c.move(to: CGPoint(x: 9.5, y: 19.2))
            c.addCurve(to: CGPoint(x: 14.5, y: 19.2), control1: CGPoint(x: 10.1, y: 17.6), control2: CGPoint(x: 13.9, y: 17.6))
            c.closePath()
            c.drawPath(using: .fillStroke)
        case .arrowRight:
            line((4, 12), (19, 12))
            line((13, 6), (19, 12), (13, 18))
        case .arrowLeft:
            line((20, 12), (5, 12))
            line((11, 6), (5, 12), (11, 18))
        case .arrowDown:
            line((12, 4), (12, 19))
            line((6, 13), (12, 19), (18, 13))
        }
    }
}
