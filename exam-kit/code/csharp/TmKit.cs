// TmKit.cs - C# exam snippets for telemetry (NARIT AI & Computing Engineer). .NET 8, no packages.
// Covers: record, parse CSV, LINQ stats, limit + robust-z anomaly flags, moving average,
// linear calibration fit, CCSDS header decode, CRC-16. Tested with `dotnet run` 2026-12-19.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

public record Sample(double T, double TempC, double BusV, int Rate);

public static class Tm
{
    // ---- parse "time,temp_C,bus_V,count_rate" CSV text (header optional)
    public static List<Sample> ParseCsv(string text) =>
        text.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
            .Where(l => char.IsDigit(l[0]) || l[0] == '-')
            .Select(l => l.Split(','))
            .Select(p => new Sample(D(p[0]), D(p[1]), D(p[2]), int.Parse(p[3])))
            .ToList();
    static double D(string s) => double.Parse(s, CultureInfo.InvariantCulture);

    // ---- statistics
    public static double Mean(IEnumerable<double> x) => x.Average();
    public static double Std(IReadOnlyList<double> x)
    { double m = x.Average(); return Math.Sqrt(x.Sum(v => (v - m) * (v - m)) / (x.Count - 1)); }
    public static double Median(IEnumerable<double> x)
    { var s = x.OrderBy(v => v).ToArray(); int n = s.Length; return n % 2 == 1 ? s[n / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; }

    // ---- anomaly flags: limit check OR robust z (0.6745*(x-med)/MAD) > k
    public static bool[] Flags(IReadOnlyList<double> x, double lo, double hi, double k = 3.5)
    {
        double med = Median(x), mad = Median(x.Select(v => Math.Abs(v - med)));
        if (mad == 0) mad = 1e-12;
        return x.Select(v => v < lo || v > hi || Math.Abs(0.6745 * (v - med) / mad) > k).ToArray();
    }

    // ---- moving average (trailing window w)
    public static double[] MovingAverage(IReadOnlyList<double> x, int w) =>
        Enumerable.Range(0, x.Count).Select(i => x.Skip(Math.Max(0, i - w + 1)).Take(Math.Min(w, i + 1)).Average()).ToArray();

    // ---- linear least squares y = a x + b
    public static (double a, double b) LinFit(double[] x, double[] y)
    {
        double mx = x.Average(), my = y.Average();
        double a = x.Zip(y, (xi, yi) => (xi - mx) * (yi - my)).Sum() / x.Sum(xi => (xi - mx) * (xi - mx));
        return (a, my - a * mx);
    }

    // ---- CCSDS space packet primary header (6 bytes, big-endian)
    public static (int apid, bool isTc, int seq, int dataLen) ParseHeader(byte[] p)
    {
        int w1 = (p[0] << 8) | p[1], w2 = (p[2] << 8) | p[3], len = (p[4] << 8) | p[5];
        return (w1 & 0x7FF, ((w1 >> 12) & 1) == 1, w2 & 0x3FFF, len + 1);
    }

    // ---- CRC-16/CCITT-FALSE
    public static ushort Crc16(byte[] data)
    {
        ushort crc = 0xFFFF;
        foreach (byte b in data)
        {
            crc ^= (ushort)(b << 8);
            for (int i = 0; i < 8; i++) crc = (crc & 0x8000) != 0 ? (ushort)((crc << 1) ^ 0x1021) : (ushort)(crc << 1);
        }
        return crc;
    }

    // ---- decode back-to-back packets: CRC + sequence gap + >IhHH payload (big-endian), mirrors pipeline_kit.decode_hex
    public record Pkt(int Apid, int Seq, bool CrcOk, int Gap, uint T, double TempC, double BusV, int Rate);
    public static List<Pkt> DecodeStream(string hex)
    {
        var b = Convert.FromHexString(new string(hex.Where(Uri.IsHexDigit).ToArray()));
        var outp = new List<Pkt>(); var last = new Dictionary<int, int>(); int i = 0;
        while (i + 6 <= b.Length)
        {
            var h = ParseHeader(b[i..(i + 6)]); int n = 6 + h.dataLen;
            if (i + n > b.Length) break;
            var data = b[(i + 6)..(i + n - 2)];
            bool ok = ((b[i + n - 2] << 8) | b[i + n - 1]) == Crc16(data);
            int gap = last.TryGetValue(h.apid, out var pv) ? (h.seq - pv - 1 + 16384) % 16384 : 0; last[h.apid] = h.seq;
            uint t = System.Buffers.Binary.BinaryPrimitives.ReadUInt32BigEndian(data.AsSpan(0, 4));
            short tr = System.Buffers.Binary.BinaryPrimitives.ReadInt16BigEndian(data.AsSpan(4, 2));
            ushort bv = System.Buffers.Binary.BinaryPrimitives.ReadUInt16BigEndian(data.AsSpan(6, 2));
            ushort rt = System.Buffers.Binary.BinaryPrimitives.ReadUInt16BigEndian(data.AsSpan(8, 2));
            outp.Add(new Pkt(h.apid, h.seq, ok, gap, t, tr * 0.01, bv * 0.001, rt)); i += n;
        }
        return outp;
    }

    // ---- quaternion [w,x,y,z]: angle between two attitudes (deg)
    public static double QuatAngleDeg(double[] a, double[] b)
    {
        double na = Math.Sqrt(a.Sum(v => v * v)), nb = Math.Sqrt(b.Sum(v => v * v));
        double d = Math.Abs(a.Zip(b, (x, y) => x * y).Sum() / (na * nb));
        return 2 * Math.Acos(Math.Min(1, d)) * 180 / Math.PI;
    }
}

public static class Program
{
    public static void Main()
    {
        string csv = @"time,temp_C,bus_V,count_rate
0,20.1,28.01,48
1,20.4,28.00,52
2,20.8,27.99,50
3,33.9,28.02,47
4,21.6,28.01,55
5,22.0,28.00,410";
        var data = Tm.ParseCsv(csv);
        var temp = data.Select(s => s.TempC).ToList();
        Console.WriteLine($"n={data.Count} mean={Tm.Mean(temp):F2} std={Tm.Std(temp):F2} max={temp.Max()}");
        var f = Tm.Flags(temp, -20, 30);
        for (int i = 0; i < data.Count; i++) if (f[i]) Console.WriteLine($"ANOMALY t={data[i].T} temp={data[i].TempC}");
        var rate = data.Select(s => (double)s.Rate).ToList();
        var fr = Tm.Flags(rate, 0, 1000);
        Console.WriteLine("rate flags at index: " + string.Join(",", fr.Select((b, i) => b ? i.ToString() : null).Where(s => s != null)));
        Console.WriteLine("MA3: " + string.Join(" ", Tm.MovingAverage(temp, 3).Select(v => v.ToString("F2"))));
        var (g, o) = Tm.LinFit(new[] { 2055.0, 2186.0 }, new[] { 5.157, 5.486 });
        Console.WriteLine($"calib gain={g:F6} offset={o:F4}  E(2100)={g * 2100 + o:F3} MeV");
        var hdr = Tm.ParseHeader(Convert.FromHexString("0101C0050004616263514A"));
        Console.WriteLine($"APID={hdr.apid} TC={hdr.isTc} seq={hdr.seq} len={hdr.dataLen}");
        Console.WriteLine($"CRC(123456789)=0x{Tm.Crc16(System.Text.Encoding.ASCII.GetBytes("123456789")):X4} (expect 0x29B1)");
        foreach (var pk in Tm.DecodeStream("0101c029000b000003e8092e6d6a032ca1bf 0101c02b000b000003e9092f6d65032faf00"))
            Console.WriteLine(pk);
        Console.WriteLine($"quat err = {Tm.QuatAngleDeg(new[]{0.9239,0,0,0.3827}, new[]{0.9063,0,0,0.4226}):F3} deg (expect 5.0)");
    }
}
