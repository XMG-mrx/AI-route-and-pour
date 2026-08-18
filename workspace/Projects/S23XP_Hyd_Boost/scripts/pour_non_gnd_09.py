#!/usr/bin/env python3
"""09: pour non-GND power nets on F.Cu only.

Approved scope:
- non-GND copper pour first
- no trace routing in this step
- do not touch footprints
- GNDREF is NOT poured here

Nets:
- Net-(D2-A): switch/rectifier node, highest priority
- VDDIN
- VDD_BOOST
"""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import json
import pcbnew

MM = 1_000_000

POLYS_MM = {
    # High di/dt node: L1 pad2 -> U2 LX4/5 -> D2 anode.
    # Highest priority so it stays continuous where zones overlap.
    "Net-(D2-A)": [
        (113.6, 68.4),
        (122.6, 68.4),
        (122.6, 63.2),
        (121.8, 60.0),
        (121.8, 57.6),
        (118.8, 57.6),
        (117.2, 60.0),
        (115.8, 63.2),
        (113.8, 63.2),
    ],
    # Input side: D1 anode / input caps / L1 pad1 / U2 IN region.
    "VDDIN": [
        (100.0, 61.8),
        (123.6, 61.8),
        (123.6, 68.3),
        (100.0, 68.3),
    ],
    # Output side: D2 cathode / output caps / dummy loads / FB top node.
    "VDD_BOOST": [
        (100.4, 55.8),
        (127.6, 55.8),
        (127.6, 60.3),
        (117.6, 60.3),
        (116.0, 58.8),
        (100.4, 58.8),
    ],
}

PRIORITY = {
    "Net-(D2-A)": 30,
    "VDDIN": 20,
    "VDD_BOOST": 10,
}


def to_nm(pt):
    return int(round(pt[0] * MM)), int(round(pt[1] * MM))


def remove_existing(board, nets):
    removed = []
    for z in list(board.Zones()):
        try:
            net = str(z.GetNetname())
            layer = z.GetLayer()
        except Exception:
            continue
        if net in nets and layer == pcbnew.F_Cu:
            removed.append(net)
            board.Remove(z)
    return removed


def add_zone(board, net_name, poly_mm):
    net = board.FindNet(net_name)
    if net is None:
        raise RuntimeError(f"net not found: {net_name}")

    zone = pcbnew.ZONE(board)
    zone.SetNet(net)
    zone.SetLayer(pcbnew.F_Cu)
    zone.SetIsRuleArea(False)
    zone.SetLocalClearance(pcbnew.FromMM(0.30))
    zone.SetMinThickness(pcbnew.FromMM(0.25))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    zone.SetAssignedPriority(PRIORITY[net_name])
    try:
        zone.SetMinIslandArea(0)
    except Exception:
        pass

    outline = zone.Outline()
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for pt in poly_mm:
        x, y = to_nm(pt)
        chain.Append(x, y)
    chain.SetClosed(True)
    outline.AddOutline(chain)
    board.Add(zone)
    return zone


def main():
    pcb_path = sys.argv[1]
    board = pcbnew.LoadBoard(pcb_path)
    if board is None:
        raise RuntimeError(f"LoadBoard failed: {pcb_path}")

    nets = list(POLYS_MM.keys())
    removed = remove_existing(board, nets)

    added = []
    for net_name, poly in POLYS_MM.items():
        z = add_zone(board, net_name, poly)
        added.append({
            "net": net_name,
            "layer": "F.Cu",
            "priority": PRIORITY[net_name],
            "corners": len(poly),
        })

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(list(board.Zones()))

    pcbnew.SaveBoard(pcb_path, board)

    details = []
    for z in board.Zones():
        if str(z.GetNetname()) in nets and z.GetLayer() == pcbnew.F_Cu:
            details.append({
                "net": str(z.GetNetname()),
                "layer": pcbnew.LayerName(z.GetLayer()),
                "filled": bool(z.IsFilled()),
                "filled_area_mm2": round(z.CalculateFilledArea() / 1e12, 3),
                "outline_area_mm2": round(z.CalculateOutlineArea() / 1e12, 3),
                "priority": z.GetAssignedPriority(),
            })

    print(json.dumps({
        "ok": True,
        "removed_existing": removed,
        "added": added,
        "zones": details,
        "counts": {
            "segments": len(list(board.Tracks())),
            "zones": len(list(board.Zones())),
        },
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
