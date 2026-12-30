using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.Networking;

namespace Sprint
{
    // Una temporada publicada: web/season.json, que escribe tools/unity/content.mjs.
    [Serializable] public class SeasonFile { public string key = "", url = "", sha256 = ""; public long size, raw; public bool gz; }
    [Serializable] public class SeasonInfo
    {
        public string content = "", name = "", minApp = ""; public SeasonFile[] files;
        static readonly Regex Key = new Regex("^(Audio|Cars|Data|Garage|Textures|Tracks|Ui|Wraps)/[A-Za-z0-9_-]{1,60}$"), Sha = new Regex("^[0-9a-f]{64}$");
        public const long Max = 400L << 20;
        /// <summary>Lee y revisa el archivo. Null si no sirve: los nombres y tamaños llegan de internet.</summary>
        public static SeasonInfo Read(string json)
        {
            SeasonInfo s; try { s = JsonUtility.FromJson<SeasonInfo>(json); } catch (ArgumentException) { return null; }
            if (s == null || !Version.TryParse(s.content, out _) || !Version.TryParse(s.minApp, out _)) return null; s.files ??= new SeasonFile[0]; long all = 0; var seen = new HashSet<string>();
            foreach (var f in s.files)
            {
                if (f.key == null || !Key.IsMatch(f.key) || !seen.Add(f.key) || f.sha256 == null || !Sha.IsMatch(f.sha256) || f.size <= 0 || f.raw <= 0 || f.size > Max || f.raw > Max || !Uri.TryCreate(f.url, UriKind.Absolute, out var u)) return null;
                if (u.Scheme != "https" && !(Debug.isDebugBuild && u.Scheme == "http")) return null; if ((all += f.raw) > Max) return null;
            }
            return s;
        }
    }

    /// <summary>
    /// De dónde salen autos, pistas, fotos, texturas, sonidos y datos: primero de la temporada descargada y, si no está ahí, del APK.
    /// Los archivos se guardan por su sha256, así que una temporada nueva solo baja lo que cambió y nunca toca la que está en uso.
    /// </summary>
    public static class Content
    {
        const string Tries = "content.tries", Bad = "content.bad"; const int Limit = 4;
        public static string Root => Path.Combine(Application.persistentDataPath, "content"); static string Active => Path.Combine(Root, "active.json"); static string Fresh => Path.Combine(Root, "active.new");
        public static string PathOf(string sha) => Path.Combine(Root, sha);
        /// <summary>Temporada descargada en uso, o null si manda el APK.</summary>
        public static SeasonInfo Season { get; private set; }
        static readonly Dictionary<string, SeasonFile> files = new Dictionary<string, SeasonFile>(); static readonly Dictionary<string, UnityEngine.Object> made = new Dictionary<string, UnityEngine.Object>(); static readonly HashSet<string> songs = new HashSet<string>();

        /// <summary>Al abrir la app, antes de leer cualquier dato.</summary>
        /// <param name="shipped">Versión del contenido que trae el APK. Si es igual o mayor, lo descargado ya no hace falta.</param>
        public static void Boot(string shipped)
        {
            Close(); if (!File.Exists(Active) && File.Exists(Fresh)) File.Move(Fresh, Active); var s = Load(Active); if (s == null) return; if (!Updates.Newer(s.content, shipped) || Updates.Newer(s.minApp, Application.version)) { Discard(); return; }
            // Si la app se cerró varias veces seguidas sin llegar al menú, la culpa puede ser de lo descargado.
            int n = PlayerPrefs.GetInt(Tries, 0); if (n >= Limit) { Reject(s.content); return; } PlayerPrefs.SetInt(Tries, n + 1); PlayerPrefs.Save(); Season = s; foreach (var f in s.files) files[f.key] = f; Sweep();
        }
        /// <summary>La app llegó al menú: esta temporada abre bien.</summary>
        public static void Settled() { if (PlayerPrefs.GetInt(Tries, 0) == 0) return; PlayerPrefs.SetInt(Tries, 0); PlayerPrefs.Save(); }
        /// <summary>Descarta la temporada en uso y no la vuelve a bajar.</summary>
        public static void Reject(string version = null) { version ??= Season?.content; if (version != null) { Debug.LogWarning("Temporada descartada: " + version); PlayerPrefs.SetString(Bad, version); } PlayerPrefs.SetInt(Tries, 0); PlayerPrefs.Save(); Discard(); }
        public static bool Rejected(string version) => PlayerPrefs.GetString(Bad, "") == version;
        /// <summary>Vuelve a lo que trae el APK.</summary>
        public static void Discard() { Close(); foreach (var p in new[] { Active, Fresh }) if (File.Exists(p)) File.Delete(p); }
        /// <summary>Deja la temporada lista para la próxima vez que cargue el juego. Sus archivos ya están completos y revisados.</summary>
        public static void Use(string json) { Directory.CreateDirectory(Root); File.WriteAllText(Fresh, json); if (File.Exists(Active)) File.Delete(Active); File.Move(Fresh, Active); }

