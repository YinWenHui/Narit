# NARIT interview research notes

Research notes written on 19 Dec 2026 to prepare for the NARIT AI and Computing Engineer interview (Deep Space Exploration Engineering). They were exported from Notion pages to Markdown.

| File | What it covers |
| --- | --- |
| [space-ai-architectures-2022-2026.md](space-ai-architectures-2022-2026.md) | 13 real space AI projects (landers, deep space, swarms, onboard AI, frameworks), how their software is layered, and 10 design patterns |
| [ai-agent-team-match-payload.md](ai-agent-team-match-payload.md) | A **proposed** AI agent team for one deep-space payload (MATCH on Chang'e-7), from requirements to reporting, with an Edge → Middleware → Application view, failure modes and an interview pitch |
| [space-simulation-ux-ui.md](space-simulation-ux-ui.md) | Tools and real examples for simulating launch, orbit and payload operations (3D viewers, trajectory engines, mission control UIs, digital twins), and a plan for a web-based MATCH simulation |

## Read this first

- **Facts are not all verified.** Each claim carries a mark:
  - ✅ checked in the linked source
  - 🟡 general knowledge, not re-checked
  - 🔶 my inference, a design choice, or not verified
  
  Each page also ends with a "Not verified" or "Open questions" list. Check the source before quoting a number.
- **The agent team is a proposed design.** It is not how NARIT, CNSA, Chang'e-7 or MATCH actually work. MATCH data rates, packet formats and the data path from China to Thailand are not public.
- Links to the author's private Notion pages and Drive files were replaced by their titles, because this repository is public. External source links are kept.
- The simulation page describes a demo plan only. The demo is not built in this folder.
