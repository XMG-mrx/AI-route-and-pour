"""
Simple routing: zones (unfilled outlines) + tracks + vias.
Zone fill happens when opened in KiCad.
"""
import pcbnew, os, uuid

original_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
out_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"

# Load ORIGINAL board (clean, no tracks/zones)
board = pcbnew.LoadBoard(original_path)

bbox = board.GetBoardEdgesBoundingBox()
BX1 = bbox.GetX()/1e6; BY1 = bbox.GetY()/1e6
BX2 = (bbox.GetX()+bbox.GetWidth())/1e6
BY2 = (bbox.GetY()+bbox.GetHeight())/1e6

def ncode(name):
    ni = board.FindNet(name)
    return ni.GetNetCode() if ni else 0

def get_net_pads(net_name):
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = pad.GetNet()
            try:
                if n.GetNetname() == net_name:
                    p = pad.GetPosition()
                    pads.append({'ref': fp.GetReference(), 'pad': pad.GetNumber(),
                                'x': round(p.x/1e6, 4), 'y': round(p.y/1e6, 4)})
            except: pass
    return pads

def nu(): return str(uuid.uuid4())

# Read original PCB content
with open(original_path, 'r', encoding='utf-8') as f:
    orig = f.read()

# Insert before the last ')'
last_paren = orig.rfind(')')
before = orig[:last_paren].rstrip()

new_entries = []

# ═══ ZONES ═══
zm = 0.5
zx1, zx2 = BX1 + zm, BX2 - zm
zy1, zy2 = BY1 + zm, BY2 - zm

# Find split between VDD_BOOST and VDDIN
vb = get_net_pads("VDD_BOOST")
vi = get_net_pads("VDDIN")
split_x = (max(p['x'] for p in vb) + min(p['x'] for p in vi)) / 2

# VDD_BOOST zone (left)
nc_vb = ncode("VDD_BOOST")
new_entries.append(f"""
	(zone (net {nc_vb} "VDD_BOOST") (layer "F.Cu") (tstamp "{nu()}")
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
nc_vi = ncode("VDDIN")
new_entries.append(f"""
	(zone (net {nc_vi} "VDDIN") (layer "F.Cu") (tstamp "{nu()}")
		(hatch edge 0.508)
		(priority 1)
		(connect_pads (clearance 0.25))
		(min_thickness 0.25)
		(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))
		(polygon
			(pts (xy {split_x} {zy1}) (xy {zx2} {zy1}) (xy {zx2} {zy2}) (xy {split_x} {zy2}))
		)
	)""")

# Net-(D2-A) zone (center, high priority)
d2a = get_net_pads("Net-(D2-A)")
nc_d2a = ncode("Net-(D2-A)")
dx1 = min(p['x'] for p in d2a) - 1.0
dx2 = max(p['x'] for p in d2a) + 1.0
dy1 = min(p['y'] for p in d2a) - 1.0
dy2 = max(p['y'] for p in d2a) + 1.0
new_entries.append(f"""
	(zone (net {nc_d2a} "Net-(D2-A)") (layer "F.Cu") (tstamp "{nu()}")
		(hatch edge 0.508)
		(priority 2)
		(connect_pads (clearance 0.25))
		(min_thickness 0.3)
		(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))
		(polygon
			(pts (xy {dx1} {dy1}) (xy {dx2} {dy1}) (xy {dx2} {dy2}) (xy {dx1} {dy2}))
		)
	)""")

print(f"Zones: 3 (VDD_BOOST left, VDDIN right, Net-(D2-A) center)")
print(f"  Split at x={split_x:.2f}")

# ═══ TRACKS ═══
skip = {"", "VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF"}
processed = set()
track_count = 0

for fp in board.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        try:
            nn = n.GetNetname()
            if nn and nn not in skip and nn not in processed:
                processed.add(nn)
                pads = get_net_pads(nn)
                if len(pads) >= 2:
                    pads.sort(key=lambda p: p['x'])
                    nc = ncode(nn)
                    w = 0.25 if ("FB" in nn or "C10" in nn) else 0.4
                    for i in range(len(pads)-1):
                        new_entries.append(
                            f'\t(segment (start {pads[i]["x"]} {pads[i]["y"]}) '
                            f'(end {pads[i+1]["x"]} {pads[i+1]["y"]}) '
                            f'(width {w}) (layer "F.Cu") (net {nc}) (tstamp "{nu()}"))')
                        track_count += 1
        except: pass

print(f"Signal tracks: {track_count}")

# ═══ GND VIAS ═══
gnd_pads = get_net_pads("GNDREF")
nc_gnd = ncode("GNDREF")
for p in gnd_pads:
    new_entries.append(
        f'\t(via (at {p["x"]} {p["y"]}) (size 0.6) (drill 0.3) '
        f'(layers "F.Cu" "B.Cu") (net {nc_gnd}) (tstamp "{nu()}"))')

print(f"GND vias: {len(gnd_pads)}")

# ═══ WRITE FILE ═══
final_content = before + '\n' + '\n'.join(new_entries) + '\n)\n'

# Clean up any lock files
for ext in ['.lck', '.kicad_prl']:
    lp = out_path + ext
    if os.path.exists(lp):
        os.remove(lp)

with open(out_path, 'w', encoding='utf-8', newline='\n') as f:
    f.write(final_content)
    f.flush()
    os.fsync(f.fileno())

# Verify
exists = os.path.exists(out_path)
size = os.path.getsize(out_path) if exists else 0
print(f"\nOutput: {out_path}")
print(f"  exists={exists}, size={size} bytes")

if exists:
    with open(out_path, 'r', encoding='utf-8') as f:
        head = f.read(100)
    print(f"  head: {head[:80]}")
