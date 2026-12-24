// The flat layer: pictures, words, shades and lines, drawn straight over the finished picture.
#include "Common.h"
#include "ShaderTypes.h"

struct FlatOut {
    float4 position [[position]];
    float2 uv;
    float2 at [[center_no_perspective]];  // pixels from the middle
    float2 half_ [[flat]];
    float4 colour [[flat]];
    float4 colour2 [[flat]];
    float4 shape [[flat]];
    int kind [[flat]];
};
vertex FlatOut flatVertex(uint vid [[vertex_id]], uint iid [[instance_id]], constant FlatData* list [[buffer(0)]], constant float2& viewport [[buffer(1)]]) {
    constant FlatData& d = list[iid];
    float2 q = float2(vid & 1, vid >> 1), p = d.place.xy + q * d.place.zw;
    FlatOut o;
    o.position = float4(p.x / viewport.x * 2. - 1., 1. - p.y / viewport.y * 2., 0., 1.);
    o.uv = d.window.xy + q * d.window.zw;
    o.half_ = d.place.zw * .5;
    o.at = (q - .5) * d.place.zw;
    o.colour = d.colour;
    o.colour2 = d.colour2;
    o.shape = d.shape;
    o.kind = d.kind;
    return o;
}
constexpr sampler kEmpty(filter::linear, mip_filter::linear, address::clamp_to_zero);

fragment float4 flatFragment(FlatOut in [[stage_in]], texture2d<float> picture [[texture(0)]]) {
    float4 c = in.colour;
    if (in.kind == 0) {  // a picture, already multiplied by its opacity
        float4 t = picture.sample(kSharp, in.uv);
        return float4(t.rgb * c.rgb, t.a) * c.a;
    }
    if (in.kind == 4) {  // words: red is the letters, green the same out of focus. shape = how far the shadow falls, 1 for a sharp one
        float a = picture.sample(kEmpty, in.uv).r * c.a;
        float4 t = picture.sample(kEmpty, in.uv - in.shape.xy);
        float s = (in.shape.z > .5 ? t.r : t.g) * in.colour2.a;
        return float4(c.rgb * a + in.colour2.rgb * s * (1. - a), a + s * (1. - a));
    }
    if (in.kind == 5) {  // the silhouette of a picture, blurred: shape = level of detail, step between looks
        float a = 0.;
        for (int j = -2; j <= 2; j++)
            for (int i = -2; i <= 2; i++) a += picture.sample(kEmpty, in.uv + float2(i, j) * in.shape.yz, level(in.shape.x)).a * float((3 - abs(i)) * (3 - abs(j)));
        a = saturate(a / 81. * in.shape.w) * c.a;
        return float4(c.rgb * a, a);
    }
    if (in.kind == 6) {  // a line between shape.xy and shape.zw: colour2 = length of a dash with its gap, of the dash alone, width
        float2 a = in.shape.xy, d = in.shape.zw - a, p = in.at - a;
        float l = max(length(d), 1e-3), t = saturate(dot(p, d) / (l * l));
        float k = saturate(in.colour2.z * .5 + .5 - length(p - d * t));
        if (in.colour2.x > 0.) k *= saturate(in.colour2.y * .5 + .5 - abs(fmod(t * l, in.colour2.x) - in.colour2.y * .5));
        c.a *= k;
        return float4(c.rgb * c.a, c.a);
    }
    if (in.kind == 7) {  // four corners, in order, filled
        float2 q[4] = {in.shape.xy, in.shape.zw, in.colour2.xy, in.colour2.zw};
        float2 u = q[1] - q[0], v = q[2] - q[0];
        float turn = u.x * v.y - u.y * v.x > 0. ? 1. : -1.;
        for (int i = 0; i < 4; i++) {
            float2 e = q[(i + 1) & 3] - q[i], w = in.at - q[i];
            c.a *= saturate(turn * (e.x * w.y - e.y * w.x) / max(length(e), 1e-3) + .5);
        }
        return float4(c.rgb * c.a, c.a);
    }
    if (in.kind == 1) {  // a box with round corners: shape = corner radius, softness, inset, line width (0 is filled)
        float d = sdRB(in.at, in.half_ - in.shape.z, in.shape.x), soft = max(in.shape.y, .5);
        float k = sstep(soft, -soft, d);
        if (in.shape.w > 0.) k = saturate(.5 + in.shape.w * .5 - abs(d + in.shape.w * .5));
        c.a *= k;
    } else if (in.kind == 2) {  // from one colour to another along shape.xy, by way of the middle when shape.z is set
        float t = saturate(dot(in.uv, in.shape.xy));
        if (in.shape.z > 0.) t = 1. - abs(2. * t - 1.);
        c = mix(in.colour, in.colour2, t);
    } else {  // out from shape.xy, reaching the second colour at shape.zw
        c = mix(in.colour, in.colour2, sstep(0., 1., length((in.uv - in.shape.xy) / in.shape.zw)));
    }
    return float4(c.rgb * c.a, c.a);
}
