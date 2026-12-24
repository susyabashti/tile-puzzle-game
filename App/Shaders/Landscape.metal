// The land beyond the forecourt: dunes, the Nile, palms, a village and the older pyramids, under a light of their own.
#include "Atmosphere.h"
#include "Lighting.h"
#include "Stone.h"

// ---- light and air ----
static inline float farSunlight(constant FarUniforms& u, depth2d<float> map, float3 world, float3 n) {
    float4 s = u.shadow * float4(world + n * .15, 1.);
    if (any(abs(s.xy - .5) > .495) || s.z > 1.) return 1.;
    float lit = 0.;
    for (int y = -1; y <= 1; y++)
        for (int x = -1; x <= 1; x++) lit += map.sample_compare(kShadow, s.xy + float2(x, y) * u.shadowTexel * .8, s.z - .0012);
    return lit / 9.;
}
static inline float3 throughFarAir(constant FrameUniforms& frame, constant FarUniforms& u, float3 colour, float3 world, float strength) {
    float3 d = world - frame.camera;
    float l = length(d), k = 1. - exp(-sq(u.fog * l));
    return mix(colour, mix(frame.fogColour, frame.fogSunColour, pow(saturate(dot(d / l, frame.sunDirection)), 7.)), k * strength);
}
static inline float3 farShade(constant FrameUniforms& frame, constant FarUniforms& u, thread const Finish& f, float3 world, float3 n, depth2d<float> map,
                              texturecube<float> environment) {
    float3 view = normalize(frame.camera - world);
    float lit = farSunlight(u, map, world, n), nl = saturate(dot(n, u.light)), nv = clamp(dot(n, view), 1e-3, 1.);
    float3 diffuse = f.albedo * (1. - f.metallic), f0 = mix(float3(.04), f.albedo, f.metallic);
    float mips = float(environment.get_num_mip_levels() - 1);
    float3 around = mix(u.ground, u.sky, .5 * n.y + .5) / M_PI_F + environment.sample(kCube, n, level(mips)).rgb * u.environment;
    float3 c = diffuse * (u.sun * nl * lit * mix(.55, 1., f.occlusion) / M_PI_F + around * f.occlusion);
    float2 e = environmentTerm(nv, f.roughness);
    c += environment.sample(kCube, reflect(-view, n), level(f.roughness * mips)).rgb * (f0 * e.x + e.y) * u.environment * f.occlusion;
    float3 h = normalize(u.light + view);
    float a = max(f.roughness * f.roughness, .01);
    c += u.sun * nl * lit * schlick(f0, saturate(dot(view, h))) * visibilityGGX(a, nl, nv) * distributionGGX(a, saturate(dot(n, h)));
    return throughFarAir(frame, u, c + f.emission, world, 1.);
}

// ---- dunes ----
struct LandOut {
    float4 position [[position]];
    float3 world;
    float3 normal;
};
struct LandVertex {
    packed_float3 position;
    packed_float3 normal;
};
vertex LandOut landVertex(uint vid [[vertex_id]], const device LandVertex* v [[buffer(0)]], constant FrameUniforms& frame [[buffer(2)]]) {
    LandOut o;
    o.world = float3(v[vid].position);
    o.normal = float3(v[vid].normal);
    o.position = frame.viewProjection * float4(o.world, 1.);
    return o;
}
vertex float4 landShadow(uint vid [[vertex_id]], const device LandVertex* v [[buffer(0)]], constant FarUniforms& u [[buffer(4)]]) {
    float4 s = u.shadow * float4(float3(v[vid].position), 1.);
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}
struct FarSolid {  // the first two of any solid's vertex values are its place and normal
    packed_float3 position;
    packed_float3 normal;
};
struct FarPainted {
    packed_float3 position;
    packed_float3 normal;
    packed_float3 colour;
    packed_float2 finish;
};
vertex float4 farSolidShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device FarSolid* v [[buffer(0)]],
                             const device InstanceData* instances [[buffer(1)]], constant FarUniforms& u [[buffer(4)]]) {
    float4 s = u.shadow * (instances[iid].model * float4(float3(v[vid].position), 1.));
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}
vertex float4 farPaintedShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device FarPainted* v [[buffer(0)]],
                               const device InstanceData* instances [[buffer(1)]], constant FarUniforms& u [[buffer(4)]]) {
    float4 s = u.shadow * (instances[iid].model * float4(float3(v[vid].position), 1.));
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}

