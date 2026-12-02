"""Hierarchical motif matching: transistor netlist → block ports.

Rule/graph matching (not ML). Used for block-view schematics and taxonomy tags.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from openanalog.eda.netlist_graph import SpiceDevice, parse_spice_devices
from openanalog.eda.schematic_dut import schematic_devices


@dataclass
class BlockPort:
    name: str  # e.g. IN+, IN-, OUT, VDD, VSS, CLK, VOUT
    net: str


@dataclass
class HierarchyMatch:
    motif: str
    taxonomy: str
    ports: list[BlockPort] = field(default_factory=list)
    devices: list[str] = field(default_factory=list)
    confidence: float = 1.0

    def port_map(self) -> dict[str, str]:
        return {p.name: p.net for p in self.ports}


def _mos(devices: list[SpiceDevice]) -> list[SpiceDevice]:
    return [d for d in devices if d.kind == "M"]


def _caps(devices: list[SpiceDevice]) -> list[SpiceDevice]:
    return [d for d in devices if d.kind == "C"]


def _net_of(dev: SpiceDevice, pin_idx: int) -> str:
    return (dev.nodes[pin_idx] if pin_idx < len(dev.nodes) else "").lower()


def match_opamp_two_stage(devices: list[SpiceDevice]) -> HierarchyMatch | None:
    """Detect Miller two-stage style: ≥4 MOS + Cc between internal/out."""
    mos = _mos(devices)
    caps = _caps(devices)
    if len(mos) < 4:
        return None
    nodes = {n.lower() for d in devices for n in d.nodes}
    has_diff_ins = "vinp" in nodes and "vinn" in nodes
    has_out = "vout" in nodes or "n2" in nodes
    if not (has_diff_ins and has_out):
        return None
    out_net = "vout" if "vout" in nodes else "n2"
    cc = next((c for c in caps if "cc" in c.name.lower() or "cmiller" in c.name.lower()), None)
    ports = [
        BlockPort("IN-", "vinp"),
        BlockPort("IN+", "vinn"),
        BlockPort("OUT", out_net),
        BlockPort("VDD", "vdd" if "vdd" in nodes else "vdd3"),
        BlockPort("VSS", "0"),
    ]
    return HierarchyMatch(
        motif="opamp_two_stage_miller",
        taxonomy="opamp_triangle",
        ports=ports,
        devices=[d.name for d in mos] + ([cc.name] if cc else []),
        confidence=0.9 if cc else 0.75,
    )


def match_comparator_diff_pair(devices: list[SpiceDevice]) -> HierarchyMatch | None:
    mos = _mos(devices)
    nodes = {n.lower() for d in devices for n in d.nodes}
    if len(mos) < 3:
        return None
    if "vinp" not in nodes or "vinn" not in nodes:
        return None
    out_net = "vout" if "vout" in nodes else next((n for n in nodes if n.startswith("out")), "vout")
    return HierarchyMatch(
        motif="comparator_diff_pair",
        taxonomy="comparator_triangle",
        ports=[
            BlockPort("IN-", "vinp"),
            BlockPort("IN+", "vinn"),
            BlockPort("OUT", out_net),
            BlockPort("VDD", "vdd" if "vdd" in nodes else "vdd3"),
            BlockPort("VSS", "0"),
        ],
        devices=[d.name for d in mos],
        confidence=0.8,
    )


def match_dickson_charge_pump(devices: list[SpiceDevice]) -> HierarchyMatch | None:
    """Bootstrapped / flying-cap Dickson stage recognition via name + structure."""
    mos = _mos(devices)
    caps = _caps(devices)
    names = {d.name.upper() for d in devices}
    has_cfly = any(n.startswith("CFLY") or "CFLY" in n for n in names)
    has_boot = any(n.startswith("CBOOT") or n.startswith("DBOOT") for n in names)
    has_clk = any(
        n.lower().startswith("clk") or n.lower().startswith("phi")
        for d in devices
        for n in d.nodes
    )
    # Require flying-cap / bootstrap signatures — do not match arbitrary MOS graphs.
    if len(mos) < 2 or not (has_cfly or has_boot):
        return None
    if not has_clk and not has_boot:
        return None
    nodes = {n.lower() for d in devices for n in d.nodes}
    taxonomy = "dickson_2phase_bootstrap" if has_boot else "flying_cap_dickson"
    out_net = "vout" if "vout" in nodes else ("n2" if "n2" in nodes else "out")
    clk_net = next((n for n in sorted(nodes) if n.startswith("clk") or n.startswith("phi")), "clk1")
    return HierarchyMatch(
        motif="charge_pump_dickson",
        taxonomy=taxonomy,
        ports=[
            BlockPort("VIN", "vdd" if "vdd" in nodes else "vin"),
            BlockPort("CLK", clk_net),
            BlockPort("VOUT", out_net),
            BlockPort("VSS", "0"),
        ],
        devices=[d.name for d in mos + caps],
        confidence=0.85 if has_cfly else 0.7,
    )


def match_vref_bandgap(devices: list[SpiceDevice]) -> HierarchyMatch | None:
    """Bandgap / vref block: BJT stack or named bandgap devices."""
    bjts = [d for d in devices if d.kind == "Q"]
    nodes = {n.lower() for d in devices for n in d.nodes}
    names = {d.name.upper() for d in devices}
    looks_bandgap = len(bjts) >= 2 or any(n.startswith("Q") for n in names)
    has_vref = "vref" in nodes
    if not (looks_bandgap and has_vref):
        return None
    return HierarchyMatch(
        motif="vref_bandgap",
        taxonomy="bandgap_block",
        ports=[
            BlockPort("VDD", "vdd" if "vdd" in nodes else "vdd3"),
            BlockPort("VREF", "vref"),
            BlockPort("VSS", "0"),
        ],
        devices=[d.name for d in devices if d.kind in ("Q", "M", "R")],
        confidence=0.8,
    )


def match_switch_tg(devices: list[SpiceDevice]) -> HierarchyMatch | None:
    mos = _mos(devices)
    nodes = {n.lower() for d in devices for n in d.nodes}
    if len(mos) < 2:
        return None
    if "sig" not in nodes and "out" not in nodes:
        return None
    return HierarchyMatch(
        motif="cmos_transmission_gate",
        taxonomy="analog_switch_block",
        ports=[
            BlockPort("SIG", "sig" if "sig" in nodes else "vin"),
            BlockPort("OUT", "out" if "out" in nodes else "vout"),
            BlockPort("CTRL", "ctrl" if "ctrl" in nodes else "clk"),
            BlockPort("VDD", "vdd" if "vdd" in nodes else "vdd3"),
            BlockPort("VSS", "0"),
        ],
        devices=[d.name for d in mos],
        confidence=0.8,
    )


def infer_hierarchy(
    devices: list[SpiceDevice],
    result: dict[str, Any] | None = None,
) -> HierarchyMatch | None:
    """Pick best motif for DUT devices; prefer topology tag when present."""
    result = result or {}
    topo = str(result.get("topology") or "").lower()
    cat = str(result.get("category") or result.get("circuit_type") or "").lower()
    dut = schematic_devices(devices, result)

    if "miller" in topo or "opamp" in topo or cat == "opamp":
        m = match_opamp_two_stage(dut)
        if m:
            return m
    if "comparator" in topo or cat == "comparator":
        m = match_comparator_diff_pair(dut)
        if m:
            return m
    if "dickson" in topo or "charge_pump" in topo or cat == "charge_pump":
        m = match_dickson_charge_pump(dut)
        if m:
            return m
    if "switch" in topo or "transmission" in topo or cat == "switch":
        m = match_switch_tg(dut)
        if m:
            return m
    if "bandgap" in topo or "vref" in topo or cat == "vref":
        m = match_vref_bandgap(dut)
        if m:
            return m

    for fn in (
        match_opamp_two_stage,
        match_comparator_diff_pair,
        match_dickson_charge_pump,
        match_switch_tg,
        match_vref_bandgap,
    ):
        m = fn(dut)
        if m:
            return m
    return None


def infer_hierarchy_from_result(result: dict[str, Any]) -> HierarchyMatch | None:
    devices = parse_spice_devices(result.get("netlist") or "")
    return infer_hierarchy(devices, result)


def charge_pump_taxonomy(result: dict[str, Any]) -> str:
    """Forge metadata tag for charge-pump family."""
    m = infer_hierarchy_from_result(result)
    if m and m.motif == "charge_pump_dickson":
        return m.taxonomy
    topo = str(result.get("topology") or "")
    if "dickson" in topo.lower():
        return "dickson_2phase_bootstrap"
    return "unknown_charge_pump"


def render_block_svg(result: dict[str, Any], match: HierarchyMatch) -> str:
    """Human block schematic (triangle / stage boxes) with labelled ports."""
    title = f"{match.taxonomy} · {match.motif}"
    ports = match.port_map()
    if match.taxonomy in ("opamp_triangle", "comparator_triangle"):
        label = "OPAMP" if "opamp" in match.taxonomy else "CMP"
        body = f"""
