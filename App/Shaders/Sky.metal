// The sky: sunlight scattered through a real atmosphere, clouds with volume, a sun that sets, a moon that rises, stars.
#include "Atmosphere.h"
#include "ShaderTypes.h"

constexpr sampler kVolume(filter::linear, address::repeat);

// ---- single scattering through air, haze and ozone, tabulated by view height and angle from the sun ----
constant float kGroundRadius = 6360., kAirRadius = 6440.;
constant float3 kRayleigh = float3(5.8e-3, 13.5e-3, 33.1e-3), kOzone = float3(.65e-3, 1.881e-3, .085e-3);
constant float kMie = 5.2e-3;

static float leaves(float3 o, float3 d, float r) {
    float b = dot(o, d), c = dot(o, o) - r * r, h = b * b - c;
    return h < 0. ? -1. : -b + sqrt(h);
}
static float3 density(float h) { return float3(exp(-h / 8.), exp(-h / 1.2), max(0., 1. - abs(h - 25.) / 15.)); }
static float3 through(float3 d) { return exp(-(kRayleigh * d.x + float3(kMie * 1.11) * d.y + kOzone * d.z)); }
/// How far below the edge of the world the sun stands for a point, in kilometres. Less than nothing where it is up.
static float under(float3 p, float3 l) {
    float b = dot(p, l), r2 = dot(p, p);
    return kGroundRadius - sqrt(b < 0. ? max(0., r2 - b * b) : r2);
}
static float3 towardsSun(float3 p, float3 l) {
    float t = leaves(p, l, kAirRadius) / 12.;
    float3 s = float3(0.);
    for (int i = 0; i < 12; i++) s += density(length(p + l * t * (float(i) + .5)) - kGroundRadius) * t;
    return s;
}
static float3 aroundTheEdge(float3 p, float k) {
    return float3(9.) * min(k * k, 900.) * .12 + density(length(p) - kGroundRadius) * (60. + 160. * sstep(0., 9., k));
}
kernel void scatterSky(texture2d<float, access::write> air [[texture(0)]], texture2d<float, access::write> haze [[texture(1)]],
                       constant SkyUniforms& u [[buffer(0)]], uint2 id [[thread_position_in_grid]]) {
    float2 uv = (float2(id) + .5) / float2(air.get_width(), air.get_height());
    float da = uv.x * uv.x * M_PI_F, e = -.02 + uv.y * uv.y * 1.2;
    float3 d = float3(sin(da) * cos(e), sin(e), cos(da) * cos(e)), l = float3(0., sin(u.sunElevation), cos(u.sunElevation)),
           o = float3(0., kGroundRadius + .25, 0.);
    float t = leaves(o, d, kAirRadius), b = dot(o, d), c = dot(o, o) - kGroundRadius * kGroundRadius, h = b * b - c;
    if (b < 0. && h > 0.) t = min(t, -b - sqrt(h));
    float3 R = float3(0.), M = float3(0.), D = float3(0.);
    float p0 = 0., k0 = under(o, l);
    const int steps = kLight ? 64 : 128;
    for (int i = 0; i < steps; i++) {
        float k = (float(i) + 1.) / float(steps), p1 = t * k * k, dt = p1 - p0, m = (p0 + p1) * .5;
        p0 = p1;
        float3 p = o + d * m, n = density(length(p) - kGroundRadius) * dt;
        // The edge of the world crosses the view as the sun goes down. A step that it cuts counts by the share on each side of it:
        // when all of it went over at once, the sky flickered.
        float k1 = under(o + d * p1, l), high = max(k0, k1), low = min(k0, k1), past = saturate(high / max(high - low, 1e-3));
        k0 = k1;
        float3 lit = float3(0.);
        if (past < 1.) lit += (1. - past) * through(towardsSun(p, l));
        if (past > 0.) lit += past * through(aroundTheEdge(p, max(0., (high + max(low, 0.)) * .5)));
        D += n * .5;
        float3 T = through(D) * lit, A = through(D) * max(0., l.y + .12) * .035;
        D += n * .5;
        R += (T + A) * n.x;
        M += (T + A) * n.y;
    }
    air.write(float4(R * kRayleigh, 1.), id);
    haze.write(float4(M * kMie, 1.), id);
}

