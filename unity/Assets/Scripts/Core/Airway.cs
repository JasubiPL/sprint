using System;
using System.Collections.Generic;

namespace Sprint.Core
{
    /// <summary>Posta de un vuelo: u es la distancia desde el despegue.</summary>
    public struct Gate { public double U, S, D, Z, R; }

    /// <summary>Un tramo aéreo: dónde empieza y termina, alturas, postas y límites. Port de web/js/airway.js.</summary>
    public sealed class Airway
    {
        public const double Ramp = 72, Rise = 7, GateR = 12.5;
        public readonly double L, S0, S1, Len, Base, Top, Road0;
        public readonly int I0, Iw, I1;
        public readonly Gate[] Gates;
        public int Index;
        readonly Pair[] height, lane;

        static double Between(Pair[] keys, double f)
        {
            if (f <= keys[0].x) return keys[0].y;
            for (int i = 1; i < keys.Length; i++)
                if (f <= keys[i].x) { var a = keys[i - 1]; var b = keys[i]; return a.y + (b.y - a.y) * Num.Ease((f - a.x) / (b.x - a.x)); }
            return keys[keys.Length - 1].y;
        }

        public Airway(Track track, double takeoff, double touchdown, LegSpec leg, CourseSpec course)
        {
            height = leg.height; Base = course.floor; Top = course.top;
            L = track.Length; S0 = takeoff; S1 = touchdown; Len = Num.Mod(touchdown - takeoff, L);
            int Eight(double s) => 8 * Num.Round(s / track.Step / 8);
            I0 = Eight(touchdown - 64);            // donde empieza el asfalto
            Iw = Eight(takeoff - 4);               // hasta aquí hay muros y valla
            I1 = Eight(takeoff + Ramp);            // borde de la rampa
            Road0 = I0 * track.Step;
            Gates = new Gate[leg.gates.Length];
            for (int i = 0; i < Gates.Length; i++)
            {
                double f = leg.gates[i].x;
                Gates[i] = new Gate { U = f * Len, S = Num.Mod(takeoff + f * Len, L), D = leg.gates[i].y, Z = Guide(f * Len), R = GateR };
            }
            lane = new Pair[leg.gates.Length + 2];
            leg.gates.CopyTo(lane, 1); lane[lane.Length - 1] = new Pair { x = 1 };
        }

        public double U(double s) => Num.Mod(s - S0, L);
        public bool Has(double s) => U(s) < Len;
        public double RiseAt(double s) { double u = U(s); return u <= Ramp + 2 ? Rise * (u / Ramp) * (u / Ramp) : 0; }
        public double Tilt(double u) => u <= Ramp ? Math.Atan(2 * Rise * u / (Ramp * Ramp)) : 0;
        public double Guide(double u)
        {
            double h = Between(height, u / Len);
            if (u >= Ramp * 2) return h;
            double q = Math.Min(1, u / Ramp); return Math.Max(h, Rise * q * q + 1.5);
        }
        public double Offset(double u) => Between(lane, u / Len);
        /// <summary>Techo general y embudo de aterrizaje: obliga a llegar bajo al portal.</summary>
        public double Ceiling(double u) => Math.Min(Top, 2.4 + Math.Max(0, Len - u) * .17);
        public double Floor(double u)
        {
            if (u <= Ramp) return Rise * (u / Ramp) * (u / Ramp);
            double left = Len - u, low = Math.Max(Guide(u) - 16, Base + 4);
            return left < 260 ? low + (Math.Max(low, .8) - low) * Num.Clamp((260 - left) / 110, 0, 1) : low;
        }
    }

    /// <summary>Todos los vuelos de una vuelta, en orden.</summary>
    public sealed class Airways
    {
        public readonly Airway[] Legs;
        public Airways(List<Airway> legs) { Legs = legs.ToArray(); for (int i = 0; i < Legs.Length; i++) Legs[i].Index = i; }
        /// <summary>Vuelo en curso; en el asfalto, el último que terminó.</summary>
        public Airway At(double s)
        {
            var a = Legs[0];
            for (int i = 1; i < Legs.Length; i++) if (Legs[i].U(s) < a.U(s)) a = Legs[i];
            return a;
        }
        public bool Has(double s) { foreach (var l in Legs) if (l.Has(s)) return true; return false; }
        public double Rise(double s) => At(s).RiseAt(s);
    }
}
