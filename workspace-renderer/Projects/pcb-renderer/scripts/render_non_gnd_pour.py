"""
Render non-GND copper pour (filled zones) — per-layer colored PNG + overview.
Uses the fixed zone parser from render_pcb.py.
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
from matplotlib.collections import PatchCollection

sys.path.insert(0, str(Path(__file__).parent))
from render_pcb import (
    parse_pcb, get_net_color, _setup_ax, _draw_board_outline,
    _draw_pads, _draw_segments, _draw_vias, _draw_fp_graphics,
    _draw_refdes, _draw_pin1_markers,
    COPPER_LAYERS, BOARD_BG, SILK_LW_SCALE, LAYER_COLORS
)

OUTPUT_DIR = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output\09.03\render_non_gnd_pour"
INPUT_PCB = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"

# ─── Zone rendering with enhanced pour visibility ───
POUR_ALPHA = 0.55       # higher alpha for visibility
POUR_EDGE_ALPHA = 0.9   # edge outline
POUR_EDGE_LW = 1.2      # edge linewidth
POUR_HATCH = None        # no hatch pattern — solid fill


def _draw_non_gnd_zones(ax, zones, layer_name, highlight=True):
    """Draw only non-GND zones with enhanced pour visualization."""
    drawn = 0
    for zone in zones:
        if zone["layer"] != layer_name:
            continue
        net = zone["net"]
        # Skip GND nets
        if net.upper() in ("GND", "GNDREF", "GNDPWR"):
            continue

        color = get_net_color(net)
        for pts in zone["polygons"]:
            if not pts:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]

            # Main fill
            ax.fill(xs, ys, color=color, alpha=POUR_ALPHA, zorder=4)

            # Edge outline for definition
            if highlight:
                ax.plot(xs + [xs[0]], ys + [ys[0]],
                        color=color, linewidth=POUR_EDGE_LW,
                        alpha=POUR_EDGE_ALPHA, zorder=4.5)

            # Slightly darker border for contrast
            ax.plot(xs + [xs[0]], ys + [ys[0]],
                    color="#000000", linewidth=0.3,
                    alpha=0.3, zorder=4.6)
            drawn += 1
    return drawn


def _draw_zone_labels(ax, zones, layer_name):
    """Draw net labels at zone polygon centroids."""
    for zone in zones:
        if zone["layer"] != layer_name:
            continue
        net = zone["net"]
        if net.upper() in ("GND", "GNDREF", "GNDPWR"):
            continue
        for pts in zone["polygons"]:
            if not pts:
                continue
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            ax.text(cx, cy, net,
                    fontsize=5, ha="center", va="center",
                    color="#ffffff", alpha=0.85,
                    fontweight="bold", fontfamily="monospace",
                    zorder=11,
                    bbox=dict(boxstyle="round,pad=0.15", facecolor="#000000",
                              alpha=0.6, edgecolor="none"))


def _render_layer_pour(pcb, layer_name, bbox, margin, output_dir, dpi=200):
    """Render a single layer with non-GND pour highlighted."""
    x0, y0, x1, y1 = bbox
    fig_w = (x1 - x0 + 2 * margin) / 8
    fig_h = (y1 - y0 + 2 * margin) / 8
    fig, ax = plt.subplots(1, 1, figsize=(max(fig_w, 10), max(fig_h, 7)))
    fig.set_facecolor(BOARD_BG)
    _setup_ax(ax, bbox, margin)

    _draw_board_outline(ax, pcb["gr_items"])

    # Draw non-GND zones prominently
    n_polys = _draw_non_gnd_zones(ax, pcb["zones"], layer_name, highlight=True)

    # Draw pads, segments, vias (background context)
    _draw_pads(ax, pcb, layer_name)
    _draw_segments(ax, pcb["segments"], layer_name)
    _draw_vias(ax, pcb["vias"])

    # Zone net labels
    _draw_zone_labels(ax, pcb["zones"], layer_name)

    # Silkscreen for F.Cu / B.Cu
    if layer_name == "F.Cu":
        _draw_fp_graphics(ax, pcb, ["F.SilkS", "F.CrtYd"])
        _draw_refdes(ax, pcb)
        _draw_pin1_markers(ax, pcb)
    elif layer_name == "B.Cu":
        _draw_fp_graphics(ax, pcb, ["B.SilkS", "B.CrtYd"])

    ax.set_title("Non-GND Pour — %s  (%d polygons)" % (layer_name, n_polys),
                 fontsize=11, color="#ffffff", fontweight="bold", pad=8,
                 fontfamily="monospace")

    plt.tight_layout()
    safe = layer_name.replace(".", "_")
    out = os.path.join(output_dir, "non_gnd_pour_%s.png" % safe)
    fig.savefig(out, dpi=dpi, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    print("[OK] %s — %d pour polygons -> %s" % (layer_name, n_polys, out))
    return n_polys


def _render_overview_pour(pcb, bbox, margin, output_dir, dpi=200):
    """Render overview with all non-GND pour zones stacked."""
    x0, y0, x1, y1 = bbox
    fig_w = (x1 - x0 + 2 * margin) / 8
    fig_h = (y1 - y0 + 2 * margin) / 8
    fig, ax = plt.subplots(1, 1, figsize=(max(fig_w, 10), max(fig_h, 7)))
    fig.set_facecolor(BOARD_BG)
    _setup_ax(ax, bbox, margin)

    _draw_board_outline(ax, pcb["gr_items"])

    # Draw zones for all copper layers (back to front)
    total_polys = 0
    for layer in reversed(COPPER_LAYERS):
        total_polys += _draw_non_gnd_zones(ax, pcb["zones"], layer, highlight=True)

    # Pads, segments, vias
    for layer in COPPER_LAYERS:
        _draw_pads(ax, pcb, layer)
    for layer in COPPER_LAYERS:
        _draw_segments(ax, pcb["segments"], layer)
    _draw_vias(ax, pcb["vias"])

    # Labels
    for layer in COPPER_LAYERS:
        _draw_zone_labels(ax, pcb["zones"], layer)

    # Silkscreen + refdes
    silk_layers = ["F.SilkS", "F.CrtYd", "B.SilkS", "B.CrtYd"]
    _draw_fp_graphics(ax, pcb, silk_layers)
    _draw_refdes(ax, pcb)
    _draw_pin1_markers(ax, pcb)

    ax.set_title("Non-GND Copper Pour — Overview  (%d polygons)" % total_polys,
                 fontsize=11, color="#ffffff", fontweight="bold", pad=8,
                 fontfamily="monospace")

    # Legend: unique non-GND zone nets
    zone_nets = set()
    for z in pcb["zones"]:
        if z["net"].upper() not in ("GND", "GNDREF", "GNDPWR"):
            zone_nets.add(z["net"])
    if zone_nets:
        legend_items = [patches.Patch(color=get_net_color(n), label=n)
                        for n in sorted(zone_nets)]
        leg = ax.legend(handles=legend_items, loc="upper right", fontsize=7,
                        framealpha=0.85, facecolor="#1a1a2e", edgecolor="#444444",
                        labelcolor="#cccccc", title="Non-GND Pour Nets",
                        title_fontsize=8)

    plt.tight_layout()
    out = os.path.join(output_dir, "non_gnd_pour_overview.png")
    fig.savefig(out, dpi=dpi, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    print("[OK] Overview — %d pour polygons -> %s" % (total_polys, out))
    return total_polys


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("[PARSE] %s" % INPUT_PCB)
    pcb = parse_pcb(INPUT_PCB)

    # ── Zone statistics ──
    print("\n=== Zone Statistics ===")
    total_zones = len(pcb["zones"])
    non_gnd_zones = [z for z in pcb["zones"]
                     if z["net"].upper() not in ("GND", "GNDREF", "GNDPWR")]
    total_polys = sum(len(z["polygons"]) for z in non_gnd_zones)

    print("Total zones parsed:          %d" % total_zones)
    print("Non-GND zones:               %d" % len(non_gnd_zones))
    print("Non-GND pour polygons:       %d" % total_polys)
    print()
    for i, z in enumerate(non_gnd_zones):
        print("  Zone %d: net=%-20s layer=%-8s polygons=%d" %
              (i, z["net"], z["layer"], len(z["polygons"])))
        for j, poly in enumerate(z["polygons"]):
            xs = [p[0] for p in poly]
            ys = [p[1] for p in poly]
            area = _poly_area(poly)
            print("    Polygon %d: %3d pts  bbox=(%.1f,%.1f)-(%.1f,%.1f)  area~%.1f mm^2" %
                  (j, len(poly), min(xs), min(ys), max(xs), max(ys), area))
    print()

    # ── Render ──
    bbox = pcb["board_bbox"] or (0, 0, 100, 100)
    margin = 3

    print("[RENDER] DPI=200  output=%s" % OUTPUT_DIR)
    _render_overview_pour(pcb, bbox, margin, OUTPUT_DIR, dpi=200)
    for layer in COPPER_LAYERS:
        _render_layer_pour(pcb, layer, bbox, margin, OUTPUT_DIR, dpi=200)

    print("\n[DONE]")


def _poly_area(pts):
    """Shoelace formula for polygon area."""
    n = len(pts)
    if n < 3:
        return 0
    a = 0
    for i in range(n):
        j = (i + 1) % n
        a += pts[i][0] * pts[j][1]
        a -= pts[j][0] * pts[i][1]
    return abs(a) / 2.0


if __name__ == "__main__":
    main()
