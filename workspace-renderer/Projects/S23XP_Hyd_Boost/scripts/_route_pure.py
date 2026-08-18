"""
Pure Python routing - no pcbnew dependency.
Reads PCB s-expression, extracts pad positions from net definitions,
generates routing entries, writes new file.
"""
import re, os, uuid, json

proj_dir = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost"
pcb_path = os.path.join(proj_dir, "S23XP_Hyd_Boost.kicad_pcb")
out_path = os.path.join(proj_dir, "S23XP_Hyd_Boost_routed.kicad_pcb")

with open(pcb_path, 'r', encoding='utf-8') as f:
    content = f.read()

# ═══ Step 1: Extract pad positions ═══
# KiCad stores net assignments within each pad entry as (net N "name")
# But we found earlier that pads DON'T have net fields in the raw text
# So we need to use the schematic-derived netlist

# Since we know the circuit from the schematic, define the netlist manually
# Based on the schematic analysis:
# SY7304 pin mapping: 1=NC, 2=FB, 3=NC, 4=LX, 5=LX, 6=NC, 7=IN, 8=NC, 9=EN, 10=NC, 11=EPAD(GND)
# D1 (MBR0540): 1=K, 2=A
# D2 (SS310B): 1=K, 2=A
# L2: 1, 2 (generic inductor)
# L3: 1, 2

# Net assignments based on schematic tracing:
netlist = {
    "VDDIN": [
        ("C1", "1"), ("C2", "1"), ("C4", "1"), ("C9", "1"), ("C9", "2"),
        ("R2", "1"), ("R3", "1"), ("U2", "7"),
    ],
    "VDD_BOOST": [
        ("C5", "1"), ("C6", "1"), ("C7", "1"), ("C8", "1"),
        ("D2", "1"), ("R4", "1"), ("R7", "1"), ("R8", "1"),
    ],
    "Net-(D2-A)": [
        ("L2", "2"), ("L3", "2"), ("D1", "2"), ("D2", "2"),
        ("C7", "2"), ("C8", "2"),
    ],
    "GNDREF": [
        ("C1", "2"), ("C2", "2"), ("C3", "2"), ("C4", "2"),
        ("C5", "2"), ("C6", "2"),
        ("R3", "2"), ("R6", "2"), ("R7", "2"), ("R8", "2"),
        ("U2", "11"),
    ],
    "Net-(L1-Pad1)": [
        ("U2", "4"), ("U2", "5"), ("L2", "1"), ("L3", "1"),
    ],
    "Net-(U2-FB)": [
        ("R5", "2"), ("R6", "1"), ("U2", "2"),
    ],
    "Net-(C10-Pad1)": [
        ("C10", "1"), ("R4", "2"), ("R5", "1"),
    ],
    "Net-(C10-Pad2)": [
        ("C10", "2"),
    ],
    "Net-(R2-Pad2)": [
        ("R2", "2"), ("U2", "9"),
    ],
    "Net-(D1-A)": [
        ("D1", "1"),  # D1 cathode - wait, MBR0540 pin 1 = K (cathode)
    ],
}

# Hmm, D1 pin 1 is cathode (K), pin 2 is anode (A)
# D1 K (pin 1) should connect to VDD_BOOST (output)
# D1 A (pin 2) should connect to the rectifier node (Net-(D2-A))

# Actually let me reconsider:
# D1 (MBR0540): K=pin1 (connects to output), A=pin2 (connects to LX/rectifier)
# D2 (SS310B): K=pin1 (output), A=pin2 (rectifier)
# So D1.1 should be VDD_BOOST, D2.1 should be VDD_BOOST ✓ (already in netlist)
# D1.2 should be Net-(D2-A) ✓ (already in netlist)

# Also: C7 pad 2 and C8 pad 2 are in Net-(D2-A)?? 
# Wait - C7 and C8 are output caps. Pin 1 = VDD_BOOST, Pin 2 = GND.
# Let me fix:
# C7: 1=VDD_BOOST, 2=GNDREF
# C8: 1=VDD_BOOST, 2=GNDREF

