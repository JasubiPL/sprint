using System;
using System.Linq;
using Sprint.Core;
using UnityEngine;
using UnityEngine.UIElements;

namespace Sprint
{
    // Con amigos: cuenta, crear sala o entrar con código, sala y resultados. Sigue las hojas de web/js/main.js.
    public sealed partial class Menu
    {
        string drawn = "", shown = ""; bool asking;
        Room Room => game.Room;
        static Label Wrapped(Label l) { l.style.whiteSpace = WhiteSpace.Normal; return l; }

        TextField Field(VisualElement p, string label, int max, bool secret = false)
        {
            var box = Box(p); box.style.flexGrow = 1; box.style.flexBasis = 0; if (label != "") Ui.Margin(Ui.Text(box, label, 16, "Bold"), 0, 0, 3);
            var f = new TextField { maxLength = max, isPasswordField = secret, maskChar = '•' }; Ui.Margin(f); f.style.height = 48; f.textEdition.autoCorrection = false; box.Add(f);
            var i = f.Q(TextField.textInputUssName); Ui.Pad(i, 0, 12); Ui.Border(i, 2, Ui.Light(.4f)); Ui.Round(i, 0); i.style.backgroundColor = Ui.Light(.1f); i.style.color = Ui.Pap; i.style.fontSize = 20; Ui.Font(i, "Bold"); i.style.unityTextAlign = TextAnchor.MiddleLeft;
            f.RegisterCallback<FocusInEvent>(_ => { typing = box; if (Time.unscaledTime - blurred < .25f) { again = f; until = Time.unscaledTime + .8f; } Ui.Border(i, 2, Ui.Yel); }); f.RegisterCallback<FocusOutEvent>(_ => { if (typing == box) typing = null; blurred = Time.unscaledTime; if (again == f) { again = null; if (Time.unscaledTime < until) f.schedule.Execute(() => { if (typing == null) f.Focus(); }).ExecuteLater(120); } Ui.Border(i, 2, Ui.Light(.4f)); }); return f;
        }
        // El teclado de Android tapa más de la mitad de la pantalla: la hoja sube hasta dejar el campo arriba.
        VisualElement typing, lifted; float lift, hold;
        // Al tocar otro campo con el teclado abierto, Unity cierra el teclado anterior y con él suelta el campo nuevo: se vuelve a enfocar una vez.
        TextField again; float until, blurred = -9;
        void Lift()
        {
            float y = 0; var p = sheet.childCount > 1 ? sheet[1] : null; if (p != null && typing?.panel != null && TouchScreenKeyboard.visible) { y = Mathf.Max(0, typing.worldBound.yMin - p.worldBound.yMin - 8); hold = Time.unscaledTime + .5f; }
            // Al pasar de un campo a otro el teclado se cierra un instante: si la hoja bajara, el dedo soltaría en otro lado.
            else if (p != null && p == lifted && Time.unscaledTime < hold) return;
            if (p == null || p == lifted && Mathf.Abs(y - lift) < .5f) return; lifted = p; lift = y; p.style.translate = new Translate(0, -y);
        }

        // Botón Con amigos
        async void Friends()
        {
            if (Room != null) { Lobby(); return; } if (Season.State != Season.Step.None) { SeasonSheet(true); return; } if (!game.Account.In) { SignIn(); return; } if (asking) return;
            asking = true; friends.Q<Label>().text = "Conectando"; bool ok = false; try { game.CheckSeason(); ok = await game.Account.Fresh(); } finally { asking = false; }
            if (game.InRace || Room != null) return; Refresh(); if (open != "") return; if (ok) Doors(); else SignIn("", game.Account.In ? Account.Off : "Tu sesión terminó. Entra otra vez.");
        }

