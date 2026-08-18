"""
PCB Renderer — parse .kicad_pcb (KiCad v6/v10 sexpr) -> per-layer, per-net colored PNG.

Usage:
    python render_pcb.py <file.kicad_pcb> [-o output_dir] [--dpi 200]

Outputs:
    pcb_overview.png  — all copper layers stacked + silkscreen + refdes
    pcb_F_Cu.png      — single copper layer
    pcb_In1_Cu.png
    pcb_In2_Cu.png
    pcb_B_Cu.png
"""
import sys
import math
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Circle, Polygon

sys.path.insert(0, str(Path(__file__).parent))
from sexpr_parser import parse_sexpr, find_all, get_value, get_all_values


# ─── Net color scheme ───
NET_COLORS = {
    "GNDREF": "#27ae60",
    "GND": "#27ae60",
    "VDD": "#e74c3c",
    "VDDIN": "#e74c3c",
    "VDD_BOOST": "#e67e22",
    "VCC": "#e74c3c",
    "+3V3": "#f39c12",
    "+5V": "#e74c3c",
    "Net-(D2-A)": "#00bcd4",
    "Net-(U2-EN)": "#9b59b6",
    "Net-(U2-FB)": "#3498db",
    "Net-(R4-Pad2)": "#f1c40f",
    "Net-(C10-Pad1)": "#1abc9c",
}

PALETTE = [
    "#3498db", "#9b59b6", "#1abc9c", "#f1c40f", "#e67e22",
    "#2980b9", "#8e44ad", "#16a085", "#d35400", "#c0392b",
    "#7f8c8d", "#2c3e50", "#e91e63", "#00bcd4", "#ff9800",
]
_net_color_cache = {}
_palette_idx = 0


def get_net_color(net_name: str) -> str:
    global _palette_idx
    if net_name in NET_COLORS:
        return NET_COLORS[net_name]
    if net_name not in _net_color_cache:
        _net_color_cache[net_name] = PALETTE[_palette_idx % len(PALETTE)]
        _palette_idx += 1
    return _net_color_cache[net_name]


LAYER_COLORS = {
    "F.SilkS": "#d0d0d0",
    "B.SilkS": "#909090",
    "F.CrtYd": "#555555",
    "B.CrtYd": "#444444",
    "F.Fab": "#888888",
    "B.Fab": "#777777",
    "Edge.Cuts": "#ffffff",
}

COPPER_LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
BOARD_BG = "#0f1620"
SILK_LW_SCALE = 2.5  # multiply stroke width for visibility


# ─── Data extraction (same parser, cleaned up) ───
def parse_pcb(filepath: str) -> dict:
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()
    tree = parse_sexpr(text)

    pcb = {
        "layers": {}, "nets": [], "footprints": [],
        "segments": [], "vias": [], "zones": [],
        "gr_items": [], "board_bbox": None,
    }

    for lay_node in find_all(tree, "layers"):
        for item in lay_node:
            if isinstance(item, list) and len(item) >= 2:
                pcb["layers"][item[0]] = item[1]

    for fp in find_all(tree, "footprint"):
        pcb["footprints"].append(_parse_footprint(fp))
    for seg in find_all(tree, "segment"):
        pcb["segments"].append(_parse_segment(seg))
    for via in find_all(tree, "via"):
        pcb["vias"].append(_parse_via(via))
    for zone in find_all(tree, "zone"):
        pcb["zones"].append(_parse_zone(zone))

    for tag in ["gr_rect", "gr_line", "gr_arc", "gr_poly", "gr_circle", "gr_text"]:
        for item in find_all(tree, tag):
            pcb["gr_items"].append(_parse_gr_item(item, tag))

    pcb["board_bbox"] = _compute_board_bbox(pcb["gr_items"])
    return pcb


