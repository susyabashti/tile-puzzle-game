// The lens: light shafts, glow, contact shade, exposure and grade, with real highlights on an HDR display.
#include "Light.h"
#include "ShaderTypes.h"

struct ScreenOut {
    float4 position [[position]];
    float2 uv;
};
static ScreenOut coverScreen(uint vid) {
    float2 q = float2((vid << 1) & 2, vid & 2);
    ScreenOut o;
    o.position = float4(q * 2. - 1., 0., 1.);
    o.uv = float2(q.x, 1. - q.y);
    return o;
}
vertex ScreenOut screenVertex(uint vid [[vertex_id]]) { return coverScreen(vid); }

fragment float4 blurFragment(ScreenOut in [[stage_in]], constant float2& d [[buffer(0)]], texture2d<float> t [[texture(0)]]) {
    float3 c = float3(0.);
    float w = 0.;
    for (int i = -3; i <= 3; i++) {
        float k = exp(-float(i * i) / 4.);
        c += min(t.sample(kLinear, in.uv + d * float(i)).rgb, 20.) * k;
        w += k;
    }
    return float4(c / w, 1.);
}

// The sky behind everything, drawn after the solid things so that only what shows is paid for.
vertex ScreenOut farVertex(uint vid [[vertex_id]]) {
    ScreenOut o = coverScreen(vid);
    o.position.z = 1.;
    return o;
}
fragment float4 backgroundFragment(ScreenOut in [[stage_in]], constant GradeUniforms& g [[buffer(0)]], texture2d<float> sky [[texture(0)]],
                                   texture2d<float> shafts [[texture(1)]]) {
    return float4(sky.sample(kLinear, in.uv).rgb + g.rayColour * shafts.sample(kLinear, in.uv).r * g.rays, 1.);
}
// The board and its frame hide the middle of the sky, so nothing is painted there.
vertex float4 boardVertex(uint vid [[vertex_id]], constant FrameUniforms& frame [[buffer(2)]]) {
    float2 q = float2(vid & 1, vid >> 1) * 2. - 1.;
    return frame.viewProjection * float4(q * 4.9, -.5, 1.);
}
fragment float4 boardFragment() { return float4(0., 0., 0., 1.); }

// Shafts of light: how much bright sky lies between here and the sun. Soft by nature, so a quarter of the size is plenty.
fragment float4 shaftFragment(ScreenOut in [[stage_in]], constant GradeUniforms& g [[buffer(0)]], texture2d<float> t [[texture(0)]]) {
    const int steps = kLight ? 16 : 24;
    float2 d = (g.sunOnScreen - in.uv) / float(steps), p = in.uv + d * fract(52.9829189 * fract(dot(in.position.xy, float2(.06711056, .00583715))));
    float a = 0., w = 1.;
    for (int i = 0; i < steps; i++) {
        a += sstep(1.1, 2.6, dot(t.sample(kLinear, p).rgb, float3(.4, .4, .2))) * w;
        w *= kLight ? .9216 : .947;
        p += d;
    }
    return float4(a / float(steps));
}

static float3 bright(texture2d<float> t, float2 uv, float threshold) {
    float3 c = min(t.sample(kLinear, uv).rgb, 12.);
    if (!(c.r + c.g + c.b >= 0.)) c = float3(0.);
    if (threshold > 0.) {
        float l = max3(c.r, c.g, c.b);
        c *= sstep(threshold, threshold * 2.2, l);
        c /= 1. + l * .06;
    }
    return c;
}
kernel void bloomDown(texture2d<float> t [[texture(0)]], texture2d<float, access::write> out [[texture(1)]], constant float& threshold [[buffer(0)]],
                      uint2 id [[thread_position_in_grid]]) {
    float2 uv = (float2(id) + .5) / float2(out.get_width(), out.get_height()), px = 1. / float2(t.get_width(), t.get_height());
    if (threshold > 0.) {  // from the full picture, four soft looks take in as much as thirteen
        float3 b = bright(t, uv + float2(-1., -1.) * px, threshold) + bright(t, uv + float2(1., -1.) * px, threshold) +
                   bright(t, uv + float2(-1., 1.) * px, threshold) + bright(t, uv + px, threshold);
        out.write(float4(b * .25, 1.), id);
        return;
    }
    float3 c = bright(t, uv, threshold) * .125;
    c += (bright(t, uv + float2(-1., -1.) * px, threshold) + bright(t, uv + float2(1., -1.) * px, threshold) +
          bright(t, uv + float2(-1., 1.) * px, threshold) + bright(t, uv + px, threshold)) * .125;
    c += (bright(t, uv + float2(-2., 0.) * px, threshold) + bright(t, uv + float2(2., 0.) * px, threshold) +
          bright(t, uv + float2(0., -2.) * px, threshold) + bright(t, uv + float2(0., 2.) * px, threshold)) * .0625;
    c += (bright(t, uv + float2(-2., -2.) * px, threshold) + bright(t, uv + float2(2., -2.) * px, threshold) +
          bright(t, uv + float2(-2., 2.) * px, threshold) + bright(t, uv + 2. * px, threshold)) * .03125;
    out.write(float4(c, 1.), id);
}
kernel void bloomUp(texture2d<float> t [[texture(0)]], texture2d<float, access::read_write> out [[texture(1)]], uint2 id [[thread_position_in_grid]]) {
    float2 uv = (float2(id) + .5) / float2(out.get_width(), out.get_height()), px = 1. / float2(t.get_width(), t.get_height());
    float3 c = float3(0.);
    for (int j = -1; j <= 1; j++)
        for (int i = -1; i <= 1; i++) c += t.sample(kLinear, uv + float2(i, j) * px).rgb * float((2 - abs(i)) * (2 - abs(j)));
    out.write(float4(out.read(id).rgb + c / 16., 1.), id);
}

