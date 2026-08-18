"""
S23XP_Hyd_Boost routing - v5 fix (Aug 11, 2026)
KiCad v10 zone format requires:
  - (net N) numeric code in zones (not string)
  - (net_name "Name") for the name
  - (fill yes (mode polygon) (thermal_gap X) (thermal_bridge_width X))
  - No (priority X)
  - Nets must be declared at top level: (net N "name")
"""
import re, os, uuid, math, shutil, json

proj_dir = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost"
pcb_path = os.path.join(proj_dir, "S23XP_Hyd_Boost.kicad_pcb")

# ═══ Determine version number ═══
hist_dir = os.path.join(proj_dir, "history")
existing = sorted([
    d for d in os.listdir(hist_dir)
    if os.path.isdir(os.path.join(hist_dir, d))
])

if existing:
    last = existing[-1]
    parts = last.split(".")
    parts[-1] = str(int(parts[-1]) + 1)
    version = ".".join(parts)
else:
    version = "01"

out_dir = os.path.join(hist_dir, version)
os.makedirs(out_dir, exist_ok=True)
print(f"Version: {version}")
print(f"Output: {out_dir}")

# ═══ Read source PCB ═══
with open(pcb_path, 'r', encoding='utf-8') as f:
    content = f.read()
print(f"Source size: {len(content)} chars")

# ═══ Extract unique net names from pad definitions ═══
net_names = set()
for m in re.finditer(r'\(net\s+"([^"]+)"', content):
    net_names.add(m.group(1))
# Remove unconnected nets
connected_nets = set(n for n in net_names if not n.startswith('unconnected'))
print(f"Connected nets: {len(connected_nets)}")

# Assign numeric codes
net_to_code = {}
code = 0
for n in sorted(connected_nets):
    net_to_code[n] = code
    code += 1

print("Net codes:")
for name, c in sorted(net_to_code.items(), key=lambda x: x[1]):
    print(f"  [{c}] {name}")

# ═══ Parse footprints + pad positions ═══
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
    for pm in re.finditer(r'\(pad\s+"([^"]+)"', block):
        pad_num = pm.group(1)
        start = pm.start()
        depth = 0
        i = start
        while i < len(block):
            if block[i] == '(': depth += 1
            elif block[i] == ')':
                depth -= 1
                if depth == 0: break
            i += 1
        pad_text = block[start:i+1]

        pad_at = re.search(r'\(at\s+([\d.\-]+)\s+([\d.\-]+)', pad_text)
        pad_net = re.search(r'\(net\s+"([^"]+)"', pad_text)

        if pad_at:
            px, py = float(pad_at.group(1)), float(pad_at.group(2))
            net_name = pad_net.group(1) if pad_net else ""
            rad = math.radians(rot)
            abs_x = fx + px * math.cos(rad) - py * math.sin(rad)
            abs_y = fy + px * math.sin(rad) + py * math.cos(rad)
            pads[pad_num] = {'x': round(abs_x, 4), 'y': round(abs_y, 4), 'net': net_name}
    footprints[ref] = {'fx': fx, 'fy': fy, 'rot': rot, 'pads': pads}

print(f"\nFootprints: {len(footprints)}")

# ═══ Build net → pad list ═══
net_pads = {}
for ref, fp in footprints.items():
    for pad_num, pad_info in fp['pads'].items():
        net = pad_info['net']
        if net and net in connected_nets:
            if net not in net_pads:
                net_pads[net] = []
            net_pads[net].append((ref, pad_num, pad_info['x'], pad_info['y']))

# ═══ Board edges ═══
edge_m = re.search(r'\(gr_rect\s*\n\s*\(start\s+([\d.\-]+)\s+([\d.\-]+)\)\s*\n\s*\(end\s+([\d.\-]+)\s+([\d.\-]+)\)\s*.*?\(layer\s+"Edge\.Cuts"\)', content, re.DOTALL)
if edge_m:
    BX1, BY1 = float(edge_m.group(1)), float(edge_m.group(2))
    BX2, BY2 = float(edge_m.group(3)), float(edge_m.group(4))
else:
    BX1, BY1, BX2, BY2 = 96.0, 50.5, 132.5, 74.0
