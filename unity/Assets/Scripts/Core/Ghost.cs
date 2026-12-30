using System;

namespace Sprint.Core
{
    /// <summary>
    /// Auto de otro jugador. Su dato llega con retraso, así que se calcula dónde va AHORA con su velocidad y giro;
    /// al llegar el siguiente, la diferencia se corrige poco a poco. Port de Ghost, en web/js/net.js.
    /// </summary>
    public sealed class Ghost
    {
        // t, x, y, h, vx, vy, r, ax, delta, cabeceo, balanceo, rpm, gas, freno, marcha, señales, avance y vuelta.
        // En pistas con vuelo se agregan altura, velocidad vertical, cabeceo y alabeo.
        public const int Fields = 18, Air = 4;
        double[] s; bool fresh, shown; double last, sx, sy, sh, sz, ex, ey, eh, ez;

        static double R(double x, double k) => Math.Floor(x * k + .5) / k;
        /// <summary>Estado de un auto en una lista corta. t: ms desde la luz verde.</summary>
        public static double[] Pack(CarBody c, double t)
        {
            var a = new double[c.Track.Air != null ? Fields + Air : Fields];
            a[0] = R(t, 1); a[1] = R(c.X, 1e3); a[2] = R(c.Y, 1e3); a[3] = R(c.H, 1e4); a[4] = R(c.Vx, 1e3); a[5] = R(c.Vy, 1e3); a[6] = R(c.R, 1e4); a[7] = R(c.Ax, 100); a[8] = R(c.Delta, 1e3); a[9] = R(c.PitchA, 1e4); a[10] = R(c.Roll, 1e4);
            a[11] = R(c.Rpm, 1); a[12] = R(c.Thr, 100); a[13] = R(c.Brk, 100); a[14] = c.Gear; a[15] = (c.Rev ? 1 : 0) | (c.Lock != 0 ? 2 : 0) | (c.SlipR > .12 ? 4 : 0) | (c.Air ? 8 : 0) | (c.BoostT > 0 ? 16 : 0); a[16] = R(c.Progress, 100); a[17] = c.Lap;
            if (a.Length > Fields) { a[18] = R(c.Z, 1e3); a[19] = R(c.Vz, 100); a[20] = R(c.Gam, 1e4); a[21] = R(c.Bank, 1e3); }
            return a;
        }
        public static bool Valid(double[] a)
        {
            if (a == null || a.Length != Fields && a.Length != Fields + Air) return false;
            foreach (double v in a) if (double.IsNaN(v) || Math.Abs(v) > 1e8) return false;
            return true;
        }

        public bool Seen => s != null;
        public void Push(double[] a, double now) { if (!Valid(a) || a[0] > now + 1500 || s != null && a[0] <= s[0]) return; s = a; fresh = true; }

        (double x, double y, double h, double vx, double go, double z) Predict(double now)
        {
            double age = Num.Clamp((now - s[0]) / 1000, 0, .5); int n = Math.Max(1, (int)Math.Ceiling(age / .02)); double d = age / n;
            double x = s[1], y = s[2], h = s[3], vx = s[4], vy = s[5], go = 0; bool air = s.Length > Fields, fly = ((int)s[15] & 8) != 0;
            double z = air ? s[18] : 0, vz = air ? s[19] : 0, gam = air ? s[20] : 0, up = fly ? Math.Sin(gam) : 0, flat = fly ? Math.Cos(gam) : 1;
            for (int i = 0; i < n; i++)
            {
                double a = vx; if (i * d < .2) vx += s[7] * d; if (a * vx < 0) vx = 0;
                double m = h + s[6] * d / 2, g = vx * flat; x += (g * Math.Cos(m) - vy * Math.Sin(m)) * d; y += (g * Math.Sin(m) + vy * Math.Cos(m)) * d; h += s[6] * d; go += g * d;
                if (fly) z += vx * up * d; else if (z > 0) { vz -= 16 * d; z = Math.Max(0, z + vz * d); }
            }
            return (x, y, h, vx, go, z);
        }

        public void Apply(CarBody c, double now, double dt)
        {
            if (s == null) return;
            if (fresh)
            {
                fresh = false;
                if (shown) { var q = Predict(last); ex = sx - q.x; ey = sy - q.y; eh = Num.Wrap(sh - q.h); ez = sz - q.z; if (Math.Sqrt(ex * ex + ey * ey + ez * ez) > 9) ex = ey = eh = ez = 0; }
            }
            double k = Math.Exp(-dt * 9); ex *= k; ey *= k; eh *= k; ez *= k;
            var p = Predict(now); last = now; shown = true;
            c.X = sx = p.x + ex; c.Y = sy = p.y + ey; c.H = sh = p.h + eh; sz = p.z + ez;
            bool lost = now - s[0] > 900; int f = (int)s[15];         // sin señal: se queda quieto
            c.Vx = lost ? 0 : p.vx; c.Vy = lost ? 0 : s[5]; c.R = lost ? 0 : s[6]; c.Ax = s[7]; c.Delta = s[8]; c.PitchA = s[9]; c.Roll = s[10]; c.Rpm = lost ? c.Spec.idle : s[11]; c.Thr = lost ? 0 : s[12]; c.Brk = s[13]; c.Gear = (int)Num.Clamp(s[14], 1, c.Spec.gears.Length);
            c.Rev = (f & 1) != 0; c.Lock = (f & 2) != 0 && !lost ? .8 : 0; c.SlipR = (f & 4) != 0 && !lost ? .24 : 0; c.SlipF = c.Spin = c.Impact = c.Scrape = 0;
            c.Wheel += (c.Lock != 0 ? 0 : c.Vx / CarBody.Radius) * dt; c.Progress = s[16] + p.go; c.Lap = (int)Num.Clamp(s[17], 0, 99);
            c.Pr = c.Track.Project(c.X, c.Y, c.Pr.I); if (Math.Abs(c.Pr.D) > ((f & 8) != 0 ? 60 : 25)) c.Pr = c.Track.Project(c.X, c.Y);
            c.WingPos += ((c.Spec.wing ? (c.Brk > .35 && c.Vx > 18 ? 2 : c.Vx > 27 ? 1 : 0) : 0) - c.WingPos) * Math.Min(1, dt * 9);
            c.HasPrev = false;                                          // ya viene en su lugar: no se dibuja entre dos pasos
            if (c.Track.Air == null) return;
            // Forma, altura y postura en el aire. La transformación avanza aquí, con la duración de siempre.
            bool air = s.Length > Fields; k = Math.Min(1, dt * 14); c.Air = (f & 8) != 0; c.Form = Num.Clamp(c.Form + (c.Air ? dt : -dt) / Flight.Morph, 0, 1);
            c.Z = c.Air ? sz : Math.Max(0, sz); c.Gam += ((c.Air && air ? s[20] : 0) - c.Gam) * k; c.Bank += ((c.Air && air ? s[21] : 0) - c.Bank) * k; c.BoostT = (f & 16) != 0 ? 1 : 0;
        }
    }
}
