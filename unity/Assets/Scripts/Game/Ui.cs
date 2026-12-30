using System;
using System.Collections.Generic;
using System.Globalization;
using Sprint.Core;
using UnityEngine;
using UnityEngine.UIElements;

namespace Sprint
{
    // Tamaño de la pantalla. Las capturas automáticas lo reemplazan por el de su imagen.
    public static class View
    {
        public static Vector2Int Fake; public static Rect FakeSafe; public static bool On => Fake.x > 0; public static int Width => On ? Fake.x : Screen.width; public static int Height => On ? Fake.y : Screen.height; public static Rect Safe => On ? FakeSafe : Screen.safeArea; public static float Dpi => Screen.dpi;
    }
    // Piezas de interfaz. Una unidad equivale a un píxel de la web (160 por pulgada).
    public sealed class Ui
    {
        public static readonly Color None = new Color(0, 0, 0, 0);
        // Los cuatro colores del menú los da la temporada: fondo, texto, acción y acento.
        public static Color Ink { get; private set; } = C(18, 19, 24); public static Color Pap { get; private set; } = C(246, 243, 236); public static Color Red { get; private set; } = C(211, 23, 31); public static Color Yel { get; private set; } = C(245, 178, 22);
        public static Color Dim => Light(.72f); public static Color Glass => Dark(.84f); public static Color Soft => Light(.12f); public static Color Dark(float a) => new Color(Ink.r, Ink.g, Ink.b, a); public static Color Light(float a) => new Color(Pap.r, Pap.g, Pap.b, a);
        public static void Paint(PaletteSpec p) { Color Of(string h, Color d) => !string.IsNullOrEmpty(h) && ColorUtility.TryParseHtmlString(h, out var c) ? c : d; Ink = Of(p?.ink, C(18, 19, 24)); Pap = Of(p?.paper, C(246, 243, 236)); Red = Of(p?.action, C(211, 23, 31)); Yel = Of(p?.accent, C(245, 178, 22)); foreach (var t in grads.Values) if (t) { if (Application.isPlaying) UnityEngine.Object.Destroy(t); else UnityEngine.Object.DestroyImmediate(t); } grads.Clear(); }
        public static Color C(int r, int g, int b, float a = 1) => new Color(r / 255f, g / 255f, b / 255f, a);
        public readonly UIDocument Doc; public readonly VisualElement Root; public static float ForceScale; static readonly Dictionary<string, FontDefinition> fonts = new Dictionary<string, FontDefinition>();
        public Ui(UIDocument d) { Doc = d; Fit(); Root = d.rootVisualElement; Root.style.flexGrow = 1; Font(Root, "SemiBold"); Root.style.color = Pap; Root.style.fontSize = 17; Root.pickingMode = PickingMode.Ignore; }
        public float Scale => Doc.panelSettings.scale;
        public void Fit() { float dpi = Application.isMobilePlatform && View.Dpi > 60 ? View.Dpi : 160 * View.Height / 390f, s = ForceScale > 0 ? ForceScale : Mathf.Clamp(dpi / 160, View.Height / 640f, View.Height / 350f); Doc.panelSettings.scaleMode = PanelScaleMode.ConstantPixelSize; Doc.panelSettings.scale = s; }

