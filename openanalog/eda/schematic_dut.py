"""Separate DUT schematic view from simulation testbench elements.

Ngspice netlists include bench loads, stimulus sources, and measurement decks.
The schematic renderer shows the design-under-test only — same connectivity rules
apply on the filtered device set for LVS-precursor checks.
"""

from __future__ import annotations

from openanalog.eda.netlist_graph import SpiceDevice

# Resistors/caps used only as bench fixtures (not on-chip DUT).
_TESTBENCH_PASSIVE_NAMES = frozenset({"RLOAD", "CLOAD", "ILOAD"})

# Topologies where Cout is on-chip output filter (keep in DUT view).
_COUT_IS_DUT = frozenset({"dickson_charge_pump"})


def is_schematic_testbench(dev: SpiceDevice, *, topology: str = "") -> bool:
    """True if this parsed device is simulation harness, not DUT artwork."""
    topo = (topology or "").lower()
    name = dev.name.upper()
    if dev.kind == "V":
        return True
    if dev.kind == "R" and name in _TESTBENCH_PASSIVE_NAMES:
        return True
    if dev.kind == "C" and name == "CLOAD":
        return True
    if dev.kind == "C" and name == "COUT" and topo not in _COUT_IS_DUT:
        return True
    if dev.kind == "I" and name in {"ILOAD"}:
        return True
    return False


def dut_devices_for_schematic(
    devices: list[SpiceDevice],
    *,
    topology: str = "",
) -> list[SpiceDevice]:
    """Devices to place/route in the schematic SVG (DUT only)."""
    topo = (topology or "").lower()
    out: list[SpiceDevice] = []
    for dev in devices:
        if is_schematic_testbench(dev, topology=topo):
            continue
        out.append(dev)
    return out


def _sky130_vref_devices() -> list[SpiceDevice]:
    """Bandgap netlist for schematic when bundled models defer vref emit."""
    from openanalog.eda.netlist_graph import parse_spice_devices
    from openanalog.forge.topologies.vref import VRefParams, VRefTopology
    from openanalog.sim.models import active_model_set, set_active_model_set

    prev = active_model_set()
    set_active_model_set("sky130")
    try:
        netlist = VRefTopology().emit_netlist(VRefParams())
        return parse_spice_devices(netlist)
    finally:
        set_active_model_set(prev)


def schematic_devices(
    devices: list[SpiceDevice],
    result: dict | None = None,
) -> list[SpiceDevice]:
    """DUT-only device list for schematic layout, connectivity, and SVG."""
    result = result or {}
    topo = str(result.get("topology") or result.get("category") or "")
    dut = dut_devices_for_schematic(devices, topology=topo)
    if len(dut) < 2 and topo.lower() == "sky130_bandgap":
        dut = dut_devices_for_schematic(_sky130_vref_devices(), topology=topo)
    return dut
