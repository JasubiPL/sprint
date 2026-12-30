using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Threading.Tasks;
using Sprint.Core;

namespace Sprint
{
    /// <summary>Jugador de la sala. Grid es su lugar de salida, o -1 si no corre; Time y Best son NaN mientras no haya.</summary>
    public sealed class Mate { public int Id, Grid = -1; public string Name, Car, Color; public bool Online; public double Time = double.NaN, Best = double.NaN; }

    /// <summary>
    /// Sala de hasta 4 amigos. La sala vive en Supabase (función sala, ver supabase/migrations) y llega completa cada vez;
    /// aquí se compara con la anterior, así que un aviso perdido se repone con el siguiente latido. Las posiciones van
    /// directo entre jugadores (Direct) y, si no se puede, por Supabase Realtime. Port de Net, en web/js/net.js.
    /// </summary>
    public sealed class Room
    {
        const string Letters = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"; const double Lobby = 5, Racing = 6;
        public static string NewCode() { var b = Guid.NewGuid().ToByteArray(); return new string(new[] { 0, 1, 2, 3, 4 }.Select(i => Letters[b[i] & 31]).ToArray()); }
        public static bool IsCode(string s) => s != null && s.Length == 5 && s.All(c => Letters.IndexOf(c) >= 0);

        /// <summary>off, open, on, retry, lost, full, other (abierta en otro equipo) o login (la sesión ya no sirve).</summary>
        public string Status { get; private set; } = "off"; public string Code { get; private set; } = ""; public string Phase { get; private set; } = "lobby"; public string Track { get; private set; } = "circuito";
        public int Id { get; private set; } = -1; public int Host { get; private set; } = -1; public int RaceN { get; private set; } public List<Mate> Mates { get; private set; } = new List<Mate>();
        public bool IsHost => Id >= 0 && Id == Host; public string Car { get; private set; } = ""; public string Color { get; private set; } = "";
        /// <summary>En carrera el reloj común no se mueve.</summary>
        public bool Frozen;

        public Action Changed; public Action<string, List<Mate>> Started; public Action<long, long> Go; public Action<Mate> Finished; public Action<List<Mate>> Results; public Action<int, double[]> State;

        readonly Account account; readonly string session = Guid.NewGuid().ToString("N").Substring(0, 12); readonly Stopwatch watch = Stopwatch.StartNew(); readonly HashSet<int> done = new HashSet<int>();
        Realtime live; Direct direct; bool closed, went, over; int fails, soon; double off, rtt = double.PositiveInfinity, timer = double.PositiveInfinity, sentAt, relayAt; bool enterNext; double ver = -1; string Topic => "sala:" + Code; string P2p => Topic + ":p2p";
        public bool NoDirect;                                       // pruebas: obliga a usar el respaldo

        public Room(Account a) { account = a; }
        double Clock => watch.Elapsed.TotalSeconds;
        static double Wall => (DateTime.UtcNow - DateTime.UnixEpoch).TotalMilliseconds;
        /// <summary>Hora del servidor, en ms desde 1970.</summary>
        public double Now => Wall + off;
        public Mate Me => Mates.Find(m => m.Id == Id);
        void Set(string s) { if (Status == s) return; Status = s; Changed?.Invoke(); }

        public void Join(string code, string car, string color) { Code = code; Car = car; Color = color; Set("open"); _ = Enter(); }
        async Task Enter()
        {
            if (!await Call("entrar", Json.Obj("car", Car, "color", Color == "" ? null : Color)) || closed || live != null) return;
            // Primero se tiene lugar en la sala; los canales solo dejan entrar a quien está en ella.
            if (!NoDirect) { direct = new Direct { Me = Id, Heard = (id, a) => State?.Invoke(id, a), Changed = () => Changed?.Invoke() }; direct.Signal = (id, key, hosts, ask) => live?.Cast(P2p, "udp", Json.Obj("from", Id, "to", id, "k", key, "c", hosts, "ask", ask)); }
            live = new Realtime(Account.Url, Account.Key) { Heard = Hear, Joined = t => { if (t == Topic) _ = Call("latido"); else { Mesh(); direct?.Announce(); } } }; live.Permit(account.Token); live.Join(Topic); live.Join(P2p); soon = 3; timer = Math.Min(timer, Clock + .4);   // afina el reloj
        }
        void Hear(string topic, string what, Json m)
        {
            if (topic == Topic) { if (what == "room") Take(m); return; }
            if (what == "udp" && m["to"].Int(-1) == Id) direct?.Hear(m["from"].Int(-1), m["k"].Text(), m["c"].List.Take(12).Select(h => h.Text()), m["ask"].Yes);
            else if (what == "s") { var l = m.List; if (l.Count > 1 && l.Count < 40) State?.Invoke(l[0].Int(-1), l.Skip(1).Select(v => v.Num(double.NaN)).ToArray()); }
        }

