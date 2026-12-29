using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.UIElements;

namespace Sprint
{
    // Pantalla táctil, control y teclado. El pulgar izquierdo gira; el derecho se desliza entre pedales sin levantarse.
    public sealed class Controls
    {
        public CarInput In; double man; bool holdUp; float glide; readonly Hud hud; readonly Config set;
        readonly Dictionary<int, string> own = new Dictionary<int, string>(); readonly HashSet<int> keep = new HashSet<int>(); readonly Dictionary<int, char> side = new Dictionary<int, char>(); readonly HashSet<string> on = new HashSet<string>(); readonly List<int> gone = new List<int>();
        int steerId = -1; float x0, a0, ang, steer; public bool Tapped; public static bool Force;
        // Que haya un control conectado no basta para quitar los botones: Android registra como control el lector de huellas de algunos celulares.
        public static bool HasTouch => Force || (Application.isMobilePlatform || Touchscreen.current != null) && !Game.PadUsed;
        public Controls(Hud h, Config c) { hud = h; set = c; }
        public void Reset() { own.Clear(); keep.Clear(); side.Clear(); on.Clear(); steerId = -1; steer = ang = 0; man = 0; holdUp = false; glide = 0; hud.Press(on); hud.Steer(0); }

        static AndroidJavaObject vib; public static bool Vibrate = true;
        public static void Buzz(int ms, int power = 90)
        {
            if (!Vibrate || !Application.isMobilePlatform) return;
#if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                if (vib == null) { using var up = new AndroidJavaClass("com.unity3d.player.UnityPlayer"); using var act = up.GetStatic<AndroidJavaObject>("currentActivity"); vib = act.Call<AndroidJavaObject>("getSystemService", "vibrator"); }
                using var fx = new AndroidJavaClass("android.os.VibrationEffect"); using var e = fx.CallStatic<AndroidJavaObject>("createOneShot", (long)ms, Mathf.Clamp(power, 1, 255)); vib.Call("vibrate", e);
            }
            catch (System.Exception) { Vibrate = false; }
            if (ms < 0) Handheld.Vibrate();   // Declara el permiso de vibración.
#endif
        }

        void Down(int id, Vector2 p)
        {
            Tapped = true; bool right = p.x > hud.Width / 2; char s = right != set.left ? 'p' : 's'; side[id] = s; if (s == 'p') { own[id] = null; Drag(id, p); return; }
            if (set.dir == "btns") { own[id] = null; Drag(id, p); }
            else if (steerId < 0) { if (set.dir == "slide") { steerId = id; x0 = p.x; hud.PlaceSlide(p); Drag(id, p); } else { var r = hud.WheelRect; if ((p - r.center).magnitude < r.width * .85f) { steerId = id; a0 = Angle(p); ang = 0; } } }
        }
        float Angle(Vector2 p) { var d = p - hud.WheelRect.center; return Mathf.Atan2(d.y, d.x); }
        static readonly string[] Pads = { "gas", "brk", "hb", "up", "dn" }, Arrows = { "sl", "sr" };
        void Drag(int id, Vector2 p)
        {
            if (id == steerId)
            {
                if (set.dir == "slide") { float r = new[] { 92f, 70, 52 }[set.sens], d = p.x - x0; if (Mathf.Abs(d) > r) { x0 += d - Mathf.Sign(d) * r; d = Mathf.Sign(d) * r; } steer = Mathf.Abs(d) < 3 ? 0 : -d / r; hud.Steer(d / r); }
                else { float a = Angle(p), d = Mathf.DeltaAngle(a0 * Mathf.Rad2Deg, a * Mathf.Rad2Deg) * Mathf.Deg2Rad, m = new[] { 1.9f, 1.45f, 1.05f }[set.sens]; a0 = a; ang = Mathf.Clamp(ang + d, -m, m); steer = Mathf.Abs(ang) < .03f ? 0 : -ang / m; hud.Steer(ang); }
                return;
            }
            if (!own.TryGetValue(id, out var o)) return; var k = hud.PadAt(side[id] == 'p' ? Pads : Arrows, p); if (k == o) return;
            if (k is "hb" or "up" or "dn" && o == "gas") keep.Add(id); else if (k != null) keep.Remove(id); if (k != null || o is not ("hb" or "up" or "dn")) own[id] = k;
        }
        void Up(int id) { own.Remove(id); keep.Remove(id); side.Remove(id); if (id == steerId) { steerId = -1; steer = 0; ang = 0; hud.Steer(0); } }

        void Touches()
        {
            var ts = Touchscreen.current; gone.Clear(); foreach (var k in side.Keys) gone.Add(k); float s = hud.Scale;
            void One(int id, Vector2 q) { var p = new Vector2(q.x / s, (View.Height - q.y) / s); gone.Remove(id); if (!side.ContainsKey(id)) { if (hud.OnButton(p)) return; Down(id, p); } else Drag(id, p); }
            if (ts != null) foreach (var t in ts.touches) if (t.press.isPressed) One(t.touchId.ReadValue(), t.position.ReadValue());
            if (Force && Mouse.current != null && Mouse.current.leftButton.isPressed) One(-9, Mouse.current.position.ReadValue());
            foreach (int k in gone) Up(k);
            var n = new HashSet<string>(); foreach (var v in own.Values) if (v != null) n.Add(v); if (keep.Count > 0) n.Add("gas"); if (!n.SetEquals(on)) { foreach (var v in n) if (!on.Contains(v)) { Buzz(8, 60); break; } on.Clear(); on.UnionWith(n); hud.Press(on); }
        }

