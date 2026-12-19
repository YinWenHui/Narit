// B6 C# coding tasks (.NET 6+). Same tasks as python/tasks.py. Run tests: dotnet run   (Program.cs = self-tests)
using System.Collections.Concurrent;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace CodingTasks;

public static class T
{
    // T01 sliding window
    public static double[] MovingAverage(double[] x, int w)
    {
        if (w <= 0 || w > x.Length) throw new ArgumentException("bad window");
        var o = new double[x.Length - w + 1]; double s = 0;
        for (int i = 0; i < w; i++) s += x[i];
        o[0] = s / w;
        for (int i = w; i < x.Length; i++) { s += x[i] - x[i - w]; o[i - w + 1] = s / w; }
        return o;
    }
    public static List<double> SlidingMax(double[] x, int w)
    {
        var dq = new LinkedList<int>(); var o = new List<double>();
        for (int i = 0; i < x.Length; i++)
        {
            while (dq.Count > 0 && x[dq.Last.Value] <= x[i]) dq.RemoveLast();
            dq.AddLast(i);
            if (dq.First.Value <= i - w) dq.RemoveFirst();
            if (i >= w - 1) o.Add(x[dq.First.Value]);
        }
        return o;
    }

    // T02 merge k sorted streams (PriorityQueue, .NET 6+)
    public static List<(double t, string p)> MergeStreams(params List<(double t, string p)>[] s)
    {
        var pq = new PriorityQueue<(int k, int i), double>(); var o = new List<(double, string)>();
        for (int k = 0; k < s.Length; k++) if (s[k].Count > 0) pq.Enqueue((k, 0), s[k][0].t);
        while (pq.TryDequeue(out var e, out _))
        {
            o.Add(s[e.k][e.i]);
            if (e.i + 1 < s[e.k].Count) pq.Enqueue((e.k, e.i + 1), s[e.k][e.i + 1].t);
        }
        return o;
    }

    // T03 missing sequence counts, 14-bit wrap
    public static List<int> MissingSeq(IList<int> seq, int modulo = 16384)
    {
        var m = new List<int>();
        for (int i = 1; i < seq.Count; i++)
        {
            int gap = ((seq[i] - seq[i - 1] - 1) % modulo + modulo) % modulo;
            for (int k = 1; k <= gap; k++) m.Add((seq[i - 1] + k) % modulo);
        }
        return m;
    }

    // T04 bit fields (offset from MSB of a width-bit word)
    public static int GetBits(int v, int msbOffset, int len, int width = 16) => (v >> (width - msbOffset - len)) & ((1 << len) - 1);
    public static int SetBits(int v, int msbOffset, int len, int field, int width = 16)
    {
        int sh = width - msbOffset - len, mask = ((1 << len) - 1) << sh;
        return (v & ~mask) | ((field << sh) & mask);
    }

    // T05 binary search
    public static int FirstAtOrAfter(double[] ts, double t)
    {
        int lo = 0, hi = ts.Length;
        while (lo < hi) { int mid = (lo + hi) / 2; if (ts[mid] < t) lo = mid + 1; else hi = mid; }
        return lo;
    }

    // T06 ring buffer
    public class RingBuffer
    {
        readonly double[] buf; int i; bool full;
        public RingBuffer(int n) { buf = new double[n]; }
        public void Push(double v) { buf[i] = v; i = (i + 1) % buf.Length; if (i == 0) full = true; }
        public double[] Items() => full ? buf[i..].Concat(buf[..i]).ToArray() : buf[..i];
        public double Mean() { var it = Items(); return it.Length > 0 ? it.Average() : double.NaN; }
    }

    // T07 run-length encoding
    public static List<(int v, int n)> RleEncode(IEnumerable<int> s)
    {
        var o = new List<(int v, int n)>();
        foreach (var v in s)
            if (o.Count > 0 && o[^1].v == v) o[^1] = (v, o[^1].n + 1); else o.Add((v, 1));
        return o;
    }
    public static List<int> RleDecode(IEnumerable<(int v, int n)> p) => p.SelectMany(x => Enumerable.Repeat(x.v, x.n)).ToList();

