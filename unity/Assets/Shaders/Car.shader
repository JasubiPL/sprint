// Pintura, cristal, luces y resto del auto o la nave. Port de web/js/cars.js y hologram.js.
Shader "Sprint/Car"
{
    Properties
    {
        _Color("Color", Vector) = (1,0,0,1) _Paint("metal, rugosidad, barniz, su rugosidad", Vector) = (.42,.3,1,.025)
        _Lights("faro, calavera, freno", Vector) = (1,1,0,0) _Sweep("barrido, fase, entra, cerca", Vector) = (-1,0,0,1)
        _WrapTex("vinilo", 2D) = "black" {} _WrapLo("caja del vinilo", Vector) = (0,0,0,0) _WrapSize("tamaño", Vector) = (1,1,1,0) _Node("pieza", Vector) = (0,0,0,0)
        [HideInInspector] _Src("Src", Float) = 1 [HideInInspector] _Dst("Dst", Float) = 0 [HideInInspector] _ZWrite("ZWrite", Float) = 1
    }
    HLSLINCLUDE
    #define SPRINT_COAT
    #include "Sprint.hlsl"
    #include "Wrap.hlsl"
    CBUFFER_START(UnityPerMaterial)
    float4 _Color, _Paint, _Lights, _Sweep, _WrapLo, _WrapSize, _Node; float4x4 _Inv; float _Src, _Dst, _ZWrite;
    CBUFFER_END
    struct Vin { float3 p : POSITION; float4 n : NORMAL; float4 c : COLOR; float4 m : TEXCOORD0; float4 e : TEXCOORD1; };
    struct Vout { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; float4 n : TEXCOORD1; float3 c : TEXCOORD2; float3 m : TEXCOORD3; float3 e : TEXCOORD4;
        #if defined(WRAP)
        float3 o : TEXCOORD5; float3 on : TEXCOORD6;
        #endif
    };
    Vout Place(Vin v)
    {
        Vout o; o.wp = TransformObjectToWorld(v.p); o.pos = TransformWorldToHClip(o.wp); o.n = float4(TransformObjectToWorldNormal(v.n.xyz), v.n.w); o.c = v.c.rgb * v.c.rgb; o.m = float3(v.m.xy, v.m.z * 3); o.e = v.e.rgb * v.e.rgb * 9;
        #if defined(WRAP)
        o.o = v.p + _Node.xyz; o.on = v.n.xyz;
        #endif
        return o;
    }
    // Barrido holográfico: retira el auto o descubre la nave. Devuelve el brillo de la proyección.
    float3 Morph(float3 wp, float rim, float2 px)
    {
        float3 u = mul(_Inv, float4(wp, 1)).xyz, p = float3(-u.z, u.y, -u.x);
        float field = (p.x + .265) * .096 + abs(p.z) * .082 + (p.y + .45) * .045 + (Perlin(p * 9) * .5 + .5) * .19, in_ = _Sweep.z, delta = field - (_Sweep.x + in_ * .024);
        clip(in_ > .5 ? -delta : delta);
        float3 cell = p * 19, id = floor(cell); float n = id.x * 157 + id.y * 311 + id.z * 73 + 5000; float3 jit = (float3(Hash(n), Hash(n + 1.7), Hash(n + 3.1)) - .5) * .42;
        float dots = step(length(frac(cell) - .5 - jit), .25), edge = step(abs(delta), .014); clip(max(Ign(px) - _Sweep.y * .46, max(dots, edge) - .5));
        return float3(.005, .51, 1) * (dots * 3.3 + rim * 2.3 + edge * 6 + .05);
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" } Blend [_Src] [_Dst], One One ZWrite [_ZWrite]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex Place
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_local C_PAINT C_GLASS C_LENS C_LIGHT C_TRIM
            #pragma multi_compile_local _ MORPH
            #pragma multi_compile_local _ WRAP
            half4 frag(Vout i) : SV_Target
            {
                float3 n = normalize(i.n.xyz), v = normalize(_WorldSpaceCameraPos - i.wp); float nv = saturate(dot(n, v)), ao = i.n.w; Surf s = NewSurf(n); s.ao = ao;
                clip(_Sweep.w - Ign(i.pos.xy + 17));
                #if defined(C_PAINT)
                float3 base = _Color.rgb;
                #if defined(WRAP)
                float4 w = WrapAt(i.o, normalize(i.on), _WrapLo.xyz, _WrapSize.xyz); base = lerp(base, w.rgb, w.a);
                #endif
                s.albedo = lerp(base * .62, base * 1.12, pow(max(nv, 1e-3), 1.3)) * (ao * .5 + .5); s.metal = _Paint.x; s.rough = _Paint.y; s.coat = _Paint.z; s.coatRough = _Paint.w;
                #elif defined(C_GLASS)
                s.albedo = float3(.004, .006, .009); s.rough = .04; s.ao = ao * .5 + .5; s.coat = 1; s.coatRough = .01;
                #elif defined(C_LENS)
                s.albedo = float3(.74, .81, .87); s.rough = .03; s.alpha = .16;
                #elif defined(C_LIGHT)
                float g = i.m.z, l1 = saturate(1 - abs(g - 1) * 2), l2 = saturate(1 - abs(g - 2) * 2), l3 = saturate(1 - abs(g - 3) * 2);
                s.albedo = i.c; s.rough = max(i.m.x, .12); s.metal = i.m.y; s.ao = 1; s.emissive = i.e * (l1 * _Lights.x + l2 * (_Lights.y + _Lights.z * 3.2)) + float3(5, .05, .02) * (l3 + l2 * .35) * _Lights.z;
                #else
                s.albedo = i.c * (ao * .55 + .45); s.rough = i.m.x; s.metal = i.m.y;
                #endif
                #if defined(MORPH)
                float3 glow = Morph(i.wp, pow(1 - nv, 3), i.pos.xy); s.albedo = lerp(s.albedo, float3(.002, .012, .02), _Sweep.y); s.emissive = lerp(s.emissive, glow, _Sweep.y);
                #endif
                return half4(min(Fog(Shade(s, i.wp, SunShadow(i.wp + n * .02)), i.wp), 60), s.alpha);
            }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode" = "ShadowCaster" } ZWrite On ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            float3 _LightDirection;
            float4 vert(Vin v) : SV_POSITION
            {
                float4 o = TransformWorldToHClip(ApplyShadowBias(TransformObjectToWorld(v.p), TransformObjectToWorldNormal(v.n.xyz), _LightDirection));
                #if UNITY_REVERSED_Z
                o.z = min(o.z, UNITY_NEAR_CLIP_VALUE);
                #else
                o.z = max(o.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return o;
            }
            half4 frag() : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
