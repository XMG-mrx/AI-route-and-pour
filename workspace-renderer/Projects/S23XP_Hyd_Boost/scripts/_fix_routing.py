#!/usr/bin/env python3
"""Fix remaining routing issues on modified board:
- Add trace from VDD_BOOST to R4 pad 1
- Route Net-(U2-EN) chain
- Fix Net-(U2-FB) gap
- Remove dangling stubs
Then refill zones.
"""
import pcbnew

PCB_PATH = r"C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost_modified.kicad_pcb"
MM = 1_000_000

def mm(v): return int(v * MM)

board = pcbnew.LoadBoard(PCB_PATH)

def get_net_code(name):
    net = board.FindNet(name)
    return net.GetNetCode() if net else 0

def add_trace(net_name, layer, points_mm, width_mm=0.2):
    """Add a polyline trace. points_mm = [(x1,y1), (x2,y2), ...]"""
    nc = get_net_code(net_name)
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

# ── Fix 1: VDD_BOOST trace to R4 pad 1 ──
# R4 at (107.0, 54.0) rot=0: pad1 at (107.51, 54.0) [VDD_BOOST]
# Nearest VDD_BOOST pad: C9 pad1 at (111.0, 58.4) or C6 pad1 at (109.0, 58.4)
# Route from C6 pad1 (109.0, 58.4) up to R4 pad1 (107.51, 54.0)
print("Fix 1: VDD_BOOST → R4")
add_trace("VDD_BOOST", pcbnew.F_Cu, [
    (109.0, 58.4), (109.0, 55.5), (107.51, 55.5), (107.51, 54.0)
], width_mm=0.4)

# ── Fix 2: Net-(U2-EN) chain ──
# U2 pin 9 at (122.0, 64.0115) → C4 pad1 (125.5, 62.49) → R2 pad2 (127.0, 62.6) → R3 pad1 (127.0, 61.51)
# These need to be connected with traces
print("Fix 2: Net-(U2-EN)")
# U2.9 to C4.1
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (122.0, 64.0115), (123.5, 64.0115), (123.5, 62.49), (125.5, 62.49)
], width_mm=0.2)
# C4.1 area to R2.2 (they're very close, already have a short trace)
# R2.2 to R3.1: R2 pad2 at (127.0, 62.6), R3 pad1 at (127.0, 61.51) - just vertical
add_trace("Net-(U2-EN)", pcbnew.F_Cu, [
    (127.0, 62.6), (127.0, 61.51)
], width_mm=0.2)

# ── Fix 3: Net-(U2-FB) gap ──
# R5 pad 2 at (108.99, 53.5) [Net-(U2-FB)] → R6 pad 1 at (108.99, 55.0) [Net-(U2-FB)]
# → U2 pin 2 at (122.0, 61.1885) [Net-(U2-FB)]
# The KRT routed part but with a gap. Add connecting trace.
print("Fix 3: Net-(U2-FB)")
add_trace("Net-(U2-FB)", pcbnew.F_Cu, [
    (108.99, 55.0), (108.99, 57.0), (110.0, 57.0), (110.0, 58.5),
    (112.0, 58.5), (112.0, 60.0), (118.0, 60.0), (118.0, 61.1885),
    (122.0, 61.1885)
], width_mm=0.2)

# Also connect R5 pad2 to R6 pad1 (the divider midpoint)
add_trace("Net-(U2-FB)", pcbnew.F_Cu, [
    (108.99, 53.5), (108.99, 55.0)
], width_mm=0.2)

# ── Fix 4: VDDIN pad connections ──
# U2 pin 7 at (121.0, 64.0115) [VDDIN] needs to connect to VDDIN zone
# C2 pad1 at (122.5, 66.0) [VDDIN] needs to connect to VDDIN zone
# R2 pad1 at (128.02, 62.6) [VDDIN] needs to connect
# These pads are near the VDDIN zone boundary. Add short traces into the zone.
print("Fix 4: VDDIN connections")
# U2.7 → down into VDDIN zone (zone covers y=62.5 to y=73, x=100.5 to x=123.5)
add_trace("VDDIN", pcbnew.F_Cu, [
    (121.0, 64.0115), (121.0, 65.0)
], width_mm=0.4)
# C2.1 → into zone
add_trace("VDDIN", pcbnew.F_Cu, [
    (122.5, 66.0), (122.5, 65.0)
], width_mm=0.4)
# R2.1 → into zone (R2 is at 127.51,62.6, pad1 at 128.02,62.6)
# VDDIN zone top-right corner: (123.5, 68.5) to (123.5, 73.0)
add_trace("VDDIN", pcbnew.F_Cu, [
    (128.02, 62.6), (128.02, 64.0), (124.0, 64.0), (124.0, 65.0)
], width_mm=0.4)

# ── Remove dangling stubs ──
print("Removing dangling stubs...")
stubs_to_remove = []
for track in board.GetTracks():
    if track.Type() != pcbnew.PCB_TRACE_T:  # skip vias
        continue
    dx = track.GetEnd().x - track.GetStart().x
    dy = track.GetEnd().y - track.GetStart().y
    length_sq = dx*dx + dy*dy
    threshold = mm(0.05) ** 2  # 0.05mm squared
    if length_sq < threshold:
        stubs_to_remove.append(track)
for t in stubs_to_remove:
    board.RemoveNative(t)
print(f"  Removed {len(stubs_to_remove)} stubs")

# ── Remove old zones and re-add for clean refill ──
print("Removing old zones for clean refill...")
old_zones = list(board.Zones())
for z in old_zones:
    board.RemoveNative(z)

def add_zone_outline(net_name, layer, corners_mm, clearance=0.3, priority=0,
                     pad_conn=3, thermal_gap=0.3, thermal_spoke=0.3):
    nc = get_net_code(net_name)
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

bx0, by0 = 96.5, 51.0
bx1, by1 = 132.0, 73.5

add_zone_outline("Net-(D2-A)", pcbnew.F_Cu, [
    (107.5, 57.0), (121.0, 57.0), (121.0, 62.0),
    (116.0, 62.0), (116.0, 68.0), (107.5, 68.0),
], clearance=0.25, priority=2)

add_zone_outline("VDDIN", pcbnew.F_Cu, [
    (100.5, 62.5), (115.5, 62.5), (115.5, 68.5),
    (123.5, 68.5), (123.5, 73.0), (100.5, 73.0),
], clearance=0.25, priority=1)

add_zone_outline("GNDREF", pcbnew.F_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
], clearance=0.3, priority=0)

add_zone_outline("GNDREF", pcbnew.B_Cu, [
    (bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)
], clearance=0.3, priority=0)

# Fill zones
print("Filling zones...")
filler = pcbnew.ZONE_FILLER(board)
zones = list(board.Zones())
result = filler.Fill(zones)
print(f"  Fill result: {result}, {len(zones)} zones")

# Save
board.Save(PCB_PATH)
print(f"Saved: {PCB_PATH}")