        async Task<bool> Call(string what, Dictionary<string, object> data = null)
        {
            if (closed) return false; data ??= new Dictionary<string, object>(); data["session"] = session; double t0 = Clock; if (!await account.Fresh() && account.In) { return Failed(what, ""); }
            t0 = Clock; var r = await account.Rpc("sala", Json.Obj("p_code", Code, "p_do", what, "p", data)); if (closed) return false; double t = (Clock - t0) * 1000; live?.Permit(account.Token);
            if (!r.Ok) return Failed(what, r.Status == 401 ? "sesion" : r.Body["message"].Text());
            // Reloj común: vale la respuesta más rápida.
            if (!Frozen && t <= rtt) { rtt = t; off = r.Body["now"].Num() + t / 2 - Wall; }
            fails = 0; Id = r.Body["me"].Int(-1); if (direct != null) direct.Me = Id; Take(r.Body["room"]); if (closed) return false; Set("on"); enterNext = false; timer = Clock + (soon-- > 0 ? .4 : Phase == "lobby" ? Lobby : Racing); return true;
        }
        bool Failed(string what, string m)
        {
            if (m is "llena" or "otro") { Stop(); Set(m == "llena" ? "full" : "other"); return false; }
            if (m == "sesion") { Stop(); Set("login"); return false; }
            if (++fails > 45) { Stop(); Set("lost"); return false; }
            if (fails > 1 || what == "entrar") Set("retry");
            // «fuera»: la sala lo dio por ausente; vuelve a pedir su lugar.
            enterNext = m == "fuera" || Id < 0; timer = Clock + (m == "fuera" && fails < 2 ? .05 : Math.Min(4, .5 * fails)); return false;
        }

        void Take(Json m)
        {
            if (m.IsNull || closed || Id < 0 || m["ver"].Num() <= ver) return; ver = m["ver"].Num();
            Mates = m["players"].List.Select(p => new Mate { Id = p["id"].Int(-1), Name = p["name"].Text(), Car = p["car"].Text(), Color = p["color"].Text(), Online = p["online"].Yes, Grid = p["grid"].Int(-1), Time = p["time"].Num(double.NaN), Best = p["best"].Num(double.NaN) }).ToList();
            string was = Phase; Host = m["host"].Int(-1); Phase = m["phase"].Text("lobby"); Track = m["track"].Text("circuito"); int race = m["race"].Int(); Mesh(); Changed?.Invoke(); if (closed) return;
            if (Phase != "lobby" && Me is { Grid: >= 0 } && race != RaceN) { RaceN = race; went = over = false; done.Clear(); Started?.Invoke(Track, Mates.Where(p => p.Grid >= 0).OrderBy(p => p.Grid).ToList()); }
            // Si cambió de auto mientras los demás terminaban, la sala no lo aceptó: se manda al volver.
            if (was != "lobby" && Phase == "lobby" && Me is { } me && (me.Car != Car || me.Color != Color)) _ = Call("auto", Json.Obj("car", Car, "color", Color == "" ? null : Color));
            if (RaceN == 0 || closed) return;
            if (Phase == "race" && race == RaceN && !went) { went = true; Go?.Invoke((long)m["at"].Num(), (long)m["green"].Num()); }
            if (race == RaceN) foreach (var p in Mates) if (!double.IsNaN(p.Time) && done.Add(p.Id)) Finished?.Invoke(p);
            var end = m["results"]; if (!end.IsNull && end["race"].Int() == RaceN && !over) { over = true; Results?.Invoke(end["list"].List.Select(p => new Mate { Id = p["id"].Int(-1), Time = p["time"].Num(double.NaN), Best = p["best"].Num(double.NaN) }).ToList()); }
        }
        void Mesh() => direct?.Keep(Mates.Where(p => p.Online && p.Id != Id).GroupBy(p => p.Id).ToDictionary(g => g.Key, g => g.First().Name));

        public void SetLook(string car, string color) { if (car == Car && color == Color) return; Car = car; Color = color; _ = Call("auto", Json.Obj("car", car, "color", color == "" ? null : color)); }
        public void SetTrack(string t) => _ = Call("pista", Json.Obj("track", t));
        public void Start() => _ = Call("empezar");
        public void Loaded() => _ = Call("lista");
        public async void Finish(double time, double best)
        {
            int race = RaceN; for (int i = 0; i < 5 && !over && !done.Contains(Id) && !closed && RaceN == race; i++) { if (await Call("meta", Json.Obj("race", race, "time", time, "best", double.IsInfinity(best) ? null : best))) return; await Task.Delay(900); }
        }
        void Stop() { closed = true; timer = double.PositiveInfinity; live?.Dispose(); direct?.Dispose(); live = null; direct = null; }
        public void Leave()
        {
            if (!closed && Id >= 0) _ = account.Rpc("sala", Json.Obj("p_code", Code, "p_do", "salir", "p", Json.Obj("session", session)));
            Stop(); Mates = new List<Mate>(); Id = -1; Phase = "lobby"; Status = "off";
        }
        /// <summary>Al volver de segundo plano: pregunta ya cómo va la sala.</summary>
        public void Wake() { if (!closed) timer = Math.Min(timer, Clock); }

        public void Update()
        {
            if (closed) return; double t = Clock; live?.Update(t); direct?.Update(t);
            if (!closed && t >= timer) { timer = t + 12; if (enterNext) _ = Enter(); else _ = Call("latido"); }
        }

        public bool IsDirect(int id) => direct != null && direct.Open(id);
        /// <summary>
        /// Directo, 30 envíos por segundo. Por Supabase, los que caben en el plan gratis: 100 mensajes por segundo,
        /// donde cuenta cada envío y cada entrega.
        /// </summary>
        public void Send(CarBody c, double ms)
        {
            double t = Clock; if (closed || t - sentAt < .032) return; sentAt = t; var a = Ghost.Pack(c, ms); int on = 0; bool relay = false;
            foreach (var p in Mates) { if (!p.Online) continue; on++; if (p.Id == Id) continue; if (IsDirect(p.Id)) direct.Send(p.Id, a); else relay = true; }
            if (relay && t - relayAt >= Math.Max(.05, on * on * .011)) { relayAt = t; var l = new List<object> { Id }; foreach (double v in a) l.Add(v); live?.Cast(P2p, "s", l); }
        }
    }
}
