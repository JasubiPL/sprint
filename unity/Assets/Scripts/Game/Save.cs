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
    public static class Catalog
    {
        public sealed class TrackInfo { public string Id, Name, Text; public Vector2[] Map; }
        public static CarSpec[] Cars; public static CourseSpec[] Courses; public static readonly string[] Colors = { "#0b3f9c", "#a80b10", "#d6d9de", "#f2620f", "#f0a90c", "#0f5a3c", "#5e22b0", "#17181c" };
        static readonly Dictionary<string, string> Variant = new Dictionary<string, string> { ["mustang"] = "#d08a08", ["f458"] = "#e0b312", ["f488"] = "#e9e7e1", ["c720"] = "#0c5b8f", ["c750"] = "#1f7a4d", ["u9"] = "#d9a514", ["seal"] = "#e4e6e3", ["sf90"] = "#a80b10", ["zl1"] = "#c9a20c", ["demon"] = "#4b1d6b", ["charger"] = "#1b1d21" };
        static readonly Dictionary<string, string> Texts = new Dictionary<string, string> { ["circuito"] = "989 m · 8 curvas · Plana", ["sierra"] = "1,977 m · 12 curvas · 51 m de desnivel", ["piloto"] = "3,005 m · 11 curvas · 2/3 en vuelo", ["neon"] = "5,055 m · 10 curvas · 2 vuelos", ["glaciar"] = "5,315 m · 15 curvas · 2 vuelos", ["desierto"] = "6,012 m · 16 curvas · 3 vuelos" };
        static readonly Dictionary<string, Track> tracks = new Dictionary<string, Track>(); static readonly Dictionary<string, TrackInfo> infos = new Dictionary<string, TrackInfo>();
        public static void Load()
        {
            Cars = JsonUtility.FromJson<CarList>(Resources.Load<TextAsset>("Data/cars").text).items; Courses = JsonUtility.FromJson<CourseList>(Resources.Load<TextAsset>("Data/courses").text).items;
        }
        public static CarSpec Car(string id) => Array.Find(Cars, c => c.id == id) ?? Cars[0];
        public static int CarIndex(string id) => Mathf.Max(0, Array.FindIndex(Cars, c => c.id == id));
        public static CourseSpec Course(string id) => Array.Find(Courses, c => c.id == id) ?? Courses[0];
        public static CourseSpec Next(string id) { int i = Array.FindIndex(Courses, c => c.id == id); return i >= 0 && i + 1 < Courses.Length ? Courses[i + 1] : null; }
        public static string Stock(string id, int v = 0) => v > 0 && Variant.TryGetValue(id, out var c) ? c : Car(id).color;
        public static Track Track(string id) { if (!tracks.TryGetValue(id, out var t)) tracks[id] = t = new Track(Course(id)); return t; }
        public static TrackInfo Info(string id)
        {
            if (infos.TryGetValue(id, out var r)) return r; var t = Track(id); var p = new List<Vector2>(); int st = Mathf.Max(1, t.N / 160); for (int i = 0; i < t.N; i += st) p.Add(new Vector2((float)t.P[i].X, -(float)t.P[i].Y));
            return infos[id] = new TrackInfo { Id = id, Name = Course(id).name, Text = Texts.TryGetValue(id, out var s) ? s : "", Map = p.ToArray() };
        }
        public static string Fmt(double t) => double.IsInfinity(t) || double.IsNaN(t) ? "–" : $"{(int)(t / 60)}:{(t % 60).ToString("00.00", System.Globalization.CultureInfo.InvariantCulture)}";
    }
}