// Soft shade where things meet. `part` is the part of the picture that this camera has, from the top: where its view begins and ends,
// and where what shows of it begins and ends.
static float3 viewPosition(depth2d<float> d, float2 uv, constant FrameUniforms& f, float4 part) {
    float half_ = .5 / float(d.get_height());
    uv.y = clamp(uv.y, part.z + half_, part.w - half_);
    float z = d.sample(sampler(filter::nearest, address::clamp_to_edge), uv);
    float v = f.near * f.far / (f.far - z * (f.far - f.near));
    uv.y = (uv.y - part.x) / (part.y - part.x);
    return float3((float2(uv.x, 1. - uv.y) * 2. - 1.) / float2(f.projection[0][0], f.projection[1][1]) * v, -v);
}
kernel void contactShade(depth2d<float> d [[texture(0)]], texture2d<float, access::write> out [[texture(1)]], constant FrameUniforms& f [[buffer(0)]],
                         constant float4& part [[buffer(1)]], constant uint& firstRow [[buffer(2)]], uint2 id [[thread_position_in_grid]]) {
    id.y += firstRow;
    float2 size = float2(out.get_width(), out.get_height()), uv = (float2(id) + .5) / size, px = 1. / float2(d.get_width(), d.get_height());
    float z = d.sample(sampler(filter::nearest), uv);
    if (z > .99999) {
        out.write(float4(1.), id);
        return;
    }
    const float R = .6;
    float3 p = viewPosition(d, uv, f, part);
    float3 a = viewPosition(d, uv + float2(px.x, 0.), f, part) - p, b = p - viewPosition(d, uv - float2(px.x, 0.), f, part);
    float3 c = viewPosition(d, uv - float2(0., px.y), f, part) - p, e = p - viewPosition(d, uv + float2(0., px.y), f, part);
    float3 n = normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(c.z) < abs(e.z) ? c : e));
    float j = fract(52.9829189 * fract(dot(float2(id), float2(.06711056, .00583715)))), o = 0.;
    float2 k = R * float2(f.projection[0][0], f.projection[1][1] * (part.y - part.x)) * .5 / -p.z;
    const int count = kLight ? 6 : 10;
    for (int i = 0; i < count; i++) {
        float r = (float(i) + j) / float(count), g = float(i) * 2.4 + j * 6.2832;
        float3 v = viewPosition(d, uv + float2(cos(g), sin(g)) * r * k, f, part) - p;
        float vv = dot(v, v), fall = max(0., 1. - vv / (R * R));
        o += fall * fall * max(0., (dot(v, n) - .02 * R) / sqrt(vv + 1e-3));
    }
    out.write(float4(clamp(1. - o / float(count) * 2.3, 0., 1.)), id);
}
kernel void contactSmooth(texture2d<float> t [[texture(0)]], depth2d<float> d [[texture(1)]], texture2d<float, access::write> out [[texture(2)]],
                          constant FrameUniforms& f [[buffer(0)]], constant float4& part [[buffer(1)]], constant uint& firstRow [[buffer(2)]],
                          uint2 id [[thread_position_in_grid]]) {
    id.y += firstRow;
    float2 px = 1. / float2(t.get_width(), t.get_height()), uv = (float2(id) + .5) * px;
    float z = viewPosition(d, uv, f, part).z, s = 0., w = 0.;
    for (int y = -1; y <= 1; y++)
        for (int x = -1; x <= 1; x++) {
            float2 u = uv + float2(x, y) * px * 1.6;
            float k = max(.02, 1. - abs(viewPosition(d, u, f, part).z - z) * 3.);
            s += t.sample(kLinear, u).r * k;
            w += k;
        }
    out.write(float4(s / w), id);
}

