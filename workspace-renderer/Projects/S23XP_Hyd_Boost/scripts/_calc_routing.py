"""Calculate routing entries and save as JSON for PowerShell injection."""
import re, os, uuid, math, json

proj = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost"
pcb_path = os.path.join(proj, "S23XP_Hyd_Boost.kicad_pcb")

with open(pcb_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Parse footprints and pad positions
footprints = {}
blocks = content.split('(footprint ')
for block in blocks[1:]:
    ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
    at_m = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', block)
    if not ref_m or not at_m: continue
    ref = ref_m.group(1)
    fx, fy = float(at_m.group(1)), float(at_m.group(2))
    rot = float(at_m.group(3)) if at_m.group(3) else 0
    pads = {}
    for pm in re.finditer(r'\(pad "([^"]+)" (\w+) (\w+)', block):
        pn = pm.group(1)
        s = pm.end(); d = 1; i = s
        while i < len(block) and d > 0:
            if block[i] == '(': d += 1
            elif block[i] == ')': d -= 1
            i += 1
        pt = block[pm.start():i]
        pa = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)', pt)
        if pa:
            px, py = float(pa.group(1)), float(pa.group(2))
            r2 = math.radians(rot)
            ax = fx + px * math.cos(r2) - py * math.sin(r2)
            ay = fy + px * math.sin(r2) + py * math.cos(r2)
            pads[pn] = [round(ax, 4), round(ay, 4)]
    footprints[ref] = pads

# Net codes
net_codes = {}
for m in re.finditer(r'\(net (\d+) "([^"]+)"', content):
    net_codes[m.group(2)] = int(m.group(1))

# Netlist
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

def pos(ref, pad):
    return footprints.get(ref, {}).get(pad)

entries = []

# Zones
BX1, BY1, BX2, BY2 = 75.0, 48.0, 90.0, 63.0
zm = 0.5; zx1 = BX1+zm; zx2 = BX2-zm; zy1 = BY1+zm; zy2 = BY2-zm

vb_xs = [pos(r,p)[0] for r,p in netlist["VDD_BOOST"] if pos(r,p)]
vi_xs = [pos(r,p)[0] for r,p in netlist["VDDIN"] if pos(r,p)]
sx = (max(vb_xs) + min(vi_xs)) / 2

for nn, x1, x2 in [("VDD_BOOST", zx1, sx), ("VDDIN", sx, zx2)]:
    entries.append(("zone", nn, net_codes.get(nn,0), "F.Cu", x1, zy1, x2, zy2, 1, 0.25, 0.25))

d2a = [pos(r,p) for r,p in netlist["Net-(D2-A)"] if pos(r,p)]
entries.append(("zone", "Net-(D2-A)", net_codes.get("Net-(D2-A)",0), "F.Cu",
    min(p[0] for p in d2a)-1.0, min(p[1] for p in d2a)-1.0,
    max(p[0] for p in d2a)+1.0, max(p[1] for p in d2a)+1.0, 2, 0.25, 0.3))

# Tracks
for nn, pl in netlist.items():
    if nn in ("VDDIN","VDD_BOOST","Net-(D2-A)","GNDREF"): continue
    if len(pl) < 2: continue
    pts = sorted([pos(r,p) for r,p in pl if pos(r,p)], key=lambda p: p[0])
    if len(pts) < 2: continue
    w = 0.25 if ("FB" in nn or "C10" in nn) else 0.4
    for i in range(len(pts)-1):
        entries.append(("track", nn, net_codes.get(nn,0), "F.Cu", w, pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1]))

# Vias
for r,p in netlist["GNDREF"]:
    xy = pos(r,p)
    if xy:
        entries.append(("via", "GNDREF", net_codes.get("GNDREF",0), xy[0], xy[1], 0.6, 0.3))

# Save as JSON
out = os.path.join(proj, "scripts", "routing_entries.json")
with open(out, 'w', encoding='utf-8') as f:
    json.dump(entries, f, indent=2)
print(f"Written {len(entries)} entries to {out}")
