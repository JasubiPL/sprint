// Todo el escenario. Cada clase (K_*) es un material de la web: world.js, airscene.js, landscapes.js y sierra.js.
Shader "Sprint/World"
{
    Properties
    {
        _MainTex("Textura", 2D) = "white" {}
        _P0("P0", Vector) = (1,1,1,1) _P1("P1", Vector) = (0,0,0,0) _P2("P2", Vector) = (0,0,0,0)
        _RunA("RunA", Vector) = (0,0,0,0) _RunB("RunB", Vector) = (0,0,0,0) _KerbA("KerbA", Vector) = (0,0,0,0) _KerbB("KerbB", Vector) = (0,0,0,0)
        _Holo("Holo", Vector) = (.01,.62,1.15,0) _Tint("Tint", Vector) = (0,0,0,0)
        _Cover("Clima", Float) = 0 _Snow("Nieve", Float) = 0 _Water("Agua", Float) = 0
        [HideInInspector] _Src("Src", Float) = 1 [HideInInspector] _Dst("Dst", Float) = 0 [HideInInspector] _ZWrite("ZWrite", Float) = 1 [HideInInspector] _Cull("Cull", Float) = 2 [HideInInspector] _Off("Off", Float) = 0
    }
    HLSLINCLUDE
    #include "Sprint.hlsl"
    TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
    TEXTURE2D(_AsphaltTex); SAMPLER(sampler_AsphaltTex); TEXTURE2D(_AsphaltNTex); SAMPLER(sampler_AsphaltNTex);
    TEXTURE2D(_GrassTex); SAMPLER(sampler_GrassTex); TEXTURE2D(_ConcreteTex); SAMPLER(sampler_ConcreteTex);
    CBUFFER_START(UnityPerMaterial)
    float4 _P0, _P1, _P2, _RunA, _RunB, _KerbA, _KerbB, _Holo, _Tint; float _Cover, _Snow, _Water, _Src, _Dst, _ZWrite, _Cull, _Off;
    CBUFFER_END
    float _Excite;
    #define CONC(uv) SAMPLE_TEXTURE2D(_ConcreteTex, sampler_ConcreteTex, uv).r
    #define GRASS(uv) SAMPLE_TEXTURE2D(_GrassTex, sampler_GrassTex, uv).rgb
    #define ASPH(uv) SAMPLE_TEXTURE2D(_AsphaltTex, sampler_AsphaltTex, uv).r
    #define MAIN(uv) SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv)

    #if defined(UNITY_INSTANCING_ENABLED)
    UNITY_INSTANCING_BUFFER_START(Props)
        UNITY_DEFINE_INSTANCED_PROP(float4, _I0) UNITY_DEFINE_INSTANCED_PROP(float4, _I1) UNITY_DEFINE_INSTANCED_PROP(float4, _I2)
    UNITY_INSTANCING_BUFFER_END(Props)
    #define I0 UNITY_ACCESS_INSTANCED_PROP(Props, _I0)
    #define I1 UNITY_ACCESS_INSTANCED_PROP(Props, _I1)
    #define I2 UNITY_ACCESS_INSTANCED_PROP(Props, _I2)
    #else
    #define I0 float4(1, 1, 1, 1)
    #define I1 float4(1, 1, 1, 1)
    #define I2 float4(1, 1, 1, 1)
    #endif

    struct Vin { float3 p : POSITION; float4 n : NORMAL; float4 c : COLOR; float2 uv : TEXCOORD0; float2 x : TEXCOORD1; float4 m : TEXCOORD2; UNITY_VERTEX_INPUT_INSTANCE_ID };
    struct Vout { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; float3 c : TEXCOORD3; float4 m : TEXCOORD4; float3 lp : TEXCOORD5; float3 on : TEXCOORD6; UNITY_VERTEX_INPUT_INSTANCE_ID };

    // Movimiento por vértice: público, banderas y hojas.
    void Place(inout Vin v, inout Vout o)
    {
        float3 p = v.p; o.c = v.c.rgb * v.c.rgb; o.m = float4(v.m.xy, v.m.z * 16, 0); o.uv = v.uv; o.lp = p; o.on = v.n.xyz;
        #if defined(K_CROWD)
            float4 cl = I0, sk = I1; float pt = v.x.x, a = cl.w, b = sk.w;
            o.c = lerp(lerp(cl.rgb, sk.rgb, step(.5, pt)), lerp(I2.rgb, float3(.045, .06, .1), step(2.5, pt)), step(1.5, pt));
            float3 at = TransformObjectToWorld(p); float near = exp(-length(at - _SprintFocus.xyz) / 34);
            float ex = saturate(max(_Excite, near * .95) * smoothstep(0, .55, b + _Excite * .5 + near * .45));
            float j = abs(sin(_Time.y * (a * 3 + 5) + a * 40)), up = v.x.y * ex * (sin(_Time.y * 7 + a * 60) * .12 + .85);
            p += float3(sin(_Time.y * 1.3 + a * 50) * .02, j * ex * .16 + up * .95, 0);
        #elif defined(K_FLAG)
            float u = v.uv.x, w = sin(u * 7 - _Time.y * 8 + p.x * .7) * u * .2; p += float3(0, w * .3 - u * u * .12, -w); o.c = I0.rgb;
        #elif defined(K_TREE)
            p.x += sin(_Time.y * 1.4 + p.x * .3) * .035 * saturate(p.y / 6); o.m.x = v.x.x; o.c = I0.rgb;
        #elif defined(K_ROAD) || defined(K_RUN) || defined(K_KERB) || defined(K_FENCE)
            o.m.xy = v.x;
        #elif defined(K_TIRE) || defined(K_BAR) || defined(K_BALLOON)
            o.c = I0.rgb;
        #endif
        o.wp = TransformObjectToWorld(p); o.n = TransformObjectToWorldNormal(v.n.xyz); o.pos = TransformWorldToHClip(o.wp);
    }

    // Lo que el clima deja sobre el asfalto: charcos con luz de la calle, escarcha o arena.
    void Ground(inout Surf s, float2 p, float main)
    {
        float ax = abs(p.x);
        if (_Cover == 1)
        {
            float pud = smoothstep(.34, .60, Noise(p / float2(26, 88)).r * .85 + Noise(p / float2(7, 19)).g * .15), at = abs(frac(p.y / 31) - .5) * 31;
            s.albedo *= float3(.80, .86, 1.05) * (.42 - pud * .26); s.rough = lerp(.30, .05, pud);
            float3 hue = lerp(float3(.05, .55, .95), float3(.95, .10, .60), step(.5, frac(p.y / 62))); float streak = smoothstep(.34, .66, Noise(float2(p.x / 30, p.y / 420)).r);
            s.emissive += float3(1, .74, .46) * Bell(at, 9) * .030 + hue * Bell(ax / 8 - 1, .55) * streak * (pud * .7 + .3) * .11;
        }
        else if (_Cover == 2)
        {
            float f = smoothstep(.44, .70, Noise(p / float2(11, 37)).r * .62 + Noise(p / 2.7).g * .3 + pow(ax / 8, 3) * (main ? .17 : .05)) * (main ? smoothstep(.8, 5, ax) * .65 + .35 : 1);
            s.albedo = lerp(s.albedo * float3(.66, .80, 1), float3(.60, .70, .80), f * .82); s.rough = lerp(s.rough, .34, f);
        }
        else if (_Cover == 3)
        {
            float f = smoothstep(.46, .74, Noise(p / float2(14, 41)).r * .6 + Noise(p / 1.9).g * .26 + pow(ax / 8, 3) * (main ? .2 : .06)) * (main ? smoothstep(.8, 5.5, ax) * .75 + .25 : 1);
            s.albedo = lerp(s.albedo, float3(.52, .27, .12), f * .85); s.rough = lerp(s.rough, .95, f);
        }
    }
    float3 Waves(float3 n, float3 wp, float2 p)
    {
        float t = _Time.y, far = smoothstep(60, 700, length(wp - _WorldSpaceCameraPos));
        float3 m = (SAMPLE_TEXTURE2D(_AsphaltNTex, sampler_AsphaltNTex, p / 37 + t * float2(.008, .011)).rgb + SAMPLE_TEXTURE2D(_AsphaltNTex, sampler_AsphaltNTex, p / 13 - t * float2(.021, .013)).rgb) * .5 * 2 - 1;
        return normalize(float3(m.x * (.55 - far * .42), 1, -m.y * (.55 - far * .42)));
    }

    // Devuelve el color final. unlit: 1 si no lleva luz del sol.
    void Paint(Vout i, inout Surf s, inout float unlit, inout float fogless)
    {
        float3 wp = i.wp, P = float3(wp.x, wp.y, -wp.z), N = float3(s.n.x, s.n.y, -s.n.z); float2 uv = i.uv, q = P.xz; float t = _Time.y, dist = length(wp - _WorldSpaceCameraPos);
        #if defined(K_ROAD)
            float2 a = uv / 2.7; float g = ASPH(a) * .62 + ASPH(a * .29 + .37) * .38, mac = Noise(uv / float2(38, 71)).r, str = Noise(float2(uv.x / 5.5, uv.y / 170)).b, dd = uv.x - i.m.x;
            float rub = min(.86, Bell(dd, 2.1) * .42 + Bell(abs(dd) - .8, .42) * .25 + smoothstep(.5, .78, str) * .38), patchy = smoothstep(.57, .6, Noise(float2(uv.x / 90 + .2, uv.y / 260)).r) * .1;
            s.albedo = lerp(float3(.99, 1, 1.02) * g * (mac * .5 + .5) * (1 - patchy), float3(.028, .027, .028), rub); s.rough = clamp(.9 - rub * .3 - g * .14 + (mac - .5) * .2, .42, 1);
            Ground(s, uv, 1); s.n = Bump(s.n, wp, uv, SAMPLE_TEXTURE2D(_AsphaltNTex, sampler_AsphaltNTex, a).rgb, .38 * (_Cover == 1 ? .35 : 1));
        #elif defined(K_RUN)
            float2 a = uv / 2.7; float g = ASPH(a) * .62 + ASPH(a * .29 + .37) * .38, wear = smoothstep(.45, .7, Noise(uv / float2(7, 9)).g) * .55;
            s.albedo = lerp(lerp(_RunA.rgb, _RunB.rgb, step(.5, frac(i.m.y / 16))) * (g * 2.6 + .45), .1 * (g + .8), wear); s.rough = .72;
            Ground(s, uv, 0); s.n = Bump(s.n, wp, uv, SAMPLE_TEXTURE2D(_AsphaltNTex, sampler_AsphaltNTex, a).rgb, .3 * (_Cover == 1 ? .35 : 1));
        #elif defined(K_KERB)
            s.albedo = lerp(_KerbA.rgb, _KerbB.rgb, step(.5, frac(i.m.y / 4))) * (CONC(uv / 3) * 1.2 + .25) * (1 - smoothstep(.45, .75, Noise(float2(uv.x / 4, uv.y / 120)).b) * .62) * (Noise(uv / float2(2.4, 5)).g * .6 + .68); s.rough = .62;
        #elif defined(K_FENCE)
            s.albedo = float3(.42, .44, .45); s.metal = .6; s.rough = .5; s.alpha = MAIN(float2(uv.y, i.lp.y) * 3.2).a * .8;
        #elif defined(K_WALL)
            float d = Noise(float2((q.x + q.y) / 6, P.y / 3)).g, w = Noise(float2(P.y / 1.6, (q.x + q.y) / 48)).b;
            s.albedo = MAIN(uv).rgb * (1 - smoothstep(.9, -.1, P.y) * .5) * (d * .5 + .74) * (1 - smoothstep(.55, .8, w) * .45); s.rough = .5;
        #elif defined(K_PAINT)
            float a = ASPH(q / 4.2); s.albedo = i.c * (a * .5 + .72); s.alpha = smoothstep(.26, .44, Noise(q / 3.1).g + a * .18) * .94; s.rough = .55;
        #elif defined(K_TIRE)
            s.albedo = i.c * (Noise((q + P.y) / 2).g * .8 + .6); s.rough = .82;
        #elif defined(K_CROWD)
            s.albedo = i.c; s.rough = .85;
        #elif defined(K_FLAG)
            s.albedo = i.c; s.rough = .8;
        #elif defined(K_STRUCT)
            s.albedo = i.c * (CONC(uv / 3.6) * 1.05 + .36) * (Noise(uv / float2(5, 9)).g * .35 + .83) * (1 - smoothstep(1.6, -.1, P.y) * .28); s.rough = i.m.x; s.metal = i.m.y; s.emissive = i.c * i.m.z;
        #elif defined(K_SOLID)
            s.albedo = i.c; s.rough = i.m.x; s.metal = i.m.y; s.emissive = i.c * i.m.z; unlit = step(.5, i.m.z);
        #elif defined(K_LAMP)
            s.albedo = 0; s.emissive = _Tint.rgb; unlit = 1;
        #elif defined(K_SCREEN)
            s.emissive = MAIN(uv).rgb * 1.5; unlit = 1;
        #elif defined(K_STD)
            float4 m = MAIN(uv); s.albedo = m.rgb * _P0.rgb * (_P2.z > 0 ? i.c : 1); s.rough = _P0.w; s.metal = _P1.x; clip(m.a - _P1.y); s.alpha = m.a; s.emissive = m.rgb * _P1.z;
        #elif defined(K_PINE)
            float4 m = MAIN(uv); clip(m.a - .46); s.albedo = m.rgb * _P0.rgb; s.n = normalize(float3(s.n.x * .3, 1, s.n.z * .3));
        #elif defined(K_TREE)
            float4 lf = MAIN(uv); float tr = i.m.x; clip(max(lf.a, tr) - .42); s.albedo = lerp(lf.rgb * i.c * 1.35, float3(.075, .05, .035), tr); s.rough = .9; s.emissive = lf.rgb * float3(1, .8, .35) * (1 - tr) * .05;
            if (_Snow > 0) s.albedo = lerp(s.albedo, float3(.72, .80, .90), smoothstep(-.1, .55, i.on.y) * (1 - tr) * (Noise(uv * 3).g * .5 + .55));
        #elif defined(K_GRASS)
            float m = Noise(q / 130).r, m2 = Noise(q / 31).g, far = smoothstep(20, 140, length(wp - _SprintFocus.xyz)), st = smoothstep(-.12, .12, sin(P.x * .55)) * .16 + .92;
            s.albedo = lerp(GRASS(q / 2.6), GRASS(q / 17) * 1.05, far * .6 + .2) * lerp(float3(.85, .95, .72), float3(1.5, 1.28, .78), smoothstep(.4, .66, m * .6 + m2 * .4)) * st * 1.25;
        #elif defined(K_HILLS)
            float k = Noise(q / 24).g, f = smoothstep(.42, .52, Noise(q / 260).r * .6 + Noise(q / 63).g * .4); s.albedo = lerp(float3(.105, .135, .036) * (k + .6), float3(.022, .052, .018) * (k * 1.5 + .35), f);
        // ---------- terrenos
        #elif defined(K_GROUND_LAGO)
            float k = Noise(q / 150).r * .6 + Noise(q / 33).g * .4, c = CONC(float2((q.x + q.y) / 9, P.y / 9)), layer = Noise(float2(P.y / 17, (q.x + q.y) / 210)).r;
            float3 grass = lerp(GRASS(q / 3), GRASS(q / 23), .6) * lerp(float3(.8, .92, .66), float3(1.5, 1.24, .74), smoothstep(.4, .66, k)) * 1.2, wood = float3(.03, .06, .02) * (Noise(q / 19).g * 1.4 + .5);
            float3 soil = lerp(grass, wood, smoothstep(.5, .62, k) * max(smoothstep(-4, -14, P.y), smoothstep(6, 20, P.y))), rock = lerp(float3(.25, .19, .14), float3(.42, .35, .28), layer) * (c * 1.1 + .45);
            s.albedo = lerp(lerp(soil, rock, smoothstep(.9, .72, N.y + (k - .5) * .14)), float3(.34, .29, .21) * (c + .5), smoothstep(_Water + 5, _Water + .8, P.y) * .85);
        #elif defined(K_GROUND_NEON)
            float c = CONC(q / 7), wet = smoothstep(.4, .62, Noise(q / 41).r); float2 k = abs(frac(q / 66) - .5) * 66; float st = smoothstep(27.5, 28.5, max(k.x, k.y)), far = smoothstep(900, 200, dist);
            s.albedo = lerp(float3(.052, .050, .060), float3(.016, .016, .021), st) * (c * 1.2 + .35); s.rough = lerp(.62, .14, wet * .8);
            float lx = Bell((frac(P.x / 22) - .5) * 22, 5), lz = Bell((frac(P.z / 22) - .5) * 22, 5); s.emissive = float3(1, .56, .24) * st * (lx * smoothstep(27.5, 31, k.y) + lz * smoothstep(27.5, 31, k.x)) * .12 * (far * .7 + .3);
        #elif defined(K_GROUND_GLACIAR)
            float k = Noise(q / 120).r * .6 + Noise(q / 27).g * .4, wind = Noise(float2((q.x + q.y) / 9, (q.x - q.y) / 70)).g, layer = Noise(float2(P.y / 23, (q.x + q.y) / 230)).r, c = CONC(float2((q.x + q.y) / 10, P.y / 10));
            float3 snow = lerp(float3(.60, .71, .84), float3(.88, .90, .93), smoothstep(.32, .62, k)) * (wind * .16 + .90), ice = lerp(float3(.07, .28, .46), float3(.42, .66, .80), saturate(layer * 1.3 - .15)) * (c * .9 + .55), rock = float3(.10, .115, .14) * (c + .5);
            float high = smoothstep(45, 120, P.y), steep = smoothstep(.86, .66, N.y + (k - .5) * .16); s.albedo = lerp(snow, lerp(ice, rock, high * .85), steep); s.rough = lerp(.92, .34, steep * (1 - high)); s.emissive = float3(.008, .045, .075) * steep * (1 - high) * (layer + .2);
        #elif defined(K_GROUND_DESIERTO)
            float k = Noise(q / 170).r * .6 + Noise(q / 37).g * .4, near = smoothstep(160, 20, dist), rip = sin((q.x * .82 + q.y * .57) * 3.4 + Noise(q / 23).r * 26) * .5 + .5, l = Noise(float2(P.y / 17, (q.x + q.y) / 250)).r, c = CONC(float2((q.x + q.y) / 10, P.y / 10));
            float3 sand = lerp(float3(.56, .285, .125), float3(.80, .49, .255), smoothstep(.32, .66, k)) * (rip * near * .20 + .9) * (CONC(q / 5) * .3 + .85), rock = lerp(float3(.25, .07, .03), float3(.60, .26, .12), smoothstep(.3, .7, l)) * (c + .5);
            s.albedo = lerp(lerp(lerp(sand, rock, smoothstep(.88, .70, N.y + (k - .5) * .12)), float3(.13, .17, .045), smoothstep(_Water + 9, _Water + 3, P.y) * smoothstep(.45, .6, k) * .75), float3(.30, .20, .12), smoothstep(_Water + 5, _Water + 1, P.y) * .8);
        #elif defined(K_WATER_LAGO) || defined(K_WATER_DESIERTO)
            #ifdef K_WATER_LAGO
            float3 wa = float3(.012, .05, .058), wb = float3(.02, .075, .085);
            #else
            float3 wa = float3(.015, .13, .13), wb = float3(.03, .20, .18);
            #endif
            s.albedo = lerp(wa, wb, Noise(q / 190).r); s.rough = .09; s.n = Waves(s.n, wp, q);
        #elif defined(K_WATER_GLACIAR)
            float2 w = q + (float2(SAMPLE_TEXTURE2D_LOD(_NoiseTex, sampler_NoiseTex, q / 130, 4).r, SAMPLE_TEXTURE2D_LOD(_NoiseTex, sampler_NoiseTex, q / 110 + .4, 4).g) - .5) * 60;
            #define CRACK(k) (min(abs(abs(frac(w / k) - .5).x - .5), abs(abs(frac(w / k + float2(.37, .61) + floor(w.y / k) * .31) - .5).y - .5)) * k)
            float a = CRACK(46), b = CRACK(15), snow = smoothstep(.45, .66, Noise(q / 70).r * .6 + Noise(q / 19).g * .4), open = smoothstep(1.5, .7, a), ln = smoothstep(.22, .05, b) * .55;
            s.albedo = lerp(lerp(lerp(float3(.16, .40, .55), float3(.34, .58, .70), Noise(q / 33).b), float3(.78, .85, .92), max(snow, smoothstep(4, 1.6, a) * .6)), float3(.010, .05, .09), max(open, ln)); s.rough = lerp(lerp(.16, .8, snow), .05, open);
        // ---------- objetos de cada ambiente
        #elif defined(K_CONE)
            s.albedo = lerp(float3(.82, .81, .78), float3(.62, .03, .03), step(.5, frac(uv.y * 3))); s.rough = .6;
        #elif defined(K_PINNACLE)
            s.albedo = lerp(lerp(float3(.24, .18, .13), float3(.44, .36, .28), Noise(float2(P.y / 21, (q.x + q.y) / 160)).r) * (CONC(float2((q.x + q.y) / 8, P.y / 8)) * 1.1 + .45), float3(.05, .08, .025), smoothstep(.6, .85, N.y)); s.rough = .95;
        #elif defined(K_BALLOON)
            s.albedo = lerp(i.c, float3(.8, .78, .72), step(.5, frac(uv.x * 8))); s.rough = .75;
        #elif defined(K_ICE)
            float l = Noise(float2(P.y / 26, (q.x + q.y) / 190)).r, c = CONC(float2((q.x + q.y) / 11, P.y / 11)), up = smoothstep(.42, .72, N.y);
            s.albedo = lerp(lerp(float3(.10, .34, .52), float3(.48, .70, .82), saturate(l * 1.25 - .12)) * (c * .8 + .6), float3(.80, .86, .93), up); s.rough = lerp(.24, .85, up); s.emissive = float3(.012, .055, .085) * (l + .3) * smoothstep(.7, .3, N.y);
        #elif defined(K_CRYSTAL)
            s.albedo = lerp(float3(.10, .42, .62), float3(.62, .86, .95), uv.y); s.emissive = float3(.02, .16, .24) * ((1 - uv.y) * .8 + .2); s.rough = .12; s.n = normalize(cross(ddy(wp), ddx(wp))); s.n *= sign(dot(s.n, _WorldSpaceCameraPos - wp));
        #elif defined(K_REDROCK)
            float l = Noise(float2(P.y / 19, (q.x + q.y) / 260)).r, fine = Noise(float2(P.y / 5, (q.x - q.y) / 120)).g, c = CONC(float2((q.x + q.y) / 13, P.y / 13));
            s.albedo = lerp(lerp(float3(.27, .075, .032), float3(.60, .255, .115), smoothstep(.3, .7, l)), float3(.74, .47, .29), smoothstep(.58, .72, fine) * .5) * (c + .48) * lerp(1, 1.15, smoothstep(.6, .9, N.y)); s.rough = .95;
        #elif defined(K_STONE)
            s.albedo = float3(.66, .44, .25) * (CONC(float2((q.x + q.y) / 7, P.y / 7)) * 1.1 + .38) * (step(.06, frac(P.y / 1.9)) * .35 + .65); s.rough = .95;
        #elif defined(K_CACTUS)
            s.albedo = lerp(float3(.05, .115, .035), float3(.13, .21, .07), sin(atan2(i.lp.x, -i.lp.z) * 12) * .5 + .5); s.rough = .8;
        #elif defined(K_TOWER)
            float4 I = I0; float3 tone = I1.rgb, g3 = i.lp; float side = smoothstep(.5, .4, abs(N.y)), u = abs(N.x) > .5 ? P.z : P.x; float2 cell = float2(u / lerp(2.2, 3.9, frac(I.x * .37)), P.y / 3.6), id = floor(cell), f = frac(cell);
            float key = id.x * 17 + id.y * 131 + floor(I.x * 7) + round(N.x) * 37 + round(N.z) * 53 + 40000, fl = Hash(id.y * 3 + floor(I.x * 11) + 5000), on = step(lerp(.74, .42, step(.62, fl)), Hash(key));
            float pane = smoothstep(.10, .16, f.x) * smoothstep(.90, .84, f.x) * smoothstep(.20, .26, f.y) * smoothstep(.86, .80, f.y), crisp = smoothstep(520, 170, dist), blind = Hash(key + 77) * .75;
            float inner = lerp(1, .28, step(f.y, .42) * step(.5, Hash(key + 31))) * lerp(1, .45, step(1 - blind * blind, f.y)), sh = floor(u / 9), shop = smoothstep(4.6, 4.2, P.y) * step(.4, P.y) * step(.35, Hash(sh + floor(I.x * 5) + 900)) * step(.06, frac(u / 9));
            float3 warm = lerp(float3(1, .66, .34), float3(.62, .80, 1), step(.55, frac(I.y * 7.3))); float lit = lerp(.19, on * pane, crisp) * lerp(1, inner, crisp) * (lerp(.55, Hash(key + 9), crisp) * 1.1 + .25);
            float ex = abs(abs(g3.x) - .5), ez = abs(abs(g3.z) - .5), corner = step(max(ex, ez), .012), crown = step(I.z * .5 - g3.y * I.z, 1.1) * side, neon = step(.62, I.y);
            s.albedo = lerp(float3(.018, .019, .026), lerp(float3(.030, .032, .042), float3(.010, .014, .022), pane), side); s.rough = lerp(.75, .16, pane * side); s.metal = .1;
            s.emissive = warm * lit * side * .85 + lerp(float3(1, .72, .42), tone, step(.5, frac(sh * .37 + I.y))) * shop * side * .8 + tone * neon * (crown + corner * side) * 2.6 + float3(.9, .5, .25) * side * exp(-max(P.y, 0) / 9) * .05;
        #elif defined(K_SIGN)
            float row = I0.x; s.emissive = MAIN(float2(uv.x, (uv.y + 9 - row) / 10)).rgb * (sin(t * (row * 1.7 + 2) + row * 9) * .12 + 1.75); unlit = 1; fogless = 1;
        #elif defined(K_BAR)
            s.emissive = i.c * 2.6; unlit = 1; fogless = 1;
        #elif defined(K_BLIMP)
            s.albedo = float3(.10, .10, .13); s.rough = .4; s.emissive = lerp(float3(.05, 1.1, 1.7), float3(1.8, .15, .8), step(.5, frac(i.lp.x / 9 + t * .35))) * step(abs(i.lp.y), 1.35) * step(abs(i.lp.x), 14) * 1.5;
        #elif defined(K_TRAFFIC)
            float d = uv.x, v = uv.y, lane = floor(d / 4.3), off = (frac(d / 4.3) - .5) * 4.3, dir = step(0, d) * 2 - 1, y = v + t * dir * (Hash(lane + 40) * 9 + 15), car = floor(y / 19), here = step(.42, Hash(car * 31 + lane * 7 + 20000)), w = (frac(y / 19) - .5) * 19;
            float dotl = Bell(abs(off) - .75, .28), spill = Bell(off, 1.5) * smoothstep(0, 1.5, -w * dir) * smoothstep(9, 1.5, -w * dir); s.rough = .22;
            s.albedo = float3(.018, .018, .023) + step(.47, abs(frac(d / 4.3) - .5)) * step(.5, frac(v / 9)) * .25;
            s.emissive = lerp(float3(1, .05, .03), float3(1, .92, .75), step(d, 0)) * here * (dotl * Bell(w, .7) * 7 + spill * .35) + float3(1, .56, .24) * Bell(abs(d) - 23, 4) * Bell((frac(v / 26) - .5) * 26, 6) * .25;
        // ---------- luz de los vuelos
        #elif defined(K_ARROWS)
            float d = abs(uv.x), v = frac((uv.y + d * 4.2) / 8 - t * 1.5), c = step(v, .22) * step(d, .62) + step(.94, d); s.emissive = _Holo.rgb * 1.5; s.alpha = c * smoothstep(-46, -20, uv.y) * .75; unlit = 1;
        #elif defined(K_HOLO)
            float d = abs(uv.x), u = uv.y, a = 68, rail = smoothstep(.955, .97, d), lane = step(abs(d - .62), .008) * step(frac(u / 14), .5), arrow = step(frac((u + d * 9) / 26 - t * 1.1), .16) * step(d, .42), grid = step(.95, frac(u / 7)) * .35 + step(.965, frac(uv.x * 8)) * .3;
            s.emissive = lerp(_Holo.rgb, float3(1.5, .62, .05), smoothstep(_P0.x - 420, _P0.x - 300, u)); s.alpha = rail * .95 + lane * .5 + arrow * .5 + grid * .22 + .03; s.alpha *= smoothstep(1100, 380, dist) * smoothstep(4, 16, dist) * smoothstep(a, a + 26, u); unlit = 1; fogless = 1;
        #elif defined(K_BEACON)
            s.emissive = _Holo.rgb * (sin(t * 3 + P.x * .05) * .4 + 1.1); unlit = 1; fogless = 1;
        #elif defined(K_RING)
            s.emissive = _Tint.rgb * (_Tint.w * 3 + 1.7); unlit = 1; fogless = 1;
        #elif defined(K_FILM)
            float r = length(uv - .5) * 2; s.emissive = _Tint.rgb; s.alpha = smoothstep(.72, 1, r) * .28 + step(abs(frac(r * 3 - t * .7) - .5), .03) * .16 + _Tint.w * (_Holo.w > 0 ? .10 : .35); unlit = 1; fogless = 1;
        #elif defined(K_LABEL)
            float4 m = MAIN(uv); s.emissive = m.rgb; s.alpha = m.a; unlit = 1; fogless = 1;
        #elif defined(K_PORTAL)
            float2 c = uv - float2(0, 4); float n = Perlin(float3(uv * .32, t * .9)), l = length(c); s.emissive = _Tint.rgb; s.alpha = clamp(smoothstep(.35, 0, abs(n)) * .3 + step(abs(frac(l * .34 - t * .9) - .5), .035) * .35 + l / 26, 0, .7); unlit = 1; fogless = 1;
        #elif defined(K_PERSON)
            s.albedo = MAIN(uv).rgb; s.rough = .85;
        #endif
    }
    ENDHLSL
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Name "Forward" Tags { "LightMode" = "UniversalForward" }
            Blend [_Src] [_Dst], One One ZWrite [_ZWrite] Cull [_Cull] Offset [_Off], [_Off]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_local K_ROAD K_RUN K_KERB K_FENCE K_WALL K_PAINT K_TIRE K_CROWD K_FLAG K_STRUCT K_SOLID K_LAMP K_SCREEN K_STD K_PINE K_TREE K_GRASS K_HILLS K_GROUND_LAGO K_GROUND_NEON K_GROUND_GLACIAR K_GROUND_DESIERTO K_WATER_LAGO K_WATER_DESIERTO K_WATER_GLACIAR K_CONE K_PINNACLE K_BALLOON K_ICE K_CRYSTAL K_REDROCK K_STONE K_CACTUS K_TOWER K_SIGN K_BAR K_BLIMP K_TRAFFIC K_ARROWS K_HOLO K_BEACON K_RING K_FILM K_LABEL K_PORTAL K_PERSON
            Vout vert(Vin v) { Vout o = (Vout)0; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o); Place(v, o); return o; }
            half4 frag(Vout i, bool face : SV_IsFrontFace) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i); float3 n = normalize(i.n);
                #if defined(K_HILLS)
                n = n.y < 0 ? -n : n;
                #elif !defined(K_TREE)
                n = face ? n : -n;
                #endif
                Surf s = NewSurf(n); float unlit = 0, fogless = 0; Paint(i, s, unlit, fogless);
                float3 c = unlit > .5 ? s.emissive : Shade(s, i.wp, SunShadow(i.wp + n * .03));
                if (fogless < .5) c = Fog(c, i.wp);
                return half4(min(c, 60), s.alpha);
            }
            ENDHLSL
        }
        Pass
        {
            Name "Shadow" Tags { "LightMode" = "ShadowCaster" } ZWrite On ColorMask 0 Cull Off
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_local K_SOLID K_STD K_TREE K_CROWD
            float3 _LightDirection;
            Vout vert(Vin v)
            {
                Vout o = (Vout)0; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o); Place(v, o);
                o.pos = TransformWorldToHClip(ApplyShadowBias(o.wp, o.n, _LightDirection));
                #if UNITY_REVERSED_Z
                o.pos.z = min(o.pos.z, UNITY_NEAR_CLIP_VALUE);
                #else
                o.pos.z = max(o.pos.z, UNITY_NEAR_CLIP_VALUE);
                #endif
                return o;
            }
            half4 frag(Vout i) : SV_Target
            {
                #if defined(K_TREE)
                clip(max(MAIN(i.uv).a, i.m.x) - .42);
                #elif defined(K_STD)
                clip(MAIN(i.uv).a - max(_P1.y, .01));
                #endif
                return 0;
            }
            ENDHLSL
        }
    }
}
