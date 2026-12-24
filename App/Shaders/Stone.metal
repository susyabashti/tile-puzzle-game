// Blocks of limestone and flying chips: solids without a carved face of their own.
#include "Lighting.h"

struct SolidVertex {
    packed_float3 position;
    packed_float3 normal;
};
struct StoneOut {
    float4 position [[position]];
    float3 world;
    float3 local;       // in world units along the block's own axes
    float3 localNormal;
    float3 half_ [[flat]];
    float3 axisX [[flat]];
    float3 axisY [[flat]];
    float3 axisZ [[flat]];
    float4 effect [[flat]];
    float4 tint [[flat]];
};

vertex StoneOut stoneVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device SolidVertex* v [[buffer(0)]],
                            const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    float4x4 m = instances[iid].model;
    float3 size = float3(length(m[0].xyz), length(m[1].xyz), length(m[2].xyz)) + 1e-6;
    float3 p = float3(v[vid].position);
    float4 w = m * float4(p, 1.);
    StoneOut o;
    o.position = frame.viewProjection * w;
    o.world = w.xyz;
    o.local = p * size;
    o.localNormal = float3(v[vid].normal);
    o.half_ = size * .5;
    o.axisX = m[0].xyz / size.x;
    o.axisY = m[1].xyz / size.y;
    o.axisZ = m[2].xyz / size.z;
    o.effect = instances[iid].effect;
    o.tint = instances[iid].tint;
    return o;
}
vertex float4 stoneShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device SolidVertex* v [[buffer(0)]],
                          const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]],
                          constant uint& which [[buffer(4)]]) {
    float4 s = frame.shadow[which] * (instances[iid].model * float4(float3(v[vid].position), 1.));
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}

static float2 flip(float2 u) { return 1. - 2. * gmod(floor(u), 2.); }  // mirrored tiles turn their slopes around

fragment float4 stoneFragment(StoneOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant StoneMaterial& m [[buffer(3)]],
                              texture2d<float> relief [[texture(0)]], texture2d<float> colourMap [[texture(1)]], texture2d<float> finishMap [[texture(2)]],
                              texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]]) {
    float vary = in.effect.z;
    float3 ln = normalize(in.localNormal), W = pow(abs(ln), float3(6.));
    W /= W.x + W.y + W.z;
    float3 q = in.local * m.scale * .25 + vary * float3(7.13, 3.71, 5.37);
    float2 a = q.zy, b = q.xz + float2(.37, .11), c = q.xy + float2(.19, .63);
    float3 al = colourMap.sample(kMirror, a).rgb * W.x + colourMap.sample(kMirror, b).rgb * W.y + colourMap.sample(kMirror, c).rgb * W.z;
    al = mix(float3(.80), al, m.tone);
    al *= al * 1.5;
    float4 na = relief.sample(kMirror, a), nb = relief.sample(kMirror, b), nc = relief.sample(kMirror, c);
    na.xy *= flip(a);
    nb.xy *= flip(b);
    nc.xy *= flip(c);
    float3 n = normalize(ln + m.bump * (float3(0., na.y, na.x) * W.x + float3(nb.x, 0., nb.y) * W.y + float3(nc.xy, 0.) * W.z));
    float ao = mix(1., na.w * W.x + nb.w * W.y + nc.w * W.z, m.pits), rough = finishMap.sample(kMirror, b).r;
    float3 colour = in.tint.rgb * al * (.93 + .14 * vary);
    if (m.worn) {  // edges catch the light where they are chipped
        float3 e3 = in.half_ - abs(in.local) + W * 9.;
        float edge = min3(e3.x, e3.y, e3.z), broken = (nc.z + na.z) * .4;
        colour *= 1. + .13 * exp(-pow((edge - .020 - broken * .12) / .016, 2.));
        ao *= mix(.42, 1., sstep(.0, .030, edge));
    }
    float3x3 axes = float3x3(in.axisX, in.axisY, in.axisZ);
    float3 normal = normalize(axes * n);
    float up = sstep(.55, .95, (axes * ln).y);
    colour = mix(colour, frame.dustColour * (.75 + .5 * nb.z * 8.), up * m.dust * sstep(.35, .75, al.g + .3 * fract(vary * 7.)));

    Finish f;
    f.albedo = colour;
    f.roughness = clamp(rough * m.roughness, .05, 1.);
    f.metallic = 0.;
    f.coat = 0.;
    f.coatRoughness = .1;
    f.environment = m.environment;
    f.occlusion = ao;
    f.glass = 0.;
    f.emission = float3(1., .7, .3) * in.effect.x;
    LightContext c_ = {frame, environment, shadowMap};
    float3 lit = shade(c_, f, in.world, normal, normalize(frame.camera - in.world), in.position.xy);
    return float4(throughAir(frame, lit, in.world), 1.) * in.effect.w;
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
