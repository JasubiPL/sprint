using System;

namespace Sprint.Core
{
    public struct CarInput { public double Thr, Brk, Steer, Climb; public bool Hb, Hold; }
    public struct Assists { public bool Abs, Tc, Esp, Steer, Turn; }

    /// <summary>
    /// Física de auto: modelo de dos ejes con llantas no lineales, transferencia de peso, carga aerodinámica,
    /// motor con marchas y ayudas. Port de web/js/physics.js; las pruebas comparan los dos.
    /// </summary>
    public sealed class CarBody
    {
        public const double Radius = .343;
        // Ayuda de giro: agarre extra, freno que cede al doblar y derrape.
        const double TurnGrip = .16, TurnBrake = .42, TurnYaw = 2.3, TurnAngle = .8, TurnFollow = 1.55;
        // Costo de tocar el muro: parte de la velocidad por cada m/s del golpe, con tope, y frenado del roce en m/s² que dura CrashHold s tras cada toque.
        const double CrashHit = .002, CrashMax = .2, CrashRub = 12, CrashHold = .06;

        public readonly CarSpec Spec; public readonly Track Track;
        public readonly double A, B, Iz, Final;
        public Assists Assist = new Assists { Abs = true, Tc = true, Esp = true, Steer = true };
        public double GripScale = 1, PowerScale = 1;

        // Estado
        public double X, Y, H, Vx, Vy, R, Delta, Ax, Ay, Rpm, ShiftT, Thr, Brk, PitchA, Roll, Vp, Vr, Wheel, SlipF, SlipR, Spin, Lock, Impact, Scrape, HitX, HitY, WingPos, Draft, Boost, Limiter, Drift, Rub;
        public int Gear = 1, Surface; public bool Rev;
        // Vuelo
        public bool Air, Out; public double Form, Z, Vz, Gam, Bank, BoostT; public int Gate, Gates;
        public Projection Pr;
        public Action<int> OnShift; public Action<bool> OnForm; public Action<int, bool, Airway> OnGate;

        // Datos de carrera
        public string Id, Color; public bool IsPlayer, Done; public int Slot, Lap, Place, Variant;
        public double Progress, Start0, Lane, PrevS, LapStart, FinishTime, Best = double.PositiveInfinity, Wrong;
        public readonly System.Collections.Generic.List<double> LapTimes = new System.Collections.Generic.List<double>();
        public Driver Driver;
        // Con amigos: lugar en la sala, nombre, y su dato si lo maneja otro equipo. Gone: se desconectó.
        public int Seat = -1; public string Nick; public Ghost Remote; public bool Gone;

        // Paso anterior, para dibujar entre dos pasos de física
        public double Px, Py, Ph, Pw, Pz, Pg, Pb; public bool HasPrev;

        public CarBody(CarSpec spec, Track track)
        {
            Spec = spec; Track = track; B = spec.wheelbase * spec.front; A = spec.wheelbase - B; Iz = spec.mass * A * B * 1.12;
            // La relación final deja la velocidad tope cerca del corte en la última marcha.
            Final = spec.redline * Math.PI / 30 * Radius / (spec.Top * spec.gears[spec.gears.Length - 1]);
            Reset(0, 0);
        }

        public void Plain() { Air = Out = false; Form = Z = Vz = Gam = Bank = BoostT = 0; Gate = Gates = 0; }
        public void Reset(double s, double d)
        {
            var p = Track.At(s); (X, Y) = Track.Point(s, d);
            H = Math.Atan2(p.Ty, p.Tx); Vx = Vy = R = Delta = Ax = Ay = ShiftT = Thr = Brk = PitchA = Roll = Vp = Vr = Wheel = SlipF = SlipR = Spin = Lock = Impact = Scrape = HitX = HitY = WingPos = Draft = Boost = Limiter = Drift = Rub = 0;
            Gear = 1; Rpm = Spec.idle; Rev = false; Plain(); Pr = Track.Project(X, Y); Surface = 0; HasPrev = false;
        }
        public double Speed => Num.Hypot(Vx, Vy);

