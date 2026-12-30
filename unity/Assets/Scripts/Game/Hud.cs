using System;
using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;
using UnityEngine.UIElements;

namespace Sprint
{
    // Marcadores y controles táctiles de carrera.
    public sealed class Hud
    {
        readonly Ui ui; readonly Game game; readonly VisualElement root, pads, order, alt, lights, wheel, slide, knob, tape, me, gate, roof; readonly Label pos, total, lap, times, kmh, gear, fps, altN, altG, altM, toastT, toastS; readonly VisualElement toast; readonly Cut rpm; readonly MiniMap map; readonly List<Button> buttons = new List<Button>(); readonly Button reset;
        readonly Dictionary<string, VisualElement> ped = new Dictionary<string, VisualElement>(); float toastLeft, t; bool flying, showFps; string dir = "", lapS = "", timesS = ""; int kmhN = -1, gearN = -99, posN; Rect safe;
        public float Scale => ui.Scale; public float Width => View.Width / ui.Scale; public Rect WheelRect => wheel.worldBound;
        static VisualElement Box(VisualElement p, Color? c = null) => Ui.Box(p, c);

        public Hud(Ui u, Game g)
        {
            ui = u; game = g; root = Ui.Fill(Box(u.Root)); root.style.display = DisplayStyle.None;
            var p = Ui.Abs(Ui.Row(root), 16, 10); pos = Ui.Big(p, "1", 48, null, true); pos.style.marginTop = -8; total = Ui.Text(p, "/5", 19, "Bold", null, true); total.style.marginLeft = 4; total.style.unityTextAlign = TextAnchor.UpperLeft; var col = Box(p); Ui.Margin(col, 2, 0, 0, 12); lap = Ui.Text(col, "", 18, "SemiBold", null, true); lap.enableRichText = true;
            times = Ui.Text(root, "", 16, "SemiBold", null, true); Ui.Abs(times, null, 60, 16); times.style.unityTextAlign = TextAnchor.UpperRight;
            map = new MiniMap(); Ui.Abs(map, 14, 66, null, null, 112, 88); root.Add(map); order = Ui.Abs(Box(root), 18, 170);
            var sp = Ui.Abs(Box(root), null, 6); sp.style.left = Length.Percent(50); sp.style.width = 184; sp.style.marginLeft = -92; var ln = Ui.Row(sp); ln.style.alignItems = Align.FlexEnd; ln.style.height = 46; gear = Ui.Big(ln, "N", 32, Ui.Yel, true); gear.style.flexGrow = 1; kmh = Ui.Big(ln, "0", 50, null, true); kmh.style.height = 46; kmh.style.flexShrink = 0; kmh.style.marginBottom = 4; Ui.Margin(Ui.Text(ln, "km/h", 15, "SemiBold", null, true), 0, 0, -1, 6);
            rpm = Ui.Skew(sp, Ui.Pap); rpm.Back = Ui.Dark(.55f); rpm.Slant = 3; Ui.Margin(Ui.Size(rpm, 0, 9), 3);
            var tl = Ui.Abs(Ui.Row(root), null, 10, 14); Button Ic(string k, Action f) { var b = Ui.Btn(tl, Ui.Dark(.6f), f); Ui.Size(b, 48, 44); b.style.marginLeft = 4; b.style.alignItems = Align.Center; b.style.justifyContent = Justify.Center; Ui.Ico(b, k); b.focusable = false; buttons.Add(b); return b; } reset = Ic("redo", g.ResetCar); Ic("cam", g.NextCam); Ic("pause", () => g.Pause(true));
            // Altímetro
            alt = Ui.Abs(Ui.Row(root), 140, 74); tape = Box(alt, Ui.C(23, 168, 232, .5f)); Ui.Margin(Ui.Size(tape, 12, 84), 0, 16, 0, 20); roof = Ui.Abs(Box(tape, Ui.Dark(.62f)), 0, 0, 0); var lim = Ui.Abs(Box(roof, Ui.Red), 0, null, null, 0, 22, 4); gate = Ui.Abs(Box(tape, Ui.Yel), 0, null, null, null, 26, 4); me = new Svg("M0 0L14 9L0 18z", new Rect(0, 0, 14, 18), 0) { Solid = true }; Ui.Abs(me, -17, null, null, null, 14, 18); tape.Add(me);
            var at = Box(alt); at.style.marginTop = -6; Ui.Text(at, "Altura", 14, "SemiBold", null, true); altN = Ui.Text(at, "0 m", 24, "ExtraBold", null, true); altN.style.marginTop = altN.style.marginBottom = -8; altM = Ui.Text(at, "", 14, "Medium", Ui.Dim, true); altG = Ui.Text(at, "", 16, "Bold", Ui.Yel, true); altG.style.marginTop = -2;
            lights = Ui.Abs(Ui.Row(root), null, null); lights.style.top = Length.Percent(18); lights.style.left = Length.Percent(50); lights.style.translate = new Translate(Length.Percent(-50), 0); lights.style.backgroundColor = Ui.Ink; Ui.Pad(lights, 11, 9); for (int i = 0; i < 5; i++) Ui.Margin(Ui.Round(Ui.Size(Box(lights), 42, 42), 21), 0, 5, 0, 5);
            toast = Ui.Abs(Box(root), 0, null, 0); toast.style.top = Length.Percent(24); toast.style.alignItems = Align.Center; toastT = Ui.Big(toast, "", 68, null, true); toastS = Ui.Text(toast, "", 20, "SemiBold", null, true); toastS.style.whiteSpace = WhiteSpace.Normal; toastS.style.unityTextAlign = TextAnchor.MiddleCenter; toastS.style.maxWidth = 560;
            fps = Ui.Text(root, "", 15); Ui.Abs(fps, null, null, null, 4); fps.style.left = Length.Percent(50); fps.style.display = DisplayStyle.None;
            // Controles
            pads = Ui.Fill(Box(root)); wheel = Ui.Abs(Box(pads)); var w = new Svg("M12 45h26l5-6h14l5 6h26v12H64l-7 9v22H43V66l-7-9H12z", new Rect(0, 0, 100, 100), 0) { Solid = true }; var rim = Ui.Fill(Box(wheel)); Ui.Border(rim, 14, Ui.Pap); wheel.Add(Ui.Fill(w)); var mark = Box(wheel, Ui.Red); Ui.Abs(mark, null, 1, null, null, 10, 12); mark.style.left = Length.Percent(46); wheel.style.opacity = .82f; this.rim = rim;
            slide = Ui.Abs(Ui.Row(pads)); slide.style.justifyContent = Justify.SpaceBetween; slide.style.alignItems = Align.Center; slide.style.backgroundColor = Ui.Dark(.32f); Ui.Border(slide, 2, Ui.Light(.55f)); Ui.Pad(slide, 0, 12); Ui.Ico(slide, "cl", 22, 3.4f); Ui.Ico(slide, "cr", 22, 3.4f); knob = Ui.Abs(Box(slide, Ui.Pap));
            Pad("sl", "left", "", null); Pad("sr", "right", "", null); Pad("gas", Icons.Gas, "Gas", new Rect(0, 0, 36, 41)); Pad("brk", Icons.Brake, "Freno", new Rect(0, 0, 36, 22)); Pad("hb", "hb", "", null); Pad("up", "up", "", null); Pad("dn", "down", "", null); root.RegisterCallback<GeometryChangedEvent>(_ => Layout());
        }
        readonly VisualElement rim;
        void Pad(string id, string icon, string text, Rect? view)
        {
            var e = Ui.Abs(Box(pads, Idle)); Ui.Border(e, 2, Ui.Light(.8f)); e.style.alignItems = Align.Center; e.style.justifyContent = Justify.Center; var s = new Svg(view != null ? icon : Icons.All[icon], view ?? new Rect(0, 0, 24, 24), view != null ? 4 : 3.2f) { name = "i" }; e.Add(s); if (text != "") Ui.Margin(Ui.Text(e, text, 14, "Bold"), 7); ped[id] = e;
        }
        // Mide lo mismo que la web: k es el tamaño elegido y b el margen inferior.
        public void Layout()
        {
            if (root.resolvedStyle.width is float.NaN or < 1) return; var S = View.Safe; float sc = ui.Scale; safe = new Rect(S.x / sc, (View.Height - S.yMax) / sc, S.width / sc, S.height / sc); float W = Width, H = View.Height / sc; root.style.paddingLeft = 0; root.style.left = safe.x; root.style.right = W - safe.xMax; root.style.top = safe.y; root.style.bottom = H - safe.yMax;
            var c = game.Set; float k = new[] { .72f, .86f, 1.08f }[c.size], m = Mathf.Clamp(safe.width * .034f, 12, 34), b = Mathf.Clamp(safe.height * .05f, 16, 40), a = Mathf.Clamp(safe.width * .11f, 82, 104) * k; bool L = c.left, au = c.throttle == "auto" || flying, touch = Controls.HasTouch;
            void At(string id, float side, float bottom, float w, float h, float r, bool right, float icon) { var e = ped[id]; var s = e.style; if (right != L) { s.right = side; s.left = StyleKeyword.Auto; } else { s.left = side; s.right = StyleKeyword.Auto; } s.bottom = bottom; s.width = w; s.height = h; Ui.Round(e, r); var i = e.Q("i"); i.style.width = icon; i.style.height = icon * (id == "gas" ? 41 / 36f : id == "brk" ? 22 / 36f : 1); }
            At(L ? "sr" : "sl", m, b, a, a, a / 2, false, a * .54f); At(L ? "sl" : "sr", m + a + 12, b, a, a, a / 2, false, a * .54f);
            float ph = H < 460 ? 132 : 144, hb = H < 460 ? 70 : 76; At("gas", m, b, 84 * k, ph * k, 18, true, 46 * k); if (au) At("brk", m, b, 118 * k, 108 * k, 18, true, 58 * k); else At("brk", m + 96 * k, b, 98 * k, 90 * k, 18, true, 58 * k); At("hb", m + (au ? 21 : 4), b + (au ? 120 : ph + 10) * k, hb * k, hb * k, hb * k / 2, true, hb * k * .54f);
            At("dn", m + 4, b + (au ? 120 : ph + 14) * k, 84 * k, 66 * k, 16, true, 38 * k); At("up", m + 4, b + (au ? 194 : ph + 88) * k, 84 * k, 66 * k, 16, true, 38 * k);
            void Side(VisualElement e, float w, float h) { var s = e.style; if (L) { s.right = m; s.left = StyleKeyword.Auto; } else { s.left = m; s.right = StyleKeyword.Auto; } s.bottom = b; s.width = w; s.height = h; } float wd = 168 * k; Side(wheel, wd, wd); Ui.Round(rim, wd / 2); Ui.Border(rim, wd * .11f, Ui.Pap); Side(slide, 226 * k, 84 * k); Ui.Round(slide, 42 * k); float kn = 68 * k; Ui.Size(knob, kn, kn); Ui.Round(knob, kn / 2); knob.style.left = (226 * k - kn) / 2 - 2; knob.style.top = (84 * k - kn) / 2 - 2;
            void On(VisualElement e, bool v) => e.style.display = v ? DisplayStyle.Flex : DisplayStyle.None; dir = c.dir; On(ped["sl"], dir == "btns"); On(ped["sr"], dir == "btns"); On(wheel, dir == "wheel"); On(slide, dir == "slide"); On(ped["gas"], !au); On(ped["hb"], !flying); On(ped["up"], flying); On(ped["dn"], flying); On(order, H > 460); On(reset, true); times.style.display = touch && H < 460 ? DisplayStyle.None : DisplayStyle.Flex; if (!touch) On(pads, false);
        }
        public bool OnButton(Vector2 p) { foreach (var b in buttons) if (b.worldBound.Contains(p)) return true; return false; }
        public string PadAt(string[] ids, Vector2 p) { string r = null; float m = 26; foreach (var i in ids) { var e = ped[i]; if (e.resolvedStyle.display == DisplayStyle.None) continue; var b = e.worldBound; float d = new Vector2(Mathf.Max(b.xMin - p.x, 0, p.x - b.xMax), Mathf.Max(b.yMin - p.y, 0, p.y - b.yMax)).magnitude; if (d < m) { m = d; r = i; } } return r; }
        public void Press(HashSet<string> on)
        {
            foreach (var (id, e) in ped) { bool v = on.Contains(id); var bg = !v ? Idle : id == "brk" ? Ui.Red : id == "hb" ? Ui.Yel : Ui.Light(.88f); var fg = !v || id == "brk" ? Ui.Pap : Ui.Ink; e.style.backgroundColor = bg; e.style.color = fg; foreach (var q in e.Children()) { q.style.color = fg; q.MarkDirtyRepaint(); } e.style.scale = v ? new Vector2(.95f, .95f) : Vector2.one; }
        }
        public void Steer(float v) { if (game.Set.dir == "wheel") wheel.style.rotate = new Rotate(new Angle(v * Mathf.Rad2Deg)); else knob.style.translate = new Translate(v * (slide.resolvedStyle.width - knob.resolvedStyle.width) / 2 * .9f, 0); }
        public void PlaceSlide(Vector2 p) { var b = slide.parent.worldBound; float w = slide.resolvedStyle.width, h = slide.resolvedStyle.height; slide.style.right = StyleKeyword.Auto; slide.style.left = Mathf.Clamp(p.x - b.x - w / 2, 6, b.width - w - 6); slide.style.bottom = Mathf.Clamp(b.yMax - p.y - h / 2, 8, b.height * .6f); }