    // T08 1-D Kalman
    public static double[] Kalman1D(double[] z, double q = 1e-3, double r = 0.25, double p = 1.0)
    {
        double x = z[0]; var o = new double[z.Length];
        for (int k = 0; k < z.Length; k++) { p += q; double g = p / (p + r); x += g * (z[k] - x); p *= 1 - g; o[k] = x; }
        return o;
    }

    // T11 hysteresis
    public static List<(int s, int e)> Hysteresis(double[] x, double on, double off)
    {
        var ev = new List<(int, int)>(); int start = -1;
        for (int i = 0; i < x.Length; i++)
        {
            if (start < 0 && x[i] > on) start = i;
            else if (start >= 0 && x[i] < off) { ev.Add((start, i - 1)); start = -1; }
        }
        if (start >= 0) ev.Add((start, x.Length - 1));
        return ev;
    }

    // T12 merge intervals
    public static List<(double s, double e)> MergeIntervals(IEnumerable<(double s, double e)> iv)
    {
        var o = new List<(double s, double e)>();
        foreach (var (s, e) in iv.OrderBy(x => x.s))
            if (o.Count > 0 && s <= o[^1].e) o[^1] = (o[^1].s, Math.Max(o[^1].e, e)); else o.Add((s, e));
        return o;
    }

    // T13 top-k with LINQ
    public static List<((int x, int y) strip, int n)> TopK(IEnumerable<(int, int)> hits, int k) =>
        hits.GroupBy(h => h).Select(g => (g.Key, g.Count())).OrderByDescending(a => a.Item2)
            .ThenBy(a => a.Key.Item1).ThenBy(a => a.Key.Item2).Take(k).ToList();

    // T14 log parsing
    static readonly Regex LogRe = new(@"^(?<ts>\S+)\s+\[(?<lvl>[A-Z]+)\]\s+(?<src>[\w.-]+):\s*(?<msg>.*)$");
    public static (Dictionary<string, int> levels, Dictionary<string, List<string>> errors, int bad) ParseLog(string text)
    {
        var lv = new Dictionary<string, int>(); var err = new Dictionary<string, List<string>>(); int bad = 0;
        foreach (var raw in text.Trim().Split('\n'))
        {
            var m = LogRe.Match(raw.Trim());
            if (!m.Success) { bad++; continue; }
            var l = m.Groups["lvl"].Value; lv[l] = lv.GetValueOrDefault(l) + 1;
            if (l == "ERROR") { var s = m.Groups["src"].Value; if (!err.ContainsKey(s)) err[s] = new(); err[s].Add(m.Groups["msg"].Value); }
        }
        return (lv, err, bad);
    }

    // T15 checksums + Hamming(7,4)
    public static int Fletcher16(byte[] d) { int s1 = 0, s2 = 0; foreach (var b in d) { s1 = (s1 + b) % 255; s2 = (s2 + s1) % 255; } return (s2 << 8) | s1; }
    public static ushort Crc16Ccitt(byte[] d, ushort crc = 0xFFFF)
    {
        foreach (var b in d) { crc ^= (ushort)(b << 8); for (int i = 0; i < 8; i++) crc = (crc & 0x8000) != 0 ? (ushort)((crc << 1) ^ 0x1021) : (ushort)(crc << 1); }
        return crc;
    }
    public static int[] Hamming74Encode(int[] d) => new[] { d[0] ^ d[1] ^ d[3], d[0] ^ d[2] ^ d[3], d[0], d[1] ^ d[2] ^ d[3], d[1], d[2], d[3] };
    public static int[] Hamming74Decode(int[] cw)
    {
        var c = (int[])cw.Clone();
        int s = (c[0] ^ c[2] ^ c[4] ^ c[6]) | ((c[1] ^ c[2] ^ c[5] ^ c[6]) << 1) | ((c[3] ^ c[4] ^ c[5] ^ c[6]) << 2);
        if (s != 0) c[s - 1] ^= 1;
        return new[] { c[2], c[4], c[5], c[6] };
    }

