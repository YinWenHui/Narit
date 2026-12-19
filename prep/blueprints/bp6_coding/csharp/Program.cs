// Self-tests for Tasks.cs. Run: dotnet run   -> prints PASS/FAIL per task, exit code 1 on any failure.
using CodingTasks;
int fail = 0;
void Ok(bool c, string m) { Console.WriteLine((c ? "PASS " : "FAIL ") + m); if (!c) fail++; }
bool Eq<TT>(IEnumerable<TT> a, IEnumerable<TT> b) => a.SequenceEqual(b);

Ok(Eq(T.MovingAverage(new double[] { 1, 2, 3, 4, 5 }, 3), new double[] { 2, 3, 4 }), "T01 moving average");
var rnd = new Random(0); var xs = Enumerable.Range(0, 200).Select(_ => rnd.NextDouble()).ToArray();
Ok(Eq(T.SlidingMax(xs, 7), Enumerable.Range(0, 194).Select(i => xs.Skip(i).Take(7).Max())), "T01 sliding max");
var m = T.MergeStreams(new() { (1, "a"), (5, "a") }, new() { (2, "b"), (3, "b") }, new() { (0, "c"), (9, "c") });
Ok(Eq(m.Select(e => e.t), new double[] { 0, 1, 2, 3, 5, 9 }), "T02 merge streams");
Ok(Eq(T.MissingSeq(new[] { 16381, 16382, 0, 1, 4 }), new[] { 16383, 2, 3 }), "T03 missing seq wrap");
Ok(T.GetBits(0x0101, 5, 11) == 0x101 && T.GetBits(0xC029, 0, 2) == 3 && T.GetBits(0xC029, 2, 14) == 0x29 && T.SetBits(0, 5, 11, 0x7FF) == 0x7FF, "T04 bit fields");
var ts = new double[] { 0, 1, 1, 2, 5, 8 };
Ok(T.FirstAtOrAfter(ts, 1) == 1 && T.FirstAtOrAfter(ts, 6) == 5 && T.FirstAtOrAfter(ts, 99) == 6, "T05 binary search");
var rb = new T.RingBuffer(3); foreach (var v in new double[] { 1, 2, 3, 4 }) rb.Push(v);
Ok(Eq(rb.Items(), new double[] { 2, 3, 4 }) && rb.Mean() == 3, "T06 ring buffer");
var s = new[] { 5, 5, 5, 0, 0, 7 };
Ok(Eq(T.RleDecode(T.RleEncode(s)), s) && T.RleEncode(s).Count == 3, "T07 RLE");
var z = Enumerable.Range(0, 500).Select(_ => 10 + 0.5 * Math.Sqrt(-2 * Math.Log(rnd.NextDouble())) * Math.Cos(2 * Math.PI * rnd.NextDouble())).ToArray();
Ok(Math.Abs(T.Kalman1D(z)[^1] - 10) < 0.15, "T08 Kalman 1D");
Ok(Eq(T.Hysteresis(new double[] { 0, 5, 9, 8, 6, 4, 2, 9, 9 }, 7, 3), new[] { (2, 5), (7, 8) }), "T11 hysteresis");
Ok(Eq(T.MergeIntervals(new[] { (1.0, 3.0), (2.0, 6.0), (8.0, 10.0), (9.0, 12.0) }), new[] { (1.0, 6.0), (8.0, 12.0) }), "T12 merge intervals");
var top = T.TopK(new[] { (1, 1), (2, 2), (1, 1), (3, 3), (2, 2), (1, 1) }, 2);
Ok(top[0].strip == (1, 1) && top[0].n == 3 && top[1].strip == (2, 2), "T13 top-k LINQ");
var (lv, err, bad) = T.ParseLog("2027-01-01T00:00:00Z [INFO] ingest: ok\n2027-01-01T00:00:01Z [ERROR] crc: packet 12 bad\ngarbage\n2027-01-01T00:00:02Z [ERROR] crc: packet 13 bad");
Ok(lv["ERROR"] == 2 && lv["INFO"] == 1 && err["crc"].Count == 2 && bad == 1, "T14 log parsing");
Ok(T.Fletcher16(System.Text.Encoding.ASCII.GetBytes("abcde")) == 0xC8F0 && T.Crc16Ccitt(System.Text.Encoding.ASCII.GetBytes("123456789")) == 0x29B1, "T15 Fletcher16 + CRC16 check values");
bool ham = true; foreach (var d in new[] { new[] { 0, 0, 0, 0 }, new[] { 1, 0, 1, 1 }, new[] { 1, 1, 1, 1 } })
    for (int i = 0; i < 7; i++) { var cw = T.Hamming74Encode(d); cw[i] ^= 1; ham &= Eq(T.Hamming74Decode(cw), d); }
Ok(ham, "T15 Hamming(7,4) corrects every single-bit flip");
var (okL, errL) = T.ValidateLimits("[{\"channel\":\"bus_V\",\"lo\":27,\"hi\":29,\"unit\":\"V\"},{\"channel\":\"t\",\"lo\":5,\"hi\":1,\"unit\":\"C\"},{\"lo\":1}]");
Ok(okL.Count == 1 && errL.Count == 2 && T.ValidateLimits("{bad").errors[0].StartsWith("invalid JSON"), "T16 JSON validation");
var pk = Enumerable.Range(0, 50).Select(i => new[] { (byte)i, (byte)(i + 1) }).ToList();
Ok(Eq(T.PipelineThreads(pk), Enumerable.Range(0, 50).Select(i => (2 * i + 1) % 256)), "T17 producer/consumer");
var (a, b, r2) = T.LinearFit(new double[] { 2055, 2186 }, new[] { 5.157, 5.486 });
Ok(Math.Abs(a - 0.0025115) < 1e-6 && r2 == 1, $"T18 linear fit gain={a:F7} offset={b:F4}");
var w = new T.Welford(); foreach (var x in new double[] { 2, 4, 4, 4, 5, 5, 7, 9 }) w.Add(x);
Ok(w.Mean == 5 && Math.Abs(w.Var - 32.0 / 7) < 1e-12, "T18 Welford streaming variance");
var st = T.CsvStats("time,temp,bus\n0,20.0,28.0\n10,22.0,27.5\n20,,28.5");
Ok(st["temp"].n == 2 && st["temp"].mean == 21 && st["bus"].max == 28.5, "T19 CSV stats LINQ");
Console.WriteLine(fail == 0 ? "ALL PASS" : $"{fail} FAILED");
return fail == 0 ? 0 : 1;
