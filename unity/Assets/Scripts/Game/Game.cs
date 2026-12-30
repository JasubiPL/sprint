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
        // Con amigos
        public Account Account { get; private set; } public Room Room; public bool Starting, Final; (long at, long green)? goAt; public bool Online => Race != null && Race.Online;
        Rig rig; Hud hud; Menu menu; public Menu Ui => menu; Controls ctl; Effects fx; readonly List<CarModel> models = new List<CarModel>(); readonly List<Trail> trails = new List<Trail>(); BigScreen screen; int lit, place, hudN; float cheer, finT, acc, emit, jitter, blend, ft = 16, ftN; const float Step = 1 / 120f; float scale = 1;
        public string TrackId => Set.track; public bool InRace => Race != null;

        void Awake()
        {
#if DEVELOPMENT_BUILD && UNITY_ANDROID && !UNITY_EDITOR
            // Solo en desarrollo: adb shell am start … --es rooms http://10.0.2.2:8791 usa las salas de prueba de la computadora.
            using (var up = new AndroidJavaClass("com.unity3d.player.UnityPlayer")) using (var act = up.GetStatic<AndroidJavaObject>("currentActivity")) using (var it = act.Call<AndroidJavaObject>("getIntent")) { string u = it.Call<string>("getStringExtra", "rooms"); if (!string.IsNullOrEmpty(u)) Account.Url = u; u = it.Call<string>("getStringExtra", "season"); if (!string.IsNullOrEmpty(u)) Season.Feed = u; }
#endif
            I = this; Account = new Account(); Set = Config.Load(); Ready(); if (Array.Find(Catalog.Cars, c => c.id == Set.car) == null) Set.car = Catalog.Cars[0].id; if (!Catalog.Has(Set.track)) Set.track = Catalog.Courses[0].id; if (Set.color != "" && !Catalog.Colors(Set.car).Contains(Set.color)) Set.color = "";
            Application.targetFrameRate = 60; QualitySettings.vSyncCount = 0; Screen.sleepTimeout = SleepTimeout.NeverSleep; cam.enabled = false; rig = new Rig(cam); Audio = new Sound { Volume = Set.sound ? 1 : 0 }; Controls.Vibrate = Set.vibrate; Quality();
            var ui = new Ui(document); hud = new Hud(ui, this); menu = new Menu(ui, this); ctl = new Controls(hud, Set); menu.Open(); StartCoroutine(Content.Songs()); StartCoroutine(Later(3, Content.Settled)); if (!Application.isEditor) StartCoroutine(News());
        }
        // Elige entre lo descargado y lo del APK. Si los datos de la temporada no se pueden leer, se descarta y manda el APK.
        static void Ready()
        {
            Content.Close(); Catalog.Load(); string shipped = Catalog.Theme.content; Content.Boot(shipped); if (Content.Season != null) try { Catalog.Load(); } catch (Exception e) { Debug.LogException(e); Content.Reject(); Catalog.Load(); } Season.Boot(shipped);
        }
        IEnumerator News() { yield return Updates.Check(); yield return Season.Check(); }
        // La descarga sigue aunque el juego vuelva a cargar: por eso no corre en este objeto.
        public void GetSeason() { Season.Hold = () => I != null && I.InRace; Runner.StartCoroutine(Season.Download()); }
        public void CheckSeason() => StartCoroutine(Season.Check());
        static MonoBehaviour runner; static MonoBehaviour Runner { get { if (!runner) { var g = new GameObject("Season"); DontDestroyOnLoad(g); runner = g.AddComponent<SeasonRunner>(); } return runner; } }
        /// <summary>Carga todo otra vez con la temporada nueva.</summary>
        public void Reload() { if (Busy || Race != null || Room != null) return; Busy = true; UnityEngine.SceneManagement.SceneManager.LoadScene(0); }
        void OnDestroy() { if (I != this) return; World?.Dispose(); Audio?.Dispose(); menu?.Dispose(); screen?.Dispose(); CarData.Clear(); }
        public void Quality()
        {
            if (GraphicsSettings.currentRenderPipeline is not UniversalRenderPipelineAsset a) return; bool hi = Set.q != "movil"; float mp = hi ? 2.1f : 1.25f; scale = 1; a.renderScale = Mathf.Clamp(Mathf.Sqrt(mp * 1e6f / Mathf.Max(1, View.Width * View.Height)), .45f, 1);
            baseScale = a.renderScale; a.msaaSampleCount = hi ? 4 : 2; a.mainLightShadowmapResolution = hi ? 2048 : 1024; a.shadowDistance = hi ? 85 : 55; if (World != null) World.FewFans = !hi;
        }
        float baseScale = 1;

        // ---------- carrera
        public void Run() { if (Busy) return; if (Room != null) menu.Lobby(); else StartCoroutine(Begin(null)); }
        IEnumerator Begin(List<Racer> grid)
        {
            Busy = true; menu.CloseSheet(); menu.Loader(true, "Preparando la pista"); yield return null; yield return null; string err = null; var track = Catalog.Track(Set.track);
            Clean(); if (LoadedTrack != Set.track) { World?.Dispose(); World = null; LoadedTrack = ""; yield return null; yield return Resources.UnloadUnusedAssets(); GC.Collect(); try { World = new World(Set.track); LoadedTrack = Set.track; } catch (Exception e) { Debug.LogException(e); err = e.Message; } Quality(); }
            if (err == null) { menu.Loader(true, "Afinando motores"); yield return null; }
            if (err == null)
                try
                {
                    World.SetGates(track.Air); var rng = new Rng(Seed ?? Environment.TickCount & 0xffffff); Final = false; Race = grid != null ? new Race(track, Catalog.Cars, grid, track.Course.laps, Set.assist, rng) : new Race(track, Catalog.Cars, Set.car, Set.rivals, Set.level, track.Course.laps, Set.assist, Set.color, rng); bool fly = track.Course.flight;
                    foreach (var b in Race.Cars)
                    {
                        string col = grid != null ? string.IsNullOrEmpty(b.Color) ? Catalog.Stock(b.Id, b.Variant > 0 ? 1 : 0) : b.Color : b.IsPlayer ? string.IsNullOrEmpty(Set.color) ? Catalog.Stock(b.Id) : Set.color : Catalog.Stock(b.Id, b.Variant > 0 ? 1 : b.Id == Set.car ? 1 : 0); b.Color = col; var m = new CarModel(b, CarModel.Lin(col), col == Catalog.Stock(b.Id), fly, b.IsPlayer ? "medium" : "low"); models.Add(m); if (fly) trails.Add(new Trail(m));
                        if (b.IsPlayer) { Player = m; b.OnGate = OnGate; b.OnForm = OnForm; b.OnShift = _ => rig.Shake = Mathf.Max(rig.Shake, .12f); } m.Interpolate(1); m.Sync(.016f);
                    }
                    fx = new Effects(track, World.Head.weather); Race.OnLap = OnLap; Race.OnFinish = OnFinish; Audio.SetCars(Race.Cars); if (World.Screens.Count > 0) { screen ??= new BigScreen(screenPanel); World.SetScreen(screen.Texture); }
                }
                catch (Exception e) { Debug.LogException(e); err = e.Message; }
            if (err != null) { Clean(); Busy = false; menu.Loader(true, "No se pudo abrir la pista: " + err); yield return new WaitForSeconds(4); menu.Loader(false); if (grid != null) LeaveRoom(); menu.Open(); yield break; }
            Phase = grid != null ? "wait" : "intro"; PhaseT = 0; lit = 0; acc = 0; finT = 0; Paused = false; cheer = .25f; place = 0; jitter = UnityEngine.Random.value * .9f; World.Lamps(0); rig.Reset(); menu.Close(); hud.Begin(Race); hud.Tags(models); ctl.Reset(); cam.enabled = true; Draw(); Busy = false; ft = 16; ftN = -90; yield return null; menu.Loader(false);
        }
        public static long? Seed;
        void Clean() { foreach (var m in models) m.Dispose(); foreach (var t in trails) t.Dispose(); models.Clear(); trails.Clear(); fx?.Dispose(); fx = null; Audio.ClearCars(); Race = null; Player = null; }
        public void ToMenu() { Paused = false; Clean(); Phase = ""; cam.enabled = false; hud.Show(false); menu.Open(); }
        // En línea la carrera no se detiene: el menú se abre encima.
        public void Pause(bool v) { if (Race == null || Phase is "done" or "finish" || Busy) return; Paused = v && !Online; if (v) menu.PauseSheet(); else { menu.CloseSheet(); ctl.Reset(); } hud.Show(!v); }
        public void ResetCar() { if (Phase == "go" && !Paused && menu.State != "pause") { Race.ResetPlayer(); rig.Cut(); } }
        public void NextCam() => rig.Mode = (rig.Mode + 1) % 4;
        public void SetCam(int m) => rig.Mode = m;
        public void SkipIntro() { if (Phase == "intro") PhaseT = 99; }
        string Key => Set.track == "circuito" ? Set.car : Set.track + ":" + Set.car;
        public float Record => Set.Best(Key);
        public static string Name(CarBody c) => c.Nick ?? c.Spec.name;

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
        void OnFinish(CarBody c) { Draw(); if (!c.IsPlayer) return; if (Online) { Race.Sort(); Room?.Finish(c.FinishTime, c.Best); if (menu.State == "pause") menu.CloseSheet(); } Phase = "finish"; finT = 0; place = c.Place; cheer = 1.4f; rig.Cut(); hud.Toast(place == 1 ? "¡Ganaste!" : place + ".º lugar", Catalog.Fmt(c.FinishTime), 3.6f); hud.TouchPads(false); }
        void Draw() { if (World != null && World.Screens.Count > 0) screen?.Draw(Race); }

        void Tick(float dt)
        {
            PhaseT += dt; var p = Race.Player; if (Online) NetClock();
            if (Phase == "intro" && (ctl.Tapped && PhaseT > .4f || PhaseT > 6.7f)) { Phase = "lights"; PhaseT = 0; rig.Cut(); lit = 0; hud.Lights(0); if (Controls.HasTouch && Set.tips < 3) { Set.tips++; Set.Save(); hud.Toast("", Set.throttle == "auto" ? "Gira con el pulgar izquierdo. El auto acelera solo." : "Desliza de Gas a Derrape para cruzar el auto sin soltar el acelerador.", 4); } }
            if (Phase == "lights")
            {
                int n = Mathf.Min(5, Mathf.FloorToInt(PhaseT / .85f)); if (n > lit) { lit = n; World.Lamps(n); hud.Lights(n); Audio.Beep(440, .18f); } cheer = .4f + PhaseT * .1f;
                if (Online ? greenAt > 0 && NetNow >= greenAt : PhaseT > 5.35f + jitter) { Phase = "go"; PhaseT = 0; Race.Start(); World.Lamps(0); hud.Lights(-1); hud.Toast("¡Fuera!", "", 1.1f); Audio.Beep(880, .5f, .26f); cheer = 1.3f; place = p.Place; }
            }
            if (menu.State == "pause") { ctl.Reset(); ctl.In = default; } else ctl.Read(dt, p, Phase == "go", Phase == "lights"); ctl.Tapped = false; if (Auto) ctl.In = p.Driver.Update(dt, Race.Cars, Race.Time);
            acc = Mathf.Min(acc + dt, .1f); while (acc >= Step) { foreach (var c in Race.Cars) if (c.Remote == null) { c.Px = c.X; c.Py = c.Y; c.Ph = c.H; c.Pw = c.Wheel; c.Pz = c.Z; c.Pg = c.Gam; c.Pb = c.Bank; c.HasPrev = true; } Race.Step(Step, ctl.In); acc -= Step; }
            if (Online) NetStep(dt); if (Race == null) return;
            foreach (var m in models) m.Interpolate(acc / Step);
            if (Phase == "finish" && (finT += dt) > 5.2f) { EndRace(); } cheer = Mathf.Max(Phase is "done" or "finish" ? .7f : 0, cheer - dt * .28f);
        }
        void Smoke(float dt)
        {
            emit += dt; bool tick = emit > 1 / 50f; if (tick) emit = 0; var at = cam.transform.position;
            for (int n = 0; n < models.Count; n++)
            {
                var b = models[n].Body; float v = (float)b.Speed, d = Num2(b.X - at.x, b.Y - at.z); if (n < trails.Count) trails[n].Update(dt, b.Form > .95 ? Mathf.Clamp01(Mathf.Abs((float)b.Bank) * .7f + (b.BoostT > 0 ? .7f : .12f)) : 0); if (d > 130 || b.Gone || b.Air || b.Z > .3) { b.Impact = 0; continue; }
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
            bool held = Paused || menu.State == "pause"; if (back || k != null && k.pKey.wasPressedThisFrame) { Pause(!held); return; } if (held) { if (g != null && g.buttonEast.wasPressedThisFrame) Pause(false); return; }
            if (k != null) { if (k.cKey.wasPressedThisFrame) NextCam(); if (k.rKey.wasPressedThisFrame) ResetCar(); if (k.fKey.wasPressedThisFrame) hud.ToggleFps(); if (k.enterKey.wasPressedThisFrame) ctl.Tapped = true; }
            if (g != null) { if (g.buttonNorth.wasPressedThisFrame) NextCam(); if (g.selectButton.wasPressedThisFrame) ResetCar(); if (g.buttonSouth.wasPressedThisFrame) ctl.Tapped = true; }
        }

        // ---------- con amigos: sala, salida común y resultados
        long lightsAt, greenAt; double NetNow => Room?.Now ?? greenAt;
        public void JoinRoom(string code)
        {
            Room = new Room(Account); Room.Changed = OnRoom; Room.Started = (t, g) => { if (!Starting) StartCoroutine(StartOnline(t, g)); }; Room.Go = (a, g) => goAt = (a, g); Room.Finished = OnMate; Room.Results = OnResults;
            Room.State = (id, a) => { if (!Online || greenAt == 0) return; foreach (var c in Race.Cars) if (c.Seat == id) c.Remote?.Push(a, NetNow - greenAt); };
            menu.Refresh(); menu.Lobby(); Room.Join(code, Set.car, Set.color);
        }
        public void LeaveRoom() { var r = Room; Room = null; goAt = null; r?.Leave(); menu.CloseSheet(); if (Race != null) ToMenu(); else menu.Refresh(); }
        void OnRoom()
        {
            if (Room == null) return; if (Room.Status == "login") { string code = Room.Code; Account.Close(); LeaveRoom(); menu.SignIn(code, "Tu sesión terminó. Entra otra vez."); return; }
            if (Race == null && !Starting && Room.Status == "on" && Room.Phase == "lobby" && Set.track != Room.Track && Array.Exists(Catalog.Courses, c => c.id == Room.Track)) { Set.track = Room.Track; Set.Save(); }
            if (Online) foreach (var m in models) { var c = m.Body; if (c.Remote == null) continue; var p = Room.Mates.Find(q => q.Id == c.Seat); bool gone = !c.Done && p is not { Online: true }; if (gone && !c.Gone && Phase != "done" && !Final) hud.Toast("", c.Nick + " se desconectó", 2.4f); c.Gone = gone; m.Root.SetActive(!gone); }
            menu.RoomChanged();
        }
        IEnumerator StartOnline(string track, List<Mate> mates)
        {
            Starting = true; goAt = null; lightsAt = greenAt = 0; var room = Room; while (Busy) yield return null;
            if (room == Room && Room != null)
            {
                if (Race != null) ToMenu(); if (!Catalog.Has(track)) { Starting = false; LeaveRoom(); menu.Missing(); yield break; } Set.track = track; var grid = mates.ConvertAll(m => new Racer { Seat = m.Id, Name = m.Name, Car = Array.Exists(Catalog.Cars, c => c.id == m.Car) ? m.Car : "f458", Color = ColorUtility.TryParseHtmlString(m.Color, out _) ? m.Color : "", Me = m.Id == room.Id });
                yield return Begin(grid); if (room != Room) { if (Race != null) ToMenu(); } else if (Race != null) { room.Frozen = true; room.Loaded(); OnRoom(); }
            }
            Starting = false; menu.RoomChanged();
        }
        // La salida sigue el reloj del servidor, no el de cada equipo.
        void NetClock()
        {
            if (goAt is { } g && greenAt == 0) (lightsAt, greenAt) = g; if (Phase == "wait" && greenAt == 0) { hud.Toast("", "Esperando a los demás", .5f); return; }
            if (Phase == "wait" && NetNow >= lightsAt) { Phase = "lights"; rig.Cut(); lit = 0; hud.Lights(0); hud.Toast("", "", .01f); } if (Phase == "lights") PhaseT = (float)((NetNow - lightsAt) / 1000);
        }
        void NetStep(float dt)
        {
            if (greenAt == 0 || Room == null) return; double t = NetNow - greenAt;
            if (Race.Started) { if (!Race.Player.Done) Race.Time = Math.Max(Race.Time, t / 1000); Room.Send(Race.Player, t); }
            foreach (var c in Race.Cars) if (c.Remote != null && !c.Gone) c.Remote.Apply(c, t, dt);
        }
        void OnMate(Mate m)
        {
            var c = Online ? Race.Cars.Find(q => q.Seat == m.Id) : null; if (c == null) return; bool first = !c.Done;
            c.Done = true; c.FinishTime = m.Time; c.Best = double.IsNaN(m.Best) ? double.PositiveInfinity : m.Best; c.Gone = false; Race.Sort(); if (first && !c.IsPlayer && Phase == "go") hud.Toast("", c.Nick + " llegó a la meta", 2.4f); if (Phase == "done") menu.NetResults();
        }
        void OnResults(List<Mate> list)
        {
            if (Room != null) Room.Frozen = false; if (!Online) return; Final = true; foreach (var m in list) if (!double.IsNaN(m.Time)) OnMate(m);
            if (Phase is "go" or "lights" or "wait") EndRace(); else if (Phase == "done") menu.NetResults();
        }
        void EndRace() { Phase = "done"; hud.Show(false); World.Lamps(0); if (Online) menu.NetResults(); else menu.Results(Race, place); }

        public float ManualDt;
        void Update()
        {
            float dt = ManualDt > 0 ? ManualDt : Mathf.Min(Time.unscaledDeltaTime, .1f); Audio.Menu(dt, Race == null && !Busy && Set.music); Room?.Update(); if (Busy) return; Keys(); if (Race != null && hud.Touch != Controls.HasTouch) { hud.TouchPads(Phase is not ("finish" or "done")); hud.Layout(); } menu.Update(dt); if (Race == null) { Audio.Update(dt, null, cam.transform, null, 0, false, 0); return; }
            if (!Paused)
            {
                Tick(dt); if (Race == null) return; foreach (var m in models) { if (m != Player) { float d = (m.Root.transform.position + Vector3.up * .8f - cam.transform.position).magnitude; m.Near = Mathf.Clamp01((d - 4.5f) / 4 + (m.Body.Air ? 0 : 1)); } m.Sync(dt); }
                if (Phase == "intro") rig.Intro(Player, Race.Cars[0], PhaseT, dt); else if (Phase is "finish" or "done") rig.Finish(Player, dt); else rig.Chase(Player, dt); Smoke(dt); fx.Update(dt, cam.transform); hud.Update(dt, Race, Phase, World); if (Online) hud.PlaceTags(cam); int pl = Race.Player.Place; if (pl != place && Phase == "go") { place = pl; cheer = Mathf.Max(cheer, .75f); Draw(); }
            }
            var p = Race.Player; PostFeature.Blur = Phase == "go" && !Paused ? Mathf.Pow(Mathf.Clamp01(((float)p.Speed - 14) / 66), 1.5f) * (rig.Mode > 1 ? .13f : .1f) : 0; World.Update(cam, p, cheer, Paused ? 0 : dt); Audio.Update(dt, Race, cam.transform, World.Head.stands, Mathf.Clamp(cheer, 0, 1.2f), Phase is "intro" or "finish" or "done", Paused ? 0 : 1); Adapt();
        }
        // Si el equipo no alcanza, primero baja la resolución y luego el público. No vuelve a subir en carrera.
        void Adapt()
        {
            float raw = Time.unscaledDeltaTime * 1000; if (raw > 250 || ManualDt > 0) return; ft += (raw - ft) * .08f; Fps = 1000 / Mathf.Max(ft, .1f); if (++ftN < 50 || Paused) return; ftN = 0; if (ft < 21) return;
            if (scale > .62f && GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset a) { scale = Mathf.Max(.62f, scale * Mathf.Clamp(Mathf.Sqrt(16 / ft), .72f, .92f)); a.renderScale = Mathf.Max(.4f, baseScale * scale); } else World.FewFans = true;
        }
        void OnApplicationPause(bool v) { if (!v) Room?.Wake(); else if (Race != null && !Paused && !Online) Pause(true); }
        void OnApplicationQuit() => Room?.Leave();
    }
}
