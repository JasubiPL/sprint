using System;
using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;
using UnityEngine.UIElements;

namespace Sprint
{
    // Taller, hojas de pista y ajustes, pausa, resultados y pantalla de carga.
    public sealed partial class Menu
    {
        readonly Ui ui; readonly Game game; readonly VisualElement root, stats, sheet, load, bar; readonly ScrollView cars, sws; readonly Label kind, name, trackName, trackSub, msg; readonly Svg trackMap; readonly Garage bay; string open = "", tab = "ctl"; float left; Label nextText; string nextName; Action next, swallow; float loadT; bool loading;
        Config Set => game.Set; static VisualElement Box(VisualElement p, Color? c = null) => Ui.Box(p, c); static void On(VisualElement e, bool v) => e.style.display = v ? DisplayStyle.Flex : DisplayStyle.None;
        Color Paint => CarModel.Lin(string.IsNullOrEmpty(Set.color) ? Catalog.Stock(Set.car) : Set.color); float right, cardH;

        public Menu(Ui u, Game g)
        {
            ui = u; game = g; root = Ui.Fill(Box(u.Root, Ui.Ink)); bay = new Garage(root); var ink0 = new Color(Ui.Ink.r, Ui.Ink.g, Ui.Ink.b, 0); var ink1 = ink0; ink1.a = .84f; Ui.Gradient(root, "h", false, (0, ink0), (.58f, ink0), (.8f, ink1), (1, ink1)); Ui.Gradient(root, "v", true, (0, ink0), (.6f, ink0), (1, new Color(ink0.r, ink0.g, ink0.b, .9f)));
            var body = Ui.Fill(Box(root)); this.body = body; var info = Ui.Abs(Box(body), null, 0, 0); this.info = info; var top = Ui.Row(info); top.style.justifyContent = Justify.FlexEnd; friends = Ui.Bt(top, "Con amigos", "team", Friends, Ui.Dark(.8f)); Ui.Pad(friends, 0, 10); friends.style.height = 46; friends.style.minHeight = 46; friends.style.flexGrow = 1; friends.style.marginRight = 5; var b = Ui.Btn(top, Ui.Dark(.8f), Settings); Ui.Size(b, 48, 46); b.style.alignItems = Align.Center; b.style.justifyContent = Justify.Center; Ui.Ico(b, "set");
            kind = Ui.Text(info, "", 15, "Bold", Ui.Yel, true); Ui.Margin(kind, 4); name = Ui.Big(info, "", 34, null, true); name.style.whiteSpace = WhiteSpace.NoWrap; Ui.Margin(name, -6, 0, 0); stats = Box(info);
            foreach (var t in new[] { "Potencia", "Velocidad", "0 a 100", "Peso" }) { var r = Ui.Row(stats); r.style.alignItems = Align.Center; r.style.height = 22; Ui.Size(Ui.Text(r, t, 16, "Bold", null, true), 74, 0); var line = Ui.Size(Box(r, Ui.Light(.22f)), 0, 7); line.style.flexGrow = 1; line.style.flexShrink = 1; var f = Box(line, Ui.Pap); f.style.height = 7; f.style.transitionProperty = new List<StylePropertyName> { "width" }; f.style.transitionDuration = new List<TimeValue> { .3f }; var v = Ui.Size(Ui.Text(r, "", 16, "Bold", null, true), 72, 0); v.style.unityTextAlign = TextAnchor.MiddleRight; }
            ScrollView Strip() { var s = new ScrollView(ScrollViewMode.Horizontal) { horizontalScrollerVisibility = ScrollerVisibility.Hidden, verticalScrollerVisibility = ScrollerVisibility.Hidden, touchScrollBehavior = ScrollView.TouchScrollBehavior.Elastic }; Ui.Abs(s); body.Add(s); return s; } sws = Strip(); cars = Strip();
            foreach (var c in Catalog.Cars) { string id = c.id; var k = Ui.Btn(cars.contentContainer, Ui.Glass, () => Pick(id), ""); k.name = id; k.style.marginRight = 6; k.style.flexShrink = 0; k.style.overflow = Overflow.Hidden; Ui.Abs(Ui.Text(k, c.name, 14.5f, "Bold"), 8, 4); var im = Ui.Abs(Box(k), 5, null, 5, 4); im.style.height = Length.Percent(58); Ui.Image(im, Content.Image($"Garage/{id}-side")); }
            race = Ui.Btn(body, Ui.None, TrackSheet); Ui.Fill(Ui.Skew(race, Ui.Dark(.88f))); race.style.flexDirection = FlexDirection.Row; race.style.alignItems = Align.Center; Ui.Pad(race, 4, 20); trackMap = new Svg("", new Rect(0, 0, 100, 74), 7) { Tint = Ui.Yel, Closed = true }; Ui.Margin(Ui.Size(trackMap, 42, 32), 0, 10); race.Add(trackMap); var tx = Box(race); tx.style.flexGrow = 1; trackName = Ui.Text(tx, "", 17, "Bold"); trackSub = Ui.Text(tx, "", 14.5f, "Medium", Ui.Dim); Ui.Ico(race, "next");
            go = Ui.Btn(body, Ui.None, g.Run, "go"); Ui.Fill(Ui.Skew(go, Ui.Red)); go.style.alignItems = Align.Center; go.style.justifyContent = Justify.Center; goText = Ui.Big(go, "Correr", 46); root.RegisterCallback<GeometryChangedEvent>(_ => Layout());
            sheet = Ui.Fill(Box(u.Root)); On(sheet, false); var art = Catalog.Theme.loading; load = Ui.Fill(Box(u.Root, ColorUtility.TryParseHtmlString(art.background, out var dark) ? dark : Color.black)); load.pickingMode = PickingMode.Position; load.style.alignItems = Align.Center; load.style.justifyContent = Justify.Center; var logo = Box(load); var pic = Content.Image(art.image); if (!pic) pic = Content.Image("Ui/jasubip");
            // Imagen completa con la barra abajo, o un logo al centro.
            if (art.cover) { Ui.Fill(logo); Ui.Image(logo, pic, BackgroundSizeType.Cover); Ui.Gradient(load, "load", true, (0, Ui.None), (.6f, Ui.None), (1, new Color(0, 0, 0, .8f))); load.style.justifyContent = Justify.FlexEnd; load.style.paddingBottom = 22; } else { Ui.Image(logo, pic); logo.style.height = Length.Percent(42); logo.style.width = Length.Percent(40); }
            if (art.title != "") Ui.Margin(Ui.Text(load, art.title, 28, "ExtraBold", null, art.cover), 14); var bb = Box(load, Ui.Light(.16f)); Ui.Margin(Ui.Size(bb, 260, 5), 14, 0, 8); bb.style.overflow = Overflow.Hidden; bar = Ui.Abs(Box(bb, Ui.Yel), 0, 0, null, 0, 80); msg = Ui.Text(load, "", 17, "SemiBold", Ui.Dim); loading = true; intro = Mathf.Clamp(art.seconds, .5f, 8); On(bb, false); barBox = bb; pill = Ui.Abs(Box(root, Ui.Dark(.84f))); Ui.Pad(pill, 7, 14); pillText = Ui.Text(pill, "", 15, "Bold"); On(pill, false);
        }
        readonly VisualElement body, info, barBox, pill; readonly Label pillText; readonly Button race, go, friends; readonly Label goText; float intro;
        void Layout()
        {
            float sc = ui.Scale, W = root.resolvedStyle.width, H = root.resolvedStyle.height; if (!(W > 1)) return; var S = View.Safe; float l = S.x / sc + 14, r = W - S.xMax / sc + 14, t = H - S.yMax / sc + 12, bt = S.y / sc + 12; bool tall = H >= 560; right = Mathf.Clamp(W * .275f, 214, 340); cardH = tall ? 104 : H < 350 ? 66 : 78; float rh = tall ? 62 : 50, gap = 14;
            Ui.Abs(info, null, t, r, null, right); Ui.Abs(cars, l, null, r + right + gap, bt, null, cardH); Ui.Abs(sws, l - 8, null, r + right + gap, bt + cardH + 6, null, 46); Ui.Abs(pill, l, t); Ui.Abs(race, null, null, r, bt + cardH + 6, right, rh); Ui.Abs(go, null, null, r, bt, right, cardH); goText.style.fontSize = tall ? 58 : 46; nameSize = Mathf.Clamp(W * .039f, 30, 50); FitName(); foreach (var c in cars.contentContainer.Children()) Ui.Size(c, cardH * 1.56f, cardH); Center();
        }
        // El nombre siempre cabe en una línea: con dos, las cifras quedaban debajo del botón de pista.
        float nameSize = 34; void FitName() => name.style.fontSize = Mathf.Min(nameSize, right / (Mathf.Max(1, name.text.Length) * .5f));
        void Center() { var c = cars.contentContainer.Q(Set.car); if (c != null) cars.schedule.Execute(() => { float w = cardH * 1.56f + 6, v = cars.resolvedStyle.width; cars.scrollOffset = new Vector2(Mathf.Max(0, Catalog.CarIndex(Set.car) * w - (v - w) / 2), 0); }).ExecuteLater(30); }
        void Pick(string id) { if (id == Set.car) return; Set.car = id; Set.color = ""; Set.Save(); Refresh(); Center(); Sound.Fx("pick"); game.Audio.Rev(Catalog.Car(id).engine); }
        public void Turn(int d) { int n = Catalog.Cars.Length; Pick(Catalog.Cars[(Catalog.CarIndex(Set.car) + d + n) % n].id); }

