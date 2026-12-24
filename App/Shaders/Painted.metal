// Things that people made, and anything else with its colour in the mesh: timber, rope, tools, bronze, palms, boats.
#include "Lighting.h"

struct PaintedVertex {
    packed_float3 position;
    packed_float3 normal;
    packed_float3 colour;
    packed_float2 finish;  // roughness, metal
};
struct PaintedOut {
    float4 position [[position]];
    float3 world;
    float3 local;
    float3 normal;
    float3 colour [[centroid_perspective]];
    float2 finish [[centroid_perspective]];
    float glow [[flat]];
};

// Effect: x glow, y how far the wind bends it.
static PaintedOut placePainted(const device PaintedVertex& v, const device InstanceData& inst, constant FrameUniforms& frame) {
    float4x4 m = inst.model;
    PaintedOut o;
    o.local = float3(v.position);
    float4 w = m * float4(o.local, 1.);
    if (inst.effect.y > 0.) {
        float t = frame.time * 1.1 + w.x * .35 + w.z * .2, reach = length(w.xz - m[3].xz);
        w.xyz += inst.effect.y * float3(sin(t), .35 * sin(t * 2.3 + reach * 1.7) * reach, .6 * cos(t * .8)) * sq(o.local.y) * .01;
    }
    float3 sx = m[0].xyz, sy = m[1].xyz, sz = m[2].xyz, n = float3(v.normal);
    o.world = w.xyz;
    o.normal = sx * (n.x / dot(sx, sx)) + sy * (n.y / dot(sy, sy)) + sz * (n.z / dot(sz, sz));
    o.colour = float3(v.colour) * inst.tint.rgb;
    o.finish = float2(v.finish);
    o.glow = inst.effect.x;
    o.position = frame.viewProjection * w;
    return o;
}
vertex PaintedOut paintedVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device PaintedVertex* v [[buffer(0)]],
                                const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    return placePainted(v[vid], instances[iid], frame);
}
// A statue that is still rising ends at the height in the fourth value of its tint.
struct RisingPaintedOut {
    float4 position [[position]];
    float cut [[clip_distance]];
    float3 world;
    float3 local;
    float3 normal;
    float3 colour [[centroid_perspective]];
    float2 finish [[centroid_perspective]];
    float glow [[flat]];
};
vertex RisingPaintedOut risingPaintedVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device PaintedVertex* v [[buffer(0)]],
                                            const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    PaintedOut p = placePainted(v[vid], instances[iid], frame);
    return {p.position, instances[iid].tint.w - p.local.y, p.world, p.local, p.normal, p.colour, p.finish, p.glow};
}
struct RisingPaintedShadowOut {
    float4 position [[position]];
    float cut [[clip_distance]];
};
vertex RisingPaintedShadowOut risingPaintedShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device PaintedVertex* v [[buffer(0)]],
                                                  const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]],
                                                  constant uint& which [[buffer(4)]]) {
    float4 s = frame.shadow[which] * (instances[iid].model * float4(float3(v[vid].position), 1.));
    return {float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.), instances[iid].tint.w - v[vid].position.y};
}
vertex float4 paintedShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device PaintedVertex* v [[buffer(0)]],
                            const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]],
                            constant uint& which [[buffer(4)]]) {
    float4 s = frame.shadow[which] * (instances[iid].model * float4(float3(v[vid].position), 1.));
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}

fragment float4 paintedFragment(PaintedOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]],
                                texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]]) {
    float3 n = normalize(in.normal), view = normalize(frame.camera - in.world);
    if (dot(n, view) < -.05) n = -n;  // cloth has two sides
    float2 q = in.local.xy * 9. + in.local.z * float2(5., -7.);
    float dents = saturate(1.6 - 2. * length(fwidth(q))) * step(.5, in.finish.y);
    if (dents > 0.) {  // metal was beaten by hand: shallow dents catch the light one by one
        float a = vn(q), b = vn(q + float2(.35, 0.)), d = vn(q + float2(0., .35));
        n = normalize(n + float3(b - a, d - a, a - b) * (.22 * dents));
    }
    Finish f;
    f.albedo = in.colour * mix(.82 + .36 * vn(in.local.xy * 23. + in.local.z * 17.), 1., in.finish.y);
    f.roughness = in.finish.x;
    f.metallic = in.finish.y;
    f.coat = 0.;
    f.coatRoughness = .1;
    f.environment = 1.;
    f.occlusion = 1.;
    f.glass = 0.;
    f.emission = in.colour * in.glow;
    LightContext c = {frame, environment, shadowMap};
    return float4(throughAir(frame, shade(c, f, in.world, n, view, in.position.xy), in.world), 1.);
}
