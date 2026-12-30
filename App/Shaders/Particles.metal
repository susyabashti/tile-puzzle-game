// Dust, sparks, glows, flames, and the sign that every kind of rune leaves behind when it bursts.
#include "Light.h"
#include "ShaderTypes.h"

struct ParticleOut {
    float4 position [[position]];
    float2 uv;
    float4 colour [[flat]];
    float3 kind [[flat]];   // which shape, its seed, and how much of its life is over
    float2 half_ [[flat]];  // half its size in the world
};

vertex ParticleOut particleVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device ParticleData* list [[buffer(0)]],
                                  constant FrameUniforms& frame [[buffer(2)]]) {
    ParticleData p = list[iid];
    float2 q = float2(vid & 1, vid >> 1) - .5;
    ParticleOut o;
    o.uv = q * 2.;
    o.colour = p.colour;
    o.kind = float3(floor(p.shape.x), p.shape.w, fract(p.shape.x));
    float4 c = frame.view * float4(p.positionSize.xyz, 1.);
    q *= p.positionSize.w * float2(1., p.shape.z);
    o.half_ = abs(q);
    float s = sin(p.shape.y), k = cos(p.shape.y);
    c.xy += float2(k * q.x - s * q.y, s * q.x + k * q.y);
    o.position = frame.projection * c;
    return o;
}

// ---- the signs of the runes ----
// Each gets a point of its square (-1...1) and its age (0...1), and returns its light and how much it covers what lies behind it.

static float bell(float x) { return exp(-x * x); }
static float3 rainbow(float x) { return .5 + .5 * cos(6.2832 * (x + float3(0., .33, .67))); }

