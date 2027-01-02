#include <metal_stdlib>
using namespace metal;

struct PostParams {
    float4 tint;        // rgb multiply, a = saturation
    float threshold;
    float bloom;
    float vignette;
    float contrast;
};

/// Downsamples the frame and keeps only what is bright enough to glow.
kernel void post_bright(texture2d<float, access::sample> src [[texture(0)]],
                        texture2d<float, access::write> dst [[texture(1)]],
                        constant PostParams &p [[buffer(0)]],
                        uint2 gid [[thread_position_in_grid]]) {
    if (gid.x >= dst.get_width() || gid.y >= dst.get_height()) return;
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 size = float2(dst.get_width(), dst.get_height());
    float2 uv = (float2(gid) + 0.5) / size;
    float2 o = 0.25 / size;
    float3 c = 0;
    c += src.sample(s, uv + float2(-o.x, -o.y)).rgb;
    c += src.sample(s, uv + float2( o.x, -o.y)).rgb;
    c += src.sample(s, uv + float2(-o.x,  o.y)).rgb;
    c += src.sample(s, uv + float2( o.x,  o.y)).rgb;
    c = min(c * 0.25, 4.0);
    float l = max(c.r, max(c.g, c.b));
    // Pale stone and polished steel can be bright without being lights. Fire, lava and magic are bright and coloured.
    float sat = l > 0.001 ? 1.0 - min(c.r, min(c.g, c.b)) / l : 0.0;
    float k = smoothstep(p.threshold, p.threshold + 0.35, l) * mix(0.25, 1.0, smoothstep(0.25, 0.6, sat));
    dst.write(float4(c * k, 1), gid);
}

/// Adds the blurred glow, then grades: tint, saturation, soft contrast, vignette.
kernel void post_composite(texture2d<float, access::read> src [[texture(0)]],
                           texture2d<float, access::sample> glow [[texture(1)]],
                           texture2d<float, access::write> dst [[texture(2)]],
                           constant PostParams &p [[buffer(0)]],
                           uint2 gid [[thread_position_in_grid]]) {
    if (gid.x >= dst.get_width() || gid.y >= dst.get_height()) return;
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 uv = (float2(gid) + 0.5) / float2(dst.get_width(), dst.get_height());
    float4 base = src.read(gid);
    float3 g = p.bloom > 0.0 ? glow.sample(s, uv).rgb * p.bloom : float3(0.0);
    float3 c = base.rgb + g * (1.0 - saturate(base.rgb) * 0.6);
    c *= p.tint.rgb;
    float l = dot(c, float3(0.2126, 0.7152, 0.0722));
    c = max(mix(float3(l), c, p.tint.a), 0.0);
    c = mix(c, c * c * (3.0 - 2.0 * saturate(c)), p.contrast);
    float2 d = uv - 0.5;
    c *= 1.0 - p.vignette * smoothstep(0.12, 0.6, dot(d, d) * 1.6);
    dst.write(float4(c, 1), gid);
}