        public void Show(bool v) => root.style.display = v ? DisplayStyle.Flex : DisplayStyle.None;
        static Color Idle => Ui.Dark(.46f);   // Oscuro: con fondo claro se perdían sobre nieve, arena y pianos.
        public bool Touch { get; private set; }
        public void TouchPads(bool v) { Touch = Controls.HasTouch; pads.style.display = v && Touch ? DisplayStyle.Flex : DisplayStyle.None; }
        public void ToggleFps() { showFps = !showFps; fps.style.display = showFps ? DisplayStyle.Flex : DisplayStyle.None; }
        public void Begin(Race r) { flying = false; kmhN = -1; gearN = -99; posN = 0; t = 0; toastLeft = 0; toast.style.display = DisplayStyle.None; alt.style.display = DisplayStyle.None; Lights(-1); total.text = "/" + r.Cars.Count; map.Set(r.Track); Show(true); TouchPads(true); Layout(); root.schedule.Execute(Layout).ExecuteLater(60); }
        public void Lights(int n) { lights.style.display = n < 0 ? DisplayStyle.None : DisplayStyle.Flex; int i = 0; foreach (var e in lights.Children()) e.style.backgroundColor = i++ < n ? Ui.C(255, 42, 34) : Ui.C(43, 18, 20); }
        public void Toast(string a, string b, float d) { toastT.text = a.ToUpperInvariant(); toastT.style.display = a == "" ? DisplayStyle.None : DisplayStyle.Flex; toastS.text = b; toast.style.display = DisplayStyle.Flex; toastLeft = d; }

