using System;
using System.Collections.Generic;

namespace Sprint.Core
{
    public struct TrackPoint { public double X, Y, Tx, Ty, K; }
    public struct Projection { public int I; public double S, D, Tx, Ty, K; }
    public struct Curve { public double S0, S1, Sign; }

    /// <summary>
    /// Trazado de rectas y arcos. Port de web/js/track.js.
    /// Plano (x, y) en metros; d positivo es la derecha del sentido de marcha.
    /// </summary>
    public sealed class Track
    {
        struct Seg { public double S, L, X, Y, H, K; }
        public sealed class RacingLine { public float[] D, X, Y, K; }

        static readonly double[,] Circuit = { { 150, 0, 40 }, { -190, 0, 40 }, { -215, 100, 38 }, { -125, 160, 40 }, { -65, 88, 38 }, { 45, 88, 38 }, { 100, 150, 38 }, { 190, 105, 38 } };
        static readonly double[,] Ridge = { { 170, 0, 54 }, { -155, 0, 65 }, { -285, 87, 40 }, { -90, 126, 29 }, { -263, 215, 36 }, { -165, 355, 75 }, { -28, 279, 43 }, { 86, 405, 59 }, { 290, 300, 54 }, { 128, 209, 32 }, { 320, 136, 46 }, { 252, 37, 70 } };
        public const double FinishX = -45, StartX = -1.45;

        public readonly CourseSpec Course;
        public readonly bool Mountain;
        public readonly double Half, Kerb, Wall, Length, Step, FinishS, StartS, Grip = 1;
        public readonly int N;
        public readonly TrackPoint[] P;
        public readonly List<Curve> Curves = new List<Curve>();
        public readonly Airways Air;
        public readonly RacingLine Line;
        readonly List<Seg> segs = new List<Seg>();

        public double Elevation(double x, double y) => Mountain ? .125 * (Num.Hypot(y, 32) - 32) : 0;
        public double Slope(double y) => Mountain ? .125 * y / Num.Hypot(y, 32) : 0;

        public Track(CourseSpec course)
        {
            Course = course; Mountain = course.id == "sierra";
            Half = Mountain ? 5 : 8; Kerb = Mountain ? 5.6 : 9.2; Wall = Mountain ? 6.4 : 12;
            double[,] v = Mountain ? Ridge : Circuit;
            // Con o sin vuelo, el trazo puede venir en los datos de la pista.
            if (course.points != null && course.points.Length > 2)
            {
                v = new double[course.points.Length, 3];
                for (int i = 0; i < course.points.Length; i++) { v[i, 0] = course.points[i].x; v[i, 1] = course.points[i].y; v[i, 2] = course.points[i].r; }
            }
            double s = Build(v, 1);
            if (Mountain)
            {
                double factor = 1977 / s;
                // Incluye la pendiente en la distancia recorrida sobre el pavimento.
                for (int pass = 0; pass < 3; pass++)
                {
                    double length = 0;
                    Length = s;
                    for (int i = 0; i < 4096; i++)
                    {
                        var p = At((i + .5) * s / 4096);
                        length += Num.Hypot(1, Slope(p.Y * factor) * p.Ty) * s / 4096;
                    }
                    factor = 1977.0048966452464 / length;
                }
                s = Build(v, factor);
            }
            Length = s; N = 32 * Num.Round(s / 32); Step = s / N;
            P = new TrackPoint[N]; for (int i = 0; i < N; i++) P[i] = At(i * Step);
            FinishS = segs[0].X - FinishX;          // la recta principal avanza hacia -X
            StartS = segs[0].X - StartX;
            if (course.grip > 0) Grip = course.grip;
            if (course.flight)
            {
                var legs = new List<Airway>();
                foreach (var l in course.legs)
                    legs.Add(new Airway(this, Curves[l.fromCurve].S1 + l.fromDist, l.toCurve >= 0 ? Curves[l.toCurve].S0 - l.toDist : segs[0].X - l.toDist, l, course));
                Air = new Airways(legs);
            }
            Line = FindLine();
        }

        double Build(double[,] src, double scale)
        {
            segs.Clear(); Curves.Clear();
            int n = src.GetLength(0); var V = new double[n, 3];
            for (int i = 0; i < n; i++) for (int j = 0; j < 3; j++) V[i, j] = src[i, j] * scale;
            var h = new double[n]; var tg = new double[n]; var turn = new double[n];
            for (int i = 0; i < n; i++) { int j = (i + 1) % n; h[i] = Math.Atan2(V[j, 1] - V[i, 1], V[j, 0] - V[i, 0]); }
            for (int i = 0; i < n; i++) { turn[i] = Num.Wrap(h[i] - h[Num.Mod(i - 1, n)]); tg[i] = V[i, 2] * Math.Tan(Math.Abs(turn[i]) / 2); }
            double s = 0;
            for (int i = 0; i < n; i++)
            {
                int j = (i + 1) % n; double dx = Math.Cos(h[i]), dy = Math.Sin(h[i]);
                double len = Num.Hypot(V[j, 0] - V[i, 0], V[j, 1] - V[i, 1]) - tg[i] - tg[j];
                segs.Add(new Seg { S = s, L = len, X = V[i, 0] + dx * tg[i], Y = V[i, 1] + dy * tg[i], H = h[i] }); s += len;
                double sg = Num.Sign(turn[j]), arc = V[j, 2] * Math.Abs(turn[j]);
                segs.Add(new Seg { S = s, L = arc, X = V[j, 0] - dx * tg[j], Y = V[j, 1] - dy * tg[j], H = h[i], K = sg / V[j, 2] });
                Curves.Add(new Curve { S0 = s, S1 = s + arc, Sign = sg }); s += arc;
            }
            return s;
        }

