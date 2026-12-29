using Sprint.Core;
using UnityEngine;

namespace Sprint
{
    // Cámaras de carrera. Port de camera(), chase() y chaseAir() en web/js/main.js.
    public sealed class Rig
    {
        public readonly Camera Cam; public int Mode; public float Shake; bool init; float yaw, gam, air, fin; Vector3 pos;
        public Rig(Camera c) { Cam = c; c.nearClipPlane = .12f; c.farClipPlane = 2400; }
        public void Cut() => init = false;
        public void Reset() { init = false; air = fin = 0; Shake = 0; }
        static float C(float x, float a, float b) => Mathf.Clamp(x, a, b);
        // Posición y mira en metros de la pista (x, altura, y).
        void Look(CarBody b, float px, float h, float py, float tx, float th, float ty, float fov, float roll = 0)
        {
            var t = Cam.transform; var p = new Vector3(px, h + (float)b.Track.Elevation(px, py), py); var q = new Vector3(tx, th + (float)b.Track.Elevation(tx, ty), ty);
            t.position = p; t.rotation = Quaternion.LookRotation(q - p) * Quaternion.Euler(0, 0, roll * Mathf.Rad2Deg); Cam.fieldOfView = Cam.aspect < 1 ? Mathf.Min(88, fov * 1.28f) : Cam.aspect < 1.4f ? fov * 1.08f : fov;
        }
        public void Intro(CarModel m, CarBody pole, float t, float dt)
        {
            var b = m.Body;
            if (t < 2.6f) { float k = t / 2.6f; Look(b, -52 + k * 20, 6.5f - k * 2, 7, 30, 1.2f, -2, 46); }
            else if (t < 4.9f) { float k = (t - 2.6f) / 2.3f, x = (float)pole.X, y = (float)pole.Y, q = x - 4.6f + k * 13; Look(b, q, 1, y + (y > 0 ? 5.2f : -5.2f), q + 3.4f, .6f, y, 44); }
            else { float k = Mathf.Clamp01((t - 4.9f) / 1.8f), e = k * k * (3 - 2 * k); Chase(m, 0, 2.3f * (1 - e)); }
        }
        public void Finish(CarModel m, float dt)
        {
            var b = m.Body; var P = m.At; fin += dt; float a = fin * .35f + P.H + 2.2f, r = b.Air ? 11 : 6.6f; var want = new Vector3(P.X + Mathf.Cos(a) * r, 1.5f + P.Z, P.Y + Mathf.Sin(a) * r);
            if (!init) { pos = Cam.transform.position; pos.y -= (float)b.Track.Elevation(pos.x, pos.z); init = true; }
            pos = Vector3.Lerp(pos, want, 1 - Mathf.Exp(-dt * 3)); if (!b.Air) { var q = Keep(b, pos.x, pos.z, .8); pos.x = q.x; pos.z = q.y; } Look(b, pos.x, pos.y, pos.z, P.X, .7f + P.Z, P.Y, 46);
        }
        static Vector2 Keep(CarBody b, float x, float y, double m) { var t = b.Track; var d = t.Project(x, y); if (System.Math.Abs(d.D) <= t.Wall - m) return new Vector2(x, y); var (u, v) = t.Point(d.S, System.Math.Sign(d.D) * (t.Wall - m)); return new Vector2((float)u, (float)v); }
        public void Chase(CarModel m, float dt, float extra = 0)
        {
            var b = m.Body; var P = m.At; fin = 0; air = Mathf.Clamp01(air + (b.Air ? dt : -dt) * 1.5f);
            if (b.Air || b.Z > 1.2) { if (!init) { yaw = (float)b.H; gam = (float)b.Gam; air = 1; init = true; } Fly(m, dt); return; }
            gam = 0; float v = (float)b.Speed, H = P.H, x = P.X, y = P.Y, now = Time.time;
            if (Mode >= 2)
            {
                float f = Mode == 2 ? .95f : 2.35f, pt = (float)b.PitchA, h = (Mode == 2 ? 1.24f : .6f) - pt * f, j = Shake * .02f * Mathf.Sin(now * 90) + (b.Surface == 1 ? .012f * Mathf.Sin(now * 120) : 0), c0 = Mathf.Cos(H), s0 = Mathf.Sin(H);
                Look(b, x + c0 * f, h + j, y + s0 * f, x + c0 * 30, h - .9f - pt * 24 + j, y + s0 * 30, Mathf.Lerp(62, 76, Mathf.Clamp01(v / 85)), (float)b.Roll * .5f); return;
            }
            float slip = v > 5 ? Mathf.Atan2((float)b.Vy, (float)b.Vx) : 0, want = H + C(slip, -.6f, .6f) * .55f; if (!init || dt == 0) { yaw = want; init = true; }
            yaw += (float)Num.Wrap(want - yaw) * (1 - Mathf.Exp(-dt * 7.5f)); bool far = Mode == 1; float k = Mathf.Clamp01(v / 85), r = (far ? 7.6f : 5.35f) + (float)b.Ax * .028f + k * .7f + air * 4, hh = far ? 2.75f : 1.78f, a = yaw + extra, sh = k * k * .012f + Shake * .05f + (b.Surface == 1 ? .02f : b.Surface == 2 ? .008f : 0);
            var q = Keep(b, x - Mathf.Cos(a) * r, y - Mathf.Sin(a) * r, .45);
            Look(b, q.x + Mathf.Sin(now * 27) * sh, hh + Mathf.Sin(now * 31) * sh, q.y - Mathf.Cos(now * 23) * sh, x + Mathf.Cos(yaw) * 3.2f, far ? .9f : .86f, y + Mathf.Sin(yaw) * 3.2f, Mathf.Lerp(54, 72, k * k * .55f + k * .45f), C((float)b.Ay * -.0011f, -.03f, .03f));
            if (air > 0) Cam.transform.position += Vector3.up * (air * .9f + (float)b.Z);
        }
        void Fly(CarModel m, float dt)
        {
            var b = m.Body; var P = m.At; float v = (float)b.Speed, k = Mathf.Clamp01((v - 40) / 60);
            if (Mode > 1 && b.Form > .6)
            {
                float f = Mode == 2 ? -.1f : 3.2f, h = Mode == 2 ? 1.75f : 1; var R = m.Root.transform; Vector3 p = R.TransformPoint(0, h, f), q = R.TransformPoint(0, h - .6f, f + 30); Look(b, p.x, p.y, p.z, q.x, q.y, q.z, Mathf.Lerp(66, 80, k), P.Bank * .75f); return;
            }
            yaw += (float)Num.Wrap(P.H - yaw) * (1 - Mathf.Exp(-dt * 5.5f)); gam += (P.Gam - gam) * (1 - Mathf.Exp(-dt * 4)); bool far = Mode == 1; float bo = b.BoostT > 0 ? 1 : 0, r = Mathf.Lerp(5.4f, (far ? 14.5f : 10.2f) + k * 1.6f + bo, air), hh = Mathf.Lerp(1.78f, far ? 4.2f : 2.9f, air), n = Time.time, sh = k * k * .016f + Shake * .05f, cg = Mathf.Cos(gam), sg = Mathf.Sin(gam);
            Look(b, P.X - Mathf.Cos(yaw) * r * cg + Mathf.Sin(n * 27) * sh, Mathf.Max(P.Z + hh - sg * r * .85f, (float)b.Track.Course.floor + 1.2f) + Mathf.Sin(n * 31) * sh, P.Y - Mathf.Sin(yaw) * r * cg, P.X + Mathf.Cos(yaw) * 9, P.Z + 1.1f + sg * 9, P.Y + Mathf.Sin(yaw) * 9, Mathf.Lerp(60, 76, k) + bo * 4, P.Bank * .24f * air);
        }
    }
}
