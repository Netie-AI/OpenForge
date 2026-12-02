"""Hierarchy motif matching and block-view port round-trip."""

from __future__ import annotations

import pytest

from openanalog.eda.hierarchy import (
    charge_pump_taxonomy,
    infer_hierarchy_from_result,
    verify_block_port_roundtrip,
)
from openanalog.eda.schematic_roundtrip import verify_schematic_roundtrip
from openanalog.forge.spec_envelopes import DEV_MODE_SPECS
from openanalog.interface.designer import design


@pytest.fixture(scope="module")
def opamp_result():
    return design(
        text="RS722 high precision low offset op-amp",
        budget=40,
        use_llm=False,
        record_kg=False,
    )


@pytest.fixture(scope="module")
def charge_pump_result():
    return design(
        category="charge_pump",
        inline_spec=DEV_MODE_SPECS["charge_pump"],
        budget=40,
        use_llm=False,
        record_kg=False,
    )


def test_opamp_motif_maps_triangle_ports(opamp_result):
    m = infer_hierarchy_from_result(opamp_result)
    assert m is not None
    assert m.taxonomy == "opamp_triangle"
    ports = m.port_map()
    assert ports["IN-"] == "vinp"
    assert ports["IN+"] == "vinn"
    assert ports["OUT"] in ("vout", "n2")


def test_opamp_block_view_roundtrip(opamp_result):
    errors = verify_block_port_roundtrip(opamp_result)
    assert not errors, errors
    report = verify_schematic_roundtrip(opamp_result, view="block")
    assert report.pass_, f"block FAIL missing={report.missing} extra={report.extra}"


def test_charge_pump_taxonomy_dickson(charge_pump_result):
    tag = charge_pump_taxonomy(charge_pump_result)
    assert "dickson" in tag or "flying" in tag
    m = infer_hierarchy_from_result(charge_pump_result)
    assert m is not None
    assert m.motif == "charge_pump_dickson"


def test_charge_pump_block_view_roundtrip(charge_pump_result):
    report = verify_schematic_roundtrip(charge_pump_result, view="block")
    assert report.pass_, f"block FAIL missing={report.missing} conn={report.connectivity_errors[:5]}"