        public static void Font(VisualElement e, string w) { if (!fonts.TryGetValue(w, out var f)) fonts[w] = f = FontDefinition.FromFont(Resources.Load<Font>("Fonts/SairaCondensed-" + w)); e.style.unityFontDefinition = f; }
        public static VisualElement Box(VisualElement p, Color? bg = null) { var e = new VisualElement { pickingMode = PickingMode.Ignore }; if (bg != null) e.style.backgroundColor = bg.Value; p?.Add(e); return e; }
        public static VisualElement Row(VisualElement p, float gap = 0) { var e = Box(p); e.style.flexDirection = FlexDirection.Row; return e; }
        public static VisualElement Abs(VisualElement e, float? l = null, float? t = null, float? r = null, float? b = null, float? w = null, float? h = null)
        {
            var s = e.style; s.position = Position.Absolute; if (l != null) s.left = l.Value; if (t != null) s.top = t.Value; if (r != null) s.right = r.Value; if (b != null) s.bottom = b.Value; if (w != null) s.width = w.Value; if (h != null) s.height = h.Value; return e;
        }
        public static VisualElement Fill(VisualElement e) => Abs(e, 0, 0, 0, 0);
        public static T Size<T>(T e, float w, float h) where T : VisualElement { if (w > 0) e.style.width = w; if (h > 0) e.style.height = h; e.style.flexShrink = 0; return e; }
        public static T Pad<T>(T e, float v, float h) where T : VisualElement { var s = e.style; s.paddingTop = s.paddingBottom = v; s.paddingLeft = s.paddingRight = h; return e; }
        public static T Margin<T>(T e, float t = 0, float r = 0, float b = 0, float l = 0) where T : VisualElement { var s = e.style; s.marginTop = t; s.marginRight = r; s.marginBottom = b; s.marginLeft = l; return e; }
        public static T Round<T>(T e, float r) where T : VisualElement { var s = e.style; s.borderTopLeftRadius = s.borderTopRightRadius = s.borderBottomLeftRadius = s.borderBottomRightRadius = r; return e; }
        public static T Border<T>(T e, float w, Color c) where T : VisualElement { var s = e.style; s.borderTopWidth = s.borderRightWidth = s.borderBottomWidth = s.borderLeftWidth = w; s.borderTopColor = s.borderRightColor = s.borderBottomColor = s.borderLeftColor = c; return e; }
        public static Label Text(VisualElement p, string t, float size = 17, string weight = "SemiBold", Color? c = null, bool shadow = false)
        {
            var l = new Label(t) { pickingMode = PickingMode.Ignore }; Pad(l, 0, 0); Margin(l); l.style.fontSize = size; l.style.unityTextAlign = TextAnchor.MiddleLeft; Font(l, weight); if (c != null) l.style.color = c.Value; if (shadow) l.style.textShadow = new TextShadow { offset = new Vector2(0, 1), blurRadius = 6, color = new Color(0, 0, 0, .55f) }; p?.Add(l); return l;
        }
        // Título: letra negra, inclinada y en mayúsculas.
        public static Label Big(VisualElement p, string t, float size, Color? c = null, bool shadow = false) { var l = Text(p, t.ToUpper(CultureInfo.GetCultureInfo("es-MX")), size, "Black", c, shadow); l.style.unityFontStyleAndWeight = FontStyle.Italic; return l; }
        public static Button Btn(VisualElement p, Color bg, Action f, string fx = "tap")
        {
            var b = new Button(); b.text = ""; Pad(b, 0, 0); Margin(b); Border(b, 0, None); Round(b, 0); b.style.backgroundColor = bg; b.style.color = Pap; b.style.fontSize = 17; b.style.unityBackgroundImageTintColor = Color.white; b.style.backgroundImage = StyleKeyword.None; b.focusable = true; b.clicked += () => { Controls.Buzz(8, 50); if (fx != "") Sound.Fx(fx); f(); };
            b.RegisterCallback<FocusInEvent>(_ => { if (Game.PadUsed) Border(b, 4, Yel); }); b.RegisterCallback<FocusOutEvent>(_ => Border(b, 0, None)); b.RegisterCallback<PointerDownEvent>(_ => b.style.opacity = .75f, TrickleDown.TrickleDown); b.RegisterCallback<PointerUpEvent>(_ => b.style.opacity = 1, TrickleDown.TrickleDown); b.RegisterCallback<PointerCancelEvent>(_ => b.style.opacity = 1); b.RegisterCallback<PointerLeaveEvent>(_ => b.style.opacity = 1); p?.Add(b); return b;
        }
        // Botón de lista con icono y texto.
        public static Button Bt(VisualElement p, string t, string icon, Action f, Color? bg = null, float size = 18, bool left = false)
        {
            var b = Btn(p, bg ?? Soft, f); var s = b.style; s.minHeight = 48; Pad(b, 6, 18); s.flexDirection = FlexDirection.Row; s.alignItems = Align.Center; s.justifyContent = left ? Justify.FlexStart : Justify.Center; if (icon != "") Margin(Ico(b, icon), 0, 9); Text(b, t, size, "Bold"); return b;
        }
        public static Svg Ico(VisualElement p, string k, float size = 22, float w = 2.4f) { var e = new Svg(Icons.All[k], new Rect(0, 0, 24, 24), w); Size(e, size, size); p?.Add(e); return e; }
        public static Cut Skew(VisualElement p, Color c) { var e = new Cut { Fill = c }; p?.Add(e); return e; }
        public static void Image(VisualElement e, Texture t, BackgroundSizeType fit = BackgroundSizeType.Contain) { if (t is RenderTexture r) e.style.backgroundImage = Background.FromRenderTexture(r); else e.style.backgroundImage = Background.FromTexture2D(t as Texture2D); e.style.backgroundSize = new BackgroundSize(fit); e.style.backgroundRepeat = new BackgroundRepeat(Repeat.NoRepeat, Repeat.NoRepeat); }
        static readonly Dictionary<string, Texture2D> grads = new Dictionary<string, Texture2D>();
        public static VisualElement Gradient(VisualElement p, string key, bool vertical, params (float at, Color c)[] st)
        {
            if (!grads.TryGetValue(key, out var t))
            {
                const int N = 64; t = new Texture2D(vertical ? 1 : N, vertical ? N : 1, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.DontSave };
                for (int i = 0; i < N; i++) { float x = i / (N - 1f); int k = 0; while (k < st.Length - 2 && x > st[k + 1].at) k++; var c = Color.Lerp(st[k].c, st[k + 1].c, Mathf.InverseLerp(st[k].at, st[k + 1].at, x)); t.SetPixel(vertical ? 0 : i, vertical ? N - 1 - i : 0, c); } t.Apply(); grads[key] = t;
            }
            var e = Box(p); e.style.backgroundImage = t; e.style.backgroundSize = new BackgroundSize(Length.Percent(100), Length.Percent(100)); return Fill(e);
        }
    }

