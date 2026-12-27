import Metal
#if canImport(MetalFX)
import MetalFX
#endif

/// Brings a graded picture that was drawn smaller to the size of the screen, and follows its edges while doing so.
/// The colours lie in it as square roots, as shares of the brightest light the display can show.
final class Upscaler {
    static let format = MTLPixelFormat.rgb10a2Unorm

    let small, large: MTLTexture
    #if canImport(MetalFX)
    private let scaler: MTLFXSpatialScaler

    init?(_ device: MTLDevice, from: SIMD2<Int>, to: SIMD2<Int>) {
        guard from.x < to.x, from.y < to.y, MTLFXSpatialScalerDescriptor.supportsDevice(device) else { return nil }
        let d = MTLFXSpatialScalerDescriptor()
        (d.inputWidth, d.inputHeight) = (from.x, from.y)
        (d.outputWidth, d.outputHeight) = (to.x, to.y)
        (d.colorTextureFormat, d.outputTextureFormat) = (Self.format, Self.format)
        d.colorProcessingMode = .perceptual
        guard let s = d.makeSpatialScaler(device: device) else { return nil }
        func texture(_ size: SIMD2<Int>, _ usage: MTLTextureUsage) -> MTLTexture? {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: Self.format, width: size.x, height: size.y, mipmapped: false)
            d.usage = usage.union(.shaderRead)
            d.storageMode = .private
            return device.makeTexture(descriptor: d)
        }
        guard let a = texture(from, s.colorTextureUsage.union(.renderTarget)), let b = texture(to, s.outputTextureUsage) else { return nil }
        (scaler, small, large) = (s, a, b)
        (s.colorTexture, s.outputTexture) = (a, b)
        (s.inputContentWidth, s.inputContentHeight) = (from.x, from.y)
    }
    func run(_ c: MTLCommandBuffer) { scaler.encode(commandBuffer: c) }
    #else
    init?(_ device: MTLDevice, from: SIMD2<Int>, to: SIMD2<Int>) { nil }
    func run(_ c: MTLCommandBuffer) {}
    #endif

    func fits(from: SIMD2<Int>, to: SIMD2<Int>) -> Bool { SIMD2(small.width, small.height) == from && SIMD2(large.width, large.height) == to }
}
