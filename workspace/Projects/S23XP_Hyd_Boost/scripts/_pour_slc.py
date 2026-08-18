#!/usr/bin/env python3
"""Pour F.Cu power zones using SHAPE_LINE_CHAIN (same as helper)."""
import sys
sys.path.insert(0, r"C:\Program Files\KiCad\10.0\bin")
import pcbnew
import json
from pathlib import Path

def make_zone(board, net, layer_id, x1, y1, x2, y2, clearance_mm=0.2, priority=10):
    """Create a zone using SHAPE_LINE_CHAIN (matches helper's working approach)."""
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer_id)
    zone.SetNet(net)
    zone.SetLocalClearance(pcbnew.FromMM(clearance_mm))
    zone.SetMinThickness(pcbnew.FromMM(0.25))
    zone.SetThermalReliefGap(pcbnew.FromMM(0.3))
    zone.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
    zone.SetAssignedPriority(priority)
    try:
        zone.SetMinIslandArea(0)
    except Exception:
        pass

    outline = zone.Outline()
    chain = pcbnew.SHAPE_LINE_CHAIN()
    chain.Append(int(x1), int(y1))
    chain.Append(int(x2), int(y1))
    chain.Append(int(x2), int(y2))
    chain.Append(int(x1), int(y2))
    chain.SetClosed(True)
    outline.AddOutline(chain)

    zone.SetIsRuleArea(False)
    board.Add(zone)
    return zone


def main():
    pcb = sys.argv[1]
    board = pcbnew.LoadBoard(pcb)
    if board is None:
        print(json.dumps({"ok": False, "error": "LoadBoard None"}))
        return 1

    # Collect pad positions for F.Cu power nets
    pour_nets = ["VDDIN", "VDD_BOOST", "Net-(D2-A)"]
    pad_map = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = str(pad.GetNetname())
            if n in pour_nets:
                p = pad.GetPosition()
                pad_map.setdefault(n, []).append((p.x, p.y))

    margin = int(1.5e6)  # 1.5mm

    # Remove existing F.Cu power zones (idempotent)
    to_remove = []
    for z in board.Zones():
        if str(z.GetNetname()) in pour_nets and z.GetLayer() == pcbnew.F_Cu:
            to_remove.append(z)
    for z in to_remove:
        board.Remove(z)

    # Add F.Cu zones using SHAPE_LINE_CHAIN
    fcu_layer = board.GetLayerID("F.Cu")
    for name in pour_nets:
        pp = pad_map.get(name, [])
        if not pp:
            continue
        minx = min(p[0] for p in pp) - margin
        miny = min(p[1] for p in pp) - margin
        maxx = max(p[0] for p in pp) + margin
        maxy = max(p[1] for p in pp) + margin
        net = board.FindNet(name)
        if not net:
            continue
        make_zone(board, net, fcu_layer, minx, miny, maxx, maxy,
                  clearance_mm=0.2, priority=10)
        print(f"  {name} F.Cu zone: ({minx/1e6:.1f},{miny/1e6:.1f})-({maxx/1e6:.1f},{maxy/1e6:.1f})")

    # Fill ALL zones
    try:
        filler = pcbnew.ZONE_FILLER(board)
        filler.Fill(list(board.Zones()))
        print("  Zones filled OK")
    except Exception as e:
        print(f"  Fill failed: {e}")
        return 1

    # Save
    pcbnew.SaveBoard(pcb, board)
    zones = list(board.Zones())
    tracks = list(board.Tracks())
    print(f"  Saved: {len(tracks)} tracks, {len(zones)} zones, {Path(pcb).stat().st_size} bytes")

    print(json.dumps({
        "ok": True,
        "tracks": len(tracks),
        "zones": len(zones),
    }))
    return 0

if __name__ == "__main__":
    sys.exit(main())
