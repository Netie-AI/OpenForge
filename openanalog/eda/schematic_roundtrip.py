"""Binary schematic round-trip oracle (Weave/SchemaSeed pattern).

Forge SPICE netlist → browser render path (`render_svg`) → re-parse wire graph
→ compare pin/net adjacency. Geometry aesthetics are ignored; connectivity + pin
roles are the certificate.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any

from openanalog.eda.netlist_graph import SpiceDevice, parse_spice_devices
from openanalog.eda.schematic import render_svg
from openanalog.eda.schematic_connectivity import (
    netlist_adjacency,
    parse_wire_segments,
    schematic_adjacency_from_wires,
    verify_schematic_connectivity,
)
from openanalog.eda.schematic_dut import schematic_devices
from openanalog.eda.schematic_layout import build_schematic_layout
from openanalog.eda.symbols import terminal_refs


@dataclass
class RoundTripReport:
    """Binary connectivity certificate plus graded NED diagnostics."""

    category: str
    topology: str
    pass_: bool
    ned: float
    missing: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    connectivity_errors: list[str] = field(default_factory=list)
    svg_bytes: int = 0
    dut_devices: int = 0
    net_count: int = 0
    pin_count: int = 0
    view: str = "device"

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["pass"] = d.pop("pass_")
        return d

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


def pin_graph_from_netlist(devices: list[SpiceDevice]) -> dict[str, set[str]]:
    """Net → set of 'INSTANCE.pin' strings (DUT pin roles only)."""
    adj = netlist_adjacency(devices)
    out: dict[str, set[str]] = {}
    for net, pins in adj.items():
        if net == "0":
            continue
        out[net] = {p[0] for p in pins}
    return out


def pin_graph_from_svg(
    devices: list[SpiceDevice],
    result: dict[str, Any],
    svg: str,
) -> dict[str, set[str]]:
    """Reconstruct net → pin sets from emitted SVG wires + placed terminals."""
    layout = build_schematic_layout(devices, result)
    segments = parse_wire_segments(svg)
    sch = schematic_adjacency_from_wires(layout.placed, segments)
    out: dict[str, set[str]] = {}
    for net, pins in sch.items():
        if net == "0":
            continue
        out[net] = {p[0] for p in pins}
    return out


def netlist_edit_distance(
    expected: dict[str, set[str]],
    observed: dict[str, set[str]],
) -> tuple[float, list[str], list[str]]:
    """Graded NED in [0, 1]; 0 = exact match.

    NED = (missing_pin_assignments + extra_pin_assignments) / max(1, 2 * |E|)
    where |E| is the number of (net, pin) incidences in the expected graph.
    """
    missing: list[str] = []
    extra: list[str] = []
    expected_edges = 0
    for net, pins in expected.items():
        expected_edges += len(pins)
        obs = observed.get(net, set())
        for pin in sorted(pins - obs):
            missing.append(f"{net}:{pin}")
        for pin in sorted(obs - pins):
            extra.append(f"{net}:{pin}")
    for net, pins in observed.items():
        if net not in expected:
            for pin in sorted(pins):
                extra.append(f"{net}:{pin}")
    denom = max(1, 2 * expected_edges)
    ned = (len(missing) + len(extra)) / denom
    return min(1.0, ned), missing, extra


def _placed_pin_names(devices: list[SpiceDevice], result: dict[str, Any]) -> set[str]:
    layout = build_schematic_layout(devices, result)
    names: set[str] = set()
    for pd in layout.placed:
        for _, pin, _ in terminal_refs(pd.dev, pd.origin, mirror=pd.mirror):
            names.add(f"{pd.dev.name.upper()}.{pin}")
    return names


def verify_schematic_roundtrip(
    result: dict[str, Any],
    *,
    view: str = "device",
) -> RoundTripReport:
    """Binary round-trip: render_svg → wire pin graph vs DUT netlist pin graph.

    ``view=device``: transistor pin/net adjacency certificate.
    ``view=block``: hierarchy port annotations must match motif nets; device
    connectivity gate must still be clean on the underlying netlist.
    """
    category = str(result.get("category") or result.get("circuit_type") or "unknown")
    topology = str(result.get("topology") or "")
    netlist = result.get("netlist") or ""
    devices = parse_spice_devices(netlist)
    dut = schematic_devices(devices, result)

    # Browser path: same entry as web UI.
    render_result = dict(result)
    render_result["schematic_view"] = view
    svg = render_svg(render_result)
    conn_errors = verify_schematic_connectivity(devices, result)

    if view == "block":
        from openanalog.eda.hierarchy import (
            infer_hierarchy_from_result,
            parse_block_ports_from_svg,
            verify_block_port_roundtrip,
        )

        match = infer_hierarchy_from_result(result)
        port_errors = verify_block_port_roundtrip(result)
        parsed = parse_block_ports_from_svg(svg)
        expected_ports = match.port_map() if match else {}
        missing = [f"port:{k}" for k in expected_ports if k not in parsed]
        extra = [f"port:{k}" for k in parsed if k not in expected_ports]
        for k, net in expected_ports.items():
            if k in parsed and parsed[k] != net.lower():
                missing.append(f"{k}:{net}")
                extra.append(f"{k}:{parsed[k]}")
        # Port NED over port count
        denom = max(1, 2 * len(expected_ports))
        ned = min(1.0, (len(missing) + len(extra)) / denom)
        binary_ok = not port_errors and not conn_errors
        return RoundTripReport(
            category=category,
            topology=topology,
            pass_=binary_ok,
            ned=ned,
            missing=missing + port_errors,
            extra=extra,
            connectivity_errors=conn_errors,
            svg_bytes=len(svg.encode("utf-8")),
            dut_devices=len(dut),
            net_count=len(expected_ports),
            pin_count=len(expected_ports),
            view=view,
        )

    placed_names = _placed_pin_names(devices, result)
    expected_full = pin_graph_from_netlist(dut)
    expected = {
        net: {p for p in pins if p in placed_names}
        for net, pins in expected_full.items()
        if {p for p in pins if p in placed_names}
    }
    observed = pin_graph_from_svg(devices, result, svg)
    # Restrict observed to placed pins (ignore rail-only artifacts).
    observed = {
        net: {p for p in pins if p in placed_names}
        for net, pins in observed.items()
        if {p for p in pins if p in placed_names}
    }

    ned, missing, extra = netlist_edit_distance(expected, observed)
    # Binary pass: exact pin/net match AND existing connectivity gate clean.
    binary_ok = not missing and not extra and not conn_errors

    pin_count = sum(len(v) for v in expected.values())
    return RoundTripReport(
        category=category,
        topology=topology,
        pass_=binary_ok,
        ned=ned,
        missing=missing,
        extra=extra,
        connectivity_errors=conn_errors,
        svg_bytes=len(svg.encode("utf-8")),
        dut_devices=len(dut),
        net_count=len(expected),
        pin_count=pin_count,
        view=view,
    )


def roundtrip_category(
    name: str,
    kwargs: dict[str, Any],
    *,
    view: str = "device",
) -> tuple[dict[str, Any], RoundTripReport]:
    """Run forge design + round-trip for one category."""
    from openanalog.interface.designer import design

    result = design(**kwargs)
    report = verify_schematic_roundtrip(result, view=view)
    return result, report
