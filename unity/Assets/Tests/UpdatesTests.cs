using NUnit.Framework;
using Sprint;

public sealed class UpdatesTests
{
    [TestCase("1.0.2", "1.0.1", true)] [TestCase("1.10.0", "1.9.9", true)] [TestCase("1.0.1", "1.0.1", false)] [TestCase("1.0.0", "1.0.1", false)] [TestCase("", "1.0.1", false)] [TestCase(null, "1.0.1", false)] [TestCase("nueva", "1.0.1", false)]
    public void ComparaVersiones(string site, string mine, bool newer) => Assert.That(Updates.Newer(site, mine), Is.EqualTo(newer));

    [TestCase("{\"version\":\"99.0.0\"}", "99.0.0")] [TestCase("{\"version\":\"0.0.1\"}", null)] [TestCase("{}", null)] [TestCase("<html>404</html>", null)] [TestCase("", null)]
    public void LeeElArchivoDelSitio(string json, string latest) { Updates.Read(json); Assert.That(Updates.Latest, Is.EqualTo(latest)); }
}