        static SeasonInfo Load(string path)
        {
            if (!File.Exists(path)) return null; SeasonInfo s; try { s = SeasonInfo.Read(File.ReadAllText(path)); } catch (IOException) { return null; }
            if (s != null) foreach (var f in s.files) if (!Have(f)) return null; return s;
        }
        public static bool Have(SeasonFile f) { var i = new FileInfo(PathOf(f.sha256)); return i.Exists && i.Length == f.raw; }
        // Borra lo que ya no usa ninguna temporada, salvo si hay una descarga a medias.
        static void Sweep()
        {
            if (File.Exists(Path.Combine(Root, "next.json"))) return; var keep = new HashSet<string>(); foreach (var f in files.Values) keep.Add(f.sha256);
            try { foreach (var p in Directory.GetFiles(Root)) { string n = Path.GetFileName(p); if (n != "active.json" && !keep.Contains(n)) File.Delete(p); } } catch (IOException e) { Debug.LogWarning(e.Message); }
        }
        /// <summary>Olvida lo descargado en memoria, sin borrar nada: después de esto solo se lee el APK.</summary>
        public static void Close() { Season = null; files.Clear(); songs.Clear(); Forget(""); }
        /// <summary>Suelta la memoria de lo creado desde archivos con ese prefijo.</summary>
        public static void Forget(string prefix) { foreach (var k in new List<string>(made.Keys)) if (k.StartsWith(prefix, StringComparison.Ordinal)) { if (made[k]) { if (Application.isPlaying) UnityEngine.Object.Destroy(made[k]); else UnityEngine.Object.DestroyImmediate(made[k]); } made.Remove(k); } }

        // ---------- lectura
        static byte[] Saved(string key) { if (!files.TryGetValue(key, out var f)) return null; try { return File.ReadAllBytes(PathOf(f.sha256)); } catch (IOException e) { Debug.LogWarning($"No se pudo leer {key}: {e.Message}"); return null; } }
        public static byte[] Bytes(string key)
        {
            var b = Saved(key); if (b != null) return b; var t = Resources.Load<TextAsset>(key); if (!t) throw new Exception("Falta " + key); b = t.bytes; Resources.UnloadAsset(t); return b;
        }
        public static string Text(string key) { var b = Bytes(key); int o = b.Length > 2 && b[0] == 0xEF && b[1] == 0xBB && b[2] == 0xBF ? 3 : 0; return Encoding.UTF8.GetString(b, o, b.Length - o); }
        public static Texture2D Image(string key)
        {
            if (made.TryGetValue(key, out var o) && o) return (Texture2D)o; var b = Saved(key); if (b == null) return Resources.Load<Texture2D>(key); var t = Picture(key, b); if (!t) return Resources.Load<Texture2D>(key); made[key] = t; return t;
        }
        public static AudioClip Clip(string key)
        {
            if (made.TryGetValue(key, out var o) && o) return (AudioClip)o; var b = Saved(key); if (b == null) return Resources.Load<AudioClip>(key); var c = Wave(key, b); if (!c) return Resources.Load<AudioClip>(key); made[key] = c; return c;
        }