# Remove C7.2 and C8.2 from Net-(D2-A)
netlist["Net-(D2-A)"] = [
    ("L2", "2"), ("L3", "2"), ("D1", "2"), ("D2", "2"),
]
# Add C7.2 and C8.2 to GNDREF
netlist["GNDREF"].extend([("C7", "2"), ("C8", "2")])

# D1.1 (cathode) → VDD_BOOST
netlist["VDD_BOOST"].append(("D1", "1"))

print("Netlist defined:")
for nn, pads in sorted(netlist.items(), key=lambda x: -len(x[1])):
    print(f"  {nn}: {len(pads)} pads")

# ═══ Step 2: Extract pad positions from PCB ═══
# Parse footprint positions and pad offsets
footprints = {}
blocks = content.split('(footprint ')
for block in blocks[1:]:
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
    at_m = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', block)
    if not ref_m or not at_m:
        continue
    
    ref = ref_m.group(1)
    fx = float(at_m.group(1))
    fy = float(at_m.group(2))
    rot = float(at_m.group(3)) if at_m.group(3) else 0
    
    # Extract pad positions
    pads = {}
    for pm in re.finditer(r'\(pad "([^"]+)" (\w+) (\w+)', block):
        pad_num = pm.group(1)
        # Find (at x y) within this pad
        start = pm.end()
        depth = 1
        i = start
        while i < len(block) and depth > 0:
            if block[i] == '(': depth += 1
            elif block[i] == ')': depth -= 1
            i += 1
        pad_text = block[pm.start():i]
        
        pad_at = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)', pad_text)
        if pad_at:
            px = float(pad_at.group(1))
            py = float(pad_at.group(2))
            # Apply footprint rotation
            import math
            rad = math.radians(rot)
            abs_x = fx + px * math.cos(rad) - py * math.sin(rad)
            abs_y = fy + px * math.sin(rad) + py * math.cos(rad)
            pads[pad_num] = (round(abs_x, 4), round(abs_y, 4))
    
    footprints[ref] = pads

print(f"\nFootprints parsed: {len(footprints)}")

# ═══ Step 3: Generate routing entries ═══
new_uuid = lambda: str(uuid.uuid4())
entries = []

# Board bounds (from Edge.Cuts)
# Board: 75.0 to 90.0 in X, 48.0 to 63.0 in Y
BX1, BY1, BX2, BY2 = 75.0, 48.0, 90.0, 63.0
zm = 0.5

# --- ZONES ---
# Find split point
vb_xs = []
for ref, pad in netlist["VDD_BOOST"]:
    if ref in footprints and pad in footprints[ref]:
        vb_xs.append(footprints[ref][pad][0])
vi_xs = []
for ref, pad in netlist["VDDIN"]:
    if ref in footprints and pad in footprints[ref]:
        vi_xs.append(footprints[ref][pad][0])

split_x = (max(vb_xs) + min(vi_xs)) / 2 if vb_xs and vi_xs else (BX1+BX2)/2
zx1, zx2 = BX1 + zm, BX2 - zm
zy1, zy2 = BY1 + zm, BY2 - zm

# Get net codes from the PCB file's net definitions
net_codes = {}
for m in re.finditer(r'\(net (\d+) "([^"]+)"', content):
    net_codes[m.group(2)] = int(m.group(1))

def nc(name):
    return net_codes.get(name, 0)

# VDD_BOOST zone (left)
entries.append(f"""
	(zone (net {nc("VDD_BOOST")} "VDD_BOOST") (layer "F.Cu") (tstamp "{new_uuid()}")
		(hatch edge 0.508)
		(priority 1)
		(connect_pads (clearance 0.25))
		(min_thickness 0.25)
		(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))
		(polygon
			(pts (xy {zx1} {zy1}) (xy {split_x} {zy1}) (xy {split_x} {zy2}) (xy {zx1} {zy2}))
		)
	)""")

