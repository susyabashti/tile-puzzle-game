import CoreGraphics
import Foundation
import GameCore
import Metal
import simd

/// One carved part of the interface: a button, a panel, a medallion, a word in gold letters.
struct Part: Hashable {
    private enum Kind { static let rune: Int32 = 0, keystone: Int32 = 7, slab: Int32 = 8, panel: Int32 = 20, button: Int32 = 21, cartouche: Int32 = 22, letters: Int32 = 23, medal: Int32 = 24, trough: Int32 = 25, filling: Int32 = 26 }

    fileprivate var kind: Int32
    /// In points of the design, which is 1728 by 1117.
    var width: Float
    var height: Float
    fileprivate var tone: Float = 1
    fileprivate var rim: Float = 0.2
    fileprivate var seed: Float = 1
    fileprivate var unit: Float = 100
    fileprivate var lines: [String] = []
    fileprivate var letterSize: Float = 0

    enum Stuff: Float { case gold = 0, lapis }
    static func button(_ w: Float, _ h: Float, _ stuff: Stuff, seed: Float = 1) -> Part { Part(kind: Kind.button, width: w, height: h, tone: stuff.rawValue, seed: seed) }
    static func pill(_ w: Float, _ h: Float, _ stuff: Stuff, seed: Float = 1) -> Part { Part(kind: Kind.button, width: w, height: h, tone: stuff.rawValue, rim: 2, seed: seed) }
    /// A low panel has no room for the fine gold line within its frame.
    static func panel(_ w: Float, _ h: Float, seed: Float, rim: Float? = nil, hasLine: Bool = true) -> Part {
        Part(kind: Kind.panel, width: w, height: h, tone: hasLine ? 1 : 0, rim: rim ?? (w > 1000 ? 0.24 : w >= 500 && h > 400 ? 0.2 : 0.17), seed: seed)
    }
    static func cartouche(_ w: Float, _ h: Float, seed: Float = 2) -> Part { Part(kind: Kind.cartouche, width: w, height: h, seed: seed) }
    static func trough(_ w: Float, _ h: Float) -> Part { Part(kind: Kind.trough, width: w, height: h) }
    static func filling(_ w: Float, _ h: Float) -> Part { Part(kind: Kind.filling, width: w, height: h) }
    enum Stage: Float { case built = 0, now, ahead }
    static func medal(_ s: Stage) -> Part { Part(kind: Kind.medal, width: 84, height: 84, tone: s.rawValue, seed: s.rawValue + 1) }
    static let round = Part.pill(64, 64, .lapis), knob = Part.pill(40, 40, .gold)
    static func rune(_ i: Int) -> Part { Part(kind: Int32(i), width: 132, height: 132, seed: i == 7 ? 2 : Float(i) * 3 + 1, unit: 132) }
    static let keystone = Part.rune(7), slab = Part(kind: Kind.slab, width: 132, height: 132, seed: 4, unit: 132)
    /// Words in chiselled gold.
    static func words(_ lines: [String], size: Float, _ w: Float, _ h: Float) -> Part {
        Part(kind: Kind.letters, width: w, height: h, rim: size > 130 ? 0.035 : size > 110 ? 0.03 : 0.028, lines: lines, letterSize: size)
    }

    static let title = Part.words(["SEVEN", "WONDERS"], size: 140, 840, 300), wrath = Part.words(["WRATH OF RA"], size: 118, 900, 190)
    /// As large as it can be without running into the sides.
    static func heading(_ s: String) -> Part {
        let words = s.uppercased(), wide = Float(Fonts.line(words, Fonts.title(size: 108), tracking: 6).width)
        return .words([words], size: min(108, (108 * 1230 / wide).rounded(.down)), 1300, 170)
    }
    /// The name of every wonder, for the day it is finished.
    static let wonders: [Part] = Wonder.allCases.map { .heading($0.title) }
    static let allSeven = Part.heading("All seven wonders")
    static let hudPanel = Part.panel(320, 446, seed: 2), mapPanel = Part.panel(460, 312, seed: 7), stagePanel = Part.panel(500, 512, seed: 8), menuPanel = Part.panel(500, 664, seed: 4)
    static let lowPanel = Part.panel(700, 480, seed: 6), donePanel = Part.panel(620, 644, seed: 3), secondPanel = Part.panel(500, 346, seed: 9), widePanel = Part.panel(1320, 900, seed: 5)
    static let plate = Part.cartouche(318, 56, seed: 5), chosenPlate = Part.pill(318, 56, .gold, seed: 5), label = Part.cartouche(230, 58, seed: 2)
    /// The headings that can be needed at any moment.
    static var headings: [Part] { Canvas.startsUpright ? [.uprightTitle, .uprightWrath] : [.title, .wrath] }
    /// Those for the day a wonder is finished, and for the day all of them are. There is one more with every new building, so each is
    /// made in the last level before it is needed, and none is kept.
    static func heading(of w: Wonder, isUpright: Bool) -> Part { isUpright ? uprightWonders[w.rawValue] : wonders[w.rawValue] }
    static func lastHeading(isUpright: Bool) -> Part { isUpright ? .uprightAllSeven : .allSeven }
    private static let forTheDay = Set(wonders + uprightWonders + [.allSeven, .uprightAllSeven])
    static func isForTheDay(_ p: Part) -> Bool { forTheDay.contains(p) }
    /// Everything else that is needed sooner or later.
    static let all: [Part] = [.title, .wrath] + (0..<7).map(Part.rune) + [
        .secondPanel, .widePanel, .lowPanel, .donePanel, .menuPanel, .mapPanel, .label, .hudPanel, .stagePanel, .plate, .chosenPlate,
        .slab, .keystone, .medal(.built), .medal(.now), .medal(.ahead), .round, .knob, .trough(92, 46), .trough(320, 24), .filling(300, 14), .button(240, 62, .gold, seed: 3), .button(240, 62, .lapis, seed: 3),
    ]

