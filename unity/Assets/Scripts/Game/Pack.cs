using System;
using System.Collections.Generic;
using System.Text;
using Sprint.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace Sprint
{
    // Archivos .bytes que escriben tools/unity/export-world.mjs y export-cars.mjs: 'SPR1', JSON y datos crudos.
    [Serializable] public class MeshEntry
    {
        public string kind, tex; public int f, v, i, vo, io; public bool wide, cast, recv; public float[] lo, hi, p; public int id = -1; public float far; public int n, no; public int[] ex; public float[] cells;
        public Bounds Box { get { var b = new Bounds(); b.SetMinMax(new Vector3(lo[0], lo[1], lo[2]), new Vector3(hi[0], hi[1], hi[2])); return b; } }
        public float P(int k) => p != null && k < p.Length ? p[k] : 0;
    }
    [Serializable] public class Stand { public float x, y, w; }
    [Serializable] public class NodeEntry { public string name; public float[] pos; public int from, count; }
    [Serializable] public class WingEntry { public string name; public float[] pos, tilt; }
    [Serializable] public class WheelEntry { public string k; public float r; }
    [Serializable] public class JetEntry { public float[] at, half; }
    [Serializable] public class AirEntry { public float[] color, tips; public float metal, rough, coat, reach; public JetEntry[] jets; }
    [Serializable] public class PackHead
    {
        public string track, name, weather; public float[] sun, light, fogA, fogB, runA, runB, kerbA, kerbB, holo, sh; public float power, envPower, haze, thick, water, skyTop; public int cover, envSize, envMips; public bool snow, solidHolo;
        public Stand[] stands; public int[] env; public MeshEntry[] meshes; public NodeEntry[] nodes; public WingEntry[] wing; public WheelEntry[] wheels; public AirEntry air;
    }

    public sealed class Pack
    {
        public readonly PackHead Head; public readonly byte[] Raw; public readonly int Base;
        public Pack(byte[] raw)
        {
            if (raw.Length < 8 || raw[0] != 'S' || raw[1] != 'P' || raw[2] != 'R' || raw[3] != '1') throw new Exception("El archivo no es SPR1");
            Raw = raw; int n = BitConverter.ToInt32(raw, 4); Base = 8 + n; Head = JsonUtility.FromJson<PackHead>(Encoding.UTF8.GetString(raw, 8, n));
        }
        public static Pack Load(string path)
        {
            var t = Resources.Load<TextAsset>(path); if (!t) throw new Exception("Falta " + path);
            var p = new Pack(t.bytes); Resources.UnloadAsset(t); return p;
        }
        public Mesh Mesh(MeshEntry e, bool car = false, bool keep = false)
        {
            var d = new List<VertexAttributeDescriptor> { new VertexAttributeDescriptor(VertexAttribute.Position), new VertexAttributeDescriptor(VertexAttribute.Normal, VertexAttributeFormat.SNorm8, 4) };
            if (car)
            {
                d.Add(new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4));
                d.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm8, 4)); d.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.UNorm8, 4));
            }
            else
            {
                if ((e.f & 2) != 0) d.Add(new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4));
                if ((e.f & 1) != 0) d.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.Float32, 2));
                if ((e.f & 4) != 0) d.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.Float32, 2));
                if ((e.f & 8) != 0) d.Add(new VertexAttributeDescriptor(VertexAttribute.TexCoord2, VertexAttributeFormat.UNorm8, 4));
            }
            int stride = 0; foreach (var a in d) stride += a.dimension * (a.format == VertexAttributeFormat.Float32 ? 4 : 1);
            const MeshUpdateFlags F = MeshUpdateFlags.DontValidateIndices | MeshUpdateFlags.DontRecalculateBounds | MeshUpdateFlags.DontNotifyMeshUsers;
            var m = new Mesh { name = e.kind, hideFlags = HideFlags.DontSave }; m.SetVertexBufferParams(e.v, d.ToArray()); m.SetVertexBufferData(Raw, Base + e.vo, 0, e.v * stride, 0, F);
            m.SetIndexBufferParams(e.i, e.wide ? IndexFormat.UInt32 : IndexFormat.UInt16);
            if (e.wide) { var ix = new uint[e.i]; Buffer.BlockCopy(Raw, Base + e.io, ix, 0, e.i * 4); m.SetIndexBufferData(ix, 0, 0, e.i, F); }
            else { var ix = new ushort[e.i]; Buffer.BlockCopy(Raw, Base + e.io, ix, 0, e.i * 2); m.SetIndexBufferData(ix, 0, 0, e.i, F); }
            m.subMeshCount = 1; m.SetSubMesh(0, new SubMeshDescriptor(0, e.i) { bounds = e.Box, vertexCount = e.v }, F); m.bounds = e.Box; m.UploadMeshData(!keep); return m;
        }
        public float[] Floats(int at, int n) { var r = new float[n]; Buffer.BlockCopy(Raw, Base + at, r, 0, n * 4); return r; }
        public Matrix4x4[] Matrices(MeshEntry e)
        {
            var f = Floats(e.no, e.n * 12); var r = new Matrix4x4[e.n];
            for (int i = 0; i < e.n; i++) { int o = i * 12; var m = Matrix4x4.identity; for (int y = 0; y < 3; y++) for (int x = 0; x < 4; x++) m[y, x] = f[o + y * 4 + x]; r[i] = m; }
            return r;
        }
        public Vector4[] Vectors(int at, int n) { var f = Floats(at, n * 4); var r = new Vector4[n]; for (int i = 0; i < n; i++) r[i] = new Vector4(f[i * 4], f[i * 4 + 1], f[i * 4 + 2], f[i * 4 + 3]); return r; }
        public static Vector3 V3(float[] a, int o = 0) => new Vector3(a[o], a[o + 1], a[o + 2]);
        public static Vector4 V4(float[] a, float w = 0) => new Vector4(a[0], a[1], a[2], w);
    }
}
