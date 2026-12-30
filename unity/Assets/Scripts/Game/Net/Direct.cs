using System;
using System.Collections.Generic;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Threading.Tasks;

namespace Sprint
{
    /// <summary>
    /// Posiciones directo entre jugadores, por UDP. Cada equipo pregunta su dirección pública a un servidor STUN y la manda
    /// por el canal privado de la sala; luego los dos se escriben a la vez para que sus módems dejen pasar al otro.
    /// Cada paquete va firmado con una llave que solo conocen esos dos. Sin conexión directa, Room usa Supabase.
    /// </summary>
    public sealed class Direct : IDisposable
    {
        const byte Magic = 0x53, Ping = 1, Pong = 2, State = 3; const int Mac = 8, MaxHosts = 12; const double Lost = 3;
        static readonly (string host, int port)[] Stun = { ("stun.cloudflare.com", 3478), ("stun.l.google.com", 19302) };

        sealed class Peer
        {
            public string Name; public byte[] Mine = Random(16), Yours; public HMACSHA256 Sign; public readonly List<IPEndPoint> Hosts = new List<IPEndPoint>();
            public IPEndPoint To; public double Heard, Next, Ask, Since, Fresh; public ulong Nonce, Before;
        }
        readonly Dictionary<int, Peer> peers = new Dictionary<int, Peer>(); readonly List<Socket> sockets = new List<Socket>(); readonly byte[] buf = new byte[1500]; readonly byte[] tx = Random(12);
        readonly List<IPEndPoint> servers = new List<IPEndPoint>(); readonly Dictionary<AddressFamily, IPEndPoint> seen = new Dictionary<AddressFamily, IPEndPoint>(); Task<List<IPEndPoint>> lookup; double nextStun, nextLocal, clock; int tries; bool news; string local = "";

        int me = -1;
        /// <summary>Mi lugar en la sala. Si cambia, las llaves anteriores ya no sirven.</summary>
        public int Me { get => me; set { if (me == value) return; me = value; peers.Clear(); } }
        /// <summary>Mandar por la sala: a quién, mi llave para él, mis direcciones y si espero respuesta.</summary>
        public Action<int, string, List<object>, bool> Signal; public Action<int, double[]> Heard; public Action Changed;

        public Direct()
        {
            foreach (var f in new[] { AddressFamily.InterNetwork, AddressFamily.InterNetworkV6 })
            {
                Socket s = null;
                try { s = new Socket(f, SocketType.Dgram, ProtocolType.Udp) { Blocking = false }; if (f == AddressFamily.InterNetworkV6) s.DualMode = false; s.Bind(new IPEndPoint(f == AddressFamily.InterNetwork ? IPAddress.Any : IPAddress.IPv6Any, 0)); sockets.Add(s); }
                catch (Exception e) when (e is SocketException or NotSupportedException) { s?.Dispose(); }
            }
            lookup = Lookup();
        }
        static byte[] Random(int n) { var b = new byte[n]; using var r = RandomNumberGenerator.Create(); r.GetBytes(b); return b; }
        static async Task<List<IPEndPoint>> Lookup()
        {
            var r = new List<IPEndPoint>(); foreach (var (h, p) in Stun) try { foreach (var a in await Dns.GetHostAddressesAsync(h).ConfigureAwait(false)) r.Add(new IPEndPoint(a, p)); } catch (Exception) { /* sin red: se repite después */ }
            return r;
        }
        /// <summary>Ya se conoce la dirección pública.</summary>
        public bool Public => seen.Count > 0;
        // Dirección de este equipo en su red. Conectar un socket UDP solo elige la salida: no manda nada.
        string Local()
        {
            if (sockets.Count == 0 || sockets[0].AddressFamily != AddressFamily.InterNetwork) return "";
            try { using var s = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, ProtocolType.Udp); s.Connect(new IPEndPoint(new IPAddress(new byte[] { 1, 1, 1, 1 }), 53)); return Write(new IPEndPoint(((IPEndPoint)s.LocalEndPoint).Address, ((IPEndPoint)sockets[0].LocalEndPoint).Port)); } catch (SocketException) { return ""; }
        }
        static string Write(IPEndPoint e) => e.Address + "|" + e.Port;
        static IPEndPoint Read(string s)
        {
            int k = s.LastIndexOf('|'); if (k < 1 || s.Length > 60 || !IPAddress.TryParse(s.Substring(0, k), out var a) || !int.TryParse(s.Substring(k + 1), out int p) || p < 1024 || p > 65535) return null;
            var b = a.GetAddressBytes(); bool bad = IPAddress.IsLoopback(a) || a.IsIPv6Multicast || a.Equals(IPAddress.IPv6Any) || a.IsIPv4MappedToIPv6 || b.Length == 4 && (b[0] == 0 || b[0] >= 224); return bad ? null : new IPEndPoint(a, p);
        }
        List<object> Hosts() { var r = new List<object>(); if (local != "") r.Add(local); foreach (var e in seen.Values) { string s = Write(e); if (!r.Contains(s)) r.Add(s); } return r; }

