using System;
using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace Sprint
{
    // Datos de un auto o nave ya en memoria. Se comparten entre los modelos que lo usan.
    public sealed class CarData
    {
        static readonly Dictionary<string, CarData> cache = new Dictionary<string, CarData>();
        public PackHead Head; public Mesh[] Meshes; Bounds? box;
        /// <summary>Caja que ocupa la pintura, en metros desde el centro del auto. El vinilo se estira a ella.</summary>
        public Bounds Painted
        {
            get
            {
                if (box is { } b) return b; Vector3 lo = Vector3.one * 1e9f, hi = -lo;
                foreach (var n in Head.nodes) for (int i = 0; i < n.count; i++) { var e = Head.meshes[n.from + i]; if (e.kind != "paint") continue; var at = Pack.V3(n.pos); lo = Vector3.Min(lo, at + Pack.V3(e.lo)); hi = Vector3.Max(hi, at + Pack.V3(e.hi)); }
                b = new Bounds(); if (lo.x < hi.x) b.SetMinMax(lo, hi); box = b; return b;
            }
        }
        public static CarData Load(string key)
        {
            if (cache.TryGetValue(key, out var c)) return c;
            var p = Pack.Load("Cars/" + key); c = new CarData { Head = p.Head, Meshes = new Mesh[p.Head.meshes.Length] }; for (int i = 0; i < c.Meshes.Length; i++) c.Meshes[i] = p.Mesh(p.Head.meshes[i], true); return cache[key] = c;
        }
        public static void Clear() { foreach (var c in cache.Values) foreach (var m in c.Meshes) UnityEngine.Object.Destroy(m); cache.Clear(); }
    }

    // Auto con su forma aérea. El frente mira a +Z.
    public sealed class CarModel
    {
        sealed class Wheel { public Transform Steer, Spin; public Renderer Disc; public float R; public bool Front; }
        sealed class Flap { public Transform T; public WingEntry K; }
        public readonly GameObject Root; public readonly CarBody Body; public readonly Color Color; public Vector3[] Tips; public bool Low = true;
        readonly Transform body, car, plane, jets; readonly List<Wheel> wheels = new List<Wheel>(); readonly List<Flap> flaps = new List<Flap>(); readonly List<Transform> fans = new List<Transform>(); readonly List<(Transform t, Vector3 k)> flames = new List<(Transform, Vector3)>();
        readonly Material[] carMats, airMats; readonly Material rim, blob, flame, core; readonly Renderer shadow; readonly List<UnityEngine.Object> owned = new List<UnityEngine.Object>();
        float brake, jet, blur, reach = SweepEnd; bool morphing; public float Near = 1;
        const float SweepEnd = .84f; static readonly string[] Kinds = { "paint", "glass", "lens", "light", "trim" };
        static Mesh quad, disc, cone;

        public static Color Lin(string hex) { ColorUtility.TryParseHtmlString(hex, out var c); return c.linear; }
        static Material[] Make(Color c, List<UnityEngine.Object> own)
        {
            var r = new Material[Kinds.Length];
            for (int i = 0; i < r.Length; i++)
            {
                var m = r[i] = new Material(Shader.Find("Sprint/Car")) { name = Kinds[i], hideFlags = HideFlags.DontSave }; own.Add(m); m.EnableKeyword("C_" + Kinds[i].ToUpperInvariant()); m.SetVector("_Color", c);
                if (Kinds[i] == "lens") { m.SetFloat("_Src", (float)BlendMode.SrcAlpha); m.SetFloat("_Dst", (float)BlendMode.OneMinusSrcAlpha); m.SetFloat("_ZWrite", 0); m.renderQueue = 3003; }
            }
            return r;
        }
        // Acabado y vinilo de la temporada. Cada pieza lleva su lugar en el auto, para que el dibujo no se corte entre ellas.
        static void Coat(PaintSpec p, CarData d, Transform root, Material m, float width)
        {
            if (p == null) return; if (p.rough > 0) m.SetVector("_Paint", new Vector4(p.metal, p.rough, p.coat, .03f)); if (!p.Wrapped) return; var t = Content.Image("Wraps/" + p.wrap); if (!t) { Debug.LogWarning("Falta el vinilo " + p.wrap); return; }
            var b = d.Painted; b = new Bounds(b.center, new Vector3(width, b.size.y, b.size.z)); m.EnableKeyword("WRAP"); m.SetTexture("_WrapTex", t); m.SetVector("_WrapLo", b.min); m.SetVector("_WrapSize", b.size); foreach (var n in d.Head.nodes) { var c = root.Find(n.name); if (c == null) continue; var mp = new MaterialPropertyBlock(); mp.SetVector("_Node", Pack.V3(n.pos)); foreach (Transform q in c) if (q.TryGetComponent<Renderer>(out var r) && r.sharedMaterial == m) r.SetPropertyBlock(mp); }
        }
        static Material Fx(string kw, bool add, int queue, List<UnityEngine.Object> own)
        {
            var m = new Material(Shader.Find("Sprint/Fx")) { name = kw, hideFlags = HideFlags.DontSave }; own.Add(m); m.EnableKeyword(kw); if (add) m.SetFloat("_Dst", 1); m.renderQueue = queue; return m;
        }

        public CarModel(CarBody b, Color color, bool stock, bool flight, string lod)
        {
            Body = b; Color = color; Root = new GameObject(b.Id); carMats = Make(color, owned); Shapes(); rim = Fx("F_RIM", false, 3002, owned); blob = Fx("F_BLOB", false, 2950, owned); blob.SetFloat("_Off", -1);
            shadow = Part("shadow", quad, blob, Root.transform, false); shadow.transform.localPosition = new Vector3(0, .016f, 0); shadow.transform.localRotation = Quaternion.Euler(90, 0, 0); shadow.transform.localScale = new Vector3(2.9f, 5.7f, 1);
            var d = CarData.Load(b.Id + "-" + lod); car = Child("car", Root.transform); body = Child("body", car); var W = new Dictionary<string, Wheel>();
            foreach (var n in d.Head.nodes)
            {
                string k = n.name.Length > 2 ? n.name.Substring(n.name.Length - 2) : n.name; bool isWheel = n.name.StartsWith("wheel_"), cal = n.name.StartsWith("caliper_"); var pos = Pack.V3(n.pos);
                if (isWheel || cal)
                {
                    if (!W.TryGetValue(k, out var w)) { w = W[k] = new Wheel { Steer = Child(k, car), Front = k[0] == 'F' }; w.Steer.localPosition = pos; w.Spin = Child("spin", w.Steer); foreach (var q in d.Head.wheels) if (q.k == k) w.R = q.r; if (w.R <= 0) w.R = pos.y; wheels.Add(w); }
                    Fill(d, n, isWheel ? w.Spin : w.Steer, carMats, q => isWheel && q == "trim");
                    if (isWheel)
                    {
                        float side = Mathf.Sign(pos.x), edge = 0; for (int i = 0; i < n.count; i++) { var e = d.Head.meshes[n.from + i]; edge = Mathf.Max(edge, side > 0 ? e.hi[0] : -e.lo[0]); }
                        w.Disc = Part("rim", disc, rim, w.Steer, false); w.Disc.transform.localPosition = new Vector3(side * (edge - .012f), 0, 0); w.Disc.transform.localRotation = Quaternion.LookRotation(new Vector3(side, 0, 0)); w.Disc.transform.localScale = Vector3.one * (w.R * .765f * 2); w.Disc.enabled = false;
                    }
                }
                else
                {
                    var t = Child(n.name, body); t.localPosition = pos; Fill(d, n, t, carMats, q => q is "paint" or "glass");
                    if (n.name.Contains("Wing") && d.Head.wing != null) foreach (var q in d.Head.wing) if (q.name == n.name) flaps.Add(new Flap { T = t, K = q });
                }
            }
            var paint = Catalog.Paint(b.Color); Coat(paint, d, body, carMats[0], d.Painted.size.x); if (!flight) return;
            var a = CarData.Load(b.Id + "-air-" + lod); var A = a.Head.air; airMats = Make(stock ? new Color(A.color[0], A.color[1], A.color[2]) : color, owned); airMats[0].SetVector("_Paint", new Vector4(A.metal, A.rough, A.coat, .12f)); reach = Mathf.Max(SweepEnd, A.reach + .03f);
            plane = Child("plane", Root.transform); foreach (var n in a.Head.nodes) { var t = Child(n.name, plane); t.localPosition = Pack.V3(n.pos); Fill(a, n, t, airMats, q => q != "light"); if (n.name.StartsWith("fan_")) fans.Add(t); }
            Coat(paint, a, plane, airMats[0], d.Painted.size.x); Tips = new Vector3[A.tips.Length / 3]; for (int i = 0; i < Tips.Length; i++) Tips[i] = Pack.V3(A.tips, i * 3);
            jets = Child("jets", plane); flame = Fx("F_JET", true, 3005, owned); core = Fx("F_JETDISC", true, 3004, owned);
            foreach (var j in A.jets)
            {
                float w = j.half[0] / .19f, h = j.half[1] / .19f, len = Mathf.Clamp(Mathf.Sqrt(w * h), .75f, 1.5f); var at = Pack.V3(j.at);
                var f = Part("flame", cone, flame, jets, false).transform; f.localPosition = at + new Vector3(0, 0, .1f); f.localRotation = Quaternion.identity; flames.Add((f, new Vector3(w, h, len)));
                var g = Part("core", disc, core, jets, false).transform; g.localPosition = at; g.localScale = new Vector3(.37f * w, .37f * h, 1);
            }
            plane.gameObject.SetActive(false);
        }

        static Transform Child(string n, Transform p) { var g = new GameObject(n); g.transform.SetParent(p, false); return g.transform; }
        static Renderer Part(string n, Mesh m, Material mat, Transform p, bool cast)
        {
            var g = new GameObject(n); g.transform.SetParent(p, false); g.AddComponent<MeshFilter>().sharedMesh = m; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = mat;
            r.shadowCastingMode = cast ? ShadowCastingMode.On : ShadowCastingMode.Off; r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off; return r;
        }
        static void Fill(CarData d, NodeEntry n, Transform p, Material[] mats, Func<string, bool> cast) { for (int i = 0; i < n.count; i++) { string k = d.Head.meshes[n.from + i].kind; Part(k, d.Meshes[n.from + i], mats[Array.IndexOf(Kinds, k)], p, cast(k)); } }

        static void Shapes()
        {
            if (quad) return;
            quad = new Mesh { name = "quad", vertices = new[] { new Vector3(-.5f, -.5f), new Vector3(.5f, -.5f), new Vector3(.5f, .5f), new Vector3(-.5f, .5f) }, uv = new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1) }, normals = new[] { Vector3.back, Vector3.back, Vector3.back, Vector3.back }, triangles = new[] { 0, 2, 1, 0, 3, 2 } };
            const int N = 28; var v = new Vector3[N + 1]; var u = new Vector2[N + 1]; var nn = new Vector3[N + 1]; var t = new int[N * 3]; u[N] = new Vector2(.5f, .5f); nn[N] = Vector3.forward;
            for (int i = 0; i < N; i++) { float a = i * Mathf.PI * 2 / N; v[i] = new Vector3(Mathf.Cos(a), Mathf.Sin(a)) * .5f; u[i] = (Vector2)v[i] + Vector2.one * .5f; nn[i] = Vector3.forward; t[i * 3] = N; t[i * 3 + 1] = i; t[i * 3 + 2] = (i + 1) % N; }
            disc = new Mesh { name = "disc", vertices = v, uv = u, normals = nn, triangles = t };
            const int C = 20; v = new Vector3[(C + 1) * 2]; u = new Vector2[v.Length]; nn = new Vector3[v.Length]; t = new int[C * 6];
            for (int i = 0; i <= C; i++) { float a = i * Mathf.PI * 2 / C; var dir = new Vector3(Mathf.Cos(a), Mathf.Sin(a)); v[i * 2] = dir * .155f; v[i * 2 + 1] = dir * .03f + Vector3.back; u[i * 2] = new Vector2(0, 1); u[i * 2 + 1] = new Vector2(0, 0); nn[i * 2] = nn[i * 2 + 1] = (dir + Vector3.back * .125f).normalized; if (i < C) { int o = i * 6, b = i * 2; t[o] = b; t[o + 1] = b + 1; t[o + 2] = b + 3; t[o + 3] = b; t[o + 4] = b + 3; t[o + 5] = b + 2; } }
            cone = new Mesh { name = "flame", vertices = v, uv = u, normals = nn, triangles = t }; foreach (var m in new[] { quad, disc, cone }) m.hideFlags = HideFlags.DontSave;
        }

        static float Key((float f, float v)[] k, float f)
        {
            if (f <= k[0].f) return k[0].v;
            for (int i = 1; i < k.Length; i++) if (f <= k[i].f) { float t = (f - k[i - 1].f) / (k[i].f - k[i - 1].f); return Mathf.Lerp(k[i - 1].v, k[i].v, t * t * (3 - 2 * t)); }
            return k[k.Length - 1].v;
        }
        static readonly (float, float)[] Sweep = { (5, -.38f), (12, .15f), (18, SweepEnd) }, Phase = { (1, 0), (6, 1), (18, 1), (23, 0) };

        // Posición dibujada: entre los dos últimos pasos de física.
        public struct Pose { public float X, Y, H, W, Z, Gam, Bank; }
        public Pose At;
        public void Interpolate(float k)
        {
            var c = Body; bool jump = !c.HasPrev || Num.Hypot(c.X - c.Px, c.Y - c.Py) > 3; float L(double a, double b) => (float)(jump ? b : a + (b - a) * k);
            At = new Pose { X = L(c.Px, c.X), Y = L(c.Py, c.Y), H = L(c.Ph, c.H), W = L(c.Pw, c.Wheel), Z = L(c.Pz, c.Z), Gam = L(c.Pg, c.Gam), Bank = L(c.Pb, c.Bank) };
        }
        // Giro del vehículo: rumbo, cabeceo y alabeo. El rumbo 0 apunta a +X.
        public static Quaternion Facing(float h) => Quaternion.Euler(0, 90 - h * Mathf.Rad2Deg, 0);

        public void Sync(float dt)
        {
            var b = Body; var t = b.Track; var r = Root.transform; float X = At.X, Y = At.Y; const float D = Mathf.Rad2Deg; float step = 1 - Mathf.Exp(-dt * 30);
            r.position = new Vector3(X, t.Mountain ? (float)t.Elevation(X, Y) : At.Z + (b.Surface == 1 && At.Z <= 0 ? .03f : 0), Y);
            r.rotation = t.Mountain ? Quaternion.Euler(-Mathf.Atan((float)t.Slope(Y)) * D, 0, 0) * Facing(At.H) : Facing(At.H) * Quaternion.Euler(-At.Gam * D, 0, 0) * Quaternion.Euler(0, 0, At.Bank * D);
            float form = (float)b.Form;
            if (plane)
            {
                bool m = form > .001f && form < .999f; if (m != morphing) { morphing = m; foreach (var q in carMats) Toggle(q, m); foreach (var q in airMats) Toggle(q, m); }
                if (m) { float f = 1 + form * 22, w = Key(Sweep, f), ph = Key(Phase, f); if (w > .15f) w = .15f + (w - .15f) * (reach - .15f) / (SweepEnd - .15f); var inv = r.worldToLocalMatrix; foreach (var q in carMats) { q.SetMatrix("_Inv", inv); q.SetVector("_Sweep", new Vector4(w, ph, 0, Near)); } foreach (var q in airMats) { q.SetMatrix("_Inv", inv); q.SetVector("_Sweep", new Vector4(w, ph, 1, Near)); } }
                else { var s = new Vector4(-1, 0, 0, Near); foreach (var q in carMats) q.SetVector("_Sweep", s); foreach (var q in airMats) q.SetVector("_Sweep", s); }
                car.gameObject.SetActive(form < .8f); plane.gameObject.SetActive(form > .15f); Low = !b.Air && At.Z < .6f;
                float p = b.Air ? .35f + .45f * (float)b.Thr + (b.BoostT > 0 ? .5f : 0) : 0; jet += (p * Mathf.Max(0, form * 2 - 1) - jet) * (1 - Mathf.Exp(-dt * 12)); jets.gameObject.SetActive(jet > .02f); flame.SetFloat("_Power", jet); core.SetFloat("_Power", jet);
                float len = (.5f + jet * 1.5f) * (.93f + UnityEngine.Random.value * .14f); foreach (var (f, k) in flames) f.localScale = new Vector3(k.x, k.y, k.z * len);
                if (form > .15f) for (int i = 0; i < fans.Count; i++) fans[i].Rotate(0, (i % 2 != 0 ? -1 : 1) * (.16f + .1f * jet) * D * dt * 60, 0, Space.Self);
            }
            else foreach (var q in carMats) q.SetVector("_Sweep", new Vector4(-1, 0, 0, Near));
            shadow.enabled = Low;
            body.localRotation = Quaternion.Euler((float)b.PitchA * D, 0, (float)b.Roll * D);
            blur = Mathf.Clamp01((Mathf.Abs((float)b.Vx) - 9) / 14); rim.SetFloat("_Power", blur);
            foreach (var w in wheels) { if (w.Front) w.Steer.localRotation = Quaternion.Euler(0, -(float)b.Delta * D, 0); w.Spin.localRotation = Quaternion.Euler(Mathf.Repeat(At.W * .343f / w.R, Mathf.PI * 2) * D, 0, 0); w.Disc.enabled = blur > .02f && form <= 0; }
            brake += ((b.Brk > .08 && !b.Rev ? 1 : 0) - brake) * step; var li = new Vector4(1, 1, brake, 0); carMats[3].SetVector("_Lights", li); if (airMats != null) airMats[3].SetVector("_Lights", li);
            foreach (var g in flaps) { float s = (float)b.WingPos; int i = Mathf.Min(1, Mathf.FloorToInt(s)); float f = s - i; g.T.localPosition = Vector3.Lerp(Pack.V3(g.K.pos, i * 3), Pack.V3(g.K.pos, i * 3 + 3), f); g.T.localRotation = Quaternion.Euler(-Mathf.Lerp(g.K.tilt[i], g.K.tilt[i + 1], f) * D, 0, 0); }
        }
        static void Toggle(Material m, bool on) { if (on) m.EnableKeyword("MORPH"); else m.DisableKeyword("MORPH"); }
        public void Dispose() { UnityEngine.Object.Destroy(Root); foreach (var o in owned) UnityEngine.Object.Destroy(o); }
    }
}
