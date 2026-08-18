#!/usr/bin/env python3
"""
Modify S23XP_Hyd_Boost PCB:
1. Remove traces for Net-(D2-A), VDDIN, GNDREF (replaced by copper pour)
2. Move R4/R5/R6 (FB divider) between filter caps and dummy loads
3. Remove existing zones, add new zone outlines
4. Add GND stitching vias
"""
import sys
import pcbnew

INPUT_PCB  = r"C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_routed.kicad_pcb"
OUTPUT_PCB = r"C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_modified.kicad_pcb"

MM = 1_000_000

def mm(val):
    return int(val * MM)

board = pcbnew.LoadBoard(INPUT_PCB)

# ── 1. Collect net codes ──
net_map = {}
for name in ["GNDREF", "VDDIN", "Net-(D2-A)", "VDD_BOOST", "Net-(U2-FB)",
             "Net-(U2-EN)", "Net-(C10-Pad1)", "Net-(R4-Pad2)"]:
    net = board.FindNet(name)
    if net:
        net_map[name] = net.GetNetCode()
print("Nets:", net_map)

# ── 2. Remove traces for target nets ──
remove_codes = set()
for n in ["Net-(D2-A)", "VDDIN", "GNDREF"]:
    if n in net_map:
        remove_codes.add(net_map[n])

tracks_to_remove = []
for track in board.GetTracks():
    if track.GetNetCode() in remove_codes:
        tracks_to_remove.append(track)
for t in tracks_to_remove:
    board.RemoveNative(t)
print(f"Removed {len(tracks_to_remove)} traces")

# ── 3. Remove existing zones ──
zones_to_remove = list(board.Zones())
for z in zones_to_remove:
    board.RemoveNative(z)
print(f"Removed {len(zones_to_remove)} zones")

# ── 4. Move FB network (R4, R5, R6) ──
# Between filter caps (C9@111, C8@115) and dummy loads (R7@104.5, R8@102)
# Place FB network ABOVE output caps (y<55.75) to avoid crowding
# C11 top courtyard edge: y=55.75. Board top: y=51.0 (GNDREF zone at y=51.0)
moves = {
    "R4": (107.0, 54.0, 0),   # horizontal: pad1=VDD_BOOST(right), pad2=Net-R4-Pad2(left)
    "R5": (109.5, 53.5, 0),   # horizontal: pad1=Net-R4-Pad2(right), pad2=Net-U2-FB(left)
    "R6": (109.5, 55.0, 0),   # horizontal: pad1=Net-U2-FB(left), pad2=GNDREF(right)
}
for ref, (x, y, angle) in moves.items():
    fp = board.FindFootprintByReference(ref)
    if fp:
        old = fp.GetPosition()
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientation(pcbnew.EDA_ANGLE(angle))
        print(f"Moved {ref}: ({old.x/MM:.2f},{old.y/MM:.2f}) -> ({x},{y}) rot={angle}")
    else:
        print(f"WARNING: {ref} not found!")

# ── 5. Add zone outlines ──
def add_zone(net_name, layer, corners_mm, clearance=0.3, priority=0,
             pad_conn=3, thermal_gap=0.3, thermal_spoke=0.3):
    nc = net_map.get(net_name, 0)
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNetCode(nc)
    zone.SetLocalClearance(mm(clearance))
    zone.SetAssignedPriority(priority)
    zone.SetPadConnection(pad_conn)
    zone.SetThermalReliefGap(mm(thermal_gap))
    zone.SetThermalReliefSpokeWidth(mm(thermal_spoke))

    slc = pcbnew.SHAPE_LINE_CHAIN()
    for (x, y) in corners_mm:
        slc.Append(mm(x), mm(y))
    slc.SetClosed(True)
    zone.AddPolygon(slc)
    board.Add(zone)
    return zone

bx0, by0 = 96.5, 51.0
bx1, by1 = 132.0, 73.5

print("\nAdding zones:")
# Net-(D2-A): switching node - compact zone around LX→D2→L1→R1
add_zone("Net-(D2-A)", pcbnew.F_Cu, [
    (107.5, 57.0), (121.0, 57.0), (121.0, 62.0),
    (116.0, 62.0), (116.0, 68.0), (107.5, 68.0),
], clearance=0.25, priority=2)
print("  Net-(D2-A) zone on F.Cu")

# VDDIN: input power - zone around L1→C1,C2,C3→U2.IN
add_zone("VDDIN", pcbnew.F_Cu, [
    (100.5, 62.5), (115.5, 62.5), (115.5, 68.5),
    (123.5, 68.5), (123.5, 73.0), (100.5, 73.0),
], clearance=0.25, priority=1)
print("  VDDIN zone on F.Cu")

# GNDREF zones
add_zone("GNDREF", pcbnew.F_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
], clearance=0.3, priority=0)
add_zone("GNDREF", pcbnew.B_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
], clearance=0.3, priority=0)
print("  GNDREF zones on F.Cu + B.Cu")

# ── 6. GND stitching vias ──
gnd_nc = net_map.get("GNDREF", 0)

def add_gnd_via(x, y, diameter=0.6, drill=0.3):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetWidth(mm(diameter))
    via.SetDrill(mm(drill))
    via.SetNetCode(gnd_nc)
    board.Add(via)

print("\nAdding GND stitching vias:")
via_positions = [
    # C10 pin 2 → bottom GND (explicit user request)
    (108.02, 69.5),
    # Between output caps and FB network
    (109.5, 59.5),
    # Between IC area and input caps
    (117.5, 65.5),
    # Board corners
    (97.5, 52.5),
    (97.5, 72.0),
    (131.0, 52.5),
    (131.0, 72.0),
    # Near EN divider
    (124.0, 65.5),
    # Between D1 and output caps
    (103.5, 62.0),
    # Between output caps
    (111.5, 55.5),
    (115.5, 55.5),
]
for (x, y) in via_positions:
    add_gnd_via(x, y)
    print(f"  Via @ ({x}, {y})")

# ── 7. Save ──
board.Save(OUTPUT_PCB)
print(f"\nSaved: {OUTPUT_PCB}")