<polygon points="180,70 320,140 180,210" class="dev" fill="#0e131c" stroke="#7aa2ff" stroke-width="2"/>
<text x="200" y="145" class="lbl" fill="#d6deeb" font="12px monospace">{label}</text>
<line x1="60" y1="100" x2="180" y2="100" class="wire" stroke="#5ad1c9" stroke-width="2"/>
<text x="20" y="104" class="dim" fill="#8a97ad" font="10px monospace">IN+</text>
<line x1="60" y1="180" x2="180" y2="180" class="wire" stroke="#5ad1c9" stroke-width="2"/>
<text x="20" y="184" class="dim" fill="#8a97ad" font="10px monospace">IN-</text>
<line x1="320" y1="140" x2="400" y2="140" class="wire" stroke="#5ad1c9" stroke-width="2"/>
<text x="410" y="144" class="dim" fill="#8a97ad" font="10px monospace">OUT</text>
<text x="240" y="40" class="dim" fill="#8a97ad" font="10px monospace">VDD={ports.get('VDD','?')}</text>
<text x="240" y="250" class="dim" fill="#8a97ad" font="10px monospace">VSS={ports.get('VSS','0')}</text>
"""
        # Port net annotations for oracle / debug
        for i, (pname, net) in enumerate(ports.items()):
            body += f'<text x="20" y="{270 + i * 14}" class="dim" fill="#8a97ad" font="9px monospace" data-port="{pname}" data-net="{net}">port {pname}→{net}</text>\n'
        return _block_wrap(460, 340 + 14 * len(ports), body, title)

    if match.motif == "charge_pump_dickson":
        body = """
