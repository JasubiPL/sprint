#if UNITY_EDITOR
using System;
using System.Collections;
using System.Collections.Generic;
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
    // Graba lo que suena: taller, cambio de auto, botones y salida a carrera. Deja sound.wav y anota en qué segundo pasó cada cosa.
    sealed class Tape : MonoBehaviour { public readonly List<float> A = new List<float>(); public int Ch = 2; void OnAudioFilterRead(float[] d, int c) { Ch = c; lock (A) A.AddRange(d); } }
    IEnumerator Listen(bool song)
    {
        var g = Game.I; if (g.Race != null) g.ToMenu(); g.ManualDt = 0; g.Set.music = song; var tape = g.cam.gameObject.AddComponent<Tape>(); int hz = AudioSettings.outputSampleRate; float Now() { lock (tape.A) return tape.A.Count / (float)(tape.Ch * hz); } void Mark(string n) => Debug.Log($"SHOT sonido {n} {Now():0.00}");
        yield return new WaitForSecondsRealtime(3); Mark("auto"); g.Ui.Turn(-1); yield return new WaitForSecondsRealtime(3); Mark("electrico"); while (Catalog.Car(g.Set.car).engine != "electric") g.Ui.Turn(1); yield return new WaitForSecondsRealtime(3);
        foreach (var k in new[] { "tap", "tick", "back", "paint" }) { Mark(k); Sound.Fx(k); yield return new WaitForSecondsRealtime(1); } Mark("correr"); Sound.Fx("go"); g.Run(); yield return null; while (g.Busy) yield return null; Mark("pista"); yield return new WaitForSecondsRealtime(3); Mark("fin"); Destroy(tape);
        using var w = new BinaryWriter(File.Create(Path.Combine(dir, "sound.wav"))); int n = tape.A.Count; void S(string s) => w.Write(System.Text.Encoding.ASCII.GetBytes(s)); S("RIFF"); w.Write(36 + n * 2); S("WAVEfmt "); w.Write(16); w.Write((short)1); w.Write((short)tape.Ch); w.Write(hz); w.Write(hz * tape.Ch * 2); w.Write((short)(tape.Ch * 2)); w.Write((short)16); S("data"); w.Write(n * 2); foreach (float v in tape.A) w.Write((short)(Mathf.Clamp(v, -1, 1) * 32767)); g.ToMenu();
    }
    // Fijas para la portada: congela la carrera al cruzar el portal y saca al auto, la mezcla y la nave desde la misma cámara.
    // SPRINT_VIEWS="ángulo,altura,distancia,campo,desvío;…" con el ángulo medido desde el frente del auto.
    IEnumerator Cine(string track)
    {
        var g = Game.I; if (g.Race != null) g.ToMenu(); g.Set.track = track; g.Auto = true; g.Run(); yield return null; while (g.Busy) yield return null; g.ManualDt = 1 / 60f; g.SkipIntro();
        while (!(g.Phase == "go" && g.Race.Player.Air && g.Race.Player.Form >= .45)) yield return null; g.Pause(true); var b = g.Race.Player; var r = g.Player.Root.transform; int n = 0;
        foreach (var v in Env("SPRINT_VIEWS", "38,1.2,8,34,0").Split(';'))
        {
            var q = Array.ConvertAll(v.Split(','), x => float.Parse(x, System.Globalization.CultureInfo.InvariantCulture)); var fwd = Vector3.ProjectOnPlane(r.forward, Vector3.up).normalized; var at = r.position + Vector3.up * .6f; var t = g.cam.transform; t.position = at + Quaternion.AngleAxis(q[0], Vector3.up) * fwd * q[2] + Vector3.up * (q[1] - .6f); t.LookAt(at); t.position += t.right * q[4]; g.cam.fieldOfView = q[3];
            foreach (var (f, k) in new[] { (0f, "auto"), (.5f, "mezcla"), (1f, "nave") }) { b.Form = f; for (int i = 0; i < 3; i++) { g.Player.Sync(.2f); yield return null; } File.WriteAllBytes(Path.Combine(dir, $"cine-{track}-{n}-{k}.png"), Png(Read(rt))); Debug.Log($"SHOT cine-{track}-{n}-{k}"); } n++;
        }
        g.Pause(false); g.ManualDt = 0;
    }
    byte[] Png(Color32[] a) { var t = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false); t.SetPixels32(a); var d = t.EncodeToPNG(); Destroy(t); return d; }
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
            // Aviso de versión nueva: update:9.9.9 lo muestra sin internet, y update:web pregunta al sitio.
            if (a[0] == "update") { if (a[1] == "web") { yield return Updates.Check(); Debug.Log($"SHOT sitio nueva={Updates.Latest ?? "ninguna"}"); } else Updates.Read($"{{\"version\":\"{a[1]}\"}}"); Updates.Told = false; yield return Frames(8); Save(name); g.Ui.CloseSheet(); continue; }
            if (a[0] == "car") { g.Set.car = a[1]; g.Set.color = a.Length > 2 ? "#" + a[2] : ""; g.Ui.Refresh(); continue; }
            if (a[0] == "set") { g.Set.dir = a[1]; if (a.Length > 2) g.Set.throttle = a[2]; continue; }
            if (a[0] == "sound") { yield return Listen(a.Length < 2); continue; }
            if (a[0] == "cine") { yield return Cine(a[1]); continue; }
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
