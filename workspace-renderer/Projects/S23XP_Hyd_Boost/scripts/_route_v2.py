"""
S23XP_Hyd_Boost routing script v2 - Fixed arg handling.
"""
import pcbnew
import sys, os

pcb_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
out_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output\S23XP_Hyd_Boost_routed.kicad_pcb"

# Ensure output directory exists
os.makedirs(os.path.dirname(out_path), exist_ok=True)

print(f"Loading: {pcb_path}")
board = pcbnew.LoadBoard(pcb_path)

# Board bounds
bbox = board.GetBoardEdgesBoundingBox()
BX1 = bbox.GetX() / 1e6
BY1 = bbox.GetY() / 1e6
BX2 = (bbox.GetX() + bbox.GetWidth()) / 1e6
BY2 = (bbox.GetY() + bbox.GetHeight()) / 1e6
print(f"Board: ({BX1:.2f}, {BY1:.2f}) to ({BX2:.2f}, {BY2:.2f})")

F_CU = pcbnew.F_Cu
B_CU = pcbnew.B_Cu

# ── Helpers ──
def ncode(net_name):
    ni = board.FindNet(net_name)
    return ni.GetNetCode() if ni else 0

def ppos(ref, pad_num):
    fp = board.FindFootprintByReference(ref)
    if not fp:
        return None
    pad = fp.FindPadByNumber(str(pad_num))
    if not pad:
        return None
    p = pad.GetPosition()
    return (round(p.x / 1e6, 3), round(p.y / 1e6, 3))

def add_track(net_name, layer, width, *pts):
    nc = ncode(net_name)
    if nc == 0:
        print(f"    WARNING: net '{net_name}' not found")
        return
    for i in range(len(pts) - 1):
        s = pcbnew.PCB_TRACK(board)
        s.SetNetCode(nc)
        s.SetLayer(layer)
        s.SetWidth(int(width * 1e6))
        s.SetStart(pcbnew.VECTOR2I(int(pts[i][0] * 1e6), int(pts[i][1] * 1e6)))
        s.SetEnd(pcbnew.VECTOR2I(int(pts[i+1][0] * 1e6), int(pts[i+1][1] * 1e6)))
        board.Add(s)

def add_via(net_name, x, y, diameter=0.6, drill=0.3):
    nc = ncode(net_name)
    v = pcbnew.PCB_VIA(board)
    v.SetNetCode(nc)
    v.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)))
    v.SetWidth(int(diameter * 1e6))
    v.SetDrill(int(drill * 1e6))
    board.Add(v)

def add_zone_rect(net_name, layer, x1, y1, x2, y2, priority=0, clearance=0.25, min_width=0.25):
    nc = ncode(net_name)
    if nc == 0:
        print(f"    WARNING: net '{net_name}' not found for zone")
        return None
    
    zone = pcbnew.ZONE(board)
    zone.SetNetCode(nc)
    zone.SetLayer(layer)
    zone.SetZoneClearanceValue(pcbnew.PCBVALUE(int(clearance * 1e6)))
    zone.SetMinThickness(int(min_width * 1e6))
    zone.SetPriority(priority)
    zone.SetFillMode(pcbnew.ZONE_FILL_MODE.POLYGONS)
    
    # Hatch settings
    hatch = zone.GetHatchStyle()
    hatch.SetMode(pcbnew.ZONE_HATCH_MODE.DIAGONAL_EDGE)
    hatch.SetPitch(int(0.5 * 1e6))
    hatch.SetThickness(int(0.15 * 1e6))
    
    # Rectangle outline
    outline = zone.Outline()
    outline.NewOutline()
    outline.Append(int(x1 * 1e6), int(y1 * 1e6))
    outline.Append(int(x2 * 1e6), int(y1 * 1e6))
    outline.Append(int(x2 * 1e6), int(y2 * 1e6))
    outline.Append(int(x1 * 1e6), int(y2 * 1e6))
    
    board.Add(zone)
    return zone

# ══════════════════════════════════════
# First, dump all pad positions for reference
# ══════════════════════════════════════
print("\nPad positions for key nets:")
key_nets = ["VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF", "Net-(U2-FB)", 
            "Net-(C10-Pad1)", "Net-(L1-Pad1)", "Net-(R2-Pad2)"]
