"""Check SHAPE_POLY_SET API."""
import pcbnew

board = pcbnew.LoadBoard(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb")
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())

zone = board.GetArea(0)
outline = zone.Outline()
print(f"Outline type: {type(outline)}")
print(f"OutlineCount: {outline.OutlineCount()}")

# List methods
methods = [m for m in dir(outline) if not m.startswith('_')]
print(f"\nMethods ({len(methods)}):")
for m in methods:
    print(f"  {m}")

# Check filled polys
fc = zone.GetFilledPolysList()
print(f"\nFilledPolysList type: {type(fc)}")
if fc:
    print(f"OutlineCount: {fc.OutlineCount()}")
    methods2 = [m for m in dir(fc) if not m.startswith('_')]
    print(f"Methods: {methods2[:30]}")