def _parse_footprint(node: list) -> dict:
    fp = {
        "name": node[1] if len(node) > 1 else "unknown",
        "layer": get_value(node, "layer", "F.Cu"),
        "at": [0.0, 0.0, 0.0],
        "reference": "", "value": "",
        "pads": [],
        "fp_lines": [], "fp_rects": [], "fp_arcs": [],
        "fp_circles": [], "fp_polys": [], "fp_texts": [],
        "attr": "",
    }
    for item in node:
        if isinstance(item, list) and item and item[0] == "at":
            fp["at"] = [float(x) for x in item[1:]]
            while len(fp["at"]) < 3:
                fp["at"].append(0.0)
            break

    # Properties — extract Reference and Value
    for prop in find_all(node, "property"):
        if len(prop) >= 3:
            if prop[1] == "Reference":
                fp["reference"] = prop[2]
                # Also extract position/size from nested data
                for sub in prop:
                    if isinstance(sub, list) and sub and sub[0] == "at":
                        fp["ref_at"] = [float(x) for x in sub[1:]]
                    if isinstance(sub, list) and sub and sub[0] == "effects":
                        for ss in sub:
                            if isinstance(ss, list) and ss and ss[0] == "font":
                                for sss in ss:
                                    if isinstance(sss, list) and sss and sss[0] == "size":
                                        fp["ref_size"] = float(sss[1])
            elif prop[1] == "Value":
                fp["value"] = prop[2]

    for item in node:
        if isinstance(item, list) and item and item[0] == "attr":
            fp["attr"] = item[1] if len(item) > 1 else ""

    for pad_node in find_all(node, "pad"):
        fp["pads"].append(_parse_pad(pad_node))

    for ln in find_all(node, "fp_line"):
        fp["fp_lines"].append(_parse_fp_shape(ln, "fp_line"))
    for rc in find_all(node, "fp_rect"):
        fp["fp_rects"].append(_parse_fp_shape(rc, "fp_rect"))
    for arc in find_all(node, "fp_arc"):
        fp["fp_arcs"].append(_parse_fp_shape(arc, "fp_arc"))
    for circ in find_all(node, "fp_circle"):
        fp["fp_circles"].append(_parse_fp_shape(circ, "fp_circle"))
    for poly in find_all(node, "fp_poly"):
        fp["fp_polys"].append(_parse_fp_shape(poly, "fp_poly"))
    for txt in find_all(node, "fp_text"):
        fp["fp_texts"].append(_parse_fp_text(txt))

    return fp


def _parse_pad(node: list) -> dict:
    pad = {
        "number": node[1] if len(node) > 1 else "",
        "type": node[2] if len(node) > 2 else "",
        "shape": node[3] if len(node) > 3 else "",
        "at": [0.0, 0.0, 0.0], "size": [0.0, 0.0],
        "layers": [], "net": "", "roundrect_rratio": 0.0,
    }
    for item in node:
        if isinstance(item, list) and item:
            if item[0] == "at":
                pad["at"] = [float(x) for x in item[1:]]
                while len(pad["at"]) < 3:
                    pad["at"].append(0.0)
            elif item[0] == "size":
                pad["size"] = [float(x) for x in item[1:]]
            elif item[0] == "layers":
                pad["layers"] = [str(x) for x in item[1:]]
            elif item[0] == "net":
                pad["net"] = item[1] if len(item) > 1 else ""
            elif item[0] == "roundrect_rratio":
                pad["roundrect_rratio"] = float(item[1])
    return pad


def _parse_segment(node: list) -> dict:
    seg = {"start": [0, 0], "end": [0, 0], "width": 0.2, "layer": "", "net": ""}
    for item in node:
        if isinstance(item, list) and item:
            if item[0] == "start":   seg["start"] = [float(x) for x in item[1:]]
            elif item[0] == "end":   seg["end"] = [float(x) for x in item[1:]]
            elif item[0] == "width": seg["width"] = float(item[1])
            elif item[0] == "layer": seg["layer"] = item[1]
            elif item[0] == "net":   seg["net"] = item[1]
    return seg


