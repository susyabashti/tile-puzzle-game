/// The hours of one working day. Every colour and strength in the scene is read from here and blended between hours.
import simd

typealias Colour = SIMD3<Float>

struct Grade {
    var bloom: Float
    var threshold: Float
    var vignette: Float
    var exposure: Float
    var saturation: Float
    var contrast: Float
    var lift: Colour
    var gain: Colour
    var rays: Float
    var rayColour: Colour
}

struct Hour {
    var time: Float
    var direction: Colour
    var key: Colour
    var keyStrength: Float
    var sky: Colour
    var ground: Colour
    var hemisphere: Float
    var rim: Colour
    var rimStrength: Float
    var rimDirection: Colour
    var ambient: Float
    var sunElevation: Float
    var skyExposure: Float
    var night: Float
    var moon: Float
    var disc: Colour
    var discRadius: Float
    var sunGlow: Colour
    var warmth: Colour
    var cloudSun: Colour
    var cloudAmbient: Colour
    var cloudLow: Colour
    var cloudCover: Float
    var belt: Colour
    var zenith: Colour
    var fog: Colour
    var fogSun: Colour
    var fogDensity: Float
    var farSun: Colour
    var farSunStrength: Float
    var farSky: Colour
    var farGround: Colour
    var farHemisphere: Float
    var skyReflection: Colour
    var fire: Float
    var skin: Colour
    var water: Colour
    var dust: Float
    var motes: Colour
    var lamp: Float
    var grade: Grade

