// Carving: height, then normals and occlusion, then colour and finish. Runs once per surface at launch.
#include "ShaderTypes.h"
#include "Surfaces.h"

static Carver makeCarver(constant BakeUniforms& u, texture2d<float> glyph, texture2d<float> ink) {
    Carver c;
    c.uG = glyph;
    c.uInk = ink;
    c.kind = u.kind;
    c.seed = u.seed;
    c.uDom = u.domain;
    c.uInkS = u.inkSize;
    c.glyphSize = u.glyphSize;
    return c;
}

kernel void bakeHeight(constant BakeUniforms& u [[buffer(0)]], texture2d<float> glyph [[texture(0)]], texture2d<float> ink [[texture(1)]],
                       texture2d<float, access::write> out [[texture(2)]], uint2 id [[thread_position_in_grid]]) {
    Carver c = makeCarver(u, glyph, ink);
    float2 p = ((float2(id) + .5) * u.pixel - .5) * u.domain;
    float e = u.domain * u.pixel * .8;
    float h = c.surf(p, false).h;
    float l = c.surf(p + float2(e, 0.), false).h, r = c.surf(p - float2(e, 0.), false).h;
    float t = c.surf(p + float2(0., e), false).h, b = c.surf(p - float2(0., e), false).h;
    float3 n = normalize(float3(r - l, b - t, 2. * e));
    out.write(float4(n.xy, h, 1.), id);
}

kernel void bakeOcclusion(constant BakeUniforms& u [[buffer(0)]], texture2d<float> in [[texture(0)]], texture2d<float, access::write> out [[texture(1)]],
                          uint2 id [[thread_position_in_grid]]) {
    float2 uv = (float2(id) + .5) * u.pixel;
    float4 t = in.sample(kLinear, uv);
    float j = h21(float2(id)), occluded = 0.;
    float reach = min(.16, u.domain * .12);
    const int directions = 20, steps = 9;
    for (int i = 0; i < directions; i++) {
        float a = (float(i) + j) * 6.28318 / float(directions);
        float2 d = float2(cos(a), sin(a));
        float horizon = 0.;
        for (int k = 1; k <= steps; k++) {
            float r = reach * pow((float(k) - .4 * j) / float(steps), 1.7);
            float dh = in.sample(kLinear, uv + d * r / u.domain).z - t.z;
            horizon = max(horizon, (dh / r) * (1. - .55 * float(k) / float(steps)));
        }
        occluded += horizon / sqrt(1. + horizon * horizon);
    }
    out.write(float4(t.xyz, clamp(1. - occluded / float(directions) * 1.15, 0., 1.)), id);
}

kernel void bakeColour(constant BakeUniforms& u [[buffer(0)]], texture2d<float> glyph [[texture(0)]], texture2d<float> ink [[texture(1)]],
                       texture2d<float, access::write> colour [[texture(2)]], texture2d<float, access::write> finish [[texture(3)]],
                       uint2 id [[thread_position_in_grid]]) {
    Carver c = makeCarver(u, glyph, ink);
    Surf s = c.surf(((float2(id) + .5) * u.pixel - .5) * u.domain, true);
    colour.write(float4(sqrt(clamp(s.alb, 0., 1.)), 1.), id);
    finish.write(float4(s.rough, s.metal, s.sss, 1.), id);
}

// Close-up grain laid over every surface. Stone: slope, tone, pits. Metal: scratches, polish, depth clouds.
static float ridge(float2 p) {
    float s = 0., a = .5;
    for (int i = 0; i < 4; i++) {
        s += a * (1. - abs(2. * vn(p) - 1.));
        p = float2x2(1.6, 1.2, -1.2, 1.6) * p + 9.1;
        a *= .5;
    }
    return s;
}
static float stoneGrain(float2 p) {
    float g = .55 * fbm(p * 34.) + .30 * vn(p * 150.) + .15 * vn(p * 290.);
    g -= .55 * sstep(.62, .80, fbm(p * 21. + 4.));
    return g - .30 * sstep(.70, .84, vn(p * 62. + 8.));
}
static float metalGrain(float2 p) {
    float s = 0.;
    for (int i = 0; i < 5; i++) {
        float a = float(i) * 1.17 + .3;
        float2 q = float2x2(cos(a), sin(a), -sin(a), cos(a)) * p;
        float k = vn(float2(q.x * 3. + float(i) * 7., q.y * 230.));
        s += sstep(.80, .97, k) * sstep(.45, .7, vn(q * 5. + float(i) * 3.));
    }
    return -.30 * s + .55 * fbm(p * 46.) + .16 * vn(p * 210.);
}

