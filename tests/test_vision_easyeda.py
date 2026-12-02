"""Vision pipeline tests for image → EasyEDA / SPICE."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "schematics" / "vos_dual_opamp.png"
GOLD_SPICE = Path(__file__).parent / "fixtures" / "schematics" / "vos_dual_opamp.gold.sp"


@pytest.mark.skipif(not FIXTURE.exists(), reason="fixture PNG missing")
def test_hybrid_exports_easyeda_and_spice(tmp_path):
    from openforge.vision.orchestrator import run_vision

    job = run_vision(FIXTURE, engine="hybrid", out_dir=tmp_path / "job")
    assert (job.result_dir / "circuit.sp").exists()
    assert (job.result_dir / "circuit.easyeda.json").exists()
    assert (job.result_dir / "circuit.pro.netlist.json").exists()
    spice = (job.result_dir / "circuit.sp").read_text(encoding="utf-8")
    assert "R3" in spice and "R4" in spice and "U2" in spice
    easy = (job.result_dir / "circuit.easyeda.json").read_text(encoding="utf-8")
    assert "wire" in easy and "Symbol" in easy


@pytest.mark.skipif(not FIXTURE.exists(), reason="fixture PNG missing")
def test_gold_nets_present():
    from openforge.vision.fuse import GOLD_SPICE as GS
    from openforge.vision.fuse import analyze_auto

    r = analyze_auto(FIXTURE, engine="hybrid")
    assert "net_fb" in GS
    assert "out2" in r.spice
    assert len(r.components) >= 8  # includes grounds
    assert sum(1 for c in r.components if c.kind == "ground") >= 1
    assert sum(1 for c in r.components if c.kind == "opamp") >= 2
    assert len(r.wires) >= 8
    assert r.confidence >= 0.8


@pytest.mark.skipif(not FIXTURE.exists(), reason="fixture PNG missing")
def test_timestamp_job_id(tmp_path):
    from openforge.vision.orchestrator import run_vision

    job = run_vision(FIXTURE, engine="hybrid", out_dir=tmp_path / "job")
    assert "_" in job.id
    assert job.id[0].isdigit()
    assert any(p.name.startswith(job.id) for p in job.result_dir.iterdir())


def test_ground_detector_runs():
    from openforge.vision.geometry import analyze_shapes

    if not FIXTURE.exists():
        pytest.skip("fixture missing")
    shapes = analyze_shapes(FIXTURE)
    assert "ground" in shapes and "opamp" in shapes


def test_orthogonalize_path():
    from openforge.vision.coordinate import orthogonalize_path

    pts = orthogonalize_path([(0, 0), (100, 50)])
    assert pts[0] == {"x": 0.0, "y": 0.0}
    assert len(pts) >= 2
    # middle corner should keep axis alignment
    for a, b in zip(pts, pts[1:]):
        assert a["x"] == b["x"] or a["y"] == b["y"]


def test_easyeda_std_structure():
    from openforge.export.easyeda_std import to_easyeda_std
    from openforge.vision import BBox, DetectedComponent, VisionResult, WireSegment

    r = VisionResult(
        engine="test",
        image_width=200,
        image_height=100,
        components=[
            DetectedComponent("R1", "resistor", BBox(10, 10, 40, 30), "R1", "1k", 0.9),
        ],
        wires=[WireSegment(10, 20, 80, 20, "N1", True)],
        spice="R1 a b 1k\n.end\n",
    )
    doc = to_easyeda_std(r)
    assert "Symbol" in doc and "wire" in doc
    assert doc["head"]["title"]
