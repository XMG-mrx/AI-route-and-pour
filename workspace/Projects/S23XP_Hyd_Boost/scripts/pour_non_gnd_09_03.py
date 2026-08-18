#!/usr/bin/env python3
"""09.03: non-GND pour generated from pcbnew.GetPosition() pad coordinates.

Workflow fix:
- no hand-written coordinates from custom sexpr snapshots
- zones are generated from authoritative pad positions
- after fill, run verify_pour_coverage.py

Scope:
- non-GND F.Cu pour only
- no trace routing
- no footprint changes
- GNDREF not poured
"""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import json
import math
import pcbnew

MM = 1_000_000

# Nets to pour. VDD_BOOST intentionally excludes FB/backup pads that will be stitched during routing.
POUR = {
    "Net-(D2-A)": {"priority": 30, "margin_mm": 0.80, "exclude": set()},
    "VDDIN": {"priority": 20, "margin_mm": 0.80, "exclude": set()},
    "VDD_BOOST": {
        "priority": 10,
        "margin_mm": 0.90,
        # left for routing by design: FB divider/feedforward and backup diode
        "exclude": {("C5", "1"), ("R4", "1"), ("D1", "1")},
    },
}


def convex_hull(points):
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
    if len(hull) < 2:
        return hull
    cx = sum(p[0] for p in hull) / len(hull)
    cy = sum(p[1] for p in hull) / len(hull)
    out = []
    for px, py in hull:
        dx, dy = px - cx, py - cy
        dist = math.hypot(dx, dy)
        if dist < 1:
            out.append((px, py))
        else:
            out.append((px + dx / dist * margin_nm, py + dy / dist * margin_nm))
    return out


def collect_points(board, net, exclude):
    pts = []
    pads = []
    for fp in board.GetFootprints():
        ref = str(fp.GetReference())
        for pad in fp.Pads():
            if str(pad.GetNetname()) != net:
                continue
            key = (ref, str(pad.GetPadName()))
            if key in exclude:
                continue
            p = pad.GetPosition()
            size = pad.GetSize()
            pts.append((p.x, p.y))
            pads.append({
                "ref": ref,
                "pad": str(pad.GetPadName()),
                "pos_mm": {"x": round(p.x / MM, 6), "y": round(p.y / MM, 6)},
                "size_mm": {"x": round(size.x / MM, 6), "y": round(size.y / MM, 6)},
            })
    return pts, pads


def remove_existing(board, nets):
    removed = []
    for z in list(board.Zones()):
        if str(z.GetNetname()) in nets and z.GetLayer() == pcbnew.F_Cu:
            removed.append(str(z.GetNetname()))
            board.Remove(z)
    return removed


def add_zone(board, net, priority, poly_nm):
    net_info = board.FindNet(net)
    if net_info is None:
        raise RuntimeError(f"net not found: {net}")
    zone = pcbnew.ZONE(board)
    zone.SetNet(net_info)
    zone.SetLayer(pcbnew.F_Cu)
    zone.SetIsRuleArea(False)
    zone.SetLocalClearance(pcbnew.FromMM(0.30))
    zone.SetMinThickness(pcbnew.FromMM(0.25))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    zone.SetAssignedPriority(priority)
    try:
        zone.SetMinIslandArea(0)
    except Exception:
        pass
    outline = zone.Outline()
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in poly_nm:
        chain.Append(int(x), int(y))
    chain.SetClosed(True)
    outline.AddOutline(chain)
    board.Add(zone)


def main():
    pcb_path = sys.argv[1]
    board = pcbnew.LoadBoard(pcb_path)
    if board is None:
        raise RuntimeError(f"LoadBoard failed: {pcb_path}")

    nets = list(POUR.keys())
    removed = remove_existing(board, nets)
    added = []

    for net, cfg in POUR.items():
        pts, pads = collect_points(board, net, cfg["exclude"])
        if not pts:
            raise RuntimeError(f"no pads collected for {net}")
        hull = convex_hull(pts)
        poly = expand_hull(hull, int(cfg["margin_mm"] * MM))
        add_zone(board, net, cfg["priority"], poly)
        added.append({
            "net": net,
            "priority": cfg["priority"],
            "margin_mm": cfg["margin_mm"],
            "pads_used": pads,
            "excluded": sorted(list(cfg["exclude"])),
            "outline_corners": len(poly),
        })

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(list(board.Zones()))
    pcbnew.SaveBoard(pcb_path, board)

    board2 = pcbnew.LoadBoard(pcb_path)
    details = []
    for z in board2.Zones():
        if str(z.GetNetname()) in nets and z.GetLayer() == pcbnew.F_Cu:
            details.append({
                "net": str(z.GetNetname()),
                "layer": pcbnew.LayerName(z.GetLayer()),
                "filled": bool(z.IsFilled()),
                "filled_area_mm2": round(z.CalculateFilledArea() / 1e12, 3),
                "outline_area_mm2": round(z.CalculateOutlineArea() / 1e12, 3),
                "corners": z.GetNumCorners(),
                "priority": z.GetAssignedPriority(),
            })

    print(json.dumps({
        "ok": True,
        "coordinate_source": "pcbnew.GetPosition",
        "removed_existing": removed,
        "added": added,
        "zones": details,
        "counts": {"segments": len(list(board2.Tracks())), "zones": len(list(board2.Zones()))},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
