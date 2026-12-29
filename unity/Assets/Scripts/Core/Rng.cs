namespace Sprint.Core
{
    /// <summary>Azar repetible. Mismo generador que tools/unity/export-data.mjs.</summary>
    public sealed class Rng
    {
        long seed;
        public Rng(long seed) { this.seed = seed % 2147483647; if (this.seed <= 0) this.seed += 2147483646; }
        public double Next() { seed = seed * 16807 % 2147483647; return seed / 2147483647.0; }
    }
}