        public void Update(float dt, Race r, string phase, World w)
        {
            var p = r.Player; int k = (int)Math.Round(p.Speed * 3.6); if (k != kmhN) { kmhN = k; kmh.text = k.ToString(); } int g = p.Air ? -9 : p.Rev ? -1 : phase is not ("go" or "finish") ? 0 : p.Spec.ev ? 99 : p.Gear; if (g != gearN) { gearN = g; gear.text = g == -9 ? "" : g == -1 ? "R" : g == 0 ? "N" : g == 99 ? "D" : g.ToString(); }
            float q = Mathf.Clamp01((float)(p.Rpm / p.Spec.redline)); if (Mathf.Abs(q - rpm.Part) > .004f) { rpm.Part = q; rpm.Fill = q > .93f ? Ui.C(255, 42, 34) : q > .82f ? Ui.Yel : Ui.Pap; rpm.MarkDirtyRepaint(); } map.Draw(r);
            if (p.Air != flying) { flying = p.Air; alt.style.display = flying ? DisplayStyle.Flex : DisplayStyle.None; Layout(); }
            if (flying)
            {
                var A = p.Track.Air.At(p.Pr.S); float Y(double z) => Mathf.Clamp01((float)((z - A.Base) / (A.Top - A.Base))); double top = A.Ceiling(A.U(p.Pr.S)); tape.style.height = 84; float H = 84; me.style.bottom = Y(p.Z) * H - 9; gate.style.bottom = Y(p.Gate < A.Gates.Length ? A.Gates[p.Gate].Z - .9 : A.Guide(A.Len)) * H - 2; roof.style.bottom = Y(top) * H; altN.text = $"{Math.Round(p.Z - A.Base)} m"; altN.style.color = p.Z > top - 4 ? Ui.C(255, 90, 80) : Ui.Pap; altM.text = $"Máx. {Math.Round(A.Top - A.Base)}"; altG.text = $"Postas {p.Gates}/{A.Gates.Length}"; if (p.Out) Toast("", "Vuelve a la pista aérea", .4f);
            }
            if ((t -= dt) <= 0)
            {
                t = .12f; if (p.Place != posN) { posN = p.Place; pos.text = posN.ToString(); } int L = Mathf.Clamp(p.Lap + 1, 1, r.Laps); string s = $"Vuelta <b>{L}/{r.Laps}</b>\n{Catalog.Fmt(Math.Max(0, r.Time - p.LapStart))}"; if (s != lapS) lap.text = lapS = s;
                s = (p.LapTimes.Count > 0 ? $"Última {Catalog.Fmt(p.LapTimes[p.LapTimes.Count - 1])}\n" : "") + (!double.IsInfinity(p.Best) ? "Mejor " + Catalog.Fmt(p.Best) : !float.IsInfinity(game.Record) ? "Récord " + Catalog.Fmt(game.Record) : ""); if (s != timesS) times.text = timesS = s; if (order.resolvedStyle.display == DisplayStyle.Flex) Order(r, phase); if (p.Wrong > 1.2) Toast("Sentido contrario", "Da la vuelta o vuelve a la pista", .5f); if (showFps) fps.text = $"{game.Fps:0} fps";
            }
            if (toastLeft > 0 && (toastLeft -= dt) <= 0) toast.style.display = DisplayStyle.None;
        }
        // Nombre sobre cada amigo
        readonly List<(CarModel m, VisualElement e)> tags = new List<(CarModel, VisualElement)>();
        public void Tags(List<CarModel> models)
        {
            foreach (var t in tags) t.e.RemoveFromHierarchy(); tags.Clear();
            foreach (var m in models) { if (m.Body.Remote == null) continue; var e = Ui.Abs(Box(root, Ui.Dark(.72f)), 0, 0); root.Insert(0, e); Ui.Pad(e, 0, 8); ColorUtility.TryParseHtmlString(m.Body.Color, out var c); e.style.borderBottomWidth = 3; e.style.borderBottomColor = c; Ui.Text(e, m.Body.Nick, 16, "Bold"); tags.Add((m, e)); }
        }
        public void PlaceTags(Camera cam)
        {
            float W = Width, H = View.Height / ui.Scale;
            foreach (var (m, e) in tags)
            {
                var p = m.Root.transform.position + Vector3.up * 1.75f; var v = cam.WorldToViewportPoint(p); float d = v.z; bool on = !m.Body.Gone && d > 3 && d < 110 && v.x > -.02f && v.x < 1.02f && v.y > 0 && v.y < 1; e.style.opacity = on ? Mathf.Clamp01((110 - d) / 30) : 0; if (!on) continue;
                float k = Mathf.Clamp(14 / d, .62f, 1); e.style.translate = new Translate(v.x * W - safe.x, (1 - v.y) * H - safe.y); e.style.marginLeft = -e.resolvedStyle.width / 2; e.style.marginTop = -e.resolvedStyle.height; e.style.transformOrigin = new TransformOrigin(Length.Percent(50), Length.Percent(100)); e.style.scale = new Vector2(k, k);
            }
        }
        void Order(Race r, string phase)
        {
            while (order.childCount < r.Cars.Count) { var e = Ui.Row(order); e.style.alignItems = Align.Center; Ui.Size(Ui.Text(e, "", 17, "SemiBold", null, true), 20, 0); Ui.Margin(Ui.Size(Box(e), 5, 15), 0, 7, 0, 3); Ui.Size(Ui.Text(e, "", 17, "SemiBold", null, true), 120, 0); Ui.Text(e, "", 17, "Medium", null, true); }
            int i = 0; foreach (var e in order.Children()) { if (i >= r.Order.Count) { e.style.display = DisplayStyle.None; continue; } e.style.display = DisplayStyle.Flex; var c = r.Order[i++]; double g = (c.Progress - r.Player.Progress) / Math.Max(r.Player.Speed, 14); var col = c.IsPlayer ? Ui.Yel : Ui.Pap; ((Label)e[0]).text = i.ToString(); ColorUtility.TryParseHtmlString(c.Color, out var h); e[1].style.backgroundColor = h; ((Label)e[2]).text = Game.Name(c); ((Label)e[3]).text = c.Gone ? "Salió" : c.IsPlayer || c.Done || phase != "go" ? "" : (g > 0 ? "-" : "+") + Math.Abs(g).ToString("0.0"); e[0].style.color = e[2].style.color = e[3].style.color = col; }
        }
    }

