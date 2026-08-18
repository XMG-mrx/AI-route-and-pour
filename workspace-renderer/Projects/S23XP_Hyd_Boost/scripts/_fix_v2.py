#!/usr/bin/env python3
"""Fix remaining connections on v2 board."""
import pcbnew

PCB = r"C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_v2.kicad_pcb"
MM = 1_000_000
def mm(v): return int(v * MM)

board = pcbnew.LoadBoard(PCB)

def get_nc(name):
    n = board.FindNet(name)
    return n.GetNetCode() if n else 0

def add_trace(net_name, layer, points_mm, width_mm=0.2):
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

# Fix 1: Net-(U2-FB) → U2 pin 2
# Trace ends at (120.7, 59.5). U2 pin 2 at (122.0, 61.1885).
# Route around other traces.
print("Fix 1: Net-(U2-FB) to U2 pin 2")
add_trace("Net-(U2-FB)", pcbnew.F_Cu, [
    (120.7, 59.5), (120.7, 60.5), (122.0, 60.5), (122.0, 61.1885)
])

# Fix 2: Net-(U2-EN) chain
# U2 pin 9 at (122.0, 64.0115) → route to C4.1 (125.5, 62.49) → R2.2 (127.0, 62.6) → R3.1 (127.0, 61.51)
print("Fix 2: Net-(U2-EN) chain")
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (122.0, 64.0115), (124.0, 64.0115), (124.0, 62.49), (125.5, 62.49)
])
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (127.0, 62.6), (127.0, 61.51)
])
# Connect C4.1 to R2.2 area
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (125.5, 62.49), (126.5, 62.49), (126.5, 62.6), (127.0, 62.6)
])

# Fix 3: VDDIN pads → zone
# U2.7 at (121.0, 64.0115), C2.1 at (122.5, 66.0), R2.1 at (128.02, 62.6)
# VDDIN zone boundary: y=62.5 to y=73, x=100.5 to x=123.5
# U2.7 is inside the zone. Add a short trace extending into the zone.
print("Fix 3: VDDIN pads to zone")
add_trace("VDDIN", pcbnew.F_Cu, [
    (121.0, 64.0115), (121.0, 65.0)
], width_mm=0.4)
add_trace("VDDIN", pcbnew.F_Cu, [
    (122.5, 66.0), (122.5, 65.0)
], width_mm=0.4)
# R2.1 at (128.02, 62.6) - outside zone. Route into zone.
add_trace("VDDIN", pcbnew.F_Cu, [
    (128.02, 62.6), (128.02, 64.0), (124.0, 64.0), (124.0, 65.0)
], width_mm=0.4)

# Remove dangling stubs
print("Removing stubs...")
stubs = []
for t in board.GetTracks():
    if t.Type() != pcbnew.PCB_TRACE_T:
        continue
    dx = t.GetEnd().x - t.GetStart().x
    dy = t.GetEnd().y - t.GetStart().y
    if dx*dx + dy*dy < mm(0.03)**2:
        stubs.append(t)
for t in stubs:
    board.RemoveNative(t)
print(f"  Removed {len(stubs)} stubs")

# Remove old zones and re-add + fill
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
    z.SetPadConnection(3)  # thermal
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
