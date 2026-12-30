using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace Sprint
{
    // Escenario de una pista: mallas fijas, objetos repetidos por celdas, cielo, sol y ambiente.
    public sealed class World
    {
        sealed class Batch { public Mesh Mesh; public Material Mat; public RenderParams Rp; public Matrix4x4[] M; public Bounds Box; public float Far; public bool Crowd; }
        sealed class GateView { public Material Ring, Film; public Color Col; public float Pop; public bool Hit; public int Leg, I; }

        public readonly PackHead Head; public readonly GameObject Root; public readonly Light Sun; public readonly Vector3 SunDir;
        readonly List<Batch> batches = new List<Batch>(); readonly List<Object> owned = new List<Object>(); readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();
        readonly Material[] lamps = new Material[5]; readonly List<GateView> gates = new List<GateView>(); readonly Plane[] planes = new Plane[6]; readonly Transform sky;
        public readonly List<Material> Screens = new List<Material>(); float excite; public bool FewFans;
        readonly Color Idle; static readonly Color Next = new Color(1.6f, .95f, .08f), Good = new Color(.1f, 1.5f, .35f);

        static Texture Tex(string n) { var t = Content.Image("Textures/" + n); if (!t) Debug.LogError("Falta la textura " + n); return t; }

        public World(string id)
        {
            var pk = Pack.Load("Tracks/" + id); var H = Head = pk.Head; Idle = new Color(H.holo[0], H.holo[1], H.holo[2]); Root = new GameObject("World " + id); SunDir = Pack.V3(H.sun).normalized;
            Shader.SetGlobalTexture("_NoiseTex", Tex("noise")); Shader.SetGlobalTexture("_AsphaltTex", Tex("asphalt")); Shader.SetGlobalTexture("_AsphaltNTex", Tex("asphalt_n")); Shader.SetGlobalTexture("_GrassTex", Tex("grass")); Shader.SetGlobalTexture("_ConcreteTex", Tex("concrete"));
            Environment(pk);
            Sun = new GameObject("Sun").AddComponent<Light>(); Sun.type = LightType.Directional; Sun.shadows = LightShadows.Soft; Sun.shadowStrength = 1; Sun.shadowBias = .05f; Sun.shadowNormalBias = .4f; Sun.color = Color.white; Sun.intensity = 1; Sun.transform.SetParent(Root.transform); Sun.transform.rotation = Quaternion.LookRotation(-SunDir);
            foreach (var e in H.meshes)
            {
                var mesh = pk.Mesh(e); owned.Add(mesh); var mat = Mat(e);
                if (e.n > 0) { Instances(pk, e, mesh, mat); continue; }
                var g = new GameObject(e.kind); g.transform.SetParent(Root.transform, false); g.isStatic = true; g.AddComponent<MeshFilter>().sharedMesh = mesh; var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = mat;
                r.shadowCastingMode = e.cast && e.kind != "wall" ? ShadowCastingMode.On : ShadowCastingMode.Off; r.receiveShadows = e.recv; r.lightProbeUsage = LightProbeUsage.Off; r.reflectionProbeUsage = ReflectionProbeUsage.Off; r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            }
            sky = Sky(H, id); Lamps(0);
        }

        void Environment(Pack pk)
        {
            var H = pk.Head; var c = new Cubemap(H.envSize, TextureFormat.RGBAHalf, true) { filterMode = FilterMode.Trilinear, wrapMode = TextureWrapMode.Clamp }; owned.Add(c);
            CubemapFace[] faces = { CubemapFace.PositiveX, CubemapFace.NegativeX, CubemapFace.PositiveY, CubemapFace.NegativeY, CubemapFace.PositiveZ, CubemapFace.NegativeZ };
            for (int m = 0, k = 0; m < H.envMips; m++) for (int f = 0; f < 6; f++, k++) { int s = H.envSize >> m; var b = new ushort[s * s * 4]; System.Buffer.BlockCopy(pk.Raw, pk.Base + H.env[k], b, 0, b.Length * 2); c.SetPixelData(b, m, faces[f]); }
            c.Apply(false, true); Shader.SetGlobalTexture("_SprintEnv", c); Shader.SetGlobalFloat("_SprintEnvMips", H.envMips);
            var sh = new Vector4[9]; for (int i = 0; i < 9; i++) sh[i] = Pack.V3(H.sh, i * 3); Shader.SetGlobalVectorArray("_SprintSh", sh);
            Shader.SetGlobalVector("_SprintSun", new Vector4(SunDir.x, SunDir.y, SunDir.z, H.envPower)); Shader.SetGlobalVector("_SprintSunColor", Pack.V3(H.light) * (H.power / Mathf.PI));
            Shader.SetGlobalVector("_SprintFogA", Pack.V4(H.fogA, H.haze)); Shader.SetGlobalVector("_SprintFogB", Pack.V4(H.fogB, H.thick));
        }

        static readonly HashSet<string> Unique = new HashSet<string> { "lamp", "ring", "film", "screen", "holo", "portal", "label", "std", "pine", "person" };
        Material Mat(MeshEntry e)
        {
            var H = Head; bool dbl = e.kind == "std" || e.kind == "pine" ? e.P(8) > 0 : e.kind is "flag" or "hills" or "tree" or "fence" or "label" or "portal" or "film" or "arrows" or "holo" or "sign" or "crowd" or "screen" or "beacon" or "traffic";
            string key = e.kind + "|" + e.tex + "|" + (Unique.Contains(e.kind) ? string.Join(",", e.p ?? new float[0]) + "|" + (e.kind is "lamp" or "ring" or "film" or "label" ? e.id.ToString() : "") : "");
            if (mats.TryGetValue(key, out var m)) return m;
            m = new Material(Shader.Find("Sprint/World")) { name = key, enableInstancing = true, hideFlags = HideFlags.DontSave }; mats[key] = m; owned.Add(m);
            string theme = Catalog.Course(H.track).theme.ToUpperInvariant(), kw = "K_" + e.kind.ToUpperInvariant(); if (e.kind is "ground" or "water") kw += "_" + theme; m.EnableKeyword(kw);
            if (e.tex != "") { m.SetTexture("_MainTex", Tex(e.tex)); }
            m.SetFloat("_Cover", H.cover); m.SetFloat("_Snow", H.snow ? 1 : 0); m.SetFloat("_Water", H.water); m.SetFloat("_Cull", dbl ? 0 : 2);
            m.SetVector("_RunA", Pack.V4(H.runA)); m.SetVector("_RunB", Pack.V4(H.runB)); m.SetVector("_KerbA", Pack.V4(H.kerbA)); m.SetVector("_KerbB", Pack.V4(H.kerbB)); m.SetVector("_Holo", Pack.V4(H.holo, H.solidHolo ? 1 : 0));
            m.SetVector("_P0", new Vector4(e.P(0), e.P(1), e.P(2), e.P(3))); m.SetVector("_P1", new Vector4(e.P(4), e.P(5), e.P(6), e.P(7))); m.SetVector("_P2", new Vector4(e.P(8), e.P(9), e.P(10), 0));
            void Blend(int queue, bool add) { m.SetFloat("_Src", (float)BlendMode.SrcAlpha); m.SetFloat("_Dst", (float)(add ? BlendMode.One : BlendMode.OneMinusSrcAlpha)); m.SetFloat("_ZWrite", 0); m.renderQueue = queue; }
            switch (e.kind)
            {
                case "road": case "run": case "kerb": m.renderQueue = 2010; break;
                case "std": if (e.P(7) > 0) Blend(3000, false); else if (e.P(5) > 0) m.renderQueue = 2450; if (e.P(9) > 0) m.SetFloat("_Off", -2); break;
                case "pine": case "tree": m.renderQueue = 2450; break;
                case "paint": Blend(2900, false); m.SetFloat("_Off", -2); break;
                case "fence": Blend(3001, false); break;
                case "label": Blend(3006, false); break;
                case "arrows": case "film": case "portal": Blend(3005, !H.solidHolo); if (e.kind == "arrows") m.SetFloat("_Off", -3); break;
                case "holo": Blend(3004, !H.solidHolo); break;
                case "sign": m.SetFloat("_Src", 1); m.SetFloat("_Dst", 1); m.SetFloat("_ZWrite", 0); m.renderQueue = 3002; break;
            }
            if (e.kind == "lamp" && e.id >= 0 && e.id < 5) lamps[e.id] = m;
            if (e.kind == "screen") Screens.Add(m);
            if (e.kind == "portal") m.SetVector("_Tint", e.P(0) > 0 ? new Vector4(1.5f, .62f, .05f) : (Vector4)Idle);
            if (e.kind is "ring" or "film") { while (gates.Count <= e.id) gates.Add(new GateView { Col = Idle }); if (e.kind == "ring") gates[e.id].Ring = m; else gates[e.id].Film = m; m.SetVector("_Tint", Idle); }
            return m;
        }

        void Instances(Pack pk, MeshEntry e, Mesh mesh, Material mat)
        {
            var M = pk.Matrices(e); int nx = Mathf.Min(3, e.ex?.Length ?? 0); var ex = new Vector4[nx][]; for (int k = 0; k < nx; k++) ex[k] = pk.Vectors(e.ex[k], e.n);
            for (int c = 0; c + 7 < e.cells.Length; c += 8)
            {
                int a = (int)e.cells[c], n = (int)e.cells[c + 1]; var box = new Bounds(); box.SetMinMax(Pack.V3(e.cells, c + 2), Pack.V3(e.cells, c + 5));
                var b = new Batch { Mesh = mesh, Mat = mat, M = new Matrix4x4[n], Box = box, Far = e.far, Crowd = e.kind == "crowd" }; System.Array.Copy(M, a, b.M, 0, n); var mp = new MaterialPropertyBlock();
                for (int k = 0; k < nx; k++) { var v = new Vector4[n]; System.Array.Copy(ex[k], a, v, 0, n); mp.SetVectorArray(k == 0 ? "_I0" : k == 1 ? "_I1" : "_I2", v); }
                b.Rp = new RenderParams(mat) { worldBounds = box, matProps = mp, receiveShadows = e.recv, shadowCastingMode = e.cast && e.kind is "tree" or "person" ? ShadowCastingMode.On : ShadowCastingMode.Off, lightProbeUsage = LightProbeUsage.Off, reflectionProbeUsage = ReflectionProbeUsage.Off }; batches.Add(b);
            }
        }

        // Esfera propia: la de Unity pide el módulo de física, que el juego no usa.
        static Mesh Dome()
        {
            const int N = 32, R = 16; var v = new Vector3[(N + 1) * (R + 1)]; var ix = new int[N * R * 6]; int k = 0;
            for (int j = 0; j <= R; j++) for (int i = 0; i <= N; i++) { float a = i * Mathf.PI * 2 / N, e = (j / (float)R - .5f) * Mathf.PI; v[j * (N + 1) + i] = new Vector3(Mathf.Cos(a) * Mathf.Cos(e), Mathf.Sin(e), Mathf.Sin(a) * Mathf.Cos(e)); }
            for (int j = 0; j < R; j++) for (int i = 0; i < N; i++) { int a = j * (N + 1) + i, b = a + N + 1; ix[k++] = a; ix[k++] = b; ix[k++] = a + 1; ix[k++] = a + 1; ix[k++] = b; ix[k++] = b + 1; }
            return new Mesh { name = "Sky", vertices = v, triangles = ix };
        }
        Transform Sky(PackHead H, string id)
        {
            var g = new GameObject("Sky", typeof(MeshFilter), typeof(MeshRenderer)); var dome = Dome(); owned.Add(dome); g.GetComponent<MeshFilter>().sharedMesh = dome; g.transform.SetParent(Root.transform, false);
            var m = new Material(Shader.Find("Sprint/Sky")); owned.Add(m); m.SetTexture("_SkyTex", Tex(id + "-sky")); m.SetFloat("_Top", H.skyTop); var r = g.GetComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            dome.bounds = new Bounds(Vector3.zero, Vector3.one * 1e5f); return g.transform;
        }

        // Semáforo: cuántas luces rojas están encendidas.
        public void Lamps(int on) { for (int i = 0; i < 5; i++) if (lamps[i]) lamps[i].SetVector("_Tint", i < on ? new Vector4(7, .12f, .08f) : new Vector4(.008f, .0006f, .0006f)); }
        public void SetScreen(Texture t) { foreach (var m in Screens) m.SetTexture("_MainTex", t); }
        public void SetGates(Airways air) { int k = 0; if (air != null) foreach (var l in air.Legs) for (int i = 0; i < l.Gates.Length; i++, k++) if (k < gates.Count) { gates[k].Leg = l.Index; gates[k].I = i; gates[k].Hit = false; gates[k].Pop = 0; } }
        public void Pass(int leg, int i, bool hit) { var q = gates.Find(g => g.Leg == leg && g.I == i); if (q == null) return; q.Hit = hit; if (hit) q.Pop = 1; }

        public void Update(Camera cam, CarBody p, float cheer, float dt)
        {
            excite += (Mathf.Clamp01(cheer * .8f) - excite) * Mathf.Min(1, dt * 2); Shader.SetGlobalFloat("_Excite", excite);
            Shader.SetGlobalVector("_SprintFocus", p != null ? new Vector4((float)p.X, 0, (float)p.Y) : Vector4.zero);
            int leg = p != null && p.Air ? p.Track.Air.At(p.Pr.S).Index : -1;
            foreach (var g in gates)
            {
                bool on = g.Leg == leg && p.Gate == g.I; g.Pop *= Mathf.Exp(-dt * 2.6f); g.Col = Color.LerpUnclamped(g.Col, g.Pop > .15f && g.Hit ? Good : on ? Next : Idle, Mathf.Min(1, dt * 8));
                var t = new Vector4(g.Col.r, g.Col.g, g.Col.b, g.Pop); if (g.Ring) g.Ring.SetVector("_Tint", t); if (g.Film) g.Film.SetVector("_Tint", t);
            }
            var at = cam.transform.position; GeometryUtility.CalculateFrustumPlanes(cam, planes);
            foreach (var b in batches)
            {
                float d = b.Box.SqrDistance(at); if (b.Far > 0 && d > b.Far * b.Far) continue; bool see = GeometryUtility.TestPlanesAABB(planes, b.Box); if (!see && (b.Rp.shadowCastingMode == ShadowCastingMode.Off || d > 900)) continue;
                Graphics.RenderMeshInstanced(b.Rp, b.Mesh, 0, b.M, b.Crowd && FewFans ? Mathf.Max(1, b.M.Length * 55 / 100) : b.M.Length);
            }
        }
        public void Dispose() { Object.Destroy(Root); foreach (var o in owned) Object.Destroy(o); batches.Clear(); Content.Forget("Textures/"); }
    }
}