def _parse_via(node: list) -> dict:
    via = {"at": [0, 0], "size": 0.0, "drill": 0.0, "layers": [], "net": ""}
    for item in node:
        if isinstance(item, list) and item:
            if item[0] == "at":     via["at"] = [float(x) for x in item[1:]]
            elif item[0] == "size": via["size"] = float(item[1])
            elif item[0] == "drill": via["drill"] = float(item[1])
            elif item[0] == "layers": via["layers"] = [str(x) for x in item[1:]]
            elif item[0] == "net":  via["net"] = item[1]
    return via


def _parse_zone(node: list) -> dict:
    zone = {"net": "", "layer": "", "polygons": []}
    for item in node:
        if isinstance(item, list) and item:
            if item[0] == "net":    zone["net"] = item[1]
            elif item[0] == "layer": zone["layer"] = item[1]
            elif item[0] == "filled_polygon":
                # KiCad v10 stores points as (filled_polygon (layer ...) (pts (xy ...) ...))
                # so collect xy nodes recursively, not only direct children.
                pts = []
                for xy in find_all(item, "xy"):
                    if len(xy) >= 3:
                        pts.append([float(xy[1]), float(xy[2])])
                if pts:
                    zone["polygons"].append(pts)
    return zone


def _parse_fp_shape(node: list, tag: str) -> dict:
    shape = {"tag": tag, "start": None, "end": None, "center": None,
             "pts": [], "layer": "", "width": 0.1}
    for item in node:
        if isinstance(item, list) and item:
            if item[0] == "start":   shape["start"] = [float(x) for x in item[1:]]
            elif item[0] == "end":   shape["end"] = [float(x) for x in item[1:]]
            elif item[0] == "center": shape["center"] = [float(x) for x in item[1:]]
            elif item[0] == "layer": shape["layer"] = item[1]
            elif item[0] == "stroke":
                for sub in item:
                    if isinstance(sub, list) and sub and sub[0] == "width":
                        shape["width"] = float(sub[1])
            elif item[0] == "pts":
                for sub in item:
                    if isinstance(sub, list) and sub and sub[0] == "xy":
                        shape["pts"].append([float(sub[1]), float(sub[2])])
    return shape


def _parse_fp_text(node: list) -> dict:
    txt = {
        "type": node[1] if len(node) > 1 else "",
        "text": node[2] if len(node) > 2 else "",
        "at": [0, 0, 0], "layer": "", "font_size": 1.0, "hide": False,
    }
    for item in node:
        if isinstance(item, list) and item:
            if item[0] == "at":
                txt["at"] = [float(x) for x in item[1:]]
                while len(txt["at"]) < 3:
                    txt["at"].append(0.0)
            elif item[0] == "layer": txt["layer"] = item[1]
            elif item[0] == "hide":  txt["hide"] = True
            elif item[0] == "effects":
                for sub in item:
                    if isinstance(sub, list) and sub and sub[0] == "font":
                        for ss in sub:
                            if isinstance(ss, list) and ss and ss[0] == "size":
                                txt["font_size"] = float(ss[1])
    return txt


def _parse_gr_item(node: list, tag: str) -> dict:
    item = {"tag": tag, "start": None, "end": None, "center": None,
            "pts": [], "layer": "", "width": 0.1, "text": ""}
    for sub in node:
        if isinstance(sub, list) and sub:
            if sub[0] == "start":   item["start"] = [float(x) for x in sub[1:]]
            elif sub[0] == "end":   item["end"] = [float(x) for x in sub[1:]]
            elif sub[0] == "center": item["center"] = [float(x) for x in sub[1:]]
            elif sub[0] == "layer": item["layer"] = sub[1]
            elif sub[0] == "stroke":
                for ss in sub:
                    if isinstance(ss, list) and ss and ss[0] == "width":
                        item["width"] = float(ss[1])
            elif sub[0] == "pts":
                for ss in sub:
                    if isinstance(ss, list) and ss and ss[0] == "xy":
                        item["pts"].append([float(ss[1]), float(ss[2])])
            elif sub[0] == "width": item["width"] = float(sub[1])
    if tag == "gr_text" and len(node) > 1:
        item["text"] = node[1]
    return item


