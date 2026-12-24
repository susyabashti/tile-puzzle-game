// Shared by every shader: small maths, noise and the distance-field helpers the carving is built from.
#pragma once
#include <metal_stdlib>
using namespace metal;

constant float3 kGold = float3(1., .735, .33);
constexpr sampler kLinear(filter::linear, mip_filter::linear, address::clamp_to_edge);
constexpr sampler kRepeat(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(16));
constexpr sampler kMirror(filter::linear, mip_filter::linear, address::mirrored_repeat, max_anisotropy(16));
constexpr sampler kSharp(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(8));

// Works with the edges in either order, which the carving code relies on.
template <typename T, typename E>
static inline T sstep(E a, E b, T x) {
    T t = clamp((x - a) / (b - a), T(0.), T(1.));
    return t * t * (3. - 2. * t);
}
template <typename T>
static inline T gmod(T x, float y) {
    return x - y * floor(x / y);
}
static inline float sq(float x) {
    return x * x;
}

static inline float h11(float p) {
    p = fract(p * .1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}

static inline float h21(float2 p) {
    float3 q = fract(float3(p.xyx) * .1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

static inline float2 h22(float2 p) {
    float3 q = fract(float3(p.xyx) * float3(.1031, .1030, .0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.xx + q.yz) * q.zy);
}

static inline float vn(float2 p) {
    float2 i = floor(p), f = fract(p);
    f = f * f * f * (f * (f * 6. - 15.) + 10.);
    return mix(mix(h21(i), h21(i + float2(1, 0)), f.x), mix(h21(i + float2(0, 1)), h21(i + float2(1, 1)), f.x), f.y);
}

static inline float fbm(float2 p) {
    float s = 0., a = .5;
    for (int i = 0; i < 5; i++) {
        s += a * vn(p);
        p = float2x2(1.6, 1.2, -1.2, 1.6) * p + 17.3;
        a *= .5;
    }
    return s / .97;
}

static inline float3 voro(float2 x) {  // F1, distance to nearest edge, cell id
    float2 n = floor(x), f = fract(x), mg, mr;
    float md = 8., id = 0.;
    for (int j = -1; j <= 1; j++)
        for (int i = -1; i <= 1; i++) {
            float2 g = float2(i, j), o = h22(n + g), r = g + o - f;
            float d = dot(r, r);
            if (d < md) {
                md = d;
                mr = r;
                mg = g;
                id = h21(n + g + 7.);
            }
        }
    float me = 8.;
    for (int j = -2; j <= 2; j++)
        for (int i = -2; i <= 2; i++) {
            float2 g = mg + float2(i, j), o = h22(n + g), r = g + o - f;
            if (dot(mr - r, mr - r) > 1e-5) me = min(me, dot(.5 * (mr + r), normalize(r - mr)));
        }
    return float3(sqrt(md), me, id);
}

static inline float dents(float2 x) {  // soft overlapping hammer marks, 0..1
    float2 n = floor(x), f = fract(x);
    float s = 0.;
    for (int j = -1; j <= 1; j++)
        for (int i = -1; i <= 1; i++) {
            float2 g = float2(i, j);
            float2 r = g + h22(n + g) - f;
            s = max(s, 1. - dot(r, r) * 1.15);
        }
    return max(s, 0.);
}

static inline float sdRB(float2 p, float2 b, float r) {
    float2 q = abs(p) - b + r;
    return min(max(q.x, q.y), 0.) + length(max(q, 0.)) - r;
}

static inline float rnd(float e, float r) {
    float t = 1. - clamp(e / r, 0., 1.);
    return sqrt(max(0., 1. - t * t));
}

static inline float bead(float d, float w) {
    return sqrt(max(0., 1. - (d * d) / (w * w)));
}

static inline float cut(float d, float w) {
    return 1. - sstep(0., w, d);
}
