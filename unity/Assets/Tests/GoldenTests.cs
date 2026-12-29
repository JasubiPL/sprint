using System;
using System.IO;
using System.Linq;
using NUnit.Framework;
using Sprint.Core;
using UnityEngine;

// La física de Unity debe dar las mismas carreras que la web. Los datos los escribe tools/unity/export-data.mjs.
public sealed class GoldenTests
{
    [Serializable] public class Car { public double x, y, h, vx, z, rpm, progress; }
    [Serializable] public class Sample { public double t; public Car[] cars; }
    [Serializable] public class Run { public string course, player; public int rivals, n, place; public double length, finish, best; public double[] line; public string[] order; public Sample[] samples; }
    [Serializable] public class Runs { public Run[] items; }
    static string Read(string p) => File.ReadAllText(Path.Combine(Application.dataPath, p));

    [Test]
    public void MismasCarrerasQueLaWeb()
    {
        var cars = JsonUtility.FromJson<CarList>(Read("Resources/Data/cars.json")).items; var courses = JsonUtility.FromJson<CourseList>(Read("Resources/Data/courses.json")).items; var runs = JsonUtility.FromJson<Runs>(Read("Tests/Data/golden.json")).items; Assert.That(runs.Length, Is.GreaterThanOrEqualTo(12));
        foreach (var g in runs)
        {
            string id = g.course + " " + g.player; var c = courses.First(q => q.id == g.course); var t = new Track(c); var r = new Race(t, cars, g.player, g.rivals, "normal", c.laps, true, null, new Rng(12345)); CollectionAssert.AreEqual(g.order, r.Cars.Select(q => q.Id).ToArray(), id);
            const double dt = 1 / 120.0; var none = new CarInput(); for (int i = 0; i < 120; i++) r.Step(dt, none, true); r.Start(); int k = 0, n = 0; double worst = 0;
            void Compare() { if (k >= g.samples.Length) return; var s = g.samples[k++]; for (int i = 0; i < r.Cars.Count; i++) { double x = r.Cars[i].X - s.cars[i].x, y = r.Cars[i].Y - s.cars[i].y, z = r.Cars[i].Z - s.cars[i].z; worst = Math.Max(worst, Math.Sqrt(x * x + y * y + z * z)); } }
            Compare(); while (!r.Player.Done && n < 120 * 900) { r.Step(dt, none, true); if (++n % 60 == 0) Compare(); }
            Assert.That(worst, Is.LessThan(.01), id + ": posición"); Assert.That(r.Player.FinishTime, Is.EqualTo(g.finish).Within(.01), id + ": meta"); Assert.That(r.Player.Place, Is.EqualTo(g.place), id + ": lugar");
        }
    }

    [Serializable] public class Slip { public string course, car; public double steer; public bool air; public Car[] samples; }
    [Serializable] public class Slips { public Slip[] items; }

    [Test]
    public void LosErroresCuestanLoMismoQueEnLaWeb()
    {
        var cars = JsonUtility.FromJson<CarList>(Read("Resources/Data/cars.json")).items; var courses = JsonUtility.FromJson<CourseList>(Read("Resources/Data/courses.json")).items; var slips = JsonUtility.FromJson<Slips>(Read("Tests/Data/slips.json")).items; Assert.That(slips.Length, Is.GreaterThanOrEqualTo(5));
        foreach (var g in slips)
        {
            var t = new Track(courses.First(q => q.id == g.course)); var r = new Race(t, cars, g.car, 0, "normal", 4, true, null, new Rng(1)); var c = r.Player; if (g.air) { var a = t.Air.Legs[0]; Flight.PlaceInAir(c, a.S0 + a.Len * .3); } else { c.Reset(20, 0); c.Vx = 45; }
            var inp = new CarInput { Thr = 1, Steer = g.steer }; for (int i = 1; i <= g.samples.Length * 30; i++) { c.Step(1 / 120.0, inp); if (i % 30 != 0) continue; var s = g.samples[i / 30 - 1]; string at = $"{g.course} {g.car} {i / 120.0:0.00} s"; Assert.That(c.Vx, Is.EqualTo(s.vx).Within(.01), at + ": velocidad"); Assert.That(Math.Sqrt((c.X - s.x) * (c.X - s.x) + (c.Y - s.y) * (c.Y - s.y) + (c.Z - s.z) * (c.Z - s.z)), Is.LessThan(.01), at + ": posición"); }
        }
    }
}
