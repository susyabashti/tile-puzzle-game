// Parts of the interface, carved from the same stone, gold and lapis as the board and lit once by a fixed studio light.
#include "ShaderTypes.h"
#include "Surfaces.h"

struct Kit {
    Carver stone;
    texture2d<float> letters_;  // distance to the edge of a word, in units
    float2 half_, size;
    float rim, tone;

    float sdText(float2 p) {
        float2 q = float2(p.x, -p.y) / size + .5, e = 1.6 / float2(letters_.get_width(), letters_.get_height());
        float s = 0., w = 0.;
        for (int j = -3; j <= 3; j++)
            for (int i = -3; i <= 3; i++) {
                float k = exp(-float(i * i + j * j) * .16);
                s += k * letters_.sample(kLinear, q + float2(i, j) * e, level(0.)).r;
                w += k;
            }
        return s / w;
    }
    float along(float2 p, float2 b) {
        float2 a = abs(p) - b;
        return a.x > a.y ? p.y : p.x;
    }
    float3 lapis(float2 p) {
        float n = fbm(p * 1.6 + stone.seed), q = fbm(p * 9. + stone.seed), v2 = 1. - abs(2. * fbm(p * 1.3 + 20. + stone.seed) - 1.);
        float3 c = mix(float3(.0035, .016, .085), float3(.008, .050, .225), sstep(.2, .8, n)) * (.72 + .5 * q);
        return mix(c, float3(.05, .09, .24), sstep(.955, .995, v2) * .12);
    }
    float fleck(float2 p) {
        float3 q = voro(p * 13. + stone.seed);
        return sstep(.16, .10, q.x) * step(.90, q.z);
    }
    float3 gold(float2 p) { return kGold * mix(float3(.74, .62, .44), float3(1.), sstep(.25, .75, fbm(p * 5. + stone.seed))); }

    // a tablet: worn sandstone rim, a gold rope, a polished lapis field with a fine gold line
    Surf panel(float2 p, bool m) {
        Surf s = {0., 0., 0., .85, float3(0.)};
        float d0 = sdRB(p, half_, .11), o = max(-stone.worn(d0, p * .8, .018), 0.), in_ = -sdRB(p, half_ - rim, .05);
        float h = .10 + .22 * rnd(o, .085), au = 0., dark = 0., edge = min(o, max(-in_, 0.));
        float pit = sstep(.62, .78, fbm(p * 5.5 + stone.seed)), chisel = sin((p.x * .8 + p.y) * 58. + 5. * fbm(p * 3.)) * sstep(.40, .62, fbm(p * 1.9 + 9.));
        float chip = sstep(.60, .72, fbm(p * 3.3 + 21.)) * sstep(.12, .02, edge);
        h += .014 * (fbm(p * 9.) - .5) + .003 * chisel - .012 * pit - .030 * chip;
        if (m) {
            float r;
            s.alb = stone.rock(p * .55, r) * float3(.74, .76, .80);
            s.alb *= mix(1., .6, pit) * mix(1., 1.25, sstep(.045, .0, edge) + chip * .5);
            s.rough = r;
        }
        // a stud in every corner of the rim
        float cr = length(abs(p) - (half_ - float2(rim * .5))), stud = sstep(.062, .058, cr) * step(.16, rim);
        h = mix(h, h - .02 + .055 * bead(cr, .060) - .012 * bead(cr - .040, .008), stud);
        au = max(au, stud);
        float lip = sstep(-.002, .002, in_) * sstep(.132, .128, in_), rope = bead(in_ - .068, .044);
        float twist = .5 + .5 * cos(6.2832 * (along(p, half_ - rim) / .100 + (in_ - .068) * 7.));
        h = mix(h, .235 + rope * (.036 + .015 * twist) + .018 * bead(in_ - .013, .011) + .013 * bead(in_ - .122, .007), lip);
        au = max(au, lip);
        dark = max(dark, lip * rope * pow(1. - twist, 3.) * .8);
        float field = sstep(.128, .134, in_);
        float2 hb = half_ - rim - .205;
        float ld = max(sdRB(p, hb, .0), -(length(abs(p) - hb) - .15));
        float lines = max(sstep(.0085, .0050, abs(ld)), sstep(.0050, .0025, abs(ld + .030)));
        float ornament = max(lines, sstep(.024, .020, length(abs(p) - hb + .055))) * field * tone;
        h = mix(h, .150 + .006 * ornament, field);
        au = max(au, ornament);
        s.h = h;
        if (!m) return s;
        if (field > .5) {
            float f = fleck(p) * sstep(.42, .24, in_) * .8;
            s.alb = lapis(p) * mix(.62, 1.05, sstep(.0, 1.3, in_));
            s.rough = .20 + .10 * fbm(p * 7.);
            s.alb = mix(s.alb, kGold * .8, f);
            s.metal = f;
        }
        s.alb = mix(s.alb, mix(gold(p), float3(.24, .10, .03), dark), au);
        s.rough = mix(s.rough, .21 + .16 * fbm(p * 5.) + .2 * dark, au);
        s.metal = mix(s.metal, 1., au);
        return s;
    }