        // Las mismas reglas que Editor/Import.cs para las texturas del APK.
        public static Texture2D Picture(string key, byte[] b)
        {
            string n = key.Substring(key.IndexOf('/') + 1); bool flat = key.StartsWith("Garage/") || key.StartsWith("Ui/"), sky = n.EndsWith("-sky"), raw = n is "noise" or "asphalt_n" or "lut" || key.StartsWith("Garage/") && (n.EndsWith("-k") || n.EndsWith("-w")), tile = n is "noise" or "asphalt" or "asphalt_n" or "grass" or "concrete" or "fence" or "grain" or "ads";
            var t = new Texture2D(2, 2, TextureFormat.RGBA32, !flat, raw || sky) { name = key, wrapMode = tile ? TextureWrapMode.Repeat : TextureWrapMode.Clamp, filterMode = n == "lut" ? FilterMode.Bilinear : FilterMode.Trilinear, anisoLevel = tile ? 6 : 2, hideFlags = HideFlags.DontSave };
            if (!t.LoadImage(b)) { Debug.LogWarning("Imagen dañada: " + key); if (Application.isPlaying) UnityEngine.Object.Destroy(t); else UnityEngine.Object.DestroyImmediate(t); return null; }
            if (sky) t.wrapModeU = TextureWrapMode.Repeat; if (n != "lut" && t.width % 4 == 0 && t.height % 4 == 0) t.Compress(true); t.Apply(false, true); return t;
        }
        /// <summary>WAV de 16 bits. Null si es otra cosa.</summary>
        public static AudioClip Wave(string key, byte[] b)
        {
            if (b.Length < 44 || Encoding.ASCII.GetString(b, 0, 4) != "RIFF" || Encoding.ASCII.GetString(b, 8, 4) != "WAVE") return null; int ch = 0, hz = 0;
            for (long i = 12; i + 8 <= b.Length;)
            {
                string id = Encoding.ASCII.GetString(b, (int)i, 4); long n = BitConverter.ToUInt32(b, (int)i + 4), at = i + 8;
                if (id == "fmt " && at + 16 <= b.Length) { ch = BitConverter.ToInt16(b, (int)at + 2); hz = BitConverter.ToInt32(b, (int)at + 4); if (BitConverter.ToInt16(b, (int)at + 14) != 16) return null; }
                if (id == "data") { if (ch is not (1 or 2) || hz is < 8000 or > 96000) return null; int len = (int)(Math.Min(n, b.Length - at) / 2 / ch) * ch; if (len == 0) return null; var a = new float[len]; for (int k = 0; k < len; k++) a[k] = BitConverter.ToInt16(b, (int)at + k * 2) / 32768f; var c = AudioClip.Create(key, len / ch, ch, hz, false); c.SetData(a, 0); return c; }
                i = at + n + (n & 1);
            }
            return null;
        }
        /// <summary>La música en OGG o MP3 se abre aparte, sin detener el juego. Mientras tanto, Waiting es verdadero.</summary>
        public static bool Waiting(string key) => songs.Contains(key);
        public static IEnumerator Songs()
        {
            var list = new List<(string key, string path, AudioType type)>(); var h = new byte[4];
            foreach (var f in files.Values) { if (!f.key.StartsWith("Audio/")) continue; string p = PathOf(f.sha256); try { using var s = File.OpenRead(p); if (s.Read(h, 0, 4) < 4) continue; } catch (IOException) { continue; } var type = h[0] == 'O' && h[1] == 'g' ? AudioType.OGGVORBIS : h[0] == 'I' && h[1] == 'D' || h[0] == 0xFF && (h[1] & 0xE0) == 0xE0 ? AudioType.MPEG : AudioType.UNKNOWN; if (type != AudioType.UNKNOWN) { list.Add((f.key, p, type)); songs.Add(f.key); } }
            foreach (var (key, path, type) in list)
            {
                using var q = UnityWebRequestMultimedia.GetAudioClip(new Uri(path).AbsoluteUri, type); ((DownloadHandlerAudioClip)q.downloadHandler).compressed = true; yield return q.SendWebRequest(); if (!songs.Remove(key)) yield break;
                if (q.result == UnityWebRequest.Result.Success) { var c = DownloadHandlerAudioClip.GetContent(q); if (c) { c.name = key; made[key] = c; } } else Debug.LogWarning($"No se pudo abrir {key}: {q.error}");
            }
        }
    }
}
