import Foundation
import GameCore
import Metal
import simd

/// The shape of the desert.
enum Hills {
    static let river: Double = -66

    private static func hash(_ x: Double, _ y: Double) -> Double {
        let s = sin(x * 127.1 + y * 311.7) * 43758.5453
        return s - s.rounded(.down)
    }
    /// Smooth noise, 0...1.
    static func noise(_ x: Double, _ y: Double) -> Double {
        let i = x.rounded(.down), j = y.rounded(.down), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g)
        let a = hash(i, j) + (hash(i + 1, j) - hash(i, j)) * u, b = hash(i, j + 1) + (hash(i + 1, j + 1) - hash(i, j + 1)) * u
        return a + (b - a) * v
    }
    private static func step(_ a: Double, _ b: Double, _ x: Double) -> Double {
        let t = min(max((x - a) / (b - a), 0), 1)
        return t * t * (3 - 2 * t)
    }
    private static func ridge(_ x: Double, _ z: Double) -> Double {
        let n = noise(x * 0.045 + 0.02 * z + 7, z * 0.062 + 3), a = 1 - abs(2 * n - 1)
        return a * a + noise(x * 0.11 + 5, z * 0.13) * 0.35
    }
    static func height(_ x: Double, _ z: Double) -> Double {
        let far = step(20, 60, -z), back = step(river - 30, river - 95, z), bank = exp(-pow((z - river) / 14, 2)), side = step(18, 40, abs(x)) * step(12, 34, -z)
        let dunes = (far * 0.5 + side * 0.9) * 1.9 * ridge(x, z) * (1 - bank) * (0.25 + 0.75 * step(16, 34, abs(z - river)))
        return Double(Place.ground) - 0.07 + dunes + back * 4.4 * ridge(x * 0.55 + 30, z * 0.8) - bank * 1.5
    }
    static func ground(_ x: Float, _ z: Float) -> Float { Float(height(Double(x), Double(z))) }
}

/// Draws everything beyond the forecourt into the picture of the sky, which is then taken a little out of focus.
final class Landscape {
    private struct Crop {
        let mesh: Mesh
        let memory: MTLBuffer
        let count: Int
    }
    private let land: Mesh
    private let painted: [Crop]
    private let stones: [(crop: Crop, material: StoneMaterial)]
    private let tip, needle: Mesh
    private let tipPlaces: [InstanceData]
    private let needlePlace: InstanceData
    private let boat: Mesh
    private let lamps: MTLBuffer
    private let lampCount: Int

    private let landPipeline, waterPipeline, paintedPipeline, stonePipeline, lampPipeline: MTLRenderPipelineState
    private let landShadow, solidShadow, paintedShadow: MTLRenderPipelineState
    private let countryPipeline: MTLRenderPipelineState
    private let shapes: WonderShapes
    private let shadowMap: MTLTexture
    private var lightFor = SIMD3<Float>.zero
    private weak var shadowsOf: Country?
    /// Giza has no country, and neither has one that is gone.
    private var areOfGiza = false

    private static let shadowSize = Quality.landShadows
    private static let boats: [(x: Float, z: Float, size: Float, turn: Float, speed: Float)] = [
        (-21, 5, 1.05, 0.2, 0.10), (-33, -4, 0.9, -0.1, -0.07), (13, 1, 0.85, 0.1, 0.12), (29, 6, 1, -0.2, 0.08),
    ]

    init(_ kit: PipelineKit, _ shapes: WonderShapes) throws {
        let device = kit.device
        self.shapes = shapes
        countryPipeline = try kit.scene("countryVertex", "countryFragment")
        landPipeline = try kit.scene("landVertex", "landFragment")
        waterPipeline = try kit.scene("waterVertex", "waterFragment")
        paintedPipeline = try kit.scene("farPaintedVertex", "farPaintedFragment")
        stonePipeline = try kit.scene("stoneVertex", "farStoneFragment")
        lampPipeline = try kit.scene("lampVertex", "lampFragment", blend: .over)
        landShadow = try kit.shadow("landShadow")
        solidShadow = try kit.shadow("farSolidShadow")
        paintedShadow = try kit.shadow("farPaintedShadow")
        let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: Quality.shadowFormat, width: Self.shadowSize, height: Self.shadowSize, mipmapped: false)
        d.usage = [.renderTarget, .shaderRead]
        d.storageMode = .private
        shadowMap = device.makeTexture(descriptor: d)!

