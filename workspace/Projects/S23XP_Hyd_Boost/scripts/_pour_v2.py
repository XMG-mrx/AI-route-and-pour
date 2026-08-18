#!/usr/bin/env python3
"""Pour zones with solid pad connections for guaranteed connectivity."""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import pcbnew
import json
from pathlib import Path

def main():
    pcb = sys.argv[1]
    board = pcbnew.LoadBoard(pcb)
    if board is None:
        return 1

    # Remove all zones
    for z in list(board.Zones()):
        board.Remove(z)

    # Remove power/GND tracks
    keep = {"Net-(U2-FB)", "Net-(U2-EN)", "Net-(C10-Pad1)", "Net-(R4-Pad2)"}
    for t in list(board.Tracks()):
        if str(t.GetNetname()) not in keep:
            board.Remove(t)

    # Collect pads
    pour = ["VDDIN", "VDD_BOOST", "Net-(D2-A)"]
    pads = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = str(pad.GetNetname())
            if n in pour:
                p = pad.GetPosition()
                pads.setdefault(n, []).append((p.x, p.y))

    margin = int(1.5e6)

    # GNDREF on In1.Cu - solid connection, priority 0
    edge = board.GetBoardEdgesBoundingBox()
    m = int(0.5e6)
    gnd = board.FindNet("GNDREF")
    if gnd:
        z = pcbnew.ZONE(board)
        z.SetNet(gnd)
        z.SetLayer(pcbnew.In1_Cu)
        z.SetLocalClearance(pcbnew.FromMM(0.2))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(0)  # SOLID
        z.SetAssignedPriority(0)
        o = pcbnew.SHAPE_POLY_SET()
        o.NewOutline()
        o.Append(edge.GetX()+m, edge.GetY()+m)
        o.Append(edge.GetX()+edge.GetWidth()-m, edge.GetY()+m)
        o.Append(edge.GetX()+edge.GetWidth()-m, edge.GetY()+edge.GetHeight()-m)
        o.Append(edge.GetX()+m, edge.GetY()+edge.GetHeight()-m)
        z.SetOutline(o)
        board.Add(z)

    # F.Cu power zones - solid, priority 10, clearance 0.2mm
    for name in pour:
        pp = pads.get(name, [])
        if not pp:
            continue
        minx = min(p[0] for p in pp) - margin
        miny = min(p[1] for p in pp) - margin
        maxx = max(p[0] for p in pp) + margin
        maxy = max(p[1] for p in pp) + margin

        net = board.FindNet(name)
        z = pcbnew.ZONE(board)
        z.SetNet(net)
        z.SetLayer(pcbnew.F_Cu)
        z.SetLocalClearance(pcbnew.FromMM(0.2))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(0)  # SOLID
        z.SetAssignedPriority(10)
        # Set thermal relief params to ensure solid actually works
        z.SetThermalReliefGap(pcbnew.FromMM(0.0))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.0))
        o = pcbnew.SHAPE_POLY_SET()
        o.NewOutline()
        o.Append(minx, miny)
        o.Append(maxx, miny)
        o.Append(maxx, maxy)
        o.Append(minx, maxy)
        z.SetOutline(o)
        board.Add(z)

    # Also add GND via stitching - connect GNDREF pads from F.Cu to In1.Cu
    # Add stitching vias near GND pads
    gnd_pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if str(pad.GetNetname()) == "GNDREF":
                p = pad.GetPosition()
                gnd_pads.append((p.x, p.y))

    # Add vias at each GND pad location (F.Cu -> In1.Cu)
    for px, py in gnd_pads:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pcbnew.VECTOR2I(int(px), int(py)))
        via.SetNet(gnd)
        via.SetDrill(pcbnew.FromMM(0.3))
        via.SetWidth(pcbnew.FromMM(0.6))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.In1_Cu)
        board.Add(via)

    # Fill
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(list(board.Zones()))

    # Save
    pcbnew.SaveBoard(pcb, board)

    final_tracks = list(board.Tracks())
    final_zones = list(board.Zones())
    final_vias = [t for t in board.Tracks() if isinstance(t, pcbnew.PCB_VIA)]

    print(json.dumps({
        "ok": True,
        "signal_tracks": len(final_tracks),
        "vias": len(final_vias),
        "zones": len(final_zones),
        "details": [{"net": str(z.GetNetname()), "layer": pcbnew.LayerName(z.GetLayer())} for z in final_zones]
    }, indent=2))

if __name__ == "__main__":
    sys.exit(main())
