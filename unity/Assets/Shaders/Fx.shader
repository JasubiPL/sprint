// Humo, chispas, marcas, estelas, llamas, sombra de contacto, rines en giro y clima.
Shader "Sprint/Fx"
{
    Properties { _Power("Potencia", Float) = 1 _Tone("Color", Vector) = (1,1,1,1) _Box("Caja", Vector) = (46,30,46,0) _Vel("Velocidad", Vector) = (0,-1,0,0) _Size("Tamaño", Vector) = (.01,.5,0,0)
        [HideInInspector] _Src("Src", Float) = 5 [HideInInspector] _Dst("Dst", Float) = 10 [HideInInspector] _Off("Off", Float) = 0 }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" } Blend [_Src] [_Dst], One One ZWrite Off Cull Off Offset [_Off], [_Off]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_local F_SMOKE F_SPARK F_SKID F_TRAIL F_JET F_JETDISC F_BLOB F_RIM F_RAIN F_SNOW F_DUST
            #include "Sprint.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _Tone, _Box, _Vel, _Size; float _Power, _Src, _Dst, _Off;
            CBUFFER_END
            struct Vin { float3 p : POSITION; float3 n : NORMAL; float4 c : COLOR; float2 uv : TEXCOORD0; float4 r : TEXCOORD1; };
            struct Vout { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; float4 c : TEXCOORD1; float2 uv : TEXCOORD2; float3 n : TEXCOORD3; };
            Vout vert(Vin v)
            {
                Vout o; o.c = v.c; o.uv = v.uv; o.n = TransformObjectToWorldNormal(v.n);
                #if defined(F_RAIN) || defined(F_SNOW) || defined(F_DUST)
                float w = v.r.w, t = _Time.y; float3 cam = _WorldSpaceCameraPos, at = (frac(v.r.xyz + (_Vel.xyz * (w * .5 + .75) * t - cam) / _Box.xyz) - .5) * _Box.xyz, right = UNITY_MATRIX_V[0].xyz;
                #if defined(F_RAIN)
                float3 up = normalize(_Vel.xyz);
                #else
                float3 up = UNITY_MATRIX_V[1].xyz;
                #endif
                #if defined(F_SNOW)
                float3 sway = float3(sin(t * 1.7 + w * 40), 0, cos(t * 1.3 + v.r.x * 40)) * .35;
                #else
                float3 sway = 0;
                #endif
                float k = w * .8 + .6, d = length(at); o.wp = cam + at + sway + right * (v.p.x * _Size.x * k) + up * (v.p.y * _Size.y * k); o.c = float4(_Tone.rgb, _Tone.a * smoothstep(.8, 3, d) * smoothstep(_Box.x * .5, _Box.x * .3, d));
                #else
                o.wp = TransformObjectToWorld(v.p);
                #endif
                o.pos = TransformWorldToHClip(o.wp); return o;
            }
            half4 frag(Vout i) : SV_Target
            {
                float4 c = i.c; float2 uv = i.uv; float r = length(uv - .5) * 2; bool fog = false;
                #if defined(F_SMOKE)
                c.a *= (1 - smoothstep(0, 1, r)) * (Noise(uv * .11 + i.wp.xz * .013).g * .9 + .5); fog = true;
                #elif defined(F_SPARK)
                c = float4(i.c.rgb * 7, 1);
                #elif defined(F_SKID)
                c = float4(.02, .02, .02, i.c.a * (smoothstep(.25, .6, Noise(i.wp.xz / 1.7).g) * .5 + .5)); fog = true;
                #elif defined(F_TRAIL)
                c = float4(_Tone.rgb, i.c.a);
                #elif defined(F_JET)
                float rim = abs(dot(normalize(i.n), normalize(_WorldSpaceCameraPos - i.wp))); c = float4(lerp(float3(.05, .35, 1.6), float3(2.6, 2.2, 1.9), smoothstep(.55, 1, uv.y)) * _Power, pow(max(uv.y, 0), 1.6) * (rim * .8 + .2) * saturate(_Power));
                #elif defined(F_JETDISC)
                c = float4(float3(3.2, 1.5, .55) * _Power, smoothstep(1, .2, r));
                #elif defined(F_BLOB)
                float2 q = abs(uv - .5) * 2; c = float4(.004, .004, .006, (1 - smoothstep(0, 1, length(max(q - float2(.56, .74), 0) / float2(.44, .26)))) * .62);
                #elif defined(F_RIM)
                Surf s = NewSurf(normalize(i.n)); s.albedo = lerp(.02, .075, smoothstep(.25, .3, r) * (1 - smoothstep(.3, .95, r) * .6)) + .12 * smoothstep(.93, .96, r); s.metal = .7; s.rough = .45; c = float4(Shade(s, i.wp, 1), _Power * .78); clip(1 - r);
                #elif defined(F_RAIN)
                c.a *= 1 - abs(uv.y * 2 - 1);
                #else
                c.a *= smoothstep(1, .3, r);
                #endif
                if (fog) c.rgb = Fog(c.rgb, i.wp);
                return half4(c.rgb, saturate(c.a));
            }
            ENDHLSL
        }
    }
}