    // T16 JSON config validation (System.Text.Json)
    public record Limit(string channel, double lo, double hi, string unit);
    public static (List<Limit> ok, List<string> errors) ValidateLimits(string json)
    {
        var ok = new List<Limit>(); var err = new List<string>();
        try
        {
            using var doc = JsonDocument.Parse(json);
            if (doc.RootElement.ValueKind != JsonValueKind.Array) { err.Add("top level must be a list"); return (ok, err); }
            int i = 0;
            foreach (var e in doc.RootElement.EnumerateArray())
            {
                JsonElement ch = default, lo = default, hi = default, u = default;
                bool good = e.ValueKind == JsonValueKind.Object
                         && e.TryGetProperty("channel", out ch) && ch.ValueKind == JsonValueKind.String
                         && e.TryGetProperty("lo", out lo) && lo.ValueKind == JsonValueKind.Number
                         && e.TryGetProperty("hi", out hi) && hi.ValueKind == JsonValueKind.Number
                         && e.TryGetProperty("unit", out u) && u.ValueKind == JsonValueKind.String;
                if (!good) err.Add($"#{i}: field missing/wrong type");
                else if (lo.GetDouble() >= hi.GetDouble()) err.Add($"#{i}: lo >= hi");
                else ok.Add(new Limit(ch.GetString(), lo.GetDouble(), hi.GetDouble(), u.GetString()));
                i++;
            }
        }
        catch (JsonException ex) { err.Add("invalid JSON: " + ex.Message); }
        return (ok, err);
    }

    // T17 producer/consumer with BlockingCollection + tasks
    public static int[] PipelineThreads(List<byte[]> packets, int workers = 3)
    {
        var q = new BlockingCollection<(int i, byte[] p)>(); var res = new int[packets.Count];
        var ts = Enumerable.Range(0, workers).Select(_ => Task.Run(() =>
        {
            foreach (var (i, p) in q.GetConsumingEnumerable()) res[i] = p.Sum(b => b) % 256;   // each index written once: no lock needed
        })).ToArray();
        for (int i = 0; i < packets.Count; i++) q.Add((i, packets[i]));
        q.CompleteAdding(); Task.WaitAll(ts);
        return res;
    }

    // T18 numerics
    public static (double a, double b, double r2) LinearFit(double[] x, double[] y)
    {
        double mx = x.Average(), my = y.Average();
        double sxx = x.Sum(v => (v - mx) * (v - mx)), sxy = x.Zip(y, (a, b) => (a - mx) * (b - my)).Sum();
        double a1 = sxy / sxx, b1 = my - a1 * mx;
        double ssr = x.Zip(y, (a, b) => Math.Pow(b - a1 * a - b1, 2)).Sum(), sst = y.Sum(v => (v - my) * (v - my));
        return (a1, b1, sst == 0 ? 1 : 1 - ssr / sst);
    }
    public class Welford
    {
        public long N; public double Mean; double m2;
        public void Add(double x) { N++; double d = x - Mean; Mean += d / N; m2 += d * (x - Mean); }
        public double Var => N > 1 ? m2 / (N - 1) : 0;
    }

    // T19 CSV telemetry stats with LINQ (typical "read file, group, report")
    public static Dictionary<string, (int n, double min, double max, double mean)> CsvStats(string csv)
    {
        var lines = csv.Trim().Split('\n').Select(l => l.Trim().Split(',')).ToList();
        var head = lines[0];
        return Enumerable.Range(1, head.Length - 1).ToDictionary(j => head[j], j =>
        {
            var v = lines.Skip(1).Select(r => double.TryParse(r[j], System.Globalization.NumberStyles.Float,
                        System.Globalization.CultureInfo.InvariantCulture, out var d) ? d : double.NaN).Where(d => !double.IsNaN(d)).ToList();
            return (v.Count, v.Min(), v.Max(), v.Average());
        });
    }
}
