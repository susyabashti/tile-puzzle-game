// How light meets a surface: sun or moon, sky, rim, reflections, shadow.
#pragma once
#include "Light.h"
#include "ShaderTypes.h"

constexpr sampler kShadow(filter::linear, compare_func::less_equal, address::clamp_to_edge);
constexpr sampler kNearest(filter::nearest, address::clamp_to_edge);
constexpr sampler kCube(filter::linear, mip_filter::linear);

struct Finish {
    float3 albedo;
    float roughness;
    float metallic;
    float coat;
    float coatRoughness;
    float environment;   // strength of reflections
    float occlusion;
    float glass;         // 1 where the surface is polished stone or glass
    float3 emission;
};

struct LightContext {
    constant FrameUniforms& frame;
    texturecube<float> environment;  // already mixed for the present hour
    depth2d_array<float> shadowMap;  // near the board, and the whole site
};

static inline float distributionGGX(float a, float nh) {
    float a2 = a * a, d = nh * nh * (a2 - 1.) + 1.;
    return a2 / (M_PI_F * d * d);
}
static inline float visibilityGGX(float a, float nl, float nv) {
    float a2 = a * a;
    return .5 / max(nl * sqrt(a2 + (1. - a2) * nv * nv) + nv * sqrt(a2 + (1. - a2) * nl * nl), 1e-6);
}
static inline float3 schlick(float3 f0, float vh) {
    float f = exp2((-5.55473 * vh - 6.98316) * vh);
    return f0 * (1. - f) + f;
}
static inline float2 environmentTerm(float nv, float roughness) {
    float4 r = roughness * float4(-1., -.0275, -.572, .022) + float4(1., .0425, 1.04, -.04);
    float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    return float2(-1.04, 1.04) * a + r.zw;
}
static inline float3 reflected(thread const LightContext& c, float3 d, float roughness) {
    return c.environment.sample(kCube, d, level(roughness * float(c.environment.get_num_mip_levels() - 1))).rgb;
}

// Soft shadow that widens with distance from whatever casts it.
static inline float sunlight(thread const LightContext& c, float3 world, float3 n, float2 pixel) {
    float4 s = c.frame.shadow[0] * float4(world + n * .02, 1.);
    uint map = 0;
    float softness = c.frame.shadowSoftness.x;
    if (any(abs(s.xy - .5) > .496) || s.z > 1.) {
        s = c.frame.shadow[1] * float4(world + n * .05, 1.);
        map = 1;
        softness = c.frame.shadowSoftness.y;
        if (any(abs(s.xy - .5) > .496)) return 1.;
    }
    if (s.z > 1.) return 1.;
    float z = s.z - .0004, texel = c.frame.shadowTexel;
    if (kLight && map == 1) {  // coarser, and seen from close by: nine looks side by side, where the first five do not agree
        const float o = texel * 2.;
        float all = c.shadowMap.sample_compare(kShadow, s.xy, map, z);
        for (int i = 0; i < 4; i++) all += c.shadowMap.sample_compare(kShadow, s.xy + o * float2(i & 1 ? 1. : -1., i & 2 ? 1. : -1.), map, z);
        if (kPlainShadow || all < .01 || all > 4.99) return all * .2;
        for (int i = 0; i < 4; i++) all += c.shadowMap.sample_compare(kShadow, s.xy + o * (i & 1 ? 1. : -1.) * (i & 2 ? float2(1., 0.) : float2(0., 1.)), map, z);
        return all / 9.;
    }
    if (kLight) {  // the chip itself mixes four points in each look, so these cover 25
        const float o = texel * 1.25;
        if (kPlainShadow) {
            return .5 * (c.shadowMap.sample_compare(kShadow, s.xy + float2(-o, o) * .5, map, z) + c.shadowMap.sample_compare(kShadow, s.xy + float2(o, -o) * .5, map, z));
        }
        return .25 * (c.shadowMap.sample_compare(kShadow, s.xy + float2(-o, -o), map, z) + c.shadowMap.sample_compare(kShadow, s.xy + float2(o, -o), map, z) +
                      c.shadowMap.sample_compare(kShadow, s.xy + float2(-o, o), map, z) + c.shadowMap.sample_compare(kShadow, s.xy + o, map, z));
    }
    float j = fract(52.9829189 * fract(dot(pixel, float2(.06711056, .00583715)))) * 6.2831853;
    float2x2 turn = float2x2(cos(j), sin(j), -sin(j), cos(j));
    const float widest = 14.;
    float blocker = 0., hits = 0.;
    for (int i = 0; i < 8; i++) {
        float2 o = turn * (sqrt((float(i) + .5) / 8.) * float2(cos(float(i) * 2.399963), sin(float(i) * 2.399963)));
        float d = c.shadowMap.sample(kNearest, s.xy + o * texel * widest, map);
        if (d < z) { blocker += d; hits += 1.; }
    }
    if (hits < .5) return 1.;
    float spread = clamp((z - blocker / hits) * softness, 1.2, widest), lit = 0.;
    // The first few looks go all over the disc, so they are enough in deep shadow. Not where the edge of a wide shadow passes:
    // there they would leave dots, and it takes twice as many looks as anywhere else.
    bool isPlain = spread < 4. || hits > 7.5;
    for (int i = 0; i < 32; i++) {
        float k = float(i < 16 ? 2 * ((i * 5 + 15) & 15) + 1 : 2 * (i - 16));
        float2 o = turn * (sqrt((k + .5) / 32.) * float2(cos(k * 2.399963), sin(k * 2.399963)));
        lit += c.shadowMap.sample_compare(kShadow, s.xy + o * texel * spread, map, z);
        if (i == 4 && isPlain && (lit < .01 || lit > 4.99)) return lit * .2;
        if (i == 15 && (spread < 4. || lit < .01 || lit > 15.99)) return lit / 16.;
    }
    return lit / 32.;
}

