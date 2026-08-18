#!/usr/bin/env python3
"""
Final board modification - clean approach:
1. Start from original routed board
2. Remove ALL traces (clean slate)
3. Move R4/R5/R6 to correct position (after filter caps, before dummy loads)
4. Add zone outlines for Net-(D2-A), VDDIN, GNDREF
5. Add GND stitching vias + C10 pin2 via
6. Save unfilled board for KRT routing + zone fill
"""
import pcbnew

INPUT  = r"C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_routed.kicad_pcb"
OUTPUT = r"C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_v2.kicad_pcb"
MM = 1_000_000

def mm(v): return int(v * MM)

board = pcbnew.LoadBoard(INPUT)

def get_nc(name):
    n = board.FindNet(name)
    return n.GetNetCode() if n else 0

# ── 1. Remove ALL traces (not vias) ──
tracks = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
for t in tracks:
    board.RemoveNative(t)
print(f"Removed {len(tracks)} traces")

# ── 2. Remove ALL existing zones ──
zones = list(board.Zones())
for z in zones:
    board.RemoveNative(z)
print(f"Removed {len(zones)} zones")

# ── 3. Remove ALL existing vias ──
vias = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
for v in vias:
    board.RemoveNative(v)
print(f"Removed {len(vias)} vias")

# ── 4. Move FB network (R4, R5, R6) ──
# Place ABOVE filter caps (y=54), between C6(x=109) and C11(x=107)
# Verified: no courtyard overlap, pad-to-pad > 0.2mm
# R4 vertical: pad1(VDD_BOOST) at top, pad2(Net-R4-Pad2) at bottom
# R5 vertical: pad1(Net-R4-Pad2) at top, pad2(Net-U2-FB) at bottom
# R6 horizontal: pad1(Net-U2-FB) left, pad2(GNDREF) right
moves = {
    "R4": (110.0, 54.0, 90),
    "R5": (106.0, 54.0, 90),
    "R6": (103.0, 55.0, 180),  # Left of dummy loads, pad1=FB(right), pad2=GND(left)
}
for ref, (x, y, angle) in moves.items():
    fp = board.FindFootprintByReference(ref)
    if fp:
        old = fp.GetPosition()
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientation(pcbnew.EDA_ANGLE(angle))
        print(f"Moved {ref}: ({old.x/MM:.1f},{old.y/MM:.1f}) → ({x},{y}) rot={angle}")

# ── 5. Add zone outlines ──
def add_zone(net_name, layer, corners_mm, clearance=0.3, priority=0,
             pad_conn=3, tg=0.3, ts=0.3):
    nc = get_nc(net_name)
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNetCode(nc)
    z.SetLocalClearance(mm(clearance))
    z.SetAssignedPriority(priority)
    z.SetPadConnection(pad_conn)
    z.SetThermalReliefGap(mm(tg))
    z.SetThermalReliefSpokeWidth(mm(ts))
    slc = pcbnew.SHAPE_LINE_CHAIN()
    for (x, y) in corners_mm:
        slc.Append(mm(x), mm(y))
    slc.SetClosed(True)
    z.AddPolygon(slc)
    board.Add(z)
    print(f"  Zone: {net_name} layer={layer}")

# Board bounds
bx0, by0, bx1, by1 = 96.5, 51.0, 132.0, 73.5

# Net-(D2-A): switching node - compact around LX/D2/L1/R1
add_zone("Net-(D2-A)", pcbnew.F_Cu, [
    (107.5, 57.0), (121.0, 57.0), (121.0, 62.0),
    (116.0, 62.0), (116.0, 68.0), (107.5, 68.0),
], clearance=0.25, priority=2)

# VDDIN: input power zone
add_zone("VDDIN", pcbnew.F_Cu, [
    (100.5, 62.5), (115.5, 62.5), (115.5, 68.5),
    (123.5, 68.5), (123.5, 73.0), (100.5, 73.0),
], clearance=0.25, priority=1)

# GNDREF zones
add_zone("GNDREF", pcbnew.F_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
], clearance=0.3, priority=0)
add_zone("GNDREF", pcbnew.B_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
], clearance=0.3, priority=0)

# ── 6. Add GND stitching vias ──
gnd_nc = get_nc("GNDREF")
def add_via(x, y, d=0.6, dr=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetWidth(mm(d))
    v.SetDrill(mm(dr))
    v.SetNetCode(gnd_nc)
    board.Add(v)

print("Adding vias:")
via_list = [
    (108.02, 69.5),  # C10 pin2 → bottom GND
    (97.5, 52.5), (97.5, 72.0),   # corners
    (131.0, 52.5), (131.0, 72.0),
    (103.5, 62.0),   # between D1 and C11
    (117.5, 65.5),   # near input caps
    (124.0, 65.5),   # near EN divider
    (111.5, 55.5), (115.5, 55.5),  # between output caps
]
for (x, y) in via_list:
    add_via(x, y)
    print(f"  Via @ ({x}, {y})")

board.Save(OUTPUT)
print(f"\nSaved: {OUTPUT}")