<rect x="40" y="80" width="50" height="30" class="dev" fill="#0e131c" stroke="#7aa2ff"/>
<text x="48" y="100" class="dim" fill="#8a97ad" font="10px monospace">VIN</text>
"""
        x = 110
        for i in range(2):
            body += f'<rect x="{x}" y="70" width="70" height="50" rx="4" class="dev" fill="#0e131c" stroke="#7aa2ff"/>\n'
            body += f'<text x="{x + 10}" y="100" class="dim" fill="#8a97ad" font="10px monospace">CFLY{i+1}</text>\n'
            body += f'<line x1="{x - 10}" y1="95" x2="{x}" y2="95" stroke="#5ad1c9" stroke-width="2"/>\n'
            x += 90
        body += f'<line x1="{x - 10}" y1="95" x2="{x + 40}" y2="95" stroke="#5ad1c9" stroke-width="2"/>\n'
        body += f'<text x="{x + 50}" y="100" class="dim" fill="#8a97ad" font="10px monospace">VOUT</text>\n'
        body += f'<text x="110" y="50" class="dim" fill="#8a97ad" font="10px monospace">CLK={ports.get("CLK","?")}</text>\n'
        body += f'<text x="20" y="160" class="dim" fill="#8a97ad" font="9px monospace">taxonomy={match.taxonomy}</text>\n'
        for i, (pname, net) in enumerate(ports.items()):
            body += f'<text x="20" y="{180 + i * 14}" class="dim" fill="#8a97ad" font="9px monospace" data-port="{pname}" data-net="{net}">port {pname}→{net}</text>\n'
        return _block_wrap(420, 240 + 14 * len(ports), body, title)

    if match.taxonomy == "bandgap_block":
        body = """
<rect x="140" y="80" width="140" height="70" rx="6" class="box" fill="#121722" stroke="#1e2636"/>
<text x="165" y="120" class="lbl" fill="#d6deeb" font="12px monospace">BANDGAP</text>
"""
        for i, (pname, net) in enumerate(ports.items()):
            body += f'<text x="20" y="{180 + i * 14}" class="dim" fill="#8a97ad" font="9px monospace" data-port="{pname}" data-net="{net}">port {pname}→{net}</text>\n'
        return _block_wrap(420, 220 + 14 * len(ports), body, title)

    # Generic block
    body = f'<rect x="120" y="80" width="160" height="80" rx="6" class="box" fill="#121722" stroke="#1e2636"/>\n'
    body += f'<text x="150" y="125" class="lbl" fill="#d6deeb" font="12px monospace">{match.motif}</text>\n'
    for i, (pname, net) in enumerate(ports.items()):
        body += f'<text x="20" y="{200 + i * 14}" class="dim" fill="#8a97ad" font="9px monospace" data-port="{pname}" data-net="{net}">port {pname}→{net}</text>\n'
    return _block_wrap(420, 220 + 14 * len(ports), body, title)


def _block_wrap(w: int, h: int, body: str, title: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
<style>
  .wire{{stroke:#5ad1c9;stroke-width:2;fill:none}}
  .box{{fill:#121722;stroke:#1e2636;stroke-width:1.5}}
  .dev{{fill:#0e131c;stroke:#7aa2ff;stroke-width:1.5}}
  .lbl{{fill:#d6deeb;font:12px ui-monospace,monospace}}
  .dim{{fill:#8a97ad;font:10px ui-monospace,monospace}}
  .title{{fill:#5ad1c9;font:bold 14px sans-serif}}
</style>
<text x="20" y="24" class="title">{title}</text>
{body}
</svg>"""


def parse_block_ports_from_svg(svg: str) -> dict[str, str]:
    """Extract data-port / data-net annotations from block SVG."""
    import re

    out: dict[str, str] = {}
    for m in re.finditer(r'data-port="([^"]+)"\s+data-net="([^"]+)"', svg):
        out[m.group(1)] = m.group(2).lower()
    return out


def verify_block_port_roundtrip(result: dict[str, Any]) -> list[str]:
    """Block view ports must match motif-inferred nets on the flattened netlist."""
    match = infer_hierarchy_from_result(result)
    if match is None:
        return ["no hierarchy motif matched"]
    from openanalog.eda.schematic import render_svg

    svg = render_svg({**result, "schematic_view": "block"})
    parsed = parse_block_ports_from_svg(svg)
    errors: list[str] = []
    expected = match.port_map()
    for name, net in expected.items():
        got = parsed.get(name)
        if got is None:
            errors.append(f"missing block port annotation: {name}")
        elif got != net.lower():
            errors.append(f"port {name}: svg={got} expected={net.lower()}")
    return errors
