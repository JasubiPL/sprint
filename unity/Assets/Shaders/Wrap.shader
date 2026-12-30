// Vinilo del auto visto desde la cámara de la foto del taller: color en rgb y cuánto cubre en a. Lo que no es pintura solo tapa.
Shader "Sprint/Wrap"
{
    Properties { _WrapTex("vinilo", 2D) = "black" {} _WrapLo("caja", Vector) = (0,0,0,0) _WrapSize("tamaño", Vector) = (1,1,1,0) _Node("pieza", Vector) = (0,0,0,0) _On("pintura", Float) = 0 }
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Cull Off ZWrite On ZTest LEqual
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Wrap.hlsl"
            float4 _WrapLo, _WrapSize, _Node; float _On; float4x4 _WrapVP;
            struct Vin { float3 p : POSITION; float4 n : NORMAL; };
            struct Vout { float4 pos : SV_POSITION; float3 p : TEXCOORD0; float3 n : TEXCOORD1; };
            Vout vert(Vin v) { Vout o; o.p = v.p + _Node.xyz; o.n = v.n.xyz; o.pos = mul(_WrapVP, float4(o.p, 1)); return o; }
            half4 frag(Vout i) : SV_Target { if (_On < .5) return 0; return WrapAt(i.p, normalize(i.n), _WrapLo.xyz, _WrapSize.xyz); }
            ENDHLSL
        }
    }
}