        public TrackPoint At(double s)
        {
            s = Num.Mod(s, Length); var g = segs[0];
            for (int i = 0; i < segs.Count; i++) { g = segs[i]; if (s <= g.S + g.L) break; }
            double u = s - g.S;
            if (g.K == 0) return new TrackPoint { X = g.X + u * Math.Cos(g.H), Y = g.Y + u * Math.Sin(g.H), Tx = Math.Cos(g.H), Ty = Math.Sin(g.H) };
            double a = g.H + g.K * u;
            return new TrackPoint { X = g.X + (Math.Sin(a) - Math.Sin(g.H)) / g.K, Y = g.Y - (Math.Cos(a) - Math.Cos(g.H)) / g.K, Tx = Math.Cos(a), Ty = Math.Sin(a), K = g.K };
        }

        public (double x, double y) Point(double s, double d) { var p = At(s); return (p.X + p.Ty * d, p.Y - p.Tx * d); }

        /// <summary>Proyecta un punto sobre el eje. hint: última estación conocida.</summary>
        public Projection Project(double x, double y, int hint = -1)
        {
            int bi = 0; double bd = 1e9;
            int from = hint < 0 ? 0 : hint - 14, to = hint < 0 ? N - 1 : hint + 14;
            for (int k = from; k <= to; k++)
            {
                int i = Num.Mod(k, N); double ax = P[i].X - x, ay = P[i].Y - y, q = ax * ax + ay * ay;
                if (q < bd) { bd = q; bi = i; }
            }
            var p = P[bi]; double ex = x - p.X, ey = y - p.Y;
            return new Projection { I = bi, S = Num.Mod(bi * Step + ex * p.Tx + ey * p.Ty, Length), D = ex * p.Ty - ey * p.Tx, Tx = p.Tx, Ty = p.Ty, K = p.K };
        }

        /// <summary>Trazada ideal: minimiza la curvatura dentro del asfalto, de grueso a fino.</summary>
        RacingLine FindLine()
        {
            double lim = Half - 1.3; int m = 62; var d = new double[m];
            for (; ; )
            {
                var p = new TrackPoint[m]; for (int i = 0; i < m; i++) p[i] = At(i * Length / m);
                double X(int i) => p[i].X + p[i].Ty * d[i];
                double Y(int i) => p[i].Y - p[i].Tx * d[i];
                for (int it = 0; it < 900; it++) for (int i = 0; i < m; i++)
                {
                    int a = Num.Mod(i - 2, m), b = Num.Mod(i - 1, m), c = (i + 1) % m, e = (i + 2) % m;
                    double nx = p[i].Ty, ny = -p[i].Tx;
                    double gx = X(a) - 4 * X(b) + 6 * X(i) - 4 * X(c) + X(e), gy = Y(a) - 4 * Y(b) + 6 * Y(i) - 4 * Y(c) + Y(e);
                    d[i] = Math.Max(-lim, Math.Min(lim, d[i] - 1.25 * (gx * nx + gy * ny) / 6));
                }
                if (m >= Math.Max(496, Length / 7)) break;
                var D = new double[m * 2]; for (int i = 0; i < m; i++) { D[2 * i] = d[i]; D[2 * i + 1] = (d[i] + d[(i + 1) % m]) / 2; }
                d = D; m *= 2;
            }
            int n = N; var o = new RacingLine { D = new float[n], X = new float[n], Y = new float[n], K = new float[n] };
            for (int i = 0; i < n; i++)
            {
                double f = (double)i * m / n; int fl = (int)Math.Floor(f), a = fl % m, b = (a + 1) % m; double t = f - fl;
                o.D[i] = (float)(d[a] * (1 - t) + d[b] * t); o.X[i] = (float)(P[i].X + P[i].Ty * o.D[i]); o.Y[i] = (float)(P[i].Y - P[i].Tx * o.D[i]);
            }
            const int w = 5;
            for (int i = 0; i < n; i++)
            {
                int a = Num.Mod(i - w, n), c = (i + w) % n;
                double ax = (double)o.X[i] - o.X[a], ay = (double)o.Y[i] - o.Y[a], bx = (double)o.X[c] - o.X[i], by = (double)o.Y[c] - o.Y[i], cx = ax + bx, cy = ay + by;
                o.K[i] = (float)(2 * (ax * by - ay * bx) / (Num.Hypot(ax, ay) * Num.Hypot(bx, by) * Num.Hypot(cx, cy)));
            }
            return o;
        }
    }
}
