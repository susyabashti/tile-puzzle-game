// What the next level will bring, drawn in golden light where it is going to stand.
#include "Common.h"
#include "ShaderTypes.h"

struct GhostStone {
    packed_float3 position;
    packed_float3 normal;
};
struct GhostPainted {
    packed_float3 position;
    packed_float3 normal;
    packed_float3 colour;
    packed_float2 finish;
};
struct GhostOut {
    float4 position [[position, invariant]];  // drawn twice: once for its depth, once for its light
    float cut [[clip_distance]][2];
    float3 world;
    float3 normal;
};
struct GhostIn {
    float4 position [[position]];
    float3 world;
    float3 normal;
};

// The first two values of the tint are the heights between which it can be seen.
static GhostOut placeGhost(float3 p, float3 n, const device InstanceData& inst, constant FrameUniforms& frame) {
    float4x4 m = inst.model;
    float3 sx = m[0].xyz, sy = m[1].xyz, sz = m[2].xyz;
    float4 w = m * float4(p, 1.);
    GhostOut o;
    o.world = w.xyz;
    o.normal = sx * (n.x / dot(sx, sx)) + sy * (n.y / dot(sy, sy)) + sz * (n.z / dot(sz, sz));
    o.position = frame.viewProjection * w;
    o.cut[0] = p.y - inst.tint.x;
    o.cut[1] = inst.tint.y - p.y;
    return o;
}
vertex GhostOut ghostStoneVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device GhostStone* v [[buffer(0)]],
                                 const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    return placeGhost(float3(v[vid].position), float3(v[vid].normal), instances[iid], frame);
}
vertex GhostOut ghostPaintedVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device GhostPainted* v [[buffer(0)]],
                                   const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    return placeGhost(float3(v[vid].position), float3(v[vid].normal), instances[iid], frame);
}
fragment float4 ghostFragment(GhostIn in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]]) {
    float3 view = normalize(frame.camera - in.world), n = dot(in.normal, in.normal) > 1e-6 ? normalize(in.normal) : view;
    float rim = pow(saturate(1. - abs(dot(n, view))), 1.7), breath = .88 + .12 * sin(frame.time * 2.2), sweep = pow(.5 + .5 * sin(in.world.y * 1.6 - frame.time * 1.5), 6.);
    float lit = .72 + .28 * saturate(dot(n, frame.lightDirection));  // enough form to tell the parts apart
    float a = (.46 + .42 * rim + .14 * sweep) * breath;
    return float4(float3(1., .60, .17) * (.80 * lit + 1.1 * rim + .5 * sweep) * a, a);
}
