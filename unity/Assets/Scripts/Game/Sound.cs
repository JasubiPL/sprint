using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;

namespace Sprint
{
    // Motores, viento, público y avisos con las mismas mezclas que web/js/audio.js.
    public sealed class Sound
    {
        static readonly int[] Bands = { 950, 2100, 3500, 5000, 6600, 8300 };
        sealed class Loop { public AudioSource S; public float Vol, Want, Rate, T; public int Rpm; public bool Load; }
        sealed class Engine { public CarBody B; public List<Loop> L = new List<Loop>(); public int[] Bands; public GameObject Go; public AudioLowPassFilter Low; public float Thr, Boost, Dist, Rate = 1, Bus; public bool Vent; public Ship S; }
        // En vuelo cada auto suena como su nave: Whine es la turbina, las aspas o las bobinas, y Roar el chorro de gases o de aire.
        sealed class Ship { public Loop Whine, Roar; public float Tone = 1, Power, Push; public bool Ion; }
        static readonly Dictionary<string, (string kind, float tone)> Ships = new Dictionary<string, (string, float)>
        {
            ["f458"] = ("jet", 1.06f), ["f488"] = ("jet", 1), ["sf90"] = ("jet", .93f), ["mustang"] = ("burner", 1.08f), ["demon"] = ("burner", .92f), ["charger"] = ("burner", 1), ["c720"] = ("turbine", .95f), ["c750"] = ("turbine", 1.04f), ["zl1"] = ("fan", 1), ["u9"] = ("ion", .88f), ["seal"] = ("ion", 1.1f),
        };
        readonly GameObject root = new GameObject("Sound"); readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>(); readonly List<Engine> cars = new List<Engine>(); readonly AudioSource[] shots = new AudioSource[8]; int si;
        readonly Loop wind, road, scrape, squeal, murmur, cheer; readonly Dictionary<int, AudioClip> beeps = new Dictionary<int, AudioClip>();
        public float Volume { set => AudioListener.volume = value; }

