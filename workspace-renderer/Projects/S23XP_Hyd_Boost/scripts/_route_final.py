"""
S23XP_Hyd_Boost routing - Final version.
Uses pcbnew for geometry calculation, writes s-expression directly to file.
"""
import pcbnew, os, re, uuid

pcb_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
out_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"

board = pcbnew.LoadBoard(pcb_path)

# Board bounds
bbox = board.GetBoardEdgesBoundingBox()
BX1, BY1 = bbox.GetX()/1e6, bbox.GetY()/1e6
BX2, BY2 = (bbox.GetX()+bbox.GetWidth())/1e6, (bbox.GetY()+bbox.GetHeight())/1e6

# ── Helpers ──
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

def new_uuid():
    return str(uuid.uuid4())

# ══════════════════════════════════════
# Calculate all routing elements
# ══════════════════════════════════════

tracks = []   # (net_name, net_code, layer, width, x1, y1, x2, y2)
vias = []     # (net_name, net_code, x, y, diameter, drill)
zones = []    # (net_name, net_code, layer, x1, y1, x2, y2, priority, clearance, min_thickness)

zm = 0.5  # zone margin
zx1, zx2 = BX1 + zm, BX2 - zm
zy1, zy2 = BY1 + zm, BY2 - zm

# ── ZONES ──
# Find split between VDD_BOOST and VDDIN
vb = get_net_pads("VDD_BOOST")
vi = get_net_pads("VDDIN")
split_x = (max(p['x'] for p in vb) + min(p['x'] for p in vi)) / 2 if vb and vi else (BX1+BX2)/2

zones.append(("VDD_BOOST", ncode("VDD_BOOST"), "F.Cu", zx1, zy1, split_x, zy2, 1, 0.25, 0.25))
zones.append(("VDDIN", ncode("VDDIN"), "F.Cu", split_x, zy1, zx2, zy2, 1, 0.25, 0.25))

d2a = get_net_pads("Net-(D2-A)")
if d2a:
    dx1 = min(p['x'] for p in d2a) - 1.0
    dx2 = max(p['x'] for p in d2a) + 1.0
    dy1 = min(p['y'] for p in d2a) - 1.0
    dy2 = max(p['y'] for p in d2a) + 1.0
    zones.append(("Net-(D2-A)", ncode("Net-(D2-A)"), "F.Cu", dx1, dy1, dx2, dy2, 2, 0.25, 0.3))

print(f"Zones: {len(zones)}")
for z in zones:
    print(f"  {z[0]}: ({z[3]:.1f},{z[4]:.1f})-({z[5]:.1f},{z[6]:.1f}) pri={z[7]}")

# ── SIGNAL TRACKS ──
skip_nets = {"", "VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF"}
processed = set()

for fp in board.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        try:
            nn = n.GetNetname()
            if nn and nn not in skip_nets and nn not in processed:
                processed.add(nn)
                pads = get_net_pads(nn)
                if len(pads) >= 2:
                    pads.sort(key=lambda p: p['x'])
                    nc = ncode(nn)
                    w = 0.25 if ("FB" in nn or "C10" in nn) else 0.4
                    # Determine layer - use F.Cu for all signals
                    layer = "F.Cu"
                    for i in range(len(pads)-1):
                        tracks.append((nn, nc, layer, w,
                                     pads[i]['x'], pads[i]['y'],
                                     pads[i+1]['x'], pads[i+1]['y']))
        except: pass

# LX net gets wider tracks
lx_pads = get_net_pads("Net-(L1-Pad1)")
if lx_pads:
    lx_pads.sort(key=lambda p: p['x'])
    nc = ncode("Net-(L1-Pad1)")
    for i in range(len(lx_pads)-1):
        tracks.append(("Net-(L1-Pad1)", nc, "F.Cu", 0.5,
                      lx_pads[i]['x'], lx_pads[i]['y'],
                      lx_pads[i+1]['x'], lx_pads[i+1]['y']))

print(f"\nTracks: {len(tracks)}")
for t in tracks:
    print(f"  {t[0]}: ({t[4]:.2f},{t[5]:.2f})→({t[6]:.2f},{t[7]:.2f}) w={t[3]}mm")

# ── GND VIAS ──
gnd_pads = get_net_pads("GNDREF")
nc_gnd = ncode("GNDREF")
for p in gnd_pads:
    vias.append(("GNDREF", nc_gnd, p['x'], p['y'], 0.6, 0.3))

print(f"\nVias: {len(vias)}")

# ══════════════════════════════════════
# Generate s-expression and write file
# ══════════════════════════════════════

with open(pcb_path, encoding='utf-8') as f:
    content = f.read()

# Find the last closing paren (end of kicad_pcb)
# Remove it, append our elements, then add it back
# Find position of last ')'
last_paren = content.rfind(')')
before = content[:last_paren].rstrip()
after = ')'

output_lines = [before]

# Add zones
for z_name, z_nc, z_layer, zx1v, zy1v, zx2v, zy2v, z_pri, z_clr, z_mt in zones:
    zu = new_uuid()
    output_lines.append(f"""
	(zone (net {z_nc} "{z_name}") (layer "{z_layer}") (tstamp "{zu}")
		(hatch edge 0.508)
		(priority {z_pri})
		(connect_pads (clearance {z_clr}))
		(min_thickness {z_mt})
		(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))
		(polygon
			(pts
				(xy {zx1v} {zy1v}) (xy {zx2v} {zy1v}) (xy {zx2v} {zy2v}) (xy {zx1v} {zy2v})
			)
		)
	)""")

# Add tracks
for t_name, t_nc, t_layer, t_w, tx1, ty1, tx2, ty2 in tracks:
    tu = new_uuid()
    output_lines.append(f"""
	(segment (start {tx1} {ty1}) (end {tx2} {ty2}) (width {t_w}) (layer "{t_layer}") (net {t_nc}) (tstamp "{tu}"))""")

# Add vias
for v_name, v_nc, vx, vy, v_dia, v_drill in vias:
    vu = new_uuid()
    output_lines.append(f"""
	(via (at {vx} {vy}) (size {v_dia}) (drill {v_drill}) (layers "F.Cu" "B.Cu") (net {v_nc}) (tstamp "{vu}"))""")

output_lines.append(after)
output_content = '\n'.join(output_lines)

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(output_content)

print(f"\nSaved: {out_path}")
print(f"File size: {os.path.getsize(out_path)} bytes")
