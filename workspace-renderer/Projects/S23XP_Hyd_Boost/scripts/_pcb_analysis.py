"""
Use pcbnew to load PCB and extract proper pad-net assignments + board info.
"""
import pcbnew
import json
import sys
import math

pcb_path = sys.argv[1]
out_path = sys.argv[2]

board = pcbnew.LoadBoard(pcb_path)

with open(out_path, 'w', encoding='utf-8') as f:
    # Board info
    bbox = board.GetBoardEdgesBoundingBox()
    f.write(f"Board bbox: X={bbox.GetX()/1e6:.3f} Y={bbox.GetY()/1e6:.3f} "
            f"W={bbox.GetWidth()/1e6:.3f} H={bbox.GetHeight()/1e6:.3f} mm\n")
    f.write(f"Board right={bbox.GetRight()/1e6:.3f} bottom={bbox.GetBottom()/1e6:.3f}\n\n")
    
    # Net info
    net_info = board.GetNetInfo()
    f.write(f"Total nets: {len(net_info)}\n")
    
    # Pad-net assignments
    f.write("\nFOOTPRINT PAD-NET MAPPING:\n")
    f.write("=" * 100 + "\n")
    
    net_groups = {}  # net_name → [(ref, pad_num, x, y)]
    
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        val = fp.GetValue()
        pos = fp.GetPosition()
        f.write(f"\n{ref} ({val}) @ ({pos.x/1e6:.3f}, {pos.y/1e6:.3f}):\n")
        
        for pad in fp.Pads():
            pad_num = pad.GetNumber()
            pad_pos = pad.GetPosition()
            net = pad.GetNet()
            net_name = net.GetNetname() if net else "unconnected"
            net_code = net.GetNet() if net else 0
            f.write(f"  pad {pad_num:3s} @ ({pad_pos.x/1e6:.3f}, {pad_pos.y/1e6:.3f}) "
                    f"net={net_code:3d} \"{net_name}\"\n")
            
            if net_name and net_name != "unconnected" and net_code > 0:
                if net_name not in net_groups:
                    net_groups[net_name] = []
                net_groups[net_name].append({
                    'ref': ref, 'val': val, 'pad': pad_num,
                    'x': round(pad_pos.x/1e6, 3), 'y': round(pad_pos.y/1e6, 3)
                })
    
    f.write("\n\nNET GROUPS (sorted by pad count):\n")
    f.write("=" * 100 + "\n")
    for net_name, pads in sorted(net_groups.items(), key=lambda x: -len(x[1])):
        if len(pads) < 2:
            continue
        f.write(f"\n{net_name} ({len(pads)} pads):\n")
        for p in sorted(pads, key=lambda x: x['ref']):
            f.write(f"  {p['ref']:6s} pad {p['pad']:3s} ({p['val']:15s}) @ ({p['x']:7.3f}, {p['y']:7.3f})\n")
    
    # DRC design rules
    f.write("\n\nDESIGN RULES:\n")
    f.write("=" * 100 + "\n")
    drs = board.GetDesignSettings()
    f.write(f"  Min track width: {drs.GetMinTrackWidth()/1e6:.3f} mm\n")
    f.write(f"  Min via diameter: {drs.GetMinViaDiameter()/1e6:.3f} mm\n")
    f.write(f"  Min via drill: {drs.GetMinViaDiameter()/1e6:.3f} mm\n")
    f.write(f"  Min clearance: {drs.GetMinClearanceValue()/1e6:.3f} mm\n")
    f.write(f"  Track width list: {[w/1e6 for w in drs.GetTrackWidthList()]}\n")
    f.write(f"  Via size list: {[(v/1e6) for v in drs.GetViaDiameterList()]}\n")
    
    # Layer info
    f.write("\n\nLAYERS:\n")
    f.write("=" * 100 + "\n")
    for i in range(pcbnew.PCB_LAYER_ID_COUNT):
        name = board.GetLayerName(i)
        if name:
            f.write(f"  Layer {i}: {name}\n")
    
    # Zones
    f.write(f"\n\nZONES: {board.GetAreaCount()}\n")
    
    # Existing tracks
    tracks = board.GetTracks()
    f.write(f"TRACKS: {tracks.GetCount()}\n")

print(f"Written to {out_path}")