def _compute_board_bbox(gr_items):
    xs, ys = [], []
    for item in gr_items:
        if item["layer"] == "Edge.Cuts":
            if item["start"]: xs.append(item["start"][0]); ys.append(item["start"][1])
            if item["end"]:   xs.append(item["end"][0]);   ys.append(item["end"][1])
            for pt in item["pts"]:
                xs.append(pt[0]); ys.append(pt[1])
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


# ─── Affine transforms ───
def rot(x, y, angle_deg):
    """Rotate point by angle in KiCad screen coords (CW positive, Y-down)."""
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    return x * c + y * s, -x * s + y * c


def local_to_board(lx, ly, fp_at):
    """Local footprint coords -> board coords."""
    rx, ry = rot(lx, ly, fp_at[2] if len(fp_at) > 2 else 0)
    return rx + fp_at[0], ry + fp_at[1]


# ─── Rendering ───
def render_pcb(pcb, output_dir, dpi=200):
    os.makedirs(output_dir, exist_ok=True)

    bbox = pcb["board_bbox"] or (0, 0, 100, 100)
    margin = 3
    x0, y0, x1, y1 = bbox

    all_nets = set()
    for fp in pcb["footprints"]:
        for pad in fp["pads"]:
            if pad["net"]: all_nets.add(pad["net"])
    for seg in pcb["segments"]:
        if seg["net"]: all_nets.add(seg["net"])

    active_layers = set()
    for seg in pcb["segments"]:
        if seg["layer"]: active_layers.add(seg["layer"])
    for fp in pcb["footprints"]:
        for pad in fp["pads"]:
            for l in pad["layers"]:
                if l in COPPER_LAYERS: active_layers.add(l)

    # Always render all 4 copper layers
    copper_layers = list(COPPER_LAYERS)

    print("Copper layers with content: {}".format(copper_layers))
    print("Active nets: {}".format(sorted(all_nets)))

    # Overview
    _render_overview(pcb, copper_layers, all_nets, bbox, margin, output_dir, dpi)
    # Per-layer
    for layer in copper_layers:
        _render_layer(pcb, layer, all_nets, bbox, margin, output_dir, dpi)


def _setup_ax(ax, bbox, margin):
    x0, y0, x1, y1 = bbox
    ax.set_xlim(x0 - margin, x1 + margin)
    ax.set_ylim(y1 + margin, y0 - margin)  # invert Y
    ax.set_aspect("equal")
    ax.set_facecolor(BOARD_BG)
    ax.tick_params(labelsize=5, colors="#555555")
    for spine in ax.spines.values():
        spine.set_color("#333333"); spine.set_linewidth(0.5)
    # Grid
    ax.grid(True, color="#1a2332", linewidth=0.3, alpha=0.5)


def _draw_board_outline(ax, gr_items):
    for item in gr_items:
        if item["layer"] != "Edge.Cuts": continue
        if item["tag"] == "gr_rect" and item["start"] and item["end"]:
            sx, sy = item["start"]; ex, ey = item["end"]
            rect = patches.Rectangle(
                (min(sx, ex), min(sy, ey)), abs(ex - sx), abs(ey - sy),
                linewidth=1.2, edgecolor="#ffffff", facecolor="none",
                linestyle="-", alpha=0.6, zorder=2
            )
            ax.add_patch(rect)
        elif item["tag"] == "gr_line" and item["start"] and item["end"]:
            ax.plot([item["start"][0], item["end"][0]],
                    [item["start"][1], item["end"][1]],
                    color="#ffffff", linewidth=0.8, alpha=0.6, zorder=2)


