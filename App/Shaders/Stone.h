// Limestone on any shape: one baked quarry face, projected from three sides.
#pragma once
#include "Lighting.h"

struct StoneOut {
    float4 position [[position]];
    float3 world;
    float3 local;       // in world units along the stone's own axes
    float3 localNormal;
    float3 paint;
    float3 half_ [[flat]];
    float3 axisX [[flat]];
    float3 axisY [[flat]];
    float3 axisZ [[flat]];
    float4 effect [[flat]];
    float4 tint [[flat]];
};
struct StoneFace {
    Finish finish;
    float3 normal;
};

static inline float2 mirrorSigns(float2 u) { return 1. - 2. * gmod(floor(u), 2.); }  // mirrored tiles turn their slopes around

static inline StoneFace stoneFace(StoneOut in, constant FrameUniforms& frame, constant StoneMaterial& m, texture2d<float> relief, texture2d<float> colourMap,
                                  texture2d<float> finishMap) {
    float vary = in.effect.z;
    float3 ln = normalize(in.localNormal), W = pow(abs(ln), float3(6.));
    W /= W.x + W.y + W.z;
    float3 q = in.local * m.scale * .25 + vary * float3(7.13, 3.71, 5.37);
    float2 a = q.zy, b = q.xz + float2(.37, .11), c = q.xy + float2(.19, .63);
    float3 al = colourMap.sample(kMirror, a).rgb * W.x + colourMap.sample(kMirror, b).rgb * W.y + colourMap.sample(kMirror, c).rgb * W.z;
    al = mix(float3(.80), al, m.tone);
    al *= al * 1.5;
    float4 na = relief.sample(kMirror, a), nb = relief.sample(kMirror, b), nc = relief.sample(kMirror, c);
    na.xy *= mirrorSigns(a);
    nb.xy *= mirrorSigns(b);
    nc.xy *= mirrorSigns(c);
    float3 n = normalize(ln + m.bump * (float3(0., na.y, na.x) * W.x + float3(nb.x, 0., nb.y) * W.y + float3(nc.xy, 0.) * W.z));
    float ao = mix(1., na.w * W.x + nb.w * W.y + nc.w * W.z, m.pits), rough = finishMap.sample(kMirror, b).r;
    float3 colour = in.tint.rgb * in.paint * al * (.93 + .14 * vary);
    if (m.worn) {  // edges catch the light where they are chipped
        float3 e3 = in.half_ - abs(in.local) + W * 9.;
        float edge = min3(e3.x, e3.y, e3.z), broken = (nc.z + na.z) * .4;
        colour *= 1. + .13 * exp(-pow((edge - .020 - broken * .12) / .016, 2.));
        ao *= mix(.42, 1., sstep(.0, .030, edge));
    }
    float3x3 axes = float3x3(in.axisX, in.axisY, in.axisZ);
    float up = sstep(.55, .95, (axes * ln).y);
    colour = mix(colour, frame.dustColour * (.75 + .5 * nb.z * 8.), up * m.dust * sstep(.35, .75, al.g + .3 * fract(vary * 7.)));

    StoneFace o;
    o.normal = normalize(axes * n);
    o.finish.albedo = colour;
    o.finish.roughness = clamp(rough * m.roughness, .05, 1.);
    o.finish.metallic = 0.;
    o.finish.coat = 0.;
    o.finish.coatRoughness = .1;
    o.finish.environment = m.environment;
    o.finish.occlusion = ao;
    o.finish.glass = 0.;
    o.finish.emission = float3(1., .7, .3) * in.effect.x;
    return o;
}
