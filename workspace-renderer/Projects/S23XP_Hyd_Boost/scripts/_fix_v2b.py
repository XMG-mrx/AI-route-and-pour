#!/usr/bin/env python3
"""Fix v2 board - remove conflicting manual traces and vias, re-route properly."""
import pcbnew

PCB = r"C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_v2.kicad_pcb"
MM = 1_000_000
def mm(v): return int(v * MM)

board = pcbnew.LoadBoard(PCB)

def get_nc(name):
    n = board.FindNet(name)
    return n.GetNetCode() if n else 0

# ── Remove ALL manual traces added in _fix_v2 ──
# Remove VDDIN stubs (short traces near U2 area)
# Remove Net-(U2-EN) manual traces
# Keep KRT-routed traces (VDD_BOOST, Net-(R4-Pad2), Net-(C10-Pad1), Net-(U2-FB))
vddin_nc = get_nc("VDDIN")
en_nc = get_nc("Net-(U2-EN)")

tracks_to_remove = []
for t in board.GetTracks():
    if t.Type() != pcbnew.PCB_TRACE_T:
        continue
    nc = t.GetNetCode()
    if nc == vddin_nc or nc == en_nc:
        tracks_to_remove.append(t)
for t in tracks_to_remove:
    board.RemoveNative(t)
print(f"Removed {len(tracks_to_remove)} VDDIN/EN traces")

# ── Remove conflicting GND via at (124, 65.5) ──
gnd_nc = get_nc("GNDREF")
vias_to_remove = []
for v in board.GetTracks():
    if v.Type() != pcbnew.PCB_VIA_T:
        continue
    if v.GetNetCode() == gnd_nc:
        pos = v.GetPosition()
        if abs(pos.x - mm(124.0)) < mm(0.1) and abs(pos.y - mm(65.5)) < mm(0.1):
            vias_to_remove.append(v)
for v in vias_to_remove:
    board.RemoveNative(v)
print(f"Removed {len(vias_to_remove)} conflicting GND vias")

# ── Add VDDIN connections using B.Cu (bottom layer) ──
def add_trace(net_name, layer, points_mm, width_mm=0.4):
    nc = get_nc(net_name)
    w = mm(width_mm)
    for i in range(len(points_mm) - 1):
        x1, y1 = points_mm[i]
        x2, y2 = points_mm[i + 1]
        track = pcbnew.PCB_TRACK(board)
        track.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        track.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        track.SetLayer(layer)
        track.SetWidth(w)
        track.SetNetCode(nc)
        board.Add(track)

def add_via(x, y, net_name, d=0.6, dr=0.3):
    nc = get_nc(net_name)
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetWidth(mm(d))
    v.SetDrill(mm(dr))
    v.SetNetCode(nc)
    board.Add(v)

# U2 pin 7 (VDDIN) at (121.0, 64.0115) → via to B.Cu → route on B.Cu → into VDDIN zone
# VDDIN zone covers y=62.5 to y=73 on F.Cu. On B.Cu, GNDREF zone covers full board.
# So VDDIN trace on B.Cu can go under the GNDREF zone (no conflict since different net).
# Route on B.Cu from (121, 64) → (121, 66) → via back to F.Cu at (121, 66) inside VDDIN zone
print("VDDIN: U2.7 → B.Cu → VDDIN zone")
add_via(121.0, 64.0115, "VDDIN")  # F.Cu to B.Cu
add_trace("VDDIN", pcbnew.B_Cu, [
    (121.0, 64.0115), (121.0, 66.0)
])
add_via(121.0, 66.0, "VDDIN")  # B.Cu back to F.Cu (inside VDDIN zone)

# C2 pad 1 (VDDIN) at (122.5, 66.0) → short trace down into VDDIN zone
print("VDDIN: C2.1 → zone")
add_trace("VDDIN", pcbnew.F_Cu, [
    (122.5, 66.0), (122.5, 65.5)
])

# R2 pad 1 (VDDIN) at (128.02, 62.6) → via to B.Cu → route under → via back
print("VDDIN: R2.1 → B.Cu → zone")
add_via(128.02, 62.6, "VDDIN")  # F.Cu to B.Cu
add_trace("VDDIN", pcbnew.B_Cu, [
    (128.02, 62.6), (128.02, 66.0), (124.0, 66.0)
])
add_via(124.0, 66.0, "VDDIN")  # B.Cu back to F.Cu (inside VDDIN zone)

# Net-(U2-EN) chain - route on B.Cu to avoid top-layer congestion
# U2.9 at (122.0, 64.0115) → via to B.Cu → route → via back to C4.1
print("Net-(U2-EN): U2.9 → B.Cu → C4.1")
add_via(122.0, 64.0115, "Net-(U2-EN)")
add_trace("Net-(U2-EN)", pcbnew.B_Cu, [
    (122.0, 64.0115), (124.5, 64.0115), (124.5, 62.49)
])
add_via(124.5, 62.49, "Net-(U2-EN)")  # back to F.Cu → connects to C4.1 (125.5, 62.49)
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (124.5, 62.49), (125.5, 62.49)
])

# C4.1 to R2.2: short trace on F.Cu
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (125.5, 62.49), (126.5, 62.49), (126.5, 62.6), (127.0, 62.6)
])
# R2.2 to R3.1: vertical on F.Cu
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (127.0, 62.6), (127.0, 61.51)
])

# ── Rebuild zones ──
print("Rebuilding zones...")
for z in list(board.Zones()):
    board.RemoveNative(z)

def add_zone(net_name, layer, corners_mm, clearance=0.3, priority=0):
    nc = get_nc(net_name)
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNetCode(nc)
    z.SetLocalClearance(mm(clearance))
    z.SetAssignedPriority(priority)
    z.SetPadConnection(3)
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.3))
    slc = pcbnew.SHAPE_LINE_CHAIN()
    for (x, y) in corners_mm:
        slc.Append(mm(x), mm(y))
    slc.SetClosed(True)
    z.AddPolygon(slc)
    board.Add(z)

bx0, by0, bx1, by1 = 96.5, 51.0, 132.0, 73.5
add_zone("Net-(D2-A)", pcbnew.F_Cu, [
    (107.5, 57.0), (121.0, 57.0), (121.0, 62.0),
    (116.0, 62.0), (116.0, 68.0), (107.5, 68.0),
], clearance=0.25, priority=2)
add_zone("VDDIN", pcbnew.F_Cu, [
    (100.5, 62.5), (115.5, 62.5), (115.5, 68.5),
    (123.5, 68.5), (123.5, 73.0), (100.5, 73.0),
], clearance=0.25, priority=1)
add_zone("GNDREF", pcbnew.F_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
], clearance=0.3, priority=0)
add_zone("GNDREF", pcbnew.B_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
], clearance=0.3, priority=0)

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(list(board.Zones()))
print("Zones filled")

board.Save(PCB)
print(f"Saved: {PCB}")
