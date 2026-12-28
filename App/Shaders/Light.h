// The light way of drawing, for phones: fewer looks where a small, dense screen does not show them. `Quality.isLight` decides.
#pragma once
#include "Common.h"

constant bool kLight [[function_constant(1)]];
// What is spared on top of that, one bit for each `Quality.Spare`.
constant uint kSpare [[function_constant(2)]];
constant bool kPlainLight = kLight && (kSpare & 1u) != 0u, kFewLooks = kLight && (kSpare & 2u) != 0u;
constant bool kPlainShadow = kLight && (kSpare & 4u) != 0u, kPlainEnd = kLight && (kSpare & 8u) != 0u;

// Close to square on the screen, a surface needs no more than these. Only the ground is seen at a slant.
constexpr sampler kMirrorLight(filter::linear, mip_filter::linear, address::mirrored_repeat, max_anisotropy(2));
constexpr sampler kRepeatLight(filter::linear, mip_filter::linear, address::repeat, max_anisotropy(3));

constexpr sampler kMirrorPlain(filter::linear, mip_filter::linear, address::mirrored_repeat);

static inline float4 lookSharp(texture2d<float> t, float2 uv) { return kLight ? t.sample(kLinear, uv) : t.sample(kSharp, uv); }
static inline float4 lookRepeat(texture2d<float> t, float2 uv) { return kLight ? t.sample(kRepeatLight, uv) : t.sample(kRepeat, uv); }
static inline float4 lookMirror(texture2d<float> t, float2 uv) { return kLight ? t.sample(kMirrorLight, uv) : t.sample(kMirror, uv); }

/// `fbm`, on a phone without its two finest layers.
static inline float soft(float2 p) {
    if (!kLight) return fbm(p);
    const float2x2 turn = float2x2(1.6, 1.2, -1.2, 1.6);
    float2 q = turn * p + 17.3;
    return (.5 * vn(p) + .25 * vn(q) + .125 * vn(turn * q + 17.3) + .046875) / .97;
}
