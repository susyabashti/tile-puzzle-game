// The finished wonders: every surface with its own colour, roughness and metal in its points, 16 bytes to each. See Tools/wonders/buildings.mjs.
#include "Lighting.h"

struct BuiltVertex {
    packed_ushort3 place;  // shares of the shape's box
    uchar kind;
    uchar glaze;
    packed_char3 normal;
    uchar roughness;
    packed_uchar3 colour;  // square roots, which keep the dark tones smooth
    uchar metal;
};
struct BuiltBox {
    packed_float3 low;
    packed_float3 size;
};
// What a surface is made of, beyond its colour. The same numbers stand in buildings.mjs.
constant int kBrick = 1, kGlow = 2, kWater = 3, kLeaf = 4, kMarble = 5, kRough = 6;

struct BuiltOut {
    float4 position [[position]];
    float3 world;
    float3 local;
    float3 normal;
    float3 colour [[centroid_perspective]];
    float3 finish [[centroid_perspective]];  // roughness, metal, glaze
    int kind [[flat]];
    float glow [[flat]];
    float2 cut [[flat]];  // where it ends for now, and how brightly that edge shines
};
struct RisingBuiltOut {
    float4 position [[position]];
    float clip [[clip_distance]];
    float3 world;
    float3 local;
    float3 normal;
    float3 colour [[centroid_perspective]];
    float3 finish [[centroid_perspective]];
    int kind [[flat]];
    float glow [[flat]];
    float2 cut [[flat]];
};

static inline float3 builtPlace(const device BuiltVertex& v, constant BuiltBox& box) { return float3(box.low) + float3(box.size) * (float3(ushort3(v.place)) / 65535.); }
static inline float3 builtNormal(const device BuiltVertex& v, float4x4 m) {
    float3 sx = m[0].xyz, sy = m[1].xyz, sz = m[2].xyz, n = float3(char3(v.normal)) / 127.;
    return sx * (n.x / dot(sx, sx)) + sy * (n.y / dot(sy, sy)) + sz * (n.z / dot(sz, sz));
}
// Effect: x glow, y 1 when only what lies above the cut is there, z how brightly the edge shines. The cut is the fourth value of the tint.
static inline float builtClip(float y, const device InstanceData& inst) { return (inst.tint.w - y) * (inst.effect.y > .5 ? -1. : 1.); }

static BuiltOut placeBuilt(const device BuiltVertex& v, const device InstanceData& inst, constant FrameUniforms& frame, constant BuiltBox& box) {
    BuiltOut o;
    o.local = builtPlace(v, box);
    float4 w = inst.model * float4(o.local, 1.);
    o.world = w.xyz;
    o.normal = builtNormal(v, inst.model);
    float3 c = float3(uchar3(v.colour)) / 255.;
    o.colour = c * c * inst.tint.rgb;
    o.finish = float3(v.roughness, v.metal, v.glaze) / 255.;
    o.kind = v.kind;
    o.glow = inst.effect.x;
    o.cut = float2(inst.tint.w, inst.effect.z);
    o.position = frame.viewProjection * w;
    return o;
}
vertex BuiltOut builtVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device BuiltVertex* v [[buffer(0)]], const device InstanceData* instances [[buffer(1)]],
                            constant FrameUniforms& frame [[buffer(2)]], constant BuiltBox& box [[buffer(5)]]) {
    return placeBuilt(v[vid], instances[iid], frame, box);
}
// Something that is still rising, or coming down.
vertex RisingBuiltOut risingBuiltVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device BuiltVertex* v [[buffer(0)]], const device InstanceData* instances [[buffer(1)]],
                                        constant FrameUniforms& frame [[buffer(2)]], constant BuiltBox& box [[buffer(5)]]) {
    BuiltOut b = placeBuilt(v[vid], instances[iid], frame, box);
    return {b.position, builtClip(b.local.y, instances[iid]), b.world, b.local, b.normal, b.colour, b.finish, b.kind, b.glow, b.cut};
}