struct Lobe {
    float3 diffuse, specular, coat;
};
static inline void addLight(thread Lobe& o, float3 l, float3 irradiance, float3 n, float3 v, float nv, float alpha, float3 f0, thread const Finish& f) {
    float nl = saturate(dot(n, l));
    if (nl <= 0.) return;
    float3 h = normalize(l + v);
    float nh = saturate(dot(n, h)), vh = saturate(dot(v, h));
    o.diffuse += irradiance * nl / M_PI_F;
    o.specular += irradiance * nl * schlick(f0, vh) * visibilityGGX(alpha, nl, nv) * distributionGGX(alpha, nh);
    if (f.coat > 0.) {
        float ca = max(f.coatRoughness * f.coatRoughness, .0028);
        o.coat += irradiance * nl * schlick(float3(.04), vh) * visibilityGGX(ca, nl, nv) * distributionGGX(ca, nh);
    }
}

// The short-lived lights of the game: bursting runes, beams, molten tiles. They are close by and soon over, so they throw no shadows.
static inline void addFlares(thread Lobe& o, constant FrameUniforms& frame, float3 world, float3 n, float3 v, float nv, float alpha, float3 f0, thread const Finish& f) {
    int count = int(frame.flareCount.x);
    if (count == 0) return;
    Finish wide = f;
    wide.coatRoughness = max(f.coatRoughness, .20);  // a flame is not a point: its reflection has a size
    if (kLight) wide.coat = 0.;
    float wideAlpha = max(alpha, .05);
    for (int i = 0; i < count; i++) {
        float4 place = frame.flarePlaces[i], bar = frame.flareBars[i];
        float3 d = place.xyz - world;
        d -= bar.xyz * clamp(dot(d, bar.xyz) * bar.w, -1., 1.);  // to the nearest point of a bar
        float away = dot(d, d), left = 1. - away / (place.w * place.w);
        if (left <= 0.) continue;
        if (kPlainLight) {  // over in the blink of an eye: that it gets bright is enough
            o.diffuse += frame.flareColours[i].rgb * (left * left / (away + .35) * saturate(dot(n, d) * rsqrt(max(away, 1e-4))) / M_PI_F);
            continue;
        }
        addLight(o, d * rsqrt(max(away, 1e-4)), frame.flareColours[i].rgb * (left * left / (away + .35)), n, v, nv, wideAlpha, f0, wide);
    }
}

