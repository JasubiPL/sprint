using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using NUnit.Framework;
using Sprint;
using Sprint.Core;
using UnityEngine;
using UnityEngine.TestTools;

// Salas de verdad entre varios jugadores, contra tools/web/rooms.mjs. Las corre «tools/unity/build.sh test», que levanta ese servidor.
public sealed class RoomTests
{
    readonly List<Player> all = new List<Player>(); string before;
    sealed class Player
    {
        public string Name; public Account Account = new Account(false); public Room Room; public int Starts, Heard; public double[] Last; public int From = -1; public (long at, long green) Go; public List<string> Done = new List<string>(); public List<Mate> End;
        public Room Open(string code, bool relay = false)
        {
            Room = new Room(Account) { NoDirect = relay }; Room.Started = (t, g) => { Starts++; End = null; Done.Clear(); Room.Frozen = true; Room.Loaded(); }; Room.Go = (a, g) => Go = (a, g); Room.State = (id, a) => { Heard++; From = id; Last = a; }; Room.Finished = m => Done.Add(m.Name); Room.Results = l => { End = l; Room.Frozen = false; };
            Room.Join(code, "c750", ""); return Room;
        }
    }

    [SetUp] public void Before() { before = Account.Url; string u = Environment.GetEnvironmentVariable("SPRINT_ROOMS"); if (string.IsNullOrEmpty(u)) Assert.Ignore("Falta el servidor de salas de prueba"); Account.Url = u; }
    [TearDown] public void After() { foreach (var p in all) p.Room?.Leave(); all.Clear(); Account.Url = before; }

    IEnumerator Until(Func<bool> ok, string what, double limit = 8)
    {
        var t = System.Diagnostics.Stopwatch.StartNew(); while (!ok()) { foreach (var p in all) p.Room?.Update(); if (t.Elapsed.TotalSeconds > limit) Assert.Fail("No pasó: " + what + ". " + string.Join(" | ", all.Select(p => $"{p.Name} {p.Room?.Status} {p.Room?.Phase} id={p.Room?.Id} ven={p.Room?.Mates.Count}"))); yield return null; }
    }
    IEnumerator Wait(double s) { var t = System.Diagnostics.Stopwatch.StartNew(); while (t.Elapsed.TotalSeconds < s) { foreach (var p in all) p.Room?.Update(); yield return null; } }
    IEnumerator Do(Task t) { yield return Until(() => t.IsCompleted, "respuesta del servidor"); if (t.IsFaulted) throw t.Exception.InnerException; }
    IEnumerator Fails(Task t, string text) { yield return Until(() => t.IsCompleted, "respuesta del servidor"); Assert.That(t.Exception?.InnerException, Is.TypeOf<AccountError>()); Assert.That(t.Exception.InnerException.Message, Does.Contain(text)); }
    IEnumerator Enter(int n) { for (int i = 0; i < n; i++) { var p = new Player { Name = "P" + Guid.NewGuid().ToString("N").Substring(0, 8) }; yield return Do(p.Account.Open(true, p.Name, "clave-larga")); Assert.That(p.Account.Name, Is.EqualTo(p.Name)); all.Add(p); } }
    static Task Ask(string path, object body = null) => Account.Post(path, body ?? Json.Obj());
    static CarBody Car(string track) { var courses = JsonUtility.FromJson<CourseList>(Resources.Load<TextAsset>("Data/courses").text).items; var cars = JsonUtility.FromJson<CarList>(Resources.Load<TextAsset>("Data/cars").text).items; return new CarBody(cars[0], new Track(courses.First(c => c.id == track))); }

    [UnityTest, Explicit("Usa internet: pregunta a los servidores STUN de verdad")]
    public IEnumerator DireccionPublica() { using var d = new Direct { Me = 0 }; var t = System.Diagnostics.Stopwatch.StartNew(); while (!d.Public && t.Elapsed.TotalSeconds < 8) { d.Update(t.Elapsed.TotalSeconds); yield return null; } Assert.That(d.Public); Debug.Log($"SPRINT stun en {t.ElapsedMilliseconds} ms"); }

    [UnityTest]
    public IEnumerator Cuentas()
    {
        yield return Enter(1); var a = new Account(false); string n = all[0].Name; yield return Fails(a.Open(false, n, "otra-clave"), "incorrectos"); Assert.That(a.In, Is.False); yield return Fails(a.Open(true, n, "clave-larga"), "ya existe"); yield return Fails(a.Open(false, "ñandú", "clave-larga"), "letras sin acento"); yield return Fails(a.Open(false, n, "corta"), "al menos 8"); yield return Do(a.Open(false, n.ToUpperInvariant(), "clave-larga")); Assert.That(a.Name, Is.EqualTo(n));
        string url = Account.Url; Account.Url = "http://127.0.0.1:9"; LogAssert.ignoreFailingMessages = true; yield return Fails(a.Open(false, n, "clave-larga"), "No hay conexión"); Account.Url = url; Assert.That(a.In);
    }

