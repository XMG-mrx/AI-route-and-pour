#!/usr/bin/env python3
"""Parse pads from .kicad_pcb, grouped by net. Output JSON + human-readable."""
import re, math, json, sys

filepath = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\02\S23XP_Hyd_Boost.kicad_pcb'

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

sys.stderr.write(f"File loaded: {len(content)} bytes\n")

# Find footprint blocks
def find_matching(text, start):
    depth = 0
    for ci in range(start, len(text)):
        if text[ci] == '(': depth += 1
        elif text[ci] == ')':
            depth -= 1
            if depth == 0: return ci
    return -1

pads_info = []
i = 0
while True:
    pos = content.find('(footprint ', i)
    if pos == -1: break
    end = find_matching(content, pos)
    if end == -1: break
    block = content[pos:end+1]

    ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
    ref = ref_m.group(1) if ref_m else '?'

    fp_at = re.search(r'\(at\s+([\d.]+)\s+([\d.]+)(?:\s+(-?[\d.]+))?\)', block)
    fp_x = float(fp_at.group(1)) if fp_at else 0
    fp_y = float(fp_at.group(2)) if fp_at else 0
    fp_rot = float(fp_at.group(3)) if (fp_at and fp_at.group(3)) else 0

    # Pad regex - multiline, layers can have multiple quoted values
    for pm in re.finditer(
        r'\(pad\s+"(\d+)"\s+(\S+)\s+(\S+)\s+'
        r'\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+(-?[\d.]+))?\)\s+'
        r'\(size\s+([\d.]+)\s+([\d.]+)\)\s+'
        r'\(layers\s+("[^"]+"(?:\s+"[^"]+")*)\)'
        r'(?:\s+\(roundrect_rratio\s+[\d.]+\))?'
        r'(?:\s+\(net\s+"([^"]+)"\))?'
        r'(?:\s+\(pinfunction\s+"([^"]+)"\))?',
        block, re.MULTILINE
    ):
        rx = float(pm.group(4))
        ry = float(pm.group(5))
        rot = math.radians(fp_rot)
        ax = fp_x + rx * math.cos(rot) - ry * math.sin(rot)
        ay = fp_y + rx * math.sin(rot) + ry * math.cos(rot)
        
        pad_num = pm.group(1)
        net = pm.group(10) if pm.group(10) else ''
        pinfunc = pm.group(11) if pm.group(11) else ''
        layers = pm.group(9)
        
        pads_info.append({
            'ref': ref, 'pad': pad_num, 'pinfunc': pinfunc,
            'x': round(ax, 4), 'y': round(ay, 4),
            'w': float(pm.group(7)), 'h': float(pm.group(8)),
            'net': net, 'layers': layers
        })

    i = end + 1

sys.stderr.write(f"Total pads: {len(pads_info)}\n")

# Group by net
nets = {}
for p in pads_info:
    n = p['net']
    if n not in nets: nets[n] = []
    nets[n].append(p)

# Output
out_path = sys.argv[2] if len(sys.argv) > 2 else None
result = {}
for nn in sorted(nets.keys(), key=lambda n: len(nets[n]), reverse=True):
    ps = nets[nn]
    print(f"=== {nn} ({len(ps)} pads) ===")
    result[nn] = []
    for p in ps:
        line = f"  {p['ref']:4s} pad {p['pad']:2s} ({p['pinfunc']:10s}) @ ({p['x']:.2f}, {p['y']:.2f}) w={p['w']:.2f} h={p['h']:.2f}"
        print(line)
        result[nn].append(p)
    print()

if out_path:
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    sys.stderr.write(f"JSON saved to {out_path}\n")

print("DONE")