// ---- clouds: marched through a slab of drifting vapour, each step shaded by the vapour towards the light ----
// What is kept is how much of the sun, of the glow from below and of the sky reaches the eye, and how much passes through. The colours come
// with `domeFragment`, so all of the clouds have those of the same moment, whenever each part of them was marched.
static float vapour(texture3d<float> noise, float3 p, float time, float cover, bool fine) {
    float h = (p.y - 1.0) / 3.4;
    if (h < 0. || h > 1.) return 0.;
    float3 q = p * float3(.150, .17, .150) + float3(time * .0011, .1, time * .0004);
    float b = noise.sample(kVolume, q).r * .70 + noise.sample(kVolume, q * 2.6 + .3).r * .30;
    float big = vn(p.xz * .17 + float2(time * .0016, 3.) + 61.7) * .8 + .2 * vn(p.xz * .5 + 9.);
    float profile = sstep(0., .055, h) * sstep(.20 + .66 * big * big, .04, h), c = cover * (.06 + .92 * sstep(.36, .78, big));
    float d = sstep(0., .55, clamp((b * profile - (1. - c)) / max(c, .05), 0., 1.));
    if (fine && d > 0.) {
        float w = noise.sample(kVolume, q * 3.3 + float3(0., time * .003, 0.)).g * .55 + noise.sample(kVolume, q * 8.1 + .4).g * .45;
        d = clamp((d - (1. - w) * .74 * (1. - d * .42)) / (1. - .60 * (1. - w)), 0., 1.);
    }
    return d;
}
kernel void marchClouds(texture3d<float> noise [[texture(0)]], texture2d<float, access::write> out [[texture(1)]], constant SkyUniforms& u [[buffer(0)]],
                        uint2 gid [[thread_position_in_grid]]) {
    uint2 id = uint2(gid.x, gid.y + u.firstRow);
    if (id.y >= out.get_height()) return;
    float2 uv = (float2(id) + .5) / float2(out.get_width(), out.get_height());
    float az = (uv.x - .5) * 2. * u.halfWidth, ev = mix(u.bottom, u.top, uv.y), e = max(ev * 1.42, 0.);
    float A = az * 1.35 * u.squeeze;
    float3 d = float3(sin(A) * cos(e), sin(e) + .012, -cos(A) * cos(e));
    float3 lv = u.night > .5 ? u.moon : u.sun;
    float la = atan2(lv.x, -lv.z) * 1.35 * u.squeeze, le = u.night > .5 ? .55 : max(u.sunElevation, .02);
    float3 l = normalize(float3(sin(la) * cos(le), sin(le), -cos(la) * cos(le)));
    float t0 = max(1.0 / d.y, 8.), t1 = min(4.4 / d.y, t0 + 15.);
    if (t1 <= t0) {
        out.write(float4(0., 0., 0., 1.), id);
        return;
    }
    const int steps = kLight ? 48 : 72;
    float dt = (t1 - t0) / float(steps), T = 1.;
    uint2 b = id & 3;
    uint x = b.x ^ b.y;
    float j = (float((b.y & 1) | ((x & 1) << 1) | (((b.y >> 1) & 1) << 2) | (((x >> 1) & 1) << 3)) + .5) / 16.;
    float mu = dot(normalize(d), l), phase = mix(.55, 1., .5 + .5 * mu) + 1.9 * pow(max(0., mu), 14.) + 5. * pow(max(0., mu), 90.);
    float3 C = float3(0.);
    for (int i = 0; i < steps; i++) {
        float t = t0 + (float(i) + j) * dt;
        float3 p = d * t;
        float r = vapour(noise, p, u.time, u.cover, true);
        if (r <= .004) continue;
        float o = 0., s = .11;
        float3 q = p;
        for (int k = 0; k < 5; k++) {
            q += l * s;
            o += vapour(noise, q, u.time, u.cover, k < 2) * s;
            s *= 1.7;
        }
        float h = clamp((p.y - 1.0) / 2.2, 0., 1.), beer = exp(-o * 6.5) + .22 * exp(-o * 1.5), powder = 1. - exp(-r * 9.);
        float3 light = float3(beer * mix(.55, 1., powder) * phase, (1. - h) * (.26 + .58 * h), h * (.26 + .58 * h));
        float a = 1. - exp(-r * dt * 7.), far_ = exp(-t * .022);
        C += T * a * light * far_;
        T *= 1. - a * far_;
        if (T < .02) break;
    }
    float f = sstep(0., .055, ev);
    out.write(float4(C * f, 1. - (1. - T) * f), id);
}
// Each 4x4 patch of the march holds 16 different depths; averaging it is the same as marching 16 times finer.
kernel void smoothClouds(texture2d<float> in [[texture(0)]], texture2d<float, access::write> out [[texture(1)]], constant SkyUniforms& u [[buffer(0)]],
                         uint2 gid [[thread_position_in_grid]]) {
    uint2 id = uint2(gid.x, gid.y + u.firstRow);
    if (id.y >= out.get_height()) return;
    int2 last = int2(in.get_width(), in.get_height()) - 1;
    float4 s = float4(0.);
    for (int y = -1; y < 3; y++)
        for (int x = -1; x < 3; x++) s += in.read(uint2(clamp(int2(id) + int2(x, y), int2(0), last)));
    out.write(s / 16., id);
}