kernel void bakeDetail(constant BakeUniforms& u [[buffer(0)]], texture2d<float, access::write> stone [[texture(0)]],
                       texture2d<float, access::write> metal [[texture(1)]], uint2 id [[thread_position_in_grid]]) {
    float2 p = (float2(id) + .5) * u.pixel * u.domain, ex = float2(u.domain * u.pixel, 0.), ey = ex.yx;
    float2 s = float2(stoneGrain(p - ex) - stoneGrain(p + ex), stoneGrain(p - ey) - stoneGrain(p + ey)) / (2. * ex.x) * .0060;
    float2 t = float2(metalGrain(p - ex) - metalGrain(p + ex), metalGrain(p - ey) - metalGrain(p + ey)) / (2. * ex.x) * .0022;
    float g = stoneGrain(p);
    stone.write(float4(clamp(s, -.98, .98) * .5 + .5, clamp(.5 + (g - .35) * .9, 0., 1.), 1. - .8 * sstep(.62, .80, fbm(p * 21. + 4.))), id);
    metal.write(float4(clamp(t, -.98, .98) * .5 + .5, clamp(fbm(p * 9. + 3.) * .6 + .4 * fbm(p * 52.), 0., 1.),
                       clamp(pow(ridge(p * 2.3 + fbm(p * 3.) * 1.2), 2.2) * 1.15, 0., 1.)), id);
}

// Reflections: each hour's room of light, blurred for every roughness.
kernel void prefilterEnvironment(texture2d<float> source [[texture(0)]], texturecube_array<float, access::write> out [[texture(1)]],
                                 constant uint4& info [[buffer(0)]],  // face size, hour, mip, mip count
                                 uint3 id [[thread_position_in_grid]]) {
    float2 uv = (float2(id.xy) + .5) / float(info.x) * 2. - 1.;
    float3 n;
    switch (id.z) {
        case 0: n = float3(1., -uv.y, -uv.x); break;
        case 1: n = float3(-1., -uv.y, uv.x); break;
        case 2: n = float3(uv.x, 1., uv.y); break;
        case 3: n = float3(uv.x, -1., -uv.y); break;
        case 4: n = float3(uv.x, -uv.y, 1.); break;
        default: n = float3(-uv.x, -uv.y, -1.);
    }
    n = normalize(n);
    float rough = float(info.z) / float(info.w - 1), a = max(rough * rough, .0004);
    float3 t = normalize(cross(n, abs(n.y) < .99 ? float3(0., 1., 0.) : float3(1., 0., 0.))), b = cross(n, t);
    const int samples = rough == 0. ? 1 : 512;
    float3 sum = float3(0.);
    float weight = 0.;
    for (int i = 0; i < samples; i++) {
        float phi = float(i) * 2.399963, q = (float(i) + .5) / float(samples);
        float ct = samples == 1 ? 1. : sqrt((1. - q) / (1. + (a * a - 1.) * q)), st = sqrt(max(0., 1. - ct * ct));
        float3 h = t * cos(phi) * st + b * sin(phi) * st + n * ct, l = reflect(-n, h);
        float nl = dot(n, l);
        if (nl <= 0.) continue;
        float2 e = float2(atan2(l.z, l.x) / 6.283185 + .5, asin(clamp(l.y, -1., 1.)) / 3.141593 + .5);
        float lod = rough == 0. ? 0. : clamp(.5 * log2(float(source.get_width() * source.get_height()) / float(samples)) - 1., 0., 5.) * min(1., rough * 3.);
        sum += source.sample(sampler(filter::linear, mip_filter::linear, s_address::repeat, t_address::clamp_to_edge), e, level(lod)).rgb * nl;
        weight += nl;
    }
    out.write(float4(sum / max(weight, 1e-4), 1.), id.xy, id.z, info.y);
}

/// Two hours of reflections, mixed into one cube for the present moment.
kernel void mixHours(texturecube_array<float> hours [[texture(0)]], texturecube<float, access::write> out [[texture(1)]], constant float4& u [[buffer(0)]],
                     uint3 id [[thread_position_in_grid]]) {  // from, to, share, mip
    uint mip = uint(u.w);
    out.write(mix(hours.read(id.xy, id.z, uint(u.x), mip), hours.read(id.xy, id.z, uint(u.y), mip), u.z), id.xy, id.z);
}

/// Clouds of noise for the ground, 32 cells across: far cheaper to look up than to work out for every pixel.
kernel void bakeDrift(texture2d<float, access::write> out [[texture(0)]], uint2 id [[thread_position_in_grid]]) {
    out.write(float4(fbm((float2(id) + .5) / float(out.get_width()) * 32.)), id);
}