    // buttons: 0 hammered gold, 1 lapis in a gold bezel, 2 sandstone
    Surf button(float2 p, bool m) {
        Surf s = {0., 0., 0., .2, float3(0.)};
        float R = min(rim, min(half_.x, half_.y)), e = max(-sdRB(p, half_, R), 0.);
        int f = int(tone + .5);
        float bezel = .05 + .13 * rnd(e, .040) - .045 * sstep(.050, .056, e) + .030 * bead(e - .071, .013), k = sstep(.086, .090, e);
        float2 q = clamp(p / (half_ - .05), -1., 1.);
        float dome = sqrt(max(0., 1. - q.y * q.y * .96)) * sqrt(max(0., 1. - pow(abs(q.x), max(4., half_.x / half_.y * 4.)) * .9));
        float dn = dents(p * 9. + stone.seed) * .6 + dents(p * 19. + stone.seed * 2.) * .4;
        float face = .085 + (f == 0 ? .085 : .070) * dome - (f == 0 ? .0065 * dn : 0.) + (f == 2 ? .012 * (fbm(p * 9.) - .5) : 0.);
        s.h = mix(bezel, face, k);
        if (!m) return s;
        float groove = sstep(.052, .058, e) * sstep(.090, .084, e) * (1. - bead(e - .071, .013));
        s.alb = mix(gold(p), float3(.22, .09, .025), groove * .8);
        s.metal = 1.;
        s.rough = .20 + .12 * fbm(p * 5.) + .2 * groove;
        if (k > .5) {
            if (f == 0) {
                s.alb = gold(p) * float3(1., .96, .88);
                s.rough = .30 + .10 * fbm(p * 6.);
            } else if (f == 1) {
                s.alb = lapis(p * 1.3) * 1.35;
                s.rough = .24 + .06 * fbm(p * 8.);
            } else {
                float r;
                s.alb = stone.rock(p * .7, r) * 1.05;
                s.rough = r;
                s.metal = 0.;
            }
        }
        return s;
    }

    // a royal cartouche for names: gold ring, lapis inside
    Surf cartouche(float2 p, bool m) {
        Surf s = {0., 0., 0., .2, float3(0.)};
        float e = max(-sdRB(p, half_, half_.y), 0.);
        float ring = bead(e - .050, .050), cord = .5 + .5 * cos(6.2832 * (p.x / .085 + (e - .05) * 8.)), k = sstep(.100, .104, e);
        float l = sstep(.007, .004, abs(e - .150));
        s.h = mix(.06 + .075 * ring + .010 * bead(e - .050, .030) * cord, .075, k) + l * .006;
        if (!m) return s;
        s.alb = gold(p);
        s.metal = 1.;
        s.rough = .20 + .12 * fbm(p * 5.);
        if (k > .5) {
            s.alb = mix(lapis(p) * 1.15, gold(p), l);
            s.metal = l;
            s.rough = mix(.18, .26, l);
        }
        return s;
    }

    // chiselled gold letters with a bronze edge
    Surf letters(float2 p, bool m) {
        Surf s = {0., 1., 0., .3, float3(0.)};
        float d = sdText(p), ins = max(-d, 0.), out = max(rim - d, 0.), t = sstep(.002, -.004, d), dn = dents(p * 11. + stone.seed);
        float h = .02 + .11 * rnd(out, .030);
        s.h = mix(h, .155 + .62 * min(ins, .050) + .020 * rnd(ins, .012) - .0016 * dn * sstep(.012, .03, ins), t);
        if (!m) return s;
        s.alb = mix(float3(.30, .115, .030) * (.7 + .6 * fbm(p * 8.)), gold(p) * 1.02, t);
        s.rough = mix(.42, .20 + .12 * fbm(p * 5.), t);
        return s;
    }