    /// 0 is sunrise, 1 is deep night with the moon up.
    static let all: [Hour] = [
        // sunrise
        Hour(
            time: 0, direction: [-0.86, 0.46, 0.6], key: [1, 0.76, 0.52], keyStrength: 3.7, sky: [0.42, 0.56, 1], ground: [0.6, 0.36, 0.22],
            hemisphere: 0.44, rim: [1, 0.6, 0.34], rimStrength: 1, rimDirection: [-8, 2.5, -4], ambient: 0.34, sunElevation: 0.075, skyExposure: 13,
            night: 0, moon: 0, disc: [6.5, 4, 1.7], discRadius: 0.015, sunGlow: [1.15, 0.6, 0.27], warmth: [1.08, 0.91, 0.98],
            cloudSun: [1.9, 0.92, 0.44], cloudAmbient: [0.3, 0.36, 0.66], cloudLow: [0.34, 0.25, 0.36], cloudCover: 0.47, belt: [0.26, 0.06, 0.2],
            zenith: [0.04, 0.13, 0.48], fog: [0.72, 0.55, 0.68], fogSun: [1.45, 0.88, 0.46], fogDensity: 0.0046, farSun: [1, 0.68, 0.4],
            farSunStrength: 2.1, farSky: [0.58, 0.66, 0.92], farGround: [0.55, 0.36, 0.24], farHemisphere: 0.62, skyReflection: [0.22, 0.2, 0.26],
            fire: 0.75, skin: [0.56, 0.38, 0.25], water: [0.36, 0.44, 0.6], dust: 1, motes: [1.5, 1, 0.55], lamp: 0.25,
            grade: Grade(bloom: 0.16, threshold: 1.25, vignette: 0.2, exposure: 0.98, saturation: 1.32, contrast: 1.14, lift: [0.005, 0.004, 0.007],
                         gain: [1.01, 1, 1], rays: 0.42, rayColour: [1, 0.62, 0.34])),
        // morning
        Hour(
            time: 0.22, direction: [-0.6, 0.84, 0.62], key: [1, 0.92, 0.79], keyStrength: 3.75, sky: [0.44, 0.68, 1.1], ground: [0.78, 0.6, 0.4], hemisphere: 0.5,
            rim: [0.95, 0.9, 0.82], rimStrength: 0.7, rimDirection: [-8, 5, -4], ambient: 0.36, sunElevation: 0.6, skyExposure: 9.5, night: 0,
            moon: 0, disc: [16, 14.5, 12], discRadius: 0.011, sunGlow: [0.62, 0.58, 0.48], warmth: [1, 1, 1.02], cloudSun: [1.3, 1.2, 1.05],
            cloudAmbient: [0.5, 0.6, 0.78], cloudLow: [0.4, 0.45, 0.54], cloudCover: 0.48, belt: [0.13, 0.055, 0.07], zenith: [0, 0, 0],
            fog: [0.5, 0.74, 1], fogSun: [0.92, 0.9, 0.84], fogDensity: 0.004, farSun: [1, 0.92, 0.78], farSunStrength: 2.5,
            farSky: [0.56, 0.75, 1], farGround: [0.7, 0.55, 0.36], farHemisphere: 0.62, skyReflection: [0.34, 0.38, 0.46], fire: 0.35,
            skin: [0.55, 0.47, 0.38], water: [0.04, 0.38, 0.54], dust: 1, motes: [1.2, 1.1, 0.8], lamp: 0,
            grade: Grade(bloom: 0.13, threshold: 1.4, vignette: 0.14, exposure: 0.92, saturation: 1.36, contrast: 1.14, lift: [0.003, 0.003, 0.004],
                         gain: [1.01, 1, 0.995], rays: 0.12, rayColour: [1, 0.9, 0.7])),
        // afternoon
        Hour(
            time: 0.47, direction: [0.1, 0.96, 0.64], key: [1, 0.9, 0.74], keyStrength: 3.8, sky: [0.42, 0.66, 1.1], ground: [0.82, 0.6, 0.38], hemisphere: 0.48,
            rim: [0.95, 0.88, 0.78], rimStrength: 0.7, rimDirection: [6, 6, -5], ambient: 0.36, sunElevation: 0.8, skyExposure: 9.5, night: 0,
            moon: 0, disc: [16, 14, 11], discRadius: 0.011, sunGlow: [0.6, 0.54, 0.42], warmth: [1.03, 1, 0.98], cloudSun: [1.35, 1.19, 0.98],
            cloudAmbient: [0.48, 0.58, 0.76], cloudLow: [0.42, 0.42, 0.46], cloudCover: 0.53, belt: [0.15, 0.06, 0.06], zenith: [0, 0, 0],
            fog: [0.58, 0.74, 0.96], fogSun: [1, 0.9, 0.74], fogDensity: 0.004, farSun: [1, 0.88, 0.7], farSunStrength: 2.5, farSky: [0.56, 0.73, 1],
            farGround: [0.72, 0.54, 0.34], farHemisphere: 0.6, skyReflection: [0.36, 0.37, 0.42], fire: 0.35, skin: [0.56, 0.46, 0.35],
            water: [0.04, 0.35, 0.5], dust: 1, motes: [1.3, 1.1, 0.7], lamp: 0,
            grade: Grade(bloom: 0.14, threshold: 1.35, vignette: 0.15, exposure: 0.92, saturation: 1.36, contrast: 1.15, lift: [0.003, 0.003, 0.004],
                         gain: [1.015, 1, 0.99], rays: 0.14, rayColour: [1, 0.85, 0.6])),
        // golden hour
        Hour(
            time: 0.68, direction: [0.64, 0.66, 0.7], key: [1, 0.75, 0.46], keyStrength: 4.2, sky: [0.42, 0.42, 1], ground: [0.66, 0.36, 0.18], hemisphere: 0.34,
            rim: [1, 0.5, 0.2], rimStrength: 1.5, rimDirection: [8, 2.6, -5], ambient: 0.28, sunElevation: 0.062, skyExposure: 14, night: 0, moon: 0,
            disc: [6.2, 2.7, 0.62], discRadius: 0.0165, sunGlow: [1.45, 0.66, 0.2], warmth: [1.14, 0.9, 0.9], cloudSun: [2.3, 0.86, 0.26],
            cloudAmbient: [0.26, 0.26, 0.52], cloudLow: [0.34, 0.17, 0.24], cloudCover: 0.52, belt: [0.34, 0.05, 0.2], zenith: [0.08, 0.09, 0.5],
            fog: [0.6, 0.36, 0.44], fogSun: [1.45, 0.7, 0.28], fogDensity: 0.0044, farSun: [1, 0.56, 0.24], farSunStrength: 2.7,
            farSky: [0.52, 0.48, 0.72], farGround: [0.55, 0.3, 0.16], farHemisphere: 0.62, skyReflection: [0.26, 0.19, 0.18], fire: 1.1,
            skin: [0.62, 0.4, 0.24], water: [0.52, 0.26, 0.16], dust: 0.95, motes: [1.6, 1, 0.5], lamp: 0.45,
            grade: Grade(bloom: 0.16, threshold: 1.2, vignette: 0.26, exposure: 0.97, saturation: 1.3, contrast: 1.15, lift: [0.005, 0.003, 0.006],
                         gain: [1.02, 1, 0.985], rays: 0.56, rayColour: [1, 0.52, 0.2])),
        // dusk
        Hour(
            time: 0.8, direction: [0.56, 0.8, 0.7], key: [0.52, 0.68, 0.96], keyStrength: 1.55, sky: [0.3, 0.44, 1], ground: [0.2, 0.19, 0.24],
            hemisphere: 0.46, rim: [1, 0.46, 0.24], rimStrength: 1.15, rimDirection: [8, 2.2, -5], ambient: 0.44, sunElevation: -0.06,
            skyExposure: 60, night: 0.34, moon: 0.55, disc: [0, 0, 0], discRadius: 0.0165, sunGlow: [0.5, 0.16, 0.07], warmth: [1.1, 0.88, 1.02],
            cloudSun: [0.95, 0.24, 0.17], cloudAmbient: [0.1, 0.1, 0.21], cloudLow: [0.22, 0.085, 0.12], cloudCover: 0.5, belt: [0.12, 0.02, 0.13],
            zenith: [0.03, 0.02, 0.2], fog: [0.15, 0.165, 0.29], fogSun: [0.62, 0.26, 0.2], fogDensity: 0.0056, farSun: [0.5, 0.54, 0.66],
            farSunStrength: 1, farSky: [0.28, 0.38, 0.66], farGround: [0.18, 0.15, 0.18], farHemisphere: 0.72, skyReflection: [0.13, 0.1, 0.17],
            fire: 3.4, skin: [0.36, 0.28, 0.28], water: [0.3, 0.16, 0.2], dust: 0.55, motes: [1.7, 0.9, 0.4], lamp: 1,
            grade: Grade(bloom: 0.21, threshold: 1.05, vignette: 0.3, exposure: 1.08, saturation: 1.32, contrast: 1.13, lift: [0.005, 0.004, 0.01],
                         gain: [1.01, 0.99, 1.01], rays: 0.28, rayColour: [1, 0.42, 0.28])),
        // night
        Hour(
            time: 1, direction: [0.46, 0.82, 0.74], key: [0.58, 0.73, 1], keyStrength: 1.2, sky: [0.18, 0.32, 0.86], ground: [0.17, 0.12, 0.14],
            hemisphere: 0.44, rim: [0.4, 0.58, 1], rimStrength: 1.6, rimDirection: [7, 6, -6], ambient: 0.46, sunElevation: -0.42, skyExposure: 0,
            night: 1, moon: 1, disc: [0, 0, 0], discRadius: 0.0165, sunGlow: [0, 0, 0], warmth: [1, 1, 1], cloudSun: [0.17, 0.22, 0.36],
            cloudAmbient: [0.02, 0.032, 0.074], cloudLow: [0.016, 0.026, 0.058], cloudCover: 0.44, belt: [0, 0, 0], zenith: [0, 0, 0],
            fog: [0.045, 0.095, 0.25], fogSun: [0.075, 0.115, 0.21], fogDensity: 0.0072, farSun: [0.55, 0.7, 1], farSunStrength: 1.15,
            farSky: [0.16, 0.25, 0.5], farGround: [0.06, 0.06, 0.1], farHemisphere: 0.7, skyReflection: [0.055, 0.07, 0.12], fire: 5,
            skin: [0.24, 0.26, 0.34], water: [0.05, 0.08, 0.16], dust: 0.34, motes: [1.8, 0.8, 0.25], lamp: 1,
            grade: Grade(bloom: 0.23, threshold: 0.95, vignette: 0.32, exposure: 1.2, saturation: 1.3, contrast: 1.12, lift: [0.004, 0.005, 0.01],
                         gain: [0.99, 1, 1.03], rays: 0.14, rayColour: [0.35, 0.5, 0.9])),
    ]

