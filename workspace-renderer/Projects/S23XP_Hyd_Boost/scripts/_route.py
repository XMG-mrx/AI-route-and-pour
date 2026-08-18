"""
S23XP_Hyd_Boost routing script using pcbnew API.
Creates zones for power nets, routes signal traces, adds GND vias.
"""
import pcbnew
import sys, os

pcb_path = sys.argv[1]
out_path = sys.argv[2]

board = pcbnew.LoadBoard(pcb_path)
dsettings = board.GetDesignSettings()

# Board bounds
bbox = board.GetBoardEdgesBoundingBox()
BX1 = bbox.GetX() / 1e6
BY1 = bbox.GetY() / 1e6
BX2 = (bbox.GetX() + bbox.GetWidth()) / 1e6
BY2 = (bbox.GetY() + bbox.GetHeight()) / 1e6

M = 0.5  # margin from board edge for zones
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
    return (p.x / 1e6, p.y / 1e6)

def add_track(net_name, layer, width, *pts):
    nc = ncode(net_name)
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

def add_zone(net_name, layer, outline_pts, priority=0, clearance=0.3, min_width=0.25):
    nc = ncode(net_name)
    zone = pcbnew.ZONE(board)
    zone.SetNetCode(nc)
    zone.SetLayer(layer)
    zone.SetZoneClearanceValue(pcbnew.PCBVALUE(int(clearance * 1e6)))
    zone.SetMinThickness(int(min_width * 1e6))
    zone.SetLocalClearanceRules(pcbnew.ZONE_CLEARANCE_RULES())
    zone.SetPriority(priority)
    
    # Hatch settings
    zone.SetFillMode(pcbnew.ZONE_FILL_MODE.POLYGONS)
    zone.SetHatchStyle(pcbnew.ZONE_HATCH_STYLE(1, int(0.5 * 1e6)))
    
    outline = zone.Outline()
    outline.NewOutline()
    for i, (x, y) in enumerate(outline_pts):
        if i == 0:
            outline.Append(int(x * 1e6), int(y * 1e6))
        else:
            outline.Append(int(x * 1e6), int(y * 1e6))
    
    board.Add(zone)
    return zone

def add_zone_rect(net_name, layer, x1, y1, x2, y2, **kwargs):
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    return add_zone(net_name, layer, pts, **kwargs)

# ══════════════════════════════════════════════
# PHASE 1: COPPER POUR ZONES
# ══════════════════════════════════════════════
print("Phase 1: Creating zones...")

# Zone clearance from board edge
zone_clearance = 0.5

# Zone boundaries (inset from board edge)
zx1 = BX1 + zone_clearance  # 75.5
zx2 = BX2 - zone_clearance  # 89.5
zy1 = BY1 + zone_clearance  # 48.5
zy2 = BY2 - zone_clearance  # 62.5

# Split line at x=82.5mm (between inductors at x≈81 and diodes at x≈83)
split_x = 82.5

# 1. VDDIN zone - RIGHT side of board (input caps, R2/R3, U2 pin 7)
add_zone_rect("VDDIN", F_CU, split_x, zy1, zx2, zy2,
              priority=1, clearance=0.25, min_width=0.25)
print(f"  VDDIN zone: ({split_x}, {zy1}) to ({zx2}, {zy2})")

# 2. VDD_BOOST zone - LEFT side of board (output caps, R7/R8)
add_zone_rect("VDD_BOOST", F_CU, zx1, zy1, split_x, zy2,
              priority=1, clearance=0.25, min_width=0.25)
print(f"  VDD_BOOST zone: ({zx1}, {zy1}) to ({split_x}, {zy2})")

# 3. Net-(D2-A) zone - CENTER strip (inductors + diodes)
#    This is the high-di/dt rectifier node
add_zone_rect("Net-(D2-A)", F_CU, 78.5, zy1, 84.0, zy2,
              priority=2, clearance=0.25, min_width=0.3)
print(f"  Net-(D2-A) zone: (78.5, {zy1}) to (84.0, {zy2})")

# ══════════════════════════════════════════════
# PHASE 2: SIGNAL TRACKS
# ══════════════════════════════════════════════
print("\nPhase 2: Routing signals...")

# --- LX switching node (U2 pins 4,5 → L2, L3 → D1, D2 anode) ---
# Wide traces (0.5mm), short paths, all on F.Cu
print("  LX node...")

# Get positions
u2_4 = ppos("U2", "4")
u2_5 = ppos("U2", "5")
l2_1 = ppos("L2", "1")
l2_2 = ppos("L2", "2")
l3_1 = ppos("L3", "1")
l3_2 = ppos("L3", "2")
d1_2 = ppos("D1", "2")  # anode
d2_2 = ppos("D2", "2")  # anode

# LX from U2 pin 4 → L2 pad 1
if u2_4 and l2_1:
    add_track("Net-(L1-Pad1)", F_CU, 0.5, u2_4, l2_1)
    print(f"    U2.4 {u2_4} → L2.1 {l2_1}")

# LX from U2 pin 5 → L3 pad 1
if u2_5 and l3_1:
    add_track("Net-(L1-Pad1)", F_CU, 0.5, u2_5, l3_1)
    print(f"    U2.5 {u2_5} → L3.1 {l3_1}")