def _make_rounded_rect_poly(cx, cy, w, h, r, angle_deg=0):
    """Generate rounded rectangle polygon vertices, rotated."""
    # Clamp radius
    r = min(r, w / 2, h / 2)
    # Build corners with rounding
    hw, hh = w / 2, h / 2
    # 4 corners: bottom-left, bottom-right, top-right, top-left
    # Each corner is an arc of 5 points
    corners = [
        (-hw + r, -hh + r, math.pi),       # bottom-left
        (hw - r, -hh + r, 3 * math.pi / 2), # bottom-right
        (hw - r, hh - r, 0),                # top-right
        (-hw + r, hh - r, math.pi / 2),     # top-left
    ]
    pts = []
    n_arc = 6
    for cx_off, cy_off, start_angle in corners:
        for i in range(n_arc):
            a = start_angle + i * (math.pi / 2) / (n_arc - 1)
            px = cx_off + r * math.cos(a)
            py = cy_off + r * math.sin(a)
            # Rotate
            rx, ry = rot(px, py, angle_deg)
            pts.append((cx + rx, cy + ry))
    return pts


def _make_rect_poly(cx, cy, w, h, angle_deg=0):
    """Rectangle polygon vertices, rotated."""
    hw, hh = w / 2, h / 2
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    pts = []
    for lx, ly in corners:
        rx, ry = rot(lx, ly, angle_deg)
        pts.append((cx + rx, cy + ry))
    return pts


def _make_oval_poly(cx, cy, w, h, angle_deg=0):
    """Oval (ellipse) polygon vertices, rotated."""
    n = 24
    a_half, b_half = w / 2, h / 2
    pts = []
    for i in range(n):
        theta = 2 * math.pi * i / n
        lx = a_half * math.cos(theta)
        ly = b_half * math.sin(theta)
        rx, ry = rot(lx, ly, angle_deg)
        pts.append((cx + rx, cy + ry))
    return pts


def _draw_pads(ax, pcb, layer_name):
    """Draw pads with proper rotation."""
    for fp in pcb["footprints"]:
        fp_angle = fp["at"][2] if len(fp["at"]) > 2 else 0.0

        for pad in fp["pads"]:
            if layer_name not in [l for l in pad["layers"] if l in COPPER_LAYERS]:
                continue

            net = pad["net"]
            color = get_net_color(net)

            # Pad center in board coords
            bx, by = local_to_board(pad["at"][0], pad["at"][1], fp["at"])
            # Pad size is in footprint frame; shape rotation = absolute pad angle
            pad_angle = pad["at"][2] if len(pad["at"]) > 2 else 0.0
            total_angle = pad_angle

            w, h = pad["size"]
            if w == 0 or h == 0: continue

            shape = pad["shape"]

            if shape == "circle":
                circle = Circle((bx, by), w / 2, facecolor=color, edgecolor="none",
                                alpha=0.85, zorder=5)
                ax.add_patch(circle)
            elif shape == "oval":
                pts = _make_oval_poly(bx, by, w, h, total_angle)
                poly = Polygon(pts, closed=True, facecolor=color, edgecolor="none",
                               alpha=0.85, zorder=5)
                ax.add_patch(poly)
            elif shape == "roundrect":
                rr = pad.get("roundrect_rratio", 0.25)
                r = min(w, h) * rr
                pts = _make_rounded_rect_poly(bx, by, w, h, r, total_angle)
                poly = Polygon(pts, closed=True, facecolor=color, edgecolor="none",
                               alpha=0.85, zorder=5)
                ax.add_patch(poly)
            else:  # rect
                pts = _make_rect_poly(bx, by, w, h, total_angle)
                poly = Polygon(pts, closed=True, facecolor=color, edgecolor="none",
                               alpha=0.85, zorder=5)
                ax.add_patch(poly)


def _draw_segments(ax, segments, layer_name):
    for seg in segments:
        if seg["layer"] != layer_name: continue
        color = get_net_color(seg["net"])
        # Draw as thick line with round caps
        ax.plot(
            [seg["start"][0], seg["end"][0]],
            [seg["start"][1], seg["end"][1]],
            color=color, linewidth=seg["width"] * 5,
            solid_capstyle="round", alpha=0.9, zorder=6
        )