static inline float3 shade(thread const LightContext& c, thread const Finish& f, float3 world, float3 n, float3 v, float2 pixel, bool shadowed = true) {
    float nv = clamp(dot(n, v), 1e-3, 1.);
    float roughness = clamp(f.roughness, .0525, 1.), alpha = roughness * roughness;
    float3 diffuseColour = f.albedo * (1. - f.metallic), f0 = mix(float3(.04), f.albedo, f.metallic);
    float lit = shadowed && dot(n, c.frame.lightDirection) > 0. ? sunlight(c, world, n, pixel) : 1.;  // what is turned away gets no sun anyway

    Lobe direct = {float3(0.), float3(0.), float3(0.)};
    addLight(direct, c.frame.lightDirection, c.frame.lightColour * c.frame.lightIntensity * lit, n, v, nv, alpha, f0, f);
    Finish bare = f;  // only the sun shines in the coat as well
    if (kPlainLight) bare.coat = 0.;
    addLight(direct, c.frame.rimDirection, c.frame.rimColour, n, v, nv, alpha, f0, bare);

    float3 fire = float3(0.);  // the bowls together, as one light from where most of it comes
    float all = 0.;
    for (int i = 0; i < 4; i++) {
        float3 d = c.frame.fires[i].xyz - world;
        float away = dot(d, d), r = rsqrt(max(away, .09)), strength = c.frame.fires[i].w * r * sqrt(r) * sq(saturate(1. - away * .0011));
        all += strength;
        fire += d * (r * strength);
    }
    if (all > .004) {
        float one = length(fire);
        addLight(direct, fire / max(one, 1e-4), c.frame.fireColour * one, n, v, nv, alpha, f0, bare);
        direct.diffuse += c.frame.fireColour * (max(all - one, 0.) * .5 / M_PI_F);
    }
    addFlares(direct, c.frame, world, n, v, nv, alpha, f0, f);

    float3 wide = reflected(c, n, 1.) * f.environment;
    float3 around = mix(c.frame.groundColour, c.frame.skyColour, .5 * n.y + .5) / M_PI_F + wide;
    float2 e = environmentTerm(nv, roughness);
    float3 single = f0 * e.x + e.y;
    float missing = 1. - (e.x + e.y);
    float3 average = f0 + (1. - f0) * .047619, multiple = single * average / (1. - missing * average) * missing;
    // one look at the surroundings can serve for the coat and for what lies below it, where hardly anything is mirrored
    float sharp = kPlainLight ? mix(roughness, f.coatRoughness, f.coat) : roughness;
    float3 r = normalize(mix(reflect(-v, n), n, kPlainLight ? sharp * sharp : alpha)), mirrored = reflected(c, r, sharp);
    float3 indirectSpecular = mirrored * f.environment * single + multiple * wide;
    float3 indirectDiffuse = around * diffuseColour * (1. - max3(single.x + multiple.x, single.y + multiple.y, single.z + multiple.z));

    float ao = f.occlusion, amb = c.frame.ambient;
    float3 colour = direct.diffuse * diffuseColour * mix(.45, 1., ao) + direct.specular * ao;
    colour += indirectDiffuse * ao * amb + indirectSpecular * ao * ao * mix(amb, 1., max(f.metallic, f.glass));
    colour += f.emission;
    if (f.coat > 0.) {
        float2 ce = environmentTerm(nv, max(f.coatRoughness, .0525));
        float3 coat = direct.coat + (kPlainLight ? mirrored : reflected(c, reflect(-v, n), f.coatRoughness)) * f.environment * (.04 * ce.x + ce.y) * ao;
        colour = colour * (1. - f.coat * schlick(float3(.04), nv)) + coat * f.coat;
    }
    return colour;
}

// Air between the eye and far things: thicker low down, glowing towards the sun.
static inline float3 throughAir(constant FrameUniforms& f, float3 colour, float3 world) {
    float3 d = world - f.camera;
    float far_ = length(d), k = 1. - exp(-pow(max(0., far_ - 26.) * f.fogDensity, 1.35));
    float3 dir = d / max(far_, 1e-3);
    float s = pow(saturate(dot(dir, f.sunDirection)), 6.);
    return mix(colour, mix(f.fogColour, f.fogSunColour, s), k);
}
