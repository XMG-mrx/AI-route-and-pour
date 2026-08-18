"""Export filled board - with robust error checking."""
import pcbnew, os, uuid, sys

routed_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"
original_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"

# Use output dir for the final file
out_dir = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output"
final_path = os.path.join(out_dir, "S23XP_Hyd_Boost_routed.kicad_pcb")
os.makedirs(out_dir, exist_ok=True)

# Remove lock files
for ext in ['.lck', '.kicad_prl']:
    lp = final_path + ext
    if os.path.exists(lp):
        os.remove(lp)
        print(f"Removed lock: {lp}")

board = pcbnew.LoadBoard(routed_path)
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

def nu():
    return str(uuid.uuid4())

parts = []

# Zones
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
    
    outline = zone.Outline()
    ol_pts = []
    if outline.OutlineCount() > 0:
        slc = outline.Outline(0)
        for pi in range(slc.PointCount()):
            pt = slc.CPoint(pi)
            ol_pts.append(f"(xy {pt.x/1e6:.4f} {pt.y/1e6:.4f})")
    
    # Filled polygons
    filled_lines = []
    if zone.IsFilled():
        fc = zone.GetFilledPolysList()
        if fc:
            for fi in range(fc.OutlineCount()):
                fslc = fc.Outline(fi)
                fp_pts = []
                for pi in range(fslc.PointCount()):
                    pt = fslc.CPoint(pi)
                    fp_pts.append(f"(xy {pt.x/1e6:.4f} {pt.y/1e6:.4f})")
                filled_lines.append(f"\t\t\t(pts {' '.join(fp_pts)})")
    
    filled_block = ""
    if filled_lines:
        filled_block = "\n\t\t(filled_polygon\n" + "\n".join(filled_lines) + "\n\t\t)"
    
    parts.append(f"""\t(zone (net {nc} "{nn}") (layer "{layer}") (tstamp "{zu}")
\t\t(hatch edge 0.508)
\t\t(priority {pri})
\t\t(connect_pads (clearance {clr:.4f}))
\t\t(min_thickness {mt:.4f})
\t\t(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254)){filled_block}
\t\t(polygon
\t\t\t(pts {' '.join(ol_pts)})
\t\t)
\t)""")
    print(f"Zone: {nn} ({len(ol_pts)} outline pts, filled={zone.IsFilled()})")

# Tracks and vias
tc = vc = 0
for t in board.GetTracks():
    net = t.GetNet()
    nc = net.GetNetCode() if net else 0
    tu = nu()
    try:
        drill = t.GetDrill()
        pos = t.GetPosition()
        parts.append(f"\t(via (at {pos.x/1e6:.4f} {pos.y/1e6:.4f}) (size {t.GetWidth()/1e6:.4f}) (drill {drill/1e6:.4f}) (layers \"F.Cu\" \"B.Cu\") (net {nc}) (tstamp \"{tu}\"))")
        vc += 1
    except:
        s = t.GetStart(); e = t.GetEnd()
        parts.append(f"\t(segment (start {s.x/1e6:.4f} {s.y/1e6:.4f}) (end {e.x/1e6:.4f} {e.y/1e6:.4f}) (width {t.GetWidth()/1e6:.4f}) (layer \"{board.GetLayerName(t.GetLayer())}\") (net {nc}) (tstamp \"{tu}\"))")
        tc += 1
print(f"Tracks: {tc}, Vias: {vc}")

# Read original
with open(original_path, 'r', encoding='utf-8') as f:
    original = f.read()

# Insert before last ')'
idx = original.rfind(')')
header = original[:idx].rstrip()
final_content = header + '\n' + '\n'.join(parts) + '\n)\n'

# Write with explicit flush
print(f"\nWriting {len(final_content)} chars to {final_path}")
try:
    with open(final_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(final_content)
        f.flush()
        os.fsync(f.fileno())
    
    # Verify
    exists = os.path.exists(final_path)
    size = os.path.getsize(final_path) if exists else 0
    print(f"  exists={exists}, size={size} bytes")
    
    # Check first 200 chars
    with open(final_path, 'r', encoding='utf-8') as f:
        head = f.read(200)
    print(f"  head: {head[:100]}...")
    
except Exception as e:
    print(f"  WRITE FAILED: {e}")
    import traceback
    traceback.print_exc()
