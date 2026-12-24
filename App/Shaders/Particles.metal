// Dust, sparks, glows, flames, beams and glints. Kind: 0 glow, 1 dust, 2 spark, 3 flame, 4 beam, 5 ring, 6 glint.
#include "Common.h"
#include "ShaderTypes.h"

struct ParticleOut {
    float4 position [[position]];
    float2 uv;
    float4 colour [[flat]];
    float2 kind [[flat]];
    float viewDepth;
};

vertex ParticleOut particleVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device ParticleData* list [[buffer(0)]],
                                  constant FrameUniforms& frame [[buffer(2)]]) {
    ParticleData p = list[iid];
    float2 q = float2(vid & 1, vid >> 1) - .5;
    ParticleOut o;
    o.uv = q * 2.;
    o.colour = p.colour;
    o.kind = p.shape.xw;
    float4 c = frame.view * float4(p.positionSize.xyz, 1.);
    q *= p.positionSize.w * float2(1., p.shape.z);
    float s = sin(p.shape.y), k = cos(p.shape.y);
    c.xy += float2(k * q.x - s * q.y, s * q.x + k * q.y);
    o.viewDepth = -c.z;
    o.position = frame.projection * c;
    return o;
}

fragment float4 particleFragment(ParticleOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]]) {
    float r = length(in.uv), k = in.kind.x, seed = in.kind.y, a = 0., additive = 1.;
    float3 c = in.colour.rgb;
    if (k < .5) {
        a = pow(max(0., 1. - r), 2.4);
    } else if (k < 1.5) {
        float n = fbm(in.uv * 1.6 + seed * 31.);
        a = sstep(1., .15, r + .55 * (n - .5)) * .8;
        c *= .75 + .5 * sstep(-.8, .8, in.uv.y) * n * 1.6;
        additive = 0.;
    } else if (k < 2.5) {
        a = pow(max(0., 1. - abs(in.uv.x)), 1.5) * pow(max(0., 1. - abs(in.uv.y)), 3.);
        c = mix(c, float3(1.), a * .5);
    } else if (k < 3.5) {
        float2 p = in.uv;
        float y = p.y * .5 + .5, n = fbm(float2(p.x * 1.7, p.y * 1.3 - frame.time * 2.1) + seed * 9.);
        p.x += (n - .5) * 1.1 * y;
        float w = .62 * sqrt(max(0., y * 1.6)) * (1. - y);
        a = sstep(w, w * .12, abs(p.x)) * sstep(1., .55, y + n * .35) * sstep(0., .08, y) * sstep(1., .62, abs(in.uv.x));
        c = mix(float3(1., .16, .02), mix(float3(1., .55, .1), float3(1., .93, .62), sstep(.45, 1., a)), sstep(.05, .6, a)) * in.colour.r;
        additive = mix(.2, 1., frame.night);  // by day a flame hides what is behind it, or it would drown in the light
    } else if (k < 4.5) {
        float e = abs(in.uv.y), n = vn(float2(in.uv.x * 6. - frame.time * 22., seed * 50.));
        a = (pow(max(0., 1. - e), 6.) * 1.4 + pow(max(0., 1. - e), 1.8) * .35 * (.5 + n)) * sstep(1., .7, abs(in.uv.x));
        c = mix(c, float3(1.), pow(max(0., 1. - e), 9.) * .8);
    } else if (k < 5.5) {
        a = sstep(.16, 0., abs(r - .8)) * .9;
    } else {  // the four points of light on polished gold
        float2 q = abs(in.uv);
        a = pow(max(0., 1. - q.x), 3.) * exp(-q.y * 26.) + pow(max(0., 1. - q.y), 3.) * exp(-q.x * 26.) + .55 * exp(-r * r * 60.);
        c = mix(c, float3(max3(c.r, c.g, c.b)), saturate(a - .5));
    }
    a *= in.colour.a;
    if (a < .002) discard_fragment();
    return float4(c * a, a * (1. - additive));
}