/// The lotus opens: eight petals of light, and eight more behind them.
static float4 lotusSign(float2 p, float t, float3 c) {
    float r = length(p), turn = atan2(p.y, p.x) / 6.2832 * 8., open = 1. - sq(1. - min(1., t * 1.7)), a = 0.;
    float3 light = float3(0.), pale = float3(1., .72, .92) * max3(c.r, c.g, c.b);
    for (int i = 0; i < 2; i++) {
        float side = (fract(turn + .5 * float(i)) - .5) * .7854, tip = (i == 0 ? .76 : .99) * (.30 + .70 * open);
        float2 q = r * float2(cos(side), sin(side));
        float u = saturate((q.x - .08) / (tip - .08)), w = .43 * tip * pow(u, .75) * pow(1. - u, .82) * (1. - .25 * open), y = abs(q.y) / max(w, 1e-3);
        float petal = sstep(1., .82, y) * step(.001, u) * step(u, .999) * (1. - a);
        float rim = .22 + .95 * y * y * y + .45 * bell(y * 8.);
        light += mix(pale, c, sstep(.05, .60, u + .30 * float(i))) * petal * rim;
        a += petal * (i == 0 ? .95 : .75);
    }
    float heart = bell(r * 7.5);
    return float4(light + float3(1., .82, .40) * 1.8 * heart, saturate(a + heart));
}
/// The sun flares up: a disc that throws out twelve uneven rays.
static float4 sunSign(float2 p, float t, float seed, float3 c) {
    float r = length(p), turn = atan2(p.y, p.x) / 6.2832 + .04 * t, open = 1. - sq(1. - min(1., t * 1.5));
    float beam = turn * 12., side = abs(fract(beam) - .5) * 2., far_ = (.62 + .36 * h11(gmod(floor(beam), 12.) + seed * 37.)) * (.45 + .55 * open);
    float u = saturate((r - .22) / (far_ - .22)), flame = vn(float2(turn * 26., r * 5. - t * 5.) + seed * 40.);
    float ray = sstep(1., .25, side / max(.90 * (1. - u), .02)) * step(r, far_) * (.55 + .75 * flame) * step(.16, r);
    float disc = sstep(.27, .20, r), rim = bell((r - .25) / .035);
    float3 light = mix(float3(1., .90, .55) * max3(c.r, c.g, c.b), c * float3(1.1, .80, .6), sstep(.0, .8, u)) * ray + float3(1., .70, .24) * (1.7 * disc * (.6 + .4 * sstep(.24, .05, r)) + 1.6 * rim);
    return float4(light, saturate(ray + disc + rim));
}
/// The scarab spreads golden wings with emerald in them round a sun, and a glint runs over the feathers as they open.
static float4 wingSign(float2 p, float t, float3 c) {
    float2 q = float2(abs(p.x) - .02, (p.y + .24) * 1.12);
    float r = length(q), an = atan2(q.y, q.x), open = 1. - sq(1. - min(1., t * 2.0)), low = -.10, high = mix(.15, 1.30, open);
    float f = (an - low) / (high - low), row = f * 8., side = fract(row) - .5;
    float tip = (1.02 - .040 * floor(row)) * (.55 + .45 * open), end = tip * (1. - .5 * side * side), band = r / tip;
    float inside = step(0., f) * step(f, 1.) * sstep(end, end - .025, r) * sstep(.24, .27, r);
    float edge = max(sstep(.36, .48, abs(side)) * sstep(.40, .55, band), max(bell((band - .52) / .022), bell((band - .74) / .018)));
    float3 feather = band < .52 ? float3(1.35, .26, .06) : band < .74 ? c : float3(1.55, .92, .20);
    float glint = bell((f - (t * 2.6 - .35)) * 4.5) + bell((band - 1. + 1.2 * t) * 6.) * .35;
    float3 light = mix(feather * (.60 + .40 * sq(side * 2.)), float3(1., .74, .30) * 1.7, edge * .85) + (feather + .3) * glint * .9;
    float sun = length(p - float2(0., -.04)), disc = sstep(.145, .125, sun);
    return float4(light * inside + float3(1., .72, .28) * 2. * disc * (.55 + .45 * sstep(.05, .13, sun)), saturate(inside * .7 + disc));
}
/// A ring of cold light round a crescent, the way the moon wears one on a clear night.
static float4 moonSign(float2 p, float t, float seed, float3 c) {
    float r = length(p), a = atan2(p.y, p.x), d = r - .68;
    float ring = bell(d / .030) + step(0., d) * exp(-d * 11.) * .55 + bell((r - .47) / .02) * .22;
    ring *= .62 + .38 * cos(a - 2.2 - t * 3.) + .15 * cos(a * 22. + seed * 40.) * sstep(.02, .15, d);
    float slip = .20 - .05 * t, crescent = sstep(.015, -.015, r - .30) * sstep(-.015, .02, length(p - float2(slip, slip * .4)) - .27);
    return float4(c * (ring + crescent * 1.8) * sstep(1., .86, r), saturate(ring * .8 + crescent));
}
/// The eye opens, looks, and leaves a ripple.
static float4 eyeSign(float2 p, float t, float3 c) {
    float open = sstep(0., .26, t) * (1. - .85 * sstep(.62, 1., t)), x = p.x / .80, lid = .46 * open * (1. - x * x), r = length(p), y = abs(p.y);
    float inEye = step(abs(x), 1.) * sstep(lid + .01, lid - .01, y), line = step(abs(x), 1.) * bell((y - lid) / .030);
    float brow = step(abs(p.x - .02), .80) * bell((p.y - (.24 + .46 * open * (1. - x * x))) / .032) * .8;
    float iris = sstep(.25, .235, r) * inEye, pupil = sstep(.100, .085, r), spokes = .6 + .4 * cos(atan2(p.y, p.x) * 18.);
    float wave = bell((r - .45 - .52 * t) / .035) * sstep(1., .9, r) * .6;
    float3 pale = float3(.75, .92, 1.) * max3(c.r, c.g, c.b);
    float3 light = c * inEye * .45 + pale * (line + brow) + mix(c * float3(1., 2.6, 1.3), pale, bell((r - .235) / .03)) * iris * (1. - pupil) * spokes * 1.5 + c * wave;
    light += pale * 1.6 * bell(length(p - float2(.05, .06)) / .035) * inEye;
    return float4(light, saturate(max(inEye * .75, line) + brow + wave * .5));
}
/// The ankh, the sign of life, drawn in glowing metal.
static float4 ankhSign(float2 p, float t, float3 c) {
    float2 q = float2(abs(p.x), p.y - .40);
    float loop = abs(length(q * float2(1.25, q.y > 0. ? .95 : .78)) - .30) * .85;
    float2 bar = float2(max(q.x - .40, 0.), p.y - .02), stem = float2(q.x, max(max(p.y - .05, -.82 - p.y), 0.));
    float d = min(loop, min(length(bar) - .020 * q.x / .40, length(stem) - .020 * saturate(-p.y)));
    float hot = sstep(.070, .035, d), glow = exp(-max(d - .045, 0.) * 10.) * sstep(1., .8, length(p));
    float beat = 1. + .5 * bell((t - .15) * 9.) + .4 * bell((t - .42) * 9.);  // twice, like a heart
    return float4((mix(c, float3(1., .80, .42) * 2.2, hot * .85) * hot + c * glow * .50) * beat, saturate(hot + glow * .35));
}
/// Eight points that split white light into colours.
static float4 starSign(float2 p, float t, float seed) {
    float r = length(p), a = 0.;
    float3 light = float3(0.);
    for (int i = 0; i < 2; i++) {
        float2 q = i == 0 ? p : float2(p.x + p.y, p.y - p.x) * .7071 / .74;
        for (int j = 0; j < 2; j++) {
            float along = abs(j == 0 ? q.x : q.y), across = j == 0 ? q.y : q.x, w = .085 * sq(max(0., 1. - along));
            float arm = bell(across / max(w, .002)) * step(along, 1.);
            light += (rainbow(across / max(w, .01) * .22 + r * .7 - t * .8 + seed) * 1.5 + 1.1 * bell(across / max(w * .5, .002))) * arm;
            a += arm;
        }
    }
    light += float3(1., .95, .85) * 2.4 * bell(r * 9.);
    return float4(light, saturate(a));
}

