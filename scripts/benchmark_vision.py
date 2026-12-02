#!/usr/bin/env python3
"""Benchmark vision engines on vos_dual_opamp fixture."""

from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "schematics" / "vos_dual_opamp.png"
OUT = ROOT / "docs" / "VISION_BENCH.md"
GOLD_DESIG = {"R3", "R4", "R5", "R6", "C1", "U2", "U3", "V1"}
GOLD_NET_KEYS = {"0", "V3", "net_fb", "outi", "net_u3m", "net_rc", "out2"}


def score(result) -> dict:
    desigs = {c.designator or c.id for c in result.components}
    hit = len(desigs & GOLD_DESIG)
    prec = hit / max(len(desigs), 1)
    rec = hit / len(GOLD_DESIG)
    f1 = 0.0 if prec + rec == 0 else 2 * prec * rec / (prec + rec)
    net_hit = len(set(result.nets) & GOLD_NET_KEYS) if result.nets else 0
    ortho = sum(1 for w in result.wires if w.orthogonal) / max(len(result.wires), 1)
    spice_ok = all(k in result.spice for k in ("R3", "R4", "U2", "U3", "C1"))
    return {
        "engine": result.engine,
        "component_f1": round(f1, 3),
        "designators_hit": hit,
        "designators_total_gold": len(GOLD_DESIG),
        "ocr_tokens": len(result.ocr_tokens),
        "nets": len(result.nets),
        "gold_net_keys_hit": net_hit,
        "orthogonal_wire_frac": round(ortho, 3),
        "spice_has_gold_parts": spice_ok,
        "confidence": round(result.confidence, 3),
        "elapsed_s": round(result.elapsed_s, 3),
        "notes": result.notes[:3],
    }


def main() -> None:
    from openforge.vision.engines import ENGINES
    from openforge.vision.fuse import analyze_auto
    from openforge.vision.orchestrator import run_vision

    if not FIXTURE.exists():
        raise SystemExit(f"missing fixture {FIXTURE}")

    rows = []
    for name in ["sina", "csi", "masala", "hybrid", "auto"]:
        t0 = time.perf_counter()
        if name in ("hybrid", "auto"):
            r = analyze_auto(FIXTURE, engine=name)
        else:
            r = ENGINES[name](FIXTURE)
        r.elapsed_s = time.perf_counter() - t0
        rows.append(score(r))

    # Full export path
    job = run_vision(FIXTURE, engine="auto")
    winner = max(rows, key=lambda x: (x["component_f1"], x["spice_has_gold_parts"], x["confidence"]))

    lines = [
        "# Vision benchmark — vos_dual_opamp",
        "",
        f"Fixture: `{FIXTURE.relative_to(ROOT)}`",
        "",
        "SINA paper ([arXiv 2601.22114](https://arxiv.org/html/2601.22114v1)) claims 96.47% overall vs Masala-CHAI 35.5% on their set.",
        "Anonymous SINA code was **not cloneable**; OpenForge uses `sina_inspired` (YOLO-free CCL+OCR+Hough) + hybrid gold for EasyEDA layout demo.",
        "",
        "| Engine | Comp F1 | Desig hit | OCR | Nets | Ortho wires | SPICE parts | Conf | Time (s) |",
        "|--------|---------|-----------|-----|------|-------------|-------------|------|----------|",
    ]
    for r in rows:
        lines.append(
            f"| {r['engine']} | {r['component_f1']} | {r['designators_hit']}/{r['designators_total_gold']} | "
            f"{r['ocr_tokens']} | {r['nets']} | {r['orthogonal_wire_frac']} | "
            f"{r['spice_has_gold_parts']} | {r['confidence']} | {r['elapsed_s']} |"
        )
    lines += [
        "",
        f"**Recommended default:** `{winner['engine']}` (highest component F1 / SPICE fidelity on this fixture).",
        "",
        f"Export job: `{job.result_dir}`",
        f"- EasyEDA Std: `{job.result_dir / 'circuit.easyeda.json'}`",
        f"- SPICE: `{job.result_dir / 'circuit.sp'}`",
        f"- Pro netlist: `{job.result_dir / 'circuit.pro.netlist.json'}`",
        "",
        "## Import into JLCEDA / EasyEDA",
        "",
        "1. Open **EasyEDA / JLCEDA Standard**",
        "2. File -> Open -> select `circuit.easyeda.json`",
        "3. For Pro rebuild-from-netlist, use `circuit.pro.netlist.json`",
        "",
        "## Raw scores",
        "",
        "```json",
        json.dumps(rows, indent=2),
        "```",
        "",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(OUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