    fileprivate var uniforms: KitUniforms {
        var u = KitUniforms()
        u.size = SIMD2(width, height) / unit
        u.halfSize = SIMD2(width - 4, height - 4) / 2 / unit
        u.rim = rim
        u.tone = tone
        u.seed = seed
        u.kind = kind
        u.glyphSize = Float(Glyph.size)
        return u
    }
}

/// The outlines of the words that will be carved. Measuring them takes the processor a while, so it happens beside everything
/// else while the game starts.
final class WordShapes: @unchecked Sendable {
    private let group = DispatchGroup(), lock = NSLock()
    private var ready: [Part: [Float16]] = [:]

    init(_ parts: [Part], scale: Float) { expect(parts, scale: scale) {} }
    /// Begins to measure words that will be asked for soon, and says on the main thread when each is ready.
    func expect(_ parts: [Part], scale: Float, _ then: @escaping () -> Void) {
        for p in parts {
            DispatchQueue.global(qos: .userInitiated).async(group: group) {
                let s = Self.measure(p, scale)
                self.lock.withLock { self.ready[p] = s }
                DispatchQueue.main.async(execute: then)
            }
        }
    }
    func get(_ part: Part, scale: Float) -> [Float16] {
        group.wait()
        return lock.withLock { ready.removeValue(forKey: part) } ?? Self.measure(part, scale)
    }
    func forget(_ isUnwanted: (Part) -> Bool) {
        group.wait()
        lock.withLock { ready = ready.filter { !isUnwanted($0.key) } }
    }
    /// The distance to the edge of a word at every pixel, in units, top row first.
    private static func measure(_ part: Part, _ scale: Float) -> [Float16] {
        let w = Int((part.width * scale).rounded()), h = Int((part.height * scale).rounded())
        let c = CGContext(
            data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        let size = CGFloat(part.letterSize * scale), font = Fonts.title(size: size), lead = size * 1.02
        for (i, line) in part.lines.enumerated() {
            let l = Fonts.line(line, font, colour: CGColor(gray: 1, alpha: 1), tracking: CGFloat(6 * scale))
            let x = (CGFloat(w) - l.width) / 2, middle = CGFloat(h) / 2 - (CGFloat(i) - CGFloat(part.lines.count - 1) / 2) * lead
            c.textPosition = CGPoint(x: x, y: middle - Fonts.capHeight(font) / 2)
            l.draw(c)
        }
        let d = c.data!.assumingMemoryBound(to: UInt8.self), unit = scale * part.unit
        return Glyph.distances((0..<w * h).map { d[$0 * 4 + 3] }, w, h).map { Float16($0 / unit) }
    }
}

/// Carves and lights the parts, each once, the first time it is asked for.
final class KitBaker {
    private let device: MTLDevice
    private let queue: MTLCommandQueue
    private let height, colour: MTLComputePipelineState
    private let light: MTLRenderPipelineState
    private let blank: MTLTexture
    /// The artwork of the eight runes, as distance fields.
    private let glyphs: [MTLTexture]
    private var done: [Part: MTLTexture] = [:]
    private let words: WordShapes
    /// Pixels to a point.
    let scale: Float
    /// The parts that are being carved just now, and how many bytes each needs for it beside its picture.
    private var underWay: [(work: MTLCommandBuffer, bytes: Int)] = []
    private var isWanted: Set<Part> = []

