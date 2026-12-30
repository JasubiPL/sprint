using System;
using System.Collections.Generic;
using System.Linq;

namespace Sprint.Core
{
    /// <summary>Piloto automático sobre la trazada. Port de web/js/race.js.</summary>
    public sealed class Driver
    {
        readonly CarBody car; readonly Track track; readonly double skill; readonly float[] v;
        double off, offT, stuck; readonly double wob; CarInput inp;

        public Driver(CarBody car, Track track, double skill, Rng rng)
        {
            this.car = car; this.track = track; this.skill = skill; wob = rng.Next() * 9;
            var S = car.Spec; var t = track; int n = t.N; v = new float[n]; double mu = S.mu * .93 * skill * t.Grip, st = t.Step;
            for (int i = 0; i < n; i++)
            {
                double k = Math.Max(Math.Abs((double)t.Line.K[i]), 1e-4), d = k - mu * S.aero * .5 / S.mass;
                v[i] = (float)Math.Min(S.Top, Math.Sqrt(mu * Num.G / Math.Max(d, 1e-5)));
                if (t.Air != null && t.Air.Has(i * st)) v[i] = (float)Math.Min(Flight.Top * 1.2, Math.Sqrt(Flight.Lat * .8 * skill / k));
            }
            for (int q = 0; q < 2; q++) for (int i = n - 1; i >= 0; i--)
            {
                int j = (i + 1) % n; double vj = v[j], lat = vj * vj * Math.Abs((double)t.Line.K[j]), g = mu * Num.G;
                double a = t.Air != null && t.Air.Has(j * st) ? 13 : Math.Sqrt(Math.Max(9, g * g - lat * lat)) * .86;
                v[i] = (float)Math.Min(v[i], Math.Sqrt(vj * vj + 2 * a * st));
            }
        }

        public CarInput Update(double dt, List<CarBody> cars, double time, double scale = 1)
        {
            var c = car; var t = track; int n = t.N, i = c.Pr.I; double sp = c.Speed;
            // Rebase y espacio
            double want = 0, slow = 1;
            foreach (var o in cars)
            {
                if (o == c) continue;
                double ds = Num.Mod(o.Pr.S - c.Pr.S + t.Length / 2, t.Length) - t.Length / 2, dd = o.Pr.D - c.Pr.D;
                if (ds > 1 && ds < 9 + sp * .55 && o.Speed < sp + 2)
                {
                    double lane = o.Pr.D, goal = lane + (lane > 0 ? -1 : 1) * 3.1;
                    if (Math.Abs(dd) < 2.6 && v[(i + Num.Round(sp * .9 / t.Step)) % n] > sp * .86)
                    {
                        want = goal - t.Line.D[i]; double cl = Math.Max(0, sp - o.Speed);
                        if (ds < 6.4 + cl * cl / 12 + cl * .25 && Math.Abs(dd) < 2.3) slow = Math.Min(slow, Num.Clamp((o.Speed - 1 + Math.Max(0, ds - 6.4)) / Math.Max(sp, 1), .3, 1));
                    }
                }
                else if (Math.Abs(ds) < 5.2 && Math.Abs(dd) < 3.1) want += -Num.Sign(dd != 0 ? dd : 1) * 1.6;
            }
            offT = Num.Clamp(want, -9, 9); off += Num.Clamp(offT - off, -dt * 3.4, dt * 3.4);
            if (c.Air) return Fly(sp, slow * scale);
            double look = 5 + sp * .36; int j = (i + Num.Round(look / t.Step)) % n; var p = t.P[j];
            double wb = Math.Sin(time * .7 + wob) * .25 * (1.05 - skill) * 6, go = Num.Clamp((c.Progress - c.Start0 - 110) / 130, 0, 1);
            double d = Num.Clamp((t.Line.D[j] + off) * go + (c.Lane + off) * (1 - go) + wb * go, t.Mountain ? -4 : -7, t.Mountain ? 4 : 7);
            double gx = p.X + p.Ty * d - c.X, gy = p.Y - p.Tx * d - c.Y, ang = Num.Wrap(Math.Atan2(gy, gx) - c.H), L = c.Spec.wheelbase, vq = Math.Max(sp, 4);
            double dl = Math.Atan(2 * L * Math.Sin(ang) / Num.Hypot(gx, gy) * (1 + .0016 * sp * sp)), dm = Math.Min(.56, Math.Atan(L * c.Spec.mu * Num.G * 1.12 / (vq * vq)) + .075);
            inp.Steer = Num.Clamp(dl / dm, -1, 1);
            double a = v[(i + Num.Round(sp * .10 / t.Step)) % n] * scale * slow, offPen = 1 - Math.Min(.16, Math.Abs(off) * .022), e = a * offPen - sp;
            inp.Thr = Num.Clamp(e * .55 + .25, 0, 1); inp.Brk = e < -1 ? Num.Clamp(-e * .34, 0, 1) : 0; if (inp.Brk != 0) inp.Thr = 0;
            stuck = sp < 1.5 ? stuck + dt : 0; if (stuck > 2.5) { c.Reset(c.Pr.S, Num.Clamp(t.Line.D[i], -6, 6)); c.Vx = 8; stuck = 0; }
            return inp;
        }