fragment float4 landFragment(LandOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant FarUniforms& u [[buffer(4)]],
                             texturecube<float> environment [[texture(5)]], depth2d<float> shadowMap [[texture(6)]]) {
    float3 w = in.world;
    float bank = abs(w.z - u.river);
    float3 c = frame.dustColour * (.52 + .62 * fbm(w.xz * .30)) * (.94 + .12 * fbm(float2(w.x * .12, w.y * 1.7 + w.z * .05)));
    // fields along the river, dark mud at its edge
    float green = sstep(23., 15., bank + 7. * fbm(w.xz * .13)) * step(12., bank + 3.);
    c = mix(c, mix(float3(.055, .13, .022), float3(.16, .24, .05), fbm(w.xz * float2(.5, 1.4))) * (.6 + .7 * vn(w.xz * float2(2.2, 5.))), green * .95);
    c = mix(c, float3(.12, .075, .04), sstep(14., 11.5, bank) * .8);
    float3 n = normalize(in.normal);
    float phase = (w.z * 1.5 + w.x * .5) * 2.6 + 9. * fbm(w.xz * .22), ripple = sin(phase) * sstep(3., .8, fwidth(phase));
    n = normalize(n + float3(.10, 0., .30) * ripple * exp(-abs(w.z) * .010) * (1. - green) + float3(1.6, 0., 1.1) * n * float3(1., 0., 1.));
    Finish f = {c, 1., 0., 0., .1, 1., 1., 0., float3(0.)};
    return float4(farShade(frame, u, f, w, n, shadowMap, environment), 1.);
}

// ---- the Nile mirrors the sky it lies under ----
struct WaterOut {
    float4 position [[position]];
    float3 world;
};
vertex WaterOut waterVertex(uint vid [[vertex_id]], constant FrameUniforms& frame [[buffer(2)]], constant FarUniforms& u [[buffer(4)]]) {
    float2 q = float2(vid & 1, vid >> 1) - .5;
    WaterOut o;
    o.world = float3(q.x * 340., frame.groundHeight - .62, u.river + q.y * 27.);
    o.position = frame.viewProjection * float4(o.world, 1.);
    return o;
}
static float waves(float2 q, float t) {
    return vn(q * float2(.16, .42) + float2(t * .16, 0.)) + .42 * vn(q * float2(.42, .95) - float2(t * .22, t * .10)) + .16 * vn(q * float2(1.1, 2.1) + t * .3);
}
fragment float4 waterFragment(WaterOut in [[stage_in]], constant SkyUniforms& sky [[buffer(0)]], constant FrameUniforms& frame [[buffer(2)]],
                              constant FarUniforms& u [[buffer(4)]], texture2d<float> air [[texture(0)]], texture2d<float> haze [[texture(1)]]) {
    float3 V = in.world - frame.camera;
    float far_ = length(V), t = sky.time;
    V /= far_;
    float2 q = in.world.xz;
    const float e = .3;
    float h = waves(q, t);
    float3 n = normalize(float3(h - waves(q + float2(e, 0.), t), e * 9., h - waves(q + float2(0., e), t))), r = reflect(V, n);
    r.y = abs(r.y) + .004;
    float ev = asin(min(1., r.y)), az = atan2(r.x, -r.z), sa = atan2(sky.sun.x, -sky.sun.z), da = min(abs(az - sa) * 1.7, 3.1);
    float3 s = atmosphere(air, haze, sky.exposure, max(ev * 1.6, .01), da, cos(da)) * sky.warmth + sky.zenith * .3 +
               sky.night * mix(float3(.05, .09, .18), float3(.012, .026, .07), sstep(0., .3, ev));
    float fresnel = .10 + .90 * pow(1. - saturate(dot(-V, n)), 4.);
    float3 c = mix(u.water * .55, s, fresnel);
    // the path of the sun, and of the moon
    float ds = length(float2((az - sa) * 1.4, ev - abs(asin(clamp(sky.sun.y, -1., 1.))) - .02));
    c += min(sky.disc, 6.) * .34 * exp(-ds * ds * 140.) * sstep(.45, .85, vn(q * float2(.9, 2.2) + t * .5));
    float ma = atan2(sky.moon.x, -sky.moon.z), dm = length(float2((az - ma) * 1.4, ev - asin(sky.moon.y)));
    c += sky.moonStrength * float3(.7, .9, 1.3) * exp(-dm * dm * 90.) * sstep(.35, .75, vn(q * float2(1., 2.4) + t * .5));
    return float4(throughFarAir(frame, u, c, in.world, .7), 1.);
}

