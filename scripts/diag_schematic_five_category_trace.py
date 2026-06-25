"""Five-category schematic gate — renders SVGs and runs the SVG oracle.

THE gate is scripts/verify_schematic_render.py (parses emitted SVG, not in-memory
wire graph). A category passes iff the oracle exits 0 on its artifact.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openanalog.eda.netlist_graph import parse_spice_devices
from openanalog.eda.schematic_layout import build_schematic_layout, render_schematic_svg
from openanalog.forge.spec_envelopes import DEV_MODE_SPECS
from openanalog.interface.designer import design

VERIFY = ROOT / "scripts" / "verify_schematic_render.py"

CASES = (
    ("opamp", dict(text="RS722 high precision low offset op-amp", budget=40, use_llm=False)),
    ("comparator", dict(category="comparator", inline_spec=DEV_MODE_SPECS["comparator"], budget=40, use_llm=False)),
    ("switch", dict(category="switch", inline_spec=DEV_MODE_SPECS["switch"], budget=40, use_llm=False)),
    ("charge_pump", dict(category="charge_pump", inline_spec=DEV_MODE_SPECS["charge_pump"], budget=40, use_llm=False)),
    ("vref", dict(category="vref", inline_spec="vref=1.2V line_reg<5mV tempco<100ppm iq<200uA", budget=40, use_llm=False)),
)


def trace_category(name: str, kwargs: dict) -> bool:
    result = design(**kwargs)
    devices = parse_spice_devices(result["netlist"])
    svg = render_schematic_svg(devices, result)
    out = ROOT / "logs" / f"schematic_0.9_{name}.svg"
    out.write_text(svg, encoding="utf-8")

    layout = build_schematic_layout(devices, result)
    proc = subprocess.run(
        [sys.executable, str(VERIFY), str(out)],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    oracle_out = (proc.stdout or "") + (proc.stderr or "")
    if oracle_out.strip():
        print(oracle_out.rstrip())

    print(f"\n=== {name} topology={result.get('topology', '?')} ===")
    print(f"  artifact: {out.relative_to(ROOT)}")
    print(f"  dut_devices_placed: {len(layout.placed)}")
    print(f"  floorplan_defined: {layout.floorplan_defined}")
    print(f"  SVG_ORACLE: {'PASS' if proc.returncode == 0 else 'FAIL'} (exit {proc.returncode})")
    return proc.returncode == 0


def main() -> int:
    (ROOT / "logs").mkdir(exist_ok=True)
    results = {name: trace_category(name, kw) for name, kw in CASES}
    all_ok = all(results.values())
    print("\n=== SUMMARY (SVG oracle) ===")
    for name, ok in results.items():
        print(f"  {name}: {'PASS' if ok else 'FAIL'}")
    print(f"ALL_FIVE_CATEGORIES_OK={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
