"""
PCB Layer Renderer — parse .kicad_pcb (sexpr) and produce per-layer, per-net colored PNGs.

Usage:
    python render_pcb.py <input.kicad_pcb> [--output-dir <dir>] [--layers F.Cu B.Cu] [--dpi 150]

Route 3: direct sexpr parsing, no KiCad dependency.
"""

import re
import sys
import os
import math
import argparse
from dataclasses import dataclass, field
from typing import Optional

import matplotlib
matplotlib.use("Agg")  # headless
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Polygon
import numpy as np


# ──────────────────────────────────────────────────────────
# Data classes
# ──────────────────────────────────────────────────────────

@dataclass
class Pad:
    number: str
    pad_type: str        # smd, thru_hole, np_thru_hole, connect
    shape: str           # rect, circle, oval, roundrect, custom
    x: float
    y: float
    angle: float         # degrees
    size_x: float
    size_y: float
    drill: float
    layers: list[str]
    net: str

@dataclass
class Footprint:
    lib_id: str
    ref: str
    value: str
    x: float
    y: float
    angle: float         # degrees
    layer: str
    pads: list[Pad] = field(default_factory=list)
    # Silk/courtyard lines for outline drawing
    silk_lines: list = field(default_factory=list)
    courtyard_rects: list = field(default_factory=list)

@dataclass
class Segment:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str
    net: str

@dataclass
class Via:
    x: float
    y: float
    size: float
    drill: float
    layers: list[str]    # e.g. ["F.Cu", "B.Cu"]
    net: str

@dataclass
class Zone:
    net: str
    layer: str
    # Simplified: just store the polygon outline
    outline: list[tuple[float, float]] = field(default_factory=list)

@dataclass
class BoardEdge:
    lines: list = field(default_factory=list)     # [(x1,y1,x2,y2)]
    arcs: list = field(default_factory=list)      # [(sx,sy,mx,my,ex,ey)]

@dataclass
class PCB:
    footprints: list[Footprint] = field(default_factory=list)
    segments: list[Segment] = field(default_factory=list)
    vias: list[Via] = field(default_factory=list)
    zones: list[Zone] = field(default_factory=list)
    edge: BoardEdge = field(default_factory=BoardEdge)
    layers: list[str] = field(default_factory=list)
    all_nets: set = field(default_factory=set)


# ──────────────────────────────────────────────────────────
# Parser
# ──────────────────────────────────────────────────────────

def parse_pcb(path: str) -> PCB:
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    pcb = PCB()

    # Layer list
    pcb.layers = re.findall(r'\(\d+\s+"([^"]+)"\s+signal', content)

    # All nets
    pcb.all_nets = set(re.findall(r'\(net\s+"([^"]+)"\)', content))
    # Remove unconnected nets
    pcb.all_nets = {n for n in pcb.all_nets if not n.startswith("unconnected")}

    # Footprints
    _parse_footprints(content, pcb)

    # Segments
    _parse_segments(content, pcb)

    # Vias
    _parse_vias(content, pcb)

    # Zones (simplified — just outline polygon)
    _parse_zones(content, pcb)

    # Board edge
    _parse_edge(content, pcb)

    return pcb


