using System;
using System.IO;
using System.Linq;
using Sprint;
using Sprint.Core;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

// Configura el proyecto y arma el APK sin abrir la ventana de Unity. Ver tools/unity/README.md.
public static class Build
{
    const string Dir = "Assets/Settings", Scene = "Assets/Main.unity"; static readonly string[] Names = { "World", "Sky", "Car", "Fx", "Post", "Garage", "Wrap" };
    static T Asset<T>(string file, Func<T> make) where T : ScriptableObject { string p = $"{Dir}/{file}.asset"; var a = AssetDatabase.LoadAssetAtPath<T>(p); if (a) return a; a = make(); AssetDatabase.CreateAsset(a, p); return a; }

    [MenuItem("Sprint/Configurar proyecto")]
    public static void Setup()
    {
        Directory.CreateDirectory(Dir); AssetDatabase.Refresh();
        var data = Asset("Renderer", ScriptableObject.CreateInstance<UniversalRendererData>); data.renderingMode = RenderingMode.Forward; data.depthPrimingMode = DepthPrimingMode.Disabled; data.copyDepthMode = CopyDepthMode.AfterTransparents; if (!data.postProcessData) data.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
        if (!data.rendererFeatures.Any(f => f is PostFeature)) { var f = ScriptableObject.CreateInstance<PostFeature>(); f.name = "Sprint Post"; f.shader = Shader.Find("Sprint/Post"); AssetDatabase.AddObjectToAsset(f, data); data.rendererFeatures.Add(f); data.SetDirty(); EditorUtility.SetDirty(data); }
        var urp = Asset("Urp", () => UniversalRenderPipelineAsset.Create(data)); urp.supportsHDR = true; urp.hdrColorBufferPrecision = HDRColorBufferPrecision._32Bits; urp.msaaSampleCount = 4; urp.shadowDistance = 85; urp.shadowCascadeCount = 1; urp.mainLightShadowmapResolution = 2048; urp.supportsCameraDepthTexture = false; urp.supportsCameraOpaqueTexture = false; urp.useSRPBatcher = true; urp.upscalingFilter = UpscalingFilterSelection.Linear;
        var so = new SerializedObject(urp); void Set(string k, Action<SerializedProperty> f) { var p = so.FindProperty(k); if (p != null) f(p); else Debug.LogWarning("URP sin " + k); } Set("m_MainLightShadowsSupported", p => p.boolValue = true); Set("m_SoftShadowsSupported", p => p.boolValue = true); Set("m_SoftShadowQuality", p => p.intValue = 1); Set("m_AdditionalLightsRenderingMode", p => p.intValue = 0); Set("m_ShadowDepthBias", p => p.floatValue = 1); Set("m_ShadowNormalBias", p => p.floatValue = 1); so.ApplyModifiedPropertiesWithoutUndo(); EditorUtility.SetDirty(urp);
        GraphicsSettings.defaultRenderPipeline = urp; int q0 = QualitySettings.GetQualityLevel(); for (int i = 0; i < QualitySettings.names.Length; i++) { QualitySettings.SetQualityLevel(i, false); QualitySettings.renderPipeline = urp; QualitySettings.vSyncCount = 0; QualitySettings.anisotropicFiltering = AnisotropicFiltering.Enable; } QualitySettings.SetQualityLevel(q0, false);
        string tss = $"{Dir}/Theme.tss"; if (!File.Exists(tss)) { File.WriteAllText(tss, "@import url(\"unity-theme://default\");\n"); AssetDatabase.ImportAsset(tss); } var theme = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>(tss);
        PanelSettings Panel(string n) { var p = Asset(n, ScriptableObject.CreateInstance<PanelSettings>); p.themeStyleSheet = theme; EditorUtility.SetDirty(p); return p; } var ui = Panel("Panel"); var big = Panel("BigScreen");

        var sc = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single); var cam = new GameObject("Camera").AddComponent<Camera>(); cam.tag = "MainCamera"; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black; cam.allowHDR = true; cam.gameObject.AddComponent<AudioListener>(); var cd = cam.GetUniversalAdditionalCameraData(); cd.renderPostProcessing = false; cd.renderShadows = true;
        var go = new GameObject("Game"); var doc = go.AddComponent<UIDocument>(); doc.panelSettings = ui; var g = go.AddComponent<Game>(); g.cam = cam; g.document = doc; g.screenPanel = big; g.shaders = Names.Select(n => Shader.Find("Sprint/" + n)).ToArray(); if (g.shaders.Any(s => !s)) throw new Exception("Falta un shader de Sprint");
        RenderSettings.skybox = null; RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = Color.black; RenderSettings.fog = false; EditorSceneManager.SaveScene(sc, Scene); EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Scene, true) }; Player(); AssetDatabase.SaveAssets(); Debug.Log("SPRINT configurado");
    }
    static void Player()
    {
        PlayerSettings.companyName = "JasubiP"; PlayerSettings.productName = "Sprint"; PlayerSettings.bundleVersion = "1.2.0"; PlayerSettings.colorSpace = ColorSpace.Linear; PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.jasubip.sprint"); PlayerSettings.Android.bundleVersionCode = 5; PlayerSettings.Android.minSdkVersion = (AndroidSdkVersions)28; PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevelAuto; PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
        PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP); PlayerSettings.SetIl2CppCompilerConfiguration(NamedBuildTarget.Android, Il2CppCompilerConfiguration.Release); PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.Android, ManagedStrippingLevel.Low); PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false); PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan, GraphicsDeviceType.OpenGLES3 });
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation; PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true; PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false; PlayerSettings.Android.renderOutsideSafeArea = true; PlayerSettings.statusBarHidden = true; PlayerSettings.gcIncremental = true; PlayerSettings.Android.optimizedFramePacing = true; PlayerSettings.MTRendering = true; PlayerSettings.stripEngineCode = true; PlayerSettings.SplashScreen.show = false; PlayerSettings.SplashScreen.showUnityLogo = false;
        Texture2D Icon(string n) => AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Icons/{n}.png"); var ic = Icon("icon-512"); PlayerSettings.SetIcons(NamedBuildTarget.Unknown, new[] { ic }, IconKind.Any); foreach (var kind in PlayerSettings.GetSupportedIconKinds(NamedBuildTarget.Android)) { var set = PlayerSettings.GetPlatformIcons(NamedBuildTarget.Android, kind); foreach (var i in set) { if (i.maxLayerCount > 1) i.SetTextures(Icon("maskable-512"), Icon("maskable-512")); else i.SetTexture(ic); } PlayerSettings.SetPlatformIcons(NamedBuildTarget.Android, kind, set); }
        // Los materiales nacen al cargar la pista, así que Unity no ve quién usa objetos repetidos: se guardan todas las variantes.
        var gs = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]); gs.FindProperty("m_InstancingStripping").intValue = 2; gs.ApplyModifiedPropertiesWithoutUndo();
        var ps = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]); var ih = ps.FindProperty("activeInputHandler"); if (ih != null) { ih.intValue = 1; ps.ApplyModifiedPropertiesWithoutUndo(); }
    }

    // La llave de firma nunca vive en el repo: llega por variables de entorno.
    public static void Android()
    {
        string Env(string k) => Environment.GetEnvironmentVariable(k) ?? ""; string outp = Env("SPRINT_APK"); if (outp == "") outp = "../_out/unity/sprint.apk"; Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outp))); bool key = Env("SPRINT_KEYSTORE") != ""; PlayerSettings.Android.useCustomKeystore = key;
        if (key) { PlayerSettings.Android.keystoreName = Env("SPRINT_KEYSTORE"); PlayerSettings.Android.keystorePass = Env("SPRINT_KEYSTORE_PASS"); PlayerSettings.Android.keyaliasName = Env("SPRINT_KEY_ALIAS"); PlayerSettings.Android.keyaliasPass = Env("SPRINT_KEYSTORE_PASS"); }
        EditorUserBuildSettings.buildAppBundle = false; EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.ASTC; var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { Scene }, locationPathName = outp, target = BuildTarget.Android, targetGroup = BuildTargetGroup.Android, options = Env("SPRINT_DEV") != "" ? BuildOptions.Development : BuildOptions.CompressWithLz4HC });
        PlayerSettings.Android.useCustomKeystore = false; PlayerSettings.Android.keystoreName = PlayerSettings.Android.keyaliasName = ""; AssetDatabase.SaveAssets(); Debug.Log($"SPRINT APK {r.summary.result} {r.summary.totalSize / 1048576} MB en {r.summary.totalTime.TotalSeconds:0} s"); if (r.summary.result != BuildResult.Succeeded) EditorApplication.Exit(1);
    }
}