static inline float4 builtShade(const device BuiltVertex& v, const device InstanceData& inst, constant FrameUniforms& frame, constant BuiltBox& box, uint which) {
    float4 s = frame.shadow[which] * (inst.model * float4(builtPlace(v, box), 1.));
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}
vertex float4 builtShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device BuiltVertex* v [[buffer(0)]], const device InstanceData* instances [[buffer(1)]],
                          constant FrameUniforms& frame [[buffer(2)]], constant uint& which [[buffer(4)]], constant BuiltBox& box [[buffer(5)]]) {
    return builtShade(v[vid], instances[iid], frame, box, which);
}
struct RisingBuiltShadowOut {
    float4 position [[position]];
    float clip [[clip_distance]];
};
vertex RisingBuiltShadowOut risingBuiltShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device BuiltVertex* v [[buffer(0)]], const device InstanceData* instances [[buffer(1)]],
                                              constant FrameUniforms& frame [[buffer(2)]], constant uint& which [[buffer(4)]], constant BuiltBox& box [[buffer(5)]]) {
    return {builtShade(v[vid], instances[iid], frame, box, which), builtClip(builtPlace(v[vid], box).y, instances[iid])};
}

fragment float4 builtFragment(BuiltOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]]) {
    float3 n = normalize(in.normal), view = normalize(frame.camera - in.world), p = in.local, c = in.colour;
    if (dot(n, view) < -.05) n = -n;  // leaves and cloth have two sides
    Finish f;
    f.roughness = in.finish.x;
    f.metallic = in.finish.y;
    f.emission = float3(0.);
    float2 side = abs(n.y) > .7 ? p.xz : abs(n.x) > .7 ? p.zy : p.xy;  // the face of it, as flat as a wall
    switch (in.kind) {
    case kBrick: {  // glazed: a tone of its own for each, and a fine joint
        float2 u = side / float2(.25, .083);
        u.x += .5 * gmod(floor(u.y), 2.);
        float2 q = fract(u), e = min(q, 1. - q), d = fwidth(side / float2(.25, .083)), s = smoothstep(float2(0.), d * .7 + float2(.02, .06), e);
        c *= mix(.62, 1.45, h21(floor(u) + 7.)) * mix(1., .55, (1. - s.x * s.y) * saturate(1.6 - max(d.x, d.y) * 1.5));
        break;
    }
    case kGlow:  // windows and lamps, brighter after dark
        f.emission = c * (.5 + 2.4 * frame.night);
        c *= .3;
        break;
    case kWater: {  // still in the pools, and running where it falls
        float flat = step(.6, n.y), t = frame.time;
        float2 q = p.xz * 3.;
        f.roughness = .08;
        n = normalize(n + flat * .10 * float3(vn(q + t * .5) - .5, 0., vn(q.yx - t * .4) - .5));
        c *= mix(.72 + .56 * vn(float2((p.x + p.z) * 26., p.y * 2.2 + t * 3.2)), 1., flat);
        break;
    }
    case kLeaf: c *= .80 + .4 * vn(p.xy * 9. + p.z * 7.); break;
    case kMarble: {  // clouded, with a vein here and there
        float v = vn(p.xy * 1.9 + p.z * 1.3) * .65 + vn(p.xy * 4.3 - p.z * 3.1) * .35;
        c *= .90 + .16 * v - .10 * exp(-abs(v - .5) * 34.);
        f.roughness = clamp(f.roughness + .16 * (vn(p.xz * 11. + p.y * 9.) - .4), .08, 1.);
        break;
    }
    case kRough: {
        float2 q = side * 9.;
        c *= .74 + .5 * (vn(q * .5) * .6 + vn(q * 1.7) * .4);
        n = normalize(n + .35 * float3(vn(q * 2.) - .5, vn(q * 2. + 9.) - .5, vn(q * 2. + 23.) - .5));
        break;
    }
    default: c *= mix(.95 + .10 * vn(p.xy * 19. + p.z * 13.), 1., in.finish.y);
    }
    f.albedo = c;
    f.coat = in.finish.z;
    f.coatRoughness = .1;
    f.environment = 1.;
    f.occlusion = 1.;
    f.glass = 0.;
    f.emission += c * in.glow + float3(1., .72, .34) * (in.cut.y * exp(-abs(p.y - in.cut.x) * 9.));
    LightContext l = {frame, environment, shadowMap};
    return float4(throughAir(frame, shade(l, f, in.world, n, view, in.position.xy), in.world), 1.);
}