    // medallions for the seven stages: 0 finished, 1 being built, 2 not yet reached
    Surf medal(float2 p, bool m) {
        Surf s = {0., 1., 0., .2, float3(0.)};
        float r = length(p), R = half_.x, e = max(R - r, 0.), a = atan2(p.y, p.x + 1e-5);
        int f = int(tone + .5);
        float n = floor(6.2832 * (R - .045) / .052), bt = (fract(a / 6.2832 * n) - .5) * 6.2832 / n * r;
        float bd = sqrt(max(0., 1. - ((e - .045) * (e - .045) + bt * bt) / (.023 * .023))), k = sstep(.150, .155, e);
        float q = clamp(r / (R - .14), 0., 1.);
        float face = f == 2 ? .10 + .012 * (fbm(p * 9.) - .5) - .01 * sstep(.62, .78, fbm(p * 5.5 + stone.seed))
                            : .080 + .080 * sqrt(1. - q * q * .97) - (f == 0 ? .005 * dents(p * 10. + stone.seed) : 0.);
        s.h = mix(.05 + .05 * rnd(e, .02) + .045 * bd + .075 * bead(e - .108, .036), face, k);
        if (!m) return s;
        float dark = sstep(.074, .070, e) * (1. - sstep(.0, .5, bd));
        s.alb = mix(gold(p), float3(.20, .08, .025), dark * .8);
        s.rough = .20 + .14 * fbm(p * 5.) + .2 * dark;
        if (f == 2) {
            s.alb *= float3(.62, .52, .42);
            s.rough += .14;
        }
        if (k > .5) {
            if (f == 0) {
                s.alb = gold(p);
                s.rough = .28 + .1 * fbm(p * 6.);
            } else if (f == 1) {
                s.alb = mix(float3(.42, .055, .002), float3(.92, .26, .010), fbm(p * 5.));
                s.metal = 0.;
                s.rough = .06;
                s.sss = 1.;
            } else {
                float rr;
                s.alb = stone.rock(p * .7, rr) * .72;
                s.metal = 0.;
                s.rough = rr;
            }
        }
        return s;
    }

    // a trough for sliders and switches, and the gold that fills it
    Surf trough(float2 p, bool m) {
        Surf s = {0., 1., 0., .24, float3(0.)};
        float e = max(-sdRB(p, half_, half_.y), 0.), k = sstep(.052, .056, e);
        s.h = mix(.04 + .055 * bead(e - .028, .028), -.02 + .4 * max(0., .02 - e * .05), k);
        if (!m) return s;
        s.alb = gold(p);
        if (k > .5) {
            s.alb = lapis(p * 2.) * .55;
            s.metal = 0.;
            s.rough = .35;
        }
        return s;
    }
    Surf filling(float2 p) {
        Surf s = {0., 1., 0., .24, gold(p)};
        s.h = .10 * rnd(max(-sdRB(p, half_, half_.y), 0.), half_.y) - .003 * dents(p * 14.);
        return s;
    }

    Surf surf(float2 p, bool m) {
        switch (stone.kind) {
            case 20: return panel(p, m);
            case 21: return button(p, m);
            case 22: return cartouche(p, m);
            case 23: return letters(p, m);
            case 24: return medal(p, m);
            case 25: return trough(p, m);
            case 26: return filling(p);
            default: return stone.surf(p, m);
        }
    }
    float outline(float2 p) {
        switch (stone.kind) {
            case 20: return stone.worn(sdRB(p, half_, .11), p * .8, .018);
            case 21: return sdRB(p, half_, min(rim, min(half_.x, half_.y)));
            case 22: case 25: case 26: return sdRB(p, half_, half_.y);
            case 23: return sdText(p) - rim;
            case 24: return length(p) - half_.x;
            case 7: return stone.worn(sdRB(p, float2(.462), .05), p, .006);
            case 8: return stone.worn(sdRB(p, float2(.49), .03), p * 1.5, .014);
            default: return stone.tileSd(p);
        }
    }
};

static Kit makeKit(constant KitUniforms& u, texture2d<float> glyph, texture2d<float> letters) {
    Kit k;
    k.stone.uG = glyph;
    k.stone.uInk = glyph;
    k.stone.kind = u.kind;
    k.stone.seed = u.seed;
    k.stone.uDom = 1.;
    k.stone.uInkS = 1.;
    k.stone.glyphSize = u.glyphSize;
    k.letters_ = letters;
    k.half_ = u.halfSize;
    k.size = u.size;
    k.rim = u.rim;
    k.tone = u.tone;
    return k;
}
// Pictures start at the top, drawings at the bottom.
static float2 spot(constant KitUniforms& u, float2 pixel) { return float2(pixel.x * u.pixel - u.size.x * .5, u.size.y * .5 - pixel.y * u.pixel); }

