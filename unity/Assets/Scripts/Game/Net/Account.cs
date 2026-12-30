using System;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using Sprint.Core;
using UnityEngine;
using UnityEngine.Networking;

namespace Sprint
{
    /// <summary>Lo que se le dice al jugador cuando algo de la cuenta falla.</summary>
    public sealed class AccountError : Exception { public AccountError(string m) : base(m) { } }

    /// <summary>
    /// Cuenta de Sprint: usuario y contraseña, sin correo. Supabase exige un correo; se usa uno interno que nadie recibe.
    /// Port de web/js/account.js.
    /// </summary>
    public sealed class Account
    {
        // La dirección y la llave son públicas: lo que protege los datos son los permisos de la base.
        public static string Url = "https://tpavkwmccvppaatenzvk.supabase.co";
        public const string Key = "sb_publishable_Ejbk2PqVorGVpYGHpDLCEw_TSrbiVQK", Off = "No hay conexión con el servidor. Revisa tu internet.";
        public const int Min = 8; public static readonly Regex Valid = new Regex("^[A-Za-z0-9_]{3,14}$");
        const string Slot = "sprint.auth";

        [Serializable] sealed class Saved { public string name = "", refresh = ""; }
        public string Name { get; private set; } = ""; public bool In => Name != "";
        /// <summary>Permiso vigente. Dura una hora; Fresh lo renueva antes de que venza.</summary>
        public string Token { get; private set; } = "";
        string refresh = ""; DateTime until; Task<bool> renewing; readonly bool keep; int turn;

        /// <param name="keep">Recordar la sesión en este equipo.</param>
        public Account(bool keep = true)
        {
            this.keep = keep; if (!keep) return;
            try { var s = JsonUtility.FromJson<Saved>(PlayerPrefs.GetString(Slot, "{}")); if (s != null && !string.IsNullOrEmpty(s.refresh)) { Name = s.name; refresh = s.refresh; } } catch (ArgumentException) { }
        }

        public readonly struct Reply { public readonly long Status; public readonly Json Body; public Reply(long s, Json b) { Status = s; Body = b; } public bool Ok => Status >= 200 && Status < 300; }
        /// <summary>Status 0: no hubo respuesta.</summary>
        public static Task<Reply> Post(string path, object body, string token = null)
        {
            var q = new UnityWebRequest(Url + path, "POST") { uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(Json.Write(body))), downloadHandler = new DownloadHandlerBuffer(), timeout = 10 };
            q.SetRequestHeader("content-type", "application/json"); q.SetRequestHeader("apikey", Key); if (!string.IsNullOrEmpty(token)) q.SetRequestHeader("authorization", "Bearer " + token);
            var done = new TaskCompletionSource<Reply>();
            q.SendWebRequest().completed += _ => { if (Debug.isDebugBuild && q.result == UnityWebRequest.Result.ConnectionError) Debug.Log($"SPRINT sin conexión: {q.url} {q.error}"); var r = new Reply(q.result == UnityWebRequest.Result.ConnectionError ? 0 : q.responseCode, Json.Read(q.downloadHandler.text)); q.Dispose(); done.TrySetResult(r); };
            return done.Task;
        }

        /// <summary>Entra con una cuenta, o primero la crea.</summary>
        public async Task Open(bool create, string name, string password)
        {
            name = (name ?? "").Trim(); password ??= "";
            if (!Valid.IsMatch(name)) throw new AccountError("El usuario lleva de 3 a 14 letras sin acento, números o guion bajo.");
            if (password.Length < Min) throw new AccountError($"La contraseña lleva al menos {Min} caracteres.");
            if (create)
            {
                var c = await Post("/functions/v1/cuenta", Json.Obj("name", name, "password", password));
                if (c.Status == 0) throw new AccountError(Off); if (!c.Ok) throw new AccountError(c.Body["error"].Text("No se pudo crear la cuenta. Intenta otra vez."));
            }
            var r = await Post("/auth/v1/token?grant_type=password", Json.Obj("email", name.ToLowerInvariant() + "@usuarios.sprint.jasubip.com", "password", password));
            if (r.Status == 0) throw new AccountError(Off);
            if (!r.Ok || !Take(r.Body)) throw new AccountError(r.Body["error_code"].Text() == "invalid_credentials" ? "Usuario o contraseña incorrectos." : r.Status == 429 ? "Demasiados intentos. Espera unos minutos." : "No se pudo entrar. Intenta otra vez.");
        }
        bool Take(Json b)
        {
            string t = b["access_token"].Text(), f = b["refresh_token"].Text(), n = b["user"]["app_metadata"]["sprint_name"].Text(); if (t == "" || f == "" || n == "") return false;
            Token = t; refresh = f; Name = n; until = DateTime.UtcNow.AddSeconds(b["expires_in"].Num(3600)); turn++; Store(); return true;
        }
        void Store() { if (!keep) return; if (refresh == "") PlayerPrefs.DeleteKey(Slot); else PlayerPrefs.SetString(Slot, JsonUtility.ToJson(new Saved { name = Name, refresh = refresh })); PlayerPrefs.Save(); }

        /// <summary>Deja el permiso listo para usarse. Falso si no hay internet; si la sesión ya no sirve, In queda en falso.</summary>
        public Task<bool> Fresh(bool force = false)
        {
            if (!In) return Task.FromResult(false);
            if (!force && Token != "" && until > DateTime.UtcNow.AddSeconds(90)) return Task.FromResult(true);
            // Un solo intento a la vez: el permiso de renovación solo sirve una vez.
            return renewing is { IsCompleted: false } ? renewing : renewing = Renew();
        }
        async Task<bool> Renew()
        {
            int mine = turn; var r = await Post("/auth/v1/token?grant_type=refresh_token", Json.Obj("refresh_token", refresh));
            if (mine != turn) return In;                             // entró o salió mientras tanto
            if (r.Ok && Take(r.Body)) return true;
            if (r.Status is 400 or 401 or 403) Forget();
            return false;
        }
        void Forget() { Name = Token = refresh = ""; turn++; Store(); }
        public void Close() { string t = Token; Forget(); if (t != "") _ = Post("/auth/v1/logout?scope=local", Json.Obj(), t); }

        /// <summary>Llama a una función de la base. Si el permiso venció, lo renueva y repite una vez.</summary>
        public async Task<Reply> Rpc(string fn, object args)
        {
            if (!await Fresh()) return new Reply(In ? 0 : 401, Json.Null);
            var r = await Post("/rest/v1/rpc/" + fn, args, Token); if (r.Status != 401) return r;
            if (!await Fresh(true)) return new Reply(In ? 0 : 401, Json.Null);
            return await Post("/rest/v1/rpc/" + fn, args, Token);
        }
    }
}