def _parse_footprints(content: str, pcb: PCB):
    """Parse footprint blocks."""
    # Split by footprint keyword
    fp_starts = [m.start() for m in re.finditer(r"\(footprint\s+", content)]
    for i, start in enumerate(fp_starts):
        end = fp_starts[i + 1] if i + 1 < len(fp_starts) else len(content)
        block = content[start:end]

        # Lib ID
        lib_m = re.search(r'\(footprint\s+"([^"]+)"', block)
        lib_id = lib_m.group(1) if lib_m else "unknown"

        # Reference
        ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
        ref = ref_m.group(1) if ref_m else "?"

        # Value
        val_m = re.search(r'\(property\s+"Value"\s+"([^"]+)"', block)
        value = val_m.group(1) if val_m else ""

        # Position
        at_m = re.search(r"\(at\s+([\d.+-]+)\s+([\d.+-]+)(?:\s+([\d.+-]+))?", block)
        if at_m:
            fx, fy, fa = float(at_m.group(1)), float(at_m.group(2)), float(at_m.group(3) or 0)
        else:
            fx, fy, fa = 0, 0, 0

        # Layer
        layer_m = re.search(r'\(layer\s+"([^"]+)"', block)
        layer = layer_m.group(1) if layer_m else "F.Cu"

        fp = Footprint(lib_id=lib_id, ref=ref, value=value,
                       x=fx, y=fy, angle=fa, layer=layer)

        # Pads
        pad_blocks = re.finditer(r"\(pad\s+", block)
        for pm in pad_blocks:
            pad_text = _extract_sexp(block, pm.start())
            pad = _parse_pad(pad_text, fx, fy, fa)
            if pad:
                fp.pads.append(pad)

        # Silk lines for outline
        for sl in re.finditer(
            r'\(fp_line\s+'
            r"\(start\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
            r"\(end\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
            r'.*?\(layer\s+"([^"]+)"\)',
            block, re.DOTALL
        ):
            sx, sy = float(sl.group(1)), float(sl.group(2))
            ex, ey = float(sl.group(3)), float(sl.group(4))
            lyr = sl.group(5)
            if "Silk" in lyr or "Fab" in lyr:
                # Transform to absolute coords
                ax, ay = _transform(sx, sy, fx, fy, fa)
                bx, by = _transform(ex, ey, fx, fy, fa)
                fp.silk_lines.append((ax, ay, bx, by))

        # Courtyard rects
        for cr in re.finditer(
            r'\(fp_rect\s+'
            r"\(start\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
            r"\(end\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
            r'.*?\(layer\s+"([^"]+)"\)',
            block, re.DOTALL
        ):
            if "CrtYd" in cr.group(5):
                sx, sy = float(cr.group(1)), float(cr.group(2))
                ex, ey = float(cr.group(3)), float(cr.group(4))
                ax, ay = _transform(sx, sy, fx, fy, fa)
                bx, by = _transform(ex, ey, fx, fy, fa)
                fp.courtyard_rects.append((ax, ay, bx, by))

        pcb.footprints.append(fp)


def _parse_pad(text: str, fp_x: float, fp_y: float, fp_angle: float) -> Optional[Pad]:
    """Parse a single (pad ...) block."""
    # Pad header: (pad "1" smd roundrect
    hdr = re.search(
        r'\(pad\s+"?([^"\s]+)"?\s+(\w+)\s+(\w+)', text
    )
    if not hdr:
        return None

    num, ptype, shape = hdr.group(1), hdr.group(2), hdr.group(3)

    # Position (relative to footprint)
    at_m = re.search(r"\(at\s+([\d.+-]+)\s+([\d.+-]+)(?:\s+([\d.+-]+))?", text)
    if at_m:
        px, py = float(at_m.group(1)), float(at_m.group(2))
        pa = float(at_m.group(3) or 0)
    else:
        px, py, pa = 0, 0, 0

    # Transform to absolute
    ax, ay = _transform(px, py, fp_x, fp_y, fp_angle)
    total_angle = fp_angle + pa

    # Size
    sz = re.search(r"\(size\s+([\d.+-]+)\s+([\d.+-]+)\)", text)
    size_x = float(sz.group(1)) if sz else 0.5
    size_y = float(sz.group(2)) if sz else 0.5

    # Drill
    drill_m = re.search(r"\(drill(?:\s+([\d.+-]+))?", text)
    drill = float(drill_m.group(1)) if drill_m and drill_m.group(1) else 0

    # Layers
    layers_m = re.search(r"\(layers?\s+((?:\"[^\"]+\"\s*)+)\)", text)
    layers = re.findall(r'"([^"]+)"', layers_m.group(1)) if layers_m else []

    # Net
    net_m = re.search(r'\(net\s+"([^"]+)"\)', text)
    net = net_m.group(1) if net_m else ""

    return Pad(
        number=num, pad_type=ptype, shape=shape,
        x=ax, y=ay, angle=total_angle,
        size_x=size_x, size_y=size_y,
        drill=drill, layers=layers, net=net,
    )


