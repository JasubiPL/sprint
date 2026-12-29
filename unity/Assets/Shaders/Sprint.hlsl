#ifndef SPRINT_INCLUDED
#define SPRINT_INCLUDED
// Luz, niebla y ruido compartidos. Las fórmulas siguen a los materiales de web/js para que el juego se vea igual.
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

TEXTURECUBE(_SprintEnv); SAMPLER(sampler_SprintEnv);
TEXTURE2D(_NoiseTex); SAMPLER(sampler_NoiseTex);
float4 _SprintSh[9];
float4 _SprintSun;        // xyz hacia el sol, w cuánto entorno
float4 _SprintSunColor;   // luz del sol ya dividida entre pi
float4 _SprintFogA, _SprintFogB;   // w: distancia, espesor
float4 _SprintFocus;      // auto del jugador
float _SprintEnvMips;

float3 Noise(float2 uv) { return SAMPLE_TEXTURE2D(_NoiseTex, sampler_NoiseTex, uv).rgb; }
float sq(float v) { return v * v; }
float Bell(float v, float w) { v /= w; return exp(-v * v); }
float Ign(float2 p) { return frac(52.9829189 * frac(dot(p, float2(.06711056, .00583715)))); }
float Hash(float seed)
{
    uint s = (uint)max(seed, 0) * 747796405u + 2891336453u;
    uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
    return ((w >> 22u) ^ w) * (1.0 / 4294967296.0);
}
float3 Grad3(float3 p) { float n = p.x * 157 + p.y * 311 + p.z * 73 + 9000; return float3(Hash(n), Hash(n + 1), Hash(n + 2)) * 2 - 1; }
// Ruido de gradiente de -1 a 1, parecido a mx_noise_float.
float Perlin(float3 p)
{
    float3 i = floor(p), f = p - i, u = f * f * f * (f * (f * 6 - 15) + 10);
    #define C(x,y,z) dot(Grad3(i + float3(x,y,z)), f - float3(x,y,z))
    float a = lerp(lerp(lerp(C(0,0,0), C(1,0,0), u.x), lerp(C(0,1,0), C(1,1,0), u.x), u.y), lerp(lerp(C(0,0,1), C(1,0,1), u.x), lerp(C(0,1,1), C(1,1,1), u.x), u.y), u.z);
    #undef C
    return a * 1.1;
}

struct Surf { float3 albedo; float rough; float metal; float3 emissive; float3 n; float ao; float coat; float coatRough; float alpha; };
Surf NewSurf(float3 n) { Surf s; s.albedo = 1; s.rough = 1; s.metal = 0; s.emissive = 0; s.n = n; s.ao = 1; s.coat = 0; s.coatRough = .025; s.alpha = 1; return s; }

// Los coeficientes ya vienen divididos entre pi.
float3 Irradiance(float3 n)
{
    return max(0, _SprintSh[0].rgb * .282095 + .488603 * (_SprintSh[1].rgb * n.y + _SprintSh[2].rgb * n.z + _SprintSh[3].rgb * n.x)
        + 1.092548 * (_SprintSh[4].rgb * n.x * n.y + _SprintSh[5].rgb * n.y * n.z + _SprintSh[7].rgb * n.x * n.z)
        + _SprintSh[6].rgb * .315392 * (3 * n.z * n.z - 1) + _SprintSh[8].rgb * .546274 * (n.x * n.x - n.y * n.y));
}
float3 Env(float3 r, float rough) { return SAMPLE_TEXTURECUBE_LOD(_SprintEnv, sampler_SprintEnv, r, rough * (_SprintEnvMips - 1)).rgb; }
float2 Dfg(float rough, float nv)
{
    float4 r = rough * float4(-1, -.0275, -.572, .022) + float4(1, .0425, 1.04, -.04);
    float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; return float2(-1.04, 1.04) * a + r.zw;
}
float Ggx(float nh, float nl, float nv, float rough)
{
    float a = max(rough * rough, .002), a2 = a * a, d = nh * nh * (a2 - 1) + 1;
    return a2 / (d * d) * .5 / max(nl * sqrt(nv * nv * (1 - a2) + a2) + nv * sqrt(nl * nl * (1 - a2) + a2), 1e-4);
}
float3 Shade(Surf s, float3 wp, float shadow)
{
    float3 v = normalize(_WorldSpaceCameraPos - wp), l = _SprintSun.xyz, h = normalize(v + l);
    float nl = saturate(dot(s.n, l)), nv = saturate(dot(s.n, v)) + 1e-4, nh = saturate(dot(s.n, h)), fr = pow(abs(1 - saturate(dot(v, h))), 5), rough = clamp(s.rough, .045, 1);
    float3 f0 = lerp(.04, s.albedo, s.metal), diff = s.albedo * (1 - s.metal), sun = _SprintSunColor.rgb * nl * shadow;
    float3 c = sun * (diff + (f0 + (1 - f0) * fr) * min(Ggx(nh, nl, nv, rough), 60));
    float2 ab = Dfg(rough, nv); float3 r = reflect(-v, s.n);
    float so = saturate(pow(abs(nv + s.ao), exp2(-16 * rough - 1)) - 1 + s.ao);
    c += (Irradiance(s.n) * diff * s.ao + Env(r, rough) * (f0 * ab.x + ab.y) * so) * _SprintSun.w;
    #ifdef SPRINT_COAT
    if (s.coat > 0)
    {
        float fc = .04 + .96 * pow(abs(1 - nv), 5); c *= 1 - fc * s.coat;
        c += s.coat * (Env(r, s.coatRough) * fc * so * _SprintSun.w + sun * (.04 + .96 * fr) * min(Ggx(nh, nl, nv, max(s.coatRough, .06)), 60));
    }
    #endif
    return c + s.emissive;
}
float3 Fog(float3 c, float3 wp)
{
    float3 d = wp - _WorldSpaceCameraPos; float len = length(d), s = dot(d / max(len, 1e-3), _SprintSun.xyz) * .5 + .5;
    return lerp(c, lerp(_SprintFogA.rgb, _SprintFogB.rgb, s * s * s), (1 - exp(-pow(len / _SprintFogA.w, 1.25))) * _SprintFogB.w);
}
float SunShadow(float3 wp)
{
    #if defined(_MAIN_LIGHT_SHADOWS) || defined(_MAIN_LIGHT_SHADOWS_CASCADE)
    return MainLightRealtimeShadow(TransformWorldToShadowCoord(wp));
    #else
    return 1;
    #endif
}
// Relieve sin tangentes: las deduce de cómo cambian la posición y las coordenadas en pantalla.
float3 Bump(float3 n, float3 wp, float2 uv, float3 map, float2 k)
{
    map = map * 2 - 1; map.xy *= k;
    float3 p0 = ddx(wp), p1 = ddy(wp); float2 u0 = ddx(uv), u1 = ddy(uv);
    float3 a = cross(p1, n), b = cross(n, p0), t = a * u0.x + b * u1.x, q = a * u0.y + b * u1.y; float m = max(dot(t, t), dot(q, q));
    m = m > 0 ? rsqrt(m) : 0; return normalize(t * map.x * m + q * map.y * m + n * map.z);
}
#endif
