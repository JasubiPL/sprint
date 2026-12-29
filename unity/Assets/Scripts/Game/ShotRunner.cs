#if UNITY_EDITOR
using System;
using System.Collections;
using System.IO;
using Sprint.Core;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;

namespace Sprint
{
// Lo arranca Editor/Shots.cs al entrar en modo de juego.
public sealed class ShotRunner : MonoBehaviour
{
    static string Env(string k, string d) { var v = Environment.GetEnvironmentVariable(k); return string.IsNullOrEmpty(v) ? d : v; }
    RenderTexture rt, ui; string dir; int errors;
    void Awake()
    {
        DontDestroyOnLoad(gameObject); Application.logMessageReceived += (m, s, t) => { if (t is LogType.Error or LogType.Exception or LogType.Assert) errors++; }; dir = Env("SPRINT_OUT", "../_out/unity/shots"); Directory.CreateDirectory(dir); var z = Env("SPRINT_SIZE", "1688x780").Split('x'); View.Fake = new Vector2Int(int.Parse(z[0]), int.Parse(z[1])); View.FakeSafe = new Rect(0, 0, View.Width, View.Height);
        rt = new RenderTexture(View.Width, View.Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.Create(); Controls.Force = Env("SPRINT_TOUCH", "1") == "1"; Game.Seed = 7; var g = Game.I; g.cam.targetTexture = rt; ui = new RenderTexture(View.Width, View.Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); ui.Create(); g.document.panelSettings.targetTexture = ui; g.document.panelSettings.clearColor = true; g.document.panelSettings.colorClearValue = Color.clear; Ui.ForceScale = View.Height / 390f; g.document.panelSettings.scale = Ui.ForceScale; g.Quality(); StartCoroutine(Go());
    }
    Color32[] Read(RenderTexture r) { var old = RenderTexture.active; RenderTexture.active = r; var t = new Texture2D(r.width, r.height, TextureFormat.RGBA32, false); t.ReadPixels(new Rect(0, 0, r.width, r.height), 0, 0); RenderTexture.active = old; var c = t.GetPixels32(); Destroy(t); return c; }
    // La interfaz va aparte y con alfa premultiplicado: se combina aquí en luz lineal, como en pantalla.
    void Save(string n)
    {
        var a = Read(rt); var b = Read(ui); var lin = new float[256]; for (int i = 0; i < 256; i++) lin[i] = Mathf.GammaToLinearSpace(i / 255f);
        byte Mix(byte x, byte y, float k) => (byte)Mathf.RoundToInt(Mathf.Clamp01(Mathf.LinearToGammaSpace(lin[y] + lin[x] * k)) * 255);
        for (int i = 0; i < a.Length; i++) { float k = 1 - b[i].a / 255f; a[i] = new Color32(Mix(a[i].r, b[i].r, k), Mix(a[i].g, b[i].g, k), Mix(a[i].b, b[i].b, k), 255); }
        var t = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false); t.SetPixels32(a); File.WriteAllBytes(Path.Combine(dir, n + ".png"), t.EncodeToPNG()); Destroy(t); Debug.Log("SHOT " + n);
    }
    IEnumerator Frames(int n) { for (int i = 0; i < n; i++) yield return null; }
    IEnumerator Go()
    {
        var g = Game.I; while (g.Ui.Loading) yield return null; int k = 0;
        foreach (var it in Env("SPRINT_SHOTS", "menu").Split(';'))
        {
            var a = it.Split(':'); string name = $"{k++:00}-{it.Replace(':', '-')}";
            if (a[0] == "menu") { yield return Frames(20); Save(name); continue; }
            if (a[0] == "race") { g.Ui.OpenTrackSheet(); yield return Frames(8); Save(name); g.Ui.CloseSheet(); continue; }
            if (a[0] == "settings") { g.Ui.SetTab(a.Length > 1 ? a[1] : "ctl"); yield return Frames(8); Save(name); g.Ui.CloseSheet(); continue; }
            if (a[0] == "car") { g.Set.car = a[1]; g.Set.color = a.Length > 2 ? "#" + a[2] : ""; g.Ui.Refresh(); continue; }
            if (a[0] == "set") { g.Set.dir = a[1]; if (a.Length > 2) g.Set.throttle = a[2]; continue; }
            if (g.Set.track != a[0] || g.Race == null || g.Phase == "done") { if (g.Race != null) g.ToMenu(); g.Set.track = a[0]; g.Auto = true; float t0 = Time.realtimeSinceStartup; g.Run(); yield return null; while (g.Busy) yield return null; Debug.Log($"SHOT carga {a[0]} {Time.realtimeSinceStartup - t0:0.0} s"); g.ManualDt = 1 / 30f; }
            if (a.Length > 1 && a[1] == "pause") { g.Pause(true); yield return Frames(8); Save(name); g.Pause(false); continue; }
            if (a.Length > 1 && a[1] == "intro") { yield return Frames(a.Length > 2 ? int.Parse(a[2]) : 30); Save(name); continue; }
            if (a.Length > 1 && a[1] == "end") { while (g.Phase != "done") yield return null; yield return Frames(8); Save(name); continue; }
            // Suelta los controles en pleno vuelo: la nave debe seguir acelerando sola.
            if (a.Length > 1 && a[1] == "hands")
            {
                g.SkipIntro(); while (!(g.Phase == "go" && g.Race.Player.Air)) yield return null; g.Auto = false; var q = g.Race.Player;
                for (int i = 0; i < 4; i++) { Debug.Log($"SHOT manos {it} {i}s v={q.Speed * 3.6:0} km/h gas={q.Thr:0.00} vuelo={q.Air}"); yield return Frames(30); } Save(name); g.Auto = true; continue;
            }
            g.SkipIntro(); float s = a.Length > 1 ? float.Parse(a[1], System.Globalization.CultureInfo.InvariantCulture) : 10; if (a.Length > 2) g.SetCam(int.Parse(a[2])); while (g.Phase != "go" && g.Phase != "finish" && g.Phase != "done") yield return null; if (a.Length > 3) while (g.Race != null && g.Race.Player.Form <= 0) yield return null; while (g.Race != null && g.Race.Time < s && a.Length <= 3) yield return null; if (a.Length > 3) yield return Frames(int.Parse(a[3])); yield return Frames(2); Save(name); var p = g.Race.Player; Debug.Log($"SHOT datos {it} t={g.Race.Time:0.0} v={p.Speed * 3.6:0} km/h pos=({p.X:0.0},{p.Y:0.0},{p.Z:0.0}) lugar={p.Place}");
        }
        Debug.Log($"SHOT fin errores={errors}"); SessionState.SetBool("shots", false); EditorApplication.Exit(0);
    }
}
}
#endif
