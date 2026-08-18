"""
Fill zones using pcbnew, extract filled polygon outlines,
then inject into the PCB file as s-expressions.
"""
import pcbnew, os, re, uuid

routed_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"
original_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
final_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"

# Load the routed board
board = pcbnew.LoadBoard(routed_path)
print(f"Loaded: {board.GetAreaCount()} zones, {board.GetTracks().GetCount()} tracks")

# Fill zones
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

# Extract filled zone data
zone_data = []
for i in range(board.GetAreaCount()):
    zone = board.GetArea(i)
    net = zone.GetNet()
    net_name = net.GetNetname() if net else "?"
    net_code = net.GetNetCode() if net else 0
    layer_id = zone.GetLayer()
    layer_name = board.GetLayerName(layer_id)
    priority = zone.GetPriority()
    clearance = zone.GetZoneClearanceValue() / 1e6
    min_thick = zone.GetMinThickness() / 1e6
    
    # Get the outline polygon
    outline = zone.Outline()
    outlines = []
    for oi in range(outline.OutlineCount()):
        poly = outline.CPolyline(oi) if hasattr(outline, 'CPolyline') else None
        if poly is None:
            # Try Outline() method
            pass
        outlines.append(poly)
    
    # Alternative: get filled polygons
    filled_polys = []
    if zone.IsFilled():
        fc = zone.GetFilledPolysList()
        if fc:
            for fi in range(fc.OutlineCount()):
                poly_pts = []
                poly = fc.CPolyline(fi) if hasattr(fc, 'CPolyline') else None
                if poly:
                    for pi in range(poly.PointCount()):
                        pt = poly.CPoint(pi)
                        poly_pts.append((pt.x / 1e6, pt.y / 1e6))
                    filled_polys.append(poly_pts)
    
    zone_data.append({
        'name': net_name, 'code': net_code, 'layer': layer_name,
        'priority': priority, 'clearance': clearance, 'min_thickness': min_thick,
        'outline': outline, 'filled_polys': filled_polys
    })
    print(f"Zone {i}: {net_name} on {layer_name}, filled={zone.IsFilled()}, "
          f"filled_polys={len(filled_polys)}")

# Also extract tracks and vias
track_data = []
for t in board.GetTracks():
    net = t.GetNet()
    nn = net.GetNetname() if net else ""
    nc = net.GetNetCode() if net else 0
    
    if hasattr(t, 'GetWidth'):  # PCB_TRACK
        start = t.GetStart()
        end = t.GetEnd()
        width = t.GetWidth() / 1e6
        layer = board.GetLayerName(t.GetLayer())
        track_data.append({
            'type': 'track', 'net': nn, 'nc': nc, 'layer': layer,
            'width': width,
            'x1': start.x/1e6, 'y1': start.y/1e6,
            'x2': end.x/1e6, 'y2': end.y/1e6
        })
    elif hasattr(t, 'GetDrill'):  # PCB_VIA
        pos = t.GetPosition()
        size = t.GetWidth() / 1e6
        drill = t.GetDrill() / 1e6
        track_data.append({
            'type': 'via', 'net': nn, 'nc': nc,
            'x': pos.x/1e6, 'y': pos.y/1e6,
            'size': size, 'drill': drill
        })

print(f"\nTracks: {len([t for t in track_data if t['type']=='track'])}")
print(f"Vias: {len([t for t in track_data if t['type']=='via'])}")

# Now read the ORIGINAL pcb file and build the final output
with open(original_path, encoding='utf-8') as f:
    original_content = f.read()

# Find the last ')' and insert before it
last_paren = original_content.rfind(')')
before = original_content[:last_paren].rstrip()

new_uuid = lambda: str(uuid.uuid4())

output_parts = [before]

# Add zone entries with filled polygons
for zd in zone_data:
    zu = new_uuid()
    outline = zd['outline']
    
    # Build outline pts from the unfilled outline
    outline_pts = []
    if outline.OutlineCount() > 0:
        poly = outline.CPolyline(0) if hasattr(outline, 'CPolyline') else None
        if poly:
            for pi in range(poly.PointCount()):
                pt = poly.CPoint(pi)
                outline_pts.append(f"(xy {pt.x/1e6:.4f} {pt.y/1e6:.4f})")
    
    # Build filled polygon section
    filled_section = ""
    if zd['filled_polys']:
        filled_pts_lines = []
        for fp_idx, fp in enumerate(zd['filled_polys']):
            pts_str = " ".join(f"(xy {x:.4f} {y:.4f})" for x, y in fp)
            filled_pts_lines.append(f"			(pts {pts_str})")
        filled_section = "\n		(filled_polygon\n" + "\n".join(filled_pts_lines) + "\n		)"
    
    outline_str = " ".join(outline_pts) if outline_pts else "(xy 0 0)"
    
    zone_text = f"""
	(zone (net {zd['code']} "{zd['name']}") (layer "{zd['layer']}") (tstamp "{zu}")
		(hatch edge 0.508)
		(priority {zd['priority']})
		(connect_pads (clearance {zd['clearance']:.4f}))
		(min_thickness {zd['min_thickness']:.4f})
		(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254)){filled_section}
		(polygon
			(pts {outline_str})
		)
	)"""
    output_parts.append(zone_text)

# Add tracks
for td in track_data:
    tu = new_uuid()
    if td['type'] == 'track':
        output_parts.append(f"""
	(segment (start {td['x1']:.4f} {td['y1']:.4f}) (end {td['x2']:.4f} {td['y2']:.4f}) (width {td['width']:.4f}) (layer "{td['layer']}") (net {td['nc']}) (tstamp "{tu}"))""")
    elif td['type'] == 'via':
        output_parts.append(f"""
	(via (at {td['x']:.4f} {td['y']:.4f}) (size {td['size']:.4f}) (drill {td['drill']:.4f}) (layers "F.Cu" "B.Cu") (net {td['nc']}) (tstamp "{tu}"))""")

output_parts.append("\n)")
output_content = '\n'.join(output_parts)

with open(final_path, 'w', encoding='utf-8') as f:
    f.write(output_content)

print(f"\nSaved: {final_path}")
print(f"Size: {os.path.getsize(final_path)} bytes")
