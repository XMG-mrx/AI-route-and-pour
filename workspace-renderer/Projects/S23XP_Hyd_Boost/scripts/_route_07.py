"""
S23XP_Hyd_Boost routing - Route 07
Based on Aug 7 _route_pure2.py, adapted for KiCad v10 format.
Changes from v7/v8:
  - net refs in segments: (net "NetName") not (net N)
  - zone format: (net N) (net_name "Name") + thermal_gap/thermal_bridge_width
  - zone fill: (fill yes (mode polygon) (thermal_gap X) (thermal_bridge_width X))
  - net declarations at top: (net N "Name")
  - Board bounds extracted from Edge.Cuts, not hardcoded
  - Netlist from PCB pads, not hardcoded schematic netlist

Output: history/07/
"""
import re, os, uuid, math, shutil, json

proj_dir = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost"
pcb_path = os.path.join(proj_dir, "S23XP_Hyd_Boost.kicad_pcb")

# ═══ Output directory ═══
out_dir = os.path.join(proj_dir, "history", "07")
os.makedirs(out_dir, exist_ok=True)
print(f"Output: {out_dir}")

with open(pcb_path, 'r', encoding='utf-8') as f:
    content = f.read()
print(f"Source size: {len(content)} chars")

# ═══ Parse pad positions ═══
footprints = {}
blocks = content.split('(footprint ')
for block in blocks[1:]:
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
    at_m = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', block)
    if not ref_m or not at_m:
        continue
    ref = ref_m.group(1)
    fx, fy = float(at_m.group(1)), float(at_m.group(2))
    rot = float(at_m.group(3)) if at_m.group(3) else 0
    
    pads = {}
    for pm in re.finditer(r'\(pad "([^"]+)" (\w+) (\w+)', block):
        pad_num = pm.group(1)
        start = pm.end()
        depth = 1; i = start
        while i < len(block) and depth > 0:
            if block[i] == '(': depth += 1
            elif block[i] == ')': depth -= 1
            i += 1
        pad_text = block[pm.start():i]
        pad_at = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)', pad_text)
        if pad_at:
            px, py = float(pad_at.group(1)), float(pad_at.group(2))
            rad = math.radians(rot)
            abs_x = fx + px * math.cos(rad) - py * math.sin(rad)
            abs_y = fy + px * math.sin(rad) + py * math.cos(rad)
            pads[pad_num] = (round(abs_x, 4), round(abs_y, 4))
    footprints[ref] = pads

print(f"Footprints: {len(footprints)}")

# ═══ Extract connected nets from PCB pads (not hardcoded) ═══
pad_nets = set()
for m in re.finditer(r'\(net\s+"([^"]+)"', content):
    n = m.group(1)
    if not n.startswith('unconnected'):
        pad_nets.add(n)

connected_nets = sorted(pad_nets)
print(f"Connected nets: {len(connected_nets)}")
for n in connected_nets:
    print(f"  {n}")

# Build net → code mapping
net_to_code = {}
for i, n in enumerate(connected_nets):
    net_to_code[n] = i

def nc(name):
    """Get net code for zone via declarations"""
    return net_to_code.get(name, 0)

# ═══ Build net → pad list from PCB (source of truth) ═══
net_pads = {}  # net_name -> [(ref, pad_num, x, y), ...]
for ref, fp_pads in footprints.items():
    # Need to also extract net info per pad
    # Re-parse to get net name
    for block in blocks[1:]:
        ref_m2 = re.search(r'\(property "Reference" "([^"]+)"', block)
        if not ref_m2 or ref_m2.group(1) != ref:
            continue
        at_m2 = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', block)
        if not at_m2:
            break
        fx2, fy2 = float(at_m2.group(1)), float(at_m2.group(2))
        rot2 = float(at_m2.group(3)) if at_m2.group(3) else 0
        
        for pm2 in re.finditer(r'\(pad "([^"]+)" (\w+) (\w+)', block):
            pad_num = pm2.group(1)
            start = pm2.end()
            depth = 1; j = start
            while j < len(block) and depth > 0:
                if block[j] == '(': depth += 1
                elif block[j] == ')': depth -= 1
                j += 1
            pad_text2 = block[pm2.start():j]
            pad_at2 = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)', pad_text2)
            pad_net2 = re.search(r'\(net\s+"([^"]+)"', pad_text2)
            if pad_at2 and pad_net2:
                px2, py2 = float(pad_at2.group(1)), float(pad_at2.group(2))
                net_name = pad_net2.group(1)
                if not net_name.startswith('unconnected'):
                    rad2 = math.radians(rot2)
                    ax = fx2 + px2 * math.cos(rad2) - py2 * math.sin(rad2)
                    ay = fy2 + px2 * math.sin(rad2) + py2 * math.cos(rad2)
                    key = f"{ref}.{pad_num}"
                    if key not in [(r,p,x,y)[:2] for r,p,x,y in net_pads.get(net_name, [])]:
                        if net_name not in net_pads:
                            net_pads[net_name] = []
                        net_pads[net_name].append((ref, pad_num, round(ax, 4), round(ay, 4)))
        break