print(f"Board: ({BX1},{BY1}) to ({BX2},{BY2})")

# ═══ Generate net declarations for v10 ═══
nu = lambda: str(uuid.uuid4())
net_declarations = []
for name, code in sorted(net_to_code.items(), key=lambda x: x[1]):
    net_declarations.append(f'\t(net {code} "{name}")')

# ═══ Generate routing entries ═══
entries = []

# ── ZONES (KiCad v10 format) ──
margin = 0.5
zx1, zy1 = BX1 + margin, BY1 + margin
zx2, zy2 = BX2 - margin, BY2 - margin

vb_xs = [p[2] for p in net_pads.get("VDD_BOOST", [])]
vi_xs = [p[2] for p in net_pads.get("VDDIN", [])]
split_x = (max(vb_xs) + min(vi_xs)) / 2 if vb_xs and vi_xs else (BX1 + BX2) / 2
print(f"Split x = {split_x:.2f}")

def zone_v10(net_name, net_code, x1, y1, x2, y2, clearance=0.25, min_thick=0.25, priority=None):
    """KiCad v10 zone format"""
    lines = [f'\t(zone (net {net_code}) (net_name "{net_name}") (layer "F.Cu") (tstamp "{nu()}")']
    lines.append(f'\t\t(hatch edge 0.508)')
    if priority is not None:
        lines.append(f'\t\t(priority {priority})')
    lines.append(f'\t\t(connect_pads (clearance {clearance}))')
    lines.append(f'\t\t(min_thickness {min_thick})')
    lines.append(f'\t\t(filled_areas_thickness no)')
    # KiCad v10: fill must be single-line with 'yes' as first arg, not (fill (yes) ...)
    lines.append(f'\t\t(fill yes (mode polygon) (thermal_gap 0.254) (thermal_bridge_width 0.254))')
    lines.append(f'\t\t(polygon')
    lines.append(f'\t\t\t(pts (xy {x1} {y1}) (xy {x2} {y1}) (xy {x2} {y2}) (xy {x1} {y2}))')
    lines.append(f'\t\t)')
    lines.append(f'\t)')
    return '\n'.join(lines)

# Zone 1: VDD_BOOST
if "VDD_BOOST" in net_pads:
    entries.append(zone_v10("VDD_BOOST", net_to_code["VDD_BOOST"], zx1, zy1, split_x, zy2))
    print(f"  Zone VDD_BOOST")

# Zone 2: VDDIN
if "VDDIN" in net_pads:
    entries.append(zone_v10("VDDIN", net_to_code["VDDIN"], split_x, zy1, zx2, zy2))
    print(f"  Zone VDDIN")

# Zone 3: Net-(D2-A)
d2a_pads = net_pads.get("Net-(D2-A)", [])
if d2a_pads:
    dx1 = min(p[2] for p in d2a_pads) - 1.0
    dx2 = max(p[2] for p in d2a_pads) + 1.0
    dy1 = min(p[3] for p in d2a_pads) - 1.0
    dy2 = max(p[3] for p in d2a_pads) + 1.0
    entries.append(zone_v10("Net-(D2-A)", net_to_code["Net-(D2-A)"], dx1, dy1, dx2, dy2, min_thick=0.3))
    print(f"  Zone Net-(D2-A)")

# ── SIGNAL TRACKS ──
nets_to_skip = {"VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF"}
track_count = 0

for nn in sorted(net_pads.keys()):
    if nn in nets_to_skip:
        continue
    pads = net_pads[nn]
    if len(pads) < 2:
        continue

    pads_sorted = sorted(pads, key=lambda p: p[2])
    w = 0.15 if ("FB" in nn or "C10" in nn) else 0.25

    for i in range(len(pads_sorted) - 1):
        r1, p1, x1, y1 = pads_sorted[i]
        r2, p2, x2, y2 = pads_sorted[i + 1]
        entries.append(
            f'\t(segment (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f})'
            f' (width {w}) (layer "F.Cu") (net "{nn}") (uuid "{nu()}"))')
        track_count += 1
    print(f"  {nn}: {len(pads)} pads -> {len(pads)-1} segments (w={w})")

