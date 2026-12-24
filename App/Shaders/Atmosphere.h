// The colour of the air in any direction, from the tables that Sky.metal fills.
#pragma once
#include "Common.h"

static inline float3 atmosphere(texture2d<float> air, texture2d<float> haze, float exposure, float e, float da, float mu) {
    float2 q = clamp(float2(sqrt(clamp(da / M_PI_F, 0., 1.)), sqrt(clamp((e + .02) / 1.2, 0., 1.))), .004, .996);
    const float g = .78;
    float pr = .0597 * (1. + mu * mu), pm = .1194 * (1. - g * g) * (1. + mu * mu) / ((2. + g * g) * pow(max(1e-4, 1. + g * g - 2. * g * mu), 1.5));
    return (air.sample(kLinear, q).rgb * pr + haze.sample(kLinear, q).rgb * pm) * exposure;
}