        // En el aire apunta a la siguiente posta y regula la altura.
        CarInput Fly(double sp, double scale)
        {
            var c = car; var t = track; var A = t.Air.At(c.Pr.S); double look = 20 + sp * .6, s = c.Pr.S + look, u = A.U(c.Pr.S) + look;
            var (x, y) = t.Point(s, A.Offset(u) + Num.Clamp(off, -8, 8)); double gx = x - c.X, gy = y - c.Y;
            double ang = Num.Wrap(Math.Atan2(gy, gx) - c.H), e = v[(c.Pr.I + Num.Round(sp * .3 / t.Step)) % t.N] * scale - sp;
            stuck = 0; inp.Steer = Num.Clamp(2 * sp * Math.Sin(ang) / Num.Hypot(gx, gy) / Flight.YawMax(sp) * 1.15, -1, 1);
            inp.Climb = Num.Clamp((A.Guide(u) - c.Z) / look / Flight.Pitch, -1, 1); if (inp.Climb == 0) inp.Climb = 1e-6;
            inp.Thr = Num.Clamp(e * .5 + .3, 0, 1); inp.Brk = e < -2 ? Num.Clamp(-e * .2, 0, 1) : 0; return inp;
        }
    }

    /// <summary>Jugador en la parrilla de una carrera con amigos.</summary>
    public sealed class Racer { public int Seat; public string Name, Car, Color; public bool Me; }

    /// <summary>Carrera: parrilla, IA, vueltas, posiciones y rebufo. No depende de gráficos.</summary>
    public sealed class Race
    {
        public readonly Track Track; public readonly int Laps; public readonly Level Level;
        public readonly List<CarBody> Cars = new List<CarBody>(); public readonly List<CarBody> Order;
        public CarBody Player; public double Time; public bool Started; public readonly bool Online; int finished;
        public Action<CarBody, double, int> OnLap; public Action<CarBody> OnFinish;

        public Race(Track track, CarSpec[] specs, string player, int rivals, string level, int laps, bool assists, string color, Rng rng)
        {
            Track = track; Laps = laps; Level = Level.Of(level);
            // Rivales al azar, sin repetir mientras alcancen; en la parrilla conservan el orden del catálogo.
            var ids = specs.Where(s => s.id != player).Select(s => (r: rng.Next(), s.id)).OrderBy(q => q.r).Select(q => q.id).ToList();
            int Index(string id) => Array.FindIndex(specs, s => s.id == id);
            var order = Enumerable.Range(0, rivals).Select(i => ids[i % ids.Count]).OrderBy(Index).ToList();
            int pos = (int)Math.Floor(rivals * .75);          // el jugador sale atrás
            order.Insert(pos, player);
            for (int k = 0; k < order.Count; k++)
            {
                string id = order[k]; bool me = k == pos;
                var b = new CarBody(specs[Index(id)], track) { Id = id, IsPlayer = me, Slot = k, Place = k + 1, Color = me ? color : null, Variant = order.Take(k).Count(q => q == id) };
                var (s, d) = GridSlot(k); b.Reset(s, d); b.PrevS = s; b.Progress = b.Start0 = s - track.FinishS; b.Lane = d;
                if (me) { Player = b; b.Assist = new Assists { Abs = assists, Tc = assists, Esp = assists, Steer = true, Turn = assists }; }
                b.Driver = new Driver(b, track, me ? .95 : Level.Skill * (1 - .012 * ((k * 7) % 5) * .6), rng); Cars.Add(b);
            }
            Order = new List<CarBody>(Cars);
        }

        /// <summary>Con amigos: los jugadores en su orden de salida, sin rivales de la máquina ni choques entre ellos.</summary>
        public Race(Track track, CarSpec[] specs, IList<Racer> grid, int laps, bool assists, Rng rng)
        {
            Track = track; Laps = laps; Level = Level.Of("normal"); Online = true;
            for (int k = 0; k < grid.Count; k++)
            {
                var g = grid[k]; var b = new CarBody(Array.Find(specs, s => s.id == g.Car) ?? specs[0], track) { IsPlayer = g.Me, Seat = g.Seat, Nick = g.Name, Slot = k, Place = k + 1, Color = g.Color };
                b.Id = b.Spec.id; b.Variant = Cars.Count(c => c.Id == b.Id); var (s0, d) = GridSlot(k); b.Reset(s0, d); b.PrevS = s0; b.Progress = b.Start0 = s0 - track.FinishS; b.Lane = d;
                if (g.Me) { Player = b; b.Assist = new Assists { Abs = assists, Tc = assists, Esp = assists, Steer = true, Turn = assists }; b.Driver = new Driver(b, track, .95, rng); } else b.Remote = new Ghost();
                Cars.Add(b);
            }
            Order = new List<CarBody>(Cars);
        }