def _parse_segments(content: str, pcb: PCB):
    """Parse (segment ...) blocks."""
    pat = re.compile(
        r"\(segment\s+"
        r"\(start\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r"\(end\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r"\(width\s+([\d.+-]+)\)\s+"
        r'\(layer\s+"([^"]+)"\)\s+'
        r'\(net\s+"([^"]+)"\)',
        re.DOTALL,
    )
    for m in pat.finditer(content):
        pcb.segments.append(Segment(
            x1=float(m.group(1)), y1=float(m.group(2)),
            x2=float(m.group(3)), y2=float(m.group(4)),
            width=float(m.group(5)),
            layer=m.group(6), net=m.group(7),
        ))


def _parse_vias(content: str, pcb: PCB):
    """Parse (via ...) blocks."""
    pat = re.compile(
        r"\(via\s+"
        r"\(at\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r"\(size\s+([\d.+-]+)\)\s+"
        r"\(drill\s+([\d.+-]+)\)\s*"
        r"\(layers?\s+((?:\"[^\"]+\"\s*)+)\)"
        r'.*?\(net\s+"([^"]+)"\)',
        re.DOTALL,
    )
    for m in pat.finditer(content):
        layers = re.findall(r'"([^"]+)"', m.group(5))
        pcb.vias.append(Via(
            x=float(m.group(1)), y=float(m.group(2)),
            size=float(m.group(3)), drill=float(m.group(4)),
            layers=layers, net=m.group(6),
        ))


def _parse_zones(content: str, pcb: PCB):
    """Parse (zone ...) blocks — extract outline polygon only."""
    zone_starts = [m.start() for m in re.finditer(r"\(zone\s+", content)]
    for start in zone_starts:
        block = _extract_sexp(content, start)

        net_m = re.search(r'\(net\s+"([^"]+)"\)', block)
        net = net_m.group(1) if net_m else ""

        layer_m = re.search(r'\(layer\s+"([^"]+)"\)', block)
        layer = layer_m.group(1) if layer_m else ""

        # Find filled polygon
        poly_m = re.search(
            r"\(filled_polygon\s+"
            r"\(layer\s+\"[^\"]+\"\)\s+"
            r"\(pts\s+"
            r"((?:\(xy\s+[\d.+-]+\s+[\d.+-]+\)\s*)+)"
            r"\)",
            block, re.DOTALL,
        )
        if poly_m:
            pts = re.findall(r"\(xy\s+([\d.+-]+)\s+([\d.+-]+)\)", poly_m.group(1))
            outline = [(float(x), float(y)) for x, y in pts]
            pcb.zones.append(Zone(net=net, layer=layer, outline=outline))


def _parse_edge(content: str, pcb: PCB):
    """Parse board edge from gr_line / gr_arc on Edge.Cuts."""
    for m in re.finditer(
        r'\(gr_line\s+'
        r"\(start\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r"\(end\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r'\(layer\s+"Edge\.Cuts"\)',
        content, re.DOTALL,
    ):
        pcb.edge.lines.append((
            float(m.group(1)), float(m.group(2)),
            float(m.group(3)), float(m.group(4)),
        ))

    for m in re.finditer(
        r'\(gr_arc\s+'
        r"\(start\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r"\(mid\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r"\(end\s+([\d.+-]+)\s+([\d.+-]+)\)\s+"
        r'\(layer\s+"Edge\.Cuts"\)',
        content, re.DOTALL,
    ):
        pcb.edge.arcs.append((
            float(m.group(1)), float(m.group(2)),
            float(m.group(3)), float(m.group(4)),
            float(m.group(5)), float(m.group(6)),
        ))


# ──────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────

def _transform(rx: float, ry: float, tx: float, ty: float, angle_deg: float) -> tuple[float, float]:
    """Rotate (rx,ry) by angle_deg then translate by (tx,ty)."""
    a = math.radians(angle_deg)
    x = rx * math.cos(a) - ry * math.sin(a) + tx
    y = rx * math.sin(a) + ry * math.cos(a) + ty
    return x, y


def _extract_sexp(text: str, start: int) -> str:
    """Extract a balanced sexp starting at text[start] == '('."""
    depth = 0
    i = start
    while i < len(text):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
        i += 1
    return text[start:]


# ──────────────────────────────────────────────────────────
# Net color assignment
# ──────────────────────────────────────────────────────────

def assign_net_colors(nets: set[str]) -> dict[str, str]:
    """Assign a distinct color to each net."""
    # Priority colors for common nets
    priority = {
        "GNDREF": "#2E7D32",     # dark green
        "GND": "#2E7D32",
        "VDD": "#D32F2F",        # red
        "VDDIN": "#D32F2F",
        "VDD_BOOST": "#E53935",  # brighter red
        "VCC": "#D32F2F",
        "3V3": "#FF8F00",        # orange
        "5V": "#F44336",
    }

    # Palette for remaining nets
    palette = [
        "#1565C0",  # blue
        "#6A1B9A",  # purple
        "#00838F",  # teal
        "#EF6C00",  # deep orange
        "#283593",  # indigo
        "#558B2F",  # light green
        "#AD1457",  # pink
        "#4E342E",  # brown
        "#37474F",  # blue grey
        "#FF6F00",  # amber
        "#1B5E20",  # green dark
        "#0D47A1",  # blue dark
        "#880E4F",  # pink dark
        "#827717",  # lime dark
        "#006064",  # cyan dark
    ]

    colors = {}
    pi = 0
    for net in sorted(nets):
        if net in priority:
            colors[net] = priority[net]
        else:
            colors[net] = palette[pi % len(palette)]
            pi += 1
    return colors


# ──────────────────────────────────────────────────────────
# Renderer
# ──────────────────────────────────────────────────────────

def render_layer(
    pcb: PCB,
    layer: str,
    net_colors: dict[str, str],
    output_dir: str,
    dpi: int = 150,
    show_all_nets: bool = True,
):
    """Render a single PCB layer as a PNG."""
    fig, ax = plt.subplots(1, 1, figsize=(12, 8))
    ax.set_aspect("equal")
    ax.set_facecolor("#1a1a2e")
    fig.patch.set_facecolor("#0f0f23")

    # Board edge
    _draw_edge(ax, pcb)

    # Collect bounds
    all_x, all_y = [], []

    # Draw pads on this layer
    for fp in pcb.footprints:
        for pad in fp.pads:
            if layer not in pad.layers and "*" not in pad.layers:
                continue
            if not pad.net or pad.net.startswith("unconnected"):
                continue
            color = net_colors.get(pad.net, "#888888")
            _draw_pad(ax, pad, color)
            all_x.append(pad.x)
            all_y.append(pad.y)

    # Draw courtyard outlines (component outlines)
    for fp in pcb.footprints:
        for cr in fp.courtyard_rects:
            ax.plot(
                [cr[0], cr[2], cr[2], cr[0], cr[0]],
                [cr[1], cr[1], cr[3], cr[3], cr[1]],
                color="#555555", linewidth=0.3, linestyle="--", alpha=0.5,
            )

        # Reference label
        if fp.pads:  # only if it has pads on any layer
            ax.annotate(
                fp.ref,
                xy=(fp.x, fp.y),
                fontsize=4, color="#AAAAAA",
                ha="center", va="center",
                fontweight="bold",
            )
            all_x.append(fp.x)
            all_y.append(fp.y)

    # Draw silk lines
    for fp in pcb.footprints:
        for sl in fp.silk_lines:
            ax.plot(
                [sl[0], sl[2]], [sl[1], sl[3]],
                color="#FFFFFF", linewidth=0.4, alpha=0.6,
            )

    # Draw segments (tracks) on this layer
    layer_segs = [s for s in pcb.segments if s.layer == layer]
    for seg in layer_segs:
        color = net_colors.get(seg.net, "#888888")
        ax.plot(
            [seg.x1, seg.x2], [seg.y1, seg.y2],
            color=color, linewidth=seg.width * 3,  # scale up for visibility
            solid_capstyle="round",
        )
        all_x.extend([seg.x1, seg.x2])
        all_y.extend([seg.y1, seg.y2])

    # Draw vias touching this layer
    for via in pcb.vias:
        if layer in via.layers:
            color = net_colors.get(via.net, "#888888")
            circle = Circle((via.x, via.y), via.size / 2,
                            facecolor=color, edgecolor="white", linewidth=0.3, alpha=0.9)
            ax.add_patch(circle)
            # Drill hole
            drill = Circle((via.x, via.y), via.drill / 2,
                           facecolor="#1a1a2e", edgecolor="white", linewidth=0.2)
            ax.add_patch(drill)
            all_x.append(via.x)
            all_y.append(via.y)

    # Draw zones (filled polygons) on this layer
    for zone in pcb.zones:
        if zone.layer == layer and zone.outline:
            color = net_colors.get(zone.net, "#888888")
            poly = Polygon(
                zone.outline, closed=True,
                facecolor=color, edgecolor=color,
                alpha=0.3, linewidth=0.5,
            )
            ax.add_patch(poly)
            for px, py in zone.outline:
                all_x.append(px)
                all_y.append(py)

    # Auto-fit
    if all_x and all_y:
        margin = 3  # mm
        ax.set_xlim(min(all_x) - margin, max(all_x) + margin)
        ax.set_ylim(min(all_y) - margin, max(all_y) + margin)
    else:
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)

    # Legend
    used_nets = set()
    for fp in pcb.footprints:
        for p in fp.pads:
            if layer in p.layers and p.net and not p.net.startswith("unconnected"):
                used_nets.add(p.net)
    for s in pcb.segments:
        if s.layer == layer:
            used_nets.add(s.net)
    for z in pcb.zones:
        if z.layer == layer:
            used_nets.add(z.net)

    if used_nets:
        legend_patches = [
            patches.Patch(color=net_colors.get(n, "#888888"), label=n)
            for n in sorted(used_nets)
        ]
        ax.legend(
            handles=legend_patches,
            loc="upper right",
            fontsize=6,
            framealpha=0.8,
            ncol=2,
        )

    ax.set_title(f"Layer: {layer}", color="white", fontsize=14, pad=10)
    ax.tick_params(colors="#666666", labelsize=6)
    ax.set_xlabel("X (mm)", color="#888888", fontsize=8)
    ax.set_ylabel("Y (mm)", color="#888888", fontsize=8)
    ax.grid(True, alpha=0.1, color="#444444")

    safe_layer = layer.replace(".", "_")
    out_path = os.path.join(output_dir, f"layer_{safe_layer}.png")
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"  Rendered: {out_path}")
    return out_path


def _draw_pad(ax, pad: Pad, color: str):
    """Draw a single pad."""
    alpha = 0.85
    if pad.shape == "circle":
        r = pad.size_x / 2
        circle = Circle((pad.x, pad.y), r,
                        facecolor=color, edgecolor="white",
                        linewidth=0.2, alpha=alpha)
        ax.add_patch(circle)
    elif pad.shape == "roundrect":
        rr = min(pad.size_x, pad.size_y) * 0.25  # corner radius
        rect = FancyBboxPatch(
            (pad.x - pad.size_x / 2, pad.y - pad.size_y / 2),
            pad.size_x, pad.size_y,
            boxstyle=f"round,pad=0,rounding_size={rr}",
            facecolor=color, edgecolor="white",
            linewidth=0.2, alpha=alpha,
        )
        ax.add_patch(rect)
    elif pad.shape == "rect":
        rect = Rectangle(
            (pad.x - pad.size_x / 2, pad.y - pad.size_y / 2),
            pad.size_x, pad.size_y,
            facecolor=color, edgecolor="white",
            linewidth=0.2, alpha=alpha,
        )
        ax.add_patch(rect)
    elif pad.shape == "oval":
        # Approximate with ellipse
        w, h = pad.size_x, pad.size_y
        ellipse = patches.Ellipse(
            (pad.x, pad.y), w, h,
            facecolor=color, edgecolor="white",
            linewidth=0.2, alpha=alpha,
        )
        ax.add_patch(ellipse)
    else:
        # Fallback: circle
        r = max(pad.size_x, pad.size_y) / 2
        circle = Circle((pad.x, pad.y), r,
                        facecolor=color, edgecolor="white",
                        linewidth=0.2, alpha=0.6)
        ax.add_patch(circle)

    # Drill hole for thru-hole pads
    if pad.pad_type in ("thru_hole", "np_thru_hole") and pad.drill > 0:
        drill = Circle((pad.x, pad.y), pad.drill / 2,
                       facecolor="#1a1a2e", edgecolor="white", linewidth=0.15)
        ax.add_patch(drill)


def _draw_edge(ax, pcb: PCB):
    """Draw board edge outline."""
    for line in pcb.edge.lines:
        ax.plot(
            [line[0], line[2]], [line[1], line[3]],
            color="#FFD600", linewidth=1.0, alpha=0.8,
        )
    for arc in pcb.edge.arcs:
        # Approximate arc with line segments
        sx, sy, mx, my, ex, ey = arc
        # Simple 3-point approximation
        ax.plot([sx, mx, ex], [sy, my, ey], color="#FFD600", linewidth=1.0, alpha=0.8)


# ──────────────────────────────────────────────────────────
# Render overview (all layers combined)
# ──────────────────────────────────────────────────────────

def render_overview(pcb: PCB, net_colors: dict, output_dir: str, dpi: int = 150):
    """Render a combined overview of all copper layers."""
    copper_layers = [l for l in pcb.layers if "Cu" in l]
    n = len(copper_layers)
    if n == 0:
        print("No copper layers found, skipping overview.")
        return None

    fig, axes = plt.subplots(1, n, figsize=(6 * n, 8))
    if n == 1:
        axes = [axes]

    fig.patch.set_facecolor("#0f0f23")

    for ax, layer in zip(axes, copper_layers):
        ax.set_aspect("equal")
        ax.set_facecolor("#1a1a2e")

        _draw_edge(ax, pcb)

        all_x, all_y = [], []

        for fp in pcb.footprints:
            for pad in fp.pads:
                if layer not in pad.layers and "*" not in pad.layers:
                    continue
                if not pad.net or pad.net.startswith("unconnected"):
                    continue
                color = net_colors.get(pad.net, "#888888")
                _draw_pad(ax, pad, color)
                all_x.append(pad.x)
                all_y.append(pad.y)

            if fp.pads:
                ax.annotate(fp.ref, xy=(fp.x, fp.y), fontsize=3,
                            color="#AAAAAA", ha="center", va="center", fontweight="bold")

        for seg in pcb.segments:
            if seg.layer == layer:
                color = net_colors.get(seg.net, "#888888")
                ax.plot([seg.x1, seg.x2], [seg.y1, seg.y2],
                        color=color, linewidth=seg.width * 3, solid_capstyle="round")

        if all_x and all_y:
            margin = 3
            ax.set_xlim(min(all_x) - margin, max(all_x) + margin)
            ax.set_ylim(min(all_y) - margin, max(all_y) + margin)

        ax.set_title(f"{layer}", color="white", fontsize=10)
        ax.tick_params(colors="#666666", labelsize=5)
        ax.grid(True, alpha=0.1, color="#444444")

    out_path = os.path.join(output_dir, "overview_all_layers.png")
    fig.suptitle("PCB Overview — All Copper Layers", color="white", fontsize=14)
    fig.tight_layout()
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"  Rendered overview: {out_path}")
    return out_path