def _draw_vias(ax, vias):
    for via in vias:
        color = get_net_color(via["net"])
        x, y = via["at"]
        size = via["size"] or 0.6
        drill = via["drill"] or 0.3
        ax.add_patch(Circle((x, y), size / 2, facecolor=color, alpha=0.8, zorder=7))
        ax.add_patch(Circle((x, y), drill / 2, facecolor=BOARD_BG, alpha=1.0, zorder=8))


def _draw_zones(ax, zones, layer_name):
    for zone in zones:
        if zone["layer"] != layer_name: continue
        color = get_net_color(zone["net"])
        for pts in zone["polygons"]:
            if pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                ax.fill(xs, ys, color=color, alpha=0.35, zorder=4)


def _draw_fp_graphics(ax, pcb, layers_to_draw):
    """Draw fp_line, fp_rect, fp_poly, fp_circle on specified layers."""
    for fp in pcb["footprints"]:
        fp_angle = fp["at"][2] if len(fp["at"]) > 2 else 0.0
        fp_x, fp_y = fp["at"][0], fp["at"][1]

        # Lines
        for shape in fp["fp_lines"]:
            if shape["layer"] not in layers_to_draw: continue
            color = LAYER_COLORS.get(shape["layer"], "#888888")
            lw = max(shape["width"] * SILK_LW_SCALE, 0.3)
            if shape["start"] and shape["end"]:
                sx, sy = local_to_board(shape["start"][0], shape["start"][1], fp["at"])
                ex, ey = local_to_board(shape["end"][0], shape["end"][1], fp["at"])
                ax.plot([sx, ex], [sy, ey], color=color, linewidth=lw, alpha=0.7, zorder=3)

        # Rects (as polylines)
        for shape in fp["fp_rects"]:
            if shape["layer"] not in layers_to_draw: continue
            color = LAYER_COLORS.get(shape["layer"], "#888888")
            lw = max(shape["width"] * SILK_LW_SCALE, 0.3)
            if shape["start"] and shape["end"]:
                x0, y0 = shape["start"]; x1, y1 = shape["end"]
                corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
                bc = [local_to_board(cx, cy, fp["at"]) for cx, cy in corners]
                xs = [p[0] for p in bc]; ys = [p[1] for p in bc]
                ax.plot(xs, ys, color=color, linewidth=lw, alpha=0.5, zorder=3)

        # Polygons (as polylines — outline only)
        for shape in fp["fp_polys"]:
            if shape["layer"] not in layers_to_draw: continue
            color = LAYER_COLORS.get(shape["layer"], "#888888")
            lw = max(shape["width"] * SILK_LW_SCALE, 0.3)
            if shape["pts"]:
                bc = [local_to_board(p[0], p[1], fp["at"]) for p in shape["pts"]]
                bc.append(bc[0])  # close
                xs = [p[0] for p in bc]; ys = [p[1] for p in bc]
                ax.plot(xs, ys, color=color, linewidth=lw, alpha=0.7, zorder=3)

        # Circles
        for shape in fp["fp_circles"]:
            if shape["layer"] not in layers_to_draw: continue
            color = LAYER_COLORS.get(shape["layer"], "#888888")
            lw = max(shape["width"] * SILK_LW_SCALE, 0.3)
            if shape.get("center"):
                cx, cy = local_to_board(shape["center"][0], shape["center"][1], fp["at"])
                # Radius doesn't change with rotation
                if shape.get("end"):
                    dx = shape["end"][0] - shape["center"][0]
                    dy = shape["end"][1] - shape["center"][1]
                    r = math.sqrt(dx * dx + dy * dy)
                    ax.add_patch(Circle((cx, cy), r, facecolor="none",
                                        edgecolor=color, linewidth=lw, alpha=0.7, zorder=3))

        # Arcs
        for shape in fp["fp_arcs"]:
            if shape["layer"] not in layers_to_draw: continue
            color = LAYER_COLORS.get(shape["layer"], "#888888")
            lw = max(shape["width"] * SILK_LW_SCALE, 0.3)
            if shape.get("start") and shape.get("end") and shape.get("center"):
                ccx, ccy = local_to_board(shape["center"][0], shape["center"][1], fp["at"])
                dx = shape["start"][0] - shape["center"][0]
                dy = shape["start"][1] - shape["center"][1]
                r = math.sqrt(dx * dx + dy * dy)
                # Compute angles
                sa = math.degrees(math.atan2(
                    shape["start"][1] - shape["center"][1],
                    shape["start"][0] - shape["center"][0]))
                ea = math.degrees(math.atan2(
                    shape["end"][1] - shape["center"][1],
                    shape["end"][0] - shape["center"][0]))
                # Account for footprint rotation
                sa += fp_angle; ea += fp_angle
                arc = patches.Arc((ccx, ccy), 2 * r, 2 * r,
                                   angle=0, theta1=sa, theta2=ea,
                                   color=color, linewidth=lw, alpha=0.7, zorder=3)
                ax.add_patch(arc)