for net_name in key_nets:
    pads_in_net = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = pad.GetNet()
            try:
                if n.GetNetname() == net_name:
                    pos = pad.GetPosition()
                    pads_in_net.append(f"    {fp.GetReference()}.{pad.GetNumber()} ({pos.x/1e6:.3f}, {pos.y/1e6:.3f})")
            except:
                pass
    if pads_in_net:
        print(f"  {net_name}:")
        for p in pads_in_net:
            print(p)

# ══════════════════════════════════════
# PHASE 1: COPPER POUR ZONES
# ══════════════════════════════════════
print("\nPhase 1: Creating zones...")

zm = 0.5  # zone margin from board edge
zx1 = BX1 + zm
zx2 = BX2 - zm
zy1 = BY1 + zm
zy2 = BY2 - zm

# Determine split between VDDIN (right) and VDD_BOOST (left)
# Based on pad positions: inductors and diodes are in the center
# Net-(D2-A) is the rectifier node in the middle

# Find the x-coordinate boundary between the two power domains
# Look at where VDD_BOOST pads end and VDDIN pads begin
vddboost_xs = []
vddin_xs = []
for fp in board.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        try:
            nn = n.GetNetname()
            px = pad.GetPosition().x / 1e6
            if nn == "VDD_BOOST":
                vddboost_xs.append(px)
            elif nn == "VDDIN":
                vddin_xs.append(px)
        except:
            pass

if vddboost_xs and vddin_xs:
    vddboost_max_x = max(vddboost_xs)
    vddin_min_x = min(vddin_xs)
    split_x = (vddboost_max_x + vddin_min_x) / 2
    print(f"  VDD_BOOST pads: x={min(vddboost_xs):.2f} to {max(vddboost_xs):.2f}")
    print(f"  VDDIN pads: x={min(vddin_xs):.2f} to {max(vddin_xs):.2f}")
    print(f"  Split at x={split_x:.2f}")
else:
    split_x = (BX1 + BX2) / 2

# Find D2-A pad range for zone sizing
d2a_xs = []
d2a_ys = []
for fp in board.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        try:
            if n.GetNetname() == "Net-(D2-A)":
                d2a_xs.append(pad.GetPosition().x / 1e6)
                d2a_ys.append(pad.GetPosition().y / 1e6)
        except:
            pass

d2a_x_min = min(d2a_xs) - 1.0 if d2a_xs else split_x - 2
d2a_x_max = max(d2a_xs) + 1.0 if d2a_xs else split_x + 2
d2a_y_min = min(d2a_ys) - 0.5 if d2a_ys else zy1
d2a_y_max = max(d2a_ys) + 0.5 if d2a_ys else zy2

# 1. VDD_BOOST zone (left side)
add_zone_rect("VDD_BOOST", F_CU, zx1, zy1, split_x, zy2, priority=1)
print(f"  VDD_BOOST zone: ({zx1:.2f}, {zy1:.2f}) to ({split_x:.2f}, {zy2:.2f})")

# 2. VDDIN zone (right side)
add_zone_rect("VDDIN", F_CU, split_x, zy1, zx2, zy2, priority=1)
print(f"  VDDIN zone: ({split_x:.2f}, {zy1:.2f}) to ({zx2:.2f}, {zy2:.2f})")

# 3. Net-(D2-A) zone (center, higher priority)
add_zone_rect("Net-(D2-A)", F_CU, d2a_x_min, d2a_y_min, d2a_x_max, d2a_y_max, priority=2, min_width=0.3)
print(f"  Net-(D2-A) zone: ({d2a_x_min:.2f}, {d2a_y_min:.2f}) to ({d2a_x_max:.2f}, {d2a_y_max:.2f})")

# ══════════════════════════════════════
# PHASE 2: SIGNAL TRACKS
# ══════════════════════════════════════
print("\nPhase 2: Routing signals...")