kernel void kitHeight(constant KitUniforms& u [[buffer(0)]], texture2d<float> glyph [[texture(0)]], texture2d<float> letters [[texture(1)]],
                      texture2d<float, access::write> out [[texture(2)]], uint2 id [[thread_position_in_grid]]) {
    Kit k = makeKit(u, glyph, letters);
    float2 p = spot(u, float2(id) + .5);
    float e = u.pixel;
    float dx = k.surf(p + float2(e, 0.), false).h - k.surf(p - float2(e, 0.), false).h;
    float dy = k.surf(p + float2(0., e), false).h - k.surf(p - float2(0., e), false).h;
    out.write(float4(normalize(float3(-dx, -dy, 2. * e)).xy, k.surf(p, false).h, 1.), id);
}
kernel void kitColour(constant KitUniforms& u [[buffer(0)]], texture2d<float> glyph [[texture(0)]], texture2d<float> letters [[texture(1)]],
                      texture2d<float, access::write> colour [[texture(2)]], texture2d<float, access::write> finish [[texture(3)]],
                      uint2 id [[thread_position_in_grid]]) {
    Kit k = makeKit(u, glyph, letters);
    float2 p = spot(u, float2(id) + .5);
    Surf s = k.surf(p, true);
    colour.write(float4(s.alb, s.metal), id);
    finish.write(float4(s.rough, s.sss, clamp(.5 - k.outline(p) / u.pixel, 0., 1.), 1.), id);
}

// ---- the studio ----
static float pane(float3 d, float3 towards, float hw, float hh, float nx, float ny) {
    float3 D = normalize(towards), R = normalize(float3(D.z, 0., -D.x)), U = cross(D, R);
    float t = dot(d, D);
    if (t < .2) return 0.;
    float a = dot(d, R) / t / hw, b = dot(d, U) / t / hh, e = sstep(1.06, .92, abs(a)) * sstep(1.06, .92, abs(b));
    float x = abs(fract((a + 1.) / 2. * nx) - .5), y = abs(fract((b + 1.) / 2. * ny) - .5);
    return e * (nx > 1. ? sstep(.49, .44, x) : 1.) * (ny > 1. ? sstep(.49, .45, y) : 1.) * (.75 + .25 * b);
}
static float lamp(float3 d, float3 towards, float w, float s) { return sstep(w, w + s, dot(d, normalize(towards))); }
static float3 studio(float3 n) {
    float y = n.y, u = max(0., y), d = max(0., -y), h = exp(-abs(y) * 5.);
    float3 c = float3(.055 + .15 * u + .40 * h + .06 * d, .048 + .16 * u + .20 * h + .035 * d, .07 + .23 * u + .085 * h + .02 * d);
    c += float3(7.5, 6.4, 5.2) * pane(n, float3(-.27, .34, 1.), .115, .15, 2., 2.);
    c += float3(9., 6.6, 4.2) * lamp(n, float3(-.5, .75, .55), .86, .05);
    c += float3(1.3, 2., 3.) * pane(n, float3(.75, .35, .5), .20, .5, 3., 1.);
    c += float3(5., 2.6, 1.) * lamp(n, float3(-.8, .05, .6), .93, .04);
    c += float3(3.2, 2.5, 1.9) * lamp(n, float3(.1, .95, -.2), .8, .12);
    c += float3(1.15, .92, .66) * lamp(n, float3(-.05, .10, 1.), .70, .29);
    return c + float3(.9, .5, .25) * lamp(n, float3(.25, -.55, .8), .92, .06);
}
static float3 settle(float3 c) {
    float x = min3(c.r, c.g, c.b);
    c -= x < .08 ? x - 6.25 * x * x : .04;
    float p = max3(c.r, c.g, c.b);
    if (p < .76) return c;
    float n = 1. - .24 * .24 / (p + .24 - .76);
    return mix(c * n / p, float3(n), 1. - 1. / (.15 * (p - n) + 1.));
}

