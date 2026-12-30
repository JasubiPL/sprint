using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using NUnit.Framework;
using Sprint;
using Sprint.Core;
using UnityEngine;
using UnityEngine.TestTools;

// Temporadas: qué se acepta de internet, qué manda sobre qué y qué pasa cuando algo llega mal.
public sealed class ContentTests
{
    const string Shipped = "1.0.0"; string mine;
    static string Sha(byte[] b) { using var h = SHA256.Create(); return BitConverter.ToString(h.ComputeHash(b)).Replace("-", "").ToLowerInvariant(); }
    static SeasonFile Entry(string key, byte[] b, string url = "https://x.test/a") => new SeasonFile { key = key, url = url, sha256 = Sha(b), size = b.Length, raw = b.Length };
    static string Plan(string content, params SeasonFile[] f) => JsonUtility.ToJson(new SeasonInfo { content = content, name = "Prueba", minApp = "1.0.0", files = f });
    static SeasonFile Put(string key, byte[] b) { Directory.CreateDirectory(Content.Root); var f = Entry(key, b); File.WriteAllBytes(Content.PathOf(f.sha256), b); return f; }

    // Lo que hubiera en esta computadora se aparta y se regresa.
    [SetUp] public void Before() { mine = Content.Root + ".mine"; if (Directory.Exists(Content.Root)) Directory.Move(Content.Root, mine); PlayerPrefs.DeleteKey("content.tries"); PlayerPrefs.DeleteKey("content.bad"); Content.Close(); Season.Boot(Shipped); }
    [TearDown] public void After() { Content.Discard(); if (Directory.Exists(Content.Root)) Directory.Delete(Content.Root, true); if (Directory.Exists(mine)) Directory.Move(mine, Content.Root); PlayerPrefs.DeleteKey("content.tries"); PlayerPrefs.DeleteKey("content.bad"); Catalog.Load(); }

    [Test] public void ElApkTraeTodoLoQueNecesita() { Catalog.Load(); Assert.That(Catalog.Cars.Length, Is.EqualTo(11)); Assert.That(Catalog.Courses.All(c => c.text != "")); Assert.That(Catalog.Cars.All(c => c.ship != "" && c.tone > 0 && c.color2 != "")); Assert.That(Catalog.Colors("f458")[0], Is.EqualTo(Catalog.Stock("f458"))); Assert.That(Catalog.Colors("f458").Distinct().Count(), Is.EqualTo(Catalog.Colors("f458").Count)); }

    [TestCase("../../fuera")] [TestCase("Scripts/Game")] [TestCase("Cars/../x")] [TestCase("")]
    public void NoAceptaNombresRaros(string key) => Assert.That(SeasonInfo.Read(Plan("1.0.1", Entry(key, new byte[] { 1 }))), Is.Null);
    [Test] public void NoAceptaArchivosSinRevisar()
    {
        var b = new byte[] { 1 }; Assert.That(SeasonInfo.Read("<html>404</html>"), Is.Null); Assert.That(SeasonInfo.Read(""), Is.Null); Assert.That(SeasonInfo.Read("{}"), Is.Null); Assert.That(SeasonInfo.Read(Plan("nueva")), Is.Null); Assert.That(SeasonInfo.Read(Plan("1.0.1", Entry("Ui/a", b, "file:///etc/passwd"))), Is.Null);
        var f = Entry("Ui/a", b); Assert.That(SeasonInfo.Read(Plan("1.0.1", f)), Is.Not.Null); Assert.That(SeasonInfo.Read(Plan("1.0.1", f, f)), Is.Null, "repetido"); f.sha256 = "../" + f.sha256.Substring(3); Assert.That(SeasonInfo.Read(Plan("1.0.1", f)), Is.Null); f = Entry("Ui/a", b); f.raw = SeasonInfo.Max + 1; Assert.That(SeasonInfo.Read(Plan("1.0.1", f)), Is.Null);
    }