    [UnityTest] public IEnumerator CarreraDirecta() => Whole(false);
    [UnityTest] public IEnumerator CarreraPorElRespaldo() => Whole(true);
    IEnumerator Whole(bool relay)
    {
        yield return Enter(3); string code = Room.NewCode(); var (a, b, c) = (all[0], all[1], all[2]); a.Open(code, relay); yield return Until(() => a.Room.Status == "on", "entrar"); b.Open(code, relay); c.Open(code, relay); yield return Until(() => all.All(p => p.Room.Mates.Count == 3), "verse los tres"); Assert.That(a.Room.IsHost); Assert.That(b.Room.IsHost, Is.False);
        if (!relay) yield return Until(() => all.All(p => all.All(q => p == q || p.Room.IsDirect(q.Room.Id))), "conexión directa entre todos", 12);
        b.Room.SetLook("u9", "#a80b10"); a.Room.SetTrack("desierto"); yield return Until(() => c.Room.Track == "desierto" && c.Room.Mates.Any(m => m.Name == b.Name && m.Car == "u9" && m.Color == "#a80b10"), "cambio de auto y pista"); b.Room.SetTrack("neon"); yield return Wait(.5); Assert.That(a.Room.Track, Is.EqualTo("desierto"), "solo el anfitrión elige");
        a.Room.SetTrack("costa27"); yield return Until(() => c.Room.Track == "costa27", "pista de una temporada, que la base no conoce"); a.Room.SetTrack("Costa Brava"); yield return Wait(.5); Assert.That(a.Room.Track, Is.EqualTo("costa27"), "nombre no válido"); a.Room.SetTrack("circuito"); yield return Until(() => c.Room.Track == "circuito", "pista"); a.Room.Start(); yield return Until(() => all.All(p => p.Go.green > 0), "salida"); Assert.That(all.Select(p => p.Go).Distinct().Count(), Is.EqualTo(1), "misma luz verde"); Assert.That(all.Max(p => p.Room.Now) - all.Min(p => p.Room.Now), Is.LessThan(60), "mismo reloj");
        yield return Until(() => a.Room.Now > a.Go.green, "luz verde", 10); var car = Car("circuito"); car.X = 123.456; int from = a.Room.Id; b.Heard = c.Heard = 0; var t = System.Diagnostics.Stopwatch.StartNew();
        while (t.Elapsed.TotalSeconds < 2) { a.Room.Send(car, a.Room.Now - a.Go.green); foreach (var p in all) p.Room.Update(); yield return null; }
        yield return Wait(.2); foreach (var p in new[] { b, c }) { Assert.That(p.From, Is.EqualTo(from)); Assert.That(Ghost.Valid(p.Last)); Assert.That(p.Last[1], Is.EqualTo(123.456).Within(.001)); Debug.Log($"SPRINT sala {(relay ? "respaldo" : "directo")}: {p.Heard / 2.0:0} posiciones por segundo"); Assert.That(p.Heard, relay ? Is.InRange(10, 22) : Is.GreaterThan(35)); }
        // La meta no vale antes del tiempo mínimo de la pista.
        a.Room.Finish(20, 5); yield return Wait(.6); Assert.That(a.Done, Is.Empty); yield return Do(Ask("/prueba/adelantar", Json.Obj("code", code, "ms", 100000))); a.Room.Finish(101, 24.5); yield return Until(() => all.All(p => p.Done.Contains(a.Name)), "aviso de meta"); Assert.That(b.End, Is.Null);
        b.Room.Finish(103, double.PositiveInfinity); c.Room.Leave(); yield return Until(() => a.End != null && b.End != null, "resultados"); Assert.That(a.End[0].Id, Is.EqualTo(a.Room.Id)); Assert.That(a.End[0].Time, Is.EqualTo(101)); Assert.That(a.End[0].Best, Is.EqualTo(24.5)); Assert.That(a.End[1].Best, Is.NaN); Assert.That(a.End.Last().Time, Is.NaN, "quien salió no tiene tiempo"); yield return Until(() => a.Room.Phase == "lobby" && a.Room.Mates.Count == 2, "volver a la sala");
        a.Room.Start(); yield return Until(() => a.Starts == 2 && b.Starts == 2, "segunda carrera");
    }

    [UnityTest]
    public IEnumerator SeRecuperaDeCortes()
    {
        yield return Enter(2); string code = Room.NewCode(); var (a, b) = (all[0], all[1]); a.Open(code); b.Open(code); yield return Until(() => a.Room.Mates.Count == 2 && b.Room.Mates.Count == 2 && a.Room.IsDirect(b.Room.Id) && b.Room.IsDirect(a.Room.Id), "verse", 12);
        var host = a.Room.IsHost ? a : b; var other = host == a ? b : a; yield return Do(Ask("/prueba/cortar")); yield return Wait(2); host.Room.SetTrack("sierra"); yield return Until(() => other.Room.Track == "sierra", "avisos después del corte", 4);
        yield return Do(Ask("/prueba/vencer")); host.Room.SetTrack("piloto"); yield return Until(() => other.Room.Track == "piloto", "permiso renovado"); Assert.That(all.All(p => p.Account.In && p.Room.Status == "on"));
    }

    [UnityTest]
    public IEnumerator SalaLlenaYCuentaRepetida()
    {
        yield return Enter(5); string code = Room.NewCode(); foreach (var p in all.Take(4)) p.Open(code); yield return Until(() => all.Take(4).All(p => p.Room.Mates.Count == 4), "cuatro en la sala"); all[4].Open(code); yield return Until(() => all[4].Room.Status == "full", "sala llena");
        var twin = new Player { Name = "otro equipo", Account = all[1].Account }; all.Add(twin); twin.Open(code); yield return Until(() => all[1].Room.Status == "other" && twin.Room.Status == "on", "solo queda el último equipo");
        var host = all.First(p => p.Room.IsHost && p.Room.Status == "on"); host.Room.Leave(); yield return Until(() => all.Where(p => p != host && p.Room.Status == "on").All(p => p.Room.Mates.Count == 3 && p.Room.Host >= 0 && p.Room.Mates.Any(m => m.Id == p.Room.Host)), "otro queda de anfitrión");
    }
}
