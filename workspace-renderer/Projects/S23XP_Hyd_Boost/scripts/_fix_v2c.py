#!/usr/bin/env python3
"""Fix v2c: move vias away from U2 pads, route away from IC first."""
import pcbnew

PCB = r"C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_v2.kicad_pcb"
MM = 1_000_000
def mm(v): return int(v * MM)

board = pcbnew.LoadBoard(PCB)

def get_nc(name):
    n = board.FindNet(name)
    return n.GetNetCode() if n else 0

# ── Remove ALL VDDIN and EN traces/vias ──
target_nets = {"VDDIN", "Net-(U2-EN)"}
target_ncs = set()
for name in target_nets:
    nc = get_nc(name)
    if nc:
        target_ncs.add(nc)

to_remove = []
for item in board.GetTracks():
    if item.GetNetCode() in target_ncs:
        to_remove.append(item)
for item in to_remove:
    board.RemoveNative(item)
print(f"Removed {len(to_remove)} VDDIN/EN traces+vias")

# ── Route VDDIN on B.Cu, with vias AWAY from U2 pads ──
def add_trace(net_name, layer, points_mm, w=0.3):
    nc = get_nc(net_name)
    for i in range(len(points_mm) - 1):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(mm(points_mm[i][0]), mm(points_mm[i][1])))
        t.SetEnd(pcbnew.VECTOR2I(mm(points_mm[i+1][0]), mm(points_mm[i+1][1])))
        t.SetLayer(layer)
        t.SetWidth(mm(w))
        t.SetNetCode(nc)
        board.Add(t)

def add_via(x, y, net_name, d=0.5, dr=0.25):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetWidth(mm(d))
    v.SetDrill(mm(dr))
    v.SetNetCode(get_nc(net_name))
    board.Add(v)

# U2.7 VDDIN at (121.0, 64.0115)
# Route on F.Cu going LEFT (away from other pins) then via to B.Cu
print("VDDIN U2.7:")
add_trace("VDDIN", pcbnew.F_Cu, [(121.0, 64.0115), (120.0, 64.0115), (120.0, 66.0)])
add_via(120.0, 66.0, "VDDIN")
# On B.Cu, route down into VDDIN zone area
add_trace("VDDIN", pcbnew.B_Cu, [(120.0, 66.0), (120.0, 68.0)])
add_via(120.0, 68.0, "VDDIN")  # back to F.Cu inside VDDIN zone

# C2.1 VDDIN at (122.5, 66.0)
print("VDDIN C2.1:")
add_trace("VDDIN", pcbnew.F_Cu, [(122.5, 66.0), (122.5, 68.0)])
add_via(122.5, 68.0, "VDDIN")
add_trace("VDDIN", pcbnew.B_Cu, [(122.5, 68.0), (120.0, 68.0)])

# R2.1 VDDIN at (128.02, 62.6)
print("VDDIN R2.1:")
add_trace("VDDIN", pcbnew.F_Cu, [(128.02, 62.6), (128.02, 65.0), (126.0, 65.0)])
add_via(126.0, 65.0, "VDDIN")
add_trace("VDDIN", pcbnew.B_Cu, [(126.0, 65.0), (120.0, 65.0), (120.0, 68.0)])

# ── Route Net-(U2-EN) ──
# U2.9 at (122.0, 64.0115) → go RIGHT on F.Cu (away from IC pins) → via to B.Cu → route
print("EN U2.9:")
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [(122.0, 64.0115), (123.5, 64.0115)])
add_via(123.5, 64.0115, "Net-(U2-EN)")
# B.Cu: route right and up
add_trace("Net-(U2-EN)", pcbnew.B_Cu, [(123.5, 64.0115), (125.5, 64.0115), (125.5, 62.49)])
add_via(125.5, 62.49, "Net-(U2-EN)")
# F.Cu: connect to C4.1
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [(125.5, 62.49), (125.5, 62.49)])  # already there
# Continue to R2.2 and R3.1
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (125.5, 62.49), (126.5, 62.49), (126.5, 62.6), (127.0, 62.6)
])
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [(127.0, 62.6), (127.0, 61.51)])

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
])
add_zone("GNDREF", pcbnew.B_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
])

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(list(board.Zones()))
print("Zones filled, saving...")
board.Save(PCB)
print("Done")
