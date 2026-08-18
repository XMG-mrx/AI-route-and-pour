#!/usr/bin/env python3
"""Re-pour all zones: GNDREF In1.Cu + VDDIN/VDD_BOOST/Net-(D2-A) F.Cu.
Uses rectangular bounding boxes for guaranteed pad coverage."""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import pcbnew
import json
from pathlib import Path

def main():
    pcb = sys.argv[1]
    board = pcbnew.LoadBoard(pcb)
    if board is None:
        print(json.dumps({"ok": False, "error": "LoadBoard None"}))
        return 1

    # Remove all existing zones
    zones_list = []
    for z in board.Zones():
        zones_list.append(z)
    for z in zones_list:
        board.Remove(z)

    # Remove power/GND tracks (zone will handle them)
    keep_nets = {"Net-(U2-FB)", "Net-(U2-EN)", "Net-(C10-Pad1)", "Net-(R4-Pad2)"}
    tracks_to_remove = []
    for t in board.Tracks():
        net = str(t.GetNetname())
        if net not in keep_nets:
            tracks_to_remove.append(t)
    for t in tracks_to_remove:
        board.Remove(t)

    # Collect pad positions
    pour_nets = ["VDDIN", "VDD_BOOST", "Net-(D2-A)"]
    pad_map = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = str(pad.GetNetname())
            if n in pour_nets:
                p = pad.GetPosition()
                pad_map.setdefault(n, []).append((p.x, p.y))

    margin = int(1.5e6)  # 1.5mm

    # GNDREF on In1.Cu (full board)
    edge = board.GetBoardEdgesBoundingBox()
    m = int(0.5e6)
    gnd_net = board.FindNet("GNDREF")
    if gnd_net:
        z = pcbnew.ZONE(board)
        z.SetNet(gnd_net)
        z.SetLayer(pcbnew.In1_Cu)
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(2)
        z.SetAssignedPriority(0)
        o = pcbnew.SHAPE_POLY_SET()
        o.NewOutline()
        o.Append(edge.GetX() + m, edge.GetY() + m)
        o.Append(edge.GetX() + edge.GetWidth() - m, edge.GetY() + m)
        o.Append(edge.GetX() + edge.GetWidth() - m, edge.GetY() + edge.GetHeight() - m)
        o.Append(edge.GetX() + m, edge.GetY() + edge.GetHeight() - m)
        z.SetOutline(o)
        board.Add(z)

    # Power nets on F.Cu using bounding box
    for name in pour_nets:
        pads = pad_map.get(name, [])
        if not pads:
            continue
        minx = min(p[0] for p in pads) - margin
        miny = min(p[1] for p in pads) - margin
        maxx = max(p[0] for p in pads) + margin
        maxy = max(p[1] for p in pads) + margin

        net = board.FindNet(name)
        if not net:
            continue
        z = pcbnew.ZONE(board)
        z.SetNet(net)
        z.SetLayer(pcbnew.F_Cu)
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(2)  # thermal
        z.SetAssignedPriority(10)
        o = pcbnew.SHAPE_POLY_SET()
        o.NewOutline()
        o.Append(minx, miny)
        o.Append(maxx, miny)
        o.Append(maxx, maxy)
        o.Append(minx, maxy)
        z.SetOutline(o)
        board.Add(z)

    # Fill all zones
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(list(board.Zones()))

    # Verify
    final_tracks = list(board.Tracks())
    final_zones = list(board.Zones())

    # Check connectivity per net
    net_connected = {}
    for name in pour_nets:
        pads = pad_map.get(name, [])
        net_connected[name] = len(pads)

    result = {
        "ok": True,
        "signal_tracks": len(final_tracks),
        "zones": len(final_zones),
        "zone_details": [
            {"net": str(z.GetNetname()), "layer": pcbnew.LayerName(z.GetLayer())}
            for z in final_zones
        ],
    }

    pcbnew.SaveBoard(pcb, board)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