# ──────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="PCB Layer Renderer")
    parser.add_argument("input", help="Path to .kicad_pcb file")
    parser.add_argument("--output-dir", "-o", default=None, help="Output directory")
    parser.add_argument("--layers", "-l", nargs="+", default=None, help="Layers to render (default: all copper)")
    parser.add_argument("--dpi", type=int, default=150, help="Output DPI")
    parser.add_argument("--overview", action="store_true", help="Also render combined overview")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"Error: file not found: {args.input}")
        sys.exit(1)

    # Default output dir
    if args.output_dir is None:
        args.output_dir = os.path.join(os.path.dirname(args.input), "render_output")
    os.makedirs(args.output_dir, exist_ok=True)

    print(f"Parsing: {args.input}")
    pcb = parse_pcb(args.input)
    print(f"  Layers: {pcb.layers}")
    print(f"  Footprints: {len(pcb.footprints)}")
    print(f"  Pads: {sum(len(fp.pads) for fp in pcb.footprints)}")
    print(f"  Segments: {len(pcb.segments)}")
    print(f"  Vias: {len(pcb.vias)}")
    print(f"  Zones: {len(pcb.zones)}")
    print(f"  Nets: {sorted(pcb.all_nets)}")
    print(f"  Edge lines: {len(pcb.edge.lines)}, arcs: {len(pcb.edge.arcs)}")

    net_colors = assign_net_colors(pcb.all_nets)
    print(f"\nNet color map:")
    for net, color in sorted(net_colors.items()):
        print(f"  {net}: {color}")

    # Determine layers to render
    if args.layers:
        render_layers = args.layers
    else:
        render_layers = [l for l in pcb.layers if "Cu" in l]

    print(f"\nRendering layers: {render_layers}")
    rendered = []
    for layer in render_layers:
        path = render_layer(pcb, layer, net_colors, args.output_dir, args.dpi)
        rendered.append(path)

    if args.overview or not args.layers:
        render_overview(pcb, net_colors, args.output_dir, args.dpi)

    print(f"\nDone! {len(rendered)} layer(s) rendered to {args.output_dir}")


if __name__ == "__main__":
    main()
