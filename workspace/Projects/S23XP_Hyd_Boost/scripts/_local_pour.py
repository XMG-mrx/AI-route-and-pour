#!/usr/bin/env python3
"""Local copper pour on F.Cu for power nets.

Creates zone polygons that cover the pad areas of each net with a margin,
then fills them. Uses pcbnew API directly.
"""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import pcbnew
import json
import math
from pathlib import Path

def convex_hull(points):
    """Graham scan convex hull. Returns points in CCW order."""
    points = sorted(set(points))
    if len(points) <= 1:
        return points

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)

    upper = []
    for p in reversed(points):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)

    return lower[:-1] + upper[:-1]


def expand_hull(hull, margin_nm):
    """Expand convex hull outward by margin."""
    if len(hull) < 2:
        return hull

    cx = sum(p[0] for p in hull) / len(hull)
    cy = sum(p[1] for p in hull) / len(hull)

    expanded = []
    for px, py in hull:
        dx = px - cx
        dy = py - cy
        dist = math.sqrt(dx*dx + dy*dy)
        if dist < 1:
            expanded.append((px, py))
        else:
            nx = dx / dist
            ny = dy / dist
            expanded.append((px + nx * margin_nm, py + ny * margin_nm))
    return expanded


def main():
    pcb_path = sys.argv[1]
    board = pcbnew.LoadBoard(pcb_path)

    # Nets to pour on F.Cu
    pour_nets = ["VDDIN", "VDD_BOOST", "Net-(D2-A)"]
    margin_mm = 1.0  # mm margin around pads
    clearance_mm = 0.3
    margin_nm = int(margin_mm * 1e6)

    # Collect pad positions per net
    net_pads = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            net = str(pad.GetNetname())
            if net in pour_nets:
                p = pad.GetPosition()
                # Include pad corners for better coverage
                sz = pad.GetSize()
                hw, hh = sz.x // 2, sz.y // 2
                net_pads.setdefault(net, []).extend([
                    (p.x - hw, p.y - hh),
                    (p.x + hw, p.y - hh),
                    (p.x + hw, p.y + hh),
                    (p.x - hw, p.y + hh),
                    (p.x, p.y),
                ])

    # Remove existing zones for these nets on F.Cu (idempotent)
    zones_to_remove = []
    for z in board.Zones():
        if str(z.GetNetname()) in pour_nets and z.GetLayer() == pcbnew.F_Cu:
            zones_to_remove.append(z)
    for z in zones_to_remove:
        board.Remove(z)

    added = []
    for net_name in pour_nets:
        pads = net_pads.get(net_name)
        if not pads:
            print(f"WARNING: no pads found for {net_name}")
            continue

        hull = convex_hull(pads)
        expanded = expand_hull(hull, margin_nm)

        # Find the net ID
        net_info = board.FindNet(net_name)
        if net_info is None:
            print(f"WARNING: net {net_name} not found")
            continue

        # Create zone
        zone = pcbnew.ZONE(board)
        zone.SetNet(net_info)
        zone.SetLayer(pcbnew.F_Cu)
        zone.SetLocalClearance(pcbnew.FromMM(clearance_mm))
        zone.SetMinThickness(pcbnew.FromMM(0.25))
        zone.SetPadConnection(2)  # thermal relief
        zone.SetAssignedPriority(10)  # higher priority than GND pour

        outline = pcbnew.SHAPE_POLY_SET()
        outline.NewOutline()
        for px, py in expanded:
            outline.Append(int(px), int(py))
        zone.SetOutline(outline)

        board.Add(zone)
        added.append(net_name)

    # Fill all zones
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(list(board.Zones()))

    pcbnew.SaveBoard(pcb_path, board)

    print(json.dumps({
        "ok": True,
        "poured": added,
        "layer": "F.Cu",
        "margin_mm": margin_mm,
        "clearance_mm": clearance_mm,
    }))

if __name__ == "__main__":
    main()
