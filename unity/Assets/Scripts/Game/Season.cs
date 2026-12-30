using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Networking;

namespace Sprint
{
    /// <summary>Busca, baja y revisa la temporada publicada. Sin internet, o si algo falla, el juego sigue con la que tiene.</summary>
    public static class Season
    {
        public static string Feed = "https://sprint.jasubip.com/season.json";
        public enum Step { None, Ask, Loading, Ready, Failed }
        public static Step State { get; private set; }
        /// <summary>Temporada publicada que falta en este equipo.</summary>
        public static SeasonInfo Next { get; private set; }
        public static string Name => Next == null ? "" : string.IsNullOrEmpty(Next.name) ? "Contenido " + Next.content : Next.name;
        public static long Left { get; private set; } public static float Part => total > 0 ? Mathf.Clamp01((float)(got + now) / total) : 0; public static string Megas => Math.Max(.1, Left / 1048576.0).ToString(Left < 10 << 20 ? "0.0" : "0", System.Globalization.CultureInfo.InvariantCulture) + " MB";
        /// <summary>El aviso de datos móviles o de temporada lista sale una vez por apertura.</summary>
        public static bool Told; static long total, got, now; static string json = "", shipped = "0.0.0"; static float asked = -1e9f; static bool busy;
        /// <summary>Detiene la descarga en carrera, para no quitarle velocidad al juego.</summary>
        public static Func<bool> Hold;
        static string Plan => Path.Combine(Content.Root, "next.json");

        /// <summary>Al cargar el juego. Una descarga ya completa quedó activada.</summary>
        public static void Boot(string version) { shipped = version; if (State == Step.Ready || Next != null && Next.content == Content.Season?.content) Clear(); }
        static void Clear() { State = Step.None; Next = null; Left = 0; json = ""; asked = -1e9f; Told = false; }

        /// <summary>Pregunta al sitio. No repite antes de diez minutos.</summary>
        public static IEnumerator Check(bool force = false)
        {
            if (busy || State is Step.Loading or Step.Ready || !force && Time.realtimeSinceStartup - asked < 600) yield break; busy = true;
            using var q = UnityWebRequest.Get(Feed); q.timeout = 8; yield return q.SendWebRequest(); busy = false; if (q.result != UnityWebRequest.Result.Success) yield break; asked = Time.realtimeSinceStartup; Read(q.downloadHandler.text);
        }
        public static void Read(string text)
        {
            var s = SeasonInfo.Read(text); if (s == null || State is Step.Loading or Step.Ready) return; string mine = Content.Season?.content ?? shipped;
            // Si piden otra versión de la app, avisa Updates. Publicar otra vez el contenido del APK retira la temporada descargada.
            if (Updates.Newer(s.minApp, Application.version) || s.content == mine || Content.Rejected(s.content)) { Next = null; State = Step.None; return; } if (!Updates.Newer(s.content, shipped)) { if (Content.Season != null && s.content == shipped) { Next = s; json = text; Left = 0; Finish(true); } return; }
            Next = s; json = text; Left = 0; foreach (var f in s.files) if (!Content.Have(f)) Left += f.size; State = Step.Ask;
        }
        static void Finish(bool drop = false) { if (drop) Content.Discard(); else Content.Use(json); if (File.Exists(Plan)) File.Delete(Plan); State = Step.Ready; Told = false; }

        public static IEnumerator Download()
        {
            if (Next == null || State is Step.Loading or Step.Ready) yield break; State = Step.Loading; total = Left; got = now = 0; var s = Next; Directory.CreateDirectory(Content.Root); File.WriteAllText(Plan, json);
            foreach (var f in s.files)
            {
                if (Content.Have(f)) continue; bool ok = false;
                for (int n = 0; n < 3 && !ok; n++)
                {
                    if (n > 0) yield return new WaitForSecondsRealtime(n * 2); while (Hold != null && Hold()) yield return null; string final = Content.PathOf(f.sha256), part = final + ".part"; bool big = false;
                    using (var q = new UnityWebRequest(f.url, "GET", new DownloadHandlerFile(part) { removeFileOnAbort = true }, null))
                    {
                        var op = q.SendWebRequest(); ulong last = 0; float still = 0;
                        while (!op.isDone) { yield return null; now = (long)q.downloadedBytes; if (now > f.size) { big = true; q.Abort(); break; } still = q.downloadedBytes == last ? still + Time.unscaledDeltaTime : 0; last = q.downloadedBytes; if (still > 25) { q.Abort(); break; } }
                        if (big || q.result != UnityWebRequest.Result.Success) { now = 0; Debug.LogWarning($"No bajó {f.key}: {(big ? "pesa más de lo anunciado" : q.error)}"); if (big) break; continue; }
                    }
                    // Descomprimir y comprobar toma décimas de segundo: va en otro hilo, donde Unity no deja pedir rutas.
                    var t = Task.Run(() => Settle(part, final, f)); while (!t.IsCompleted) yield return null; ok = !t.IsFaulted && t.Result; if (!ok) { now = 0; Debug.LogWarning($"{f.key} llegó dañado {t.Exception?.InnerException?.Message}"); }
                }
                if (!ok) { Left = 0; foreach (var g in s.files) if (!Content.Have(g)) Left += g.size; State = Step.Failed; Told = false; yield break; } got += f.size; now = 0;
            }
            try { Finish(); } catch (IOException e) { Debug.LogWarning(e.Message); State = Step.Failed; Told = false; }
        }
        /// <summary>Deja el archivo en su lugar solo si su contenido es exactamente el anunciado.</summary>
        public static bool Settle(string part, string final, SeasonFile f)
        {
            string tmp = final + ".tmp"; bool ok = false;
            try
            {
                using (var hash = SHA256.Create())
                {
                    using (var file = File.OpenRead(part)) using (Stream src = f.gz ? new GZipStream(file, CompressionMode.Decompress) : file) using (var dst = File.Create(tmp))
                    {
                        var b = new byte[1 << 16]; long all = 0; int n; while ((n = src.Read(b, 0, b.Length)) > 0) { if ((all += n) > f.raw) return false; hash.TransformBlock(b, 0, n, null, 0); dst.Write(b, 0, n); }
                        hash.TransformFinalBlock(b, 0, 0); ok = all == f.raw && BitConverter.ToString(hash.Hash).Replace("-", "").ToLowerInvariant() == f.sha256;
                    }
                }
                if (ok) { if (File.Exists(final)) File.Delete(final); File.Move(tmp, final); } return ok;
            }
            catch (Exception e) when (e is InvalidDataException or IOException) { Debug.LogWarning(e.Message); return false; }   // cortado, dañado o sin espacio
            finally { if (File.Exists(part)) File.Delete(part); if (File.Exists(tmp)) File.Delete(tmp); }
        }
    }
}