        /// <param name="code">Sala a la que iba.</param>
        public void SignIn(string code = "", string note = "", bool create = false, string name = "", string pass = "")
        {
            var p = Panel("account", "Con amigos", out var c); var tabs = Ui.Row(null); Ui.Pad(tabs, 0, 20); tabs.style.paddingBottom = 9; tabs.style.flexShrink = 0; p.Insert(1, tabs); TextField user = null, word = null;
            foreach (var (k, n) in new[] { (false, "Ya tengo cuenta"), (true, "Crear cuenta") }) { bool nu = k, on = k == create; var b = Ui.Btn(tabs, on ? Ui.Pap : Ui.None, () => SignIn(code, "", nu, user.value, word.value)); Ui.Pad(b, 4, 18); b.style.height = 44; b.style.justifyContent = Justify.Center; b.style.color = on ? Ui.Ink : Ui.Pap; Ui.Text(b, n, 18, "Bold"); }
            Ui.Margin(Wrapped(Ui.Text(c, (code != "" ? $"Entra para llegar a la sala {code}." : "Hasta 4 jugadores en la misma carrera.") + " Solo usuario y contraseña, sin correo.", 18, "SemiBold")), 0, 0, 10);
            var two = Ui.Row(c); user = Field(two, "Usuario", 14); var gap = Box(two); gap.style.width = 14; word = Field(two, "Contraseña", 72, true); user.SetValueWithoutNotify(name); word.SetValueWithoutNotify(pass);
            if (create) Ui.Margin(Wrapped(Ui.Text(c, "Guarda tu contraseña: sin correo no hay forma de recuperarla.", 16, "Medium", Ui.Dim)), 8);
            var msg = Wrapped(Ui.Text(c, note, 17, "Bold", Ui.Yel)); Ui.Margin(msg, 8, 0, 8); msg.style.minHeight = 22; var row = Ui.Row(c); Button send = null; bool busy = false;
            async void Send()
            {
                if (busy) return; busy = true; send.SetEnabled(false); msg.text = "Un momento"; string error = "";
                try { await game.Account.Open(create, user.value, word.value); } catch (AccountError e) { error = e.Message; }
                busy = false; send.SetEnabled(true); if (open != "account" || msg.panel == null) return;
                if (error != "") msg.text = error; else if (code != "") game.JoinRoom(code); else Doors();
            }
            send = Ui.Bt(row, create ? "Crear cuenta" : "Entrar", "", Send, Ui.Red, 22);
        }

        public void Doors()
        {
            var p = Panel("friends", "Con amigos", out var c); var row = Ui.Row(c); Label msg = null;
            VisualElement Door(string title, string text, float left) { var d = Box(row, Ui.Light(.08f)); d.style.flexGrow = 1; d.style.flexBasis = 0; d.style.marginLeft = left; d.style.justifyContent = Justify.SpaceBetween; Ui.Pad(d, 14, 16); var t = Box(d); Ui.Big(t, title, 27); Ui.Margin(Wrapped(Ui.Text(t, text, 16, "Medium", Ui.Dim)), 0, 0, 12); return d; }
            Ui.Bt(Door("Crear sala", "Tú eliges la pista y das la salida.", 0), "Crear sala", "", () => game.JoinRoom(Room.NewCode()), Ui.Red, 20);
            var join = Ui.Row(Door("Tengo un código", "Son 5 letras o números.", 10)); var f = Field(join, "", 5); f.Q(TextField.textInputUssName).style.fontSize = 24; f.RegisterValueChangedCallback(e => { string up = e.newValue.ToUpperInvariant().Trim(); if (up != e.newValue) f.SetValueWithoutNotify(up); });
            Ui.Margin(Ui.Bt(join, "Entrar", "", () => { string code = f.value.Trim().ToUpperInvariant(); if (Room.IsCode(code)) game.JoinRoom(code); else msg.text = "Revisa el código: no usa I, O, 0 ni 1."; }, null, 20), 0, 0, 0, 6);
            msg = Wrapped(Ui.Margin(Ui.Text(c, "", 17, "Bold", Ui.Yel), 10)); var ft = Foot(p); var who = Ui.Text(ft, "Entraste como " + game.Account.Name, 17, "SemiBold", Ui.Dim); who.style.flexGrow = 1; Ui.Bt(ft, "Cerrar sesión", "", () => { game.Account.Close(); CloseSheet(); });
        }
        VisualElement Foot(VisualElement p) { var f = Ui.Row(p); Ui.Pad(f, 7, 20); f.style.flexShrink = 0; f.style.alignItems = Align.Center; f.style.justifyContent = Justify.FlexEnd; return f; }

