// The land beyond the forecourt: dunes, the Nile, palms, a village and the older pyramids, under a light of their own.
#include "Atmosphere.h"
#include "Lighting.h"
#include "Stone.h"

// ---- light and air ----
static inline float farSunlight(constant FarUniforms& u, depth2d<float> map, float3 world, float3 n) {
    float4 s = u.shadow * float4(world + n * .15, 1.);
    if (any(abs(s.xy - .5) > .495) || s.z > 1.) return 1.;
    if (kLight) {
        const float o = u.shadowTexel * .6, z = s.z - .0012;
        return .5 * (map.sample_compare(kShadow, s.xy + o, z) + map.sample_compare(kShadow, s.xy - o, z));
    }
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
    float nl = saturate(dot(n, u.light)), lit = nl > 0. ? farSunlight(u, map, world, n) : 1., nv = clamp(dot(n, view), 1e-3, 1.);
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
    float3 c = frame.dustColour * (.52 + .62 * soft(w.xz * .30)) * (.94 + .12 * soft(float2(w.x * .12, w.y * 1.7 + w.z * .05)));
    // fields along the river, dark mud at its edge
    float green = sstep(23., 15., bank + 7. * soft(w.xz * .13)) * step(12., bank + 3.);
    c = mix(c, mix(float3(.040, .16, .022), float3(.17, .34, .045), soft(w.xz * float2(.5, 1.4))) * (.6 + .7 * vn(w.xz * float2(2.2, 5.))), green * .95);
    c = mix(c, float3(.12, .075, .04), sstep(14., 11.5, bank) * .8);
    float3 n = normalize(in.normal);
    float phase = (w.z * 1.5 + w.x * .5) * 2.6 + 9. * soft(w.xz * .22), ripple = sin(phase) * sstep(3., .8, fwidth(phase));
    n = normalize(n + float3(.10, 0., .30) * ripple * exp(-abs(w.z) * .010) * (1. - green) + float3(1.6, 0., 1.1) * n * float3(1., 0., 1.));
    Finish f = {c, 1., 0., 0., .1, 1., 1., 0., float3(0.)};
    return float4(farShade(frame, u, f, w, n, shadowMap, environment), 1.);
}

// ---- the other six countries ----
struct CountryOut {
    float4 position [[position]];
    float3 world;
    float3 normal;
    float3 cover;  // grass, rock, fields
};
vertex CountryOut countryVertex(uint vid [[vertex_id]], const device LandVertex* v [[buffer(0)]], const device uchar4* covers [[buffer(1)]],
                                constant FrameUniforms& frame [[buffer(2)]]) {
    CountryOut o;
    o.world = float3(v[vid].position);
    o.normal = float3(v[vid].normal);
    o.cover = float3(covers[vid].xyz) / 255.;
    o.position = frame.viewProjection * float4(o.world, 1.);
    return o;
}
/// Broad patches with soft, narrow borders, 0...1.
static float patches(float2 q) {
    float2 i = floor(q), f = sstep(.36, .64, fract(q));
    return mix(mix(h21(i), h21(i + float2(1., 0.)), f.x), mix(h21(i + float2(0., 1.)), h21(i + 1.), f.x), f.y);
}
fragment float4 countryFragment(CountryOut in [[stage_in]], constant SkyUniforms& sky [[buffer(0)]], constant FrameUniforms& frame [[buffer(2)]],
                                constant CountryUniforms& m [[buffer(3)]], constant FarUniforms& u [[buffer(4)]], texturecube<float> environment [[texture(5)]],
                                depth2d<float> shadowMap [[texture(6)]]) {
    float3 w = in.world;
    float2 q = w.xz;
    float above = w.y - m.level, broad = soft(q * .30), fine = vn(q * float2(2.2, 4.)), steep = 1. - normalize(in.normal).y;
    float3 c = m.soil * (.52 + .62 * broad) * (.94 + .12 * soft(float2(w.x * .12, w.y * 1.7 + w.z * .05)));
    // sand by the water, wet where the waves have been
    float grass = in.cover.x;
    c = mix(c, m.sand * (.74 + .5 * soft(q * .4)), sstep(1.15, .35, above) * (1. - grass));
    // grass: broad patches, tufts, and worn places where the soil shows
    float3 green = mix(m.darkGrass, m.lightGrass, saturate(.62 * soft(q * .21 + 3.) + .5 * vn(q * float2(1.3, 2.4)) - .06)) * (.55 + .75 * fine);
    c = mix(c, green, grass * sstep(.18, .42, broad * .7 + .35 * fine + .35 * grass));
    // fields in strips, some of them ripe, away from the building site
    float strip = patches(float2(w.x * .17 + w.z * .05, w.z * .30) + .35 * vn(q * .35));
    c = mix(c, mix(m.darkGrass * 1.2, float3(.40, .33, .10), strip) * (.6 + .7 * vn(q * float2(2.2, 5.))) * (.8 + .4 * sstep(.0, .2, abs(fract(w.z * 1.1) - .5))), in.cover.z * sstep(-33., -45., w.z));
    // bare rock on the heights and wherever it is steep
    float layers = soft(float2(w.x * .10 + w.z * .06, w.y * .9)), bare = sstep(.30, .72, in.cover.y * .75 + broad * .55 + steep * .9 - .30) * step(.01, in.cover.y);
    c = mix(c, m.rock * (.50 + .55 * layers + .35 * vn(q * 1.7)), bare);
    c = mix(c, mix(m.darkGrass, m.lightGrass, .35) * .8, bare * .7 * sstep(.52, .66, soft(q * .55 + 7.)) * sstep(.55, .25, steep));  // scrub in the clefts
    // the edge of the water
    float wet = sstep(.34, .08, above), edge = above - .02 - .17 * vn(q * .75 + sky.time * .02) - .03 * sin(sky.time * .55 + 5. * vn(q * .22));
    c *= 1. - .48 * wet;
    // a wandering line of its own, not the straight edges of the ground: shallows on one side, a lace of foam along it
    float shallow = sstep(.01, -.05, edge), lace = sstep(.38, .70, vn(q * 3.4 + sky.time * .12) * .6 + .4 * vn(q * 8. - sky.time * .1));
    c = mix(c, c * .45 + u.water * .32 * u.waterTint, shallow * .75);
    c = mix(c, float3(.86, .90, .92), m.surf * sstep(.055, .0, abs(edge)) * (.18 + .62 * lace));
    float3 n = normalize(in.normal);
    float2 e = float2(.35, 0.);
    float near_ = exp(-length(w - frame.camera) * .012);
    float3 bumps = float3(vn(q * 1.3) - vn((q + e.xy) * 1.3), 0., vn(q * 1.3) - vn((q + e.yx) * 1.3));
    n = normalize(n + bumps * (.45 + .8 * bare) * near_);
    Finish f = {c, mix(1., .35, max(wet * .6, shallow)), 0., 0., .1, 1., 1., 0., float3(0.)};
    return float4(farShade(frame, u, f, w, n, shadowMap, environment), 1.);
}