// ---- light that goes somewhere ----

/// Shoots from the left end of its strip to the right, white-hot in the middle, and thins out.
static float4 raySign(float2 p, float2 size, float t, float seed, float3 c, float time) {
    float x = p.x * .5 + .5, head = t / .28, thin = 1. - .72 * sq(t), e = abs(p.y) / thin, n = vn(float2(x * size.x * 2.6 - time * 18., seed * 50.));
    float lit = sstep(head, head - .10, x) * sstep(0., .05, x) * sstep(1., .90, x), front = bell((x - head) * size.x * 2.2);
    float core = pow(max(0., 1. - e), 11.) * 1.5, sheath = pow(max(0., 1. - e), 2.) * (.40 + .45 * n) + front * pow(max(0., 1. - e), 2.) * .9;
    return float4(mix(c, float3(1., .95, .82) * max3(c.r, c.g, c.b), saturate(core * .8)) * (core + sheath) * lit, saturate((core + sheath) * 1.8) * lit);
}
/// A bridge of light from one end of its strip to the other. It springs from the lower left corner and comes down in the right.
static float4 arcSign(float2 p, float2 size, float t, float seed, float3 c) {
    float x = p.x * .5 + .5, head = t / .30, tail = (t - .45) / .55, wobble = (vn(float2(p.x * size.x * 2.4 + t * 5., seed * 60.)) - .5) * .22 * (1. - p.x * p.x);
    float bow = -.75 + 1.4 * (1. - p.x * p.x) + wobble, slope = -2.8 * p.x * size.y / size.x;
    float d = abs(p.y - bow) * size.y * rsqrt(1. + slope * slope);
    float lit = sstep(head, head - .06, x) * sstep(tail - .15, tail + .15, x) * step(abs(p.y), .98), front = bell((x - head) * size.x * 3.);
    float core = bell(d / (.022 + .03 * front)), glow = exp(-d * 11.) * (.45 + 1.1 * front);
    float3 light = float3(1., .96, .88) * 2.4 * core + mix(c, rainbow(x * 1.3 - t + seed) * 1.8, .35) * glow;
    return float4(light, saturate(core + glow)) * lit;
}
/// The rim of one cell, lit from within, with a gleam that runs round it.
static float4 cellSign(float2 p, float2 size, float time, float seed, float3 c) {
    float2 q = p * size;
    float d = sdRB(q, float2(.485), .07), run = pow(.5 + .5 * cos(atan2(q.y, q.x) - time * 2.6 - seed * 6.2832), 7.);
    float line = bell(d / .020), glow = (d > 0. ? exp(-d * 13.) : .55 * exp(d * 7.)) * .55;
    float3 light = c * (line * .9 + glow) + (c * .5 + .7 * max3(c.r, c.g, c.b)) * run * (line + glow * .5);
    return float4(light, saturate(line + glow)) * sstep(1., .88, max(abs(p.x), abs(p.y)));
}