// ---- the dome behind everything ----
struct DomeOut {
    float4 position [[position]];
    float3 direction;
};
vertex DomeOut domeVertex(uint vid [[vertex_id]], constant FrameUniforms& frame [[buffer(2)]]) {
    float2 q = float2((vid << 1) & 2, vid & 2) * 2. - 1.;
    float4 far_ = frame.inverseViewProjection * float4(q, 1., 1.);
    DomeOut o;
    o.position = float4(q, 1., 1.);
    o.direction = far_.xyz / far_.w - frame.camera;
    return o;
}

static float star(float2 q, float share, float size, thread float& which) {
    float2 i = floor(q), f = fract(q) - .5;
    which = h21(i + 3.);
    return sstep(size * (.5 + fract(which * 91.)), 0., length(f - (h22(i) - .5) * .7)) * step(share, which);
}

static float3 nightSky(float az, float ev, float night, float time) {
    float nt = night * sstep(.25, .95, night), up = sstep(.012, .10, ev);
    float band = az * .62 - ev * 1.9 + .16 + .05 * sin(az * 5.), milky = exp(-band * band * 26.);
    float2 q = float2(az, ev), m = float2(az * 3.1 + ev * 5.3, ev * 8.7 - az * 2.4);
    float f = soft(m * 1.6), g = soft(m * 4.1 + 7.), lane = sstep(.40, .66, soft(m * 2.3 + 13.) + .18 * exp(-band * band * 220.));
    float3 c = mix(float3(.12, .17, .34), float3(.46, .36, .40), exp(-band * band * 90.) * f * 1.2) * milky * (.42 + 1.5 * f * g) * (1. - .80 * lane) * .50;
    float r1, r2, r3;
    float s1 = star(q * 58., .86, .085, r1), s2 = star(q * 150. + 5., .74 - .34 * milky, .17, r2), s3 = star(q * 27. + 9., .90, .052, r3);
    float3 tint = mix(float3(1., .80, .62), float3(.68, .82, 1.25), fract(r1 * 53.));
    float twinkle = .72 + .28 * sin(time * (2. + 3. * fract(r1 * 17.)) + r1 * 90.);
    c += s1 * tint * (.25 + 2.6 * pow(fract(r1 * 37.), 4.)) * twinkle;
    c += s2 * float3(.55, .62, .8) * (.06 + .62 * pow(fract(r2 * 29.), 2.)) * (.4 + milky);
    c += s3 * mix(float3(1., .86, .7), float3(.8, .9, 1.2), fract(r3 * 31.)) * 4.2 * (.8 + .2 * sin(time * 2.3 + r3 * 50.));
    return c * nt * up;
}

static float4 moonFace(float3 n, float3 moon) {  // colour, and how much of the sky it covers
    float3 mx = normalize(cross(moon, float3(0., 1., 0.))), my = cross(mx, moon);
    float2 p = float2(dot(n, mx), dot(n, my)) / .0270;
    float r = length(p);
    if (dot(n, moon) <= 0. || r > 1.) return float4(0.);
    float2 s = p * (1. + .28 * r * r * r);
    float seas = sstep(.42, .62, soft(s * 1.35 + 3.1) * .75 + .25 * soft(s * 3. + 1.)), craters = 0.;
    for (int k = 0; k < 3; k++) {
        float2 q = s * (3.2 + float(k) * 3.7) + float(k) * 9.3, i = floor(q), f = fract(q) - .5, o = (h22(i) - .5) * .5;
        float rad = .10 + .26 * h21(i + 5.), d = length(f - o) / rad, on = step(.45, h21(i + 2.));
        craters += step(.30, rad) * on *
                   (sstep(1.3, 1., d) * sstep(.70, 1., d) * .34 * sstep(-.6, .8, dot(f - o, float2(.7, -.7)) / rad) - sstep(1., .2, d) * .16) /
                   (1. + float(k) * .5);
    }
    float rays = pow(max(0., 1. - length(s - float2(-.16, -.62))), 3.) * (.5 + .5 * sin(atan2(s.y + .62, s.x + .16) * 17.)) * .5;
    float3 al = mix(float3(1.02, .99, .92), float3(.55, .58, .64), seas) * (.88 + .22 * soft(s * 9.)) * (1. + craters * .8) + rays * .2;
    return float4(al * (.62 + .38 * sqrt(max(0., 1. - r * r))) * float3(1.42, 1.46, 1.55), sstep(1., .955, r));
}