    // Paralelogramo de los botones principales.
    public sealed class Cut : VisualElement
    {
        public Color Fill = Ui.Red; public float Slant = 12, Part = 1; public Cut() { pickingMode = PickingMode.Ignore; generateVisualContent += Paint; }
        void Paint(MeshGenerationContext m)
        {
            var r = contentRect; if (r.width < 1) return; var p = m.painter2D; void Quad(Color c, float w) { p.fillColor = c; p.BeginPath(); p.MoveTo(new Vector2(Slant, 0)); p.LineTo(new Vector2(Slant + (r.width - Slant) * w, 0)); p.LineTo(new Vector2((r.width - Slant) * w, r.height)); p.LineTo(new Vector2(0, r.height)); p.ClosePath(); p.Fill(); }
            if (Back.a > 0) Quad(Back, 1); if (Part > .001f) Quad(Fill, Part);
        }
        public Color Back;
    }
    // Trazos SVG con M, L, H, V, A, C y Z.
    public sealed class Svg : VisualElement
    {
        readonly string path; readonly Rect box; float width; public Color? Tint; public bool Solid; public Vector2[] Line; public bool Closed;
        public Svg(string d, Rect view, float w) { path = d; box = view; width = w; pickingMode = PickingMode.Ignore; generateVisualContent += Paint; }
        void Paint(MeshGenerationContext m)
        {
            var r = contentRect; if (r.width < 1 || r.height < 1) return; var p = m.painter2D; float k = Mathf.Min(r.width / box.width, r.height / box.height); var o = new Vector2((r.width - box.width * k) / 2 - box.x * k, (r.height - box.height * k) / 2 - box.y * k);
            p.strokeColor = p.fillColor = Tint ?? resolvedStyle.color; p.lineWidth = width * k; p.lineCap = LineCap.Round; p.lineJoin = LineJoin.Round; p.BeginPath();
            if (Line != null) { for (int i = 0; i < Line.Length; i++) { var q = Line[i] * k + o; if (i == 0) p.MoveTo(q); else p.LineTo(q); } if (Closed) p.ClosePath(); } else Trace(p, k, o); if (Solid) p.Fill(); else p.Stroke();
        }
        void Trace(Painter2D p, float k, Vector2 o)
        {
            int i = 0; char c = 'M'; Vector2 a = Vector2.zero, st = a; string d = path;
            bool More() { while (i < d.Length && (d[i] == ' ' || d[i] == ',')) i++; return i < d.Length && (char.IsDigit(d[i]) || d[i] == '-' || d[i] == '.'); }
            float F() { More(); int s = i; if (d[i] == '-') i++; bool dot = false; while (i < d.Length && (char.IsDigit(d[i]) || d[i] == '.' && !dot)) { if (d[i] == '.') dot = true; i++; } return float.Parse(d.Substring(s, i - s), CultureInfo.InvariantCulture); }
            while (i < d.Length)
            {
                if (!More()) { if (i >= d.Length) break; c = d[i++]; if (c is 'z' or 'Z') { p.ClosePath(); a = st; continue; } }
                bool rel = char.IsLower(c); var b = rel ? a : Vector2.zero; Vector2 V() { float x = F(); return new Vector2(x, F()); }
                switch (char.ToUpper(c))
                {
                    case 'M': a = st = b + V(); p.MoveTo(a * k + o); c = rel ? 'l' : 'L'; break;
                    case 'L': a = b + V(); p.LineTo(a * k + o); break;
                    case 'H': a.x = b.x + F(); p.LineTo(a * k + o); break;
                    case 'V': a.y = b.y + F(); p.LineTo(a * k + o); break;
                    case 'C': { var q = b + V(); var w = b + V(); a = b + V(); p.BezierCurveTo(q * k + o, w * k + o, a * k + o); break; }
                    case 'A':
                    {
                        float r = F(); F(); F(); bool big = F() > 0, sw = F() > 0; var e = b + V(); var h = (e - a) / 2; float hd = h.magnitude; r = Mathf.Max(r, hd); var mid = (a + e) / 2; float q = Mathf.Sqrt(Mathf.Max(0, r * r - hd * hd)); var nrm = new Vector2(-h.y, h.x) / Mathf.Max(hd, 1e-4f); var ct = mid + nrm * (big != sw ? q : -q) * -1;
                        if (big != sw) ct = mid + nrm * q; else ct = mid - nrm * q; float t0 = Mathf.Atan2(a.y - ct.y, a.x - ct.x), t1 = Mathf.Atan2(e.y - ct.y, e.x - ct.x); if (sw && t1 < t0) t1 += Mathf.PI * 2; if (!sw && t1 > t0) t1 -= Mathf.PI * 2;
                        for (int n = 1; n <= 16; n++) { float t = Mathf.Lerp(t0, t1, n / 16f); p.LineTo((ct + new Vector2(Mathf.Cos(t), Mathf.Sin(t)) * r) * k + o); } a = e; break;
                    }
                    default: return;
                }
            }
        }
    }
    static class Icons
    {
        static string Circle(float x, float y, float r) => FormattableString.Invariant($"M{x - r} {y}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0");
        public static readonly Dictionary<string, string> All = new Dictionary<string, string>
        {
            ["next"] = "M9 4l8 8-8 8", ["team"] = Circle(9, 8, 3.5f) + "M2.5 20a6.5 6.5 0 0 1 13 0M16 4.8a3.5 3.5 0 0 1 0 6.4M18.5 14.500a6.5 6.5 0 0 1 3 5.5", ["send"] = "M12 15V3M7.5 7L12 2.5L16.5 7M5 12v8.5h14V12", ["x"] = "M5 5l14 14M19 5L5 19", ["play"] = "M7 4l12 8-12 8z", ["redo"] = "M5 5v5h5M5.5 10a7.5 7.5 0 1 1 -.6 5", ["exit"] = "M10 4H4v16h6M14 8l4 4-4 4M8 12h10", ["ctl"] = "M3 8h18v9H3zM7 11v3M5.5 12.5h3M16 12.5h.01", ["car"] = "M3 16v-3l2.5-1.5L8 8h7l3.5 3.5L21 13v3zM7.5 16v1.5M16.5 16v1.5",
            ["set"] = "M4 6h9M19 6h1M4 12h1M11 12h9M4 18h7M17 18h3" + Circle(16, 6, 2.4f) + Circle(8, 12, 2.4f) + Circle(14, 18, 2.4f), ["cam"] = "M3 7h12v10H3zM15 11l6-3v8l-6-3", ["pause"] = "M8 4v16M16 4v16", ["left"] = "M11 5l-7 7 7 7M20 5l-7 7 7 7", ["right"] = "M13 5l7 7-7 7M4 5l7 7-7 7", ["up"] = "M5 15l7-7 7 7", ["down"] = "M5 9l7 7 7-7", ["hb"] = "M4 20h13M8 20l2-5M9 15l9-10 2 2-9 9z", ["cl"] = "M14 5l-7 7 7 7", ["cr"] = "M10 5l7 7-7 7",
        };
        public const string Gas = "M4 13l14-9 14 9M4 25l14-9 14 9M4 37l14-9 14 9", Brake = "M3 4h30M3 11h30M3 18h30";
    }
}