        // Ayuda de curva: suma parte del giro que pide el trazado. Nunca frena ni manda más que el dedo.
        static double Help(CarBody p)
        {
            double v = p.Speed; if (v < 8 || p.Surface == 2 || p.Wrong > 0) return 0; var tr = p.Track; int i = p.Pr.I, j = (i + Num.Round((4 + v * .22) / tr.Step)) % tr.N; double k = (tr.P[i].K + tr.P[j].K) / 2, L = p.Spec.wheelbase, dm = System.Math.Min(.56, System.Math.Atan(L * p.Spec.mu * 9.81 * 1.12 / System.Math.Pow(System.Math.Max(v, 4), 2)) + .075);
            double e = Num.Wrap(System.Math.Atan2(tr.P[j].Ty, tr.P[j].Tx) - p.H); return Num.Clamp((System.Math.Atan(L * k * (1 + .0016 * v * v)) * .45 + Num.Clamp(e, -.3, .3) * .08) / dm, -.42, .42);
        }
        public void Read(float dt, CarBody p, bool go, bool lights)
        {
            var kb = Keyboard.current; bool K(params Key[] a) { if (kb != null) foreach (var q in a) if (kb[q].isPressed) return true; return false; }
            double s = (K(Key.LeftArrow, Key.A) ? 1 : 0) - (K(Key.RightArrow, Key.D) ? 1 : 0), t = K(Key.UpArrow, Key.W) ? 1 : 0, b = K(Key.DownArrow, Key.S) ? 1 : 0, cl = (K(Key.Space, Key.E) ? 1 : 0) - (K(Key.LeftShift, Key.RightShift, Key.Q) ? 1 : 0); bool h = K(Key.Space), an = false, T = HasTouch, arrows = false;
            if (T)
            {
                Touches(); int d = (on.Contains("sl") ? 1 : 0) - (on.Contains("sr") ? 1 : 0); if (d != 0) { s = d; arrows = true; } if (steer != 0) { s = Mathf.Sign(steer) * Mathf.Pow(Mathf.Abs(steer), 1.45f); an = true; }
                if (on.Contains("gas")) t = 1; if (on.Contains("brk")) b = 1; h |= on.Contains("hb"); if (set.throttle == "auto" && b == 0) t = go ? 1 : lights ? .5 : 0;
            }
            var g = Game.PadUsed ? Gamepad.current : null;
            if (g != null)
            {
                float a = g.leftStick.x.ReadUnprocessedValue(); if (Mathf.Abs(a) > .1f) { s = -Mathf.Sign(a) * Mathf.Pow((Mathf.Abs(a) - .1f) / .9f, 1.5f); an = true; } t = System.Math.Max(t, Mathf.Max(g.rightTrigger.ReadValue(), g.buttonSouth.ReadValue())); b = System.Math.Max(b, Mathf.Max(g.leftTrigger.ReadValue(), g.buttonWest.ReadValue())); h |= g.buttonEast.isPressed;
                float y1 = g.rightStick.y.ReadUnprocessedValue(), y2 = g.leftStick.y.ReadUnprocessedValue(), y = Mathf.Abs(y1) > Mathf.Abs(y2) ? y1 : y2; if (Mathf.Abs(y) > .18f) cl = Mathf.Sign(y) * (Mathf.Abs(y) - .18f) / .82f;
            }
            bool up = p.Air; if (T && (on.Contains("up") || on.Contains("dn"))) cl = (on.Contains("up") ? 1 : 0) - (on.Contains("dn") ? 1 : 0);
            // En vuelo la nave acelera sola y solo hay freno. Al aterrizar sigue un momento, mientras el dedo vuelve al pedal.
            glide = up ? 1.6f : t > 0 || b > 0 ? 0 : Mathf.Max(0, glide - dt); if (go && (up || glide > 0)) t = 1 - b;
            // Al aterrizar, Espacio deja de ser «subir»: no debe jalar el freno de mano hasta soltarlo.
            if (up) holdUp = true; else if (!h) holdUp = false; if (up || holdUp) h = false;
            double soft = arrows ? new[] { 2.2, 3.2, 4.6 }[set.sens] * (1.15 - .35 * Num.Clamp(p.Speed / 60, 0, 1)) : 4.2, rate = an ? 14 : s == 0 ? 6.5 : man != 0 && System.Math.Sign(s) != System.Math.Sign(man) ? 9 : soft; man += Num.Clamp(s - man, -dt * rate, dt * rate);
            In.Steer = T && set.help && go && !up ? Num.Clamp(man + Help(p) * (1 - System.Math.Abs(man) * .6), -1, 1) : man; In.Thr = t; In.Brk = b; In.Hb = h; In.Climb = cl;
        }
    }
}
