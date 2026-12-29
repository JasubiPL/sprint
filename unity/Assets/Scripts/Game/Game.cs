using System;
using System.Collections;
using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace Sprint
{
    // Arranque, menú y carrera. Sigue las fases de web/js/main.js.
    public sealed class Game : MonoBehaviour
    {
        public Camera cam; public UIDocument document; public Shader[] shaders; public PanelSettings screenPanel;
        public static Game I; public static bool PadUsed; public Config Set; public Sound Audio; public Race Race; public CarModel Player; public World World; public string Phase = "", LoadedTrack = ""; public bool Paused, Busy, Auto; public float PhaseT, Fps;
        Rig rig; Hud hud; Menu menu; public Menu Ui => menu; Controls ctl; Effects fx; readonly List<CarModel> models = new List<CarModel>(); readonly List<Trail> trails = new List<Trail>(); BigScreen screen; int lit, place, hudN; float cheer, finT, acc, emit, jitter, blend, ft = 16, ftN; const float Step = 1 / 120f; float scale = 1;
        public string TrackId => Set.track; public bool InRace => Race != null;

        void Awake()
        {
            I = this; Set = Config.Load(); Catalog.Load(); if (Array.Find(Catalog.Cars, c => c.id == Set.car) == null) Set.car = "c750"; if (Array.Find(Catalog.Courses, c => c.id == Set.track) == null) Set.track = Catalog.Courses[0].id;
            Application.targetFrameRate = 60; QualitySettings.vSyncCount = 0; Screen.sleepTimeout = SleepTimeout.NeverSleep; cam.enabled = false; rig = new Rig(cam); Audio = new Sound { Volume = Set.sound ? 1 : 0 }; Controls.Vibrate = Set.vibrate; Quality();
            var ui = new Ui(document); hud = new Hud(ui, this); menu = new Menu(ui, this); ctl = new Controls(hud, Set); menu.Open(); if (!Application.isEditor) StartCoroutine(Updates.Check());
        }
        public void Quality()
        {
            if (GraphicsSettings.currentRenderPipeline is not UniversalRenderPipelineAsset a) return; bool hi = Set.q != "movil"; float mp = hi ? 2.1f : 1.25f; scale = 1; a.renderScale = Mathf.Clamp(Mathf.Sqrt(mp * 1e6f / Mathf.Max(1, View.Width * View.Height)), .45f, 1);
            baseScale = a.renderScale; a.msaaSampleCount = hi ? 4 : 2; a.mainLightShadowmapResolution = hi ? 2048 : 1024; a.shadowDistance = hi ? 85 : 55; if (World != null) World.FewFans = !hi;
        }
        float baseScale = 1;

        // ---------- carrera
        public void Run() { if (!Busy) StartCoroutine(Begin()); }
        IEnumerator Begin()
        {
            Busy = true; menu.CloseSheet(); menu.Loader(true, "Preparando la pista"); yield return null; yield return null; string err = null; var track = Catalog.Track(Set.track);
            Clean(); if (LoadedTrack != Set.track) { World?.Dispose(); World = null; LoadedTrack = ""; yield return null; yield return Resources.UnloadUnusedAssets(); GC.Collect(); try { World = new World(Set.track); LoadedTrack = Set.track; } catch (Exception e) { Debug.LogException(e); err = e.Message; } Quality(); }
            if (err == null) { menu.Loader(true, "Afinando motores"); yield return null; }
            if (err == null)
                try
                {
                    World.SetGates(track.Air); Race = new Race(track, Catalog.Cars, Set.car, Set.rivals, Set.level, track.Course.laps, Set.assist, Set.color, new Rng(Seed ?? Environment.TickCount & 0xffffff)); bool fly = track.Course.flight;
                    foreach (var b in Race.Cars)
                    {
                        string col = b.IsPlayer ? string.IsNullOrEmpty(Set.color) ? Catalog.Stock(b.Id) : Set.color : Catalog.Stock(b.Id, b.Variant > 0 ? 1 : b.Id == Set.car ? 1 : 0); b.Color = col; var m = new CarModel(b, CarModel.Lin(col), col == Catalog.Stock(b.Id), fly, b.IsPlayer ? "medium" : "low"); models.Add(m); if (fly) trails.Add(new Trail(m));
                        if (b.IsPlayer) { Player = m; b.OnGate = OnGate; b.OnForm = OnForm; b.OnShift = _ => rig.Shake = Mathf.Max(rig.Shake, .12f); } m.Interpolate(1); m.Sync(.016f);
                    }
                    fx = new Effects(track, World.Head.weather); Race.OnLap = OnLap; Race.OnFinish = OnFinish; Audio.SetCars(Race.Cars); if (World.Screens.Count > 0) { screen ??= new BigScreen(screenPanel); World.SetScreen(screen.Texture); }
                }
                catch (Exception e) { Debug.LogException(e); err = e.Message; }
            if (err != null) { Clean(); Busy = false; menu.Loader(true, "No se pudo abrir la pista: " + err); yield return new WaitForSeconds(4); menu.Loader(false); menu.Open(); yield break; }
            Phase = "intro"; PhaseT = 0; lit = 0; acc = 0; finT = 0; Paused = false; cheer = .25f; place = 0; jitter = UnityEngine.Random.value * .9f; World.Lamps(0); rig.Reset(); menu.Close(); hud.Begin(Race); ctl.Reset(); cam.enabled = true; Draw(); Busy = false; ft = 16; ftN = -90; yield return null; menu.Loader(false);
        }
        public static long? Seed;
        void Clean() { foreach (var m in models) m.Dispose(); foreach (var t in trails) t.Dispose(); models.Clear(); trails.Clear(); fx?.Dispose(); fx = null; Audio.ClearCars(); Race = null; Player = null; }
        public void ToMenu() { Paused = false; Clean(); Phase = ""; cam.enabled = false; hud.Show(false); menu.Open(); }
        public void Pause(bool v) { if (Race == null || Phase is "done" or "finish" || Busy) return; Paused = v; if (v) menu.PauseSheet(); else { menu.CloseSheet(); ctl.Reset(); } hud.Show(!v); }
        public void ResetCar() { if (Phase == "go" && !Paused) { Race.ResetPlayer(); rig.Cut(); } }
        public void NextCam() => rig.Mode = (rig.Mode + 1) % 4;
        public void SetCam(int m) => rig.Mode = m;
        public void SkipIntro() { if (Phase == "intro") PhaseT = 99; }
        string Key => Set.track == "circuito" ? Set.car : Set.track + ":" + Set.car;
        public float Record => Set.Best(Key);
        public static string Name(CarBody c) => c.Spec.name;

        IEnumerator Later(float t, Action f) { yield return new WaitForSeconds(t); f(); }
        void OnForm(bool up)
        {
            if (Phase != "go") return; rig.Shake = Mathf.Max(rig.Shake, .5f); cheer = Mathf.Max(cheer, .8f); Audio.Shot("bov", .5f, up ? .7f : .5f); var n = up ? new[] { 330, 440, 587, 880 } : new[] { 880, 587, 440, 330 }; for (int i = 0; i < 4; i++) { int f = n[i]; StartCoroutine(Later(i * .095f, () => Audio.Beep(f, .16f, .1f))); } Controls.Buzz(60, 160);
            var r = Race; if (up) StartCoroutine(Later(1.1f, () => { if (Phase == "go" && Race == r && r.Player.Air) hud.Toast("Modo avión", Controls.HasTouch ? "Acelera sola. Sube, baja y pasa por las postas" : "Acelera sola. Espacio sube, Shift baja. Pasa por las postas", 1.5f); }));
            else hud.Toast("Modo auto", $"{Race.Player.Gates} de {Race.Track.Air.At(Race.Player.Pr.S).Gates.Length} postas", 1.6f);
        }
        void OnGate(int i, bool hit, Airway leg) { if (Phase != "go") return; World.Pass(leg.Index, i, hit); if (hit) { Audio.Beep(880 + i * 40, .12f, .14f); Audio.Shot("bov", .22f, 1.5f); Controls.Buzz(25); } else hud.Toast("", $"Posta {i + 1} perdida", 1); }
        void OnLap(CarBody c, double t, int lap)
        {
            if (!c.IsPlayer) { Draw(); return; } bool rec = t < Record; if (rec) { Set.SetBest(Key, (float)t); Set.Save(); } bool lastLap = lap == Race.Laps - 1;
            if (lap < Race.Laps) { hud.Toast(lastLap ? "Última vuelta" : Catalog.Fmt(t), lastLap ? Catalog.Fmt(t) + (rec ? ", tu mejor vuelta" : "") : rec ? "Tu mejor vuelta con este auto" : "Vuelta " + lap, 2.2f); Audio.Beep(lastLap ? 990 : 760, .22f, .12f); } cheer = 1; Draw();
        }
        void OnFinish(CarBody c) { Draw(); if (!c.IsPlayer) return; Phase = "finish"; finT = 0; place = c.Place; cheer = 1.4f; rig.Cut(); hud.Toast(place == 1 ? "¡Ganaste!" : place + ".º lugar", Catalog.Fmt(c.FinishTime), 3.6f); hud.TouchPads(false); }
        void Draw() { if (World != null && World.Screens.Count > 0) screen?.Draw(Race); }

        void Tick(float dt)
        {
            PhaseT += dt; var p = Race.Player;
            if (Phase == "intro" && (ctl.Tapped && PhaseT > .4f || PhaseT > 6.7f)) { Phase = "lights"; PhaseT = 0; rig.Cut(); lit = 0; hud.Lights(0); if (Controls.HasTouch && Set.tips < 3) { Set.tips++; Set.Save(); hud.Toast("", Set.throttle == "auto" ? "Gira con el pulgar izquierdo. El auto acelera solo." : "Desliza de Gas a Derrape para cruzar el auto sin soltar el acelerador.", 4); } }
            if (Phase == "lights")
            {
                int n = Mathf.Min(5, Mathf.FloorToInt(PhaseT / .85f)); if (n > lit) { lit = n; World.Lamps(n); hud.Lights(n); Audio.Beep(440, .18f); } cheer = .4f + PhaseT * .1f;
                if (PhaseT > 5.35f + jitter) { Phase = "go"; PhaseT = 0; Race.Start(); World.Lamps(0); hud.Lights(-1); hud.Toast("¡Fuera!", "", 1.1f); Audio.Beep(880, .5f, .26f); cheer = 1.3f; place = p.Place; }
            }
            ctl.Read(dt, p, Phase == "go", Phase == "lights"); ctl.Tapped = false; if (Auto) ctl.In = p.Driver.Update(dt, Race.Cars, Race.Time);
            acc = Mathf.Min(acc + dt, .1f); while (acc >= Step) { foreach (var c in Race.Cars) { c.Px = c.X; c.Py = c.Y; c.Ph = c.H; c.Pw = c.Wheel; c.Pz = c.Z; c.Pg = c.Gam; c.Pb = c.Bank; c.HasPrev = true; } Race.Step(Step, ctl.In); acc -= Step; }
            foreach (var m in models) m.Interpolate(acc / Step);
            if (Phase == "finish" && (finT += dt) > 5.2f) { Phase = "done"; hud.Show(false); menu.Results(Race, place); } cheer = Mathf.Max(Phase is "done" or "finish" ? .7f : 0, cheer - dt * .28f);
        }
        void Smoke(float dt)
        {
            emit += dt; bool tick = emit > 1 / 50f; if (tick) emit = 0; var at = cam.transform.position;
            for (int n = 0; n < models.Count; n++)
            {
                var b = models[n].Body; float v = (float)b.Speed, d = Num2(b.X - at.x, b.Y - at.z); if (n < trails.Count) trails[n].Update(dt, b.Form > .95 ? Mathf.Clamp01(Mathf.Abs((float)b.Bank) * .7f + (b.BoostT > 0 ? .7f : .12f)) : 0); if (d > 130 || b.Air || b.Z > .3) { b.Impact = 0; continue; }
                var (vx, vy) = b.WorldVel(); float X = (float)vx, Y = (float)vy, sR = v > 5 ? Mathf.Clamp01(((float)b.SlipR - .12f) / .16f) : 0, sF = v > 5 ? Mathf.Clamp01(((float)b.SlipF - .15f) / .18f) : 0, wR = Mathf.Max(sR, b.Spin > .12 ? Mathf.Min(.8f, (float)b.Spin * 2) : 0, b.Lock > 0 ? .9f : 0), c = Mathf.Cos((float)b.H), s = Mathf.Sin((float)b.H);
                for (int k = 0; k < 4; k++)
                {
                    bool front = k > 1; float q = front ? (float)b.A : -(float)b.B, a = front ? sF : wR, sd = k % 2 == 0 ? -1 : 1, x = (float)b.X + c * q - s * sd * .81f, y = (float)b.Y + s * q + c * sd * .81f; fx.Skid(n * 4 + k, x, y, .13f, (float)b.H, a * .62f);
                    if (tick && a > .2f && d < 70 && UnityEngine.Random.value < (front ? .25f : .55f) * (b.IsPlayer ? 1 : .5f)) fx.Smoke(new Vector3(x, (float)b.Track.Elevation(x, y) + .1f, y), X * .3f, Y * .3f, a * (v < 16 ? .13f : .24f));
                }
                var hit = new Vector3((float)b.HitX, (float)b.Track.Elevation(b.HitX, b.HitY), (float)b.HitY); if (b.Scrape > .3 && d < 80 && tick) for (int i = 0; i < 3; i++) fx.Sparks(hit + Vector3.up * (.25f + UnityEngine.Random.value * .5f), X * .7f, Y * .7f);
                if (b.Impact > .8) { float f = Mathf.Clamp01((float)b.Impact / 9); if (d < 60) Audio.Shot("impact", f * .9f * (b.IsPlayer ? 1 : .4f), .85f + UnityEngine.Random.value * .3f); if (b.IsPlayer) { rig.Shake = Mathf.Max(rig.Shake, f * 2.4f); Controls.Buzz((int)(20 + f * 70), 200); } for (int i = 0; i < f * 14; i++) fx.Sparks(hit + Vector3.up * .4f, X * .5f, Y * .5f); } b.Impact = 0;
            }
            rig.Shake = Mathf.Max(0, rig.Shake - dt * 3.2f);
        }
        static float Num2(double a, double b) => (float)Math.Sqrt(a * a + b * b);

        // En carrera solo cuentan los botones: deslizar el dedo en un lector de huellas también manda flechas.
        bool PadInput(Gamepad g) => g.buttonSouth.isPressed || g.buttonEast.isPressed || g.buttonWest.isPressed || g.buttonNorth.isPressed || g.startButton.isPressed || g.leftTrigger.ReadValue() > .5f || g.rightTrigger.ReadValue() > .5f || Race == null && (g.dpad.ReadValue().sqrMagnitude > .1f || g.leftStick.ReadValue().sqrMagnitude > .3f);
        void Keys()
        {
            var k = Keyboard.current; var g = Gamepad.current; if (g != null && g.wasUpdatedThisFrame && PadInput(g)) PadUsed = true; if (Touchscreen.current != null && Touchscreen.current.primaryTouch.press.isPressed) PadUsed = false; bool back = k != null && k.escapeKey.wasPressedThisFrame || g != null && g.startButton.wasPressedThisFrame;
            if (Race == null || Phase == "done") { if (back || g != null && g.buttonEast.wasPressedThisFrame) menu.Back(); return; }
            if (back || k != null && k.pKey.wasPressedThisFrame) { Pause(!Paused); return; } if (Paused) { if (g != null && g.buttonEast.wasPressedThisFrame) Pause(false); return; }
            if (k != null) { if (k.cKey.wasPressedThisFrame) NextCam(); if (k.rKey.wasPressedThisFrame) ResetCar(); if (k.fKey.wasPressedThisFrame) hud.ToggleFps(); if (k.enterKey.wasPressedThisFrame) ctl.Tapped = true; }
            if (g != null) { if (g.buttonNorth.wasPressedThisFrame) NextCam(); if (g.selectButton.wasPressedThisFrame) ResetCar(); if (g.buttonSouth.wasPressedThisFrame) ctl.Tapped = true; }
        }
        public float ManualDt;
        void Update()
        {
            float dt = ManualDt > 0 ? ManualDt : Mathf.Min(Time.unscaledDeltaTime, .1f); Audio.Menu(dt, Race == null && !Busy && Set.music); if (Busy) return; Keys(); if (Race != null && hud.Touch != Controls.HasTouch) { hud.TouchPads(Phase is not ("finish" or "done")); hud.Layout(); } menu.Update(dt); if (Race == null) { Audio.Update(dt, null, cam.transform, null, 0, false, 0); return; }
            if (!Paused)
            {
                Tick(dt); if (Race == null) return; foreach (var m in models) { if (m != Player) { float d = (m.Root.transform.position + Vector3.up * .8f - cam.transform.position).magnitude; m.Near = Mathf.Clamp01((d - 4.5f) / 4 + (m.Body.Air ? 0 : 1)); } m.Sync(dt); }
                if (Phase == "intro") rig.Intro(Player, Race.Cars[0], PhaseT, dt); else if (Phase is "finish" or "done") rig.Finish(Player, dt); else rig.Chase(Player, dt); Smoke(dt); fx.Update(dt, cam.transform); hud.Update(dt, Race, Phase, World); int pl = Race.Player.Place; if (pl != place && Phase == "go") { place = pl; cheer = Mathf.Max(cheer, .75f); Draw(); }
            }
            var p = Race.Player; PostFeature.Blur = Phase == "go" && !Paused ? Mathf.Pow(Mathf.Clamp01(((float)p.Speed - 14) / 66), 1.5f) * (rig.Mode > 1 ? .13f : .1f) : 0; World.Update(cam, p, cheer, Paused ? 0 : dt); Audio.Update(dt, Race, cam.transform, World.Head.stands, Mathf.Clamp(cheer, 0, 1.2f), Phase is "intro" or "finish" or "done", Paused ? 0 : 1); Adapt();
        }
        // Si el equipo no alcanza, primero baja la resolución y luego el público. No vuelve a subir en carrera.
        void Adapt()
        {
            float raw = Time.unscaledDeltaTime * 1000; if (raw > 250 || ManualDt > 0) return; ft += (raw - ft) * .08f; Fps = 1000 / Mathf.Max(ft, .1f); if (++ftN < 50 || Paused) return; ftN = 0; if (ft < 21) return;
            if (scale > .62f && GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset a) { scale = Mathf.Max(.62f, scale * Mathf.Clamp(Mathf.Sqrt(16 / ft), .72f, .92f)); a.renderScale = Mathf.Max(.4f, baseScale * scale); } else World.FewFans = true;
        }
        void OnApplicationPause(bool v) { if (v && Race != null && !Paused) Pause(true); }
    }
}
