"""
Pure Python routing - with explicit flush and verification.
"""
import re, os, uuid, math

proj_dir = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost"
pcb_path = os.path.join(proj_dir, "S23XP_Hyd_Boost.kicad_pcb")
out_path = os.path.join(proj_dir, "output", "S23XP_Hyd_Boost_routed.kicad_pcb")

os.makedirs(os.path.dirname(out_path), exist_ok=True)

# Remove any lock files
for ext in ['.lck', '.kicad_prl']:
    lp = out_path + ext
    if os.path.exists(lp):
        os.remove(lp)

with open(pcb_path, 'r', encoding='utf-8') as f:
    content = f.read()

print(f"Original size: {len(content)} chars")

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

# ═══ Net codes from PCB ═══
net_codes = {}
for m in re.finditer(r'\(net (\d+) "([^"]+)"', content):
    net_codes[m.group(2)] = int(m.group(1))

def nc(name): return net_codes.get(name, 0)

# ═══ Netlist (from schematic analysis) ═══
netlist = {
    "VDDIN": [("C1","1"),("C2","1"),("C4","1"),("C9","1"),("C9","2"),("R2","1"),("R3","1"),("U2","7")],
    "VDD_BOOST": [("C5","1"),("C6","1"),("C7","1"),("C8","1"),("D1","1"),("D2","1"),("R4","1"),("R7","1"),("R8","1")],
    "Net-(D2-A)": [("L2","2"),("L3","2"),("D1","2"),("D2","2")],
    "GNDREF": [("C1","2"),("C2","2"),("C3","2"),("C4","2"),("C5","2"),("C6","2"),("C7","2"),("C8","2"),("R3","2"),("R6","2"),("R7","2"),("R8","2"),("U2","11")],
    "Net-(L1-Pad1)": [("U2","4"),("U2","5"),("L2","1"),("L3","1")],
    "Net-(U2-FB)": [("R5","2"),("R6","1"),("U2","2")],
    "Net-(C10-Pad1)": [("C10","1"),("R4","2"),("R5","1")],
    "Net-(R2-Pad2)": [("R2","2"),("U2","9")],
}

nu = lambda: str(uuid.uuid4())
entries = []

# ═══ ZONES ═══
BX1, BY1, BX2, BY2 = 75.0, 48.0, 90.0, 63.0
zm = 0.5; zx1, zx2 = BX1+zm, BX2-zm; zy1, zy2 = BY1+zm, BY2-zm

# Split
vb_xs = [footprints[r][p][0] for r,p in netlist["VDD_BOOST"] if r in footprints and p in footprints[r]]
vi_xs = [footprints[r][p][0] for r,p in netlist["VDDIN"] if r in footprints and p in footprints[r]]
split_x = (max(vb_xs) + min(vi_xs)) / 2

for nn, x1, x2 in [("VDD_BOOST", zx1, split_x), ("VDDIN", split_x, zx2)]:
    entries.append(f'\t(zone (net {nc(nn)} "{nn}") (layer "F.Cu") (tstamp "{nu()}")\n'
                   f'\t\t(hatch edge 0.508)\n'
                   f'\t\t(priority 1)\n'
                   f'\t\t(connect_pads (clearance 0.25))\n'
                   f'\t\t(min_thickness 0.25)\n'
                   f'\t\t(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))\n'
                   f'\t\t(polygon\n\t\t\t(pts (xy {x1} {zy1}) (xy {x2} {zy1}) (xy {x2} {zy2}) (xy {x1} {zy2}))\n'
                   f'\t\t)\n\t)')

d2a_pts = [footprints[r][p] for r,p in netlist["Net-(D2-A)"] if r in footprints and p in footprints[r]]
if d2a_pts:
    dx1 = min(p[0] for p in d2a_pts) - 1.0
    dx2 = max(p[0] for p in d2a_pts) + 1.0
    dy1 = min(p[1] for p in d2a_pts) - 1.0
    dy2 = max(p[1] for p in d2a_pts) + 1.0
    entries.append(f'\t(zone (net {nc("Net-(D2-A)")} "Net-(D2-A)") (layer "F.Cu") (tstamp "{nu()}")\n'
                   f'\t\t(hatch edge 0.508)\n\t\t(priority 2)\n'
                   f'\t\t(connect_pads (clearance 0.25))\n\t\t(min_thickness 0.3)\n'
                   f'\t\t(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))\n'
                   f'\t\t(polygon\n\t\t\t(pts (xy {dx1} {dy1}) (xy {dx2} {dy1}) (xy {dx2} {dy2}) (xy {dx1} {dy2}))\n'
                   f'\t\t)\n\t)')

print(f"Zones: 3, split={split_x:.2f}")

# ═══ TRACKS ═══
tc = 0
for nn, pad_list in netlist.items():
    if nn in ("VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF"): continue
    if len(pad_list) < 2: continue
    pts = [footprints[r][p] for r,p in pad_list if r in footprints and p in footprints[r]]
    if len(pts) < 2: continue
    pts.sort(key=lambda p: p[0])
    w = 0.25 if ("FB" in nn or "C10" in nn) else 0.4
    for i in range(len(pts)-1):
        entries.append(f'\t(segment (start {pts[i][0]} {pts[i][1]}) (end {pts[i+1][0]} {pts[i+1][1]}) (width {w}) (layer "F.Cu") (net {nc(nn)}) (tstamp "{nu()}"))')
        tc += 1
print(f"Tracks: {tc}")

# ═══ GND VIAS ═══
vc = 0
for ref, pad in netlist["GNDREF"]:
    if ref in footprints and pad in footprints[ref]:
        x, y = footprints[ref][pad]
        entries.append(f'\t(via (at {x} {y}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net {nc("GNDREF")}) (tstamp "{nu()}"))')
        vc += 1
print(f"Vias: {vc}")

# ═══ WRITE ═══
last_paren = content.rfind(')')
final = content[:last_paren].rstrip() + '\n' + '\n'.join(entries) + '\n)\n'

print(f"\nWriting {len(final)} chars...")
with open(out_path, 'w', encoding='utf-8') as f:
    written = f.write(final)
    f.flush()
    os.fsync(f.fileno())
    print(f"  Written: {written} chars")

# Verify
exists = os.path.exists(out_path)
sz = os.path.getsize(out_path) if exists else 0
print(f"  Exists: {exists}, Size: {sz}")

# Read back and verify format
if exists:
    with open(out_path, 'r', encoding='utf-8') as f:
        head = f.read(80)
    print(f"  Head: {head[:60]}")
    # Check balance of parens
    with open(out_path, 'r', encoding='utf-8') as f:
        full = f.read()
    opens = full.count('(')
    closes = full.count(')')
    print(f"  Parens: ( {opens}, ) {closes}, balanced: {opens == closes}")
