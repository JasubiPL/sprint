using System;
using System.Collections.Generic;
using Sprint.Core;
using UnityEngine;

namespace Sprint
{
    [Serializable] public class Config
    {
        public string car = "c750", color = "", level = "normal", track = "circuito", dir = "btns", throttle = "pedal", q = "alta"; public int rivals = 4, sens = 1, size = 1, tips; public bool assist = true, sound = true, music = true, help = true, left, vibrate = true;
        public List<string> keys = new List<string>(); public List<float> times = new List<float>();
        public float Best(string k) { int i = keys.IndexOf(k); return i < 0 ? float.PositiveInfinity : times[i]; }
        public void SetBest(string k, float t) { int i = keys.IndexOf(k); if (i < 0) { keys.Add(k); times.Add(t); } else times[i] = t; }
        public static Config Load() { try { return JsonUtility.FromJson<Config>(PlayerPrefs.GetString("sprint.cfg", "{}")) ?? new Config(); } catch { return new Config(); } }
        public void Save() { PlayerPrefs.SetString("sprint.cfg", JsonUtility.ToJson(this)); PlayerPrefs.Save(); }
    }
    // Una pintura de Data/paints.json. Wrap es una imagen de Wraps/ que se proyecta sobre la carrocería; rough 0 deja el acabado normal.
    [Serializable] public class PaintSpec { public string name, color, wrap; public float metal, rough, coat; public string[] cars; public bool Wrapped => !string.IsNullOrEmpty(wrap); }
    [Serializable] public class PaintList { public PaintSpec[] items; }
    // Data/season.json: pantalla de carga, colores y música de la temporada.
    [Serializable] public class LoadingSpec { public string image = "Ui/jasubip", title = "", background = "#000000"; public bool cover; public float seconds = 2.2f; }
    [Serializable] public class PaletteSpec { public string accent, action, ink, paper; }
    [Serializable] public class Theme { public string content = "0.0.0", name = "", music = "music"; public LoadingSpec loading = new LoadingSpec(); public PaletteSpec colors = new PaletteSpec(); }
    public static class Catalog
    {
        public sealed class TrackInfo { public string Id, Name, Text; public Vector2[] Map; }
        public static CarSpec[] Cars; public static CourseSpec[] Courses; public static PaintSpec[] Paints = new PaintSpec[0]; public static Theme Theme = new Theme();
        static readonly Dictionary<string, Track> tracks = new Dictionary<string, Track>(); static readonly Dictionary<string, TrackInfo> infos = new Dictionary<string, TrackInfo>();
        public static void Load()
        {
            tracks.Clear(); infos.Clear(); Cars = List(JsonUtility.FromJson<CarList>(Content.Text("Data/cars")).items, "autos"); Courses = List(JsonUtility.FromJson<CourseList>(Content.Text("Data/courses")).items, "pistas"); Paints = List(JsonUtility.FromJson<PaintList>(Content.Text("Data/paints")).items, "pinturas"); Theme = JsonUtility.FromJson<Theme>(Content.Text("Data/season")); Ui.Paint(Theme.colors);
        }
        static T[] List<T>(T[] l, string what) => l != null && l.Length > 0 ? l : throw new Exception("Los datos no traen " + what);
        /// <summary>Colores que se ofrecen para un auto, con el de fábrica primero. El color es también el nombre de la pintura: así viaja a las salas sin cambiar la base.</summary>
        public static List<string> Colors(string car) { var l = new List<string> { Stock(car) }; foreach (var p in Paints) if ((p.cars == null || p.cars.Length == 0 || Array.IndexOf(p.cars, car) >= 0) && !l.Contains(p.color)) l.Add(p.color); return l; }
        /// <summary>Acabado y vinilo de un color, o null si es pintura normal.</summary>
        public static PaintSpec Paint(string hex) { var p = string.IsNullOrEmpty(hex) ? null : Array.Find(Paints, q => string.Equals(q.color, hex, StringComparison.OrdinalIgnoreCase)); return p != null && (p.rough > 0 || p.Wrapped) ? p : null; }
        public static CarSpec Car(string id) => Array.Find(Cars, c => c.id == id) ?? Cars[0];
        public static int CarIndex(string id) => Mathf.Max(0, Array.FindIndex(Cars, c => c.id == id));
        public static CourseSpec Course(string id) => Array.Find(Courses, c => c.id == id) ?? Courses[0];
        public static bool Has(string track) => Array.Exists(Courses, c => c.id == track);
        public static CourseSpec Next(string id) { int i = Array.FindIndex(Courses, c => c.id == id); return i >= 0 && i + 1 < Courses.Length ? Courses[i + 1] : null; }
        public static string Stock(string id, int v = 0) => v > 0 && !string.IsNullOrEmpty(Car(id).color2) ? Car(id).color2 : Car(id).color;
        public static Track Track(string id) { if (!tracks.TryGetValue(id, out var t)) tracks[id] = t = new Track(Course(id)); return t; }
        public static TrackInfo Info(string id)
        {
            if (infos.TryGetValue(id, out var r)) return r; var t = Track(id); var p = new List<Vector2>(); int st = Mathf.Max(1, t.N / 160); for (int i = 0; i < t.N; i += st) p.Add(new Vector2((float)t.P[i].X, -(float)t.P[i].Y));
            return infos[id] = new TrackInfo { Id = id, Name = Course(id).name, Text = Course(id).text ?? "", Map = p.ToArray() };
        }
        public static string Fmt(double t) => double.IsInfinity(t) || double.IsNaN(t) ? "–" : $"{(int)(t / 60)}:{(t % 60).ToString("00.00", System.Globalization.CultureInfo.InvariantCulture)}";
    }
}
