using System;

namespace Sprint.Core
{
    /// <summary>Vuelo de juego: la nave sigue a la nariz, vira al inclinarse y no entra en pérdida. Port de web/js/flight.js.</summary>
    public static class Flight
    {
        public const double Top = 90, Min = 42, Thrust = 27, Brake = 22, Lat = 72, Yaw = 1.3, Bank = 1.15, Pitch = .46, Half = 34, Wall = 48, Boost = 16;
        // Fuera de Half la nave cae hacia Slow: Drag es la fuerza por cada m/s de más, hasta Hard m/s², completa a Edge metros de la orilla.
        public const double Slow = 50, Drag = 3, Hard = 34, Edge = 4;
        public const double Morph = .88;             // duración de la transformación
        public static double YawMax(double v) => Math.Min(Yaw, Lat / Math.Max(v, 1));

        public static void Takeoff(CarBody c)
        {
            c.Air = true; c.Bank = c.Gam = 0; c.BoostT = .9; c.Gate = c.Gates = 0; c.Rev = false; c.Drift = c.Spin = c.Lock = c.SlipF = c.SlipR = 0; c.Surface = 0;
            c.Vx = Math.Max(c.Speed, Min); c.Vy = 0; c.OnForm?.Invoke(true);
        }
        public static void Touchdown(CarBody c)
        {
            double v = c.Vx, g = c.Gam;
            c.Air = c.Out = false; c.BoostT = c.Vy = c.R = c.Delta = 0; c.Gear = c.Spec.gears.Length; c.Vx = v * Math.Cos(g); c.Vz = Math.Min(0, v * Math.Sin(g)); c.Gam = c.Bank = 0;
            c.OnForm?.Invoke(false);
        }
        /// <summary>Pone a la nave sobre la línea ideal, para «volver a la pista».</summary>
        public static void PlaceInAir(CarBody c, double s)
        {
            var A = c.Track.Air.At(s); double u = A.U(s); var p = c.Track.At(s); (c.X, c.Y) = c.Track.Point(s, A.Offset(u));
            c.Plain(); c.H = Math.Atan2(p.Ty, p.Tx); c.Air = true; c.Form = 1; c.Z = A.Guide(u); c.Vx = 60; c.Vy = 0;
            int k = 0; foreach (var g in A.Gates) if (g.U < u) k++; c.Gate = k;
            c.Pr = c.Track.Project(c.X, c.Y);
        }