        double TorqueAt(double rpm)
        {
            double q = Num.Clamp(rpm / Spec.redline, 0, 1.02), t = Spec.pull;
            if (Spec.ev) return Math.Min(t, .9 / Math.Max(q, .01));  // eléctrico: par constante y luego potencia constante
            return q < .35 ? Num.Lerp(t * .72, t + .06, q / .35) : q < .72 ? Num.Lerp(t + .06, 1, (q - .35) / .37) : Num.Lerp(1, .87, (q - .72) / .3);
        }

        public void Step(double dt, in CarInput inp)
        {
            var airs = Track.Air;
            if (airs != null)
            {
                var a0 = airs.At(Pr.S);
                Form = Num.Clamp(Form + (Air ? dt : -dt) / Flight.Morph, 0, 1);
                if (Air) { if (a0.Has(Pr.S)) { Flight.Fly(this, dt, inp); return; } Flight.Touchdown(this); }
                else if (a0.U(Pr.S) < 60 && Vx > 0) { Flight.Takeoff(this); Flight.Fly(this, dt, inp); return; }
                if (Z > 0 || Vz != 0) { Vz -= 16 * dt; Z += Vz * dt; if (Z <= 0) { Vp += Vz * .10; Z = Vz = 0; } }
                // En reversa el auto no puede salirse por donde aterrizan las naves.
                var l0 = airs.At(Pr.S); double m0 = l0.Len - 58 - l0.U(Pr.S);
                if (m0 > 0 && Z <= 0 && !Air) { X += Pr.Tx * m0; Y += Pr.Ty * m0; Vx = Math.Max(0, Vx); }
            }
            var S = Spec; double m = S.mass, vx = Vx, vy = Vy, r = R;
            double v = Num.Hypot(vx, vy); var pr = Pr = Track.Project(X, Y, Pr.I); double ad = Math.Abs(pr.D);
            Surface = Track.Mountain ? (ad > 5 ? 2 : 0) : ad > 9.2 ? 2 : ad > 8 ? 1 : 0;
            double bend = Assist.Turn && !Rev ? Math.Min(1, Math.Abs(inp.Steer)) : 0;
            double grip = S.mu * GripScale * Track.Grip * (Surface == 2 ? .9 : Surface == 1 ? .96 : 1) * (1 + TurnGrip * bend) * (Z > .25 ? .4 : 1);
            // Entradas
            Thr += Num.Clamp(inp.Thr - Thr, -dt * 12, dt * 7); Brk += Num.Clamp(inp.Brk - Brk, -dt * 14, dt * 9);
            double thr = Thr, brk = Brk;
            if (!inp.Hold) { if (vx < 1.2 && inp.Brk > .3 && inp.Thr < .1) Rev = true; if (inp.Thr > .1 || inp.Brk < .05 && vx > -.3) Rev = false; }
            if (Rev) { thr = brk; brk = Vx > .3 ? 1 : 0; } else if (vx < -.5 && thr > .1) brk = 1;
            // Dirección: tope según velocidad para no pasar mucho del límite de la llanta
            double latMax = grip * Num.G * 1.12, vv = Math.Max(v, 4), dmax = Math.Min(.56, Math.Atan(S.wheelbase * latMax / (vv * vv)) + (Assist.Steer ? .075 : .12));
            double beta = v > 6 ? Math.Atan2(vy, Math.Abs(vx)) : 0;
            double target = inp.Steer * dmax; if (Assist.Steer && vx > 6 && Math.Abs(beta) > .05) target += Num.Clamp(beta * .75, -.4, .4);
            Delta += Num.Clamp(Num.Clamp(target, -.6, .6) - Delta, -dt * 3.6, dt * 3.6);
            double dl = Delta;
            // Cargas
            double q = v * v, down = S.aero * q * .5 * (1 + .25 * WingPos), L = S.wheelbase; const double hc = .42;
            double Ff = m * Num.G * B / L - m * Ax * hc / L + down * .44, Fr = m * Num.G * A / L + m * Ax * hc / L + down * .56; Ff = Math.Max(Ff, m); Fr = Math.Max(Fr, m);
            // Motor y caja
            double Ratio() => (Rev ? S.gears[0] : S.gears[Gear - 1]) * Final;
            double wheelRpm = Math.Abs(vx) / Radius * Ratio() * 30 / Math.PI;
            ShiftT = Math.Max(0, ShiftT - dt); int shifted = 0;
            if (!Rev)
            {
                if (ShiftT <= 0)
                {
                    double up = S.redline * (.80 + .17 * thr);
                    if (wheelRpm > up && Gear < S.gears.Length && v > 3) shifted = 1;
                    else if (Gear > 1) { double lower = wheelRpm * S.gears[Gear - 2] / S.gears[Gear - 1]; if (lower < S.redline * (brk > .1 ? .86 : .60 + .18 * thr)) shifted = -1; }
                }
                if (shifted != 0) { Gear += shifted; ShiftT = shifted > 0 ? .09 : .13; OnShift?.Invoke(shifted); wheelRpm = Math.Abs(vx) / Radius * Ratio() * 30 / Math.PI; }
            }
            double launch = S.idle + (S.redline * .62 - S.idle) * thr, slipRpm = Spin * 1400;
            double rpmT = Math.Max(Math.Max(wheelRpm + slipRpm, v < 14 && Gear < 2 ? launch * (1 - v / 16) : 0), S.idle);
            if (S.ev) rpmT = inp.Hold ? 0 : wheelRpm + slipRpm;
            else if (inp.Hold) rpmT = S.idle + (S.redline * .72 - S.idle) * thr;
            Limiter = Math.Max(0, Limiter - dt); if (rpmT > S.redline) { rpmT = S.redline; Limiter = .05; }
            Rpm += (rpmT - Rpm) * Math.Min(1, dt * (ShiftT > 0 ? 22 : 16));
            Boost += ((thr > .5 ? 1 : 0) * Num.Clamp(Rpm / S.redline * 1.4, 0, 1) - Boost) * Math.Min(1, dt * (thr > .5 ? 4 : 9));
            double Tmax = S.power * 1000 * PowerScale / (S.redline * .9 * Math.PI / 30);
            double Fd = ShiftT > 0 || (Limiter != 0 && thr > .5 && wheelRpm > S.redline) ? 0 : thr * Tmax * TorqueAt(Rpm) * Ratio() / Radius * .9;
            if (Rev) Fd = vx < -9 ? 0 : -Fd * .55;
            // Tracción total: una parte del empuje va adelante.
            bool awd = S.awd != 0;
            double FdF = awd ? Num.Clamp(Fd * S.awd, -grip * Ff * .8 * S.trac, grip * Ff * .8 * S.trac) : 0; if (awd) Fd *= 1 - S.awd;
            double eb = thr < .05 && v > 4 && !Rev ? m * .55 * (Rpm / S.redline) : 0;
            // Frenos
            double capF = grip * Ff, capR = grip * Fr, capD = capR * S.trac, Bk = brk * m * Num.G * 1.55, sg = Num.Sign(vx);
            double FxF = -sg * Bk * .62, FxR = -sg * (Bk * .38 + eb) + Fd; Lock = 0; Spin = 0;
            if (Assist.Abs) { double k = .93 - TurnBrake * bend; FxF = Num.Clamp(FxF, -capF * k, capF * k); } else if (Math.Abs(FxF) > capF) { Lock = 1; FxF = Num.Sign(FxF) * capF * .82; }
            if (FdF != 0) FxF = Num.Clamp(FxF + FdF, -capF * .93, capF * .93 * S.trac);
            double rearLat = 1;
            // Derrape: arranca con el freno de mano y se sostiene un momento con el gas y el giro.
            bool hold = inp.Hb && bend > .2 && v > 6;
            Drift = bend != 0 || Drift != 0 ? Num.Clamp(Drift + (hold ? dt * 6 : -dt * (bend > .2 && inp.Thr > .3 && Math.Abs(beta) > .12 ? .7 : 2.6)), 0, 1) : 0;
            if (inp.Hb && v > 2) { FxR = -sg * capR * .55; rearLat = .42; Spin = 0; Lock = .8; }
            else if (Fd != 0 && Math.Abs(FxR) > capD * (Assist.Tc ? .86 : 1))
            {
                if (Assist.Tc) { double ex = Math.Abs(FxR) / capD; FxR = Num.Sign(FxR) * capD * .86; if (v < 12) Spin = Num.Clamp((ex - 1) * .35, 0, .35); }
                else { Spin = Num.Clamp((Math.Abs(FxR) / capD - 1) * 2, 0, 1.4); FxR = Num.Sign(FxR) * capD * .84; rearLat = Num.Lerp(.8, .45, Math.Min(1, Spin)); }
            }
            else FxR = Num.Clamp(FxR, -capR * (.9 - TurnBrake * bend), Fd > 0 ? capD : capR * .95);
            // Llantas: fuerza lateral con pico y caída, dentro de la elipse de agarre
            double den = Math.Max(Math.Abs(vx), 3), af = Math.Atan2(vy + A * r, den) - dl * (sg != 0 ? sg : 1), ar = Math.Atan2(vy - B * r, den);
            const double C = 1.45, Bf = 13.5, Br = 15;
            double El(double cap, double fx) { double z = fx / cap; return Math.Sqrt(Math.Max(.12, 1 - z * z)); }
            double FyF = -capF * El(FxF > 0 ? capF * S.trac : capF, FxF) * Math.Sin(C * Math.Atan(Bf * af)), FyR = -capR * 1.035 * El(FxR > 0 ? capD : capR, FxR) * rearLat * Math.Sin(C * Math.Atan(Br * ar));
            SlipF = Math.Abs(af); SlipR = Math.Abs(ar);
            double cd = Math.Cos(dl), sd = Math.Sin(dl), dragF = S.drag * (1 - .35 * Draft) * (1 + WingPos * .5) * v * vx + (v > .2 ? sg * m * Num.G * .012 : 0);
            double Fx = FxF * cd - FyF * sd + FxR - dragF, Fy = FyF * cd + FxF * sd + FyR;
            double Mz = A * (FyF * cd + FxF * sd) - B * FyR;
            if (Assist.Esp && v > 7 && !inp.Hb)
            {
                double rr = vx * dl / (L + .0028 * q), lim = grip * Num.G / Math.Max(v, 1), rf = Num.Clamp(rr, -lim, lim), sl = Num.Clamp((SlipR - .05) / .12, 0, 1);
                Mz += -(r - rf) * Iz * (1.2 + 7 * sl);
            }
            else Mz -= r * Iz * .7;
            if (Drift != 0 && v > 4)
            {
                double st = Num.Sign(inp.Steer), want = st * TurnYaw * bend * Num.Clamp(1 - (-beta * st) / TurnAngle, -.5, 1);
                Mz = Num.Lerp(Mz, (want - r) * Iz * 7, Drift * .85);
            }
            double gravity = 9.81 * Track.Slope(Y);
            double ax = Fx / m - gravity * Math.Sin(H), ay = Fy / m - gravity * Math.Cos(H);
            vx += (ax + vy * r) * dt; vy += (ay - vx * r) * dt; r += Mz / Iz * dt;
            // El rumbo sigue al cofre mientras derrapa: el auto dobla en vez de seguirse de largo.
            if (Drift != 0 && vx > 4)
            {
                double b = Math.Atan2(vy, vx), d = -Num.Sign(b) * Math.Min(Math.Abs(b), Drift * TurnFollow * Math.Abs(b) * dt), cc = Math.Cos(d), ss = Math.Sin(d);
                (vx, vy) = (vx * cc - vy * ss, vx * ss + vy * cc);
            }
            if (brk > .2 && !Rev && Math.Abs(vx) < .4 && sg * vx < .4) vx = 0;
            double lo = Num.Clamp((4.5 - Math.Abs(vx)) / 3, 0, 1);
            if (lo > 0) { double rk = vx * Math.Tan(dl) / L; r = Num.Lerp(r, rk, lo * Math.Min(1, dt * 20)); vy = Num.Lerp(vy, rk * B, lo * Math.Min(1, dt * 20)); }
            if (inp.Hold) { vx = vy = r = 0; ax = ay = 0; }
            Vx = vx; Vy = vy; R = r; Ax += (ax - Ax) * Math.Min(1, dt * 14); Ay += (ay - Ay) * Math.Min(1, dt * 14);
            H += r * dt; double c = Math.Cos(H), s = Math.Sin(H); X += (vx * c - vy * s) * dt; Y += (vx * s + vy * c) * dt;
            Wheel += (Lock != 0 && inp.Hb ? 0 : vx / Radius + Spin * 30) * dt;
            // Suspensión visual
            const double sk = 95, cdm = 11; Vp += ((Ax * -.0042 - PitchA) * sk - Vp * cdm) * dt; PitchA += Vp * dt; Vr += ((Ay * .0052 - Roll) * sk - Vr * cdm) * dt; Roll += Vr * dt;
            WingPos += ((S.wing ? (brk > .35 && v > 18 ? 2 : v > 27 ? 1 : 0) : 0) - WingPos) * Math.Min(1, dt * 9);
            Walls(dt);
        }

