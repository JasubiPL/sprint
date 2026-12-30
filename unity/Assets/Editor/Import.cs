using UnityEditor;
using UnityEngine;

// Formato de cada recurso según su carpeta.
public sealed class Import : AssetPostprocessor
{
    public override uint GetVersion() => 2;
    void OnPreprocessTexture()
    {
        var t = (TextureImporter)assetImporter; string p = assetPath, n = System.IO.Path.GetFileNameWithoutExtension(p); if (!p.StartsWith("Assets/Resources/")) return; bool raw = n is "noise" or "asphalt_n" or "lut" || p.Contains("/Garage/") && (n.EndsWith("-k") || n.EndsWith("-w")), flat = p.Contains("/Garage/") || p.Contains("/Ui/"), sky = n.EndsWith("-sky"), tile = n is "noise" or "asphalt" or "asphalt_n" or "grass" or "concrete" or "fence" or "grain" or "ads";
        t.textureType = TextureImporterType.Default; t.sRGBTexture = !raw && !sky; // el cielo trae su propia curva
         t.mipmapEnabled = !flat; t.npotScale = TextureImporterNPOTScale.None; t.wrapMode = tile ? TextureWrapMode.Repeat : TextureWrapMode.Clamp; if (sky) { t.wrapModeU = TextureWrapMode.Repeat; t.wrapModeV = TextureWrapMode.Clamp; }
        t.filterMode = n == "lut" ? FilterMode.Bilinear : FilterMode.Trilinear; t.anisoLevel = tile ? 6 : 2; t.maxTextureSize = sky ? 2048 : flat ? 2048 : 1024; if (n is "ads" or "neon-signs" || p.Contains("/Wraps/")) t.maxTextureSize = 2048; t.alphaIsTransparency = t.DoesSourceTextureHaveAlpha(); t.isReadable = false; if (t.DoesSourceTextureHaveAlpha() && !flat) { t.mipMapsPreserveCoverage = n.StartsWith("pine") || n == "leaves"; t.alphaTestReferenceValue = .45f; }
        var a = t.GetPlatformTextureSettings("Android"); a.overridden = true; a.maxTextureSize = t.maxTextureSize; a.format = n == "lut" ? TextureImporterFormat.RGB24 : flat ? TextureImporterFormat.ASTC_5x5 : sky || n is "noise" or "asphalt_n" ? TextureImporterFormat.ASTC_4x4 : TextureImporterFormat.ASTC_6x6; t.SetPlatformTextureSettings(a);
        if (n == "lut") t.textureCompression = TextureImporterCompression.Uncompressed; else if (flat) t.textureCompression = TextureImporterCompression.CompressedHQ;
    }
    void OnPreprocessAudio()
    {
        if (!assetPath.StartsWith("Assets/Resources/Audio")) return; var a = (AudioImporter)assetImporter; bool song = System.IO.Path.GetFileName(assetPath).StartsWith("music"); a.forceToMono = !song; a.loadInBackground = false;
        a.defaultSampleSettings = new AudioImporterSampleSettings { loadType = song ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad, compressionFormat = song ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM, sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate, preloadAudioData = true, quality = song ? .7f : 1 };
    }
}
