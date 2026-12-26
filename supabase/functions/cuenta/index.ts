// Crea cuentas con usuario y contraseña. Supabase exige un correo, así que se usa uno interno que nadie recibe.
// Entrar no pasa por aquí: el juego inicia sesión directo con Supabase.
import { createClient } from "npm:@supabase/supabase-js@2.121.0";

const ORIGINS = ["https://sprint.jasubip.com", "http://localhost:8000"];
const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
  auth: { persistSession: false, autoRefreshToken: false },
});

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("origin") ?? "";
  const headers = {
    "access-control-allow-origin": ORIGINS.includes(origin) ? origin : ORIGINS[0],
    "access-control-allow-headers": "content-type, apikey, authorization, x-client-info",
    vary: "Origin",
  };
  const say = (status: number, body: unknown) => Response.json(body, { status, headers });
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers });
  if (req.method !== "POST") return say(405, { error: "Método no permitido." });

  const body = await req.json().catch(() => null);
  const name = String(body?.name ?? "").trim(), password = String(body?.password ?? "");
  if (!/^[A-Za-z0-9_]{3,14}$/.test(name)) {
    return say(400, { error: "El usuario lleva de 3 a 14 letras sin acento, números o guion bajo." });
  }
  if (password.length < 8 || new TextEncoder().encode(password).length > 72) {
    return say(400, { error: "La contraseña lleva de 8 a 72 caracteres." });
  }
  // La red se guarda como hash y se borra al día.
  const ip = (req.headers.get("x-forwarded-for") ?? "").split(",")[0].trim();
  const sum = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("sprint:" + ip));
  const hash = Array.from(new Uint8Array(sum), (b) => b.toString(16).padStart(2, "0")).join("");
  const { data: ok, error: limit } = await db.rpc("alta_permitida", { p_ip: hash });
  if (limit) { console.error(limit); return say(500, { error: "No se pudo crear la cuenta. Intenta otra vez." }); }
  if (!ok) return say(429, { error: "Se crearon muchas cuentas hoy desde tu red. Intenta mañana." });

  const { error } = await db.auth.admin.createUser({
    email: name.toLowerCase() + "@usuarios.sprint.jasubip.com",
    password, email_confirm: true, app_metadata: { sprint_name: name },
  });
  if (error?.code === "email_exists") return say(409, { error: "Ese usuario ya existe. Elige otro o entra con tu contraseña." });
  if (error?.code === "weak_password") return say(400, { error: "Esa contraseña es muy fácil de adivinar. Elige otra." });
  if (error) { console.error(error); return say(500, { error: "No se pudo crear la cuenta. Intenta otra vez." }); }
  return say(200, { name });
});
