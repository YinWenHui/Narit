---
type: topic
tags: [narit, exam, csharp, rank-7]
sources: [p-job286, kit-csharp]
updated: 2026-12-19
---
# S7 C# quick sheet (rank 7, score 18)
Links: [[LLM-Wiki/wiki/topics/exam-ranking]] [[LLM-Wiki/wiki/topics/exam-s1-anomaly-fdir]]
JD req 4 names "C# or other related languages" ‹V› [p-job286]. Owner gap ‹U› [owner via n-narit].
Code: `exam-kit/code/csharp/TmKit.cs` (+ TmKit.csproj, .NET 8). Ran `dotnet run` 2026-12-19; outputs match Python kit exactly: spike flagged at t=3, rate burst idx 5, calib gain 0.002511 offset −0.0040 E(2100)=5.270 MeV, APID 257 seq 5 len 5, CRC 0x29B1.

## Contents of TmKit.cs
`record Sample(T, TempC, BusV, Rate)` · `ParseCsv` (LINQ, InvariantCulture) · `Mean/Std/Median` · `Flags` (limit OR robust z) · `MovingAverage` · `LinFit` (least squares) · `ParseHeader` (CCSDS bit masks) · `Crc16`.
Run: install .NET 8 SDK → `dotnet new console` → paste → `dotnet run`. Online fallback: dotnetfiddle.net (choose .NET 8) ‹G›.

## Syntax reminders ‹G›
- `var x = list.Where(s => s.TempC > 30).Select(s => s.T).ToList();`
- `double.Parse(s, CultureInfo.InvariantCulture)` (Thai/other locales may use different separators)
- string interpolation `$"{v:F2}"`; tuples `(double a, double b)`; records = immutable data classes
- async I/O: `await File.ReadAllLinesAsync(path)`; HTTP: `HttpClient.GetStringAsync(url)`
- bit ops: `(w1 >> 12) & 1`, `w1 & 0x7FF`; big-endian: `BinaryPrimitives.ReadUInt16BigEndian(span)`
- DB: `Microsoft.Data.SqlClient` (MSSQL) / `Npgsql`; ORM: Entity Framework Core; parameterised queries always
- UI: WPF/WinForms (desktop), ASP.NET Core + Blazor (web), Unity (3D, C#) — Unity links JD "3D modelling" + "C#" ‹G›
- C# in space ground SW: e.g. ground tools, test benches; flight SW usually C/C++ ‹G›

## Practice
Q. Write a C# class that keeps a rolling window and raises an alert if the value exceeds mean + 3σ. A:
```csharp
public class RollingMonitor {
    readonly Queue<double> q = new(); readonly int n; public RollingMonitor(int n) => this.n = n;
    public bool Add(double v) {
        bool alert = false;
        if (q.Count >= 5) { double m = q.Average(), sd = Math.Sqrt(q.Sum(x => (x-m)*(x-m)) / (q.Count-1)); alert = Math.Abs(v-m) > 3*sd; }
        q.Enqueue(v); if (q.Count > n) q.Dequeue(); return alert;
    }
}
```

## Added 2026-12-19 (mirrors Python kit, tested dotnet 8.0.134) ‹V› [kit-csharp]
- `Tm.DecodeStream(hex)` → `Pkt(Apid, Seq, CrcOk, Gap, T, TempC, BusV, Rate)`; uses `BinaryPrimitives.ReadUInt32BigEndian` etc. (CCSDS = big-endian; `BitConverter` is little-endian on x86 → wrong). Mock-2 Q2 stream → seq 41 ok, seq 43 CRC fail, gap 1 (same as Python).
- `Tm.QuatAngleDeg(a,b)` → 4.998° for mock-2 Q3.
