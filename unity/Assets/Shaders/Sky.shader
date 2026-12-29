Shader "Sprint/Sky"
{
    Properties { _SkyTex("Cielo", 2D) = "black" {} _Top("Tope", Float) = 4 }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry+400" }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" } ZWrite Off Cull Off ZTest LEqual
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Sprint.hlsl"
            TEXTURE2D(_SkyTex); SAMPLER(sampler_SkyTex); float _Top;
            struct V { float4 pos : SV_POSITION; float3 d : TEXCOORD0; };
            V vert(float3 p : POSITION) { V o; o.d = p; o.pos = TransformWorldToHClip(_WorldSpaceCameraPos + p * 100);
                #if UNITY_REVERSED_Z
                o.pos.z = 1e-6 * o.pos.w;
                #else
                o.pos.z = o.pos.w * .999999;
                #endif
                return o; }
            half4 frag(V i) : SV_Target
            {
                float3 d = normalize(i.d); float a = atan2(d.z, d.x) / TWO_PI; a = a < 0 ? a + 1 : a;
                float el = asin(clamp(d.y, -1, 1)) * 57.29578, v = saturate((el + 8) / 98);
                // Gradientes sin el salto de 1 a 0, para que no aparezca una línea.
                float2 uv = float2(a, v), gx = ddx(uv), gy = ddy(uv); gx.x -= round(gx.x); gy.x -= round(gy.x);
                float3 c = SAMPLE_TEXTURE2D_GRAD(_SkyTex, sampler_SkyTex, uv, gx, gy).rgb;
                return half4(pow(max(c, 1e-4), 2.2) * _Top, 1);
            }
            ENDHLSL
        }
    }
}
