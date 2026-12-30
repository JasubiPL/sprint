using System;

namespace Sprint.Core
{
    // Los datos salen de la web con tools/unity/export-data.mjs. No se editan aquí.
    [Serializable] public class CarSpec
    {
        public string id, name, kind, color, engine, note;
        public string color2, ship;             // segundo color de fábrica y familia de sonido en vuelo
        public double tone;
        public double mass, power, redline, idle, mu, aero, drag, trac, pull, wheelbase, front, len, wid, span, awd, t100, t200, kmh, hp;
        public double[] gears;
        public bool ev, wing;
        public double Top => kmh / 3.6;
    }
    [Serializable] public class CarList { public CarSpec[] items; }

    [Serializable] public struct Pair { public double x, y; }
    [Serializable] public struct Corner { public double x, y, r; }
    [Serializable] public class LegSpec
    {
        public int fromCurve, toCurve;          // toCurve -1: aterriza en la recta de salida
        public double fromDist, toDist;
        public Pair[] height, gates;
    }
    [Serializable] public class CourseSpec
    {
        public string id, name, theme, text;
        public int laps;
        public bool flight;
        public double grip, floor, top;
        public Corner[] points;
        public LegSpec[] legs;
    }
    [Serializable] public class CourseList { public CourseSpec[] items; }

    public sealed class Level
    {
        public readonly string Id, Name; public readonly double Skill, Band;
        Level(string id, string name, double skill, double band) { Id = id; Name = name; Skill = skill; Band = band; }
        public static readonly Level[] All = { new Level("facil", "Fácil", .86, .05), new Level("normal", "Normal", .935, .03), new Level("dificil", "Difícil", .995, .01) };
        public static Level Of(string id) => Array.Find(All, l => l.Id == id) ?? All[1];
    }
}