    static func blend(_ a: Hour, _ b: Hour, _ k: Float) -> Hour {
        let g = a.grade, h = b.grade
        return Hour(
            time: mix(a.time, b.time, k), direction: mix(a.direction, b.direction, k), key: mix(a.key, b.key, k), keyStrength: mix(a.keyStrength, b.keyStrength, k),
            sky: mix(a.sky, b.sky, k), ground: mix(a.ground, b.ground, k), hemisphere: mix(a.hemisphere, b.hemisphere, k), rim: mix(a.rim, b.rim, k),
            rimStrength: mix(a.rimStrength, b.rimStrength, k), rimDirection: mix(a.rimDirection, b.rimDirection, k),
            ambient: mix(a.ambient, b.ambient, k), sunElevation: mix(a.sunElevation, b.sunElevation, k),
            skyExposure: mix(a.skyExposure, b.skyExposure, k), night: mix(a.night, b.night, k), moon: mix(a.moon, b.moon, k),
            disc: mix(a.disc, b.disc, k), discRadius: mix(a.discRadius, b.discRadius, k), sunGlow: mix(a.sunGlow, b.sunGlow, k),
            warmth: mix(a.warmth, b.warmth, k), cloudSun: mix(a.cloudSun, b.cloudSun, k), cloudAmbient: mix(a.cloudAmbient, b.cloudAmbient, k),
            cloudLow: mix(a.cloudLow, b.cloudLow, k), cloudCover: mix(a.cloudCover, b.cloudCover, k), belt: mix(a.belt, b.belt, k),
            zenith: mix(a.zenith, b.zenith, k), fog: mix(a.fog, b.fog, k), fogSun: mix(a.fogSun, b.fogSun, k),
            fogDensity: mix(a.fogDensity, b.fogDensity, k), farSun: mix(a.farSun, b.farSun, k),
            farSunStrength: mix(a.farSunStrength, b.farSunStrength, k), farSky: mix(a.farSky, b.farSky, k),
            farGround: mix(a.farGround, b.farGround, k), farHemisphere: mix(a.farHemisphere, b.farHemisphere, k),
            skyReflection: mix(a.skyReflection, b.skyReflection, k), fire: mix(a.fire, b.fire, k), skin: mix(a.skin, b.skin, k),
            water: mix(a.water, b.water, k), dust: mix(a.dust, b.dust, k), motes: mix(a.motes, b.motes, k), lamp: mix(a.lamp, b.lamp, k),
            grade: Grade(bloom: mix(g.bloom, h.bloom, k), threshold: mix(g.threshold, h.threshold, k), vignette: mix(g.vignette, h.vignette, k),
                         exposure: mix(g.exposure, h.exposure, k), saturation: mix(g.saturation, h.saturation, k),
                         contrast: mix(g.contrast, h.contrast, k), lift: mix(g.lift, h.lift, k), gain: mix(g.gain, h.gain, k),
                         rays: mix(g.rays, h.rays, k), rayColour: mix(g.rayColour, h.rayColour, k)))
    }

