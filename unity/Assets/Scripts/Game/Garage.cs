using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UIElements;

namespace Sprint
{
    // Foto del auto en el taller, con cualquier color de pintura.
    public sealed class Garage
    {
        const int W = 1440, H = 900; const float Car = .458f; readonly RenderTexture rt; readonly Material mat; public readonly VisualElement View, Photo; string a, b; Color ca, cb; PaintSpec pa, pb; RenderTexture wa, wb; float t = 1;
        public Garage(VisualElement parent)
        {
            rt = new RenderTexture(W, H, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "Garage" }; mat = new Material(Shader.Find("Sprint/Garage")); mat.SetTexture("_Lut", Content.Image("Garage/lut"));
            View = Ui.Fill(Ui.Box(parent)); View.style.overflow = Overflow.Hidden; Photo = Ui.Abs(Ui.Box(View)); Ui.Image(Photo, rt, BackgroundSizeType.Cover); View.RegisterCallback<GeometryChangedEvent>(_ => Fit());
        }
        void Fit() { float w = View.resolvedStyle.width, h = View.resolvedStyle.height; if (!(w > 1 && h > 1)) return; float k = Mathf.Max(w / W, h / H), iw = W * k, ih = H * k; Ui.Abs(Photo, -Mathf.Clamp(Car * iw - w * (w > h * 1.15f ? .45f : .5f), 0, iw - w), -(ih - h) * .82f, null, null, iw, ih); }
        static Texture2D Tex(string id, char k) => Content.Image($"Garage/{id}-{k}");
        public void Show(string id, Color c, PaintSpec p = null)
        {
            if (id == b && c == cb && p == pb) return; a = b ?? id; ca = b == null ? c : cb; pa = b == null ? p : pb; b = id; cb = c; pb = p; t = 0; (wa, wb) = (wb, wa); if (wa == null && pa is { Wrapped: true }) Trace(ref wa, a, pa); Trace(ref wb, b, pb); mat.SetTexture("_Wa", pa is { Wrapped: true } && wa ? wa : Texture2D.blackTexture); mat.SetTexture("_Wb", pb is { Wrapped: true } && wb ? wb : Texture2D.blackTexture);
            mat.SetTexture("_Ak", Tex(a, 'k')); mat.SetTexture("_Aw", Tex(a, 'w')); mat.SetTexture("_Bk", Tex(b, 'k')); mat.SetTexture("_Bw", Tex(b, 'w')); Draw();
        }
        // Dibuja el vinilo sobre el modelo 3D con la misma cámara que tomó la foto en Blender (view 'menu' de tools/blender/garage.py).
        static void Trace(ref RenderTexture rt, string id, PaintSpec p)
        {
            if (p is not { Wrapped: true }) return; var t = Content.Image("Wraps/" + p.wrap); if (!t) return; CarData d; try { d = CarData.Load(id + "-medium"); } catch (System.Exception e) { Debug.LogWarning(e.Message); return; }
            if (!rt) rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "Wrap", antiAliasing = 4 }; float nose = 0, tail = 0; foreach (var n in d.Head.nodes) for (int i = 0; i < n.count; i++) { nose = Mathf.Max(nose, n.pos[2] + d.Head.meshes[n.from + i].hi[2]); tail = Mathf.Min(tail, n.pos[2] + d.Head.meshes[n.from + i].lo[2]); }
            // En Blender el auto va de x = 0, la punta, a su largo. Aquí el frente mira a +Z.
            float half = (nose - tail) / 2; Vector3 At(float x, float y, float z) => new Vector3(y, z, nose - x); var eye = At(half - 5.55f, -6.15f, 1.28f); var aim = At(half + .32f, 0, .74f); var view = Matrix4x4.Scale(new Vector3(1, 1, -1)) * Matrix4x4.TRS(eye, Quaternion.LookRotation(aim - eye), Vector3.one).inverse;
            var proj = Matrix4x4.Perspective(2 * Mathf.Atan(18 / 33f / (W / (float)H)) * Mathf.Rad2Deg, W / (float)H, .5f, 60); var m = new Material(Shader.Find("Sprint/Wrap")); m.SetTexture("_WrapTex", t); m.SetVector("_WrapLo", d.Painted.min); m.SetVector("_WrapSize", d.Painted.size); m.SetMatrix("_WrapVP", GL.GetGPUProjectionMatrix(proj, true) * view);
            var c = new CommandBuffer { name = "Wrap" }; c.SetRenderTarget(rt); c.ClearRenderTarget(true, true, Color.clear); foreach (var n in d.Head.nodes) for (int i = 0; i < n.count; i++) { var mp = new MaterialPropertyBlock(); mp.SetVector("_Node", Pack.V3(n.pos)); mp.SetFloat("_On", d.Head.meshes[n.from + i].kind == "paint" ? 1 : 0); c.DrawMesh(d.Meshes[n.from + i], Matrix4x4.identity, m, 0, 0, mp); }
            Graphics.ExecuteCommandBuffer(c); c.Dispose(); Object.Destroy(m);
        }
        public void Dispose() { foreach (var r in new[] { rt, wa, wb }) if (r) { r.Release(); Object.Destroy(r); } Object.Destroy(mat); }
        public void Update(float dt) { if (t >= 1 && rt.IsCreated()) return; t = Mathf.Min(1, t + dt / .26f); Draw(); }
        void Draw()
        {
            if (b == null) return; mat.SetVector("_Ca", ca); mat.SetVector("_Cb", cb); mat.SetFloat("_T", t * t * (3 - 2 * t)); var c = new CommandBuffer { name = "Garage" }; c.SetGlobalVector("_BlitScaleBias", new Vector4(1, 1, 0, 0)); c.SetRenderTarget(rt); c.DrawProcedural(Matrix4x4.identity, mat, 0, MeshTopology.Triangles, 3); Graphics.ExecuteCommandBuffer(c); c.Dispose(); Photo.MarkDirtyRepaint();
        }
    }
}