fragment float4 domeFragment(DomeOut in [[stage_in]], constant SkyUniforms& u [[buffer(0)]], texture2d<float> air [[texture(0)]],
                             texture2d<float> haze [[texture(1)]], texture2d<float> clouds [[texture(2)]], texture2d<float> newer [[texture(3)]]) {
    float3 n = normalize(in.direction);
    // the view is a long lens, so the visible strip shows more sky than it strictly would
    float ev = asin(clamp(n.y, -1., 1.)), az = atan2(n.x, -n.z), e = max(ev * 2.15, -.012);
    float sa = atan2(u.sun.x, -u.sun.z), se = asin(clamp(u.sun.y, -1., 1.));
    float2 ds = float2((az - sa) * cos(ev), ev - se);
    float ang = length(ds), da = min(abs(az - sa) * 1.7, 3.1), mu = cos(min(3.1, u.squeeze * length(float2((az - sa) * 1.7, (ev - se) * 2.))));

    float3 c = atmosphere(air, haze, u.exposure, e, da, mu) * u.warmth;
    c += u.belt * exp(-sq((ev - .05) / .07)) * sstep(.1, 1.4, da);
    c += u.zenith * sstep(-.01, .26, ev) * (1. - .5 * exp(-ang * 3.));
    float3 dark = mix(mix(float3(.052, .092, .185), float3(.010, .024, .074), sstep(-.01, .20, ev)), float3(.004, .009, .034), sstep(.14, .36, ev));
    c += dark * u.night;
    if (u.night > .25) {  // before that no star is bright enough to be seen
        float past = acos(clamp(dot(n, u.moon), -1., 1.)) - .027;  // close to the moon its light drowns the stars
        c += nightSky(az, ev, u.night, u.time) * (1. - u.moonStrength * exp(-max(0., past) * 55.));
    }

    // the sun's disc, dimmed towards its rim, and the glare the air gives it
    ang *= u.squeeze;
    float R = u.discRadius * (1. + .10 * sstep(.10, .0, se)), fl = length(ds * float2(1., 1. + .18 * sstep(.06, .0, se)));
    float3 disc = u.disc * (.55 + .45 * sqrt(max(0., 1. - fl * fl / (R * R)))) * sstep(R, R * .93, fl);
    c += u.glow * (.55 * exp(-ang * 9.) + 1.5 * exp(-ang * 34.) + 2.2 * exp(-ang * 110.));
    if (u.moonStrength > .01) {
        float4 face = moonFace(n, u.moon);
        float away = acos(clamp(dot(n, u.moon), -1., 1.));
        c += u.moonStrength * float3(.40, .55, .95) * (.16 * exp(-away * 6.) + .26 * exp(-away * 20.) + .30 * exp(-max(0., away - .027) * 90.));
        c = mix(c, c * .3 + max(c * .7, face.rgb * u.moonStrength), face.a);  // by day the air in front of it is brighter
    }
    c += disc;

    {  // high cirrus
        float2 q = float2(az * 3.2 + ev * 2.5 + u.time * .0009, ev * 15.);
        float f = soft(q + soft(q * float2(.7, 2.) + 3.) * 1.4), s = soft(float2(q.x * 4. + f * 2., q.y * 1.4));
        float k = sstep(.52, .82, f * .72 + s * .32) * sstep(.03, .12, ev) * (1. - u.night * .75);
        float3 cc = atmosphere(air, haze, u.exposure, max(e * .4, .02), da * .7, mu * .98) * u.warmth;
        c = mix(c, c * .72 + cc * .55 + u.glow * .10 * exp(-ang * 3.), k * .62);
    }
    float2 cu = float2(az / (2. * u.halfWidth) + .5, (ev - u.bottom) / (u.top - u.bottom));
    cu = clamp(cu, .003, .997);
    float4 cl = mix(clouds.sample(kLinear, cu), newer.sample(kLinear, cu), u.cloudShare);
    c = c * cl.a + u.cloudSun * cl.x + u.cloudLow * cl.y + u.cloudAmbient * cl.z;
    c = mix(c, mix(u.horizon, u.horizonSun, pow(max(0., dot(n, u.sun)), 1.6)) * 1.12, sstep(.004, -.060, ev));
    return float4(c, 1.);
}