# ── GND VIAS ──
gnd_pads = net_pads.get("GNDREF", [])
via_count = 0
for ref, pn, x, y in gnd_pads:
    entries.append(
        f'\t(via (at {x:.4f} {y:.4f}) (size 0.6) (drill 0.3)'
        f' (layers "F.Cu" "B.Cu") (net "GNDREF") (uuid "{nu()}"))')
    via_count += 1

# ═══ Build final PCB content ═══
# Insert net declarations after (setup ...) block
# Find the position right after the last ')' of the (setup ...) section
# Strategy: find "(footprint" first occurrence, insert nets before it

first_fp = content.find('(footprint ')
if first_fp == -1:
    print("ERROR: No footprint found!")
    exit(1)

# Insert net declarations before the first footprint
before_fp = content[:first_fp]
after_fp = content[first_fp:]

# Check if nets are already declared in the original
existing_nets = re.findall(r'\(net\s+\d+\s+"[^"]*"\)', before_fp)
if existing_nets:
    print(f"Found {len(existing_nets)} existing net declarations")
    # Replace existing net declarations with ours
    # Find the block of net declarations
    net_block_start = before_fp.find('(net ')
    if net_block_start != -1:
        # Find end of net block
        net_block_end = before_fp.rfind(')')
        # Actually, let's find the last net declaration line
        lines_before = before_fp.split('\n')
        net_lines = [i for i, line in enumerate(lines_before) if line.strip().startswith('(net ')]
        if net_lines:
            # Replace all net lines with our declarations
            new_lines = []
            skip_net = False
            for i, line in enumerate(lines_before):
                stripped = line.strip()
                if stripped.startswith('(net '):
                    if not skip_net:
                        new_lines.extend(net_declarations)
                        skip_net = True
                    continue
                else:
                    skip_net = False
                    new_lines.append(line)
            before_fp = '\n'.join(new_lines)
    final_content = before_fp + '\n' + after_fp
else:
    # No existing net declarations - insert before first footprint
    final_content = before_fp + '\n'.join(net_declarations) + '\n' + after_fp

# Now insert routing entries before (embedded_fonts no)
ef_pos = final_content.rfind('(embedded_fonts no)')
if ef_pos == -1:
    ef_pos = final_content.rfind(')')
    insert_before = final_content[:ef_pos].rstrip() + '\n'
    insert_after = ')\n'
else:
    insert_before = final_content[:ef_pos]
    insert_after = final_content[ef_pos:]

final_content = insert_before + '\n'.join(entries) + '\n' + insert_after

# Verify paren balance
opens = final_content.count('(')
closes = final_content.count(')')
print(f"\nParen balance: ( = {opens}, ) = {closes}, balanced = {opens == closes}")

if opens != closes:
    print("ERROR: Unbalanced parens!")
    exit(1)

# ═══ Write ═══
out_pcb = os.path.join(out_dir, "S23XP_Hyd_Boost.kicad_pcb")
with open(out_pcb, 'w', encoding='utf-8') as f:
    f.write(final_content)

file_size = os.path.getsize(out_pcb)
print(f"\nWritten: {out_pcb}")
print(f"File size: {file_size} bytes")

# Copy project files
for fname in ['S23XP_Hyd_Boost.kicad_pro', 'S23XP_Hyd_Boost.kicad_sch', 'fp-lib-table', 'sym-lib-table']:
    src = os.path.join(proj_dir, fname)
    dst = os.path.join(out_dir, fname)
    if os.path.exists(src):
        shutil.copy2(src, dst)

summary = {
    "version": version,
    "date": "2026-08-11",
    "zones": 3,
    "tracks": track_count,
    "vias": via_count,
    "file_size": file_size,
    "split_x": split_x,
    "net_count": len(net_to_code),
}
summary_path = os.path.join(out_dir, "routing_summary.json")
with open(summary_path, 'w') as f:
    json.dump(summary, f, indent=2)

print(f"\n=== ROUTING v5 FIX SUMMARY ===")
print(f"Version: {version}")
print(f"Net declarations: {len(net_to_code)}")
print(f"Zones: 3")
print(f"Tracks: {track_count}")
print(f"Vias: {via_count}")
print(f"File: {file_size} bytes")
