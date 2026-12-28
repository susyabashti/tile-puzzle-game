import Foundation
import Metal
#if canImport(UIKit)
import UIKit
#endif

/// How much detail is worth its memory and its time on this device. Whatever is left out here would hardly have reached the screen.
///
/// Surfaces are carved at their full size everywhere, and then the finest levels are dropped that no screen of the device can show.
/// A rune covers at most 300 pixels on a Mac (from close by, when it bursts) and 240 on an iPad, but is carved with 1024.
enum Quality {
    #if os(macOS)
    /// Drawn the light way: phones, and tablets with a chip of the same class. `--phone` does it on a Mac, to look at and to measure.
    static let isLight = CommandLine.arguments.contains("--phone")
    private static let isPhone = isLight
    /// How many of the finest levels go, of the runes and tiles and of the temple.
    static let droppedOfTiles = isPhone ? 2 : 1, droppedOfTemple = isPhone ? 1 : 0
    #else
    private static let isPhone = UIDevice.current.userInterfaceIdiom == .phone
    static let isLight = isPhone || ProcessInfo.processInfo.physicalMemory < 7_500_000_000
    static let droppedOfTiles = 2, droppedOfTemple = isPhone ? 1 : 0
    #endif

    /// What the light way of drawing can do without on top, to keep a phone cooler. For now each is only asked for, `--spare light,looks`,
    /// until a phone has shown what it is worth. A renderer keeps those that it was made with.
    enum Spare: String, CaseIterable {
        /// Only the sun shines in every way there is; one look at the surroundings for all that is mirrored.
        case light
        /// Fewer looks at the grain of stone, metal and sand. The quarry's stone stays sharp at a slant, or the building plot blends into the sand.
        case looks
        /// Fewer looks at the shadow maps.
        case shadow
        /// Less work for each pixel of the screen after the small picture has been made larger.
        case ending
        /// Larger triangles for runes, temple, shadows and people, but not for tiles and the wonder, where they show.
        case shapes

        var bit: UInt32 {
            switch self {
            case .light: 1
            case .looks: 2
            case .shadow: 4
            case .ending: 8
            case .shapes: 16
            }
        }
    }
    nonisolated(unsafe) static var spares: Set<Spare> = {
        let all = CommandLine.arguments
        guard isLight, let list = all.firstIndex(of: "--spare").flatMap({ all.dropFirst($0 + 1).first }) else { return [] }
        return list == "all" ? Set(Spare.allCases) : Set(list.split(separator: ",").compactMap { Spare(rawValue: String($0)) })
    }()
    private static var isCoarse: Bool { spares.contains(.shapes) }

    /// For measuring: a number that follows a word on the command line.
    private static func asked(_ word: String) -> Float? {
        let all = CommandLine.arguments
        return all.firstIndex(of: word).flatMap { all.dropFirst($0 + 1).first }.flatMap { Float($0) }
    }

    /// Points along each side of the two shadow maps at the board, and of the one for the land.
    static let shadows = isLight ? 2048 : 4096, landShadows = isLight ? 1024 : 2048
    /// Sixteen bits tell depths apart to half a millimetre at the board, far less than the shadows leave as a margin.
    static let shadowFormat = MTLPixelFormat.depth16Unorm

    /// The sizes the world may be drawn at, as shares of the screen's, and which of them comes first. The interface always has every pixel.
    /// A phone has 458 pixels to an inch, and the eye tells about 200 of them apart in things that move. More than that is within reach of a
    /// cool iPhone 13 Pro, but all it brought was a warm one within a minute.
    static let sizes: [Float] = asked("--share").map { [$0] } ?? (isPhone ? [0.54, 0.48, 0.42] : [1, 0.92, 0.84, 0.76, 0.68] + (isLight ? [0.60, 0.52] : []))
    static let firstSize = isLight && sizes.count > 1 ? (isPhone ? 0 : 3) : 0
    /// Which of the sizes is the largest while a phone or tablet is cool, a little warm, hot, and too hot. A hot chip gets slower and slower,
    /// so it pays to ask less of it before that.
    static let sizesByHeat = sizes.count == 1 ? [0, 0, 0, 0] : isPhone ? [0, 0, 1, 2] : [0, 3, 4, 5]
    /// How many points of each pixel are looked at to find the edges.
    static let samples = asked("--samples") == 2 ? 2 : 4
    /// How many pictures a second are aimed for at most. Those of a phone would cost too much heat at 120.
    static let mostFrames = isLight ? 60 : 120

