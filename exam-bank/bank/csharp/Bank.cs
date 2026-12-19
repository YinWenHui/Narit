// Bank batch 3 / T7 C#: B7.1-B7.5 worked solutions with self-tests.  Run: dotnet run   (needs .NET 8 SDK)
using System.Globalization;
using System.Diagnostics;

// ---------- B7.1 streaming stats: Welford + ring buffer rolling z-score ----------
public sealed class RollingZ
{
    readonly double[] buf; int n, head; double mean, m2;          // Welford over the window
    public RollingZ(int window) => buf = new double[window];
    public int Count => n;
    public double Mean => mean;
    public double Std => n > 1 ? Math.Sqrt(m2 / (n - 1)) : 0;
    public (double z, bool alarm) Push(double x, double k = 4.0)
    {
        double z = n > 2 && Std > 0 ? (x - mean) / Std : 0;        // score BEFORE adding x (causal)
        bool alarm = Math.Abs(z) > k;
        if (!alarm) Add(x);                                       // do not learn from alarms
        return (z, alarm);
    }
    void Add(double x)
    {
        if (n == buf.Length) { double old = buf[head]; double mOld = mean; mean -= (old - mean) / (n - 1); m2 -= (old - mOld) * (old - mean); n--; }
        buf[head] = x; head = (head + 1) % buf.Length; n++;
        double d = x - mean; mean += d / n; m2 += d * (x - mean);
    }
}

// ---------- B7.2 LINQ on events ----------
public record Ev(DateTime T, string Pid, double E);

// ---------- B7.3 bit fields of a 16-bit status word ----------
// layout (ASSUMED): bits15-14 mode (0 off,1 standby,2 science,3 safe) | bit13 heater | bits12-8 error code | bits7-0 temp (signed, 0.5 C/LSB)
public readonly record struct Status(int Mode, bool Heater, int Error, double TempC)
{
    public static Status Decode(ushort w) => new((w >> 14) & 0x3, ((w >> 13) & 1) == 1, (w >> 8) & 0x1F, (sbyte)(w & 0xFF) * 0.5);
    public ushort Encode() => (ushort)(((Mode & 3) << 14) | ((Heater ? 1 : 0) << 13) | ((Error & 0x1F) << 8) | (byte)(sbyte)Math.Round(TempC / 0.5));
}

// ---------- B7.5 interface + polymorphism: pluggable detectors ----------
public interface IDetector { string Name { get; } bool Check(double x); }
public sealed class LimitDetector(double lo, double hi) : IDetector { public string Name => $"limit[{lo},{hi}]"; public bool Check(double x) => x < lo || x > hi; }
public sealed class JumpDetector(double maxStep) : IDetector
{
    double? prev; public string Name => $"jump>{maxStep}";
    public bool Check(double x) { bool a = prev.HasValue && Math.Abs(x - prev.Value) > maxStep; prev = x; return a; }
}

public static class Program
{
    static void Assert(bool c, string m) { if (!c) throw new Exception("ASSERT " + m); }

    // B7.4 robust CSV: invariant culture, skip bad rows, count them
    public static (List<(DateTime t, double v)> rows, int bad) ParseCsv(string text)
    {
        var rows = new List<(DateTime, double)>(); int bad = 0;
        foreach (var line in text.Split('\n').Skip(1))
        {
            if (string.IsNullOrWhiteSpace(line)) continue;
            var p = line.Trim().Split(',');
            if (p.Length < 2 || !DateTime.TryParse(p[0], CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal | DateTimeStyles.AssumeUniversal, out var t)
                || !double.TryParse(p[1], NumberStyles.Float, CultureInfo.InvariantCulture, out var v) || double.IsNaN(v)) { bad++; continue; }
            rows.Add((t, v));
        }
        return (rows, bad);
    }

