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
        const int W = 1440, H = 900; const float Car = .458f; readonly RenderTexture rt; readonly Material mat; public readonly VisualElement View, Photo; string a, b; Color ca, cb; float t = 1;
        public Garage(VisualElement parent)
        {
            rt = new RenderTexture(W, H, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "Garage" }; mat = new Material(Shader.Find("Sprint/Garage")); mat.SetTexture("_Lut", Resources.Load<Texture2D>("Garage/lut"));
            View = Ui.Fill(Ui.Box(parent)); View.style.overflow = Overflow.Hidden; Photo = Ui.Abs(Ui.Box(View)); Ui.Image(Photo, rt, BackgroundSizeType.Cover); View.RegisterCallback<GeometryChangedEvent>(_ => Fit());
        }
        void Fit() { float w = View.resolvedStyle.width, h = View.resolvedStyle.height; if (!(w > 1 && h > 1)) return; float k = Mathf.Max(w / W, h / H), iw = W * k, ih = H * k; Ui.Abs(Photo, -Mathf.Clamp(Car * iw - w * (w > h * 1.15f ? .45f : .5f), 0, iw - w), -(ih - h) * .82f, null, null, iw, ih); }
        static Texture2D Tex(string id, char k) => Resources.Load<Texture2D>($"Garage/{id}-{k}");
        public void Show(string id, Color c) { if (id == b && c == cb) return; a = b ?? id; ca = b == null ? c : cb; b = id; cb = c; t = 0; mat.SetTexture("_Ak", Tex(a, 'k')); mat.SetTexture("_Aw", Tex(a, 'w')); mat.SetTexture("_Bk", Tex(b, 'k')); mat.SetTexture("_Bw", Tex(b, 'w')); Draw(); }
        public void Update(float dt) { if (t >= 1 && rt.IsCreated()) return; t = Mathf.Min(1, t + dt / .26f); Draw(); }
        void Draw()
        {
            if (b == null) return; mat.SetVector("_Ca", ca); mat.SetVector("_Cb", cb); mat.SetFloat("_T", t * t * (3 - 2 * t)); var c = new CommandBuffer { name = "Garage" }; c.SetGlobalVector("_BlitScaleBias", new Vector4(1, 1, 0, 0)); c.SetRenderTarget(rt); c.DrawProcedural(Matrix4x4.identity, mat, 0, MeshTopology.Triangles, 3); Graphics.ExecuteCommandBuffer(c); c.Dispose(); Photo.MarkDirtyRepaint();
        }
    }
}
