#!/usr/bin/env python3
"""Full pipeline: clean → pour → route → fill → save.
Pour copper FIRST so zone fill sees no trace obstacles, then route signals on top."""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import pcbnew
import json
import shutil
import math
from pathlib import Path

def main():
    src = sys.argv[1]
    dst = sys.argv[2]

    # Work on copy
    shutil.copy2(src, dst)
    board = pcbnew.LoadBoard(dst)
    if board is None:
        print(json.dumps({"ok": False, "error": "LoadBoard None"}))
        return 1

    # 1. Clean: remove all tracks, zones, NC pads
    for t in list(board.Tracks()):
        board.Remove(t)
    for z in list(board.Zones()):
        board.Remove(z)
    for fp in board.GetFootprints():
        if fp.GetReference() == "U2":
            for pad in list(fp.Pads()):
                if "unconnected" in str(pad.GetNetname()):
                    fp.Remove(pad)

    print(f"Clean: {len(list(board.Tracks()))} tracks, {len(list(board.Zones()))} zones")

    # 2. Collect pad positions
    pour_nets = ["VDDIN", "VDD_BOOST", "Net-(D2-A)"]
    pad_map = {}
    gnd_pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = str(pad.GetNetname())
            if n in pour_nets:
                p = pad.GetPosition()
                pad_map.setdefault(n, []).append((p.x, p.y))
            elif n == "GNDREF":
                p = pad.GetPosition()
                gnd_pads.append((p.x, p.y))

    margin = int(1.5e6)  # 1.5mm

    # 3. Add zones BEFORE routing (no trace obstacles)
    # GNDREF on In1.Cu
    edge = board.GetBoardEdgesBoundingBox()
    m = int(0.5e6)
    gnd_net = board.FindNet("GNDREF")
    if gnd_net:
        z = pcbnew.ZONE(board)
        z.SetNet(gnd_net)
        z.SetLayer(pcbnew.In1_Cu)
        z.SetLocalClearance(pcbnew.FromMM(0.2))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(0)  # solid
        z.SetAssignedPriority(0)
        o = pcbnew.SHAPE_POLY_SET()
        o.NewOutline()
        o.Append(edge.GetX()+m, edge.GetY()+m)
        o.Append(edge.GetX()+edge.GetWidth()-m, edge.GetY()+m)
        o.Append(edge.GetX()+edge.GetWidth()-m, edge.GetY()+edge.GetHeight()-m)
        o.Append(edge.GetX()+m, edge.GetY()+edge.GetHeight()-m)
        z.SetOutline(o)
        board.Add(z)
        print("  GNDREF In1.Cu zone added")

    # Power nets on F.Cu
    for name in pour_nets:
        pp = pad_map.get(name, [])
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
        z.SetPadConnection(0)  # solid
        z.SetAssignedPriority(10)
        o = pcbnew.SHAPE_POLY_SET()
        o.NewOutline()
        o.Append(minx, miny)
        o.Append(maxx, miny)
        o.Append(maxx, maxy)
        o.Append(minx, maxy)
        z.SetOutline(o)
        board.Add(z)
        print(f"  {name} F.Cu zone added")

    # 4. Fill zones (no traces, no vias = simple fill = no crash)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(list(board.Zones()))
    print("  Zones filled")

    # 6. Save intermediate (poured, pre-routing)
    pcbnew.SaveBoard(dst, board)

    zones = list(board.Zones())
    tracks = list(board.Tracks())
    print(f"  Saved: {len(tracks)} tracks, {len(zones)} zones, {Path(dst).stat().st_size} bytes")

    print(json.dumps({
        "ok": True,
        "phase": "poured",
        "tracks": len(tracks),
        "zones": len(zones),
    }))
    return 0

if __name__ == "__main__":
    sys.exit(main())
