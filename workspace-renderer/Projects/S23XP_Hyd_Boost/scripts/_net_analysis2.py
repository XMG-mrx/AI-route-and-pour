import re, json, sys, math

pcb_path = sys.argv[1]
out_path = sys.argv[2]

with open(pcb_path, encoding='utf-8') as f:
    content = f.read()

results = []
blocks = content.split('(footprint ')
for block in blocks[1:]:
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
    val_m = re.search(r'\(property "Value" "([^"]+)"', block)
    at_m = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', block)
    
    ref = ref_m.group(1) if ref_m else '?'
    val = val_m.group(1) if val_m else '?'
    fx = float(at_m.group(1)) if at_m else 0
    fy = float(at_m.group(2)) if at_m else 0
    rot = float(at_m.group(3)) if at_m and at_m.group(3) else 0
    
    pad_pattern = r'\(pad "([^"]+)" ([^\s]+) ([^\s]+)'
    for pad_m in re.finditer(pad_pattern, block):
        pad_num = pad_m.group(1)
        start = pad_m.end()
        depth = 1
        i = start
        while i < len(block) and depth > 0:
            if block[i] == '(':
                depth += 1
            elif block[i] == ')':
                depth -= 1
            i += 1
        pad_text = block[pad_m.start():i]
        
        pad_at = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', pad_text)
        pad_net = re.search(r'\(net (\d+) "([^"]+)"\)', pad_text)
        
        if pad_at:
            px_rel = float(pad_at.group(1))
            py_rel = float(pad_at.group(2))
            rad = math.radians(rot)
            px_abs = fx + px_rel * math.cos(rad) - py_rel * math.sin(rad)
            py_abs = fy + px_rel * math.sin(rad) + py_rel * math.cos(rad)
            
            net_name = pad_net.group(2) if pad_net else 'unconnected'
            
            results.append({
                'ref': ref,
                'val': val,
                'pad': pad_num,
                'x': round(px_abs, 3),
                'y': round(py_abs, 3),
                'net': net_name,
            })

# Group by net
net_groups = {}
for r in results:
    n = r['net']
    if n not in net_groups:
        net_groups[n] = []
    net_groups[n].append(r)

with open(out_path, 'w', encoding='utf-8') as f:
    f.write("NET ANALYSIS\n")
    f.write("=" * 80 + "\n")
    for net_name, pads in sorted(net_groups.items(), key=lambda x: -len(x[1])):
        if net_name == 'unconnected' or len(pads) < 2:
            continue
        f.write(f"\n{net_name} ({len(pads)} pads):\n")
        for p in sorted(pads, key=lambda x: x['ref']):
            f.write(f"  {p['ref']:6s} pad {p['pad']:3s} ({p['val']:15s}) @ ({p['x']:7.2f}, {p['y']:7.2f})\n")
    
    f.write("\n" + "=" * 80 + "\n")
    f.write("U2 PIN MAPPING\n")
    f.write("=" * 80 + "\n")
    for r in results:
        if r['ref'] == 'U2':
            f.write(f"  pin {r['pad']:3s} -> {r['net']}\n")

print(f"Written to {out_path}")