def _draw_refdes(ax, pcb):
    """Draw reference designators using fp_text user ${REFERENCE} position."""
    for fp in pcb["footprints"]:
        ref = fp["reference"]
        if not ref: continue

        fp_angle = fp["at"][2] if len(fp["at"]) > 2 else 0.0

        # Use fp_text user ${REFERENCE} for position (the actual visible label)
        # NOT property Reference (which has hide=yes and often wrong coords)
        ref_local = [0, 0, 0]
        ref_size = 0.8
        for txt in fp["fp_texts"]:
            if txt["type"] == "user" and "${REFERENCE}" in txt.get("text", ""):
                ref_local = txt["at"][:3]
                while len(ref_local) < 3:
                    ref_local.append(0)
                ref_size = txt["font_size"]
                break

        # Transform local coords to board coords
        bx, by = local_to_board(ref_local[0], ref_local[1], fp["at"])

        # Text angle: fp_text angle is relative to footprint
        local_angle = ref_local[2] if len(ref_local) > 2 else 0
        text_angle = fp_angle + local_angle

        # Keep readable (not upside down)
        ta = text_angle % 360
        if 90 < ta < 270:
            text_angle += 180

        # Font size: scale mm to points
        fs = max(ref_size * 4, 6)

        ax.text(bx, by, ref,
                fontsize=fs, ha="center", va="center",
                rotation=-text_angle, rotation_mode="anchor",
                color="#ffffff", alpha=0.95,
                fontweight="bold", fontfamily="monospace",
                zorder=10)


def _draw_pin1_markers(ax, pcb):
    """Draw pin-1 dot markers for ICs."""
    for fp in pcb["footprints"]:
        # Check if it has many pads (IC-like)
        if len(fp["pads"]) < 3: continue
        fp_angle = fp["at"][2] if len(fp["at"]) > 2 else 0

        # Find pad 1
        for pad in fp["pads"]:
            if str(pad["number"]) == "1":
                bx, by = local_to_board(pad["at"][0], pad["at"][1], fp["at"])
                # Draw small dot near pad 1
                marker_size = 0.15
                ax.add_patch(Circle((bx, by), marker_size,
                                     facecolor="#ffffff", alpha=0.7, zorder=9))
                break