        public void Refresh()
        {
            var c = Catalog.Car(Set.car); kind.text = c.kind; name.text = c.name.ToUpperInvariant(); if (right > 0) FitName(); var inv = System.Globalization.CultureInfo.InvariantCulture; var v = new[] { (c.hp / 1306, c.hp.ToString("N0", inv) + " cv"), (c.kmh / 341, c.kmh + " km/h"), (2.3 / c.t100, c.t100.ToString(inv) + " s"), (c.mass / 2475, c.mass.ToString("N0", inv) + " kg") };
            for (int i = 0; i < 4; i++) { stats[i][1][0].style.width = Length.Percent(Mathf.Clamp((float)v[i].Item1 * 100, 8, 100)); ((Label)stats[i][2]).text = v[i].Item2; }
            sws.Clear(); string cur = string.IsNullOrEmpty(Set.color) ? Catalog.Stock(Set.car) : Set.color; 
            foreach (var q in Catalog.Colors(Set.car)) { string hex = q; var b = Ui.Btn(sws, Ui.None, () => { Set.color = hex == Catalog.Stock(Set.car) ? "" : hex; Set.Save(); Refresh(); }, "paint"); Ui.Size(b, 46, 46); b.style.alignItems = Align.Center; b.style.justifyContent = Justify.Center; bool sel = q == cur; ColorUtility.TryParseHtmlString(q, out var col); var ring = Ui.Round(Ui.Size(Box(b, sel ? Ui.Pap : Ui.Light(.55f)), sel ? 38 : 30, sel ? 38 : 30), 19); ring.style.alignItems = Align.Center; ring.style.justifyContent = Justify.Center; var mid = ring; if (sel) { mid = Ui.Round(Ui.Size(Box(ring, Ui.Ink), 32, 32), 16); mid.style.alignItems = Align.Center; mid.style.justifyContent = Justify.Center; } var dot = Ui.Round(Ui.Size(Box(mid, col), 26, 26), 13); if (Catalog.Paint(q) is { Wrapped: true } w && Content.Image("Wraps/" + w.wrap) is { } art) { dot.style.overflow = Overflow.Hidden; Ui.Image(Ui.Abs(Box(dot), -13, -4, null, null, 52, 52), art); } }
            foreach (var e in cars.contentContainer.Children()) { bool sel = e.name == Set.car; e.style.backgroundColor = sel ? Ui.Pap : Ui.Glass; e.style.color = sel ? Ui.Ink : Ui.Pap; }
            var t = Catalog.Info(Set.track); trackMap.Line = Fit(t.Map); trackMap.MarkDirtyRepaint(); trackName.text = t.Name; var room = game.Room; trackSub.text = room != null ? room.IsHost ? "Tú eliges la pista" : "La elige el anfitrión" : $"{Level.Of(Set.level).Name}, {Set.rivals + 1} autos"; bay.Show(Set.car, Paint, Catalog.Paint(string.IsNullOrEmpty(Set.color) ? Catalog.Stock(Set.car) : Set.color));
            friends.Q<Label>().text = room != null ? $"{room.Code} · {Mathf.Max(1, room.Mates.Count)} de 4" : "Con amigos"; friends.style.backgroundColor = room != null ? Ui.Yel : Ui.Dark(.8f); friends.style.color = room != null ? Ui.Ink : Ui.Pap; goText.text = room != null ? "SALA" : "CORRER"; room?.SetLook(Set.car, Set.color);
        }
        static Vector2[] Fit(Vector2[] m) { float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f; foreach (var p in m) { x0 = Mathf.Min(x0, p.x); x1 = Mathf.Max(x1, p.x); y0 = Mathf.Min(y0, p.y); y1 = Mathf.Max(y1, p.y); } float k = Mathf.Min(92 / (x1 - x0), 66 / (y1 - y0)); var c = new Vector2(x0 + x1, y0 + y1) / 2; return Array.ConvertAll(m, p => (p - c) * k + new Vector2(50, 37)); }

