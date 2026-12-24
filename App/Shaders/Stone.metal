// Blocks of limestone and flying chips: solids without a carved face of their own.
#include "Stone.h"

struct SolidVertex {
    packed_float3 position;
    packed_float3 normal;
};
struct PaintedStoneVertex {
    packed_float3 position;
    packed_float3 normal;
    packed_float3 colour;
    packed_float2 finish;
};

static StoneOut placeStone(float3 p, float3 n, float3 paint, const device InstanceData& inst, constant FrameUniforms& frame) {
    float4x4 m = inst.model;
    float3 size = float3(length(m[0].xyz), length(m[1].xyz), length(m[2].xyz)) + 1e-6;
    float4 w = m * float4(p, 1.);
    StoneOut o;
    o.position = frame.viewProjection * w;
    o.world = w.xyz;
    o.local = p * size;
    o.localNormal = n;
    o.paint = paint;
    o.half_ = size * .5;
    o.axisX = m[0].xyz / size.x;
    o.axisY = m[1].xyz / size.y;
    o.axisZ = m[2].xyz / size.z;
    o.effect = inst.effect;
    o.tint = inst.tint;
    return o;
}
vertex StoneOut stoneVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device SolidVertex* v [[buffer(0)]],
                            const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    return placeStone(float3(v[vid].position), float3(v[vid].normal), float3(1.), instances[iid], frame);
}
// Stone with paint on it, such as the columns of the temple.
vertex StoneOut paintedStoneVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device PaintedStoneVertex* v [[buffer(0)]],
                                   const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    return placeStone(float3(v[vid].position), float3(v[vid].normal), float3(v[vid].colour), instances[iid], frame);
}
// A statue that is still rising ends at the height in the fourth value of its tint.
struct RisingStoneOut {
    float4 position [[position]];
    float cut [[clip_distance]];
    float3 world;
    float3 local;
    float3 localNormal;
    float3 paint;
    float3 half_ [[flat]];
    float3 axisX [[flat]];
    float3 axisY [[flat]];
    float3 axisZ [[flat]];
    float4 effect [[flat]];
    float4 tint [[flat]];
};
vertex RisingStoneOut risingStoneVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device SolidVertex* v [[buffer(0)]],
                                        const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    StoneOut s = placeStone(float3(v[vid].position), float3(v[vid].normal), float3(1.), instances[iid], frame);
    return {s.position, instances[iid].tint.w - v[vid].position.y, s.world, s.local, s.localNormal, s.paint, s.half_, s.axisX, s.axisY, s.axisZ, s.effect, s.tint};
}
struct RisingShadowOut {
    float4 position [[position]];
    float cut [[clip_distance]];
};
vertex RisingShadowOut risingStoneShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device SolidVertex* v [[buffer(0)]],
                                         const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]],
                                         constant uint& which [[buffer(4)]]) {
    float4 s = frame.shadow[which] * (instances[iid].model * float4(float3(v[vid].position), 1.));
    return {float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.), instances[iid].tint.w - v[vid].position.y};
}
vertex float4 stoneShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device SolidVertex* v [[buffer(0)]],
                          const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]],
                          constant uint& which [[buffer(4)]]) {
    float4 s = frame.shadow[which] * (instances[iid].model * float4(float3(v[vid].position), 1.));
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}

fragment float4 stoneFragment(StoneOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant StoneMaterial& m [[buffer(3)]],
                              texture2d<float> relief [[texture(0)]], texture2d<float> colourMap [[texture(1)]], texture2d<float> finishMap [[texture(2)]],
                              texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]]) {
    StoneFace face = stoneFace(in, frame, m, relief, colourMap, finishMap);
    LightContext c = {frame, environment, shadowMap};
    float3 lit = shade(c, face.finish, in.world, face.normal, normalize(frame.camera - in.world), in.position.xy);
    return float4(throughAir(frame, lit, in.world), 1.) * in.effect.w;
}

// The smooth white casing that slides down over the steps when all is built. `cut` is how low it has come.
fragment float4 casingFragment(StoneOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant StoneMaterial& m [[buffer(3)]],
                               texture2d<float> relief [[texture(0)]], texture2d<float> colourMap [[texture(1)]], texture2d<float> finishMap [[texture(2)]],
                               texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]]) {
    float y = in.local.y;
    if (y < m.cut || y > 6.02) discard_fragment();
    StoneFace face = stoneFace(in, frame, m, relief, colourMap, finishMap);
    float row = floor(y / .5), up = fract(y / .5), odd = gmod(row, 2.) * .5;
    float along = (abs(in.localNormal.x) > abs(in.localNormal.z) ? in.local.z : in.local.x) / 1.1, u = along + odd, across = fract(u);
    float a = max(.013, 1.1 * fwidth(y / .5)), b = max(.008, 1.1 * fwidth(along));
    float joint = max(1. - sstep(0., a, min(up, 1. - up)), (1. - sstep(0., b, min(across, 1. - across))) * min(1., .012 / b + .35));
    face.finish.albedo *= (.70 + .34 * h21(float2(row, floor(u)))) * (1. - .55 * joint);  // no two blocks have quite the same white
    face.finish.emission += float3(1., .72, .34) * 2.2 * exp(-(y - m.cut) * 9.) * step(.02, m.cut);
    LightContext c = {frame, environment, shadowMap};
    float3 lit = shade(c, face.finish, in.world, face.normal, normalize(frame.camera - in.world), in.position.xy);
    return float4(throughAir(frame, lit, in.world), 1.);
}

// Small broken pieces of gold, gem or stone. Effect: x glow, y metal, z roughness, w opacity.
fragment float4 chipFragment(StoneOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]],
                             texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]]) {
    float3 normal = normalize(float3x3(in.axisX, in.axisY, in.axisZ) * in.localNormal), view = normalize(frame.camera - in.world);
    bool gem = in.effect.y < .5 && in.effect.z < .5;
    Finish f;
    f.albedo = in.tint.rgb;
    f.roughness = in.effect.z;
    f.metallic = in.effect.y;
    f.coat = gem ? 1. : 0.;
    f.coatRoughness = .05;
    f.environment = 1.1;
    f.occlusion = 1.;
    f.glass = gem ? 1. : 0.;
    float through = pow(saturate(1. - abs(dot(normal, view))), 2.);
    f.emission = in.tint.rgb * (in.effect.x + (gem ? .25 + .5 * through : 0.));
    LightContext c = {frame, environment, shadowMap};
    return float4(shade(c, f, in.world, normal, view, in.position.xy), 1.) * in.effect.w;
}
