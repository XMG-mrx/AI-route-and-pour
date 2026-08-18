import pcbnew, json, sys

board = pcbnew.LoadBoard(sys.argv[1])
pads_data = {}

for fp in board.GetFootprints():
    ref = fp.GetReference()
    for pad in fp.Pads():
        pos = pad.GetPosition()
        net = pad.GetNet()
        # Try different API methods for net name
        try:
            net_name = net.GetNetname()
        except:
            try:
                net_name = net.GetName()
            except:
                net_name = ""
        
        try:
            net_code = net.GetNetCode()
        except:
            try:
                net_code = net.GetNet()
            except:
                net_code = -1
        
        key = f"{ref}_{pad.GetNumber()}"
        pads_data[key] = {
            'ref': ref, 'pad': pad.GetNumber(),
            'x': round(pos.x / 1e6, 3), 'y': round(pos.y / 1e6, 3),
            'net': net_name, 'net_code': net_code
        }

with open(sys.argv[2], 'w') as f:
    json.dump(pads_data, f, indent=2)
print(f"Exported {len(pads_data)} pads")