        public bool Loading => loading;
        public void Open() { On(root, true); CloseSheet(); Refresh(); Center(); }
        public void Close() { On(root, false); CloseSheet(); }
        public void CloseSheet() { open = ""; next = null; On(sheet, false); sheet.Clear(); }
        public void Back() { if (open is "race" or "settings" or "update" or "season" or "account" or "friends" or "lobby") CloseSheet(); else if (open == "" && !game.InRace && !loading) Application.Quit(); }
        public void Loader(bool on, string text = "") { loading = on; intro = 0; On(load, on); On(barBox, on); msg.text = text; }
        public void Update(float dt)
        {
            Lift();
            if (intro > 0 && (intro -= dt) <= 0) { loading = false; On(load, false); } if (loading) { loadT += dt; bar.style.left = Mathf.PingPong(loadT * 260, 180); }
            if (!loading && !game.InRace && open == "" && game.Room == null && Updates.Latest != null && !Updates.Told) UpdateSheet(); else if (!loading && !game.InRace && open == "" && game.Room == null && !Season.Told && Season.State is Season.Step.Ask or Season.Step.Ready) SeasonNews(); Pill();
            if (!game.InRace) bay.Update(dt); if (next != null) { int a = Mathf.CeilToInt(left); left -= dt; int b = Mathf.CeilToInt(left); if (left <= 0) { var f = next; next = null; f(); } else if (a != b) nextText.text = $"{nextName} en {b} s".ToUpperInvariant(); }
        }