        // ---------- con quién
        /// <summary>Deja solo a los jugadores de la lista: número de lugar y nombre.</summary>
        public void Keep(Dictionary<int, string> on)
        {
            foreach (int id in new List<int>(peers.Keys)) if (!on.TryGetValue(id, out var n) || peers[id].Name != null && peers[id].Name != n) peers.Remove(id);
            foreach (var (id, n) in on) { if (!peers.TryGetValue(id, out var p)) peers[id] = p = new Peer { Since = clock }; p.Name = n; }
        }
        public bool Open(int id) => peers.TryGetValue(id, out var p) && p.To != null;
        /// <summary>Llegó por la sala la llave y las direcciones de otro jugador.</summary>
        public void Hear(int id, string key, IEnumerable<string> hosts, bool ask)
        {
            if (id == Me || id < 0 || id > 3) return; byte[] k; try { k = Convert.FromBase64String(key); } catch (FormatException) { return; } if (k.Length != 16) return;
            if (!peers.TryGetValue(id, out var p)) peers[id] = p = new Peer { Since = clock };
            if (p.Yours == null || !Same(p.Yours, k, 16)) { p.Yours = k; p.Sign?.Dispose(); p.Sign = new HMACSHA256(Join(id < Me ? k : p.Mine, id < Me ? p.Mine : k)); p.To = null; p.Hosts.Clear(); p.Since = clock; }
            foreach (var h in hosts) if (Read(h) is { } e && !p.Hosts.Contains(e)) { if (p.Hosts.Count >= MaxHosts) p.Hosts.RemoveAt(0); p.Hosts.Add(e); p.Next = 0; }
            if (ask) Tell(id, p, false);
        }
        void Tell(int id, Peer p, bool ask) => Signal?.Invoke(id, Convert.ToBase64String(p.Mine), Hosts(), ask);
        static byte[] Join(byte[] a, byte[] b) { var r = new byte[a.Length + b.Length]; a.CopyTo(r, 0); b.CopyTo(r, a.Length); return r; }
        static bool Same(byte[] a, byte[] b, int n) { int d = 0; for (int i = 0; i < n; i++) d |= a[i] ^ b[i]; return d == 0; }

        // ---------- paquetes: marca, tipo, lugar, contenido y firma
        void Post(IPEndPoint to, byte[] b, int n) { foreach (var s in sockets) if (s.AddressFamily == to.AddressFamily) try { s.SendTo(b, 0, n, SocketFlags.None, to); } catch (SocketException) { /* sin ruta a esa dirección */ } }
        void Post(Peer p, IPEndPoint to, byte type, byte[] body)
        {
            var b = new byte[3 + body.Length + Mac]; b[0] = Magic; b[1] = type; b[2] = (byte)Me; body.CopyTo(b, 3); Array.Copy(p.Sign.ComputeHash(b, 0, 3 + body.Length), 0, b, 3 + body.Length, Mac); Post(to, b, b.Length);
        }
        public void Send(int id, double[] a)
        {
            if (!peers.TryGetValue(id, out var p) || p.To == null) return; var b = new byte[a.Length * 4]; for (int i = 0; i < a.Length; i++) BitConverter.TryWriteBytes(new Span<byte>(b, i * 4, 4), (float)a[i]); Post(p, p.To, State, b);
        }
        void Take(int n, IPEndPoint from)
        {
            if (n >= 20 && buf[0] == 1 && buf[1] == 1) { Mapped(n); return; }
            if (n < 3 + Mac || buf[0] != Magic || !peers.TryGetValue(buf[2], out var p) || p.Sign == null) return; int len = n - 3 - Mac;
            var tag = p.Sign.ComputeHash(buf, 0, n - Mac); int d = 0; for (int i = 0; i < Mac; i++) d |= tag[i] ^ buf[n - Mac + i]; if (d != 0) return;
            if (buf[1] == Ping && len == 8)
            {
                // Puede llegar desde una dirección que el otro no conocía: también se intenta ahí.
                var q = new byte[8]; Array.Copy(buf, 3, q, 0, 8); Post(p, from, Pong, q); if (p.To == null && !p.Hosts.Contains(from) && p.Hosts.Count < MaxHosts) { p.Hosts.Add(from); p.Next = 0; }
            }
            else if (buf[1] == Pong && len == 8)
            {
                ulong q = BitConverter.ToUInt64(buf, 3); if (q == 0 || q != p.Nonce && q != p.Before) return; p.Heard = clock; if (p.To == null) { p.To = from; news = true; }
            }
            else if (buf[1] == State && len % 4 == 0 && len <= 128) { if (p.To != null) p.Heard = clock; var a = new double[len / 4]; for (int i = 0; i < a.Length; i++) a[i] = BitConverter.ToSingle(buf, 3 + i * 4); Heard?.Invoke(buf[2], a); }
        }

