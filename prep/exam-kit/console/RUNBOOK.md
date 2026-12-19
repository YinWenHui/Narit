# Exam-day runbook — Mon 21 Dec 2026, 09:30–11:00 (90 min)
One page. Times are Bangkok. 🔶 = guess, confirm on the day.

## A. Before the clock (08:45–09:30)
| time | do | done when |
|---|---|---|
| 08:45 🔶 | Arrive, find Scorpius room, plug in charger | laptop on mains |
| 08:50 | Connect Wi-Fi; if slow, phone hotspot | `claude.ai` loads < 3 s |
| 08:55 | Open, in this order: ① claude.ai Project "NARIT exam" chat A ② same project chat B ③ `cheatsheet.html` ④ Terminal: `python -i lite_boot.py` in `~/narit-exam/console` ⑤ Notion exam-kit page | 5 tabs/windows ready |
| 09:00 | Ask proctor 3 things: **AI tools allowed? · answers typed or handwritten? · how to submit?** | answers written on scrap paper |
| 09:05 | Pick mode (box B), close everything else, Focus mode on | — |

## B. Pick the mode (from the proctor's answers)
| AI allowed | submit | mode |
|---|---|---|
| yes | typed/digital | **FULL**: paste question → Claude → edit → paste answer |
| yes | handwritten | **SHORT**: append `short` to every question; copy ANSWER + 3 bullets by hand |
| no, internet ok | any | **KIT**: `cheatsheet.html` search + router → sheet → kit code / calculators; Google |
| no internet | any | **OFFLINE**: `cheatsheet.html` (works offline) + `lite.py` + local kits |

## C. The 90 minutes
| clock | min | do |
|---|---|---|
| 09:30–09:36 | 6 | Read ALL questions. On scrap paper per Q: number · points · route id (router box in cheatsheet, 5 s each) · E/M/H difficulty |
| 09:36 | — | Order: highest points-per-minute first; E before H at equal points. Budget per Q = points ÷ total × 64 min |
| 09:36–10:40 | 64 | **Answer loop** (below). Hard cap 1.5 × budget, then `short` and move on |
| 10:40–10:52 | 12 | Review pass: answer-quality checklist on every answer, fill skipped Qs with `short` |
| 10:52–10:57 | 5 | Final format, names/IDs on every page/file, submit |
| 10:57–11:00 | 3 | Buffer. Confirm submission received |

### Answer loop (per question)
1. Copy the question text exactly (with numbers/units). Long data tables → paste as is.
2. Paste into **chat A** (knowledge, design, essay) or **chat B** (numbers, data, code), so two answers can run in parallel.
3. While it answers: start the next question in the other chat.
4. Read ANSWER line. Run the 20-second check: answers the actual question · every sub-part · units · numbers match sheet · no ‹U› stated as fact · language matches question.
5. Wrong or thin? type `check` (re-verifies vs pack). Still unsure → mark "(assumed)" and move on.
6. Paste/write the answer. Tick it on scrap paper.

## D. Hard rules
- Never spend > 1.5 × budget on one question. Partial marks beat a blank.
- Numbers always from code/analysis tool, never typed from memory.
- MATCH packet format, data rate, downlink are NOT public → always "(assumed)".
- Do not claim "payload power" for mu Space (not on CV).
- If Claude stalls > 30 s: new chat in the same project, paste again. If claude.ai is down: see FALLBACK.md (phone app → offline sheet).
