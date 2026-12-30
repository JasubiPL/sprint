#ifndef SPRINT_WRAP
#define SPRINT_WRAP
// Vinilo: una hoja cuadrada proyectada sobre la carrocería, sin UV en el modelo. Mitad de arriba: el auto visto desde arriba, con el
// frente a la derecha. Abajo, el lado izquierdo (frente a la izquierda) y el lado derecho (frente a la derecha), como se ven parado junto a él.
TEXTURE2D(_WrapTex); SAMPLER(sampler_WrapTex);
// p: posición en el auto (x al costado, y altura, z al frente). lo y size: caja de la pintura. En las alas, más anchas que el auto, el dibujo
// se repite en espejo.
float4 WrapAt(float3 p, float3 n, float3 lo, float3 size)
{
    float3 k = (p - lo) / max(size, 1e-3), a = abs(n); k = float3(1 - abs(1 - frac(k.x * .5) * 2), saturate(k.yz)); bool left = p.x < 0; float y = clamp(k.y, .01, .99) * .25;
    float2 side = float2(left ? 1 - k.z : k.z, left ? .25 + y : y), top = float2(k.z, .5 + clamp(1 - k.x, .005, .995) * .5);
    // El frente y la cola siguen a la vista de arriba: una franja del cofre baja por la defensa.
    return lerp(SAMPLE_TEXTURE2D(_WrapTex, sampler_WrapTex, top), SAMPLE_TEXTURE2D(_WrapTex, sampler_WrapTex, side), smoothstep(-.06, .06, a.x - max(a.y, a.z) * .85));
}
#endif
