"""
S23XP_Hyd_Boost routing - Iteration 04
Based on _route_final.py (Aug 7), adapted for history/04
Uses pcbnew for geometry + net extraction, writes s-expression directly.
NO zones (trace-only), proper net names (string format for KiCad v10).
"""
import pcbnew, os, re, uuid

pcb_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\04\S23XP_Hyd_Boost.kicad_pcb"
out_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\04\S23XP_Hyd_Boost.kicad_pcb"

board = pcbnew.LoadBoard(pcb_path)

# Board bounds
bbox = board.GetBoardEdgesBoundingBox()
BX1, BY1 = bbox.GetX()/1e6, bbox.GetY()/1e6
BX2, BY2 = (bbox.GetX()+bbox.GetWidth())/1e6, (bbox.GetY()+bbox.GetHeight())/1e6

print(f"Board: ({BX1},{BY1}) to ({BX2},{BY2})")

# ── Helpers ──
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

# ── Read raw PCB text for net code mapping ──
with open(pcb_path, encoding='utf-8') as f:
    content = f.read()

# Build net name → code map from the PCB file
net_codes = {}
for m in re.finditer(r'\(net (\d+) "([^"]+)"', content):
    net_codes[m.group(2)] = int(m.group(1))

print(f"\nNets found in PCB: {len(net_codes)}")
for name, code in sorted(net_codes.items(), key=lambda x: x[1]):
    print(f"  [{code}] {name}")

# ── SIGNAL TRACKS (no zones) ──
# Route signal nets (not power/GND) by chaining pads sorted by x
tracks = []  # (net_name, net_code, width, x1, y1, x2, y2)

# Nets to handle with explicit tracks
signal_nets = [
    "Net-(U2-EN)",
    "Net-(U2-FB)",
    "Net-(R4-Pad2)",
    "Net-(C10-Pad1)",
    "Net-(D2-A)",  # LX - use wider trace
]

for nn in signal_nets:
    pads = get_net_pads(nn)
    if len(pads) < 2:
        print(f"  {nn}: only {len(pads)} pads, skipping")
        continue
    
    pads.sort(key=lambda p: p['x'])
    nc = net_codes.get(nn, 0)
    
    # LX (Net-(D2-A)) gets wider trace
    w = 0.3 if nn == "Net-(D2-A)" else 0.2
    
    for i in range(len(pads)-1):
        tracks.append((nn, nc, w,
                      pads[i]['x'], pads[i]['y'],
                      pads[i+1]['x'], pads[i+1]['y']))
    
    print(f"  {nn}: {len(pads)} pads, {len(pads)-1} segments (w={w})")
    for p in pads:
        print(f"    {p['ref']}.{p['pad']}: ({p['x']:.2f}, {p['y']:.2f})")

print(f"\nTotal signal tracks: {len(tracks)}")

# ══════════════════════════════════════
# Generate s-expression and write file
# ══════════════════════════════════════

# Find the last original segment and insert after it
# The file ends with:
# \t(segment ...(Net-(U2-FB))...)
# \t(embedded_fonts no)\n)

# Find the very last ')' in the file (end of kicad_pcb)
# Insert segments right before it, after all existing content
last_paren = content.rstrip().rfind(')')
if last_paren == -1:
    print("ERROR: No closing paren found")
    exit(1)

before = content[:last_paren].rstrip()
after = '\n)\n'

output_lines = [before]

# Add tracks with STRING net names (KiCad v10 format)
for t_name, t_nc, t_w, tx1, ty1, tx2, ty2 in tracks:
    tu = new_uuid()
    # Use STRING net name for KiCad v10 compatibility
    output_lines.append(f"""
	(segment
		(start {tx1:.4f} {ty1:.4f})
		(end {tx2:.4f} {ty2:.4f})
		(width {t_w})
		(layer "F.Cu")
		(net "{t_name}")
		(uuid "{tu}")
	)""")

output_lines.append(after)
output_content = '\n'.join(output_lines)

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(output_content)

print(f"\nSaved: {out_path}")
print(f"File size: {os.path.getsize(out_path)} bytes")
print(f"Tracks written: {len(tracks)}")
