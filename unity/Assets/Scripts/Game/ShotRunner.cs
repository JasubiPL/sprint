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
    RenderTexture rt, ui; string dir; int errors; float limit = float.MaxValue; bool broken;
    // Un error aquí corta la corrutina y Unity se quedaría abierto para siempre: mejor salir con aviso.
    void Update() { if (!broken && Time.realtimeSinceStartup < limit) return; var g = Game.I; Debug.Log($"SHOT cortado: {(broken ? "error" : "tardó demasiado")} fase={g.Phase} sala={g.Room?.Status} {g.Room?.Phase} jugadores={g.Room?.Mates.Count}"); Save("cortado"); SessionState.SetBool("shots", false); EditorApplication.Exit(1); }
    void Awake()
    {
        DontDestroyOnLoad(gameObject); Application.logMessageReceived += (m, s, t) => { if (t is LogType.Error or LogType.Exception or LogType.Assert) errors++; if (t == LogType.Exception && s.Contains("ShotRunner")) broken = true; }; dir = Env("SPRINT_OUT", "../_out/unity/shots"); Directory.CreateDirectory(dir); var z = Env("SPRINT_SIZE", "1688x780").Split('x'); View.Fake = new Vector2Int(int.Parse(z[0]), int.Parse(z[1])); View.FakeSafe = new Rect(0, 0, View.Width, View.Height);
        rt = new RenderTexture(View.Width, View.Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); rt.Create(); Controls.Force = Env("SPRINT_TOUCH", "1") == "1"; Game.Seed = 7; ui = new RenderTexture(View.Width, View.Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB); ui.Create(); Hook(); StartCoroutine(Go());
    }
    void Hook()
    {
        var g = Game.I; g.cam.targetTexture = rt; g.document.panelSettings.targetTexture = ui; g.document.panelSettings.clearColor = true; g.document.panelSettings.colorClearValue = Color.clear; Ui.ForceScale = View.Height / 390f; g.document.panelSettings.scale = Ui.ForceScale; g.Quality();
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
        Wav("sound", tape.A.ToArray(), 0, tape.Ch, hz); g.ToMenu();
    }
    // fly:pista:auto graba desde 4 s antes del primer despegue hasta 9 s después, y anota la fuerza antes y durante el vuelo.
    IEnumerator Hear(string name, string track, string car)
    {
        var g = Game.I; if (g.Race != null) g.ToMenu(); g.Set.track = track; g.Set.car = car; g.Set.color = ""; g.Auto = true; g.Run(); yield return null; while (g.Busy) yield return null; g.ManualDt = 0; g.SkipIntro(); while (g.Phase != "go") yield return null;
        var tape = g.cam.gameObject.AddComponent<Tape>(); int hz = AudioSettings.outputSampleRate; var p = g.Race.Player; while (!p.Air) yield return null; int cut; lock (tape.A) cut = tape.A.Count; yield return new WaitForSecondsRealtime(9); Destroy(tape); float[] a; lock (tape.A) a = tape.A.ToArray(); int from = Mathf.Max(0, cut - 4 * hz * tape.Ch);
        double Rms(int i, int j) { double s = 0; for (int k = i; k < j; k++) s += a[k] * a[k]; return Math.Sqrt(s / Math.Max(1, j - i)); } float peak = 0; for (int i = from; i < a.Length; i++) peak = Mathf.Max(peak, Mathf.Abs(a[i]));
        Wav(name, a, from, tape.Ch, hz); Debug.Log($"SHOT vuelo {car}: auto {Rms(cut - 3 * hz * tape.Ch, cut - hz * tape.Ch):0.000}, nave {Rms(cut + 3 * hz * tape.Ch, cut + 8 * hz * tape.Ch):0.000}, pico {peak:0.00}"); g.ToMenu();
    }
    void Wav(string name, float[] a, int from, int ch, int hz) { using var w = new BinaryWriter(File.Create(Path.Combine(dir, name + ".wav"))); int n = a.Length - from; void S(string s) => w.Write(System.Text.Encoding.ASCII.GetBytes(s)); S("RIFF"); w.Write(36 + n * 2); S("WAVEfmt "); w.Write(16); w.Write((short)1); w.Write((short)ch); w.Write(hz); w.Write(hz * ch * 2); w.Write((short)(ch * 2)); w.Write((short)16); S("data"); w.Write(n * 2); for (int i = from; i < a.Length; i++) w.Write((short)(Mathf.Clamp(a[i], -1, 1) * 32767)); }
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
    // Con amigos: recorre cuenta, puertas, sala, carrera y resultados con dos amigos simulados. Necesita tools/web/rooms.mjs y SPRINT_ROOMS con su dirección.
    sealed class Bot { public Account Account = new Account(false); public Room Room; public Race Race; public long Green; double last; public string Car, Color;
        public void Join(string code)
        {
            Room = new Room(Account); Room.Started = (t, g) => { Green = 0; var c = Catalog.Track(t); Race = new Race(c, Catalog.Cars, g.ConvertAll(m => new Racer { Seat = m.Id, Name = m.Name, Car = m.Car, Color = m.Color, Me = m.Id == Room.Id }), c.Course.laps, true, new Rng(5 + Room.Id)); Race.OnFinish = b => Room.Finish(b.FinishTime, b.Best); Room.Frozen = true; Room.Loaded(); };
            Room.Go = (x, g) => Green = g; Room.Results = _ => Room.Frozen = false; Room.Join(code, Car, Color);
        }
        // Corre al reloj de la sala, como un equipo de verdad.
        public void Update() { Room.Update(); if (Race == null || Green == 0 || Room.Now < Green) return; if (!Race.Started) { Race.Start(); last = 0; } double t = (Room.Now - Green) / 1000; for (int i = 0; i < 60 && last < t; i++) { Race.Step(1 / 120.0, new CarInput(), true); last += 1 / 120.0; } Room.Send(Race.Player, Room.Now - Green); }
    }
    IEnumerator Friends(string name, string track, bool end)
    {
        Account.Url = Env("SPRINT_ROOMS", "http://127.0.0.1:8791"); var g = Game.I; if (g.Race != null) g.ToMenu(); g.ManualDt = 0; g.Account.Close(); g.Ui.SignIn(); yield return Frames(8); Save(name + "-cuenta"); g.Ui.SignIn("", "", true, "Rayo_27", "clave-larga"); yield return Frames(8); Save(name + "-crear");
        var t = g.Account.Open(true, "Rayo_27", "clave-larga"); while (!t.IsCompleted) yield return null; if (t.IsFaulted) throw t.Exception.InnerException; g.Ui.Doors(); yield return Frames(8); Save(name + "-puertas"); string code = Room.NewCode(); g.JoinRoom(code); while (g.Room.Status != "on") yield return null; yield return Frames(8); Save(name + "-sola");
        var bots = new List<Bot> { new Bot { Car = "u9", Color = "#5e22b0" }, new Bot { Car = "sf90", Color = "" } }; int n = 0; bool run = true; IEnumerator Drive() { while (run) { foreach (var b in bots) if (b.Room != null) b.Update(); yield return null; } }
        foreach (var b in bots) { t = b.Account.Open(true, new[] { "Fer_Racer", "Lupita99" }[n++], "clave-larga"); while (!t.IsCompleted) yield return null; b.Join(code); } StartCoroutine(Drive());
        while (g.Room.Mates.Count < 3) yield return null; g.Room.SetTrack(track); while (g.Room.Track != track) yield return null; yield return Frames(20); Save(name + "-sala"); g.Ui.CloseSheet(); yield return Frames(20); Save(name + "-taller"); g.Ui.Lobby();
        g.Auto = true; g.Room.Start(); while (g.Phase != "wait") yield return null; yield return Frames(20); Save(name + "-espera"); while (g.Phase != "go") yield return null; foreach (int s in new[] { 3, 12 }) { while (g.Race.Time < s) yield return null; Save($"{name}-{s}s"); }
        double worst = 0; foreach (var c in g.Race.Cars) if (c.Remote != null) { var b = bots.Find(q => q.Room.Id == c.Seat); var r = b.Race.Player; worst = Math.Max(worst, Math.Sqrt((c.X - r.X) * (c.X - r.X) + (c.Y - r.Y) * (c.Y - r.Y))); } Debug.Log($"SHOT amigos directo={g.Room.IsDirect(bots[0].Room.Id)} error={worst:0.00} m lugar={g.Race.Player.Place} orden={string.Join(",", g.Race.Order.ConvertAll(Game.Name))}");
        g.Pause(true); yield return Frames(8); Save(name + "-menu"); double at = g.Race.Time; yield return new WaitForSecondsRealtime(1); Debug.Log($"SHOT la carrera sigue con el menú abierto: {g.Race.Time - at:0.0} s"); g.Pause(false);
        if (end) { while (g.Phase != "done") yield return null; yield return Frames(8); Save(name + "-meta"); while (!g.Final) yield return null; yield return Frames(8); Save(name + "-final"); g.ToMenu(); g.Ui.Lobby(); while (g.Room.Phase != "lobby") yield return null; yield return Frames(20); Save(name + "-otra"); } else { bots[0].Room.Leave(); bots[0].Room = null; yield return new WaitForSecondsRealtime(2); Save(name + "-salio"); }
        run = false; yield return null; foreach (var b in bots) b.Room?.Leave(); g.LeaveRoom(); g.Auto = true;
    }
    // host:CÓDIGO:pista abre una sala y espera a otro equipo, por ejemplo una versión de desarrollo en el emulador. Mide lo que llega de él.
    IEnumerator Host(string name, string code, string track)
    {
        Account.Url = Env("SPRINT_ROOMS", "http://127.0.0.1:8791"); var g = Game.I; g.ManualDt = 0; g.Account.Close(); var t = g.Account.Open(true, "PC_" + UnityEngine.Random.Range(1000, 9999), "clave-larga"); while (!t.IsCompleted) yield return null; if (t.IsFaulted) throw t.Exception.InnerException;
        g.JoinRoom(code); while (g.Room.Status != "on") yield return null; Debug.Log("SHOT sala lista " + code); while (g.Room.Mates.Count < 2) yield return null; int id = g.Room.Mates.Find(m => m.Id != g.Room.Id).Id; g.Room.SetTrack(track); for (float w = 0; w < 6 && !g.Room.IsDirect(id); w += Time.unscaledDeltaTime) yield return null; Save(name + "-sala");
        int n = 0; var old = g.Room.State; g.Room.State = (i, a) => { n++; old(i, a); }; g.Auto = true; g.Room.Start(); while (g.Phase != "go") yield return null; n = 0; double last = 0; int had = 0; foreach (int s in new[] { 4, 14, 24 }) { while (g.Race.Time < s) yield return null; var c = g.Race.Cars.Find(q => q.Remote != null); Debug.Log($"SHOT equipo {c.Nick} a los {s} s: directo={g.Room.IsDirect(c.Seat)} {(n - had) / (g.Race.Time - last):0} posiciones/s, {c.Speed * 3.6:0} km/h, {c.Pr.S:0} m"); had = n; last = g.Race.Time; Save($"{name}-{s}s"); }
        g.LeaveRoom();
    }
    // season baja la temporada de SPRINT_SEASON (tools/unity/content.mjs serve), vuelve a cargar y sigue con ella. season:off la quita.
    IEnumerator Temporada(string name, bool on)
    {
        var g = Game.I; if (g.Race != null) g.ToMenu(); g.ManualDt = 0; if (!on) Content.Discard();
        else
        {
            Season.Feed = Env("SPRINT_SEASON", Season.Feed); yield return Season.Check(true); Debug.Log($"SHOT temporada {Season.Name} {Season.State} {Season.Megas}"); if (Season.State != Season.Step.Ask) { broken = true; yield break; } g.Ui.SeasonSheet(); yield return Frames(8); Save(name + "-aviso"); g.Ui.CloseSheet(); float t = Time.realtimeSinceStartup; g.GetSeason(); bool shot = false;
            while (Season.State == Season.Step.Loading) { if (!shot && Season.Part > .3f) { shot = true; Save(name + "-bajando"); } yield return null; } Debug.Log($"SHOT temporada {Season.State} en {Time.realtimeSinceStartup - t:0.0} s"); if (Season.State != Season.Step.Ready) { broken = true; yield break; } Season.Told = false; yield return Frames(8); Save(name + "-lista");
        }
        g.Reload(); while (g) yield return null; while (!Game.I || Game.I == g) yield return null; Hook(); yield return Frames(12); Save(name + "-carga"); while (Game.I.Ui.Loading) yield return null; yield return Frames(20); Save(name + "-menu");
        Debug.Log($"SHOT contenido {Catalog.Theme.content} autos={Catalog.Cars.Length} pistas={Catalog.Courses.Length} pinturas={Catalog.Paints.Length} música={(Content.Clip("Audio/" + Catalog.Theme.music) ? Content.Clip("Audio/" + Catalog.Theme.music).length : 0):0.0} s");
    }
    byte[] Png(Color32[] a) { var t = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false); t.SetPixels32(a); var d = t.EncodeToPNG(); Destroy(t); return d; }
    IEnumerator Frames(int n) { for (int i = 0; i < n; i++) yield return null; }
    IEnumerator Go()
    {
        var g = Game.I; while (g.Ui.Loading) yield return null; int k = 0;
        foreach (var it in Env("SPRINT_SHOTS", "menu").Split(';'))
        {
            g = Game.I; var a = it.Split(':'); string name = $"{k++:00}-{it.Replace(':', '-')}";
            if (a[0] == "menu") { yield return Frames(20); Save(name); continue; }
            if (a[0] == "race") { g.Ui.OpenTrackSheet(); yield return Frames(8); Save(name); g.Ui.CloseSheet(); continue; }
            if (a[0] == "settings") { g.Ui.SetTab(a.Length > 1 ? a[1] : "ctl"); yield return Frames(8); Save(name); g.Ui.CloseSheet(); continue; }
            // Aviso de versión nueva: update:9.9.9 lo muestra sin internet, y update:web pregunta al sitio.
            if (a[0] == "update") { if (a[1] == "web") { yield return Updates.Check(); Debug.Log($"SHOT sitio nueva={Updates.Latest ?? "ninguna"}"); } else Updates.Read($"{{\"version\":\"{a[1]}\"}}"); Updates.Told = false; yield return Frames(8); Save(name); g.Ui.CloseSheet(); continue; }
            if (a[0] == "car") { g.Set.car = a[1]; g.Set.color = a.Length > 2 ? "#" + a[2] : ""; g.Ui.Refresh(); continue; }
            if (a[0] == "set") { g.Set.dir = a[1]; if (a.Length > 2) g.Set.throttle = a[2]; continue; }
            if (a[0] == "friends") { bool end = a.Length > 2 && a[2] == "end"; limit = Time.realtimeSinceStartup + (end ? 420 : 120); yield return Friends(name, a.Length > 1 ? a[1] : "circuito", end); limit = float.MaxValue; continue; }
            if (a[0] == "host") { limit = Time.realtimeSinceStartup + 400; yield return Host(name, a[1], a.Length > 2 ? a[2] : "circuito"); limit = float.MaxValue; continue; }
            if (a[0] == "season") { limit = Time.realtimeSinceStartup + 120; yield return Temporada(name, a.Length < 2 || a[1] != "off"); limit = float.MaxValue; continue; }
            if (a[0] == "fly") { yield return Hear(name, a[1], a[2]); continue; }
            if (a[0] == "sound") { yield return Listen(a.Length < 2); continue; }
            if (a[0] == "cine") { yield return Cine(a[1]); continue; }
            if (g.Set.track != a[0] || g.Race == null || g.Phase == "done") { if (g.Race != null) g.ToMenu(); g.Set.track = a[0]; g.Auto = true; float t0 = Time.realtimeSinceStartup; g.Run(); yield return null; while (g.Busy) yield return null; if (g.Race == null) { broken = true; yield break; } Debug.Log($"SHOT carga {a[0]} {Time.realtimeSinceStartup - t0:0.0} s"); g.ManualDt = 1 / 30f; }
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