print(f"\nNet pad counts:")
for nn in sorted(net_pads.keys()):
    print(f"  {nn}: {len(net_pads[nn])} pads")

# ═══ Board edges from Edge.Cuts gr_rect ═══
edge_m = re.search(
    r'\(gr_rect\s*\n\s*\(start\s+([\d.\-]+)\s+([\d.\-]+)\)\s*\n\s*\(end\s+([\d.\-]+)\s+([\d.\-]+)\)\s*.*?\(layer\s+"Edge\.Cuts"\)',
    content, re.DOTALL
)
if edge_m:
    BX1, BY1 = float(edge_m.group(1)), float(edge_m.group(2))
    BX2, BY2 = float(edge_m.group(3)), float(edge_m.group(4))
else:
    BX1, BY1, BX2, BY2 = 96.0, 50.5, 132.5, 74.0
print(f"\nBoard: ({BX1},{BY1}) to ({BX2},{BY2})")

# ═══ Net declarations for KiCad v10 ═══
nu = lambda: str(uuid.uuid4())
net_decls = []
for name, code in sorted(net_to_code.items(), key=lambda x: x[1]):
    net_decls.append(f'\t(net {code} "{name}")')

# ═══ Generate routing entries ═══
entries = []

# ── ZONES (KiCad v10 format) ──
zm = 0.5
zx1, zy1 = BX1 + zm, BY1 + zm
zx2, zy2 = BX2 - zm, BY2 - zm

# Split point
vb_xs = [p[2] for p in net_pads.get("VDD_BOOST", [])]
vi_xs = [p[2] for p in net_pads.get("VDDIN", [])]
if vb_xs and vi_xs:
    split_x = (max(vb_xs) + min(vi_xs)) / 2
else:
    split_x = (BX1 + BX2) / 2

def make_zone(net_name, net_code, x1, y1, x2, y2, min_thick=0.25):
    """KiCad v10 zone format"""
    return (f'\t(zone (net {net_code}) (net_name "{net_name}") (layer "F.Cu") (tstamp "{nu()}")\n'
            f'\t\t(hatch edge 0.508)\n'
            f'\t\t(connect_pads (clearance 0.25))\n'
            f'\t\t(min_thickness {min_thick})\n'
            f'\t\t(filled_areas_thickness no)\n'
            f'\t\t(fill yes (mode polygon) (thermal_gap 0.254) (thermal_bridge_width 0.254))\n'
            f'\t\t(polygon\n\t\t\t(pts (xy {x1} {y1}) (xy {x2} {y1}) (xy {x2} {y2}) (xy {x1} {y2}))\n'
            f'\t\t)\n\t)')

# Zone 1: VDD_BOOST (left side of split)
if "VDD_BOOST" in net_pads:
    entries.append(make_zone("VDD_BOOST", nc("VDD_BOOST"), zx1, zy1, split_x, zy2))

# Zone 2: VDDIN (right side of split)
if "VDDIN" in net_pads:
    entries.append(make_zone("VDDIN", nc("VDDIN"), split_x, zy1, zx2, zy2))

# Zone 3: Net-(D2-A) - rect around LX node pads
d2a_pads = net_pads.get("Net-(D2-A)", [])
if d2a_pads:
    dx1 = min(p[2] for p in d2a_pads) - 1.0
    dx2 = max(p[2] for p in d2a_pads) + 1.0
    dy1 = min(p[3] for p in d2a_pads) - 1.0
    dy2 = max(p[3] for p in d2a_pads) + 1.0
    entries.append(make_zone("Net-(D2-A)", nc("Net-(D2-A)"), dx1, dy1, dx2, dy2, min_thick=0.3))

