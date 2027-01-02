#include <metal_stdlib>
using namespace metal;

struct PostParams {
    float4 tint;        // rgb multiply, a = saturation
    float threshold;
    float bloom;
    float vignette;
    float contrast;
    float4 eye;         // w: clock
    float4 right;       // w: half width of the view at distance 1
    float4 up;          // w: half height
    float4 fwd;
    float4 box;         // min x, min z, max x, max z
    float4 fog;         // rgb, w = thickness
    float4 depth;       // projection terms
};

static float fog_hash(float2 p) { return fract(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
static float fog_noise(float2 p) {
    float2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(fog_hash(i), fog_hash(i + float2(1, 0)), f.x), mix(fog_hash(i + float2(0, 1)), fog_hash(i + float2(1, 1)), f.x), f.y);
}

/// Mist below the floor and beyond the room's edge. Nothing at floor level inside the room is ever touched.
static float3 misted(float3 c, float d, float2 uv, constant PostParams &p) {
    float2 n = float2(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0);
    float3 ray = p.fwd.xyz + p.right.xyz * (n.x * p.right.w) + p.up.xyz * (n.y * p.up.w);
    float z = p.depth.y / max(d + p.depth.x, 1e-6);
    bool nothing = d <= 1e-6 || z > 200.0 || z < 0.0;
    // Empty pixels look down onto a sea of mist far below.
    if (nothing) z = ray.y < -0.05 ? min(200.0, (-9.0 - p.eye.y) / ray.y) : 200.0;
    float3 w = p.eye.xyz + ray * z;
    float deep = smoothstep(0.35, 4.5, -w.y);
    float2 out2 = max(max(p.box.xy - w.xz, w.xz - p.box.zw), 0.0);
    float away = smoothstep(0.8, 15.0, length(out2));
    float k = nothing ? 1.0 : 1.0 - (1.0 - deep * 0.9) * (1.0 - away * 0.85);
    if (k < 0.004) return c;
    float t = p.eye.w;
    float m = fog_noise(w.xz * 0.16 + float2(t * 0.05, t * 0.03)) * 0.65 + fog_noise(w.xz * 0.45 - float2(t * 0.06, 0)) * 0.35;
    float3 mist = p.fog.rgb * (0.45 + 1.1 * m) * (1.0 - 0.55 * smoothstep(10.0, 30.0, length(out2)));
    return mix(c, mist, k * p.fog.w);
}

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
                           depth2d<float, access::read> depth [[texture(3)]],
                           constant PostParams &p [[buffer(0)]],
                           device float4 *probe [[buffer(1)]],
                           uint2 gid [[thread_position_in_grid]]) {
    if (gid.x >= dst.get_width() || gid.y >= dst.get_height()) return;
    // The depth in the middle of the picture goes back to the game, which knows how far away that must be.
    if (p.depth.w > 0.0 && gid.x == dst.get_width() / 2 && gid.y == dst.get_height() / 2) probe[0] = float4(depth.read(gid), 1, 0, 0);
    constexpr sampler s(filter::linear, address::clamp_to_edge);
    float2 uv = (float2(gid) + 0.5) / float2(dst.get_width(), dst.get_height());
    float4 base = src.read(gid);
    if (p.fog.w > 0.0) base.rgb = misted(base.rgb, depth.read(gid), uv, p);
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