// The shapes, in the order of Particle.Kind.
enum Shape : int { kGlow, kDust, kSpark, kFlame, kRing, kGlint, kPetal, kLotus, kSun, kWings, kMoon, kEye, kAnkh, kStar, kRay, kArc, kCell };

fragment float4 particleFragment(ParticleOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]]) {
    float2 p = in.uv;
    float r = length(p), seed = in.kind.y, t = in.kind.z, a = 0.;
    float hides = 0.;  // light only adds; whatever hides a little of what is behind it keeps its colour in the sun
    float3 c = in.colour.rgb;
    switch (int(in.kind.x + .5)) {
        case kGlow: a = pow(max(0., 1. - r), 2.4); break;
        case kDust: {
            float n = soft(p * 1.6 + seed * 31.);
            a = sstep(1., .15, r + .55 * (n - .5)) * .8;
            c *= .75 + .5 * sstep(-.8, .8, p.y) * n * 1.6;
            hides = 1.;
            break;
        }
        case kSpark:
            a = pow(max(0., 1. - abs(p.x)), 1.5) * pow(max(0., 1. - abs(p.y)), 3.);
            c = mix(c, float3(1.), a * .5);
            break;
        case kFlame: {
            float y = p.y * .5 + .5, n = soft(float2(p.x * 1.7, p.y * 1.3 - frame.time * 2.1) + seed * 9.);
            p.x += (n - .5) * 1.1 * y;
            float w = .62 * sqrt(max(0., y * 1.6)) * (1. - y);
            a = sstep(w, w * .12, abs(p.x)) * sstep(1., .55, y + n * .35) * sstep(0., .08, y) * sstep(1., .62, abs(in.uv.x));
            c = mix(float3(1., .16, .02), mix(float3(1., .55, .1), float3(1., .93, .62), sstep(.45, 1., a)), sstep(.05, .6, a)) * in.colour.r;
            hides = mix(.8, 0., frame.night);  // by day a flame hides what is behind it, or it would drown in the light
            break;
        }
        case kRing: {  // a wave: sharp in front, soft behind, and no wider when it has grown
            float size = in.half_.x, d = (r - .90) * size;
            a = sstep(min(.08, .10 * size), 0., d) * sq(sstep(-.34, .02, d));
            hides = .30;
            break;
        }
        case kGlint: {  // the four points of light on polished gold
            float2 q = abs(p);
            a = pow(max(0., 1. - q.x), 3.) * exp(-q.y * 26.) + pow(max(0., 1. - q.y), 3.) * exp(-q.x * 26.) + .55 * exp(-r * r * 60.);
            c = mix(c, float3(max3(c.r, c.g, c.b)), saturate(a - .5));
            break;
        }
        case kPetal: {  // one petal on its own, slightly cupped
            float u = p.x * .5 + .5, w = .95 * pow(max(u, 0.), .7) * pow(max(1. - u, 0.), .5) * 1.75, y = abs(p.y) / max(w, .01);
            a = sstep(1., .78, y);
            c *= mix(1.5, .75, u) * (.65 + .5 * y * y + .3 * bell(y * 6.));
            hides = .7;
            break;
        }
        default: {
            float4 mark = float4(0.);
            hides = .55;
            switch (int(in.kind.x + .5)) {
                case kLotus: mark = lotusSign(p, t, c); break;
                case kSun: mark = sunSign(p, t, seed, c); break;
                case kWings: mark = wingSign(p, t, c); break;
                case kMoon: mark = moonSign(p, t, seed, c); break;
                case kEye: mark = eyeSign(p, t, c); break;
                case kAnkh: mark = ankhSign(p, t, c); break;
                case kStar: mark = starSign(p, t, seed); hides = .3; break;
                case kRay: mark = raySign(p, in.half_, t, seed, c, frame.time); hides = .7; break;
                case kArc: mark = arcSign(p, in.half_, t, seed, c); hides = .5; break;
                case kCell: mark = cellSign(p, in.half_, frame.time, seed, c); hides = .3; break;
            }
            mark *= in.colour.a;
            if (max(mark.a, max3(mark.r, mark.g, mark.b)) < .002) discard_fragment();
            return float4(mark.rgb, saturate(mark.a) * hides * in.colour.a);  // goes before its light does, or it would turn grey
        }
    }
    a *= in.colour.a;
    if (a < .002) discard_fragment();
    return float4(c * a, saturate(a) * hides);
}