    public sealed class MiniMap : VisualElement
    {
        readonly Svg line, base_, fly; readonly Dots dots; Vector2 off; float k; readonly List<Vector2[]> legs = new List<Vector2[]>();
        sealed class Dots : VisualElement { public Race R; public Func<double, double, Vector2> At; public Dots() { pickingMode = PickingMode.Ignore; generateVisualContent += m => { if (R == null) return; var p = m.painter2D; for (int i = R.Order.Count - 1; i >= 0; i--) { var c = R.Order[i]; ColorUtility.TryParseHtmlString(c.Color, out var h); void Disc(float r, Color q) { p.fillColor = q; p.BeginPath(); p.Arc(At(c.X, c.Y), r, 0, 360); p.Fill(); } Disc(c.IsPlayer ? 4.6f : 3.5f, Ui.Ink); Disc(c.IsPlayer ? 3.7f : 2.6f, c.IsPlayer ? Ui.Yel : h); } }; } }
        sealed class Lines : VisualElement { }
        Vector2[] road; Vector2 a, b;
        public MiniMap() { pickingMode = PickingMode.Ignore; dots = new Dots { At = P }; generateVisualContent += Paint; Add(Ui.Fill(dots)); }
        Vector2 P(double x, double y) => new Vector2(off.x + (float)x * k, off.y - (float)y * k);
        public void Set(Track t)
        {
            float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f; foreach (var p in t.P) { x0 = Mathf.Min(x0, (float)p.X); x1 = Mathf.Max(x1, (float)p.X); y0 = Mathf.Min(y0, (float)p.Y); y1 = Mathf.Max(y1, (float)p.Y); }
            k = Mathf.Min(100 / (x1 - x0), 76 / (y1 - y0)); off = new Vector2(56 - k * (x0 + x1) / 2, 44 + k * (y0 + y1) / 2); var r = new List<Vector2>(); for (int i = 0; i < t.N; i += Mathf.Max(1, t.N / 220)) r.Add(P(t.P[i].X, t.P[i].Y)); road = r.ToArray(); legs.Clear();
            if (t.Air != null) foreach (var l in t.Air.Legs) { var q = new List<Vector2>(); for (double u = 0; u < l.Len; u += 14) { var p = t.At(l.S0 + u); q.Add(P(p.X, p.Y)); } legs.Add(q.ToArray()); }
            var (ax, ay) = t.Point(t.FinishS, -13 / 1.0); var (bx, by) = t.Point(t.FinishS, 13); a = P(ax, ay); b = P(bx, by); var mid = (a + b) / 2; var d = (b - a).normalized * 5; a = mid - d; b = mid + d; MarkDirtyRepaint();
        }
        void Paint(MeshGenerationContext m)
        {
            if (road == null) return; var p = m.painter2D; p.lineJoin = LineJoin.Round; p.lineCap = LineCap.Butt; void Path(Vector2[] v, Color c, float w, bool close) { p.strokeColor = c; p.lineWidth = w; p.BeginPath(); for (int i = 0; i < v.Length; i++) if (i == 0) p.MoveTo(v[i]); else p.LineTo(v[i]); if (close) p.ClosePath(); p.Stroke(); }
            Path(road, Ui.Dark(.75f), 5.4f, true); Path(road, Ui.Pap, 2.8f, true); foreach (var l in legs) Path(l, Ui.C(23, 168, 232), 2.8f, false); Path(new[] { a, b }, Ui.Red, 2, false);
        }
        public void Draw(Race r) { dots.R = r; dots.MarkDirtyRepaint(); }
    }