        AudioClip Clip(string k) { if (!clips.TryGetValue(k, out var c)) { c = Resources.Load<AudioClip>("Audio/" + k); if (!c) Debug.LogError("Falta el sonido " + k); clips[k] = c; } return c; }
        static AudioSource Src(GameObject g, AudioClip c) { var s = g.AddComponent<AudioSource>(); s.playOnAwake = false; s.spatialBlend = 0; s.dopplerLevel = 0; s.clip = c; return s; }
        Loop Play(GameObject g, string k, float T = .05f) { var c = Clip(k); var s = Src(g, c); s.loop = true; s.volume = 0; if (c) { s.Play(); s.time = Random.value * c.length * .9f; } return new Loop { S = s, T = T, Rate = 1 }; }
        public Sound()
        {
            Object.DontDestroyOnLoad(root); wind = Play(root, "wind"); road = Play(root, "road"); scrape = Play(root, "scrape", .02f); squeal = Play(root, "squeal"); murmur = Play(root, "murmur", .15f); cheer = Play(root, "cheer", .25f); for (int i = 0; i < shots.Length; i++) shots[i] = Src(root, null);
        }
        static void Set(Loop l, float v, float dt) { l.Vol += (v - l.Vol) * (1 - Mathf.Exp(-dt / l.T)); l.S.volume = Mathf.Clamp01(l.Vol); l.S.pitch = l.Rate; bool on = l.Vol > .0015f; if (l.S.mute == on) l.S.mute = !on; }
        public void Shot(string k, float vol = 1, float rate = 1, float pan = 0) { var s = shots[si = (si + 1) % shots.Length]; s.clip = Clip(k); s.volume = Mathf.Clamp01(vol); s.pitch = rate; s.panStereo = Mathf.Clamp(pan, -1, 1); s.Play(); }
        public void Beep(float f, float d = .16f, float v = .22f)
        {
            int key = (int)f * 1000 + (int)(d * 100);
            if (!beeps.TryGetValue(key, out var c))
            {
                const int R = 44100; int n = (int)((d + .05f) * R); var a = new float[n];
                for (int i = 0; i < n; i++) { float t = i / (float)R, q = Mathf.Repeat(t * f * 2.01f, 1), e = t < .008f ? t / .008f : t < d * .7f ? 1 : Mathf.Pow(.005f, Mathf.Clamp01((t - d * .7f) / (d * .3f))); a[i] = (Mathf.Sin(t * f * Mathf.PI * 2) + (4 * Mathf.Abs(q - .5f) - 1)) * e * .45f; }
                c = AudioClip.Create("beep", n, 1, R, false); c.SetData(a, 0); beeps[key] = c;
            }
            var s = shots[si = (si + 1) % shots.Length]; s.clip = c; s.volume = Mathf.Clamp01(v * 2.2f); s.pitch = 1; s.panStereo = 0; s.Play();
        }
        // ---------- taller: música, efectos de los botones y acelerón del auto elegido
        AudioSource music; readonly AudioSource[] rev = new AudioSource[2]; readonly float[] revAt = { 2100, 5000 }; float mus, revT = 9, revVol;
        public static void Fx(string k, float vol = 1) { if (Game.I != null && Game.I.Audio != null) Game.I.Audio.Shot("ui-" + k, vol); }
        public void Rev(string engine)
        {
            for (int i = 0; i < 2; i++) { if (!rev[i]) { rev[i] = Src(root, null); rev[i].loop = true; } rev[i].volume = 0; rev[i].clip = Clip($"{engine}-{revAt[i]}-1"); rev[i].Play(); } revT = -.14f; revVol = engine == "electric" ? .85f : .4f;
        }
        public void Menu(float dt, bool on)
        {
            if (on && !music) { music = Src(root, Clip("music")); music.loop = true; music.volume = 0; } bool busy = revT < 1.5f;
            if (music) { if (on && !music.isPlaying) { music.Play(); music.UnPause(); } mus = Mathf.MoveTowards(mus, on ? busy ? .16f : .38f : 0, dt * (busy ? 1.4f : on ? .3f : .9f)); music.volume = mus; if (!on && mus <= 0 && music.isPlaying) music.Pause(); }
            if (!busy) return; revT += dt; float t = Mathf.Max(0, revT), up = Mathf.Clamp01(t / .34f), rpm = t < .34f ? 1100 + 4700 * up * up * (3 - 2 * up) : 1100 + 4700 * Mathf.Exp(-(t - .34f) * 4), v = revT <= 0 || Game.I.Race != null ? 0 : revVol * Mathf.Min(1, t / .05f) * Mathf.Clamp01((1.5f - t) / .7f), x = Mathf.InverseLerp(2400, 4600, rpm);
            for (int i = 0; i < 2; i++) { rev[i].pitch = Mathf.Clamp(rpm / revAt[i], .3f, 3); rev[i].volume = v * Mathf.Sqrt(i == 0 ? 1 - x : x); if (revT >= 1.5f) rev[i].Stop(); }
        }
        public void ClearCars() { foreach (var e in cars) Object.Destroy(e.Go); cars.Clear(); }
        public void SetCars(List<CarBody> list)
        {
            ClearCars();
            foreach (var b in list)
            {
                var e = new Engine { B = b, Go = new GameObject("engine " + b.Id) }; e.Go.transform.SetParent(root.transform); cars.Add(e); bool pl = b.IsPlayer; var q = new List<int>(); for (int i = 0; i < Bands.Length; i++) if (pl || i % 2 == 1) q.Add(Bands[i]); e.Bands = q.ToArray();
                foreach (int r in q) foreach (bool l in pl ? new[] { true, false } : new[] { true }) { var p = Play(e.Go, $"{b.Spec.engine}-{r}-{(l ? 1 : 0)}", .025f); p.Rpm = r; p.Load = l; e.L.Add(p); }
                if (pl) e.Low = e.Go.AddComponent<AudioLowPassFilter>();
                // Va en otro objeto: el filtro del motor apagaría la turbina.
                if (b.Track.Air != null) { var (kind, tone) = Ships.TryGetValue(b.Id, out var k) ? k : ("jet", 1f); var go = new GameObject("ship"); go.transform.SetParent(e.Go.transform); e.S = new Ship { Tone = tone, Ion = kind == "ion", Whine = Play(go, $"ship-{kind}-w", .04f), Roar = Play(go, $"ship-{kind}-r", .04f) }; e.S.Whine.S.Pause(); e.S.Roar.S.Pause(); }
            }
        }
        // Lo que no se oye no ocupa voz: el motor descansa en vuelo y la nave en tierra.
        static void Rest(Loop l, bool on) { if (on) { if (!l.S.isPlaying) { l.S.UnPause(); if (!l.S.isPlaying) l.S.Play(); } } else if (l.Vol < .002f && l.S.isPlaying) l.S.Pause(); }
        void Fly(Engine e, float form, float dt, float d, float side, bool outside, float mute)
        {
            var b = e.B; var s = e.S; bool on = form > 0, push = b.BoostT > 0; float v = Mathf.Clamp01((float)b.Speed / (float)Flight.Top);
            // La turbina tarda en tomar vueltas y en soltarlas; con el freno se queda en marcha mínima.
            float want = on ? Mathf.Clamp01(.3f + .7f * (float)b.Thr - .3f * (float)b.Brk) : 0; s.Power += (want - s.Power) * (1 - Mathf.Exp(-dt * (want > s.Power ? 2.6f : 1.7f))); float was = s.Push; s.Push = Mathf.MoveTowards(s.Push, push ? 1 : 0, dt * (push ? 7 : 1.5f));
            if (push && was < .05f && on && b.IsPlayer) Shot(s.Ion ? "ship-boost-ion" : "ship-boost", .65f * mute, s.Tone);
            float near = b.IsPlayer ? outside ? Mathf.Min(1, 9 / Mathf.Max(d, .1f)) : .85f : 1.1f / (1 + Mathf.Pow(d / 13, 1.4f)), g = Mathf.Sin(form * Mathf.PI / 2) * near * (b.Gone ? 0 : mute) * (s.Ion ? .78f : 1), pan = b.IsPlayer ? 0 : Mathf.Clamp(side, -1, 1) * .85f, bank = Mathf.Abs((float)b.Bank);
            s.Whine.Rate = s.Tone * (.5f + .42f * s.Power + .1f * v + .07f * s.Push + .03f * bank) * e.Rate; s.Roar.Rate = s.Tone * (.68f + .22f * s.Power + .12f * v + .2f * s.Push) * e.Rate;
            Set(s.Whine, g * (.42f + .5f * s.Power), dt); Set(s.Roar, g * (.22f + .62f * s.Power * (.6f + .4f * v) + .4f * s.Push + .12f * bank), dt); s.Whine.S.panStereo = s.Roar.S.panStereo = pan; Rest(s.Whine, on); Rest(s.Roar, on);
        }
        public void Update(float dt, Race race, Transform cam, Stand[] stands, float crowd, bool outside, float mute)
        {
            if (dt <= 0) return; Vector3 at = cam.position, rt = cam.right; float C(double x, double a, double b) => (float)Num.Clamp(x, a, b);
            foreach (var e in cars)
            {
                var b = e.B; float dx = (float)b.X - at.x, dz = (float)b.Y - at.z, d = Mathf.Sqrt(dx * dx + dz * dz), rel = C((d - e.Dist) / dt, -90, 90), red = (float)b.Spec.redline; e.Dist = d; bool ev = b.Spec.ev;
                e.Rate += ((b.IsPlayer ? 1 : 340 / (340 + rel)) - e.Rate) * Mathf.Min(1, dt * 7); float rpm = Mathf.Max((float)b.Rpm, ev ? 280 : 800); int i = 0; while (i < e.Bands.Length - 2 && rpm > e.Bands[i + 1]) i++;
                float x = Mathf.Clamp01((rpm - e.Bands[i]) / (e.Bands[i + 1] - e.Bands[i])); e.Thr += ((b.ShiftT > 0 ? .15f : (float)b.Thr) - e.Thr) * Mathf.Min(1, dt * 14); float on = b.IsPlayer ? .12f + .88f * e.Thr : 1;
                float lim = b.Limiter > 0 && b.Thr > .5 ? .55f + .45f * Mathf.Sin(Time.time * 140) : 1, near = b.IsPlayer ? (outside ? .55f * Mathf.Min(1, 9 / Mathf.Max(d, .1f)) : .5f) : .62f / (1 + Mathf.Pow(d / 8.5f, 1.45f));
                float form = e.S == null ? 0 : Mathf.Clamp01((float)b.Form), ground = Mathf.Cos(form * Mathf.PI / 2); if (e.S != null) Fly(e, form, dt, d, (dx * rt.x + dz * rt.z) / Mathf.Max(d, 6), outside, mute);
                float bus = ground * near * (ev ? .8f * Mathf.Min(1, (float)b.Rpm / red * 2.2f) : .62f + .38f * rpm / red) * lim * (b.Gone ? 0 : mute), pan = b.IsPlayer ? 0 : C((dx * rt.x + dz * rt.z) / Mathf.Max(d, 6), -1, 1) * .85f; e.Bus += (bus - e.Bus) * (1 - Mathf.Exp(-dt / .04f));
                foreach (var l in e.L) { int k = System.Array.IndexOf(e.Bands, l.Rpm); float w = k == i ? Mathf.Cos(x * Mathf.PI / 2) : k == i + 1 ? Mathf.Sin(x * Mathf.PI / 2) : 0, a = b.IsPlayer ? (l.Load ? Mathf.Sqrt(on) : Mathf.Sqrt(1 - on) * .75f) : .45f + .55f * e.Thr; if (w > 0) l.Rate = Mathf.Clamp(rpm / l.Rpm, .3f, 3) * e.Rate; Set(l, w * a * e.Bus, dt); l.S.panStereo = pan; if (e.S != null) Rest(l, form < 1); }
                if (!b.IsPlayer || form > .5f) { e.Boost = (float)b.Boost; continue; } if (e.Low) e.Low.cutoffFrequency = Mathf.Min(21000, 2600 + e.Thr * 9000 + rpm * .5f);
                if (b.Boost < e.Boost && e.Boost > .62f && b.Thr < .2 && !e.Vent && b.Spec.engine.StartsWith("flatT")) { Shot("bov", .2f * mute, .95f + Random.value * .15f); e.Vent = true; }
                if (b.Thr > .6) e.Vent = false; if (!ev && b.Thr < .1 && rpm > red * .52f && b.Speed > 12 && Random.value < dt * (b.Spec.engine == "cross" ? 9 : 6)) Shot("pop", (.1f + Random.value * .16f) * mute, .7f + Random.value * .6f); e.Boost = (float)b.Boost;
            }
            var p = race?.Player; float sq = 0, wi = 0, ro = 0, sc = 0;
            if (p != null)
            {
                float v = (float)p.Speed, sl = C((System.Math.Max(p.SlipR, p.SlipF * .8) - .085) / .14, 0, 1) * Mathf.Clamp01(v / 9); sq = Mathf.Max(sl, p.Spin > .15 ? .5f : 0, p.Lock > 0 && v > 4 ? .8f : 0);
                squeal.Rate = .82f + sq * .22f + C(v / 120, 0, .25); float q = Mathf.Clamp01(v / 80); wi = q * q * .34f; wind.Rate = .7f + v / 85; ro = Mathf.Clamp01(v / 60) * .1f + (p.Surface == 1 ? .55f : p.Surface == 2 ? .22f : 0) * Mathf.Clamp01(v / 15); road.Rate = p.Surface == 1 ? .7f + v / 55 : .9f + v / 90; sc = (float)p.Scrape * .3f * Mathf.Clamp01(v / 12);
            }
            Set(squeal, sq * .17f * mute, dt); Set(wind, wi * mute, dt); Set(road, ro * mute, dt); Set(scrape, sc * mute, dt);
            float g = 0, pn = 0; if (stands != null) foreach (var s in stands) { float dx = s.x - at.x, dz = s.y - at.z, d = Mathf.Max(0, Mathf.Sqrt(Mathf.Pow(Mathf.Max(0, Mathf.Abs(dx) - s.w / 2), 2) + dz * dz) - 8), k = 1 / (1 + Mathf.Pow(d / 26, 1.7f)); g += k; pn += k * C((dx * rt.x + dz * rt.z) / Mathf.Max(12, Mathf.Sqrt(dx * dx + dz * dz)), -1, 1); }
            g = Mathf.Clamp(g, 0, 1.6f); pn = g > 0 ? Mathf.Clamp(pn / g, -1, 1) * .6f : 0; float ch = Mathf.Clamp01(crowd + (race != null && race.Started ? .28f : 0)); Set(murmur, race == null ? 0 : (g * .2f * (1 - ch * .5f) + .012f) * mute, dt); Set(cheer, race == null ? 0 : (g * .34f * ch + crowd * .1f) * mute, dt); cheer.S.panStereo = murmur.S.panStereo = pn;
        }
    }
}
