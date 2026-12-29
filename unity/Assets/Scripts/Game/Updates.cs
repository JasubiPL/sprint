using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Networking;

namespace Sprint
{
    /// <summary>Pregunta al sitio si hay un APK más nuevo. Sin internet, o si algo falla, el juego sigue igual y no avisa.</summary>
    public static class Updates
    {
        // La dirección de descarga va fija aquí: el archivo del sitio solo dice qué versión hay.
        public const string Feed = "https://sprint.jasubip.com/version.json", Apk = "https://sprint.jasubip.com/sprint.apk";
        [Serializable] sealed class Info { public string version = ""; }

        /// <summary>Versión nueva disponible, o null.</summary>
        public static string Latest { get; private set; }
        /// <summary>El aviso sale una vez por cada vez que se abre el juego.</summary>
        public static bool Told;

        public static IEnumerator Check()
        {
            using var q = UnityWebRequest.Get(Feed); q.timeout = 8; yield return q.SendWebRequest();
            if (q.result == UnityWebRequest.Result.Success) Read(q.downloadHandler.text);
        }
        public static void Read(string json)
        {
            Info i; try { i = JsonUtility.FromJson<Info>(json); } catch (ArgumentException) { return; }
            Latest = i != null && Newer(i.version, Application.version) ? i.version : null;
        }
        public static bool Newer(string a, string b) => Version.TryParse(a, out var x) && Version.TryParse(b, out var y) && x > y;
        public static void Download() => Application.OpenURL(Apk);
    }
}