    // Pantallas gigantes junto a la pista, con el orden de la carrera.
    public sealed class BigScreen
    {
        public readonly RenderTexture Texture; readonly UIDocument doc;
        public BigScreen(PanelSettings ps) { Texture = new RenderTexture(640, 360, 0, RenderTextureFormat.ARGB32) { useMipMap = true, autoGenerateMips = true, name = "BigScreen" }; ps.targetTexture = Texture; ps.scaleMode = PanelScaleMode.ConstantPixelSize; ps.scale = 1; ps.clearColor = true; ps.colorClearValue = Ui.C(18, 63, 143); var g = new GameObject("BigScreen"); UnityEngine.Object.DontDestroyOnLoad(g); doc = g.AddComponent<UIDocument>(); doc.panelSettings = ps; }
        public void Dispose() { if (doc) UnityEngine.Object.Destroy(doc.gameObject); Texture.Release(); UnityEngine.Object.Destroy(Texture); }
        public void Draw(Race r)
        {
            var e = doc.rootVisualElement; if (e == null || r == null) return; e.Clear(); e.style.backgroundColor = Ui.C(18, 63, 143); e.style.color = Ui.Pap; e.style.flexGrow = 1; int lap = 0; foreach (var c in r.Cars) lap = Mathf.Max(lap, c.Lap); Ui.Abs(Ui.Big(e, r.Player.Done ? "Meta" : $"Vuelta {Mathf.Clamp(lap + 1, 1, r.Laps)}/{r.Laps}", 74), 24, -10);
            for (int i = 0; i < Mathf.Min(5, r.Order.Count); i++) { var c = r.Order[i]; var w = Ui.Row(e); Ui.Abs(w, 0, 92 + i * 52, 0, null, null, 46); w.style.backgroundColor = c.IsPlayer ? Ui.Yel : Ui.Dark(.6f); w.style.alignItems = Align.Center; Ui.Pad(w, 0, 24); var f = c.IsPlayer ? Ui.Ink : Ui.Pap; Ui.Size(Ui.Text(w, (i + 1).ToString(), 38, "ExtraBold", f), 40, 0); ColorUtility.TryParseHtmlString(c.Color, out var h); Ui.Margin(Ui.Size(Ui.Box(w, h), 12, 34), 0, 18); Ui.Text(w, Game.Name(c), 38, "ExtraBold", f); }
        }
    }
}