        // ---------- hojas
        VisualElement Panel(string id, string title, out VisualElement content, Color? back = null)
        {
            open = id; next = null; sheet.Clear(); On(sheet, true); var dim = Ui.Btn(sheet, Ui.Dark(.5f), CloseSheet, "back"); dim.focusable = false; Ui.Fill(dim); float sc = ui.Scale; var S = View.Safe; float r = (View.Width - S.xMax) / sc; var p = Ui.Abs(Box(sheet, Ui.Ink), null, 0, 0, 0); p.pickingMode = PickingMode.Position; p.style.width = Mathf.Min(660 + r, View.Width / sc); p.style.paddingRight = r; p.style.paddingTop = (View.Height - S.yMax) / sc; p.style.paddingBottom = S.y / sc;
            var h = Ui.Row(p); h.style.alignItems = Align.Center; Ui.Pad(h, 6, 12); h.style.paddingLeft = 20; h.style.flexShrink = 0; var tt = Ui.Big(h, title, 34); tt.style.flexGrow = 1; var x = Ui.Btn(h, Ui.Light(.1f), CloseSheet, "back"); Ui.Size(x, 48, 44); x.style.alignItems = Align.Center; x.style.justifyContent = Justify.Center; Ui.Ico(x, "x");
            var sv = new ScrollView(ScrollViewMode.Vertical) { verticalScrollerVisibility = ScrollerVisibility.Hidden, horizontalScrollerVisibility = ScrollerVisibility.Hidden }; sv.style.flexGrow = 1; sv.style.flexShrink = 1; p.Add(sv); content = sv.contentContainer; Ui.Pad(content, 2, 20); return p;
        }
        void Rows(VisualElement p, params (string t, string s, (object v, string n)[] o, Func<object> get, Action<object> set)[] rows)
        {
            foreach (var r in rows)
            {
                var e = Ui.Row(p); e.style.alignItems = Align.Center; e.style.marginBottom = 7; var l = Ui.Size(Box(e), 178, 0); var tl = Ui.Text(l, r.t, 17, "Bold"); if (r.s != "") { var sm = Ui.Text(l, r.s, 14, "Medium", Ui.Dim); sm.style.whiteSpace = WhiteSpace.Normal; } var seg = Ui.Row(e); seg.style.flexGrow = 1; seg.style.flexBasis = 0; var bs = new List<Button>();
                void Mark() { for (int i = 0; i < bs.Count; i++) { bool on = Equals(r.o[i].v, r.get()); bs[i].style.backgroundColor = on ? Ui.Pap : Ui.Soft; bs[i].style.color = on ? Ui.Ink : Ui.Pap; } }
                foreach (var (v, n) in r.o) { var b = Ui.Btn(seg, Ui.Soft, () => { r.set(v); Set.Save(); Mark(); if (!game.InRace) Refresh(); }, "tick"); b.style.flexGrow = 1; b.style.flexBasis = 0; b.style.height = 44; b.style.marginLeft = 3; b.style.alignItems = Align.Center; b.style.justifyContent = Justify.Center; Ui.Text(b, n, 17, "Bold"); bs.Add(b); } Mark();
            }
        }
        static (object, string)[] YesNo => new (object, string)[] { (true, "Sí"), (false, "No") };
        // Tarjetas de las pistas. Regresa cómo volver a marcar la elegida.
        Action Tracks(VisualElement c, float h, Func<string> chosen, Action<string> pick)
        {
            var g = Ui.Row(c); g.style.flexWrap = Wrap.Wrap; g.style.justifyContent = Justify.SpaceBetween; g.style.flexShrink = 0; var cards = new List<(string id, VisualElement e, VisualElement tag)>(); void Mark() { foreach (var (id, e, tag) in cards) { bool on = id == chosen(); Ui.Border(e, on ? 5 : 0, Ui.Yel); On(tag, on); } }
            foreach (var t in Catalog.Courses)
            {
                var i = Catalog.Info(t.id); var b = Ui.Btn(g, Color.black, () => { pick?.Invoke(i.Id); Mark(); }, pick != null ? "tap" : ""); if (pick == null) { b.SetEnabled(false); b.style.opacity = i.Id == chosen() ? 1 : .55f; } b.name = i.Id; b.style.width = Length.Percent(32.6f); b.style.height = h; b.style.marginBottom = 7; b.style.overflow = Overflow.Hidden; var im = Ui.Fill(Box(b)); Ui.Image(im, Content.Image("Garage/track-" + i.Id), BackgroundSizeType.Cover); Ui.Gradient(b, "card", true, (0, Ui.Dark(.12f)), (.3f, Ui.Dark(.12f)), (1, Ui.Dark(.92f)));
                var m = new Svg("", new Rect(0, 0, 100, 74), 4) { Line = Fit(i.Map), Closed = true }; Ui.Abs(m, null, 7, 8, null, 56, 41); b.Add(m); var x = Ui.Abs(Box(b), 10, null, 6, 7); Ui.Big(x, i.Name, 22, null, true); var sub = Ui.Text(x, i.Text, 13.5f, "SemiBold", null, true); sub.style.whiteSpace = WhiteSpace.Normal; var tag = Ui.Abs(Box(b, Ui.Yel), 0, 0); Ui.Pad(tag, 3, 10); Ui.Text(tag, "Elegida", 15, "ExtraBold", Ui.Ink); var edge = Ui.Fill(Box(b)); cards.Add((i.Id, edge, tag));
            }
            Mark(); return Mark;
        }
        void TrackSheet()
        {
            if (game.Room != null) { Lobby(); return; }
            var p = Panel("race", "Pista y carrera", out var c); Tracks(c, Mathf.Clamp(View.Height / ui.Scale * .29f, 108, 190), () => Set.track, t => { Set.track = t; Set.Save(); Refresh(); });
            Rows(c, ("Rivales", "", new (object, string)[] { ("facil", "Fácil"), ("normal", "Normal"), ("dificil", "Difícil") }, () => Set.level, v => Set.level = (string)v), ("Parrilla", "", new (object, string)[] { (4, "5 autos"), (7, "8 autos") }, () => Set.rivals, v => Set.rivals = (int)v), ("Ayudas", "Frenado, tracción y giro", YesNo, () => Set.assist, v => Set.assist = (bool)v));
            var f = Ui.Row(p); Ui.Pad(f, 7, 20); f.style.flexShrink = 0; f.style.justifyContent = Justify.FlexEnd; var run = Ui.Btn(f, Ui.None, game.Run, "go"); Ui.Size(run, 210, 50); Ui.Fill(Ui.Skew(run, Ui.Red)); run.style.alignItems = Align.Center; run.style.justifyContent = Justify.Center; Ui.Big(run, "Correr", 32);
        }
        void CtlRows(VisualElement c) => Rows(c, ("Dirección", "", new (object, string)[] { ("btns", "Flechas"), ("wheel", "Volante"), ("slide", "Deslizar") }, () => Set.dir, v => Set.dir = (string)v), ("Acelerador", "En modo avión siempre acelera sola", new (object, string)[] { ("pedal", "Pedal"), ("auto", "Automático") }, () => Set.throttle, v => Set.throttle = (string)v), ("Ayuda en curvas", "El auto acompaña tu giro", YesNo, () => Set.help, v => Set.help = (bool)v), ("Sensibilidad", "Qué tanto mueves el dedo", new (object, string)[] { (0, "Baja"), (1, "Media"), (2, "Alta") }, () => Set.sens, v => Set.sens = (int)v), ("Tamaño de botones", "", new (object, string)[] { (0, "Chico"), (1, "Medio"), (2, "Grande") }, () => Set.size, v => Set.size = (int)v), ("Mano de los pedales", "", new (object, string)[] { (false, "Derecha"), (true, "Izquierda") }, () => Set.left, v => Set.left = (bool)v), ("Vibración", "", YesNo, () => Set.vibrate, v => Controls.Vibrate = Set.vibrate = (bool)v));
        public void Settings()
        {
            var p = Panel("settings", "Ajustes", out var c); var tabs = Ui.Row(null); Ui.Pad(tabs, 0, 20); tabs.style.paddingBottom = 9; tabs.style.flexShrink = 0; p.Insert(1, tabs); foreach (var (k, n) in new[] { ("ctl", "Controles"), ("img", "Imagen"), ("snd", "Sonido"), ("about", "Acerca de") }) { string key = k; bool on = k == tab; var b = Ui.Btn(tabs, on ? Ui.Pap : Ui.None, () => { tab = key; Settings(); }); Ui.Pad(b, 4, 18); b.style.height = 44; b.style.justifyContent = Justify.Center; b.style.color = on ? Ui.Ink : Ui.Pap; Ui.Text(b, n, 18, "Bold"); }
            if (tab == "ctl") CtlRows(c); else if (tab == "img") Rows(c, ("Gráficos", "Móvil es el más fluido", new (object, string)[] { ("movil", "Móvil"), ("alta", "Alta") }, () => Set.q, v => { Set.q = (string)v; game.Quality(); })); else if (tab == "snd") Rows(c, ("Sonido", "", YesNo, () => Set.sound, v => { Set.sound = (bool)v; game.Audio.Volume = Set.sound ? 1 : 0; }), ("Música del taller", "", YesNo, () => Set.music, v => Set.music = (bool)v)); else About(c);
        }
        void About(VisualElement c)
        {
            var r = Ui.Row(c); r.style.alignItems = Align.Center; Ui.Pad(r, 6, 0); var im = Ui.Size(Box(r), 130, 152); Ui.Image(im, Content.Image("Ui/jasubip")); var x = Box(r); x.style.flexShrink = 1; Ui.Margin(x, 0, 0, 0, 22); var t = Ui.Text(x, "Sprint es un juego de carreras en 3D con autos que se transforman en avión. Hecho por JasubiP.", 18); t.style.whiteSpace = WhiteSpace.Normal; Ui.Margin(Ui.Text(x, "Versión " + Application.version + (Catalog.Theme.content == Application.version ? "" : ", contenido " + Catalog.Theme.content) + (Catalog.Theme.name == "" ? "" : " · " + Catalog.Theme.name), 18, "Bold", Ui.Yel), 8); if (Updates.Latest != null) { var nv = Ui.Row(x); Ui.Margin(nv, 8); Ui.Bt(nv, "Descargar la " + Updates.Latest, "", Updates.Download, Ui.Red, 20); } else if (Season.State != Season.Step.None) { var nv = Ui.Row(x); Ui.Margin(nv, 8); Ui.Bt(nv, Season.Name, "", () => SeasonSheet(), Ui.Red, 20); } var go = Ui.Row(x); Ui.Margin(go, 12, 0, 12); Ui.Margin(Ui.Bt(go, "jasubip.com", "", () => Application.OpenURL("https://www.jasubip.com"), Updates.Latest == null ? Ui.Red : null, 20), 0, 8); Ui.Bt(go, "Código en GitHub", "", () => Application.OpenURL("https://github.com/JasubiPL/sprint")); var s = Ui.Text(x, "© 2026 JasubiPL. Proyecto independiente, sin relación con los fabricantes de los autos. Fuente Saira Condensed, licencia OFL.", 14, "Medium", Ui.Dim); s.style.whiteSpace = WhiteSpace.Normal;
        }
        void UpdateSheet()
        {
            Updates.Told = true; Panel("update", "Hay una versión nueva", out var c); var t = Ui.Text(c, $"Ya puedes descargar Sprint {Updates.Latest}. Tienes la {Application.version}.", 20, "SemiBold"); t.style.whiteSpace = WhiteSpace.Normal;
            var s = Ui.Margin(Ui.Text(c, "Se descarga con tu navegador. Al terminar, abre el archivo e instálalo encima: tus récords y ajustes se quedan.", 17, "Medium", Ui.Dim), 8, 0, 18); s.style.whiteSpace = WhiteSpace.Normal;
            var go = Ui.Row(c); Ui.Margin(Ui.Bt(go, "Descargar", "", () => { CloseSheet(); Updates.Download(); }, Ui.Red, 22), 0, 8); Ui.Bt(go, "Ahora no", "", CloseSheet, null, 22);
        }
        // ---------- temporada nueva
        void Pill() { bool on = Season.State == Season.Step.Loading && !game.InRace; On(pill, on); if (on) { string s = $"Bajando {Season.Name}: {Mathf.FloorToInt(Season.Part * 100)} %"; if (pillText.text != s) pillText.text = s; } if (open == "season" && seasonStep != Season.State) SeasonSheet(seasonNeed); }
        // Con WiFi baja sola; con datos móviles pregunta antes.
        void SeasonNews() { if (Season.State == Season.Step.Ask && Application.internetReachability != NetworkReachability.ReachableViaCarrierDataNetwork) { game.GetSeason(); return; } Season.Told = true; SeasonSheet(); }
        Season.Step seasonStep; bool seasonNeed;
        /// <param name="need">Para entrar con amigos: todos deben tener los mismos autos y pistas.</param>
        public void SeasonSheet(bool need = false)
        {
            seasonNeed = need; var st = seasonStep = Season.State; if (st == Season.Step.None) { CloseSheet(); return; } bool ready = st == Season.Step.Ready; Panel("season", ready ? "¡Ya está " + Season.Name + "!" : Season.Name, out var c);
            string t = st switch { Season.Step.Ready => "El juego vuelve a cargar en unos segundos. Tus récords y ajustes se quedan.", Season.Step.Loading => $"Se está descargando{(Season.Left > 0 ? $". Son {Season.Megas} en total" : "")}. Puedes seguir jugando mientras tanto.", Season.Step.Failed => $"No se pudo terminar la descarga. Faltan {Season.Megas}; lo que ya bajó se conserva.", _ => $"Hay contenido nuevo y pesa {Season.Megas}. No hace falta instalar otra vez la app." };
            Wrapped(Ui.Text(c, t, 20, "SemiBold")); if (need) Ui.Margin(Wrapped(Ui.Text(c, "Para correr con amigos, todos deben tener el mismo contenido.", 17, "Medium", Ui.Yel)), 8); else if (st == Season.Step.Ask && Application.internetReachability == NetworkReachability.ReachableViaCarrierDataNetwork) Ui.Margin(Wrapped(Ui.Text(c, "Estás usando datos móviles.", 17, "Medium", Ui.Yel)), 8);
            var go = Ui.Margin(Ui.Row(c), 18); if (ready) Ui.Margin(Ui.Bt(go, "Ver ahora", "", game.Reload, Ui.Red, 22), 0, 8); else if (st != Season.Step.Loading) Ui.Margin(Ui.Bt(go, st == Season.Step.Failed ? "Intentar otra vez" : "Descargar", "", () => { CloseSheet(); game.GetSeason(); }, Ui.Red, 22), 0, 8); Ui.Bt(go, ready ? "Al abrir otra vez" : st == Season.Step.Loading ? "Cerrar" : "Ahora no", "", CloseSheet, null, 22);
        }
        /// <summary>La sala corre una pista que este equipo no tiene: antes abría otra sin avisar.</summary>
        public void Missing() { game.CheckSeason(); Panel("season", "Falta contenido", out var c); seasonStep = Season.State; Wrapped(Ui.Text(c, "La sala eligió una pista que todavía no tienes. Descárgala y vuelve a entrar con el mismo código.", 20, "SemiBold")); }
        public void Dispose() => bay.Dispose();
        VisualElement Aside(string title) { float sc = ui.Scale; var S = View.Safe; var a = Ui.Abs(Box(sheet, Ui.Dark(.94f)), 0, 0, null, 0); a.pickingMode = PickingMode.Position; a.style.width = Mathf.Clamp(View.Width / sc * .31f, 236, 320) + S.x / sc; a.style.paddingLeft = S.x / sc + 14; a.style.paddingRight = 14; a.style.paddingTop = 14; Ui.Margin(Ui.Big(a, title, 42), 0, 0, 6, 8); return a; }
        public void PauseSheet(bool ctl = false)
        {
            open = "pause"; sheet.Clear(); On(sheet, true); var bg = Ui.Fill(Box(sheet, Ui.Dark(.5f))); bg.pickingMode = PickingMode.Position; bool online = game.Online; var a = Aside(online ? "Menú" : "Pausa"); void B(string t, string i, Action f, Color? c = null) { var b = Ui.Margin(Ui.Bt(a, t, i, f, c, 20, true), 0, 0, 5); b.style.minHeight = 50; if (c == Ui.Pap) b.style.color = Ui.Ink; } B("Seguir", "play", () => game.Pause(false), Ui.Red); if (!online) B("Reiniciar", "redo", game.Run); B("Controles", "ctl", () => PauseSheet(!ctl), ctl ? Ui.Pap : null); if (online) B("Salir de la sala", "exit", game.LeaveRoom); else B("Salir al menú", "exit", game.ToMenu);
            float x = a.style.width.value.value; var side = Ui.Abs(Box(sheet), x + 24, 22, 24, 14); var p = game.Race.Player; if (ctl) { side.style.backgroundColor = Ui.Dark(.94f); side.pickingMode = PickingMode.Position; var sv = new ScrollView(ScrollViewMode.Vertical) { verticalScrollerVisibility = ScrollerVisibility.Hidden }; Ui.Pad(sv, 14, 16); sv.style.flexGrow = 1; side.Add(sv); CtlRows(sv.contentContainer); return; }
            Ui.Big(side, p.Place + ".º lugar", 52, null, true); Ui.Text(side, $"Vuelta {Mathf.Clamp(p.Lap + 1, 1, game.Race.Laps)} de {game.Race.Laps}{(double.IsInfinity(p.Best) ? "" : " · Mejor " + Catalog.Fmt(p.Best))}\n{(online ? "La carrera sigue para todos." : $"{Catalog.Info(Set.track).Name}, {p.Spec.name}")}", 20, "SemiBold", null, true);
        }
        void Table(VisualElement row, Race r, Func<CarBody, string> late)
        {
            float tall = View.Height / ui.Scale; var tb = Box(row, Ui.Dark(.92f)); tb.style.flexGrow = 1; tb.style.alignSelf = Align.FlexStart; int n = 0; foreach (var c in r.Order) { var e = Ui.Row(tb); Ui.Pad(e, r.Cars.Count > 5 && tall < 460 ? 1 : 4, 10); if (c.IsPlayer) { e.style.backgroundColor = Ui.Yel; e.style.color = Ui.Ink; } string w = c.IsPlayer ? "ExtraBold" : "SemiBold"; Ui.Size(Ui.Text(e, (++n).ToString(), 17, w), 28, 0); var nm = Ui.Text(e, Game.Name(c), 17, w); nm.style.flexGrow = 1; foreach (var s in new[] { Catalog.Fmt(c.Best), c.Done ? Catalog.Fmt(c.FinishTime) : late(c) }) { var l = Ui.Size(Ui.Text(e, s, 17, w), 92, 0); l.style.unityTextAlign = TextAnchor.MiddleRight; } }
        }
        public void Results(Race r, int place)
        {
            open = "results"; sheet.Clear(); On(sheet, true); var bg = Ui.Fill(Box(sheet, Ui.Dark(.62f))); bg.pickingMode = PickingMode.Position; var p = r.Player; float W = Mathf.Min(1000, View.Width / ui.Scale - 60), tall = View.Height / ui.Scale; var q = Box(bg); bg.style.alignItems = Align.Center; bg.style.justifyContent = Justify.Center; q.style.width = W; Ui.Big(q, place == 1 ? "¡Victoria!" : place + ".º lugar", tall < 460 ? 54 : 78, null, true); Ui.Margin(Ui.Text(q, $"Mejor vuelta {Catalog.Fmt(p.Best)}, tiempo total {Catalog.Fmt(p.FinishTime)}.", 19, "SemiBold", null, true), 0, 0, 8);
            var row = Ui.Row(q); Table(row, r, c => "En pista");
            var acts = Ui.Margin(Ui.Size(Box(row), Mathf.Clamp(W * .3f, 220, 300), 0), 0, 0, 0, 22); var to = place == 1 ? Catalog.Next(Set.track) : null; void Red(string t, Action f) { var b = Ui.Btn(acts, Ui.None, f, "go"); Ui.Margin(Ui.Size(b, 0, 70), 0, 0, 8); Ui.Fill(Ui.Skew(b, Ui.Red)); b.style.alignItems = Align.Center; b.style.justifyContent = Justify.Center; nextText = Ui.Big(b, t, 26); nextText.style.whiteSpace = WhiteSpace.Normal; nextText.style.unityTextAlign = TextAnchor.MiddleCenter; }
            void B(string t, string i, Action f) { var b = Ui.Margin(Ui.Bt(acts, t, i, f, Ui.Dark(.92f)), 0, 0, 7); }
            Action adv = () => { next = null; Set.track = to.id; Set.Save(); game.ToMenu(); game.Run(); }; if (to != null) Red(to.name + " en 5 s", adv); else Red("Otra vez", game.Run); if (to != null) B("Otra vez", "redo", game.Run); B("Cambiar de pista", "next", () => { game.ToMenu(); TrackSheet(); }); B("Cambiar de auto", "car", game.ToMenu); if (to != null) { nextName = to.name; left = 5; next = adv; }
        }
        public string State => open; public void OpenTrackSheet() => TrackSheet(); public void SetTab(string t) { tab = t; Settings(); }
    }
}
