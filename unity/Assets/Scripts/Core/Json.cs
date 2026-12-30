using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Sprint.Core
{
    /// <summary>
    /// JSON sin clases fijas: objeto, lista, texto, número, sí/no y nulo. La sala distingue entre nulo y cero
    /// (lugar de salida, tiempos), y JsonUtility no.
    /// </summary>
    public sealed class Json
    {
        public static readonly Json Null = new Json(null);
        public readonly object Raw;
        public Json(object raw) { Raw = raw; }

        public bool IsNull => Raw == null;
        public bool IsNumber => Raw is double;
        public Json this[string k] => Raw is Dictionary<string, object> d && d.TryGetValue(k, out var v) ? new Json(v) : Null;
        public string Text(string or = "") => Raw as string ?? or;
        public double Num(double or = 0) => Raw is double d ? d : or;
        public int Int(int or = 0) => Raw is double d && Math.Abs(d) < int.MaxValue ? (int)d : or;
        public bool Yes => Raw is bool b && b;
        public List<Json> List { get { var r = new List<Json>(); if (Raw is List<object> l) foreach (var v in l) r.Add(new Json(v)); return r; } }

        /// <summary>Lee un texto. Si no es JSON válido, regresa nulo: lo que llega de la red nunca lanza.</summary>
        public static Json Read(string s)
        {
            if (string.IsNullOrEmpty(s)) return Null;
            try { int i = 0; var v = Value(s, ref i, 0); Skip(s, ref i); return i == s.Length ? new Json(v) : Null; }
            catch (FormatException) { return Null; }
        }

        static void Skip(string s, ref int i) { while (i < s.Length && (s[i] == ' ' || s[i] == '\n' || s[i] == '\r' || s[i] == '\t')) i++; }
        static char Peek(string s, int i) => i < s.Length ? s[i] : throw new FormatException();
        static object Word(string s, ref int i, string w, object v) { if (string.CompareOrdinal(s, i, w, 0, w.Length) != 0) throw new FormatException(); i += w.Length; return v; }

        static object Value(string s, ref int i, int depth)
        {
            if (depth > 32) throw new FormatException();
            Skip(s, ref i);
            switch (Peek(s, i))
            {
                case '{':
                {
                    var d = new Dictionary<string, object>(); i++; Skip(s, ref i); if (Peek(s, i) == '}') { i++; return d; }
                    while (true)
                    {
                        Skip(s, ref i); string k = Str(s, ref i); Skip(s, ref i); if (Peek(s, i++) != ':') throw new FormatException();
                        d[k] = Value(s, ref i, depth + 1); Skip(s, ref i); char c = Peek(s, i++); if (c == '}') return d; if (c != ',') throw new FormatException();
                    }
                }
                case '[':
                {
                    var l = new List<object>(); i++; Skip(s, ref i); if (Peek(s, i) == ']') { i++; return l; }
                    while (true) { l.Add(Value(s, ref i, depth + 1)); Skip(s, ref i); char c = Peek(s, i++); if (c == ']') return l; if (c != ',') throw new FormatException(); }
                }
                case '"': return Str(s, ref i);
                case 't': return Word(s, ref i, "true", true);
                case 'f': return Word(s, ref i, "false", false);
                case 'n': return Word(s, ref i, "null", null);
                default:
                {
                    int a = i; while (i < s.Length && "+-.eE0123456789".IndexOf(s[i]) >= 0) i++;
                    if (i == a || !double.TryParse(s.Substring(a, i - a), NumberStyles.Float, CultureInfo.InvariantCulture, out double n) || double.IsInfinity(n)) throw new FormatException();
                    return n;
                }
            }
        }
        static string Str(string s, ref int i)
        {
            if (Peek(s, i++) != '"') throw new FormatException(); var b = new StringBuilder();
            while (true)
            {
                char c = Peek(s, i++); if (c == '"') return b.ToString(); if (c != '\\') { b.Append(c); continue; }
                switch (c = Peek(s, i++))
                {
                    case 'n': b.Append('\n'); break; case 't': b.Append('\t'); break; case 'r': b.Append('\r'); break; case 'b': b.Append('\b'); break; case 'f': b.Append('\f'); break;
                    case 'u': if (i + 4 > s.Length || !int.TryParse(s.Substring(i, 4), NumberStyles.HexNumber, CultureInfo.InvariantCulture, out int u)) throw new FormatException(); b.Append((char)u); i += 4; break;
                    case '"': case '\\': case '/': b.Append(c); break;
                    default: throw new FormatException();
                }
            }
        }

        /// <summary>Objeto a partir de pares: Json.Obj("a", 1, "b", "x").</summary>
        public static Dictionary<string, object> Obj(params object[] kv) { var d = new Dictionary<string, object>(); for (int i = 0; i + 1 < kv.Length; i += 2) d[(string)kv[i]] = kv[i + 1]; return d; }
        public static string Write(object v) { var b = new StringBuilder(); Put(b, v); return b.ToString(); }
        static void Put(StringBuilder b, object v)
        {
            switch (v)
            {
                case null: b.Append("null"); break;
                case Json j: Put(b, j.Raw); break;
                case bool q: b.Append(q ? "true" : "false"); break;
                case string s: Quote(b, s); break;
                case double d: b.Append(double.IsNaN(d) || double.IsInfinity(d) ? "null" : d.ToString("R", CultureInfo.InvariantCulture)); break;
                case int or long: b.Append(((IFormattable)v).ToString(null, CultureInfo.InvariantCulture)); break;
                case IDictionary<string, object> o: { b.Append('{'); bool first = true; foreach (var e in o) { if (!first) b.Append(','); first = false; Quote(b, e.Key); b.Append(':'); Put(b, e.Value); } b.Append('}'); break; }
                case System.Collections.IEnumerable l: { b.Append('['); bool first = true; foreach (var e in l) { if (!first) b.Append(','); first = false; Put(b, e); } b.Append(']'); break; }
                default: throw new ArgumentException("JSON: " + v.GetType());
            }
        }
        static void Quote(StringBuilder b, string s)
        {
            b.Append('"');
            foreach (char c in s) { if (c == '"' || c == '\\') b.Append('\\').Append(c); else if (c < ' ') b.Append("\\u").Append(((int)c).ToString("x4")); else b.Append(c); }
            b.Append('"');
        }
    }
}
