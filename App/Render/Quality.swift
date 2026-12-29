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
    private static let isPhone = CommandLine.arguments.contains("--phone")
    /// Drawn the light way: phones and tablets. In level 38 it made a whole iPad Pro (M4) use 19 % of its battery an hour instead of 40, with the
    /// same number of pictures, and side by side they look alike. `--full` turns it off on a tablet; on a Mac `--phone` and `--tablet` turn it on.
    static let isLight = isHeld && (isPhone || !CommandLine.arguments.contains("--full"))
    /// A device held in the hands, where heat counts as much as speed.
    static let isHeld = isPhone || CommandLine.arguments.contains("--tablet")
    /// How many of the finest levels go, of the runes and tiles and of the temple.
    static let droppedOfTiles = isHeld ? 2 : 1, droppedOfTemple = isPhone ? 1 : 0
    #else
    private static let isPhone = UIDevice.current.userInterfaceIdiom == .phone
    static let isHeld = true
    static let isLight = isPhone || !CommandLine.arguments.contains("--full")
    static let droppedOfTiles = 2, droppedOfTemple = isPhone ? 1 : 0
    #endif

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
    /// An iPad drawn the light way looks the same at 0.66 as at 0.76, once MetalFX has enlarged it.
    static let sizes: [Float] = asked("--share").map { [$0] } ?? (isPhone ? [0.54, 0.48, 0.42] : isLight ? [0.66, 0.60, 0.52, 0.46] : [1, 0.92, 0.84, 0.76, 0.68] + (isHeld ? [0.60, 0.52] : []))
    static let firstSize = isHeld && !isLight && sizes.count > 1 ? 3 : 0
    /// Which of the sizes is the largest while a phone or tablet is cool, a little warm, hot, and too hot. A hot chip gets slower and slower,
    /// so it pays to ask less of it before that. An iPad Pro said "cool" while it felt hot in the hand, so a tablet stays below what it could do.
    static let sizesByHeat = sizes.count == 1 ? [0, 0, 0, 0] : isLight ? [0, 0, 1, 2] : [2, 3, 4, 5]
    /// How many points of each pixel are looked at to find the edges.
    static let samples = asked("--samples") == 2 ? 2 : 4
    /// How many pictures a second are aimed for at most. In the hands they would cost too much heat and battery at 120.
    static let mostFrames = isHeld ? 60 : 120
    /// And during a level. An iPad Pro with M4 managed 80 to 95 there, unevenly and at the smallest size, so an even 60 is worth more.
    static let levelFrames = asked("--fps").map { min(max(Int($0), 20), 120) } ?? (isHeld ? 60 : 120)

    /// Whether every second picture is left out while the player thinks. `--calm` and `--no-calm` override it. An iPad Pro uses 15 % of its
    /// battery an hour with it instead of 19. One pause in 16 ended with a late picture there, against one in three when it drew the full way.
    static let savesPictures = isLight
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
    static let shafts = isLight ? 6 : 4, contactShade = isPhone ? 3 : 2, firstGlow = isLight ? 2 : 1
    /// Lights of bursting runes that a surface looks at. With three, the star in the middle of a strike stayed pale on an iPad. They burn for
    /// moments only, so there the rest costs next to nothing.
    static let flares = isPhone ? 3 : 8

    /// Cells along each side of a rune, of its shadow, of a keystone, a tile, the temple and the temple's shadow.
    /// Triangles smaller than a few pixels make the chip work out every pixel several times.
    /// With fewer than these the corners of a tile are cut off, and the frame of a rune gets angular. A rune is about 85 pixels wide on a
    /// phone, 130 on an iPad Pro and 200 on a Mac.
    static let plate = isPhone ? 12 : isHeld ? 20 : 40, plateShadow = isPhone ? 8 : isHeld ? 12 : 20, keystone = isPhone ? 14 : isHeld ? 24 : 40, slab = isPhone ? 12 : 20
    static let temple = isPhone ? 112 : isHeld ? 180 : 300, templeShadow = isPhone ? 64 : isHeld ? 100 : 160
    /// How close together points may be, in cells of the board, on the wonder and on the land far behind it, which is drawn smaller and
    /// out of focus. A phone shows 33 pixels to a cell there, and 7. Macs draw every point there is.
    /// On an iPad Pro, 0.012 on the wonder already bent the meander at the feet of the statue of Helios.
    static let nearCell: Float = isPhone ? 0.025 : 0.007, awayCell: Float = isPhone ? 0.16 : 0.06
    /// Ropes reach at least this far to each side of their middle. An upright phone draws a cell at the wonder with about 28 pixels, and
    /// a line of one pixel falls apart into dashes when it is made larger; one and a half hold together.
    static let thinnestRope: Float = isPhone ? 0.03 : isLight ? 0.018 : 0
    /// Grains of sand in the tube to a cell of the board. Finer ones would vanish on a phone, and coarser ones look like gravel on a tablet.
    static let sand: Float = isPhone ? 58 : 95
    /// To be measured: light on surfaces with sixteen bits to a number instead of thirty-two.
    static let isHalf = isLight && CommandLine.arguments.contains("--half")
    /// Every how many-th point of the ground there is used.
    static let landStep = isLight ? 2 : 1
    /// People who are fewer pixels tall than this are drawn with plainer bodies, `--plain 0` never.
    static let plainPeople: Float = asked("--plain") ?? (isLight ? 120 : 0)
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