// Keeps colours true and rolls off only near the top; with headroom, light keeps climbing past paper white.
static float3 neutral(float3 c, float peak) {
    float start = .8 - .04, x = min3(c.r, c.g, c.b), o = x < .08 ? x - 6.25 * x * x : .04;
    c -= o;
    float p = max3(c.r, c.g, c.b);
    if (p < start) return c;
    float e = peak - start, n = peak - e * e / (p + e - start);
    c *= n / p;
    float g = 1. - 1. / (.15 / peak * (p - n) + 1.);
    return mix(c, float3(n), g);
}
fragment float4 gradeFragment(ScreenOut in [[stage_in]], constant GradeUniforms& g [[buffer(0)]], texture2d<float> scene [[texture(0)]],
                              texture2d<float> glow [[texture(1)]], texture2d<float> shade [[texture(2)]], texture2d<float> soft [[texture(3)]]) {
    float3 c = scene.sample(kLinear, in.uv).rgb;
    if (!(c.r + c.g + c.b >= 0.)) c = float3(0.);
    float2 px = 1. / float2(scene.get_width(), scene.get_height());
    if (fwidth(in.uv.x) < .99 * px.x) {  // drawn smaller than it is shown: bring the edges back
        float3 l = scene.sample(kLinear, in.uv - float2(px.x, 0.)).rgb, r = scene.sample(kLinear, in.uv + float2(px.x, 0.)).rgb;
        float3 u = scene.sample(kLinear, in.uv - float2(0., px.y)).rgb, d = scene.sample(kLinear, in.uv + float2(0., px.y)).rgb;
        c = clamp(c + (c - (l + r + u + d) * .25) * .7, min(c, min(min(l, r), min(u, d))), max(c, max(max(l, r), max(u, d))));
    }
    if (g.soften > 0.) c = mix(c, soft.sample(kLinear, in.uv).rgb, g.soften);
    float ao = mix(1., shade.sample(kLinear, in.uv).r, g.occlusion * (1. - g.soften));
    c *= mix(ao, 1., sstep(.8, 2.4, max3(c.r, c.g, c.b)));
    c += glow.sample(kLinear, in.uv).rgb * g.bloom;
    c *= 1. - g.vignette * sstep(.28, .85, length((in.uv - .5) * float2(1.05, 1.)));
    c = neutral(c * g.exposure, g.headroom) * g.gain;
    float strong = (max3(c.r, c.g, c.b) - min3(c.r, c.g, c.b)) / max(max3(c.r, c.g, c.b), 1e-3);  // muted colours gain the most
    c = max(mix(float3(dot(c, float3(.2126, .7152, .0722))), c, 1. + (g.saturation - 1.) * mix(1.5, .55, strong)), 0.);
    float3 low = pow(min(c, 1.), g.contrast) * (1. - g.lift) + g.lift;
    c = low + max(c - 1., 0.);
    c *= 1. - g.fade;
    if (g.span > 0.) return float4(sqrt(min(c / g.span, 1.)) + (kPlainEnd ? (h21(in.position.xy + fract(g.time) * 61.) - .5) / 700. : 0.), 1.);
    c += (h21(in.position.xy + fract(g.time) * 61.) - .5) / 400. * sqrt(max(c, .0004) * 4.);
    return float4(c, 1.);  // extended linear sRGB
}
/// The same picture at the size of the screen.
fragment float4 showFragment(ScreenOut in [[stage_in]], constant GradeUniforms& g [[buffer(0)]], texture2d<float> picture [[texture(0)]]) {
    float3 c = picture.read(uint2(in.position.xy)).rgb;
    c *= c * g.span;
    if (kPlainEnd) return float4(c, 1.);  // the small picture has its grain already
    c += (h21(in.position.xy + fract(g.time) * 61.) - .5) / 400. * sqrt(max(c, .0004) * 4.);
    return float4(c, 1.);
}