    public static void Main()
    {
        var sw = Stopwatch.StartNew();
        // B7.1
        var rz = new RollingZ(60); var rnd = new Random(1); int firstAlarm = -1; var kept = new List<double>();
        for (int i = 0; i < 600; i++)
        {
            double x = 20 + Math.Sqrt(-2 * Math.Log(1 - rnd.NextDouble())) * Math.Cos(2 * Math.PI * rnd.NextDouble()) * 0.3 + (i == 400 ? 5 : 0);
            var (z, a) = rz.Push(x); if (a && firstAlarm < 0) firstAlarm = i; if (!a) kept.Add(x);
        }
        var last = kept.Skip(kept.Count - 60).ToList(); double mu = last.Average();
        double sdExact = Math.Sqrt(last.Sum(v => (v - mu) * (v - mu)) / 59);
        Console.WriteLine($"B7.1 check vs exact window: mean {mu:F6} std {sdExact:F6}");
        Assert(Math.Abs(sdExact - rz.Std) < 1e-9 && Math.Abs(mu - rz.Mean) < 1e-9, "B7.1 Welford window");
        Console.WriteLine($"B7.1 first alarm at {firstAlarm}, window mean {rz.Mean:F3} std {rz.Std:F3} n {rz.Count}");
        Assert(firstAlarm == 400, "B7.1");

        // B7.2
        var t0 = new DateTime(2027, 3, 1, 10, 0, 0, DateTimeKind.Utc); var pids = new[] { "p", "alpha", "e" };
        var evs = Enumerable.Range(0, 500).Select(i => new Ev(t0.AddSeconds(rnd.Next(0, 600)), pids[rnd.Next(3)], rnd.NextDouble() * 100)).ToList();
        var perMin = evs.Where(e => e.E >= 10)
            .GroupBy(e => new { Min = new DateTime(e.T.Ticks - e.T.Ticks % TimeSpan.TicksPerMinute, DateTimeKind.Utc), e.Pid })
            .Select(g => new { g.Key.Min, g.Key.Pid, N = g.Count(), MeanE = g.Average(e => e.E) })
            .OrderByDescending(r => r.N).ThenBy(r => r.Min).Take(3).ToList();
        foreach (var r in perMin) Console.WriteLine($"B7.2 {r.Min:HH:mm} {r.Pid,-5} n={r.N} meanE={r.MeanE:F1}");
        Assert(perMin.Count == 3 && perMin[0].N >= perMin[2].N, "B7.2");

        // B7.3
        var s = Status.Decode(0xA5F6);                       // 10 1 00101 11110110
        Console.WriteLine($"B7.3 0xA5F6 -> {s}  re-encode 0x{s.Encode():X4}");
        Assert(s.Mode == 2 && s.Heater && s.Error == 5 && s.TempC == -5.0 && s.Encode() == 0xA5F6, "B7.3");

        // B7.4
        var csv = "time,temp\n2027-03-01T10:00:00Z,21.5\n2027-03-01T10:00:01Z,---\nbad line\n2027-03-01T10:00:02Z,21.7\n2027-03-01T10:00:03Z,NaN\n";
        var (rows, bad) = ParseCsv(csv); Console.WriteLine($"B7.4 parsed {rows.Count} rows, rejected {bad}; last {rows[^1].t:O} {rows[^1].v}");
        Assert(rows.Count == 2 && bad == 3, "B7.4");

        // B7.5
        IDetector[] dets = { new LimitDetector(-10, 30), new JumpDetector(3) };
        double[] series = { 20, 21, 25, 31, 22 };
        var hits = series.Select((x, i) => (i, names: dets.Where(d => d.Check(x)).Select(d => d.Name).ToList())).Where(h => h.names.Count > 0).ToList();
        foreach (var h in hits) Console.WriteLine($"B7.5 t={h.i}: {string.Join(", ", h.names)}");
        Assert(hits.Count == 3 && hits[1].names.Count == 2, "B7.5");
        Console.WriteLine($"ALL C# BANK TESTS PASS in {sw.ElapsedMilliseconds} ms");
    }
}