    /// What the world is painted on. Nine bits for each colour under a common exponent take half the room, and four samples of them
    /// with their depth just fit into the memory that the chip of a phone has on the spot for each pixel.
    static let picture = isLight ? MTLPixelFormat.rgb9e5Float : .rgba16Float
    /// Along each side of the six faces of what gold and gems mirror.
    static let reflections = isLight ? 128 : 256
    /// How far the hour moves on before the reflections, and the colours of the air, are worked out again.
    static let reflectionStep: Float = isLight ? 0.008 : 0.002, airStep: Float = isLight ? 0.002 : 0.0008
    static let air = isLight ? (128, 96) : (256, 192)
    /// Each frame renews one band of the clouds.
    static let clouds = isLight ? (960, 336) : (1600, 560), cloudBands = isLight ? 56 : 20
    /// How many bands at once when the hour has jumped. Must divide the number of bands.
    static let cloudRush = isLight ? 4 : 1
    /// How much smaller than the picture some things are drawn: light shafts, contact shade, and the largest of the glows (a power of two).
    static let shafts = isLight ? 6 : 4, contactShade = isLight ? 3 : 2, firstGlow = isLight ? 2 : 1
    /// Lights of bursting runes that a surface looks at.
    static let flares = isLight ? 3 : 8

    /// Cells along each side of a rune, of its shadow, of a keystone, a tile, the temple and the temple's shadow.
    /// Triangles smaller than a few pixels make the chip work out every pixel several times.
    /// With fewer cells the corners of a tile are cut off.
    static let slab = isLight ? 12 : 20
    static var plate: Int { isCoarse ? 12 : isLight ? 16 : 40 }
    static var plateShadow: Int { isCoarse ? 8 : isLight ? 14 : 20 }
    static var keystone: Int { isCoarse ? 14 : isLight ? 20 : 40 }
    static var temple: Int { isCoarse ? 112 : isLight ? 160 : 300 }
    static var templeShadow: Int { isCoarse ? 64 : isLight ? 100 : 160 }
    /// How close together points may be, in cells of the board, on the wonder and on the land far behind it, which is drawn smaller and
    /// out of focus. A phone shows 33 pixels to a cell there, and 7. Only the light way asks.
    static let nearCell: Float = isPhone ? 0.025 : 0.015, awayCell: Float = isPhone ? 0.16 : 0.08
    /// Ropes reach at least this far to each side of their middle. An upright phone draws a cell at the wonder with about 28 pixels, and
    /// a line of one pixel falls apart into dashes when it is made larger; one and a half hold together.
    static let thinnestRope: Float = isPhone ? 0.03 : 0
    /// Every how many-th point of the ground there is used.
    static let landStep = isLight ? 2 : 1
    /// People who are fewer pixels tall than this are drawn with their simplest bodies.
    static var plainPeople: Float { isCoarse ? 120 : isLight ? 80 : 0 }
    /// How much blurrier the relief is that their points are lifted to.
    static let smoother: Float = isLight ? 1 : 0
}

extension MTLTextureDescriptor {
    /// Half the memory for a large picture that only the GPU writes and reads, where the chip can do that (A15 and M2, and everything
    /// after them). It leaves out what nobody sees, block by block, and only where there is more in a block than fits in half of it.
    /// For colours and finishes only: the shapes of the temple and the runes follow the relief, and there the eye finds every bent line.
    /// Not for what compute shaders write.
    func squeeze(on device: MTLDevice) {
        if device.supportsFamily(.apple8), storageMode == .private, !usage.contains(.shaderWrite), ![.r16Float, .rgba16Float].contains(pixelFormat) { compressionType = .lossy }
    }
}
