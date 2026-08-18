import re, json, sys

with open(sys.argv[1], encoding='utf-8') as f:
    content = f.read()

# Parse net list
nets = {}
for m in re.finditer(r'\(net (\d+) "([^"]+)"', content):
    nets[int(m.group(1))] = m.group(2)

# Parse footprints and pads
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
    
    # Find all pad entries
    pad_pattern = r'\(pad "([^"]+)" ([^\s]+) ([^\s]+)'
    for pad_m in re.finditer(pad_pattern, block):
        pad_num = pad_m.group(1)
        # Get the text after this pad match until next (pad or end of block
        start = pad_m.end()
        # Find the matching closing paren for this pad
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
        pad_size = re.search(r'\(size ([\d.\-]+) ([\d.\-]+)\)', pad_text)
        pad_layers = re.search(r'\(layers ([^\)]+)\)', pad_text)
        
        if pad_at:
            px_rel = float(pad_at.group(1))
            py_rel = float(pad_at.group(2))
            import math
            rad = math.radians(rot)
            px_abs = fx + px_rel * math.cos(rad) - py_rel * math.sin(rad)
            py_abs = fy + px_rel * math.sin(rad) + py_rel * math.cos(rad)
            
            net_id = int(pad_net.group(1)) if pad_net else 0
            net_name = pad_net.group(2) if pad_net else 'unconnected'
            
            results.append({
                'ref': ref,
                'val': val,
                'pad': pad_num,
                'x': round(px_abs, 3),
                'y': round(py_abs, 3),
                'net_id': net_id,
                'net': net_name,
                'layers': pad_layers.group(1).strip() if pad_layers else '?'
            })

# Group by net
net_groups = {}
for r in results:
    n = r['net']
    if n not in net_groups:
        net_groups[n] = []
    net_groups[n].append(r)

# Print net analysis
print("=" * 80)
print("NET ANALYSIS - Sorted by pad count")
print("=" * 80)
for net_name, pads in sorted(net_groups.items(), key=lambda x: -len(x[1])):
    if net_name == 'unconnected' or len(pads) < 2:
        continue
    print(f"\n  {net_name} ({len(pads)} pads):")
    for p in sorted(pads, key=lambda x: x['ref']):
        print(f"    {p['ref']:6s} pad {p['pad']:3s} ({p['val']:15s}) @ ({p['x']:7.2f}, {p['y']:7.2f})")

# Print U2 pin mapping
print("\n" + "=" * 80)
print("U2 PIN MAPPING")
print("=" * 80)
for r in results:
    if r['ref'] == 'U2':
        print(f"  pin {r['pad']:3s} -> {r['net']}")