        public static void Fly(CarBody c, double dt, in CarInput inp)
        {
            var t = c.Track; var pr = c.Pr; var A = t.Air.At(pr.S); double u = A.U(pr.S); bool turn = c.Assist.Turn; double v = c.Vx;
            c.Thr += Num.Clamp(inp.Thr - c.Thr, -dt * 8, dt * 6); c.Brk += Num.Clamp(inp.Brk - c.Brk, -dt * 10, dt * 8); c.BoostT = Math.Max(0, c.BoostT - dt);
            // Empuje: con gas a fondo se estabiliza en la velocidad tope; una posta la sube un momento.
            double thr = c.BoostT > 0 ? Math.Max(c.Thr, .85) : c.Thr, top = Top * (.9 + .1 * c.PowerScale) + (c.BoostT > 0 ? Boost : 0);
            double a = thr * Thrust * (1 - (v / top) * (v / top)) * (1 + .1 * c.Draft) - (1 - thr) * (2 + .0011 * v * v) - c.Brk * Brake - 5.4 * Math.Sin(c.Gam);
            if (v < Min) a = Math.Max(a, (Min - v) * 2);
            v += a * dt;
            // Viraje. Con Ayudas, la nave acompaña la curva de la pista.
            double wm = YawMax(v), e = Num.Wrap(Math.Atan2(pr.Ty, pr.Tx) - c.H), st = Num.Clamp(inp.Steer, -1, 1);
            if (turn)
            {
                double k = t.At(pr.S + v * .25).K, back = Math.Abs(pr.D) > Half * .6 ? Num.Sign(pr.D) * .25 : 0;
                st = Num.Clamp(st + Num.Clamp((v * k + e * .9 + back) / wm, -1, 1) * .5 * (1 - .6 * Math.Abs(st)), -1, 1);
            }
            c.Bank += (st * Bank - c.Bank) * Math.Min(1, dt * 5.5);
            double w = c.R = wm * Math.Sin(c.Bank) / Math.Sin(Bank); c.H += w * dt;
            double off = Num.Wrap(c.H - Math.Atan2(pr.Ty, pr.Tx)); if (Math.Abs(off) > 1.2) c.H -= Num.Sign(off) * (Math.Abs(off) - 1.2);
            // Altura: sube y baja con la nariz; techo y piso la nivelan antes de tocarlos.
            double lo = A.Floor(u), hi = A.Ceiling(u), look = 30 + v * .7, near = v * .55;
            double p = inp.Climb != 0 ? inp.Climb * Pitch : turn ? Num.Clamp((A.Guide(u + look) - c.Z) / look, -.22, .22) : 0;
            p = Math.Max(Math.Min(p, (hi - c.Z) / near), (lo - c.Z) / near);
            c.Gam += (Num.Clamp(p, -.5, .5) - c.Gam) * Math.Min(1, dt * 4.2); if (u < Airway.Ramp) c.Gam = Math.Max(c.Gam, A.Tilt(u));
            c.Z = Num.Clamp(c.Z + v * Math.Sin(c.Gam) * dt, lo, Math.Max(lo, hi + 1.5));
            double g = v * Math.Cos(c.Gam); c.X += g * Math.Cos(c.H) * dt; c.Y += g * Math.Sin(c.H) * dt;
            // Orilla de la pista aérea: empuja hacia adentro y frena.
            double over = Math.Abs(pr.D) - Half; c.Out = over > 0;
            if (over > 0) { double m = Num.Sign(pr.D) * (over * 1.8 * dt + Math.Max(0, Math.Abs(pr.D) - Wall)); c.X -= pr.Ty * m; c.Y += pr.Tx * m; v -= Math.Min(Hard, Math.Max(0, v - Slow) * Drag) * Math.Min(1, over / Edge) * dt; }
            c.Vx = v; c.Vy = 0; c.Ax += (a - c.Ax) * Math.Min(1, dt * 8); c.Ay = 0; c.Delta = 0; c.PitchA *= 1 - Math.Min(1, dt * 8); c.Roll *= 1 - Math.Min(1, dt * 8); c.Wheel += v / CarBody.Radius * dt * .2;
            c.Scrape = 0; c.SlipF = c.SlipR = c.Spin = c.Lock = c.Limiter = 0; c.Gear = c.Spec.gears.Length;
            c.Rpm += (c.Spec.redline * (.5 + .32 * thr + (c.BoostT > 0 ? .13 : 0)) - c.Rpm) * Math.Min(1, dt * 4); c.Boost += (thr - c.Boost) * Math.Min(1, dt * 3);
            c.Pr = t.Project(c.X, c.Y, pr.I);
            double now = A.U(c.Pr.S);
            if (c.Gate < A.Gates.Length)
            {
                var gate = A.Gates[c.Gate];
                if (now >= gate.U && now < A.Len)
                {
                    bool hit = Num.Hypot(c.Pr.D - gate.D, c.Z + .9 - gate.Z) < gate.R;
                    if (hit) { c.Gates++; c.BoostT = 1.5; }
                    c.OnGate?.Invoke(c.Gate, hit, A); c.Gate++;
                }
            }
        }

        /// <summary>Toque entre dos naves: se separan sin girar.</summary>
        public static void Bump(CarBody a, CarBody b)
        {
            double dx = b.X - a.X, dy = b.Y - a.Y, c = Math.Cos(a.H), s = Math.Sin(a.H), wide = (a.Spec.span + b.Spec.span) / 2;
            if (Math.Abs(a.Z - b.Z) > 1.5) return;
            double q = Num.Hypot((dx * c + dy * s) / 5, (dy * c - dx * s) / wide); if (q == 0) q = .01; if (q > 1) return;
            double dist = Num.Hypot(dx, dy); if (dist == 0) dist = 1;
            double m = Math.Min((1 / q - 1) / 2, .05 / dist); a.X -= dx * m; a.Y -= dy * m; b.X += dx * m; b.Y += dy * m;
        }
    }
}