        void CornerAt(int i, out double ox, out double oy)
        {
            double c = Math.Cos(H), s = Math.Sin(H), l = Spec.len / 2 - .12, w = Spec.wid / 2 - .04, a = i < 2 ? l : -l, b = (i & 1) == 0 ? w : -w;
            ox = a * c - b * s; oy = a * s + b * c;
        }
        void Walls(double dt)
        {
            Scrape = Math.Max(0, Scrape - dt * 6);
            // El roce frena menos al ir despacio, para poder despegarse del muro.
            if (Rub > 0) { Rub -= dt; double v = Speed; if (v > 8) Slow(1 - CrashRub * Math.Min(1, (v - 8) / 12) * dt / v); }
            if (Math.Abs(Pr.D) < Track.Wall - 2.9) return;
            double worst = 0;
            // Las cuatro esquinas se calculan antes de mover el auto, como en la web.
            Span<double> cs = stackalloc double[8];
            for (int i = 0; i < 4; i++) { CornerAt(i, out double a, out double b); cs[i * 2] = a; cs[i * 2 + 1] = b; }
            for (int i = 0; i < 4; i++)
            {
                double ox = cs[i * 2], oy = cs[i * 2 + 1]; var p = Track.Project(X + ox, Y + oy, Pr.I); double pen = Math.Abs(p.D) - (Track.Wall - .03); if (pen <= 0) continue;
                double sd = Num.Sign(p.D), nx = -p.Ty * sd, ny = p.Tx * sd; X += nx * pen; Y += ny * pen;
                worst = Math.Max(worst, Push(ox, oy, nx, ny, .18, .10, null, 0, 0)); Rub = CrashHold;
            }
            if (worst > 0) Slow(1 - Math.Min(CrashMax, worst * CrashHit));
        }
        void Slow(double k) { Vx *= k; Vy *= k; }