    [Test] public void LoDescargadoMandaSobreElApk()
    {
        string cars = Content.Text("Data/cars"); var b = Encoding.UTF8.GetBytes("{\"items\":[{\"id\":\"nuevo\",\"name\":\"Auto nuevo\",\"color\":\"#112233\"}]}"); Content.Use(Plan("1.0.1", Put("Data/cars", b))); Assert.That(Content.Text("Data/cars"), Is.EqualTo(cars), "no cambia a media sesión");
        Content.Boot(Shipped); Assert.That(Content.Season.content, Is.EqualTo("1.0.1")); Catalog.Load(); Assert.That(Catalog.Cars.Single().id, Is.EqualTo("nuevo")); Assert.That(Catalog.Courses.Length, Is.EqualTo(6), "lo demás sale del APK"); Content.Discard(); Assert.That(Content.Text("Data/cars"), Is.EqualTo(cars));
    }
    [Test] public void UnApkMasNuevoRetiraLaTemporada() { Content.Use(Plan("1.0.1", Put("Ui/a", new byte[] { 1 }))); Content.Boot("1.0.1"); Assert.That(Content.Season, Is.Null); Content.Boot(Shipped); Assert.That(Content.Season, Is.Null); }
    [Test] public void SiFaltaUnArchivoNoSeUsaNada() { var f = Put("Ui/a", new byte[] { 1, 2 }); Content.Use(Plan("1.0.1", f)); File.Delete(Content.PathOf(f.sha256)); Content.Boot(Shipped); Assert.That(Content.Season, Is.Null); }
    [Test] public void SiSeCortoAlActivarLaRecupera() { Content.Use(Plan("1.0.1", Put("Ui/a", new byte[] { 1 }))); File.Move(Path.Combine(Content.Root, "active.json"), Path.Combine(Content.Root, "active.new")); for (int i = 0; i < 2; i++) { Content.Boot(Shipped); Assert.That(Content.Season, Is.Not.Null); } }
    [Test] public void UnaTemporadaQueCierraLaAppSeDescarta()
    {
        Content.Use(Plan("1.0.1", Put("Ui/a", new byte[] { 1 }))); for (int i = 0; i < 4; i++) { Content.Boot(Shipped); Assert.That(Content.Season, Is.Not.Null); } LogAssert.Expect(LogType.Warning, "Temporada descartada: 1.0.1"); Content.Boot(Shipped); Assert.That(Content.Season, Is.Null); Season.Boot(Shipped); Season.Read(Plan("1.0.1")); Assert.That(Season.State, Is.EqualTo(Season.Step.None), "no la vuelve a bajar"); Season.Read(Plan("1.0.2", Entry("Ui/a", new byte[] { 1 }))); Assert.That(Season.State, Is.EqualTo(Season.Step.Ask));
    }
    [Test] public void SiAbreBienNoCuentaIntentos() { Content.Use(Plan("1.0.1", Put("Ui/a", new byte[] { 1 }))); for (int i = 0; i < 9; i++) { Content.Boot(Shipped); Assert.That(Content.Season, Is.Not.Null); Content.Settled(); } }
    [Test] public void BorraLoQueYaNadieUsa() { var old = Put("Ui/a", new byte[] { 1 }); var now = Put("Ui/a", new byte[] { 2 }); Content.Use(Plan("1.0.2", now)); Content.Boot(Shipped); Assert.That(File.Exists(Content.PathOf(old.sha256)), Is.False); Assert.That(File.Exists(Content.PathOf(now.sha256))); }

