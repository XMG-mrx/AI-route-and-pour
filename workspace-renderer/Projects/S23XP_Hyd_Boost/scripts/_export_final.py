"""
Export filled zones + tracks + vias as s-expressions,
inject into original PCB file.
"""
import pcbnew, os, uuid

routed_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"
original_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
final_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"

board = pcbnew.LoadBoard(routed_path)
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

def nu():
    return str(uuid.uuid4())

parts = []

# ── Extract zone data ──
for i in range(board.GetAreaCount()):
    zone = board.GetArea(i)
    net = zone.GetNet()
    nn = net.GetNetname() if net else ""
    nc = net.GetNetCode() if net else 0
    layer = board.GetLayerName(zone.GetLayer())
    pri = zone.GetPriority()
    clr = zone.GetZoneClearanceValue() / 1e6
    mt = zone.GetMinThickness() / 1e6
    zu = nu()
    
    # Outline points
    outline = zone.Outline()
    ol_pts = []
    if outline.OutlineCount() > 0:
        slc = outline.Outline(0)
        for pi in range(slc.PointCount()):
            pt = slc.CPoint(pi)
            ol_pts.append(f"(xy {pt.x/1e6:.4f} {pt.y/1e6:.4f})")
    
    ol_str = " ".join(ol_pts)
    
    # Filled polygon points
    filled_section = ""
    if zone.IsFilled():
        fc = zone.GetFilledPolysList()
        if fc and fc.OutlineCount() > 0:
            fp_parts = []
            for fi in range(fc.OutlineCount()):
                fslc = fc.Outline(fi)
                fp_pts = []
                for pi in range(fslc.PointCount()):
                    pt = fslc.CPoint(pi)
                    fp_pts.append(f"(xy {pt.x/1e6:.4f} {pt.y/1e6:.4f})")
                fp_parts.append(f"(pts {' '.join(fp_pts)})")
            filled_section = "\n		(filled_polygon\n			" + "\n			".join(fp_parts) + "\n		)"
    
    parts.append(f"""
	(zone (net {nc} "{nn}") (layer "{layer}") (tstamp "{zu}")
		(hatch edge 0.508)
		(priority {pri})
		(connect_pads (clearance {clr:.4f}))
		(min_thickness {mt:.4f})
		(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254)){filled_section}
		(polygon
			(pts {ol_str})
		)
	)""")
    print(f"Zone: {nn}, outline={len(ol_pts)}pts, filled={zone.IsFilled()}")

# ── Extract tracks and vias ──
track_count = 0
via_count = 0
for t in board.GetTracks():
    net = t.GetNet()
    nc = net.GetNetCode() if net else 0
    nn = net.GetNetname() if net else ""
    tu = nu()
    
    try:
        # Try as via first
        drill = t.GetDrill()
        pos = t.GetPosition()
        size = t.GetWidth()
        parts.append(f"""
	(via (at {pos.x/1e6:.4f} {pos.y/1e6:.4f}) (size {size/1e6:.4f}) (drill {drill/1e6:.4f}) (layers "F.Cu" "B.Cu") (net {nc}) (tstamp "{tu}"))""")
        via_count += 1
    except:
        # It's a track
        start = t.GetStart()
        end = t.GetEnd()
        width = t.GetWidth()
        layer = board.GetLayerName(t.GetLayer())
        parts.append(f"""
	(segment (start {start.x/1e6:.4f} {start.y/1e6:.4f}) (end {end.x/1e6:.4f} {end.y/1e6:.4f}) (width {width/1e6:.4f}) (layer "{layer}") (net {nc}) (tstamp "{tu}"))""")
        track_count += 1

print(f"Tracks: {track_count}, Vias: {via_count}")

# ── Build final file ──
with open(original_path, encoding='utf-8') as f:
    original = f.read()

# Insert before last ')'
last_paren = original.rfind(')')
final = original[:last_paren].rstrip() + '\n' + '\n'.join(parts) + '\n)\n'

with open(final_path, 'w', encoding='utf-8') as f:
    f.write(final)

sz = os.path.getsize(final_path)
print(f"\nSaved: {final_path}")
print(f"Size: {sz} bytes ({sz//1024} KB)")
