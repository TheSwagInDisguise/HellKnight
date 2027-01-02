#include <metal_stdlib>
#include <RealityKit/RealityKit.h>
using namespace metal;

// Surfaces that move by themselves. They run on RealityKit's own clock, so nothing on a visible model is ever changed.

static float2 hash2(float2 p) {
    p = float2(dot(p, float2(127.1, 311.7)), dot(p, float2(269.5, 183.3)));
    return fract(sin(p) * 43758.5453);
}

static float noise(float2 p) {
    float2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash2(i).x, b = hash2(i + float2(1, 0)).x, c = hash2(i + float2(0, 1)).x, d = hash2(i + float2(1, 1)).x;
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

/// Distance to the nearest edge between drifting plates.
static float plates(float2 p, float t) {
    float2 i = floor(p), f = fract(p), near = 0, off = 0;
    float best = 8.0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        float2 g = float2(x, y), o = 0.5 + 0.38 * sin(t + 6.2831 * hash2(i + g));
        float2 r = g + o - f;
        float d = dot(r, r);
        if (d < best) { best = d; near = r; off = g; }
    }
    best = 8.0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        float2 g = off + float2(x, y), o = 0.5 + 0.38 * sin(t + 6.2831 * hash2(i + g));
        float2 r = g + o - f;
        if (dot(near - r, near - r) > 0.0001) best = min(best, dot(0.5 * (near + r), normalize(r - near)));
    }
    return best;
}

/// Lava and its kin. Everything hangs on the world position, so neighbouring cells join without a seam.
/// custom parameter: rgb of the heat, w = how much of the pool is open.
[[visible]] void lava_surface(realitykit::surface_parameters params) {
    float3 w = params.geometry().world_position();
    float3 n = params.geometry().normal();
    float t = params.uniforms().time();
    float4 heat = params.uniforms().custom_parameter();
    bool falls = abs(n.y) < 0.5;
    // Pools creep to one side; falls pour down.
    float2 p = falls ? float2((w.x + w.z) * 1.1, w.y * 0.55 + t * 0.85) : w.xz + float2(t * 0.045, t * 0.03);
    float2 bend = float2(noise(p * 1.7 + t * 0.07), noise(p * 1.7 + 9.3 - t * 0.06)) - 0.5;
    float edge = plates(p * 0.95 + bend * 0.75, t * 0.16);
    float swell = noise(p * 0.55 + float2(-t * 0.05, t * 0.04));
    float width = mix(0.05, 0.20, smoothstep(0.35, 0.8, swell)) * heat.w;
    float crack = 1.0 - smoothstep(width * 0.25, width, edge);
    float halo = exp(-edge * 9.0) * 0.30;
    float pulse = 0.88 + 0.12 * sin(t * 1.3 + swell * 9.0);
    float grain = noise(p * 9.0) * 0.6 + noise(p * 21.0) * 0.4;
    float3 hot = mix(heat.rgb * 0.55, heat.rgb + 0.10, crack);
    params.surface().set_base_color(half3(heat.rgb * 0.02 + 0.014 + 0.022 * grain));
    params.surface().set_roughness(half(0.85));
    params.surface().set_metallic(half(0.0));
    params.surface().set_emissive_color(half3(hot * (crack * 0.95 + halo) * pulse));
}

/// A tongue of fire on an upright card. custom parameter: rgb.
[[visible]] void flame_surface(realitykit::surface_parameters params) {
    float3 m = params.geometry().model_position();
    float3 w = params.geometry().world_position();
    float4x4 to = params.uniforms().model_to_world();
    float t = params.uniforms().time() + dot(to[3].xz, float2(1.7, 2.9));
    float3 tint = params.uniforms().custom_parameter().rgb;
    float y = m.y + 0.5, x = m.x * 2.0;
    float sway = (noise(float2(t * 1.1, 3.0)) - 0.5) * 0.5 * y * y;
    float lick = (noise(float2(x * 2.2 + 7.0, y * 2.6 - t * 2.4)) - 0.5) * 0.8 * y;
    float half_w = 0.62 * sqrt(saturate(y * 5.0)) * pow(saturate(1.0 - y), 0.75);
    float tall = 0.80 + 0.20 * noise(float2(t * 1.9, 11.0));
    float d = abs(x - sway - lick) / max(0.02, half_w * tall);
    float body = 1.0 - smoothstep(0.55, 1.0, d);
    float core = 1.0 - smoothstep(0.10, 0.62, d + y * 0.55);
    float a = body * smoothstep(0.0, 0.06, y) * (1.0 - smoothstep(tall * 0.72, tall, y));
    params.surface().set_emissive_color(half3(mix(tint * 0.85, tint + float3(0.45, 0.38, 0.22), core)));
    params.surface().set_opacity(half(saturate(a * (0.55 + 0.45 * core) * 1.3)));
    (void)w;
}

/// A body burning away from the feet up, or coming together as it arrives. How far along it is arrives through the model's
/// transform: the body is squashed by up to 3%, too little to see, and no material has to change while it is drawn.
/// custom parameter: rgb of the burning edge.
[[visible]] void dissolve_surface(realitykit::surface_parameters params) {
    constexpr sampler s(address::repeat, filter::linear, mip_filter::linear);
    float4x4 m = params.uniforms().model_to_world();
    float side = length(float3(m[0].x, m[1].x, m[2].x)), tall = length(float3(m[0].y, m[1].y, m[2].y));
    float gone = saturate((1.0 - tall / max(side, 1e-5)) / 0.03);
    float2 uv = params.geometry().uv0();
    uv.y = 1.0 - uv.y;
    float3 w = params.geometry().world_position() - m[3].xyz;
    float n = noise(w.xy * 5.0 + w.z * 3.1) * 0.6 + noise(w.zy * 13.0 + w.x * 7.0) * 0.4;
    float left = n * 0.75 + saturate(w.y / 2.4) * 0.25 - gone * 1.05;
    if (gone > 0.002 && left < 0.0) discard_fragment();
    float edge = gone > 0.002 ? 1.0 - smoothstep(0.0, 0.11, left) : 0.0;
    half3 base = params.textures().base_color().sample(s, uv).rgb;
    half3 glow = params.textures().emissive_color().sample(s, uv).rgb;
    params.surface().set_base_color(base * half(1.0 - 0.7 * edge));
    params.surface().set_roughness(half(0.8));
    params.surface().set_metallic(half(0.0));
    params.surface().set_emissive_color(glow + half3(params.uniforms().custom_parameter().rgb * edge * 1.6));
}
