import Metal
#if canImport(UIKit)
import UIKit
#endif

/// How much detail is worth its memory on this device. Whatever is left out here would never have reached the screen.
///
/// Surfaces are carved at their full size everywhere, and then the finest levels are dropped that no screen of the device can show.
/// A rune covers at most 300 pixels on a Mac (from close by, when it bursts) and 240 on an iPad, but is carved with 1024.
enum Quality {
    #if os(macOS)
    /// How many of the finest levels go, of the runes and tiles and of the temple.
    static let droppedOfTiles = 1, droppedOfTemple = 0
    /// Points along each side of the two shadow maps at the board, and of the one for the land.
    static let shadows = 4096, landShadows = 2048
    #else
    private static let isPhone = UIDevice.current.userInterfaceIdiom == .phone
    static let droppedOfTiles = 2, droppedOfTemple = isPhone ? 1 : 0
    static let shadows = isPhone ? 2048 : 4096, landShadows = isPhone ? 1024 : 2048
    #endif

    /// Sixteen bits tell depths apart to half a millimetre at the board, far less than the shadows leave as a margin.
    static let shadowFormat = MTLPixelFormat.depth16Unorm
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
