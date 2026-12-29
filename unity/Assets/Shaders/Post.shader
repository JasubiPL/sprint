// Acabado de imagen: resplandor, desenfoque de velocidad, tono ACES, viñeta y grano. Igual que buildPipe() en web/js/main.js.
Shader "Sprint/Post"
{
    HLSLINCLUDE
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
    #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
    float4 _PostA;   // desenfoque, destello, saturación, resplandor
    TEXTURE2D_X(_BloomTex);
    #define S(uv) SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_LinearClamp, uv).rgb
    ENDHLSL
    SubShader
    {
        ZTest Always ZWrite Off Cull Off
        Pass
        {
            Name "Bright"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment frag
            half4 frag(Varyings i) : SV_Target
            {
                float2 t = _BlitTexture_TexelSize.xy, uv = i.texcoord; float3 c = 0;
                [unroll] for (int y = -1; y <= 1; y += 2) [unroll] for (int x = -1; x <= 1; x += 2) { float3 k = clamp(S(uv + t * float2(x, y)), 0, 32); c += k / (1 + max(k.r, max(k.g, k.b)) * .1); }
                c *= .25; float l = dot(c, float3(.2126, .7152, .0722)); return half4(c * smoothstep(1.05, 1.06, l), 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "Down"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment frag
            half4 frag(Varyings i) : SV_Target { float2 t = _BlitTexture_TexelSize.xy, uv = i.texcoord; return half4(S(uv) * .5 + (S(uv + t * float2(1, 1)) + S(uv + t * float2(-1, 1)) + S(uv + t * float2(1, -1)) + S(uv + t * float2(-1, -1))) * .125, 1); }
            ENDHLSL
        }
        Pass
        {
            Name "Up" Blend One One
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment frag
            half4 frag(Varyings i) : SV_Target { float2 t = _BlitTexture_TexelSize.xy, uv = i.texcoord; return half4((S(uv + t * float2(-2, 0)) + S(uv + t * float2(2, 0)) + S(uv + t * float2(0, 2)) + S(uv + t * float2(0, -2)) + 2 * (S(uv + t) + S(uv - t) + S(uv + t * float2(1, -1)) + S(uv + t * float2(-1, 1)))) / 12, 1); }
            ENDHLSL
        }
        Pass
        {
            Name "Final"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment frag
            #pragma multi_compile_local_fragment _ SPEED_BLUR
            float3 Aces(float3 c)
            {
                c *= 1.02 / .6; c = mul(float3x3(.59719, .35458, .04823, .07600, .90834, .01566, .02840, .13383, .83777), c);
                c = (c * (c + .0245786) - .000090537) / (c * (.983729 * c + .4329510) + .238081);
                return saturate(mul(float3x3(1.60475, -.53108, -.07367, -.10208, 1.10813, -.00605, -.00327, -.07276, 1.07602), c));
            }
            half4 frag(Varyings i) : SV_Target
            {
                float2 uv = i.texcoord, px = i.positionCS.xy; float ign = frac(52.9829189 * frac(dot(px, float2(.06711056, .00583715)))); float3 c;
                #if defined(SPEED_BLUR)
                float2 d = uv - float2(.5, .53); float k = smoothstep(.2, .78, length(d * float2(1.25, 1))) * _PostA.x; c = 0;
                [unroll] for (int j = 0; j < 6; j++) c += S(uv - d * k * ((ign + j) / 6)); c /= 6;
                #else
                c = S(uv);
                #endif
                c += SAMPLE_TEXTURE2D_X(_BloomTex, sampler_LinearClamp, uv).rgb * _PostA.w;
                float3 x = LinearToSRGB(Aces(max(c, 0))); float l = dot(x, float3(.2126, .7152, .0722));
                float3 y = lerp(l, x, _PostA.z) * (smoothstep(.95, .3, length(uv - .5)) * .26 + .74), t = lerp(y, y * y * (3 - 2 * y), .18) + (ign - .5) * .012 + _PostA.y;
                return half4(SRGBToLinear(saturate(t)), 1);
            }
            ENDHLSL
        }
    }
}