# VDDIN zone (right)
entries.append(f"""
	(zone (net {nc("VDDIN")} "VDDIN") (layer "F.Cu") (tstamp "{new_uuid()}")
		(hatch edge 0.508)
		(priority 1)
		(connect_pads (clearance 0.25))
		(min_thickness 0.25)
		(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))
		(polygon
			(pts (xy {split_x} {zy1}) (xy {zx2} {zy1}) (xy {zx2} {zy2}) (xy {split_x} {zy2}))
		)
	)""")

# Net-(D2-A) zone (center)
d2a_pts = []
for ref, pad in netlist["Net-(D2-A)"]:
    if ref in footprints and pad in footprints[ref]:
        d2a_pts.append(footprints[ref][pad])
if d2a_pts:
    dx1 = min(p[0] for p in d2a_pts) - 1.0
    dx2 = max(p[0] for p in d2a_pts) + 1.0
    dy1 = min(p[1] for p in d2a_pts) - 1.0
    dy2 = max(p[1] for p in d2a_pts) + 1.0
    entries.append(f"""
	(zone (net {nc("Net-(D2-A)")} "Net-(D2-A)") (layer "F.Cu") (tstamp "{new_uuid()}")
		(hatch edge 0.508)
		(priority 2)
		(connect_pads (clearance 0.25))
		(min_thickness 0.3)
		(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))
		(polygon
			(pts (xy {dx1} {dy1}) (xy {dx2} {dy1}) (xy {dx2} {dy2}) (xy {dx1} {dy2}))
		)
	)""")

print(f"\nZones: 3, split at x={split_x:.2f}")

# --- SIGNAL TRACKS ---
track_count = 0
for nn, pad_list in netlist.items():
    if nn in ("VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF"):
        continue  # handled by zones or vias
    if len(pad_list) < 2:
        continue
    
    # Get absolute positions
    pts = []
    for ref, pad in pad_list:
        if ref in footprints and pad in footprints[ref]:
            pts.append(footprints[ref][pad])
    
    if len(pts) < 2:
        continue
    
    # Sort by x and chain
    pts.sort(key=lambda p: p[0])
    w = 0.25 if ("FB" in nn or "C10" in nn) else 0.4
    
    for i in range(len(pts) - 1):
        entries.append(
            f'\t(segment (start {pts[i][0]} {pts[i][1]}) '
            f'(end {pts[i+1][0]} {pts[i+1][1]}) '
            f'(width {w}) (layer "F.Cu") (net {nc(nn)}) (tstamp "{new_uuid()}"))')
        track_count += 1

print(f"Signal tracks: {track_count}")

# --- GND VIAS ---
gnd_count = 0
for ref, pad in netlist["GNDREF"]:
    if ref in footprints and pad in footprints[ref]:
        x, y = footprints[ref][pad]
        entries.append(
            f'\t(via (at {x} {y}) (size 0.6) (drill 0.3) '
            f'(layers "F.Cu" "B.Cu") (net {nc("GNDREF")}) (tstamp "{new_uuid()}"))')
        gnd_count += 1

print(f"GND vias: {gnd_count}")

# ═══ Step 4: Write output ═══
last_paren = content.rfind(')')
final = content[:last_paren].rstrip() + '\n' + '\n'.join(entries) + '\n)\n'

# Remove lock files
for ext in ['.lck', '.kicad_prl']:
    lp = out_path + ext
    if os.path.exists(lp):
        os.remove(lp)

with open(out_path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(final)
    f.flush()

sz = os.path.getsize(out_path)
print(f"\nSaved: {out_path}")
print(f"  Size: {sz} bytes")

# Verify readability
with open(out_path, 'r', encoding='utf-8') as f:
    head = f.read(100)
print(f"  Head OK: {head.startswith('(kicad_pcb')}")