    [Test] public void SoloPideLoQueFalta() { var a = Put("Ui/a", new byte[] { 1 }); var b = Entry("Ui/b", new byte[2 << 20]); Season.Read(Plan("1.0.1", a, b)); Assert.That(Season.Left, Is.EqualTo(b.size)); Assert.That(Season.Megas, Is.EqualTo("2.0 MB")); }
    [Test] public void SiPideOtroApkNoBajaNada() { Season.Read(JsonUtility.ToJson(new SeasonInfo { content = "9.0.0", minApp = "99.0.0", files = new SeasonFile[0] })); Assert.That(Season.State, Is.EqualTo(Season.Step.None)); }
    [Test] public void VolverAlContenidoDelApkRetiraLaTemporada() { Content.Use(Plan("1.0.1", Put("Ui/a", new byte[] { 1 }))); Content.Boot(Shipped); Season.Boot(Shipped); Season.Read(Plan(Shipped)); Assert.That(Season.State, Is.EqualTo(Season.Step.Ready)); Content.Boot(Shipped); Assert.That(Content.Season, Is.Null); }

    [Test] public void CompruebaCadaArchivo()
    {
        Directory.CreateDirectory(Content.Root); var b = Encoding.UTF8.GetBytes(new string('x', 5000)); byte[] z; using (var m = new MemoryStream()) { using (var g = new GZipStream(m, CompressionMode.Compress)) g.Write(b, 0, b.Length); z = m.ToArray(); }
        bool Try(byte[] sent, Action<SeasonFile> edit = null) { var f = Entry("Ui/a", b); f.gz = true; f.size = z.Length; edit?.Invoke(f); string p = Path.Combine(Content.Root, "a.part"), to = Path.Combine(Content.Root, "a"); File.Delete(to); File.WriteAllBytes(p, sent); bool ok = Season.Settle(p, to, f); Assert.That(File.Exists(to), Is.EqualTo(ok)); Assert.That(File.Exists(p), Is.False); Assert.That(File.Exists(to + ".tmp"), Is.False); if (ok) CollectionAssert.AreEqual(b, File.ReadAllBytes(to)); return ok; }
        LogAssert.ignoreFailingMessages = true; Assert.That(Try(z)); Assert.That(Try(b, f => f.gz = false)); Assert.That(Try(z, f => f.raw = 100), Is.False, "más grande de lo anunciado"); Assert.That(Try(z, f => f.sha256 = new string('0', 64)), Is.False); Assert.That(Try(z.Take(z.Length / 2).ToArray()), Is.False, "cortado"); Assert.That(Try(b), Is.False, "no es gzip");
    }

    [Test] public void AbreImagenesYSonidos()
    {
        var t = new Texture2D(8, 4); var png = t.EncodeToPNG(); UnityEngine.Object.DestroyImmediate(t); Assert.That(Content.Picture("Ui/a", png).width, Is.EqualTo(8)); LogAssert.ignoreFailingMessages = true; Assert.That(Content.Picture("Ui/a", new byte[] { 1, 2, 3 }), Is.Null); LogAssert.ignoreFailingMessages = false;
        var wav = File.ReadAllBytes(Path.Combine(Application.dataPath, "Resources/Audio/bov.wav")); var c = Content.Wave("Audio/bov", wav); Assert.That(c.frequency, Is.EqualTo(32000)); Assert.That(c.length, Is.EqualTo(Resources.Load<AudioClip>("Audio/bov").length).Within(.01)); Assert.That(Content.Wave("x", new byte[60]), Is.Null); Assert.That(Content.Wave("x", wav.Take(50).ToArray()), Is.Not.Null.Or.Null);
    }
    [Test] public void UnaPistaDeTierraPuedeVenirEnLosDatos() { var c = new CourseSpec { id = "nueva", name = "Nueva", laps = 3, grip = .9, points = new[] { (500.0, 0.0, 90.0), (-300, 0, 90), (-300, 400, 90), (500, 400, 90) }.Select(p => new Corner { x = p.Item1, y = p.Item2, r = p.Item3 }).ToArray() }; var t = new Track(c); Assert.That(t.Air, Is.Null); Assert.That(t.Length, Is.InRange(2150, 2350)); Assert.That(t.Grip, Is.EqualTo(.9)); }
}
