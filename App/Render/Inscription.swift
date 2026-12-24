import CoreGraphics
import CoreText
import Foundation

/// The carving plan for the temple frame. Red is cut in, green is raised gold, blue is the number of the paint.
enum Inscription {
    private static let signs = "\u{13080}\u{131A3}\u{132F9}\u{131B8}\u{13153}\u{1333C}\u{13191}\u{132D0}\u{13283}\u{13171}\u{131CB}\u{13216}\u{13254}".unicodeScalars.map { String($0) }

    /// RGBA, bottom row first, covering 12 by 12 units.
    static func draw(size s: Int) -> CGContext {
        let c = CGContext(
            data: nil, width: s, height: s, bitsPerComponent: 8, bytesPerRow: s * 4, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
        let u = CGFloat(s) / 12
        c.translateBy(x: 0, y: CGFloat(s))  // the first row in memory is the bottom of the frame
        c.scaleBy(x: u, y: -u)
        c.translateBy(x: 6, y: 6)
        c.setFillColor(red: 0, green: 0, blue: 0, alpha: 1)
        c.fill(CGRect(x: -6, y: -6, width: 12, height: 12))
        c.setLineJoin(.round)

        let font = Fonts.hieroglyphs(size: 1)
        func put(_ sign: String, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat, _ widest: CGFloat, _ flip: Bool, _ paint: Int) {
            var ch = Array(sign.utf16), g = [CGGlyph](repeating: 0, count: ch.count)
            CTFontGetGlyphsForCharacters(font, &ch, &g, ch.count)
            guard g[0] != 0, let path = CTFontCreatePathForGlyph(font, g[0], nil) else { return }
            var advance = CGSize.zero
            CTFontGetAdvancesForGlyphs(font, .horizontal, &g, &advance, 1)
            let k = size * min(1, widest / (advance.width * size)), box = path.boundingBoxOfPath
            c.saveGState()
            c.translateBy(x: x, y: y)
            c.scaleBy(x: flip ? -k : k, y: k)
            c.translateBy(x: -advance.width / 2, y: -box.midY)
            c.setFillColor(red: 1, green: 0, blue: CGFloat(paint) * 0.25, alpha: 1)
            c.setStrokeColor(red: 1, green: 0, blue: CGFloat(paint) * 0.25, alpha: 1)
            c.setLineWidth(0.017 / size)
            c.addPath(path)
            c.drawPath(using: .fillStroke)
            c.restoreGState()
        }
        func gold() {
            c.setFillColor(red: 0, green: 1, blue: 0, alpha: 1)
            c.setStrokeColor(red: 0, green: 1, blue: 0, alpha: 1)
        }

        for side in [-1, 1] {
            for i in 0..<13 {
                put(signs[(i * 5 + (side > 0 ? 4 : 0)) % 13], CGFloat(side) * 4.575, 3.63 - CGFloat(i) * 0.605, 0.47, 0.40, side > 0, (i * 3 + (side > 0 ? 1 : 0)) % 4)
            }
        }
        for side in [CGFloat(-1), 1] {
            // royal cartouches either side of the power gems
            let cx = side * 3.42, w: CGFloat = 1.02, h: CGFloat = 0.245
            gold()
            c.setLineWidth(0.058)
            c.addPath(CGPath(roundedRect: CGRect(x: cx - w, y: -4.86 - h, width: 2 * w, height: 2 * h), cornerWidth: h * 0.999, cornerHeight: h * 0.999, transform: nil))
            c.strokePath()
            c.setLineWidth(0.05)
            c.move(to: CGPoint(x: cx + side * (w + 0.055), y: -4.86 + h))
            c.addLine(to: CGPoint(x: cx + side * (w + 0.055), y: -4.86 - h))
            c.strokePath()
            let name: [Int] = side < 0 ? [0, 6, 2, 9] : [4, 10, 3, 7]
            for i in name.indices {
                put(signs[name[i]], cx + (CGFloat(i) - 1.5) * 0.43, -4.86, 0.34, 0.34, side > 0, (i + (side > 0 ? 2 : 0)) % 4)
            }
            // sun discs at the ends of the lintel, with their hanging serpents
            gold()
            let sx = side * 4.42
            c.fillEllipse(in: CGRect(x: sx - 0.105, y: 4.80 - 0.105, width: 0.21, height: 0.21))
            c.setLineWidth(0.030)
            c.strokeEllipse(in: CGRect(x: sx - 0.150, y: 4.80 - 0.150, width: 0.30, height: 0.30))
            c.setLineWidth(0.034)
            for q in [CGFloat(-1), 1] {
                for i in 0..<4 {
                    let k = CGFloat(i)
                    c.move(to: CGPoint(x: sx + q * 0.17, y: 4.83 - k * 0.035))
                    c.addQuadCurve(to: CGPoint(x: sx + q * (0.46 - k * 0.055), y: 4.82 - k * 0.065), control: CGPoint(x: sx + q * (0.30 - k * 0.02), y: 4.90 - k * 0.055))
                    c.strokePath()
                }
            }
        }
        return c
    }
}

enum Fonts {
    private static func load(_ name: String) -> CGFont? {
        guard let url = Bundle.main.url(forResource: name, withExtension: "ttf") ?? Bundle.main.url(forResource: name, withExtension: "ttf", subdirectory: "Fonts"),
            let data = CGDataProvider(url: url as CFURL)
        else { return nil }
        return CGFont(data)
    }
    private static let carved = load("Hieroglyphs")

    static func hieroglyphs(size: CGFloat) -> CTFont {
        guard let carved else { fatalError("The hieroglyph font is missing from the app.") }
        return CTFontCreateWithGraphicsFont(carved, size, nil, nil)
    }
}
