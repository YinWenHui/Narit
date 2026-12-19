# B6 Coding blueprint: classic exam coding tasks, Python + C#, tested
Status: tested 2026-12-19. Python 18/18 pytest pass (`python/test_tasks.py`); C# 20/20 self-tests pass (.NET 8.0.134, `dotnet run`).
Domain kits already exist and are NOT repeated: CCSDS/CRC/packet decode (`exam-kit/code/pipeline_kit.py`, `csharp/TmKit.cs`), peak fit/calibration/anomaly (`tmkit.py`), quaternions/orbits (`gnc_kit.py`).

## Use when the question says
write a program / function / algorithm · complexity · data structure · parse a file / log · bits · checksum · stream · thread · C# / LINQ

## One command
```bash
cd python && pytest -q test_tasks.py && python tasks.py
cd csharp && dotnet run          # .NET 6+; PriorityQueue needs .NET 6
```

## Task finder (question → function)
| # | typical wording | Python | C# | idea / complexity |
|---|---|---|---|---|
| T01 | moving average / max over last N samples | `moving_average`, `sliding_max` | `MovingAverage`, `SlidingMax` | running sum O(n); monotonic deque O(n) |
| T02 | merge data from several instruments by time | `merge_streams` | `MergeStreams` | k-way heap merge O(N log k) |
| T03 | find lost packets (counter wraps) | `missing_seq` | `MissingSeq` | modulo 16384 arithmetic |
| T04 | extract APID / flags from a header word | `get_bits`, `set_bits` | `GetBits`, `SetBits` | shift + mask |
| T05 | find events in a time range fast | `first_at_or_after`, `count_in_range` | `FirstAtOrAfter` | binary search O(log n) |
| T06 | keep last N samples onboard, no malloc | `RingBuffer` | `RingBuffer` | circular index |
| T07 | compress repeated values | `rle_encode/decode` | `RleEncode/Decode` | run-length |
| T08 | smooth a noisy sensor | `kalman_1d` | `Kalman1D` | predict/update, gain k = p/(p+r) |
| T09 | resample irregular data to 1 Hz | `interp_uniform` | — | linear interpolation |
| T10 | histogram, find peak and FWHM | `histogram_peak` | — | half-max interpolation; FWHM = 2.355σ |
| T11 | alarm without chattering | `hysteresis_events` | `Hysteresis` | Schmitt trigger on/off thresholds |
| T12 | merge overlapping passes / eclipses; overlap time | `merge_intervals`, `total_overlap` | `MergeIntervals` | sort + sweep; two pointers |
| T13 | most frequent / hottest strips | `top_k_strips` | `TopK` (LINQ GroupBy) | Counter / GroupBy |
| T14 | parse a log, count errors | `parse_log` | `ParseLog` | regex named groups |
| T15 | checksum, error correction, SEU | `xor_checksum`, `fletcher16`, `hamming74_*` | `Fletcher16`, `Crc16Ccitt`, `Hamming74*` | Hamming(7,4) fixes 1-bit flips |
| T16 | validate a JSON config | `validate_limits` | `ValidateLimits` (System.Text.Json) | type + range checks, report all errors |
| T17 | process packets in parallel | `pipeline_threads` | `PipelineThreads` (BlockingCollection) | producer/consumer, ordered results |
| T18 | fit calibration line, streaming stats, distance on Moon | `linear_fit`, `welford`, `haversine_km` | `LinearFit`, `Welford` | least squares; O(1)-memory variance |
| T19 | read CSV, per-column stats | (pandas / tmkit) | `CsvStats` (LINQ) | skip blanks, invariant culture |

## How to answer a coding question (template)
1. Restate input/output + one tiny example. 2. Edge cases (empty, wrap-around, NaN, duplicates, unsorted). 3. Code (≤ 40 lines, typed names). 4. Test: 2–3 asserts including an edge case. 5. Complexity O(time), O(memory) + one line on onboard suitability (memory, determinism).