# LX switching node: U2 pins 4,5 → L2, L3
lx_nets = ["Net-(L1-Pad1)"]
for net_name in lx_nets:
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = pad.GetNet()
            try:
                if n.GetNetname() == net_name:
                    pads.append((fp.GetReference(), pad.GetNumber(), 
                                pad.GetPosition().x/1e6, pad.GetPosition().y/1e6))
            except:
                pass
    if pads:
        print(f"  {net_name}: {len(pads)} pads")
        # Sort by x and chain them
        pads.sort(key=lambda p: p[2])
        for i in range(len(pads)-1):
            add_track(net_name, F_CU, 0.5,
                     (pads[i][2], pads[i][3]),
                     (pads[i+1][2], pads[i+1][3]))
            print(f"    {pads[i][0]}.{pads[i][1]} → {pads[i+1][0]}.{pads[i+1][1]}")

# Feedback chain
fb_nets = ["Net-(C10-Pad1)", "Net-(U2-FB)"]
for net_name in fb_nets:
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = pad.GetNet()
            try:
                if n.GetNetname() == net_name:
                    pads.append((fp.GetReference(), pad.GetNumber(),
                                pad.GetPosition().x/1e6, pad.GetPosition().y/1e6))
            except:
                pass
    if pads:
        print(f"  {net_name}: {len(pads)} pads")
        pads.sort(key=lambda p: p[2])
        for i in range(len(pads)-1):
            add_track(net_name, F_CU, 0.25,
                     (pads[i][2], pads[i][3]),
                     (pads[i+1][2], pads[i+1][3]))
            print(f"    {pads[i][0]}.{pads[i][1]} → {pads[i+1][0]}.{pads[i+1][1]}")

# EN path
en_net = "Net-(R2-Pad2)"
pads = []
for fp in board.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        try:
            if n.GetNetname() == en_net:
                pads.append((fp.GetReference(), pad.GetNumber(),
                            pad.GetPosition().x/1e6, pad.GetPosition().y/1e6))
        except:
            pass
if pads:
    print(f"  {en_net}: {len(pads)} pads")
    pads.sort(key=lambda p: p[2])
    for i in range(len(pads)-1):
        add_track(en_net, F_CU, 0.25,
                 (pads[i][2], pads[i][3]),
                 (pads[i+1][2], pads[i+1][3]))

# Route ALL remaining signal nets (non-power, non-GND) with tracks
skip_nets = {"", "VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF"}
print("\n  Remaining signal nets:")
all_nets = set()
for fp in board.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        try:
            nn = n.GetNetname()
            if nn and nn not in skip_nets:
                all_nets.add(nn)
        except:
            pass

for net_name in sorted(all_nets):
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = pad.GetNet()
            try:
                if n.GetNetname() == net_name:
                    pads.append((fp.GetReference(), pad.GetNumber(),
                                pad.GetPosition().x/1e6, pad.GetPosition().y/1e6))
            except:
                pass
    if len(pads) >= 2:
        pads.sort(key=lambda p: p[2])
        width = 0.3 if "FB" in net_name or "C10" in net_name else 0.4
        for i in range(len(pads)-1):
            add_track(net_name, F_CU, width,
                     (pads[i][2], pads[i][3]),
                     (pads[i+1][2], pads[i+1][3]))
        print(f"    {net_name}: {len(pads)} pads, width={width}mm")

# ══════════════════════════════════════
# PHASE 3: GND VIAS
# ══════════════════════════════════════
print("\nPhase 3: GND vias...")
gnd_count = 0
for fp in board.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        try:
            if n.GetNetname() == "GNDREF":
                pos = pad.GetPosition()
                add_via("GNDREF", pos.x/1e6, pos.y/1e6)
                gnd_count += 1
        except:
            pass
print(f"  Added {gnd_count} GND vias")

# ══════════════════════════════════════
# PHASE 4: FILL ZONES AND SAVE
# ══════════════════════════════════════
print("\nPhase 4: Filling zones...")
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print(f"  Filled {board.GetAreaCount()} zones")

print(f"\nSaving to: {out_path}")
board.Save(out_path)
print("Done!")

# Summary
print(f"\nSummary:")
print(f"  Zones: {board.GetAreaCount()}")
print(f"  Tracks: {board.GetTracks().GetCount()}")
track_count = board.GetTracks().GetCount()
print(f"  Total track objects: {track_count}")