print(f"Zones: {len([e for e in entries if '(zone' in e])}, split_x={split_x:.2f}")

# ── TRACKS (signal nets only, skip zone-handled nets) ┐
# Same logic as Aug 7: chain pads sorted by x
nets_to_skip = {"VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF"}
tc = 0

for nn in sorted(net_pads.keys()):
    if nn in nets_to_skip:
        continue
    pad_list = net_pads[nn]
    if len(pad_list) < 2:
        continue
    pts = [(r, p, x, y) for r, p, x, y in pad_list]
    pts.sort(key=lambda p: p[2])  # sort by x
    w = 0.25 if ("FB" in nn or "C10" in nn) else 0.25  # KiCad min is 0.2, use 0.25
    for i in range(len(pts) - 1):
        x1, y1 = pts[i][2], pts[i][3]
        x2, y2 = pts[i+1][2], pts[i+1][3]
        # KiCad v10: string net name in segment
        entries.append(f'\t(segment (start {x1} {y1}) (end {x2} {y2}) (width {w}) (layer "F.Cu") (net "{nn}") (uuid "{nu()}"))')
        tc += 1

print(f"Tracks: {tc}")

# ═══ Insert net declarations ═══
# Find first (footprint and insert net declarations before it
first_fp = content.find('(footprint ')
if first_fp != -1:
    before_fp = content[:first_fp]
    after_fp = content[first_fp:]
    # Check if net declarations already exist
    if re.search(r'\(net \d+ "', before_fp):
        # Replace existing net declarations
        lines_before = before_fp.split('\n')
        new_lines = []
        in_net_block = False
        for line in lines_before:
            if re.match(r'\s*\(net \d+ "', line):
                if not in_net_block:
                    new_lines.extend(net_decls)
                    in_net_block = True
                continue
            else:
                in_net_block = False
                new_lines.append(line)
        before_fp = '\n'.join(new_lines)
    content_with_nets = before_fp + '\n' + after_fp
else:
    content_with_nets = content

# ═══ Insert routing entries before (embedded_fonts no) ═══
ef_pos = content_with_nets.rfind('(embedded_fonts no)')
if ef_pos == -1:
    ef_pos = content_with_nets.rfind(')')
    insert_before = content_with_nets[:ef_pos].rstrip() + '\n'
    insert_after = ')\n'
else:
    insert_before = content_with_nets[:ef_pos]
    insert_after = content_with_nets[ef_pos:]

final = insert_before + '\n'.join(entries) + '\n' + insert_after

# Verify
opens = final.count('(')
closes = final.count(')')
print(f"\nParens: ( {opens}, ) {closes}, balanced: {opens == closes}")
if opens != closes:
    print("ERROR: unbalanced!")
    exit(1)

# ═══ Write ═══
out_pcb = os.path.join(out_dir, "S23XP_Hyd_Boost.kicad_pcb")
with open(out_pcb, 'w', encoding='utf-8') as f:
    f.write(final)

file_size = os.path.getsize(out_pcb)
print(f"\nWritten: {out_pcb}")
print(f"File size: {file_size} bytes")

# Copy project files
for fname in ['S23XP_Hyd_Boost.kicad_pro', 'S23XP_Hyd_Boost.kicad_sch', 'fp-lib-table', 'sym-lib-table']:
    src = os.path.join(proj_dir, fname)
    dst = os.path.join(out_dir, fname)
    if os.path.exists(src):
        shutil.copy2(src, dst)

# Summary
zone_count = len([e for e in entries if '(zone' in e])
summary = {
    "version": "07",
    "date": "2026-08-11",
    "zones": zone_count,
    "tracks": tc,
    "vias": 0,
    "file_size": file_size,
    "split_x": split_x,
    "source": "Aug 7 _route_pure2.py adapted for KiCad v10",
}
summary_path = os.path.join(out_dir, "routing_summary.json")
with open(summary_path, 'w') as f:
    json.dump(summary, f, indent=2)

print(f"\n=== ROUTE 07 SUMMARY ===")
print(f"Zones: {zone_count}")
print(f"Tracks: {tc}")
print(f"File: {file_size} bytes")
print(f"Split: x={split_x:.2f}")
