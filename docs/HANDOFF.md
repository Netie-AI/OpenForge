# OpenForge — Session Handoff

**Updated:** 2026-07-18 (schematic binary round-trip oracle + hierarchy block view + Window B; curriculum diagnostic)  
**HEAD (local):** uncommitted WIP on schematic round-trip stream

**Structural log:** `docs/semicon-log.md` entries 2–6 — vref Option B locked; CMRR bench landed but requires normalization/fixture follow-up before acceptance.

**Read order:** this file → `docs/STATUS.md` → `docs/PARKING_LOT.md` → `AGENT_PLAN.md` §0 → `.cursor/skills/openforge-conventions/SKILL.md` → `.cursor/skills/mode-routing/SKILL.md` → `docs/research/softwaredesign_learnings/` (when schematic/agent reasoning context needed)

Use this file at the **start of every new Cursor window**.

---

## North star (long term)

**OpenForge** = analog IC design forge: datasheet spec → ngspice-validated netlist + measured specs → (later) evolutionary topology search → (later) multitask LoRA that only ships fitness=1 designs.

Ultimate demo (Phase 5 exit): *"design me a low-Vos comparator under 1 µA"* → verifier-gated netlist with real ngspice numbers.

Broader product vision (CEO master plan tail in `AGENT_PLAN.md`): Palantir/Cadence-friendly UI, assisted editing (add a wire → re-sim → new topology class), DRC/LVS, parasitic extraction — **all gated on honest ngspice fitness=1 first.**

---

## Short term (do next)

