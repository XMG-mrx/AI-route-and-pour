import pcbnew, sys

board = pcbnew.LoadBoard(sys.argv[1])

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
            net_name = "?"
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

# Print sorted by pad count
for name, pads in sorted(nets.items(), key=lambda x: -len(x[1])):
    if len(pads) >= 2:
        print(f"\n{name} ({len(pads)} pads):")
        for p in sorted(pads, key=lambda x: (x['ref'], x['pad'])):
            print(f"  {p['ref']:6s} pad {p['pad']:3s}  ({p['x']:7.3f}, {p['y']:7.3f})")