        land = Self.dunes().mesh(device)

        // palms along the river
        let kinds: [(Float, Float, Int)] = [(9.2, 1.4, 3), (7.4, -1.1, 5), (6.4, 0.7, 8), (8.4, -0.6, 17)]
        let grove: [(Float, Float, Int)] = [
            (-18.5, -30, 0), (-21.5, -33, 1), (-15.4, -36, 2), (-27, -43, 3), (-12.4, -46, 1), (-24.5, -46.5, 0), (-36, -47, 2), (-9, -48, 3), (12, -47, 0), (15.5, -45, 2),
            (22, -48, 1), (30, -46, 3), (33, -48, 0), (-40, -45, 1), (40, -47, 2), (5, -48, 2),
        ]
        var dice = Dice(seed: 31), crops: [Crop] = [], masonry: [(crop: Crop, material: StoneMaterial)] = []
        for (k, kind) in kinds.enumerated() {
            let tree = Props.palm(height: kind.0, lean: kind.1, seed: kind.2)
            let places = grove.filter { $0.2 == k }.map { p in
                simd_float4x4.place([p.0, Hills.ground(p.0, p.1) - 0.1, p.1], turn: [0, dice.range(0, 6.3), 0], size: SIMD3(repeating: dice.range(0.9, 1.15)))
            }
            func plant(_ m: Mesh, _ tint: SIMD3<Float>) {
                let trees = places.map { place -> InstanceData in
                    var i = InstanceData(place, tint: tint)
                    i.effect.y = 1  // bends in the wind
                    return i
                }
                crops.append(Crop(mesh: m, memory: device.buffer(trees), count: trees.count))
            }
            plant(tree.trunk.mesh(device), .one)
            plant(tree.leaves.mesh(device), [0.46, 0.46, 0.34])
        }

        // green at the foot of every palm, and here and there along the bank
        var green = grove.flatMap { p in (0..<4).map { _ in SIMD2(p.0 + dice.range(-1.1, 1.1), p.1 + dice.range(-0.5, 0.9)) } }
        green += (0..<70).map { _ in SIMD2(dice.range(-48, 48), dice.range(-52.5, -44)) }
        for k in 0..<3 {
            let places = green.enumerated().filter { $0.offset % 3 == k }.map { _, p in
                InstanceData(.place([p.x, Hills.ground(p.x, p.y), p.y], turn: [0, dice.range(0, 6.3), 0], size: SIMD3(repeating: dice.range(0.8, 1.7))), tint: SIMD3(repeating: dice.range(0.7, 1.1)))
            }
            crops.append(Crop(mesh: Props.tuft(seed: 60 + UInt64(k)).mesh(device), memory: device.buffer(places), count: places.count))
        }

        // the older pyramids across the desert, cased in white, tipped with gold
        let elders: [(Float, Float, Float)] = [(-52, -122, 14.5), (-31, -146, 12), (-12, -160, 8.5), (112, -150, 12)]
        let shape = Solid.pyramid(half: 1, height: 1.27).mesh(device), turn = SIMD3<Float>(0, 0.32, 0)
        func base(_ x: Float, _ z: Float, _ h: Float) -> Float { Hills.ground(x, z) - 0.21 * h }  // the dunes have come up around them
        let old = elders.map { x, z, h -> InstanceData in
            InstanceData(.place([x, base(x, z, h), z], turn: turn, size: SIMD3(repeating: h)), vary: 0.37, tint: [0.74, 0.62, 0.45])
        }
        masonry.append((Crop(mesh: shape, memory: device.buffer(old), count: old.count), StoneMaterial.cut(scale: 0.30, bump: 0.7, dust: 0, rough: 0.8, tone: 0.6)))

