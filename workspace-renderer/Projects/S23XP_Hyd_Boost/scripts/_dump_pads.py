import pcbnew, sys, os

pcb_path = sys.argv[1]
out_path = os.path.join(os.path.dirname(pcb_path), "output", "pad_dump.txt")
os.makedirs(os.path.dirname(out_path), exist_ok=True)

board = pcbnew.LoadBoard(pcb_path)

# Board info
bbox = board.GetBoardEdgesBoundingBox()
bx1 = bbox.GetX() / 1e6
by1 = bbox.GetY() / 1e6
bx2 = (bbox.GetX() + bbox.GetWidth()) / 1e6
by2 = (bbox.GetY() + bbox.GetHeight()) / 1e6

lines = []
lines.append(f"Board: ({bx1:.3f}, {by1:.3f}) to ({bx2:.3f}, {by2:.3f}), {bx2-bx1:.1f}x{by2-by1:.1f}mm")
lines.append("")

# Group pads by net
nets = {}
for fp in board.GetFootprints():
    ref = fp.GetReference()
    for pad in fp.Pads():
        pos = pad.GetPosition()
        net = pad.GetNet()
        try:
            net_name = net.GetNetname()
        except:
            net_name = ""
        try:
            net_code = net.GetNetCode()
        except:
            net_code = -1
        
        if net_code > 0 and net_name:
            if net_name not in nets:
                nets[net_name] = []
            nets[net_name].append({
                'ref': ref, 'pad': pad.GetNumber(),
                'x': round(pos.x / 1e6, 3), 'y': round(pos.y / 1e6, 3)
            })

# Sort and print
for name, pads in sorted(nets.items(), key=lambda x: -len(x[1])):
    if len(pads) >= 2:
        lines.append(f"{name} ({len(pads)} pads):")
        for p in sorted(pads, key=lambda x: (x['ref'], x['pad'])):
            lines.append(f"  {p['ref']:6s} pad {p['pad']:3s}  ({p['x']:7.3f}, {p['y']:7.3f})")
        lines.append("")

with open(out_path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
print(f"Written {len(lines)} lines to {out_path}")
