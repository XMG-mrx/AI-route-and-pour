"""Extract polygon data from filled zones."""
import pcbnew

board = pcbnew.LoadBoard(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb")
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

for i in range(board.GetAreaCount()):
    zone = board.GetArea(i)
    net = zone.GetNet()
    nn = net.GetNetname() if net else "?"
    outline = zone.Outline()
    
    print(f"\nZone {i}: {nn}, OutlineCount={outline.OutlineCount()}, VertexCount={outline.VertexCount()}")
    
    # Get each outline
    for oi in range(outline.OutlineCount()):
        slc = outline.Outline(oi)  # SHAPE_LINE_CHAIN
        pc = slc.PointCount()
        print(f"  Outline {oi}: {pc} points")
        
        # Get points
        pts = []
        for pi in range(min(pc, 5)):  # show first 5
            pt = slc.CPoint(pi)
            pts.append(f"({pt.x/1e6:.3f}, {pt.y/1e6:.3f})")
        if pc > 5:
            pts.append("...")
        print(f"    Points: {' '.join(pts)}")
    
    # Check filled polygons
    filled = zone.IsFilled()
    print(f"  IsFilled: {filled}")
    
    if filled:
        fc = zone.GetFilledPolysList()
        if fc:
            # fc might be a SHAPE_POLY_SET too
            print(f"  FilledPolysList type: {type(fc)}")
            fpc = fc.OutlineCount() if hasattr(fc, 'OutlineCount') else 0
            print(f"  FilledPoly OutlineCount: {fpc}")
            for foi in range(min(fpc, 2)):
                fslc = fc.Outline(foi)
                fpc2 = fslc.PointCount()
                print(f"    FilledPoly {foi}: {fpc2} points")
