# UI end-to-end checklist (browser — not a report)

**When:** After any change to `openanalog/web/index.html` or web JS.  
**Who:** Human in browser (agent cannot replace this gate).  
**URL:** http://127.0.0.1:8090 (Windows host — 8080 may be blocked; or `python -m openanalog serve --port 8090`)

**Start server (Windows + ngspice via WSL):**
```powershell
$env:OPENFORGE_WSL_DISTRO='Ubuntu'
python -m openanalog serve --host 127.0.0.1 --port 8090
```

---

## Startup

- [x] Page loads without console errors (F12 → Console)
- [x] Header shows **OpenForge** + **OpenForge L1** badge
- [x] **Product type chips** appear (not stuck on “Loading product types…”)
- [x] **Applications** section loads (not stuck on “Loading…”)
- [x] **Achievable ranges** section loads
- [x] Footer shows PDK + ngspice status + git hash

---

## Product selection

- [x] Click **Op-Amp** (or RS321 product chip) — chip highlights active
- [x] Specification textarea fills with sample text
- [x] Click a **use-case card** — spec/budget update

---

## Design flow

- [x] Click **Design Chip** with default op-amp spec
- [x] Status line shows progress then “Design complete” (or clear error)
- [x] Result pane appears (empty state hidden)
- [x] Status banner shows category/topology (not stuck ERROR)
- [x] **Metrics** row shows numbers or explicit “not simulated”
- [x] **Schematic** tab shows SVG (not blank)
- [x] Wires visible; IN+/IN−/OUT labels not overlapping device bodies
- [x] **Netlist** tab has SPICE text
- [x] **Copy SVG** works

---

## Regression traps (this session)

- [x] No infinite “Loading…” — `loadMeta()` has try/catch + visible error
- [x] `loadMeta()` completes — `/api/meta` and `/api/health` return 200 in Network tab

---

## Optional

- [ ] Comparator product → Design Chip → schematic renders
- [x] Planned product (if any) disables Design Chip with message

---

## Pass criteria

**Pass** = all Startup + Product selection + Design flow items checked.  
**Fail** = stop; fix UI before schematic/verifier work. Do not trust pytest alone.

**Demo script (lay audience):** Op-Amp → default RS321 sample → Design Chip (budget 80) → PASS banner + schematic + ngspice metrics.