        public (double, double) WorldVel() { double c = Math.Cos(H), s = Math.Sin(H); return (Vx * c - Vy * s, Vx * s + Vy * c); }
        void SetWorldVel(double x, double y) { double c = Math.Cos(H), s = Math.Sin(H); Vx = x * c + y * s; Vy = -x * s + y * c; }

        /// <summary>Impulso de contacto en el punto (ox, oy) con normal n. Sin otro auto, choca contra algo fijo. Regresa la velocidad del golpe.</summary>
        double Push(double ox, double oy, double nx, double ny, double rest, double fr, CarBody o, double ox2, double oy2)
        {
            var (ux, uy) = WorldVel(); double wx = 0, wy = 0; if (o != null) (wx, wy) = o.WorldVel();
            double px = ux - R * oy - (o != null ? wx - o.R * oy2 : 0), py = uy + R * ox - (o != null ? wy + o.R * ox2 : 0), vn = px * nx + py * ny; if (vn >= 0) return 0;
            double im = 1 / Spec.mass, ii = .55 / Iz, om = o != null ? 1 / o.Spec.mass : 0, oi = o != null ? .55 / o.Iz : 0, rn = ox * ny - oy * nx, rn2 = ox2 * ny - oy2 * nx;
            double j = -(1 + rest) * vn / (im + ii * rn * rn + om + oi * rn2 * rn2), tx = -ny, ty = nx, vt = px * tx + py * ty, jt = Num.Clamp(-vt / (im + om), -fr * j, fr * j);
            double ix = nx * j + tx * jt, iy = ny * j + ty * jt;
            SetWorldVel(ux + ix * im, uy + iy * im); R += (ox * iy - oy * ix) * ii;
            if (o != null) { o.SetWorldVel(wx - ix * om, wy - iy * om); o.R -= (ox2 * iy - oy2 * ix) * oi; o.Impact = Math.Max(o.Impact, -vn); }
            Impact = Math.Max(Impact, -vn); Scrape = Math.Min(1, Math.Abs(vt) / 25 + .2); HitX = X + ox; HitY = Y + oy; return -vn;
        }

