"""S23XP_Hyd_Boost routing v3 - save fix."""
import pcbnew, sys, os

pcb_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
out_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"

print(f"Loading: {pcb_path}")
board = pcbnew.LoadBoard(pcb_path)

bbox = board.GetBoardEdgesBoundingBox()
BX1 = bbox.GetX() / 1e6; BY1 = bbox.GetY() / 1e6
BX2 = (bbox.GetX() + bbox.GetWidth()) / 1e6
BY2 = (bbox.GetY() + bbox.GetHeight()) / 1e6
print(f"Board: ({BX1:.2f}, {BY1:.2f}) to ({BX2:.2f}, {BY2:.2f})")

F_CU = pcbnew.F_Cu

def ncode(name):
    ni = board.FindNet(name)
    return ni.GetNetCode() if ni else 0

def ppos(ref, pad_num):
    fp = board.FindFootprintByReference(ref)
    if not fp: return None
    pad = fp.FindPadByNumber(str(pad_num))
    if not pad: return None
    p = pad.GetPosition()
    return (round(p.x/1e6, 3), round(p.y/1e6, 3))

def add_track(net_name, layer, width, *pts):
    nc = ncode(net_name)
    if nc == 0: return
    for i in range(len(pts)-1):
        s = pcbnew.PCB_TRACK(board)
        s.SetNetCode(nc)
        s.SetLayer(layer)
        s.SetWidth(int(width * 1e6))
        s.SetStart(pcbnew.VECTOR2I(int(pts[i][0]*1e6), int(pts[i][1]*1e6)))
        s.SetEnd(pcbnew.VECTOR2I(int(pts[i+1][0]*1e6), int(pts[i+1][1]*1e6)))
        board.Add(s)

def add_via(net_name, x, y, dia=0.6, drill=0.3):
    nc = ncode(net_name)
    v = pcbnew.PCB_VIA(board)
    v.SetNetCode(nc)
    v.SetPosition(pcbnew.VECTOR2I(int(x*1e6), int(y*1e6)))
    v.SetWidth(int(dia*1e6))
    v.SetDrill(int(drill*1e6))
    board.Add(v)

def add_zone_rect(net_name, layer, x1, y1, x2, y2, pri=0, clr=0.25, mt=0.25):
    nc = ncode(net_name)
    if nc == 0: return None
    zone = pcbnew.ZONE(board)
    zone.SetNetCode(nc)
    zone.SetLayer(layer)
    zone.SetZoneClearanceValue(pcbnew.PCBVALUE(int(clr*1e6)))
    zone.SetMinThickness(int(mt*1e6))
    zone.SetPriority(pri)
    zone.SetFillMode(pcbnew.ZONE_FILL_MODE.POLYGONS)
    outline = zone.Outline()
    outline.NewOutline()
    outline.Append(int(x1*1e6), int(y1*1e6))
    outline.Append(int(x2*1e6), int(y1*1e6))
    outline.Append(int(x2*1e6), int(y2*1e6))
    outline.Append(int(x1*1e6), int(y2*1e6))
    board.Add(zone)
    return zone

# Find pad extents for each net
def get_net_pads(net_name):
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            n = pad.GetNet()
            try:
                if n.GetNetname() == net_name:
                    p = pad.GetPosition()
                    pads.append((fp.GetReference(), pad.GetNumber(), p.x/1e6, p.y/1e6))
            except: pass
    return pads

# ═══ Phase 1: ZONES ═══
print("\nPhase 1: Zones")
zm = 0.5
zx1, zx2 = BX1+zm, BX2-zm
zy1, zy2 = BY1+zm, BY2-zm

# Find split point between VDDIN and VDD_BOOST
vb_pads = get_net_pads("VDD_BOOST")
vi_pads = get_net_pads("VDDIN")
vb_max_x = max(p[2] for p in vb_pads) if vb_pads else (BX1+BX2)/2
vi_min_x = min(p[2] for p in vi_pads) if vi_pads else (BX1+BX2)/2
split_x = (vb_max_x + vi_min_x) / 2

add_zone_rect("VDD_BOOST", F_CU, zx1, zy1, split_x, zy2, pri=1)
add_zone_rect("VDDIN", F_CU, split_x, zy1, zx2, zy2, pri=1)

# Net-(D2-A) zone
d2a = get_net_pads("Net-(D2-A)")
if d2a:
    dx1 = min(p[2] for p in d2a) - 1.0
    dx2 = max(p[2] for p in d2a) + 1.0
    dy1 = min(p[3] for p in d2a) - 1.0
    dy2 = max(p[3] for p in d2a) + 1.0
    add_zone_rect("Net-(D2-A)", F_CU, dx1, dy1, dx2, dy2, pri=2, mt=0.3)
    print(f"  Net-(D2-A): ({dx1:.1f},{dy1:.1f})-({dx2:.1f},{dy2:.1f})")

print(f"  Split at x={split_x:.2f}")
print(f"  Zones created: {board.GetAreaCount()}")

# ═══ Phase 2: SIGNAL TRACKS ═══
print("\nPhase 2: Signals")

# Route all non-power, non-GND nets by chaining pads left-to-right
skip = {"", "VDDIN", "VDD_BOOST", "Net-(D2-A)", "GNDREF"}
routed = 0
for fp in board.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        try:
            nn = n.GetNetname()
            if nn and nn not in skip:
                skip.add(nn)  # process each net once
                pads = get_net_pads(nn)
                if len(pads) >= 2:
                    pads.sort(key=lambda p: p[2])  # sort by x
                    w = 0.25 if ("FB" in nn or "C10" in nn) else 0.4
                    for i in range(len(pads)-1):
                        add_track(nn, F_CU, w,
                                 (pads[i][2], pads[i][3]),
                                 (pads[i+1][2], pads[i+1][3]))
                    routed += 1
                    print(f"  {nn}: {len(pads)} pads, w={w}mm")
        except: pass

# Also route LX net (U2 pins 4,5 → L2,L3) with wider tracks
lx_pads = get_net_pads("Net-(L1-Pad1)")
if lx_pads:
    lx_pads.sort(key=lambda p: p[2])
    for i in range(len(lx_pads)-1):
        add_track("Net-(L1-Pad1)", F_CU, 0.5,
                 (lx_pads[i][2], lx_pads[i][3]),
                 (lx_pads[i+1][2], lx_pads[i+1][3]))
    print(f"  Net-(L1-Pad1) (LX): {len(lx_pads)} pads, w=0.5mm")

print(f"  Routed {routed} signal nets")

# ═══ Phase 3: GND VIAS ═══
print("\nPhase 3: GND vias")
gnd_count = 0
gnd_pads = get_net_pads("GNDREF")
for _, _, px, py in gnd_pads:
    add_via("GNDREF", px, py)
    gnd_count += 1
print(f"  {gnd_count} GND vias")

# ═══ Phase 4: FILL & SAVE ═══
print("\nPhase 4: Fill & Save")
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print(f"  Zones filled: {board.GetAreaCount()}")
print(f"  Tracks: {board.GetTracks().GetCount()}")

try:
    board.Save(out_path)
    print(f"  Saved: {out_path}")
    print(f"  File size: {os.path.getsize(out_path)} bytes")
except Exception as e:
    print(f"  SAVE FAILED: {e}")
    # Try alternative save
    alt = pcb_path.replace('.kicad_pcb', '_routed.kicad_pcb')
    try:
        board.Save(alt)
        print(f"  Alt save: {alt}")
    except Exception as e2:
        print(f"  Alt save also failed: {e2}")