        // a village on the bank, with lamps in its windows
        var houses: [InstanceData] = [], windows: [SIMD4<Float>] = []
        let quarters: [Float] = [-31, -6, 24, 39]
        for i in 0..<46 {
            let x = quarters[i % 4] + (dice.unit() - 0.5) * 13, z = -47.5 - dice.unit() * 5.5, w = 1.2 + dice.unit() * 1.5, h = 0.8 + dice.unit() * 1.5
            let y = Hills.ground(x, z) + h / 2 - 0.15, v = 0.85 + 0.4 * dice.unit()
            houses.append(InstanceData(
                .place([x, y, z], turn: [0, (dice.unit() - 0.5) * 0.5, 0], size: [w, h, 1.5 + dice.unit()]), vary: dice.unit(), tint: SIMD3(0.60, 0.43, 0.28) * v * SIMD3(1, 0.98, 0.94)))
            if i % 3 != 0 { windows.append(SIMD4(x + (dice.unit() - 0.5) * w * 0.5, y + h * 0.05, z + 1.6, 0.5 + 0.8 * dice.unit())) }
        }
        masonry.append((Crop(mesh: Solid.block(worn: 0.03).mesh(device), memory: device.buffer(houses), count: houses.count), StoneMaterial.cut(scale: 0.8, bump: 1, dust: 0.4, worn: true)))
        lamps = device.buffer(windows)
        lampCount = windows.count

