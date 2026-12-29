using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace Sprint
{
    // Humo, chispas, marcas de llanta, estelas y clima. Port de web/js/effects.js y themes.js.
    public sealed class Effects
    {
        struct Puff { public Vector3 P, V; public float S, Life, D, O, R, C; }
        struct Spark { public Vector3 P, V; public float Life, D; }
        struct Mark { public Vector3 A, B; public Vector2 At; public float Al; }
        const int N = 160, S = 90, K = 1800;
        readonly Puff[] puffs = new Puff[N]; readonly Spark[] sparks = new Spark[S]; readonly Dictionary<int, Mark> last = new Dictionary<int, Mark>(); int pi, si, ki;
        readonly Vector3[] pv = new Vector3[N * 4], sv = new Vector3[S * 2], kv = new Vector3[K * 4]; readonly Color[] pc = new Color[N * 4], sc = new Color[S * 2], kc = new Color[K * 4];
        readonly Mesh pm, sm, km; readonly GameObject root; readonly Renderer pr, sr; readonly List<Object> owned = new List<Object>(); readonly Track track; bool dirty;

        public static Material Mat(string kw, bool add, int queue) { var m = new Material(Shader.Find("Sprint/Fx")) { name = kw, hideFlags = HideFlags.DontSave }; m.EnableKeyword(kw); if (add) m.SetFloat("_Dst", 1); m.renderQueue = queue; return m; }
        Renderer Add(string n, Mesh m, Material mat) { owned.Add(m); owned.Add(mat); var g = new GameObject(n); g.transform.SetParent(root.transform, false); g.AddComponent<MeshFilter>().sharedMesh = m; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = mat; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; return r; }
        static int[] Quads(int n) { var t = new int[n * 6]; for (int i = 0; i < n; i++) { int o = i * 6, b = i * 4; t[o] = b; t[o + 1] = b + 1; t[o + 2] = b + 2; t[o + 3] = b; t[o + 4] = b + 2; t[o + 5] = b + 3; } return t; }
        static Mesh Dyn(string n) { var m = new Mesh { name = n, hideFlags = HideFlags.DontSave }; m.MarkDynamic(); return m; }
        static readonly Bounds All = new Bounds(Vector3.zero, Vector3.one * 2e4f);

        public Effects(Track t, string weather)
        {
            track = t; root = new GameObject("Effects");
            var uv = new Vector2[N * 4]; for (int i = 0; i < N; i++) { uv[i * 4 + 1] = Vector2.right; uv[i * 4 + 2] = Vector2.one; uv[i * 4 + 3] = Vector2.up; }
            pm = Dyn("smoke"); pm.vertices = pv; pm.uv = uv; pm.colors = pc; pm.triangles = Quads(N); pm.bounds = All; pr = Add("smoke", pm, Mat("F_SMOKE", false, 3006));
            sm = Dyn("sparks"); sm.vertices = sv; sm.colors = sc; var ix = new int[S * 2]; for (int i = 0; i < ix.Length; i++) ix[i] = i; sm.SetIndices(ix, MeshTopology.Lines, 0); sm.bounds = All; sr = Add("sparks", sm, Mat("F_SPARK", true, 3006));
            km = Dyn("skids"); km.vertices = kv; km.colors = kc; km.triangles = Quads(K); km.bounds = All; var k = Mat("F_SKID", false, 2920); k.SetFloat("_Off", -4); Add("skids", km, k); Weather(weather);
        }
        void Weather(string kind)
        {
            int n; Vector3 box, v; float w, h; Color c;
            switch (kind)
            {
                case "rain": n = 1000; box = new Vector3(46, 30, 46); v = new Vector3(3, -26, -1); w = .011f; h = .55f; c = new Color(.55f, .65f, .9f, .30f); break;
                case "snow": n = 900; box = new Vector3(52, 30, 52); v = new Vector3(-2.2f, -2.4f, -1.2f); w = h = .035f; c = new Color(.95f, .98f, 1.05f, .8f); break;
                case "dust": n = 420; box = new Vector3(60, 16, 60); v = new Vector3(-7, -.15f, -2.5f); w = h = .03f; c = new Color(1, .78f, .52f, .42f); break;
                default: return;
            }
            var P = new Vector3[n * 4]; var U = new Vector2[n * 4]; var R = new Vector4[n * 4]; var rnd = new System.Random(7); float F() => (float)rnd.NextDouble();
            for (int i = 0; i < n; i++) { var r = new Vector4(F(), F(), F(), F()); for (int j = 0; j < 4; j++) { var q = new Vector2(j is 1 or 2 ? 1 : 0, j > 1 ? 1 : 0); U[i * 4 + j] = q; P[i * 4 + j] = q - Vector2.one * .5f; R[i * 4 + j] = r; } }
            var m = Dyn("weather"); m.vertices = P; m.uv = U; m.SetUVs(1, R); m.triangles = Quads(n); m.bounds = All; var mat = Mat("F_" + kind.ToUpperInvariant(), false, 3008);
            mat.SetVector("_Box", box); mat.SetVector("_Vel", v); mat.SetVector("_Size", new Vector4(w, h)); mat.SetVector("_Tone", c); Add("weather", m, mat);
        }

        static float Rn(float k) => (Random.value - .5f) * k;
        public void Smoke(Vector3 p, float vx, float vy, float o) => puffs[pi = (pi + 1) % N] = new Puff { P = p, V = new Vector3(vx + Rn(1.4f), .5f + Random.value * .9f, vy + Rn(1.4f)), S = .35f + Random.value * .25f, Life = 1, D = .9f + Random.value * .6f, O = o, R = Random.value * 6.28f, C = .62f + Random.value * .1f };
        public void Sparks(Vector3 p, float vx, float vy) => sparks[si = (si + 1) % S] = new Spark { P = p, V = new Vector3(vx + Rn(7), 1 + Random.value * 4, vy + Rn(7)), Life = 1, D = 1.6f + Random.value * 2 };
        public void Skid(int key, float x, float y, float w, float h, float al)
        {
            if (al <= .02f) { last.Remove(key); return; }
            var n = new Vector3(-Mathf.Sin(h), 0, Mathf.Cos(h)) * w; var p = new Vector3(x, 0, y); var c = new Mark { A = p + n, B = p - n, At = new Vector2(x, y), Al = al };
            if (last.TryGetValue(key, out var l))
            {
                float d = (l.At - c.At).sqrMagnitude; if (d < .12f) return;
                if (d < 9)
                {
                    ki = (ki + 1) % K; int o = ki * 4; Vector3 G(Vector3 q) { q.y = (float)track.Elevation(q.x, q.z) + .009f; return q; }
                    kv[o] = G(l.A); kv[o + 1] = G(l.B); kv[o + 2] = G(c.B); kv[o + 3] = G(c.A); kc[o] = kc[o + 1] = new Color(0, 0, 0, l.Al); kc[o + 2] = kc[o + 3] = new Color(0, 0, 0, al); dirty = true;
                }
            }
            last[key] = c;
        }
        public void Update(float dt, Transform cam)
        {
            bool any = false; Vector3 rt = cam.right, up = cam.up;
            for (int i = 0; i < N; i++)
            {
                ref var p = ref puffs[i]; int o = i * 4; if (p.Life <= 0) { pv[o] = pv[o + 1] = pv[o + 2] = pv[o + 3] = Vector3.zero; continue; }
                any = true; p.Life -= dt * p.D; p.P += p.V * dt; float k = Mathf.Exp(-dt * 1.6f); p.V.x *= k; p.V.z *= k; p.S += dt * 1.7f; p.R += dt * .5f;
                float c = Mathf.Cos(p.R) * p.S, s = Mathf.Sin(p.R) * p.S, al = Mathf.Max(0, p.Life) * p.O * Mathf.Min(1, (1 - p.Life) * 8); var a = rt * c + up * s; var b = up * c - rt * s;
                pv[o] = p.P - a - b; pv[o + 1] = p.P + a - b; pv[o + 2] = p.P + a + b; pv[o + 3] = p.P - a + b; pc[o] = pc[o + 1] = pc[o + 2] = pc[o + 3] = new Color(p.C * 1.05f, p.C * .95f, p.C * .86f, al);
            }
            pr.enabled = any; if (any) { pm.SetVertices(pv); pm.SetColors(pc); } any = false;
            for (int i = 0; i < S; i++)
            {
                ref var p = ref sparks[i]; int o = i * 2; if (p.Life <= 0) { sv[o] = sv[o + 1] = Vector3.zero; continue; }
                any = true; p.Life -= dt * p.D; p.V.y -= 9.8f * dt; p.P += p.V * dt; if (p.P.y < .02f) { p.P.y = .02f; p.V.y *= -.4f; }
                sv[o] = p.P; sv[o + 1] = p.P - p.V * .025f; float b = Mathf.Max(0, p.Life); sc[o] = new Color(b, b * .55f, b * .16f); sc[o + 1] = new Color(b * .3f, b * .1f, 0);
            }
            sr.enabled = any; if (any) { sm.SetVertices(sv); sm.SetColors(sc); } if (dirty) { dirty = false; km.SetVertices(kv); km.SetColors(kc); }
        }
        public void Clear() { System.Array.Clear(kv, 0, kv.Length); System.Array.Clear(puffs, 0, N); System.Array.Clear(sparks, 0, S); last.Clear(); dirty = true; }
        public void Dispose() { Object.Destroy(root); foreach (var o in owned) Object.Destroy(o); }
    }

    // Estelas en las puntas de las alas.
    public sealed class Trail
    {
        const int N = 26; readonly CarModel car; readonly Mesh mesh; readonly Material mat; readonly GameObject go; readonly Vector3[] v = new Vector3[N * 4]; readonly Color[] c = new Color[N * 4]; readonly List<(Vector3 a, Vector3 b, float k)> pts = new List<(Vector3, Vector3, float)>(); float t;
        public Trail(CarModel m)
        {
            car = m; mesh = new Mesh { hideFlags = HideFlags.DontSave }; mesh.MarkDynamic(); mesh.vertices = v; mesh.colors = c; var ix = new int[(N - 1) * 12]; int o = 0;
            for (int s = 0; s < 2; s++) for (int i = 0; i < N - 1; i++) { int a = (s * N + i) * 2; ix[o++] = a; ix[o++] = a + 1; ix[o++] = a + 3; ix[o++] = a; ix[o++] = a + 3; ix[o++] = a + 2; }
            mesh.triangles = ix; mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 2e4f); mat = Effects.Mat("F_TRAIL", true, 3005); mat.SetVector("_Tone", Color.LerpUnclamped(m.Color, new Color(.7f, .9f, 1), .65f));
            go = new GameObject("trail"); go.AddComponent<MeshFilter>().sharedMesh = mesh; var r = go.AddComponent<MeshRenderer>(); r.sharedMaterial = mat; r.shadowCastingMode = ShadowCastingMode.Off; go.SetActive(false);
        }
        public void Update(float dt, float k)
        {
            if (k <= .01f && pts.Count == 0) { go.SetActive(false); return; }
            var r = car.Root.transform; var p = (r.TransformPoint(car.Tips[0]), r.TransformPoint(car.Tips[1]), k); t += dt;
            if (t > .022f || pts.Count == 0) { t = 0; pts.Insert(0, p); if (pts.Count > N) pts.RemoveAt(N); } else pts[0] = p;
            if (k <= .01f && pts.TrueForAll(q => q.k <= .01f)) { pts.Clear(); go.SetActive(false); return; }
            for (int s = 0; s < 2; s++) for (int i = 0; i < N; i++) { var q = pts[Mathf.Min(i, pts.Count - 1)]; int o = (s * N + i) * 2; float w = .018f + i * .0035f; var at = s == 0 ? q.a : q.b; v[o] = at - Vector3.up * w; v[o + 1] = at + Vector3.up * w; c[o] = c[o + 1] = new Color(1, 1, 1, q.k * Mathf.Pow(1 - i / (float)N, 1.5f) * .55f); }
            mesh.SetVertices(v); mesh.SetColors(c); go.SetActive(true);
        }
        public void Dispose() { Object.Destroy(go); Object.Destroy(mesh); Object.Destroy(mat); }
    }
}
