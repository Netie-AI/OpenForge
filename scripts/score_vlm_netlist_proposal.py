#!/usr/bin/env python3
"""
Score an external VLM/LLM netlist proposal against the OpenForge round-trip oracle.

Usage (manual / API — no chat scraping):
  python scripts/score_vlm_netlist_proposal.py \\
      --netlist path/to/proposed.sp \\
      --category opamp \\
      --model kimi-k3 \\
      --out logs/vlm_scorecard.json

The proposal is parsed as SPICE; we attach minimal result metadata, render via
``render_svg``, and report binary NED/isomorphism vs the pin graph. Vision
proposals never enter the fitness corpus.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openanalog.eda.schematic_roundtrip import verify_schematic_roundtrip


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--netlist", type=Path, required=True)
    ap.add_argument("--category", default="opamp")
    ap.add_argument("--topology", default="")
    ap.add_argument("--model", default="unknown")
    ap.add_argument("--prompt-id", default="")
    ap.add_argument("--out", type=Path, default=ROOT / "logs" / "vlm_scorecard.json")
    ap.add_argument("--view", default="device", choices=("device", "block"))
    args = ap.parse_args()

    raw = args.netlist.read_text(encoding="utf-8")
    # Allow curriculum JSON samples ({"netlist": "..."}) or raw SPICE.
    if args.netlist.suffix.lower() == ".json":
        payload_in = json.loads(raw)
        netlist = payload_in.get("netlist") or ""
        if not args.topology:
            args.topology = str(payload_in.get("topology") or "")
        if args.category == "opamp" and payload_in.get("category"):
            args.category = str(payload_in["category"])
    else:
        netlist = raw
    result = {
        "netlist": netlist,
        "category": args.category,
        "topology": args.topology or args.category,
        "meets_all": None,
        "schematic_view": args.view,
    }
    report = verify_schematic_roundtrip(result, view=args.view)
    payload = {
        "model": args.model,
        "prompt_id": args.prompt_id,
        "source_netlist": str(args.netlist),
        "fitness_eligible": False,
        "report": report.to_dict(),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"BINARY={'PASS' if report.pass_ else 'FAIL'} ned={report.ned:.4f}")
    print(f"OUT={args.out}")
    return 0 if report.pass_ else 1


if __name__ == "__main__":
    raise SystemExit(main())