# L2 pad 2 → D1 anode
if l2_2 and d1_2:
    add_track("Net-(D2-A)", F_CU, 0.5, l2_2, d1_2)
    print(f"    L2.2 {l2_2} → D1.2 {d1_2}")

# L3 pad 2 → D2 anode
if l3_2 and d2_2:
    add_track("Net-(D2-A)", F_CU, 0.5, l3_2, d2_2)
    print(f"    L3.2 {l3_2} → D2.2 {d2_2}")

# --- D2 cathode → output caps (VDD_BOOST zone handles this) ---
# D2 cathode (pad 1) is at ~81.75, 49.75 - inside VDD_BOOST zone
# Add a short connecting track to ensure connectivity
d2_1 = ppos("D2", "1")
if d2_1:
    add_track("VDD_BOOST", F_CU, 0.8, d2_1, (d2_1[0], 49.0))
    print(f"    D2.1 {d2_1} → VDD_BOOST zone")

# D1 cathode (pad 1) - also needs VDD_BOOST connection
d1_1 = ppos("D1", "1")
if d1_1:
    add_track("VDD_BOOST", F_CU, 0.5, d1_1, (d1_1[0], 49.0))
    print(f"    D1.1 {d1_1} → VDD_BOOST zone")

# --- Feedback chain (R4 → R5 → U2-FB) ---
print("  Feedback chain...")
r4_2 = ppos("R4", "2")
r5_1 = ppos("R5", "1")
r5_2 = ppos("R5", "2")
r6_1 = ppos("R6", "1")
u2_2 = ppos("U2", "2")

# R4.2 → R5.1
if r4_2 and r5_1:
    add_track("Net-(C10-Pad1)", F_CU, 0.25, r4_2, r5_1)
    print(f"    R4.2 → R5.1")

# R5.2 → R6.1
if r5_2 and r6_1:
    add_track("Net-(U2-FB)", F_CU, 0.25, r5_2, r6_1)
    print(f"    R5.2 → R6.1")

# R6.1 → U2.2 (FB pin)
if r6_1 and u2_2:
    # Route: go left from R6.1, then up to U2.2
    mid_x = min(r6_1[0], u2_2[0]) - 0.5
    add_track("Net-(U2-FB)", F_CU, 0.25,
              r6_1, (mid_x, r6_1[1]), (mid_x, u2_2[1]), u2_2)
    print(f"    R6.1 → U2.2 (FB)")

# --- C10 (compensation cap) ---
print("  Compensation...")
c10_1 = ppos("C10", "1")
c10_2 = ppos("C10", "2")
r4_1 = ppos("R4", "1")

if c10_1 and r4_1:
    add_track("Net-(C10-Pad1)", F_CU, 0.25, c10_1, r4_1)
    print(f"    C10.1 → R4.1")

if c10_2 and r5_1:
    add_track("Net-(C10-Pad1)", F_CU, 0.25, c10_2, (c10_2[0], r5_1[1]), r5_1)
    print(f"    C10.2 → R5.1 junction")

# --- R6 GND connection ---
print("  R6 GND...")
r6_2 = ppos("R6", "2")
if r6_2:
    # Route to nearest GND via point
    add_track("GNDREF", F_CU, 0.25, r6_2, (r6_2[0], r6_2[1] + 1.0))
    add_via("GNDREF", r6_2[0], r6_2[1] + 1.0)
    print(f"    R6.2 → GND via")

# --- EN → R2 connection ---
print("  EN path...")
u2_9 = ppos("U2", "9")
r2_2 = ppos("R2", "2")
if u2_9 and r2_2:
    add_track("Net-(R2-Pad2)", F_CU, 0.25, u2_9, r2_2)
    print(f"    U2.9 → R2.2")

# ══════════════════════════════════════════════
# PHASE 3: GROUND VIAS
# ══════════════════════════════════════════════
print("\nPhase 3: Adding GND vias...")

# GND pads that need connection to inner GND plane
gnd_pads = [
    ("C1", "2"), ("C2", "2"), ("C3", "2"), ("C4", "2"),
    ("C5", "2"), ("C6", "2"), ("C7", "2"), ("C8", "2"),
    ("C9", "2"),
    ("R3", "2"), ("R7", "2"), ("R8", "2"),
    ("U2", "11"),  # EPAD
]

for ref, pad_num in gnd_pads:
    pos = ppos(ref, pad_num)
    if pos:
        add_via("GNDREF", pos[0], pos[1])
        print(f"  GND via at {ref}.{pad_num}: ({pos[0]:.3f}, {pos[1]:.3f})")

# ══════════════════════════════════════════════
# PHASE 4: FILL ZONES AND SAVE
# ══════════════════════════════════════════════
print("\nPhase 4: Filling zones...")

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print(f"  Filled {board.GetAreaCount()} zones")

print(f"\nSaving to: {out_path}")
board.Save(out_path)
print("Done!")

# Print summary
print(f"\nSummary:")
print(f"  Zones: {board.GetAreaCount()}")
print(f"  Tracks: {board.GetTracks().GetCount()}")
print(f"  Vias: {len([t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)])}")
