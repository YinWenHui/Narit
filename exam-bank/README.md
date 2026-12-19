# NARIT written-test timed mock bank (76 questions, all solutions executed)

Practice bank for the 90-minute open-book written test (AI and Computing Engineer). Questions are guesses, data is synthetic, and hardware numbers are assumed inputs, not mission specs.

| folder | what |
|---|---|
| `wiki/exam-bank-rubric.md` | start here: grading rubric, timed papers A/B/C, slow question types, kit fixes |
| `wiki/exam-bank-1-ops.md` … `exam-bank-4-weak-topics.md` | questions (TH/EN), time targets, points, worked answers with real outputs |
| `bank/solve_b1.py` … `solve_b4.py` | runnable worked solutions (71 Python questions, self-checking asserts) |
| `bank/csharp/Bank.cs` | 5 C# answers with self-tests (`dotnet run`, .NET 8) |
| `bank/check_calc_kit.py` | checks that the `calc_kit` one-liners reproduce the hand-worked numbers |
| `kit/` | snapshot (2026-12-19) of the exam-kit modules the solvers import |

Run: `pip install numpy pandas scipy matplotlib scikit-learn mongomock`, then `cd bank && python solve_b1.py` (and the same for b2, b3, b4). Plots go to `out/bank/`.
Last full run 2026-12-19: 71/71 Python, 5/5 C#, calc_kit cross-check passed.