def _render_overview(pcb, copper_layers, all_nets, bbox, margin, output_dir, dpi):
    fig_w = (bbox[2] - bbox[0] + 2 * margin) / 8
    fig_h = (bbox[3] - bbox[1] + 2 * margin) / 8
    fig, ax = plt.subplots(1, 1, figsize=(max(fig_w, 10), max(fig_h, 7)))
    fig.set_facecolor(BOARD_BG)
    _setup_ax(ax, bbox, margin)

    _draw_board_outline(ax, pcb["gr_items"])
    for layer in reversed(copper_layers):
        _draw_zones(ax, pcb["zones"], layer)
    for layer in copper_layers:
        _draw_pads(ax, pcb, layer)
    for layer in copper_layers:
        _draw_segments(ax, pcb["segments"], layer)
    _draw_vias(ax, pcb["vias"])

    # Silkscreen + courtyard
    silk_layers = ["F.SilkS", "F.CrtYd", "B.SilkS", "B.CrtYd"]
    _draw_fp_graphics(ax, pcb, silk_layers)
    _draw_refdes(ax, pcb)
    _draw_pin1_markers(ax, pcb)

    ax.set_title("PCB Overview - S23XP Hyd Boost", fontsize=11, color="#ffffff",
                 fontweight="bold", pad=8, fontfamily="monospace")

    # Legend
    visible_nets = sorted(all_nets - {n for n in all_nets if n.startswith("unconnected")})
    if visible_nets:
        legend_items = [patches.Patch(color=get_net_color(n), label=n) for n in visible_nets]
        leg = ax.legend(handles=legend_items, loc="upper right", fontsize=6,
                        framealpha=0.85, facecolor="#1a1a2e", edgecolor="#444444",
                        labelcolor="#cccccc", title="Nets", title_fontsize=7)

    plt.tight_layout()
    out = os.path.join(output_dir, "pcb_overview.png")
    fig.savefig(out, dpi=dpi, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    print("[OK] Overview: {}".format(out))


def _render_layer(pcb, layer_name, all_nets, bbox, margin, output_dir, dpi):
    fig_w = (bbox[2] - bbox[0] + 2 * margin) / 8
    fig_h = (bbox[3] - bbox[1] + 2 * margin) / 8
    fig, ax = plt.subplots(1, 1, figsize=(max(fig_w, 10), max(fig_h, 7)))
    fig.set_facecolor(BOARD_BG)
    _setup_ax(ax, bbox, margin)

    _draw_board_outline(ax, pcb["gr_items"])
    _draw_zones(ax, pcb["zones"], layer_name)
    _draw_pads(ax, pcb, layer_name)
    _draw_segments(ax, pcb["segments"], layer_name)
    _draw_vias(ax, pcb["vias"])

    if layer_name == "F.Cu":
        _draw_fp_graphics(ax, pcb, ["F.SilkS", "F.CrtYd"])
        _draw_refdes(ax, pcb)
        _draw_pin1_markers(ax, pcb)
    elif layer_name == "B.Cu":
        _draw_fp_graphics(ax, pcb, ["B.SilkS", "B.CrtYd"])

    ax.set_title("Layer: {}".format(layer_name), fontsize=11, color="#ffffff",
                 fontweight="bold", pad=8, fontfamily="monospace")

    plt.tight_layout()
    safe = layer_name.replace(".", "_")
    out = os.path.join(output_dir, "pcb_{}.png".format(safe))
    fig.savefig(out, dpi=dpi, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    print("[OK] Layer {}: {}".format(layer_name, out))


def main():
    import argparse
    p = argparse.ArgumentParser(description="PCB Renderer v2")
    p.add_argument("input", help=".kicad_pcb file")
    p.add_argument("-o", "--output", default=None)
    p.add_argument("--dpi", type=int, default=200)
    args = p.parse_args()

    if not os.path.exists(args.input):
        print("[ERROR] Not found: {}".format(args.input))
        sys.exit(1)

    output_dir = args.output or os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")

    print("[PARSE] {}".format(args.input))
    pcb = parse_pcb(args.input)
    print("  Footprints: {}".format(len(pcb["footprints"])))
    print("  Segments:   {}".format(len(pcb["segments"])))
    print("  Vias:       {}".format(len(pcb["vias"])))
    print("  Zones:      {}".format(len(pcb["zones"])))
    total_pads = sum(len(fp["pads"]) for fp in pcb["footprints"])
    print("  Total pads: {}".format(total_pads))
    print("  Board bbox: {}".format(pcb["board_bbox"]))

    print("\n[RENDER] DPI={}".format(args.dpi))
    render_pcb(pcb, output_dir, args.dpi)
    print("\n[DONE]")


if __name__ == "__main__":
    main()
