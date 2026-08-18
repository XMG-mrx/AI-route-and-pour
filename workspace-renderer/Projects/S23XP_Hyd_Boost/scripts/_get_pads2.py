import pcbnew, json, sys, os

pcb_path = sys.argv[1]
out_path = sys.argv[2]

board = pcbnew.LoadBoard(pcb_path)
pads_data = []

for fp in board.GetFootprints():
    ref = fp.GetReference()
    for pad in fp.Pads():
        pos = pad.GetPosition()
        net = pad.GetNet()
        try:
            net_name = net.GetNetname()
        except:
            net_name = "?"
        try:
            net_code = net.GetNetCode()
        except:
            net_code = -1
        
        pads_data.append({
            'ref': ref, 'pad': pad.GetNumber(),
            'x': round(pos.x / 1e6, 3), 'y': round(pos.y / 1e6, 3),
            'net': net_name, 'nc': net_code
        })

# Write to file
abs_path = os.path.abspath(out_path)
with open(abs_path, 'w', encoding='utf-8') as f:
    json.dump(pads_data, f, indent=2)
print(f"Wrote {len(pads_data)} pads to {abs_path}")
print(f"File exists: {os.path.exists(abs_path)}")
print(f"File size: {os.path.getsize(abs_path)} bytes")