struct KitOut {
    float4 position [[position]];
};
vertex KitOut kitVertex(uint vid [[vertex_id]]) {
    KitOut o;
    o.position = float4(float2((vid << 1) & 2, vid & 2) * 2. - 1., 0., 1.);
    return o;
}
fragment float4 kitFragment(KitOut in [[stage_in]], constant KitUniforms& u [[buffer(0)]], texture2d<float> relief [[texture(0)]],
                            texture2d<float> colour [[texture(1)]], texture2d<float> finish [[texture(2)]]) {
    uint2 id = uint2(in.position.xy);
    float4 A = colour.read(id), F = finish.read(id);
    if (F.z <= 0.) return float4(0.);
    float2 uv = in.position.xy * u.pixel / u.size, up = float2(1., -1.) / u.size;  // one unit in the picture
    float4 here = relief.read(id);
    float h = here.z;
    float3 N = float3(here.xy, sqrt(max(0., 1. - dot(here.xy, here.xy))));

    float j = h21(in.position.xy), closed = 0.;
    for (int i = 0; i < 12; i++) {
        float a = (float(i) + j) * 6.28318 / 12., horizon = 0.;
        float2 d = float2(cos(a), sin(a)) * up;
        for (int k = 1; k <= 6; k++) {
            float r = .14 * pow((float(k) - .4 * j) / 6., 1.6);
            horizon = max(horizon, (relief.sample(kLinear, uv + d * r).z - h) / r * (1. - .09 * float(k)));
        }
        closed += horizon / sqrt(1. + horizon * horizon);
    }
    float ao = clamp(1. - closed / 12. * 1.15, 0., 1.);
    float3 L = normalize(float3(-.62, .80, .70));
    float lit = 1.;
    for (int i = 1; i <= 22; i++) {
        float t = .012 * float(i) * (1. + .05 * float(i));
        lit = min(lit, 1. - sstep(0., .02 + .10 * t, relief.sample(kLinear, uv + L.xy * up * t).z - (h + L.z * t + .002)));
    }

    float3 albedo = A.rgb, f0 = mix(float3(.045), albedo, A.a), key = float3(1., .87, .68) * 4.2;
    float rough = max(F.x, .04), nl = max(dot(N, L), 0.), nv = max(N.z, .05), al = rough * rough;
    float3 T = normalize(cross(N, float3(0., 1., .01))), B = cross(N, T), around = float3(0.), mirror = float3(0.);
    for (int i = 0; i < 28; i++) {
        float a = (float(i) + j) * 2.39996, q = (float(i) + .5) / 28., r = sqrt(q);
        around += studio(normalize(T * cos(a) * r + B * sin(a) * r + N * sqrt(1. - q)));
    }
    around /= 28.;
    const int looks = 110;
    for (int i = 0; i < looks; i++) {
        float a = (float(i) + j) * 2.39996, q = (float(i) + .5) / float(looks), ct = sqrt((1. - q) / (1. + (al * al - 1.) * q)), st = sqrt(1. - ct * ct);
        float3 R = reflect(float3(0., 0., -1.), normalize(T * cos(a) * st + B * sin(a) * st + N * ct));
        if (dot(R, N) > 0.) mirror += min(studio(R), float3(6.));
    }
    mirror /= float(looks);

    float3 fresnel = f0 + (1. - f0) * pow(1. - nv, 5.), c = (1. - A.a) * albedo * (key * nl * lit / M_PI_F + around * ao * .85);
    float nh = max(dot(N, normalize(L + float3(0., 0., 1.))), 0.), a2 = max(al * al, .0009), D = a2 / (M_PI_F * sq(nh * nh * (a2 - 1.) + 1.));
    c += min(key * nl * lit * fresnel * D * .25, float3(5.)) + mirror * fresnel * mix(1., ao, .85) * 1.12;
    float2 from = -normalize(L.xy);
    float side = sstep(-.35, .42, dot(float2(uv.x - .5, .5 - uv.y), from) * 1.6);
    c += albedo * F.y * (.70 * side * side * side + .55 * max(0., dot(N.xy, from)) + .45 * sq(1. - N.z) + u.glow);
    if (u.kind == 8) c += float3(1.5, 1.05, .40) * F.y;  // the tiles of the board, with light in their cracks
    c = settle(c * .80) * float3(1., 1.02, .98);
    c = clamp(mix(float3(dot(c, float3(.2126, .7152, .0722))), c, 1.10), 0., 1.);
    return float4(pow(c, float3(1.16)) * F.z, F.z);
}
