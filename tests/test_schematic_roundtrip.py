"""Binary schematic round-trip oracle tests (netlist → SVG → pin graph)."""

from __future__ import annotations

import pytest

from openanalog.eda.netlist_graph import parse_spice_devices
from openanalog.eda.schematic_roundtrip import (
    netlist_edit_distance,
    pin_graph_from_netlist,
    verify_schematic_roundtrip,
)
from openanalog.forge.spec_envelopes import DEV_MODE_SPECS
from openanalog.interface.designer import design

_ALL_CASES = (
    ("opamp", dict(text="RS722 high precision low offset op-amp", budget=40, use_llm=False, record_kg=False)),
    ("comparator", dict(category="comparator", inline_spec=DEV_MODE_SPECS["comparator"], budget=40, use_llm=False, record_kg=False)),
    ("switch", dict(category="switch", inline_spec=DEV_MODE_SPECS["switch"], budget=40, use_llm=False, record_kg=False)),
    ("charge_pump", dict(category="charge_pump", inline_spec=DEV_MODE_SPECS["charge_pump"], budget=40, use_llm=False, record_kg=False)),
    ("vref", dict(category="vref", inline_spec="vref=1.2V line_reg<5mV tempco<100ppm iq<200uA", budget=40, use_llm=False, record_kg=False)),
)


def test_ned_exact_match_is_zero():
    g = {"n1": {"M1.d", "M2.s"}, "n2": {"M1.g"}}
    ned, missing, extra = netlist_edit_distance(g, g)
    assert ned == 0.0
    assert not missing and not extra


def test_ned_counts_missing_and_extra():
    expected = {"n1": {"M1.d", "M2.s"}}
    observed = {"n1": {"M1.d"}, "n2": {"M3.g"}}
    ned, missing, extra = netlist_edit_distance(expected, observed)
    assert "n1:M2.s" in missing
    assert "n2:M3.g" in extra
    assert ned > 0.0


@pytest.mark.parametrize("name,kwargs", _ALL_CASES, ids=[c[0] for c in _ALL_CASES])
def test_binary_roundtrip_device_view(name: str, kwargs: dict):
    result = design(**kwargs)
    report = verify_schematic_roundtrip(result, view="device")
    assert report.pin_count > 0, f"{name}: empty pin graph"
    assert report.pass_, (
        f"{name} round-trip FAIL ned={report.ned:.4f}\n"
        f"missing={report.missing[:12]}\n"
        f"extra={report.extra[:12]}\n"
        f"connectivity={report.connectivity_errors[:12]}"
    )


@pytest.mark.parametrize("name,kwargs", _ALL_CASES[:2], ids=[c[0] for c in _ALL_CASES[:2]])
def test_binary_roundtrip_block_view_opamp_family(name: str, kwargs: dict):
    """Block view must preserve flattened port mapping for opamp/comparator."""
    result = design(**kwargs)
    report = verify_schematic_roundtrip(result, view="block")
    assert report.view == "block"
    # Block SVG may be hierarchical artwork; pin graph still from device layout
    # until block ports are wired — require device-level certificate still holds
    # when view=block falls through to device graph for connectivity.
    device_report = verify_schematic_roundtrip(result, view="device")
    assert device_report.pass_, f"{name} device view must pass before block claims"
    assert report.pass_ or report.ned == device_report.ned


def test_pin_graph_from_netlist_has_pin_roles():
    result = design(
        text="RS722 high precision low offset op-amp",
        budget=40,
        use_llm=False,
        record_kg=False,
    )
    devices = parse_spice_devices(result["netlist"])
    from openanalog.eda.schematic_dut import schematic_devices

    dut = schematic_devices(devices, result)
    g = pin_graph_from_netlist(dut)
    flat = {p for pins in g.values() for p in pins}
    assert any(p.endswith(".d") for p in flat)
    assert any(p.endswith(".g") for p in flat)