        // ---------- sala
        public void RoomChanged() { if (!game.InRace) Refresh(); if (open == "lobby") Lobby(false); else if (open == "results" && game.Online) NetResults(); }
        public void Lobby() => Lobby(true);
        void Lobby(bool fresh)
        {
            var r = Room; if (r == null || game.InRace && game.Phase != "done") return; bool on = r.Status == "on", busy = r.Phase != "lobby" || game.Starting; var host = r.Mates.Find(m => m.Id == r.Host);
            string note = r.Status switch
            {
                "open" => "Conectando con la sala", "retry" => "Se perdió la conexión. Intentando otra vez", "lost" => "No hay conexión con el servidor de salas. Revisa tu internet y vuelve a entrar.", "full" => "La sala está llena. Caben 4 jugadores.", "other" => "Abriste esta sala en otro equipo con tu cuenta.",
                _ when !Catalog.Has(r.Track) => "Esta pista es nueva. Sal y vuelve a abrir la app para descargarla.",
                _ => game.Starting ? "Preparando la carrera" : busy ? "Hay una carrera en curso. Entras en la siguiente." : r.IsHost ? r.Mates.Count < 2 ? "Manda el código a tus amigos. Aparecen aquí al entrar." : "Cuando estén todos, empieza la carrera." : $"{host?.Name ?? "El anfitrión"} empieza la carrera.",
            };
            // Solo se arma otra vez si cambió algo de lo que se ve: rehacerla a medio toque perdería el botón.
            string now = string.Join("/", r.Code, note, r.Track, r.Id, r.Host, busy, on) + string.Join("/", r.Mates.Select(m => $"{m.Id},{m.Name},{m.Car},{m.Color},{m.Online}")); if (!fresh && now == drawn) return; drawn = now;
            // Los jugadores quedan fijos arriba y solo se desliza la lista de pistas, que siempre deja a la vista la elegida.
            float scroll = open == "lobby" ? sheet.Q<ScrollView>()?.scrollOffset.y ?? 0 : 0; bool moved = fresh || shown != r.Track; shown = r.Track; var p = Panel("lobby", "Sala " + r.Code, out var c); var sv = p.Q<ScrollView>(); sv.schedule.Execute(() => { sv.scrollOffset = new Vector2(0, scroll); var e = c.Q(r.Track); if (moved && e != null) sv.ScrollTo(e); }).ExecuteLater(20);
            var top = Box(null); Ui.Pad(top, 0, 20); top.style.flexShrink = 0; p.Insert(1, top); Ui.Margin(Wrapped(Ui.Text(top, note, 18, "SemiBold")), 0, 0, 7);
            if (on)
            {
                var seats = Ui.Row(top); seats.style.marginBottom = 8; seats.style.flexShrink = 0; float h = Mathf.Clamp(View.Height / ui.Scale * .27f, 98, 130);
                void Place(VisualElement e, int i) { e.style.flexGrow = 1; e.style.flexBasis = Length.Percent(20); e.style.width = 0; e.style.height = h; e.style.marginLeft = i > 0 ? 6 : 0; e.style.overflow = Overflow.Hidden; }
                int n = 0;
                foreach (var m in r.Mates)
                {
                    var car = Array.Find(Catalog.Cars, q => q.id == m.Car); var e = Box(seats, Ui.Light(m.Id == r.Id ? .18f : .08f)); Place(e, n++); ColorUtility.TryParseHtmlString(string.IsNullOrEmpty(m.Color) ? Catalog.Stock(m.Car) : m.Color, out var col); e.style.borderTopWidth = 4; e.style.borderTopColor = col; e.style.opacity = m.Online ? 1 : .5f; Ui.Pad(e, 4, 9);
                    if (car != null) { var im = Ui.Abs(Box(e), 6, null, 6, 3); im.style.height = Length.Percent(50); Ui.Image(im, Content.Image($"Garage/{car.id}-side")); }
                    Ui.Text(e, m.Name, 17, "Bold"); Ui.Text(e, m.Id == r.Id ? m.Id == r.Host ? "Tú, anfitrión" : "Tú" : !m.Online ? "Sin conexión" : m.Id == r.Host ? "Anfitrión" : car?.name ?? "Tiene un auto nuevo", 14, "Medium", Ui.Dim);
                }
                for (; n < 4;) { Button b = null; b = Ui.Btn(seats, Ui.Light(.08f), () => Invite(b.Q<Label>())); Place(b, n++); b.style.alignItems = Align.Center; b.style.justifyContent = Justify.Center; Ui.Ico(b, "send"); Ui.Margin(Ui.Text(b, "Invitar", 17, "Bold"), 4); }
                Tracks(c, Mathf.Clamp(View.Height / ui.Scale * .25f, 96, 160), () => r.Track, r.IsHost && !busy ? r.SetTrack : (Action<string>)null);
            }
            var ft = Foot(p); Ui.Bt(ft, "Salir", "exit", game.LeaveRoom); if (on && !game.Starting) Ui.Margin(Ui.Bt(ft, "Cambiar auto", "car", CloseSheet), 0, 0, 0, 7); if (!on || !r.IsHost) return;
            Button run = null; run = Ui.Btn(ft, Ui.None, () => { run.SetEnabled(false); r.Start(); }, "go"); Ui.Margin(Ui.Size(run, 190, 50), 0, 0, 0, 7); Ui.Fill(Ui.Skew(run, Ui.Red)); run.style.alignItems = Align.Center; run.style.justifyContent = Justify.Center; Ui.Big(run, "Empezar", 30); bool can = !busy && r.Mates.Count(m => m.Online) > 1; run.SetEnabled(can); run.style.opacity = can ? 1 : .45f;
        }
        void Invite(Label l)
        {
            string code = Room.Code, text = $"Corre conmigo en Sprint. Toca Con amigos y entra con el código {code}. Descarga: https://sprint.jasubip.com";
#if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                using var kind = new AndroidJavaClass("android.content.Intent"); using var i = new AndroidJavaObject("android.content.Intent", "android.intent.action.SEND"); i.Call<AndroidJavaObject>("setType", "text/plain").Dispose(); i.Call<AndroidJavaObject>("putExtra", "android.intent.extra.TEXT", text).Dispose();
                using var pick = kind.CallStatic<AndroidJavaObject>("createChooser", i, "Invitar"); using var up = new AndroidJavaClass("com.unity3d.player.UnityPlayer"); using var act = up.GetStatic<AndroidJavaObject>("currentActivity"); act.Call("startActivity", pick); return;
            }
            catch (AndroidJavaException e) { Debug.LogException(e); }
#endif
            GUIUtility.systemCopyBuffer = text; l.text = "Copiado"; l.schedule.Execute(() => l.text = "Invitar").ExecuteLater(1800);
        }

