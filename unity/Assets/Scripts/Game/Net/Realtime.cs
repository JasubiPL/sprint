using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Net.WebSockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Sprint.Core;

namespace Sprint
{
    /// <summary>
    /// Canales privados de Supabase Realtime sobre un WebSocket. La red trabaja en otro hilo; los avisos salen en Update,
    /// en el hilo del juego. Si se corta, se conecta otra vez y vuelve a entrar a sus canales.
    /// </summary>
    public sealed class Realtime : IDisposable
    {
        sealed class Channel { public string Topic, JoinRef; public bool Joined; public double Next; public int Fails; }
        readonly Uri uri; readonly Dictionary<string, Channel> channels = new Dictionary<string, Channel>(); readonly CancellationTokenSource stop = new CancellationTokenSource();
        readonly ConcurrentQueue<(int line, string text)> inbox = new ConcurrentQueue<(int, string)>(); Line now; int count, refN; double beat, retry; int fails; bool waiting; string token = "";

        /// <summary>Canal, evento y contenido.</summary>
        public Action<string, string, Json> Heard; public Action<string> Joined;
        public Realtime(string url, string key) { uri = new Uri(url.Replace("http", "ws") + "/realtime/v1/websocket?vsn=1.0.0&apikey=" + Uri.EscapeDataString(key)); }

        // Una conexión. Al cortarse se tira y se abre otra con número nuevo.
        sealed class Line
        {
            public int Id; public volatile bool Open, Dead; public readonly ClientWebSocket Socket = new ClientWebSocket(); public readonly ConcurrentQueue<string> Out = new ConcurrentQueue<string>(); public readonly SemaphoreSlim Wake = new SemaphoreSlim(0);
        }
        static async Task Talk(Line l, Uri uri, ConcurrentQueue<(int, string)> inbox, CancellationToken off)
        {
            using var cut = CancellationTokenSource.CreateLinkedTokenSource(off);
            try
            {
                using (var limit = CancellationTokenSource.CreateLinkedTokenSource(off)) { limit.CancelAfter(10000); await l.Socket.ConnectAsync(uri, limit.Token).ConfigureAwait(false); }
                l.Open = true; var send = Send(l, cut.Token); var buf = new byte[8192]; using var all = new MemoryStream();
                while (!send.IsCompleted)
                {
                    var r = await l.Socket.ReceiveAsync(new ArraySegment<byte>(buf), cut.Token).ConfigureAwait(false); if (r.MessageType == WebSocketMessageType.Close) break;
                    all.Write(buf, 0, r.Count); if (all.Length > 1 << 20) break; if (!r.EndOfMessage) continue;
                    inbox.Enqueue((l.Id, Encoding.UTF8.GetString(all.GetBuffer(), 0, (int)all.Length))); all.SetLength(0);
                }
            }
            catch (Exception) { /* sin red o conexión cortada: Update abre otra */ }
            finally { l.Dead = true; cut.Cancel(); l.Socket.Dispose(); }
        }
        static async Task Send(Line l, CancellationToken off)
        {
            try { while (true) { await l.Wake.WaitAsync(off).ConfigureAwait(false); while (l.Out.TryDequeue(out var s)) await l.Socket.SendAsync(new ArraySegment<byte>(Encoding.UTF8.GetBytes(s)), WebSocketMessageType.Text, true, off).ConfigureAwait(false); } }
            catch (Exception) { l.Socket.Abort(); }
        }

        public void Join(string topic) { if (!channels.ContainsKey(topic)) channels[topic] = new Channel { Topic = topic }; }
        public bool Ready(string topic) => now is { Open: true, Dead: false } && channels.TryGetValue(topic, out var c) && c.Joined;
        /// <summary>Permiso vigente. Si cambia, los canales abiertos lo reciben para no cerrarse al vencer el anterior.</summary>
        public void Permit(string t) { if (t == token) return; token = t; foreach (var c in channels.Values) if (c.Joined) Push(c, "access_token", Json.Obj("access_token", t)); }
        public void Cast(string topic, string what, object payload) { if (Ready(topic)) Push(channels[topic], "broadcast", Json.Obj("type", "broadcast", "event", what, "payload", payload)); }

        void Push(Channel c, string what, object payload) => Raw("realtime:" + c.Topic, what, payload, (++refN).ToString(), c.JoinRef);
        void Raw(string topic, string what, object payload, string id, string join)
        {
            if (now == null || now.Dead) return; now.Out.Enqueue(Json.Write(Json.Obj("topic", topic, "event", what, "payload", payload, "ref", id, "join_ref", join))); now.Wake.Release();
        }

        /// <param name="t">Segundos de un reloj que no retrocede.</param>
        public void Update(double t)
        {
            if (stop.IsCancellationRequested) return;
            if (now == null || now.Dead)
            {
                if (now != null) { now = null; foreach (var c in channels.Values) { c.Joined = false; c.Next = 0; } retry = t + Math.Min(8, .5 * (1 << Math.Min(4, fails++))); }
                if (t < retry) return;
                var l = now = new Line { Id = ++count }; beat = t + 10; waiting = false; var u = uri; var box = inbox; var off = stop.Token; Task.Run(() => Talk(l, u, box, off));
            }
            while (inbox.TryDequeue(out var m)) if (m.line == now.Id) Hear(Json.Read(m.text), t);
            if (!now.Open || now.Dead) return;
            foreach (var c in channels.Values)
            {
                if (c.Joined || t < c.Next || token == "") continue; c.Next = t + 6; c.JoinRef = (++refN).ToString();
                Raw("realtime:" + c.Topic, "phx_join", Json.Obj("config", Json.Obj("broadcast", Json.Obj("ack", false, "self", false), "presence", Json.Obj("key", ""), "private", true), "access_token", token), c.JoinRef, c.JoinRef);
            }
            if (t < beat) return; if (waiting) { now.Socket.Abort(); now.Dead = true; return; }       // no contestó el latido anterior
            waiting = true; beat = t + 10; Raw("phoenix", "heartbeat", Json.Obj(), "hb", null);
        }
        void Hear(Json m, double t)
        {
            string topic = m["topic"].Text(), what = m["event"].Text(); if (topic == "phoenix") { waiting = false; return; }
            if (!topic.StartsWith("realtime:") || !channels.TryGetValue(topic.Substring(9), out var c)) return;
            if (what == "broadcast") { Heard?.Invoke(c.Topic, m["payload"]["event"].Text(), m["payload"]["payload"]); return; }
            if (what == "phx_reply" && m["ref"].Text() == c.JoinRef && !c.Joined)
            {
                if (m["payload"]["status"].Text() == "ok") { c.Joined = true; c.Fails = fails = 0; Joined?.Invoke(c.Topic); } else c.Next = t + Math.Min(8, ++c.Fails);
            }
            else if (what is "phx_error" or "phx_close" && (m["ref"].IsNull || m["ref"].Text() == c.JoinRef)) { c.Joined = false; c.Next = t + Math.Min(8, ++c.Fails); }
        }
        public void Dispose() { stop.Cancel(); channels.Clear(); now = null; }
    }
}