        /// <summary>Choque entre dos autos: rectángulos orientados con el eje de menor penetración.</summary>
        public static bool Collide(CarBody a, CarBody b)
        {
            double dx = b.X - a.X, dy = b.Y - a.Y; if (dx * dx + dy * dy > 26) return false;
            double ca = Math.Cos(a.H), sa = Math.Sin(a.H), cb = Math.Cos(b.H), sb = Math.Sin(b.H), best = 1e9, bx = 0, by = 0;
            double Ext(CarBody c, double co, double si, double x, double y) => (c.Spec.len / 2 - .06) * Math.Abs(x * co + y * si) + (c.Spec.wid / 2 - .03) * Math.Abs(-x * si + y * co);
            for (int i = 0; i < 4; i++)
            {
                double x = i == 0 ? ca : i == 1 ? -sa : i == 2 ? cb : -sb, y = i == 0 ? sa : i == 1 ? ca : i == 2 ? sb : cb;
                double d = dx * x + dy * y, p = Ext(a, ca, sa, x, y) + Ext(b, cb, sb, x, y) - Math.Abs(d); if (p <= 0) return false;
                if (p < best) { best = p; double k = d > 0 ? 1 : -1; bx = x * k; by = y * k; }
            }
            double inv = a.Spec.mass / (a.Spec.mass + b.Spec.mass); a.X -= bx * best * (1 - inv); a.Y -= by * best * (1 - inv); b.X += bx * best * inv; b.Y += by * best * inv;
            // Punto de contacto: promedio de esquinas que están dentro del otro
            double cx = 0, cy = 0; int n = 0;
            for (int side = 0; side < 2; side++)
            {
                var p = side == 0 ? a : b; var q = side == 0 ? b : a; double co = Math.Cos(q.H), si = Math.Sin(q.H);
                for (int i = 0; i < 4; i++)
                {
                    p.CornerAt(i, out double ox, out double oy); double u = p.X + ox - q.X, w = p.Y + oy - q.Y;
                    if (Math.Abs(u * co + w * si) < q.Spec.len / 2 + .05 && Math.Abs(-u * si + w * co) < q.Spec.wid / 2 + .05) { cx += p.X + ox; cy += p.Y + oy; n++; }
                }
            }
            if (n > 0) { cx /= n; cy /= n; } else { cx = (a.X + b.X) / 2; cy = (a.Y + b.Y) / 2; }
            a.Push(cx - a.X, cy - a.Y, -bx, -by, .12, .12, b, cx - b.X, cy - b.Y); return true;
        }
    }
}
