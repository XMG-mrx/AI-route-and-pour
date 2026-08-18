#!/usr/bin/env python3
"""09.02: refined non-GND pour on F.Cu only.

Changes vs 09.01:
- shrink Net-(D2-A) switch-node copper
- keep VDD_BOOST away from FB divider area
- split VDDIN into left main island + right IC/input-cap island to reduce long coupling boundary
- reserve space for later GND stitching vias

Approved scope:
- non-GND copper pour only
- no trace routing
- do not touch footprints
- GNDREF is NOT poured here
"""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import json
import pcbnew

MM = 1_000_000

# (net, priority, polygon in mm)
ZONES_MM = [
    # High di/dt node first: compact L1 pad2 -> U2 LX4/5 -> D2 anode.
    (
        "Net-(D2-A)",
        30,
        [
            (113.8, 68.2),
            (115.3, 68.2),
            (117.0, 65.5),
            (120.8, 62.4),
            (121.9, 61.8),
            (121.9, 57.9),
            (118.9, 57.9),
            (117.8, 60.2),
            (115.0, 63.0),
            (113.9, 65.2),
        ],
    ),
    # Input main island: D1 anode / input caps / R1 / L1 pad1.
    (
        "VDDIN",
        20,
        [
            (100.0, 61.2),
            (116.2, 61.2),
            (116.2, 68.2),
            (100.0, 68.2),
        ],
    ),
    # Input right island: C2 / U2 IN7. Intentionally separated from left island;
    # routing step will stitch it with a short 0.5 mm trace.
    (
        "VDDIN",
        20,
        [
            (120.0, 63.3),
            (123.6, 63.3),
            (123.6, 67.8),
            (120.0, 67.8),
        ],
    ),
    # Output island: D2 cathode / output caps / dummy loads. Stops before FB divider.
    (
        "VDD_BOOST",
        10,
        [
            (100.4, 55.8),
            (117.8, 55.8),
            (117.8, 60.2),
            (116.0, 60.2),
            (114.5, 59.0),
            (100.4, 59.0),
        ],
    ),
]

POUR_NETS = sorted({z[0] for z in ZONES_MM})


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


def add_zone(board, net_name, priority, poly_mm):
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
    zone.SetAssignedPriority(priority)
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

    removed = remove_existing(board, POUR_NETS)

    added = []
    for net_name, priority, poly in ZONES_MM:
        add_zone(board, net_name, priority, poly)
        added.append({
            "net": net_name,
            "layer": "F.Cu",
            "priority": priority,
            "corners": len(poly),
        })

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(list(board.Zones()))
    pcbnew.SaveBoard(pcb_path, board)

    # Reload to verify persistence.
    board2 = pcbnew.LoadBoard(pcb_path)
    details = []
    for z in board2.Zones():
        if str(z.GetNetname()) in POUR_NETS and z.GetLayer() == pcbnew.F_Cu:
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
        "removed_existing": removed,
        "added": added,
        "zones": details,
        "counts": {
            "segments": len(list(board2.Tracks())),
            "zones": len(list(board2.Zones())),
        },
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
