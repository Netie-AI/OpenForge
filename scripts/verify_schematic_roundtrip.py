#!/usr/bin/env python3
"""
verify_schematic_roundtrip.py — binary netlist↔SVG connectivity certificate.

Pattern: Weave/SchemaSeed — forge netlist → render_svg (browser path) →
re-parse wire graph → exact pin/net adjacency. Graded NED is diagnostic only.

Run:
  python scripts/verify_schematic_roundtrip.py
  python scripts/verify_schematic_roundtrip.py opamp charge_pump
  python scripts/verify_schematic_roundtrip.py --json-out logs/roundtrip_report.json

Exit 0 iff every selected category PASSes binary round-trip.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openanalog.eda.schematic_roundtrip import roundtrip_category, verify_schematic_roundtrip
from openanalog.forge.spec_envelopes import DEV_MODE_SPECS

CASES: dict[str, dict] = {
    "opamp": dict(text="RS722 high precision low offset op-amp", budget=40, use_llm=False, record_kg=False),
    "comparator": dict(
        category="comparator",
        inline_spec=DEV_MODE_SPECS["comparator"],
        budget=40,
        use_llm=False,
        record_kg=False,
    ),
    "switch": dict(
        category="switch",
        inline_spec=DEV_MODE_SPECS["switch"],
        budget=40,
        use_llm=False,
        record_kg=False,
    ),
    "charge_pump": dict(
        category="charge_pump",
        inline_spec=DEV_MODE_SPECS["charge_pump"],
        budget=40,
        use_llm=False,
        record_kg=False,
    ),
    "vref": dict(
        category="vref",
        inline_spec="vref=1.2V line_reg<5mV tempco<100ppm iq<200uA",
        budget=40,
        use_llm=False,
        record_kg=False,
    ),
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("categories", nargs="*", help="Subset of categories (default: all five)")
    ap.add_argument("--view", default="device", choices=("device", "block"))
    ap.add_argument("--json-out", type=Path, default=None)
    ap.add_argument("--svg-dir", type=Path, default=ROOT / "logs")
    ap.add_argument("--budget", type=int, default=None, help="Override forge budget")
    args = ap.parse_args()

    names = args.categories or list(CASES.keys())
    reports = []
    all_ok = True
    args.svg_dir.mkdir(parents=True, exist_ok=True)

    for name in names:
        if name not in CASES:
            print(f"UNKNOWN category: {name}", file=sys.stderr)
            all_ok = False
            continue
        kwargs = dict(CASES[name])
        if args.budget is not None:
            kwargs["budget"] = args.budget
        print(f"=== roundtrip {name} view={args.view} ===")
        result, report = roundtrip_category(name, kwargs, view=args.view)
        reports.append(report.to_dict())
        svg_path = args.svg_dir / f"schematic_roundtrip_{name}_{args.view}.svg"
        svg_path.write_text(result.get("schematic_svg") or "", encoding="utf-8")
        status = "PASS" if report.pass_ else "FAIL"
        print(f"  topology={report.topology}")
        print(f"  BINARY={status} ned={report.ned:.4f} pins={report.pin_count} nets={report.net_count}")
        print(f"  artifact={svg_path.relative_to(ROOT)}")
        if report.missing:
            print(f"  missing({len(report.missing)}): {report.missing[:8]}")
        if report.extra:
            print(f"  extra({len(report.extra)}): {report.extra[:8]}")
        if report.connectivity_errors:
            print(f"  connectivity_errors({len(report.connectivity_errors)}):")
            for e in report.connectivity_errors[:10]:
                print(f"    - {e}")
        all_ok = all_ok and report.pass_

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(reports, indent=2), encoding="utf-8")
        print(f"JSON={args.json_out}")

    print(f"\nALL_ROUNDTRIP_OK={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
