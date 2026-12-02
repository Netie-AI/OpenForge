# Schematic binary round-trip + hierarchy (2026-07-18)

## Scope
Gate A/B work: Weave/SchemaSeed-style netlist→SVG→pin-graph oracle; hierarchy block views; Window B wiring.

## Verification (parent re-run)
- `python scripts/verify_schematic_roundtrip.py --budget 20` → **ALL_ROUNDTRIP_OK=True** (5/5 device)
- `python scripts/verify_schematic_roundtrip.py --view block --budget 20` → **ALL_ROUNDTRIP_OK=True** (5/5 block)
- `pytest tests/test_schematic_roundtrip.py tests/test_hierarchy.py -q` → **14 passed**
- Artifacts: `logs/schematic_roundtrip_*_{device,block}.svg`, `logs/roundtrip_report.json`

## Fixes uncovered by oracle
1. Switch missing OUT io-stub in `_pin_labels` (SIG/CTRL only).
2. Charge-pump Cboot.clk passive-tap check wrongly required backbone on external IO nets — skip via `_is_external_io_net`.
3. Dickson motif matcher was too loose (matched vref) — require CFLY/CBOOT signatures; add `match_vref_bandgap`.

## Window B
- Collinear overlap fail gate wired into `verify_schematic_connectivity`
- Route-channel reservation: `_foreign_escape_obstacles` margin 3→4
- Placement readability: mirror symmetry + net-overlap terms in `_placement_objective`

## Vision / curriculum
- Synthetic curriculum: `scripts/build_schematic_curriculum.py` (diagnostic only, `fitness_eligible=False`)
- VLM scorecard: `scripts/score_vlm_netlist_proposal.py` (no chat scrape; never winners.jsonl)

## Not verified
- Full `tests/test_schematic_connectivity.py` suite timing (long design() runs) — attach when complete
- Kimi API live scorecard (needs user key)
