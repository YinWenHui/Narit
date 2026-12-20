# Pre-flight checklist — Sunday 20 Dec 2026 evening (~35 min)
Tick each line. Expected result in brackets. 🔶 = guess.

## 1. Files (5 min)
- [ ] If the vault copy is older than 19 Dec 23:00 (console/README says router_drills 138/138), get the console from GitHub instead: repo yinwenhui/narit, branch `claude/project-thread-wsu00w`, folder `exam-kit/console/` (~0.5 MB)
- [ ] Copy vault `LLM-Wiki/exam-kit/` to a local folder outside OneDrive: `cp -R ~/Library/CloudStorage/OneDrive-Personal/Obsidian/LLM-Wiki/exam-kit ~/narit-exam` [folder has code/ console/ EXAM-PACK.md]
- [ ] Phone: save `console/cheatsheet.html` to Files (iPhone) or Downloads; open it once in airplane mode [router box works]
- [ ] Optional: EXAM-PACK.md on a USB stick

## 2. Python (8 min)
- [ ] `cd ~/narit-exam/code && python check_env.py` [ALL GOOD; torch optional; if astropy/photutils missing: `pip install astropy photutils`]
- [ ] `cd ../console && python test_lite.py` [`100 OK, 0 BAD`, ~15 s]
- [ ] `python router_tests.py && python router_holdout.py && python router_drills.py` [58/58, 20/20, 138/138]
- [ ] `python router.py "decode packet 0101C0050004616263514A"` [→ PKT]
- [ ] `python -i lite_boot.py` [prints "full kits loaded" + "drill kits loaded" + "ready."; then `route("decode packet 0101C0050004616263514A")` → PKT]

## 3. Claude (10 min)
- [ ] claude.ai → Projects → "NARIT exam" exists, knowledge = EXAM-PACK.md + tmkit.py + pipeline_kit.py + gnc_kit.py + ml_kit.py + astro_kit.py + calc_kit.py + design_kit.py + sql_kit.py + stream_kit.py + pulse_kit.py + ai_edge_kit.py + TmKit.cs + console/lite.py
- [ ] Project instructions = the code block from `console/MASTER-PROMPT-v2.md` (replace v1)
- [ ] Test 1: `decode packet 0101C0050004616263514A` [ANSWER line first; APID 257, TM, seq 5]
- [ ] Test 2 (Thai): `Am-241 อยู่ที่ ADC 2186, Pu-239 ที่ ADC 2055, σ = 25 ADC จงหา gain, offset และความละเอียดพลังงาน` [Thai answer; gain ≈ 2.511 keV/ADC; R ≈ 2.7 %]
- [ ] Test 3: `short` + `What is CE-7 MATCH?` [≤ 4 lines; no unverified launch date stated as fact; CE-7 NET 2027]
- [ ] Claude app on phone logged in, Project visible

## 4. Laptop + network (5 min)
- [ ] macOS updates paused, notifications off (Focus → Do Not Disturb for Monday 09:00–11:30)
- [ ] Battery 100 %, charger + adapter in bag
- [ ] Phone hotspot tested with the laptop; phone charged + power bank
- [ ] Browser: bookmarks for claude.ai project, Notion exam kit, Colab
- [ ] Wi-Fi off → open `cheatsheet.html` [search + calculators work offline]

## 5. Read once (5 min)
- [ ] RUNBOOK.md (mode table + 90-min plan)
- [ ] FALLBACK.md top table
- [ ] S10 MATCH paper facts (MUST KNOW) one skim

## 6. Logistics 🔶
- [ ] Travel time to NARIT head office, leave so you arrive 08:45; ID card; pen + scrap paper
