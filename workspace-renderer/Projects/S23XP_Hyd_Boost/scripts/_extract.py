import re, json

with open('S23XP_Hyd_Boost.kicad_pcb', 'r', encoding='utf-8') as f:
    pcb = f.read()

# Basic stats
print("=== BASIC STATS ===")
print(f"Thickness: {re.search(r'thickness\s+(\S+)', pcb).group(1)}")
print(f"Copper layers: {re.search(r'copper_layer_layers\s+\(([^)]+)\)', pcb).group(1)}")
print(f"Tracks: {len(re.findall(r'\(track\s+', pcb))}")
print(f"Segments: {len(re.findall(r'\(segment\s+', pcb))}")
print(f"Zones: {pcb.count('(zone')}")
print(f"Vias: {len(re.findall(r'\(via\s+(through|micro|blind_buried)\s+', pcb))}")

# Footprints using simple paren-depth parser
print("\n=== COMPONENTS ===")
lines = pcb.split('\n')
fps = []
fp_data = {}  # ref -> info

i = 0
while i < len(lines):
    line = lines[i]
    m = re.match(r'\s*\(footprint\s+"([^"]+)"', line)
    if m:
        fp_name = m.group(1)
        ref = val = layer = pos = rot = None
        
        for j in range(i, min(i+25, len(lines))):
            ll = lines[j]
            rm = re.search(r'"Reference"\s+"([^"]+)"', ll)
            vm = re.search(r'"Value"\s+"([^"]+)"', ll)
            pm = re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(\d+))?\)', ll)
            lm = re.search(r'\(layer\s+"([^"]+)"', ll)
            am = re.search(r'\(attr\s+([^\)]*)\)', ll)
            
            if rm: ref = rm.group(1)
            if vm and not val: val = vm.group(1)
            if pm: pos = pm.groups()[0]; pos_y = pm.groups()[1]; rot = pm.groups()[2] or '0'
            if lm: layer = lm.group(1)
            
            if ref and val and pos and not any(k in ll for k in ['(property "Datasheet"', '(property "Description"']):
                fps.append({
                    'ref': ref, 'val': val, 'fp': fp_name,
                    'pos_x': round(float(pos), 1), 'pos_y': round(float(pos_y), 1),
                    'rot': int(rot), 'layer': layer
                })
                break
    i += 1

for f in fps:
    print(f"{f['ref']}: {f['val']} | fp={f['fp'].split(':')[-1][:25]:25} | ({f['pos_x']:>6}, {f['pos_y']:>6}) rot={f['rot']} {f['layer']}")

# Board outline
print("\n=== BOARD OUTLINE ===")
outline_match = re.search(r'\(outline\s+\(([\s\S]*?)\n\t\)', pcb[:5000])  # search early section
if outline_match:
    pts = re.findall(r'xy\s+([\d.-]+)\s+([\d.-]+)', outline_match.group(1))
    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    w = max(xs)-min(xs)
    h = max(ys)-min(ys)
    print(f"Size: {w:.1f}mm x {h:.1f}mm (origin at {min(xs):.1f}, {min(ys):.1f})")

# Nets
print("\n=== NETS ===")
nets = dict(re.findall(r'\(net\s+(\d+)\s+"([^"]+)"', pcb))
for nid, nname in sorted(nets.items(), key=lambda x:int(x[0])):
    print(f"  {nid}: {nname}")

# Check routed vs unrouted nets  
print("\n=== ROUTING STATUS ===")
zoned_nets = set()
for zm in re.finditer(r'\(zone.*?net_ref\s+"([^"]+)"', pcb, re.DOTALL):
    zoned_nets.add(zm.group(1))
segment_nets = set()
for sm in re.finditer(r'\(segment.*?net_ref\s+"([^"]+)"', pcb, re.DOTALL):
    segment_nets.add(sm.group(1))
via_nets = set()
for vm in re.finditer(r'\(via.*?net_ref\s+"([^"]+)"', pcb, re.DOTALL):
    via_nets.add(vm.group(1))

all_routed = zoned_nets | segment_nets | via_nets
unrouted = set(nets.values()) - all_routed
print(f"Routed net count: {len(all_routed)}")
print(f"Unrouted net count: {len(unrouted)}")
if unrouted:
    print(f"Unrouted nets: {', '.join(sorted(unrouted))}")
