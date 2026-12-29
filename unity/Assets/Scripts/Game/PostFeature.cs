// Sin esto, el nombre del paso guarda en el APK la ruta completa de este archivo en la computadora que compila.
#line 1 "/sprint/PostFeature.cs"
using Sprint.Core;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.RenderGraphModule.Util;
using UnityEngine.Rendering.Universal;

namespace Sprint
{
    // Resplandor y acabado final en una sola función de URP.
    public sealed class PostFeature : ScriptableRendererFeature
    {
        public static float Blur, Flash, Saturation = 1.08f, Bloom = .22f; public static bool Enabled = true;
        public Shader shader; Material mat; Pass pass;
        public override void Create() { if (!shader) shader = Shader.Find("Sprint/Post"); if (shader) mat = CoreUtils.CreateEngineMaterial(shader); pass = new Pass { renderPassEvent = RenderPassEvent.AfterRenderingPostProcessing }; }
        public override void AddRenderPasses(ScriptableRenderer r, ref RenderingData d) { if (!mat || !Enabled || d.cameraData.cameraType != CameraType.Game) return; pass.Mat = mat; pass.requiresIntermediateTexture = true; r.EnqueuePass(pass); }
        protected override void Dispose(bool disposing) => CoreUtils.Destroy(mat);

        sealed class Pass : ScriptableRenderPass
        {
            public Material Mat; const int Levels = 5; static readonly int BloomId = Shader.PropertyToID("_BloomTex"), A = Shader.PropertyToID("_PostA");
            sealed class Data { public TextureHandle Src, Bloom; public Material Mat; }
            public override void RecordRenderGraph(RenderGraph g, ContextContainer frame)
            {
                var res = frame.Get<UniversalResourceData>(); if (res.isActiveTargetBackBuffer) return; var src = res.activeColorTexture; var d = g.GetTextureDesc(src); d.msaaSamples = MSAASamples.None; d.depthBufferBits = 0; d.clearBuffer = false; d.format = UnityEngine.Experimental.Rendering.GraphicsFormat.B10G11R11_UFloatPack32; d.filterMode = FilterMode.Bilinear; d.wrapMode = TextureWrapMode.Clamp;
                var mip = new TextureHandle[Levels]; int w = d.width, h = d.height;
                for (int i = 0; i < Levels; i++) { d.width = Mathf.Max(2, w >> (i + 1)); d.height = Mathf.Max(2, h >> (i + 1)); d.name = "Bloom" + i; mip[i] = g.CreateTexture(d); g.AddBlitPass(new RenderGraphUtils.BlitMaterialParameters(i == 0 ? src : mip[i - 1], mip[i], Mat, i == 0 ? 0 : 1), "Sprint bloom down"); }
                for (int i = Levels - 1; i > 0; i--) g.AddBlitPass(new RenderGraphUtils.BlitMaterialParameters(mip[i], mip[i - 1], Mat, 2), "Sprint bloom up");
                d.width = w; d.height = h; d.name = "Final"; d.format = UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8A8_SRGB; var dst = g.CreateTexture(d); Mat.SetVector(A, new Vector4(Blur, Flash, Saturation, Bloom / Levels * 2)); if (Blur > .001f) Mat.EnableKeyword("SPEED_BLUR"); else Mat.DisableKeyword("SPEED_BLUR");
                using (var b = g.AddRasterRenderPass<Data>("Sprint final", out var data))
                {
                    data.Src = src; data.Bloom = mip[0]; data.Mat = Mat; b.UseTexture(src); b.UseTexture(mip[0]); b.SetRenderAttachment(dst, 0); b.AllowPassCulling(false); b.AllowGlobalStateModification(true);
                    b.SetRenderFunc((Data q, RasterGraphContext c) => { c.cmd.SetGlobalTexture(BloomId, q.Bloom); Blitter.BlitTexture(c.cmd, q.Src, new Vector4(1, 1, 0, 0), q.Mat, 3); });
                }
                res.cameraColor = dst;
            }
        }
    }
}