        public (double s, double d) GridSlot(int k) => (Track.StartS - 1 - k * 7.5 - 2.4, k % 2 != 0 ? 3 : -3);
        public void Start() { Started = true; Time = 0; foreach (var c in Cars) c.LapStart = 0; }

        public void Step(double dt, in CarInput input, bool auto = false)
        {
            bool hold = !Started; if (!hold) Time += dt;
            double L = Track.Length; var pl = Player;
            foreach (var c in Cars)
            {
                if (c.Remote != null) continue;          // lo mueve su propio equipo
                CarInput inp;
                if (c.IsPlayer && !auto && !c.Done) { inp = input; inp.Hold = hold; }
                else
                {
                    double gap = pl.Progress - c.Progress, sc = c.IsPlayer ? 1 : 1 + Num.Clamp(gap / 160, -1, 1) * Level.Band;
                    c.PowerScale = c.IsPlayer ? 1 : Num.Clamp(Level.Skill + .04 + Num.Clamp(gap / 200, -.5, 1) * Level.Band * 2, .8, 1.05);
                    inp = c.Driver.Update(dt, Cars, Time, c.Done ? .72 : sc); inp.Hold = hold; if (hold) inp.Thr = .25 + .25 * Math.Max(0, Math.Sin(Time * 3 + c.Slot));
                }
                c.Draft = 0;
                foreach (var o in Cars)
                {
                    if (o == c || o.Gone) continue;
                    double dx = o.X - c.X, dy = o.Y - c.Y, f = dx * Math.Cos(c.H) + dy * Math.Sin(c.H), l = Math.Abs(-dx * Math.Sin(c.H) + dy * Math.Cos(c.H));
                    if (f > 3 && f < 28 && l < 1.6) c.Draft = Math.Max(c.Draft, 1 - f / 30);
                }
                c.Step(dt, inp);
            }
            for (int i = 0; i < Cars.Count; i++) for (int j = i + 1; j < Cars.Count; j++)
            {
                var a = Cars[i]; var b = Cars[j]; if (a.Remote != null || b.Remote != null) continue;
                if (a.Air && b.Air) Flight.Bump(a, b); else if (!a.Air && !b.Air && Math.Abs(a.Z - b.Z) < 1.2) CarBody.Collide(a, b);
            }
            if (hold) return;
            foreach (var c in Cars)
            {
                if (c.Remote != null) continue;
                double ds = c.Pr.S - c.PrevS; if (ds < -L / 2) ds += L; if (ds > L / 2) ds -= L; c.PrevS = c.Pr.S; c.Progress += ds;
                int lap = (int)Math.Floor(c.Progress / L);
                if (lap > c.Lap && !c.Done)
                {
                    c.Lap = lap; double t = Time - c.LapStart; c.LapStart = Time; c.LapTimes.Add(t); if (t < c.Best) c.Best = t; OnLap?.Invoke(c, t, lap);
                    if (lap >= Laps) { c.Done = true; c.FinishTime = Time; c.Place = ++finished; OnFinish?.Invoke(c); }
                }
                var (wx, wy) = c.WorldVel(); c.Wrong = wx * c.Pr.Tx + wy * c.Pr.Ty < -4 ? c.Wrong + dt : 0;
            }
            Sort();
        }
        public void Sort()
        {
            // Inserción: conserva el orden entre iguales y casi nunca mueve nada.
            for (int i = 1; i < Order.Count; i++) { var c = Order[i]; int j = i - 1; while (j >= 0 && Compare(Order[j], c) > 0) { Order[j + 1] = Order[j]; j--; } Order[j + 1] = c; }
            for (int i = 0; i < Order.Count; i++) Order[i].Place = i + 1;
        }
        static double Compare(CarBody a, CarBody b)
        {
            if (a.Done && b.Done) return a.FinishTime != b.FinishTime ? a.FinishTime - b.FinishTime : a.Place - b.Place;
            return a.Done ? -1 : b.Done ? 1 : a.Gone != b.Gone ? (a.Gone ? 1 : -1) : b.Progress - a.Progress;
        }

        public void ResetPlayer()
        {
            var c = Player; int i = c.Pr.I; double p = c.Progress;
            if (c.Air) { int gates = c.Gates; Flight.PlaceInAir(c, c.Pr.S); c.Gates = gates; c.PrevS = c.Pr.S; c.HasPrev = false; return; }
            c.Reset(c.Pr.S, Num.Clamp(Track.Line.D[i], -6, 6)); c.Progress = p; c.PrevS = c.Pr.S;
        }
    }
}