// ---- things that stand on the land ----
struct FarOut {
    float4 position [[position]];
    float3 world;
    float3 normal;
    float3 colour;
    float2 finish;
    float glow [[flat]];
};
vertex FarOut farPaintedVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device FarPainted* v [[buffer(0)]],
                               const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    const device InstanceData& inst = instances[iid];
    float4x4 m = inst.model;
    float3 p = float3(v[vid].position), n = float3(v[vid].normal);
    float4 w = m * float4(p, 1.);
    if (inst.effect.y > 0.) {  // the wind in the palms
        float t = frame.time * 1.1 + m[3].x * .35 + m[3].z * .2, out = length(p.xz);
        w.xyz += inst.effect.y * float3(sin(t), .30 * sin(t * 2.3 + out * 1.7 + p.x) * out, .5 * cos(t * .8)) * sq(p.y) * .0022;
    }
    FarOut o;
    o.world = w.xyz;
    o.normal = normalize(m[0].xyz) * n.x + normalize(m[1].xyz) * n.y + normalize(m[2].xyz) * n.z;
    o.colour = float3(v[vid].colour) * inst.tint.rgb;
    o.finish = float2(v[vid].finish);
    o.glow = inst.effect.x;
    o.position = frame.viewProjection * w;
    return o;
}
fragment float4 farPaintedFragment(FarOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant FarUniforms& u [[buffer(4)]],
                                   texturecube<float> environment [[texture(5)]], depth2d<float> shadowMap [[texture(6)]]) {
    float3 n = normalize(in.normal);
    if (dot(n, frame.camera - in.world) < 0.) n = -n;
    Finish f = {in.colour, in.finish.x, in.finish.y, 0., .1, 1., 1., 0., in.colour * in.glow};
    return float4(farShade(frame, u, f, in.world, n, shadowMap, environment), 1.);
}
fragment float4 farStoneFragment(StoneOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant StoneMaterial& m [[buffer(3)]],
                                 constant FarUniforms& u [[buffer(4)]], texture2d<float> relief [[texture(0)]], texture2d<float> colourMap [[texture(1)]],
                                 texture2d<float> finishMap [[texture(2)]], texturecube<float> environment [[texture(5)]], depth2d<float> shadowMap [[texture(6)]]) {
    StoneFace face = stoneFace(in, frame, m, relief, colourMap, finishMap);
    return float4(farShade(frame, u, face.finish, in.world, face.normal, shadowMap, environment), 1.);
}

// ---- lamps in the windows ----
struct LampOut {
    float4 position [[position]];
    float strength [[flat]];
};
vertex LampOut lampVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device float4* lamps [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    float2 q = float2(vid & 1, vid >> 1) - .5;
    LampOut o;
    o.strength = lamps[iid].w;
    o.position = frame.viewProjection * float4(lamps[iid].xyz + float3(q * float2(.30, .46), 0.), 1.);
    return o;
}
fragment float4 lampFragment(LampOut in [[stage_in]], constant FarUniforms& u [[buffer(4)]]) {
    return float4(float3(5., 2.1, .5) * in.strength * u.lamp, u.lamp);
}