// ---- the Nile, and any other water, mirrors the sky it lies under ----
struct WaterOut {
    float4 position [[position]];
    float3 world;
};
vertex WaterOut waterVertex(uint vid [[vertex_id]], constant FrameUniforms& frame [[buffer(2)]], constant FarUniforms& u [[buffer(4)]]) {
    float2 q = float2(vid & 1, vid >> 1);
    WaterOut o;
    o.world = float3(mix(u.sea.x, u.sea.y, q.x), u.waterLevel, mix(u.sea.z, u.sea.w, q.y));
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
    float calm = e * (9. + .22 * max(0., far_ - 105.));  // far out, single waves are too small to see
    float3 n = normalize(float3(h - waves(q + float2(e, 0.), t), calm, h - waves(q + float2(0., e), t))), r = reflect(V, n);
    r.y = abs(r.y) + .004;
    // By day the water takes its blue from high up in the sky, not from the white haze around the sun; at dusk it holds the glow low down.
    float day = sstep(.10, .34, sky.sunElevation) * (1. - sky.night);
    float ev = asin(min(1., r.y)), az = atan2(r.x, -r.z), sa = atan2(sky.sun.x, -sky.sun.z), da = max(min(abs(az - sa) * 1.7, 3.1), 1.1 * day);
    float3 s = atmosphere(air, haze, sky.exposure, max(ev * mix(1.0, 1.6, day) + .16 * day, .01), da, cos(da)) * sky.warmth + sky.zenith * .3 +
               sky.night * mix(float3(.05, .09, .18), float3(.012, .026, .07), sstep(0., .3, ev));
    float fresnel = .10 + mix(.90, .72, day) * pow(1. - saturate(dot(-V, n)), 4.);
    float3 c = mix(u.water * .55 * u.waterTint, s, fresnel);
    // the path of the sun, and of the moon
    float ds = length(float2((az - sa) * 1.4, ev - abs(asin(clamp(sky.sun.y, -1., 1.))) - .02));
    c += min(sky.disc, 6.) * mix(.34, .20, day) * exp(-ds * ds * 140.) * sstep(mix(.45, .74, day), mix(.85, .95, day), vn(q * float2(.9, 2.2) + t * .5));
    float ma = atan2(sky.moon.x, -sky.moon.z), dm = length(float2((az - ma) * 1.4, ev - asin(sky.moon.y)));
    c += sky.moonStrength * float3(.7, .9, 1.3) * exp(-dm * dm * 90.) * sstep(.35, .75, vn(q * float2(1., 2.4) + t * .5));
    return float4(throughFarAir(frame, u, c, in.world, .7), 1.);
}

// ---- things that stand on the land ----
struct FarOut {
    float4 position [[position]];
    float3 world;
    float3 normal;
    // measured inside the triangle: a surface seen almost edge on would otherwise make up colours far beyond its own
    float3 colour [[centroid_perspective]];
    float2 finish [[centroid_perspective]];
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
    return float4(float3(4.6, 1.75, .36) * in.strength * u.lamp, u.lamp);
}