| Priority | Task | Gate |
|----------|------|------|
| **1** | ~~**Schematic binary round-trip oracle**~~ | **Done 2026-07-18:** device+block 5/5 PASS (`logs/verify_schematic_roundtrip.txt`, `logs/roundtrip_report.json`); SVG oracle PASS on roundtrip SVGs; pytest roundtrip+hierarchy **14/14**; curriculum `data/curriculum/schematic_v1/` (fitness_eligible=false) |
| **2** | **CMRR — parked (Option B honest partial)** | RL=10k fixture run complete (dv-verifier confirmed): **152.0→127.4 dB** (−24.6 dB, CM-path only); **47 dB above** RS321 typ. **Stop CMRR churn** until Monte Carlo Phase 4+. |
| **3** | ~~**UI E2E (human tick)**~~ | **Done 2026-07-03:** `verify_phase04.py 8090` PASS; `loadMeta` error handling + footer git hash + schematic fetch errors; demo budget 80; checklist updated (`docs/UI_E2E_CHECKLIST.md`) |
| **4** | ~~**Schematic tangling — Cc passive tap**~~ | **Done 2026-06-20:** `schematic_router.py` passive second pass; **`crossing_score` 6→3**; pytest **19/19** |
| **5** | ~~**BSIM CI proof via PR**~~ | **Done 2026-06-20:** [PR #1](https://github.com/Netie-AI/OpenForge/pull/1); [Actions #27875600582](https://github.com/Netie-AI/OpenForge/actions/runs/27875600582) — `sky130-bsim-smoke` + `test` **pass** |
| Parking lot | Generative layout pilot (ALIGN/MAGICAL) | Phase 7+ — see `docs/research/GENERATIVE_ANALOG_LAYOUT_SURVEY.md`; after BSIM CI PR |

**Do NOT start:** Phase 4/5, LoRA, cross-repo Cursor brain, layout/DRC/LVS, PLL/SerDes/standard-cells/high-speed IO (`PARKING_LOT.md` § out of scope).

### Phase 3 vref — decision locked (**Option B**, 2026-06-20)

**Evidence:** `scripts/diag_vref_iq_breakdown.py` + `scripts/verify_phase3_vref.py` (end-to-end; exit 1 on iq = honest fail, not crash).

| Run | iq µA | vref V | line_reg mV |
|-----|-------|--------|-------------|
| defaults | 203.8 | 1.146 | 1.30 |
| manual amp floor (`iref_amp=1 µA`) | **166.0** | 1.152 | 0.69 |
| sized (seed=42, budget=80) | 138.5 | 1.196 | 1.25 |

**Verdict:** iq **not closable by sizing alone** — structural floor ~166 µA (PMOS mirror + BJT stack). Dead `ibias_uA` sizer knob removed.

**Decision: Option B — honest partial.** Topology + real error amp validated; **iq remains open** on level-1 BJT placeholders. Do **not** burn seeds or param sweeps on iq now. Revisit **Option A** (bias architecture redesign) only when (1) RS431 iq is a hard demo gate, or (2) real SKY130 BJT cards land.

**Next engineering:** PVT/testbench expansion (not vref iq redesign).

### Recently done (this session chain)

| Item | Notes |
|------|-------|
| **Schematic binary round-trip + hierarchy** | `openanalog/eda/schematic_roundtrip.py`, `hierarchy.py`; `scripts/verify_schematic_roundtrip.py`; Window B collinear-in-connectivity + route-channel margin + readability objective; switch OUT io-stub + Cboot clk IO-net skip; curriculum + VLM scorecard (no fitness corpus). Evidence: `docs/research/testbench_learnings/schematic_roundtrip_2026-07-18.md` |
| **Schematic gate — SVG oracle (canonical)** | `scripts/verify_schematic_render.py` parses **emitted SVG**, not in-memory graph. Five-category trace subprocess-calls oracle per artifact. **2026-06-21:** opamp/comparator/switch/charge_pump/vref **PASS** (`logs/pytest_schem_gates.txt`; parent re-run exit 0 on all five `logs/schematic_0.9_*.svg`). vref last mile: bandgap riser overrides + collinear-safe fallback (no return of `pt.x+5*pitch` when I3 conflict). |
| **Schematic gate — all 5 categories** | DUT testbench strip (`schematic_dut.py`); floorplans for switch/charge_pump/vref; Dickson hand coords; vref SKY130 fallback; endpoint wire-hop fix; orphan stub repair; charge_pump CLK io-stub Y offset. |
| **Schematic 0.9 — M4 body-slice fixed** | `n1` mirror tie no longer slices through M4's transistor body to reach its gate. Router now uses **per-net obstacle margins** (0 px to own devices for pin breakout, 10 px to others) → routes **around** M4 (`logs/schematic_opamp_m4_fix.svg`). Scorer (`find_bad_crossings`) now catches **same-net transverse slices through active bodies** (was a blind spot). Tests: connectivity **42/42**, no_tangling **7/7** (2 new), netlist_schematic **13/13**. |
| 0.7 connectivity + IO stubs | Verifier caught 16px gap; tests 10/10 |
| 0.8 stub-then-fold sign-off | Parent + `dv-verifier` rerun complete: `pytest tests/test_schematic_connectivity.py -v` **14/14 pass**; `logs/schematic_0.8_*.svg` vs 0.7 confirms terminal-stub deltas (`0→21`, `0→20`) |
| UI hotfix | `renderError()` restored after JS corruption |
| Docs | `PARKING_LOT.md`, `UI_E2E_CHECKLIST.md`, `SESSION_NOTES.md`, etc. |
| VCVS → real error amp | vref topology validated; **iq still open** |
| BSIM smoke + CI wiring | Local rerun at `85a8d51`: `OPENFORGE_MODEL_SET=sky130 OPENFORGE_SKY130_CARD=bsim python scripts/smoke_all.py 80` = **5/5 pass** (`vref` deferred); `.github/workflows/ci.yml` includes `sky130-bsim-smoke` job — **Actions URL not verified** (needs PR; branch has no PR runs yet) |
| CMRR tail/bias sweep | `diag_opamp_cmrr_breakdown.py` rerun: Lb sweep **159.5→125.5 dB** (0.5→8 µm); rl10k fixture **15–25 dB** below open-loop on defaults. Policy lock **reverted** — fixture decision held until causal story + datasheet equivalence |
| CMRR RL=10k fixture (authorized one-shot) | `diag_opamp_cmrr_fixture.py`: defaults **152.0→127.4 dB** (−24.6 dB); still **47 dB above** RS321 typ 80 dB. **Option B parked** — stop churn until Monte Carlo Phase 4+ |
| Schematic Miller passive tap | `route_nets()` second pass for 2-terminal C/R; **`crossing_score` 6→3**; `tests/test_schematic_no_tangling.py` bound tightened to ≤3 |
| Agentic EDA survey | `docs/research/AGENTIC_EDA_SURVEY.md` |
| Cursor conventions | `.cursor/skills/openforge-conventions/SKILL.md` |

---

## Progress snapshot

### Phase 0 — Infrastructure ✅

| Item | Status |
|------|--------|
| 0.4 ngspice reachability (WSL) | ✅ |
| 0.5 rendering | ✅ |
| 0.6 schematic floorplan | ✅ |
| 0.7 connectivity verification | ✅ |
| 0.8 gate-stub-then-fold router | ✅ signed off (parent + `dv-verifier` + artifact compare) |
| CI on Linux + ngspice behavioral job | ✅ |

### Phase 1 — THE GATE (four dev-mode categories vs `spec_envelopes.py`)

| Phase | Category | Part | Status | Verification script |
|-------|----------|------|--------|---------------------|
| **1a** | comparator | RS8901 | ✅ `working` | `scripts/verify_phase1a.py` |
| **1b** | analog_switch | RS2105 | ✅ `working` | `scripts/verify_phase1b.py` |
| **1c** | charge_pump | RS2660 | ✅ `working` | `scripts/verify_phase1c.py` |
| **1d** | opamp | RS321 | ✅ `working` (seed=42) | `scripts/verify_phase1d.py` |

**Phase 1 exit criteria** (`AGENT_PLAN.md`): all four `working` + `make smoke-wsl` + CI behavioral tests green on pushed HEAD.

---

## Environment (this host)

```powershell
# Windows — ngspice NOT on PATH; use WSL Ubuntu
$env:OPENFORGE_WSL_DISTRO='Ubuntu'

# Simulation venv (WSL)
wsl -d Ubuntu bash -lc "cd /mnt/c/Users/oojia/OpenForge && source .venv_wsl/bin/activate && python scripts/verify_phase1c.py"

# Web server (Windows)
cd C:\Users\oojia\OpenForge
.venv\Scripts\Activate.ps1
python -m openanalog.web
# → http://127.0.0.1:8080  (added openanalog/web/__main__.py this session)

# Alternate port if 8080 blocked
python -m openanalog serve --host 127.0.0.1 --port 8090

# Full smoke (WSL)
make smoke-wsl

# Behavioral tests only (WSL or Linux CI)
python -m pytest tests/test_ngspice_behavior.py -v
```

| Resource | Location |
|----------|----------|
| Fitness bar (only bar) | `openanalog/forge/spec_envelopes.py` → `DEV_MODE_SPECS` |
| Honest status | `docs/STATUS.md` |
| Agent execution order | `AGENT_PLAN.md` |
| Secrets | `env.local` — **never commit** |
| Training corpus | `data/training/winners.jsonl` — fitness=1 only |
| CI workflow | `.github/workflows/ci.yml` — unit tests + ngspice behavioral job |

**Rule 8:** Never add a second looser tolerance. Never mark a phase done without **Actions green on pushed HEAD**.

---

## Phase 1 lessons (apply to 1d)

1. **Diagnose before sizing** — large misses often mean wrong bench or topology bug, not "try more seeds."
2. **Show causal evidence** — param diffs, netlist structure identity, seed sweep, re-measure historical failures.
3. **Historical numbers may be stale** — comparator 8 µs was old tran deck (`99d68df`); switch 834 Ω was S/D swap (`175da53`); charge pump 4.27 V was pre-bootstrap (`8297008`).
4. **Behavioral test must assert real ngspice metrics** — not `_design()` pass alone.
5. **CI green ≠ claim true** — verify underlying cause, then push, then check Actions tab.

---

## What this session closed vs left open

### Closed (with evidence)
- **0.7 verifier:** IO stubs must reach terminals; parser fix for `class="signal-wire io-stub"`; tests caught 16px gap then passed after fix.
- **SVG emitter:** Valid CSS classes; dynamic IO stub coords; golden logs `logs/schematic_0.7_*.svg`.
- **0.8 router + sign-off:** `terminal_stub()` + orthogonal routing — `logs/schematic_0.8_orthogonal_*.svg`; parent + `dv-verifier` rerun `pytest tests/test_schematic_connectivity.py -v` (14/14), with SVG compare showing terminal-stub markers in 0.8 only.
- **UI hotfix:** Restored `renderError()` after JS corruption; `node --check` on embedded script.
- **Docs:** `PARKING_LOT.md`, `UI_E2E_CHECKLIST.md`, `analog_design_rules.md` (stub rule), `SESSION_NOTES.md`, `VERIFY_BRIEF.md`.

### Open (real gates)
- **PVT / testbench metrics** — **PSRR @ 100 Hz landed** with W3 causal story (`verify_psrr.py`). **CMRR bench `partial`** — normalization fixed, tail/bias sweep shows Lb is dominant knob, but **152 dB open-loop magnitude not physically credible** on bundled models; RL=10k drops ~25 dB but still >>80 dB typ. **No fixture policy lock.** See `semicon-log.md` entry 6.
- **BSIM in CI** — `sky130-bsim-smoke` job at `ef43ef6`; docs sync through `85a8d51`; local WSL smoke **5/5** at `85a8d51`; **Actions URL not verified** (workflow runs on PR only; no PR runs yet).
- **Schematic tangling residual** — `tests/test_schematic_no_tangling.py` **5/5**; chosen variant `tail_aligned`, `nb` x-span **300→174**; `crossing_score=6` (target `<=3`) — next: Cc passive tap second pass.
- **vref iq** — documented open (Option B); verify gate exits 1 honestly — not a sizing sprint. Three untracked `scripts/diag_vref_*.py` files (`topology`, `selfbias_pnp`, `tune`) are **pre–Option B historical exploration** (alternate bandgap topologies / PNP paths); **not authorized reopening** — do not run for iq sizing; delete or move to `scripts/archive/` in a future cleanup pass.

### Discipline reminders
- Passing connectivity tests ≠ schematic looks good ≠ UI loads.
- UI churn caused a startup crash — always run `UI_E2E_CHECKLIST.md` after `index.html` edits.
- Generic external roadmaps restate `AGENT_PLAN.md` — fold to parking lot, don’t panic-replan.
- Governance ownership lock: treat `.cursor/agents/`, `.cursor/rules/`, and `.cursor/skills/` as owner-managed; executor agents do not modify them unless explicitly instructed by owner.
- Mode routing: composer-mode requires Claude verification before gate progression; non-composer (Codex) mode may complete locally with `dv-verifier` + parent re-run evidence.
- Shorthand contract: user `continue` = execute next step now; user `continue and next window` = execute now and output next-window snippet (files + skills/rules + agent pipeline).

---

## Findings closure (Claude review — 2026-06-20)

**Accepted with evidence:**

| Finding | Verdict | Evidence |
|---------|---------|----------|
| 0.8 orthogonal routing (stub-then-fold) | ✅ **working** | `schematic_router.py` + `route_nets()` in render path; connectivity **14/14** |
| Root cause = **placement distance** on `nb` net (M8/M5/M7), not draw bug | ✅ **confirmed** | Topology ties in `opamp.py`; floorplan zones in `schematic_layout.py`; `tail_aligned` drops `nb` x-span **300→174** |
| 0.8 improved **routing style**, not placement root cause | ✅ **confirmed** | SVG deltas: opamp `terminal_stub` 0→21, comparator 0→20; io-stub unchanged 3→3 |
| Cherry-pick integration (geometry + variant scoring + tests) | ✅ **landed** | `ef43ef6`: `schematic_geometry.py`, `_STAGE2_VARIANTS`, `tests/test_schematic_no_tangling.py` **5/5** |
| `files/` bundle standalone | ⚠️ **reference-only** | `files/test_schematic_no_tangling.py` fails `<=3` (score=6); `standalone_integration_smoke.py` expects `isolated` winner — production picks `tail_aligned` |
| Residual tangling | ⚠️ **partial** | `crossing_score=6` (target ≤3); next cut: Cc passive tap second pass |

**Do not:** wholesale replace `openanalog/eda/schematic_layout.py` with `files/schematic_layout.py`.

---

## Tangling next cut (planned — after BSIM CI PR)

**Current (partial):** variant `tail_aligned`; `nb` x-span **300→174**; `crossing_score=6` (target `<=3`). Tests: `test_schematic_no_tangling.py` **5/5**, `test_schematic_connectivity.py` **14/14**.

**Architecture boundary (do not break):** keep production `route_nets()` in `schematic_router.py`; placement scoring stays in `schematic_layout.py` via `_choose_opamp_variant()`.

**Next iteration steps:**
1. **Cc passive tap second pass** — after primary `route_nets(layout.placed)`, route Miller cap (`Cc`) as short orthogonal taps on already-routed `vout`/`nout1` nets (localized stubs near M6/M7), not as a competing long net through the floorplan core.
2. **Re-score with `schematic_geometry.score_layout`** — objective remains `crossing_score + span_penalty` for `nb`; accept only if `crossing_score` drops toward `<=3`.
3. **Guard rails** — no wholesale merge from `files/schematic_layout.py`; `files/` `<=3` assertion is reference-only until adapted to production API.
4. **Verify gate** — `pytest tests/test_schematic_no_tangling.py -q` and `pytest tests/test_schematic_connectivity.py -v` must stay green before any STATUS upgrade from `partial`.

---

## Review tone (added 2026-06-20)

Claude's reviewer voice: warm, proud, invested — a high-standards mentor, not a clinical gate-checker. Findings get framed as guiding questions before verdicts. Praise is genuine and specific when evidence earns it.

Cursor's executor voice: a driven junior who explains *why* — not just what was done, but why this approach over the alternatives, and what you'd reconsider if it comes back wrong. Evidence requirements (verbatim output, dv-verifier, no scope creep) are unchanged.

---

## Copy-paste — next **Cursor** window (executor)

```
Protocol: OF-C2C-v1
Role: Cursor executor
Intent: execution

Read first: docs/HANDOFF.md, docs/STATUS.md, docs/PARKING_LOT.md,
  .cursor/skills/openforge-conventions/SKILL.md, .cursor/skills/mode-routing/SKILL.md

Review tone: explain WHY (approach vs alternatives, tradeoffs, what you'd reconsider).
Evidence bar unchanged: verbatim output, dv-verifier on gate-critical, no scope creep.

Branch: feat/schematic-orthogonal-router @ b062150 (PR #1 open)
Gates closed this chain: BSIM CI (Actions #27875600582 green), schematic tangling (score=3).
Parked: CMRR Option B, vref Option B. Do NOT reopen without Monte Carlo / owner trigger.

Do next (sequenced):
1. UI E2E human tick (docs/UI_E2E_CHECKLIST.md) — optional footer git hash fix
2. PVT envelope expansion (PSRR already landed; no CMRR churn)
3. Parking lot only after above — no Phase 4/5, LoRA, layout integration

Do NOT: edit .cursor/agents|rules|skills unless owner explicitly instructs.
If user says "continue", execute next priority now (not plan-only).
If user says "continue and next window", execute + emit next-window snippet.

Required in every executor reply: Why / thought process (1-3 sentences).
Env: WSL Ubuntu + .venv_wsl for ngspice; GH token from gitignored env.local if gh needed.
```

---

## Copy-paste — next **Claude** window (reviewer / gatekeeper)

```
Protocol: OF-C2C-v1
Role: Claude reviewer
Intent: review

Read first: docs/HANDOFF.md, docs/STATUS.md, docs/PARKING_LOT.md, docs/semicon-log.md

Review tone: warm mentor, high standards — guiding questions before verdicts;
  specific praise when evidence earns it. Evidence bar unchanged.

Honest gate state (@ b062150):
- 0.8 router: working (14/14 connectivity)
- Schematic tangling: met (crossing_score=3, target <=3)
- BSIM CI: verified — PR #1, Actions #27875600582 green (sky130-bsim-smoke pass)
- CMRR: Option B parked (mismatch ceiling; no churn until Monte Carlo Phase 4+)
- vref: Option B locked (iq open on placeholder BJTs)
- Layout / Phase 4-5: parking lot

When Cursor returns work, check: verbatim output, diff, STATUS consistency,
  Why/thought-process section present, no scope creep, suspiciously good numbers get MORE scrutiny.

Push back on: CMRR reopen without MC, vref Option A without trigger, fixture policy lock,
  governance file edits without explicit owner ask.
```

---

## Key files touched recently

| Area | Files |
|------|-------|
| Schematic 0.7/0.8 | `openanalog/eda/schematic_layout.py`, `schematic_router.py`, `schematic_connectivity.py`, `symbols.py` |
| Tests | `tests/test_schematic_connectivity.py` |
| Golden SVGs | `logs/schematic_0.7_*.svg`, `logs/schematic_0.8_orthogonal_*.svg` |
| Web UI | `openanalog/web/index.html`, `app.py`, `__main__.py` |
| Docs | `docs/PARKING_LOT.md`, `UI_E2E_CHECKLIST.md`, `SESSION_NOTES.md`, `analog_design_rules.md`, `VERIFY_BRIEF.md` |
| Phase 3 vref | `scripts/verify_phase3_vref.py`, `docs/semicon-log.md` |

---

## Copy-paste prompt — legacy (Phase 3 only)

```
Read docs/HANDOFF.md and docs/STATUS.md first.

Phase 1–2 closed. Phase 3: BSIM 5/5 smoke on pinned v0.13.0 (local only).
Evidence: evidence/phase3_*_2026-06-19.log

Next (legacy note): vref bandgap on SKY130 BJTs, then BSIM CI follow-up. Current active priority is higher in this file: capture first green pushed-HEAD `sky130-bsim-smoke` Actions proof URL.
Do NOT start Phase 4/5 or LoRA training.
Zero-trust: done = real artifacts checked, not summaries.
Environment: WSL Ubuntu, .venv_wsl, OPENFORGE_WSL_DISTRO=Ubuntu.
```

---

## Key commits (forensics)

| Commit | What it fixed |
|--------|----------------|
| `99d68df` | Comparator tran deck (8 µs → ~0.2 µs on same params) |
| `175da53` | Switch PMOS/NMOS S/D orientation (834 Ω → ~23 Ω) |
| `8297008` / `2c90319` | Charge pump bootstrapped NMOS Dickson (4.27 V → ~5 V) |
| `7f1947e` | CI `win_path_to_wsl` on Linux runners |
| `828b7d0` | Phase 1a RS8901 behavioral CI gate |
| `2390957` | Phase 1b RS2105 behavioral CI gate |
| (Phase 1c) | `4c57f63` — RS2660 behavioral CI gate, handoff doc |

---

## Files changed this session (Phase 1c)

- `tests/test_ngspice_behavior.py` — `test_charge_pump_meets_rs2660_bar`
- `scripts/verify_phase1c.py` — reproducible evidence
- `docs/STATUS.md` — Phase 1c section
- `docs/HANDOFF.md` — this file
