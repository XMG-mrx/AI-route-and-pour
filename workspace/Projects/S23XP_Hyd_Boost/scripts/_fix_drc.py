#!/usr/bin/env python3
"""Fix DRC issues: solid pad connections + smart GND via placement."""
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

    # Fix 1: F.Cu power zones -> solid pad connection
    for z in board.Zones():
        name = str(z.GetNetname())
        if name in ("VDDIN", "VDD_BOOST", "Net-(D2-A)") and z.GetLayer() == pcbnew.F_Cu:
            z.SetPadConnection(0)  # solid
            print(f"  {name}: solid pad connection")

    # Fix 2: Remove all existing GND vias
    vias_removed = 0
    for t in list(board.Tracks()):
        if isinstance(t, pcbnew.PCB_VIA) and str(t.GetNetname()) == "GNDREF":
            board.Remove(t)
            vias_removed += 1
    print(f"  Removed {vias_removed} old GND vias")

    # Collect power pad positions (with 0.6mm safety margin)
    power_positions = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = str(pad.GetNetname())
            if n in ("VDDIN", "VDD_BOOST", "Net-(D2-A)"):
                p = pad.GetPosition()
                power_positions.append((p.x, p.y))

    safe_dist = int(0.6e6)  # 0.6mm

    # Collect GND pad positions
    gnd_positions = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if str(pad.GetNetname()) == "GNDREF":
                p = pad.GetPosition()
                gnd_positions.append((p.x, p.y))

    # Add GND vias only at positions far from power pads
    gnd_net = board.FindNet("GNDREF")
    via_added = 0
    via_skipped = 0
    for gx, gy in gnd_positions:
        too_close = False
        for px, py in power_positions:
            dx = abs(gx - px)
            dy = abs(gy - py)
            if dx < safe_dist and dy < safe_dist:
                too_close = True
                break
        if too_close:
            via_skipped += 1
            continue

        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pcbnew.VECTOR2I(int(gx), int(gy)))
        via.SetNet(gnd_net)
        via.SetDrill(pcbnew.FromMM(0.3))
        via.SetWidth(pcbnew.FromMM(0.6))
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.In1_Cu)
        board.Add(via)
        via_added += 1

    print(f"  Added {via_added} GND vias, skipped {via_skipped}")

    # Refill zones
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(list(board.Zones()))

    pcbnew.SaveBoard(pcb, board)
    fsize = Path(pcb).stat().st_size
    print(f"  Saved: {fsize} bytes")
    print(json.dumps({"ok": True, "vias": via_added, "skipped": via_skipped}))
    return 0

if __name__ == "__main__":
    sys.exit(main())