        // ---------- dirección pública
        void Ask()
        {
            var q = new byte[20]; q[1] = 1; q[4] = 0x21; q[5] = 0x12; q[6] = 0xA4; q[7] = 0x42; tx.CopyTo(q, 8); foreach (var s in servers) if (!(tries > 2 && seen.ContainsKey(s.AddressFamily) && !s.Equals(First(s.AddressFamily)))) Post(s, q, 20);
        }
        IPEndPoint First(AddressFamily f) => servers.Find(s => s.AddressFamily == f);
        void Mapped(int n)
        {
            for (int i = 0; i < 12; i++) if (buf[8 + i] != tx[i]) return;
            for (int i = 20; i + 4 <= n;)
            {
                int type = buf[i] << 8 | buf[i + 1], len = buf[i + 2] << 8 | buf[i + 3]; if (i + 4 + len > n) return;
                if (type == 0x20 && (len == 8 || len == 20))
                {
                    int port = (buf[i + 6] << 8 | buf[i + 7]) ^ 0x2112; var a = new byte[len - 4]; for (int j = 0; j < a.Length; j++) a[j] = (byte)(buf[i + 8 + j] ^ buf[4 + j]); var ip = new IPAddress(a); var e = new IPEndPoint(ip, port);
                    if (!seen.TryGetValue(ip.AddressFamily, out var old) || !old.Equals(e)) { seen[ip.AddressFamily] = e; Again(); } return;
                }
                i += 4 + (len + 3 & ~3);
            }
        }
        // Cambió una dirección: hay que contarla a quien todavía no tiene conexión.
        public void Announce() { foreach (var p in peers.Values) if (p.To == null) p.Ask = 0; }
        void Again() { foreach (var p in peers.Values) if (p.To == null) p.Ask = Math.Min(p.Ask, clock + .15); }

        public void Update(double t)
        {
            clock = t;
            if (lookup is { IsCompleted: true }) { servers.AddRange(lookup.Result); lookup = null; nextStun = 0; }
            if (t >= nextLocal) { nextLocal = t + 5; string s = Local(); if (s != local) { local = s; seen.Clear(); tries = 0; nextStun = 0; Again(); } }
            if (t >= nextStun && lookup == null) { if (servers.Count == 0) { lookup = Lookup(); nextStun = t + 5; } else { Ask(); nextStun = t + (++tries < 5 ? .5 : 15); } }
            foreach (var s in sockets)
                for (int k = 0; k < 256; k++)
                    try { if (s.Available <= 0) break; EndPoint from = new IPEndPoint(s.AddressFamily == AddressFamily.InterNetwork ? IPAddress.Any : IPAddress.IPv6Any, 0); int n = s.ReceiveFrom(buf, ref from); Take(n, (IPEndPoint)from); } catch (SocketException) { break; }
            foreach (var (id, p) in peers)
            {
                if (p.To != null && t - p.Heard > Lost) { p.To = null; p.Since = t; p.Ask = 0; news = true; }
                if (p.To == null && t >= p.Ask) { p.Ask = t + (t - p.Since < 20 ? 3 : 12); Tell(id, p, true); }
                if (p.Sign == null || t < p.Next) continue; if (t >= p.Fresh) { p.Fresh = t + 1; p.Before = p.Nonce; p.Nonce = BitConverter.ToUInt64(Random(8), 0); } var q = BitConverter.GetBytes(p.Nonce);
                if (p.To != null) { p.Next = t + 1; Post(p, p.To, Ping, q); } else { p.Next = t + (t - p.Since < 20 ? .25 : 2); foreach (var h in p.Hosts) Post(p, h, Ping, q); }
            }
            if (news) { news = false; Changed?.Invoke(); }
        }
        public void Dispose() { foreach (var s in sockets) s.Dispose(); sockets.Clear(); foreach (var p in peers.Values) p.Sign?.Dispose(); peers.Clear(); }
    }
}
