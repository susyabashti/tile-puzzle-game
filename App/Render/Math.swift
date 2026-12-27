import simd

func mix(_ a: Float, _ b: Float, _ k: Float) -> Float { a + (b - a) * k }
func mix(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ k: Float) -> SIMD3<Float> { a + (b - a) * k }
func clamp(_ x: Float, _ a: Float = 0, _ b: Float = 1) -> Float { min(max(x, a), b) }
func smooth(_ a: Float, _ b: Float, _ x: Float) -> Float {
    let t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)
}
/// Moves a value towards a goal at a rate that does not depend on the frame rate.
func ease(_ value: inout Float, to goal: Float, rate: Float, _ dt: Float) { value += (goal - value) * (1 - exp(-rate * dt)) }

extension simd_float4x4 {
    static func translation(_ t: SIMD3<Float>) -> simd_float4x4 {
        var m = matrix_identity_float4x4
        m.columns.3 = SIMD4(t, 1)
        return m
    }
    static func scale(_ s: SIMD3<Float>) -> simd_float4x4 { simd_float4x4(diagonal: SIMD4(s, 1)) }

    static func rotation(_ q: simd_quatf) -> simd_float4x4 { simd_float4x4(q) }

    /// Tilt about x, then y, then z, the order the runes use.
    static func tilt(_ r: SIMD3<Float>) -> simd_float4x4 {
        let x = simd_quatf(angle: r.x, axis: [1, 0, 0]), y = simd_quatf(angle: r.y, axis: [0, 1, 0]), z = simd_quatf(angle: r.z, axis: [0, 0, 1])
        return simd_float4x4(x * y * z)
    }
    /// Right-handed, looking down -z, depth 0...1.
    static func perspective(fov: Float, aspect: Float, near: Float, far: Float) -> simd_float4x4 {
        let y = 1 / tan(fov / 2), z = far / (near - far)
        return simd_float4x4(SIMD4(y / aspect, 0, 0, 0), SIMD4(0, y, 0, 0), SIMD4(0, 0, z, -1), SIMD4(0, 0, z * near, 0))
    }
    static func look(from eye: SIMD3<Float>, at target: SIMD3<Float>, up: SIMD3<Float> = [0, 1, 0]) -> simd_float4x4 {
        let z = simd_normalize(eye - target), x = simd_normalize(simd_cross(up, z)), y = simd_cross(z, x)
        return simd_float4x4(
            SIMD4(x.x, y.x, z.x, 0), SIMD4(x.y, y.y, z.y, 0), SIMD4(x.z, y.z, z.z, 0),
            SIMD4(-simd_dot(x, eye), -simd_dot(y, eye), -simd_dot(z, eye), 1))
    }
}

/// The camera that looks at the board, and the ways to get between the screen and the world.
struct Camera {
    var position: SIMD3<Float>
    var target: SIMD3<Float>
    var fov: Float = 24 * .pi / 180
    var near: Float = 5
    var far: Float = 520
    var aspect: Float

    /// Half of what it takes in from side to side, where the board is.
    var halfWidth: Float { position.z * tan(fov / 2) * aspect }

    var view: simd_float4x4 { .look(from: position, at: target) }
    var projection: simd_float4x4 { .perspective(fov: fov, aspect: aspect, near: near, far: far) }

    /// The direction from the eye through a point on the screen, given as -1...1.
    func ray(_ p: SIMD2<Float>) -> SIMD3<Float> {
        let t = tan(fov / 2), local = SIMD4(p.x * t * aspect, p.y * t, -1, 0)
        let w = view.transpose * local  // the view has no scale, so its transpose turns directions back
        return simd_normalize(SIMD3(w.x, w.y, w.z))
    }
    func project(_ p: SIMD3<Float>) -> SIMD2<Float> {
        let c = projection * view * SIMD4(p, 1)
        return SIMD2(c.x, c.y) / c.w
    }
}
