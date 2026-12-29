using System;

namespace Sprint.Core
{
    /// <summary>Funciones numéricas con la misma semántica que las de la web.</summary>
    public static class Num
    {
        public const double G = 9.81, Tau = Math.PI * 2;
        public static double Clamp(double x, double a, double b) => x < a ? a : x > b ? b : x;
        public static double Lerp(double a, double b, double t) => a + (b - a) * t;
        public static double Mod(double a, double b) => ((a % b) + b) % b;
        public static int Mod(int a, int b) => ((a % b) + b) % b;
        public static int Round(double v) => (int)Math.Floor(v + .5);
        public static double Ease(double t) => t * t * (3 - 2 * t);
        public static double Sign(double v) => v > 0 ? 1 : v < 0 ? -1 : 0;
        public static double Hypot(double a, double b) => Math.Sqrt(a * a + b * b);
        /// <summary>Lleva un ángulo a -π..π.</summary>
        public static double Wrap(double a) => Mod(a + Math.PI, Tau) - Math.PI;
    }
}