        let ox: Float = -23.5, oz: Float = -40, size: Float = 0.72, oy = Hills.ground(ox, oz)
        crops.append(Crop(mesh: Props.obelisk().mesh(device), memory: device.buffer([InstanceData(.place([ox, oy, oz], size: SIMD3(repeating: size)))]), count: 1))
        var gold = Painted(), point = Painted()
        gold.add(.pyramid(half: 1, height: 1.27), Props.gold, rough: 0.25, metal: 1)
        point.add(.pyramid(half: 0.40, height: 1.2), Props.gold, rough: 0.25, metal: 1)
        tip = gold.mesh(device)
        needle = point.mesh(device)
        tipPlaces = elders.map { x, z, h in InstanceData(.place([x, base(x, z, h) + h * 1.27 * 0.90, z], turn: turn, size: SIMD3(repeating: h * 0.104))) }
        needlePlace = InstanceData(.place([ox, oy + 12.8 * size, oz], size: SIMD3(repeating: size)))
        painted = crops
        stones = masonry
        boat = Props.boat().mesh(device)
    }

    private static func dunes() -> Solid {
        let nu = 260, nv = 180
        return Solid.sheet(nu, nv) { u, v in
            let x = (Double(u) - 0.5) * 340, z = 12 - Double(v) * 200
            return SIMD3(Float(x), Float(Hills.height(x, z)), Float(z))
        }
    }

    // MARK: Light

    /// The numbers for one hour. `towards` is where the sun or the moon stands.
    static func uniforms(_ h: Hour, towards d: SIMD3<Float>, in country: Country?) -> FarUniforms {
        var u = FarUniforms()
        let e = max(0.16, mix(h.sunElevation, 0.5, smooth(0.3, 0.7, h.night))), a = atan2(d.x, -d.z)
        let l = simd_normalize(SIMD3(sin(a) * cos(e) * 1.25 - 0.5 * e, sin(e), mix(0.02, 0.45, clamp(e))))
        u.light = l
        u.sun = h.farSun * h.farSunStrength
        u.sky = h.farSky * h.farHemisphere
        u.ground = h.farGround * h.farHemisphere
        u.environment = 0.35 + 0.35 * (1 - h.night)
        u.fog = h.fogDensity
        u.lamp = h.lamp
        u.water = h.water
        u.river = Float(Hills.river)
        u.sea = SIMD4(-170, 170, Float(Hills.river) - 13.5, Float(Hills.river) + 13.5)
        u.waterTint = .one
        u.waterLevel = Place.ground - 0.62
        country?.fill(&u)
        u.shadowTexel = 1 / Float(shadowSize)
        // the whole plain, seen from the light
        let z = l, x = simd_normalize(simd_cross([0, 1, 0], z)), y = simd_cross(z, x), centre: SIMD3<Float> = country == nil ? [0, -5, -58] : [0, 0, -78]
        let wide: Float = country == nil ? 62 : 80, tall: Float = country == nil ? 46 : 58, deep: Float = country == nil ? 130 : 150
        func row(_ axis: SIMD3<Float>, _ half: Float, _ sign: Float) -> SIMD4<Float> { SIMD4(axis * (sign / (2 * half)), 0.5 - sign * simd_dot(axis, centre) / (2 * half)) }
        u.shadow = simd_float4x4(rows: [row(x, wide, 1), row(y, tall, -1), row(z, deep, -1), SIMD4(0, 0, 0, 1)])
        return u
    }

    // MARK: Drawing

    private func fleet(_ time: Float, _ arena: Arena) -> Int {
        let places = Self.boats.map { b -> InstanceData in
            var x = b.x + time * b.speed
            x -= ((x + 70) / 140).rounded(.down) * 140
            let bob = 0.04 * sin(time * 0.9 + b.x), roll = 0.012 * sin(time * 0.7 + b.x)
            return InstanceData(.place([x, Place.ground - 0.5 + bob, Float(Hills.river) + b.z], turn: [roll, b.turn, 0], size: SIMD3(repeating: b.size * 0.78)))
        }
        return arena.push(places)
    }

    /// Nothing out there moves that throws a shadow, so they are drawn only when the light has turned. But then every time: `draw` looks them
    /// up with the numbers of the moment, and in an older picture of them they would slide away and jump back.
    func shadows(_ c: MTLCommandBuffer, _ u: FarUniforms, _ arena: Arena, depth: MTLDepthStencilState, in country: Country?) {
        guard u.light != lightFor || shadowsOf !== country || areOfGiza != (country == nil) else { return }
        lightFor = u.light
        (shadowsOf, areOfGiza) = (country, country == nil)
        let p = MTLRenderPassDescriptor()
        p.depthAttachment.texture = shadowMap
        p.depthAttachment.loadAction = .clear
        p.depthAttachment.clearDepth = 1
        p.depthAttachment.storeAction = .store
        let e = c.makeRenderCommandEncoder(descriptor: p)!
        e.label = "Land shadows"
        e.setDepthStencilState(depth)
        e.setDepthClipMode(.clamp)
        e.setDepthBias(2, slopeScale: 1.6, clamp: 0.01)
        e.setVertexBuffer(arena.buffer, offset: arena.push(u), index: 4)
        if let country {
            e.setRenderPipelineState(landShadow)
            e.setVertexBuffer(country.land.vertices, offset: 0, index: 0)
            e.drawIndexedPrimitives(type: .triangle, indexCount: country.land.count, indexType: .uint32, indexBuffer: country.land.indices, indexBufferOffset: 0)
            for isStone in [true, false] {
                e.setRenderPipelineState(isStone ? solidShadow : paintedShadow)
                for r in country.away where (r.stuff != nil) == isStone { e.draw(shapes[r.shape], r.memory, count: r.count) }
            }
            e.endEncoding()
            return
        }
        e.setRenderPipelineState(landShadow)
        e.setVertexBuffer(land.vertices, offset: 0, index: 0)
        e.drawIndexedPrimitives(type: .triangle, indexCount: land.count, indexType: .uint32, indexBuffer: land.indices, indexBufferOffset: 0)
        e.setRenderPipelineState(solidShadow)
        for s in stones { e.draw(s.crop.mesh, s.crop.memory, count: s.crop.count) }
        e.setRenderPipelineState(paintedShadow)
        for p in painted { e.draw(p.mesh, p.memory, count: p.count) }
        e.draw(boat, arena.buffer, at: fleet(0, arena), count: Self.boats.count)
        e.endEncoding()
    }

    /// Into a pass that already has the frame at 2, the sky's numbers at 0 and the reflections at 5.
    func draw(_ e: MTLRenderCommandEncoder, _ u: FarUniforms, time: Float, tipGlow: Float, quarry: Carving, air: MTLTexture, haze: MTLTexture, _ arena: Arena, in country: Country?) {
        let memory = arena.buffer, numbers = arena.push(u)
        e.setVertexBuffer(memory, offset: numbers, index: 4)
        e.setFragmentBuffer(memory, offset: numbers, index: 4)
        e.setFragmentTexture(shadowMap, index: 6)
        if let country {
            draw(country, e, time: time, quarry: quarry, arena)
            return drawWater(e, air, haze)
        }

        e.setRenderPipelineState(paintedPipeline)
        for p in painted { e.draw(p.mesh, p.memory, count: p.count) }
        e.draw(boat, memory, at: fleet(time, arena), count: Self.boats.count)
        func shining(_ i: InstanceData) -> InstanceData {
            var i = i
            i.effect.x = tipGlow
            return i
        }
        e.draw(tip, memory, at: arena.push(tipPlaces.map(shining)), count: tipPlaces.count)
        e.draw(needle, memory, at: arena.push(shining(needlePlace)))

        e.setRenderPipelineState(stonePipeline)
        e.set(quarry)
        for s in stones {
            var m = s.material
            e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
            e.draw(s.crop.mesh, s.crop.memory, count: s.crop.count)
        }

        e.setRenderPipelineState(landPipeline)
        e.setVertexBuffer(land.vertices, offset: 0, index: 0)
        e.drawIndexedPrimitives(type: .triangle, indexCount: land.count, indexType: .uint32, indexBuffer: land.indices, indexBufferOffset: 0)

        drawWater(e, air, haze)
    }
    private func drawWater(_ e: MTLRenderCommandEncoder, _ air: MTLTexture, _ haze: MTLTexture) {
        e.setRenderPipelineState(waterPipeline)
        e.setFragmentTexture(air, index: 0)
        e.setFragmentTexture(haze, index: 1)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
    }
    /// Front to back as far as possible: trees and houses hide much of the ground.
    private func draw(_ country: Country, _ e: MTLRenderCommandEncoder, time: Float, quarry: Carving, _ arena: Arena) {
        e.setRenderPipelineState(paintedPipeline)
        for r in country.away where r.stuff == nil { e.draw(shapes[r.shape], r.memory, count: r.count) }
        for s in country.fleet(time) { e.draw(shapes[s.shape], arena.buffer, at: arena.push(s.instances), count: s.instances.count) }
        e.setRenderPipelineState(stonePipeline)
        e.set(quarry)
        for r in country.away {
            guard let stuff = r.stuff else { continue }
            var m = shapes.materials[stuff]
            e.setFragmentBytes(&m, length: MemoryLayout<StoneMaterial>.stride, index: 3)
            e.draw(shapes[r.shape], r.memory, count: r.count)
        }
        e.setRenderPipelineState(countryPipeline)
        var look = country.look
        e.setFragmentBytes(&look, length: MemoryLayout<CountryUniforms>.stride, index: 3)
        e.setVertexBuffer(country.land.vertices, offset: 0, index: 0)
        e.setVertexBuffer(country.covers, offset: 0, index: 1)
        e.drawIndexedPrimitives(type: .triangle, indexCount: country.land.count, indexType: .uint32, indexBuffer: country.land.indices, indexBufferOffset: 0)
    }
    /// After the sky, because the light of the lamps lies over everything.
    func drawLamps(_ e: MTLRenderCommandEncoder, _ u: FarUniforms, in country: Country?) {
        guard u.lamp > 0.01 else { return }
        e.setRenderPipelineState(lampPipeline)
        e.setVertexBuffer(country?.lamps ?? lamps, offset: 0, index: 1)
        e.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: country?.lampCount ?? lampCount)
    }
}
