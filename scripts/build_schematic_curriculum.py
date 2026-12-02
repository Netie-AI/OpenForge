#!/usr/bin/env python3
"""
Build OpenForge-synthetic SVG↔netlist curriculum (simple → hard).

Diagnostic / self-distillation only — NEVER writes fitness=1 winners.jsonl.
Each sample: forge netlist + device SVG + pin-graph label + round-trip NED.

Run:
  python scripts/build_schematic_curriculum.py --out data/curriculum/schematic_v1
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openanalog.eda.schematic import render_svg
from openanalog.eda.schematic_roundtrip import pin_graph_from_netlist, verify_schematic_roundtrip
from openanalog.eda.schematic_dut import schematic_devices
from openanalog.eda.netlist_graph import parse_spice_devices
from openanalog.forge.spec_envelopes import DEV_MODE_SPECS
from openanalog.interface.designer import design

# Simple → hard curriculum ladder (diagnostic only).
LEVELS = (
    ("L1_switch", dict(category="switch", inline_spec=DEV_MODE_SPECS["switch"], budget=20, use_llm=False, record_kg=False)),
    ("L2_comparator", dict(category="comparator", inline_spec=DEV_MODE_SPECS["comparator"], budget=20, use_llm=False, record_kg=False)),
    ("L3_opamp", dict(text="RS722 high precision low offset op-amp", budget=20, use_llm=False, record_kg=False)),
    ("L4_charge_pump", dict(category="charge_pump", inline_spec=DEV_MODE_SPECS["charge_pump"], budget=20, use_llm=False, record_kg=False)),
    ("L5_vref", dict(category="vref", inline_spec="vref=1.2V line_reg<5mV tempco<100ppm iq<200uA", budget=20, use_llm=False, record_kg=False)),
)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "curriculum" / "schematic_v1")
    args = ap.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "svg").mkdir(exist_ok=True)

    index = []
    for level, kwargs in LEVELS:
        print(f"=== {level} ===")
        result = design(**kwargs)
        report = verify_schematic_roundtrip(result, view="device")
        svg = render_svg({**result, "schematic_view": "device"})
        svg_path = args.out / "svg" / f"{level}.svg"
        svg_path.write_text(svg, encoding="utf-8")
        devices = parse_spice_devices(result.get("netlist") or "")
        dut = schematic_devices(devices, result)
        pin_graph = {n: sorted(pins) for n, pins in pin_graph_from_netlist(dut).items()}
        sample = {
            "level": level,
            "topology": result.get("topology"),
            "category": result.get("category"),
            "netlist": result.get("netlist"),
            "pin_graph": pin_graph,
            "roundtrip_pass": report.pass_,
            "ned": report.ned,
            "svg": str(svg_path.relative_to(ROOT)),
            "corpus": "diagnostic_curriculum",
            "fitness_eligible": False,
        }
        sample_path = args.out / f"{level}.json"
        sample_path.write_text(json.dumps(sample, indent=2), encoding="utf-8")
        sp_path = args.out / f"{level}.sp"
        sp_path.write_text(result.get("netlist") or "", encoding="utf-8")
        index.append(
            {
                "level": level,
                "pass": report.pass_,
                "ned": report.ned,
                "sample": str(sample_path.relative_to(ROOT)),
                "netlist_sp": str(sp_path.relative_to(ROOT)),
            }
        )
        print(f"  BINARY={'PASS' if report.pass_ else 'FAIL'} ned={report.ned:.4f}")

    idx_path = args.out / "index.json"
    idx_path.write_text(json.dumps(index, indent=2), encoding="utf-8")
    print(f"INDEX={idx_path}")
    print("NOTE: diagnostic only — not written to data/training/winners.jsonl")
    return 0 if all(x["pass"] for x in index) else 1


if __name__ == "__main__":
    raise SystemExit(main())