    /// The light at one moment, and which two hours of reflections to mix for it.
    static func at(_ t: Float) -> (hour: Hour, from: Int, to: Int, mix: Float) {
        let t = min(max(t, 0), 1)
        var i = 0
        while i < all.count - 2, t > all[i + 1].time { i += 1 }
        let a = all[i], b = all[i + 1], u = (t - a.time) / (b.time - a.time), k = u * u * (3 - 2 * u)
        var h = blend(a, b, k)
        // light falls off by orders of magnitude after sunset, so exposure blends as a power
        if a.skyExposure > 0, b.skyExposure > 0 { h.skyExposure = a.skyExposure * powf(b.skyExposure / a.skyExposure, k) }
        return (h, i, i + 1, k)
    }
}

/// Where the sun and the moon stand, in screen coordinates (-1...1).
func heavens(_ t: Float) -> (sun: SIMD2<Float>, moon: SIMD2<Float>) {
    let c = min(1, max(0, t / 0.755))
    var sun = SIMD2<Float>(-0.665 + 1.365 * c, 0.085 + 2.1 * sinf(.pi * min(1, max(-0.06, c))))
    if t > 0.66 { let f = (t - 0.66) / 0.14; sun.y -= 0.16 * f * f }
    let m = min(1, max(0, (t - 0.76) / 0.24)), e = 1 - (1 - m) * (1 - m)
    return (sun, SIMD2(0.93 - 0.15 * e, 0.02 + 0.46 * e))
}