    init(_ kit: PipelineKit, queue: MTLCommandQueue, glyphs: [MTLTexture], words: WordShapes, scale: Float) throws {
        device = kit.device
        self.queue = queue
        self.glyphs = glyphs
        self.words = words
        self.scale = scale
        height = try kit.compute("kitHeight")
        colour = try kit.compute("kitColour")
        light = try kit.render("kitVertex", "kitFragment", .rgba8Unorm_srgb)
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .r32Float, width: 1, height: 1, mipmapped: false)
        blank = device.makeTexture(descriptor: d)!
        blank.replace(region: MTLRegionMake2D(0, 0, 1, 1), mipmapLevel: 0, withBytes: [Float(1)], bytesPerRow: 4)
    }

    /// Carves a heading as soon as its words are measured, which happens beside everything else.
    func expect(_ part: Part) {
        guard done[part] == nil, isWanted.insert(part).inserted else { return }
        words.expect([part], scale: scale) { [weak self] in
            guard let self, isWanted.contains(part) else { return }
            _ = texture(part)
        }
    }
    func forget(_ isUnwanted: (Part) -> Bool) {
        isWanted = isWanted.filter { !isUnwanted($0) }
        done = done.filter { !isUnwanted($0.key) }
        words.forget(isUnwanted)
    }

    func texture(_ part: Part) -> MTLTexture {
        if let t = done[part] { return t }
        isWanted.remove(part)
        let w = Int((part.width * scale).rounded()), h = Int((part.height * scale).rounded())
        func make(_ format: MTLPixelFormat, _ usage: MTLTextureUsage, mips: Bool = false) -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: w, height: h, mipmapped: mips)
            d.usage = usage
            d.storageMode = .private
            d.squeeze(on: device)
            return device.makeTexture(descriptor: d)!
        }
        let relief = make(.rgba16Float, [.shaderRead, .shaderWrite]), paint = make(.rgba16Float, [.shaderRead, .shaderWrite]), finish = make(.rgba16Float, [.shaderRead, .shaderWrite])
        let out = make(.rgba8Unorm_srgb, [.shaderRead, .renderTarget], mips: true)
        var u = part.uniforms
        u.pixel = 1 / (scale * part.unit)
        let glyph = part.kind < 8 ? glyphs[Int(part.kind)] : blank, words = part.lines.isEmpty ? blank : outline(part, w, h)

        let c = queue.makeCommandBuffer()!, e = c.makeComputeCommandEncoder()!
        c.label = "Carve a part"
        for (p, textures) in [(height, [glyph, words, relief]), (colour, [glyph, words, paint, finish])] {
            e.setComputePipelineState(p)
            e.setBytes(&u, length: MemoryLayout<KitUniforms>.stride, index: 0)
            for (i, t) in textures.enumerated() { e.setTexture(t, index: i) }
            let tw = p.threadExecutionWidth
            e.dispatchThreads(MTLSize(width: w, height: h, depth: 1), threadsPerThreadgroup: MTLSize(width: tw, height: p.maxTotalThreadsPerThreadgroup / tw, depth: 1))
        }
        e.endEncoding()
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = out
        pass.colorAttachments[0].loadAction = .dontCare
        pass.colorAttachments[0].storeAction = .store
        let r = c.makeRenderCommandEncoder(descriptor: pass)!
        r.setRenderPipelineState(light)
        r.setFragmentBytes(&u, length: MemoryLayout<KitUniforms>.stride, index: 0)
        for (i, t) in [relief, paint, finish].enumerated() { r.setFragmentTexture(t, index: i) }
        r.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        r.endEncoding()
        let b = c.makeBlitCommandEncoder()!
        b.generateMipmaps(for: out)
        b.endEncoding()
        c.addCompletedHandler { [weak self] c in
            guard c.error != nil else { return }  // an app in the background may not carve: next time somebody looks, it is tried again
            DispatchQueue.main.async { if self?.done[part] === out { self?.done[part] = nil } }
        }
        c.commit()
        // relief, paint and finish take five times as much as the part itself, so not too many at once
        underWay.append((c, w * h * 24))
        underWay.removeAll { $0.work.status == .completed || $0.work.status == .error }
        while underWay.count > 1, underWay.reduce(0, { $0 + $1.bytes }) > 100 << 20 { underWay.removeFirst().work.waitUntilCompleted() }
        done[part] = out
        return out
    }

    private func outline(_ part: Part, _ w: Int, _ h: Int) -> MTLTexture {
        let t = device.makeTexture(descriptor: .texture2DDescriptor(pixelFormat: .r16Float, width: w, height: h, mipmapped: false))!
        t.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0, withBytes: words.get(part, scale: scale), bytesPerRow: w * 2)
        return t
    }
}