        public void NetResults()
        {
            open = "results"; next = null; sheet.Clear(); On(sheet, true); var r = game.Race; r.Sort(); var p = r.Player; var bg = Ui.Fill(Box(sheet, Ui.Dark(.62f))); bg.pickingMode = PickingMode.Position; bg.style.alignItems = Align.Center; bg.style.justifyContent = Justify.Center; float W = Mathf.Min(1000, View.Width / ui.Scale - 60); var q = Box(bg); q.style.width = W;
            Ui.Big(q, !p.Done ? "Se acabó el tiempo" : p.Place == 1 ? "¡Victoria!" : p.Place + ".º lugar", View.Height / ui.Scale < 460 ? 54 : 78, null, true); Ui.Margin(Ui.Text(q, (game.Final ? "Carrera terminada." : "Faltan autos por llegar.") + (double.IsInfinity(p.Best) ? "" : $" Tu mejor vuelta: {Catalog.Fmt(p.Best)}."), 19, "SemiBold", null, true), 0, 0, 8);
            var row = Ui.Row(q); Table(row, r, c => c.Gone ? "Abandonó" : game.Final ? "No terminó" : "En pista"); var acts = Ui.Margin(Ui.Size(Box(row), Mathf.Clamp(W * .3f, 220, 300), 0), 0, 0, 0, 22);
            var b = Ui.Btn(acts, Ui.None, () => { game.ToMenu(); if (Room != null) Lobby(); }, "go"); Ui.Margin(Ui.Size(b, 0, 70), 0, 0, 8); Ui.Fill(Ui.Skew(b, Ui.Red)); b.style.alignItems = Align.Center; b.style.justifyContent = Justify.Center; Ui.Big(b, "Volver a la sala", 26); Ui.Bt(acts, "Salir de la sala", "exit", game.LeaveRoom, Ui.Dark(.92f));
        }
    }
}
