// Taller del menú: mezcla la foto con pintura negra y la blanca para dar cualquier color. Port de web/js/garage.js.
Shader "Sprint/Garage"
{
    Properties { _Ak("ak",2D)="black"{} _Aw("aw",2D)="black"{} _Bk("bk",2D)="black"{} _Bw("bw",2D)="black"{} _Lut("lut",2D)="black"{} _Ca("ca",Vector)=(1,1,1,1) _Cb("cb",Vector)=(1,1,1,1) _T("t",Float)=1 }
    SubShader
    {
        ZTest Always ZWrite Off Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
            TEXTURE2D(_Ak); TEXTURE2D(_Aw); TEXTURE2D(_Bk); TEXTURE2D(_Bw); TEXTURE2D(_Lut); float4 _Ca, _Cb; float _T;
            float3 Dec(float3 e) { float3 q = pow(min(e, .995), 2.4); return .8 * q / (1 - q); }
            #define F(t) Dec(SAMPLE_TEXTURE2D(t, sampler_LinearClamp, uv).rgb)
            half4 frag(Varyings i) : SV_Target
            {
                float2 uv = i.texcoord; float3 x = lerp(lerp(F(_Ak), F(_Aw), _Ca.rgb), lerp(F(_Bk), F(_Bw), _Cb.rgb), _T), e = pow(x / (x + .8), 1 / 2.4) * 31; float b = min(floor(e.b), 30);
                float2 q = float2((e.r + .5) / 1024, 1 - (e.g + .5) / 32);
                return half4(SRGBToLinear(lerp(SAMPLE_TEXTURE2D(_Lut, sampler_LinearClamp, q + float2(b / 32, 0)).rgb, SAMPLE_TEXTURE2D(_Lut, sampler_LinearClamp, q + float2((b + 1) / 32, 0)).rgb, e.b - b)), 1);
            }
            ENDHLSL
        }
    }
}
