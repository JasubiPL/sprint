using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using NUnit.Framework;
using Sprint;
using Sprint.Core;
using UnityEngine;

// Lo de jugar con amigos que se puede medir sin red. Las salas completas se prueban con RoomTests.
public sealed class NetTests
{
    static T Data<T>(string n) => JsonUtility.FromJson<T>(File.ReadAllText(Path.Combine(Application.dataPath, "Resources/Data/" + n + ".json")));

    [Test]
    public void JsonDistingueNuloDeCero()
    {
        var j = Json.Read(" {\"a\":0,\"b\":null,\"c\":[1.5,-2e3,true,\"x\\n\\u00e1\\\"\"],\"d\":{}} "); Assert.That(j["a"].Int(-1), Is.EqualTo(0)); Assert.That(j["b"].Int(-1), Is.EqualTo(-1)); Assert.That(j["b"].IsNull);
        var l = j["c"].List; Assert.That(l[0].Num(), Is.EqualTo(1.5)); Assert.That(l[1].Num(), Is.EqualTo(-2000)); Assert.That(l[2].Yes); Assert.That(l[3].Text(), Is.EqualTo("x\ná\"")); Assert.That(Json.Read(Json.Write(j))["c"].List[3].Text(), Is.EqualTo("x\ná\""));
        Assert.That(Json.Write(Json.Obj("t", 1.25, "n", double.NaN, "s", "a\"b", "l", new List<object> { 1, "b", null, false })), Is.EqualTo("{\"t\":1.25,\"n\":null,\"s\":\"a\\\"b\",\"l\":[1,\"b\",null,false]}"));
    }
    [TestCase("")] [TestCase("{")] [TestCase("{\"a\"}")] [TestCase("[1,]")] [TestCase("\"\\q\"")] [TestCase("<html>")] [TestCase("1 2")] [TestCase("\"\\u12")]
    public void JsonRotoNoLanza(string s) => Assert.That(Json.Read(s).IsNull);

    [Test]
    public void LosCodigosNoTraenLetrasQueSeConfunden() { for (int i = 0; i < 500; i++) { string c = Room.NewCode(); Assert.That(Room.IsCode(c), c); Assert.That(c.IndexOfAny("IO01".ToCharArray()), Is.LessThan(0)); } Assert.That(Room.IsCode("ABCD0"), Is.False); Assert.That(Room.IsCode(null), Is.False); }

    [Test]
    public void DatosRarosNoMuevenAlRival()
    {
        var t = new Track(Data<CourseList>("courses").items.First(c => c.id == "circuito")); var car = Data<CarList>("cars").items[0]; var c = new CarBody(car, t); var g = new Ghost(); double x = c.X;
        g.Push(null, 0); g.Push(new double[3], 0); var bad = Ghost.Pack(c, 0); bad[1] = double.NaN; g.Push(bad, 0); g.Push(Ghost.Pack(c, 9000), 0); Assert.That(g.Seen, Is.False); g.Apply(c, 0, .016); Assert.That(c.X, Is.EqualTo(x));
    }

    // Las mismas redes que tools/web/net-test.mjs. El p95 lleva el tope de la web con margen; el máximo es un solo cuadro y cambia mucho con el azar (en la web, de 2 a 3 m).
    [TestCase("circuito", .3, 1.0)] [TestCase("piloto", 1.4, 4.5)] [TestCase("desierto", 1.8, 4.5)]
    public void ElRivalSeVeDondeVa(string id, double p95, double max)
    {
        var course = Data<CourseList>("courses").items.First(c => c.id == id); var specs = Data<CarList>("cars").items; var track = new Track(course); var rnd = new System.Random(7);
        foreach (var (net, lag, jit, loss, every) in new[] { ("wifi", 4.0, 4.0, 0.0, 33.0), ("internet", 45, 25, .02, 33), ("datos móviles", 90, 60, .05, 33), ("mala red", 160, 120, .1, 33), ("respaldo", 80, 40, 0, 176) })
        {
            List<Racer> Grid(int me) => new List<Racer> { new Racer { Seat = 0, Car = "c750", Name = "A", Me = me == 0 }, new Racer { Seat = 1, Car = "f458", Name = "B", Me = me == 1 } };
            var A = new Race(track, specs, Grid(0), course.laps, true, new Rng(5)); var B = new Race(track, specs, Grid(1), course.laps, true, new Rng(5)); A.Start(); B.Start(); var truth = A.Player; var g = B.Cars[0]; Assert.That(g.Remote, Is.Not.Null); Assert.That(B.Player.Nick, Is.EqualTo("B"));
            var q = new List<(double at, double[] s)>(); var err = new List<double>(); const double dt = 1 / 60.0; double now = 0, next = 0, wrong = 0; int forms = 0; bool was = false; var none = new CarInput();
            while (!truth.Done && now < 600e3)
            {
                A.Step(dt / 2, none, true); A.Step(dt / 2, none, true); now += dt * 1000;
                // Directo viaja como float de 32 bits, igual que en Direct.Send.
                if (now >= next) { next = now + every; var s = Ghost.Pack(truth, now).Select(v => (double)(float)v).ToArray(); Assert.That(Ghost.Valid(s)); if (rnd.NextDouble() >= loss) q.Add((now + lag + rnd.NextDouble() * jit, s)); }
                for (int i = q.Count - 1; i >= 0; i--) if (q[i].at <= now) { g.Remote.Push(q[i].s, now); q.RemoveAt(i); }
                g.Remote.Apply(g, now, dt); if (now <= 1500) continue;
                double dx = g.X - truth.X, dy = g.Y - truth.Y, dz = g.Z - truth.Z; err.Add(Math.Sqrt(dx * dx + dy * dy + dz * dz)); if (g.Air != was) { was = g.Air; forms++; } if (Math.Abs(g.Form - truth.Form) > .5) wrong += dt;
            }
            err.Sort(); string at = $"{id}, {net}: medio {err[err.Count / 2]:0.00} p95 {err[(int)(err.Count * .95)]:0.00} máx {err[(int)(err.Count * .9999)]:0.00} m"; Debug.Log("SPRINT red " + at);
            Assert.That(truth.Done, at); Assert.That(err[(int)(err.Count * .95)], Is.LessThan(p95), at); Assert.That(err[(int)(err.Count * .9999)], Is.LessThan(max), at); Assert.That(forms, Is.EqualTo(2 * course.laps * (track.Air?.Legs.Count() ?? 0)), at + ": cambia de forma en cada portal"); Assert.That(wrong, Is.LessThan(2.5), at + ": la forma llega a tiempo");
        }
    }
}
