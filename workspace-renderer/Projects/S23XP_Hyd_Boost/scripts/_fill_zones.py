"""Load routed PCB, fill zones, export using IO_MGR."""
import pcbnew, os

in_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"

board = pcbnew.LoadBoard(in_path)
print(f"Loaded. Zones: {board.GetAreaCount()}, Tracks: {board.GetTracks().GetCount()}")

# Fill zones
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print(f"Zones filled: {board.GetAreaCount()}")

# Check zone fill status
for i in range(board.GetAreaCount()):
    z = board.GetArea(i)
    net = z.GetNet()
    nn = net.GetNetname() if net else "?"
    filled = z.IsFilled()
    print(f"  Zone {i}: {nn}, filled={filled}")

# Try multiple save approaches
out_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed_filled.kicad_pcb"

# Approach 1: board.SetFileName + Save
print("\nApproach 1: SetFileName + Save")
try:
    board.SetFileName(out_path)
    board.Save(out_path)
    print(f"  OK: {os.path.exists(out_path)}")
except Exception as e:
    print(f"  FAIL: {e}")

# Approach 2: SEXPR writer
print("\nApproach 2: Look for SEXPR writer")
for attr in dir(pcbnew):
    if 'writer' in attr.lower() or 'Writer' in attr or 'export' in attr.lower() or 'Export' in attr:
        print(f"  Found: {attr}")

# Approach 3: Try IO_MGR Save
print("\nApproach 3: IO_MGR.Save")
try:
    pi = pcbnew.IO_MGR.GuessPluginFromFileName(out_path)
    print(f"  Plugin: {pi}, type: {type(pi)}")
    pcbnew.IO_MGR.Save(pcbnew.IO_MGR.KICAD_SEXP, out_path, board)
    print(f"  OK: {os.path.exists(out_path)}")
except Exception as e:
    print(f"  FAIL: {e}")

# Approach 4: plugin.Save directly
print("\nApproach 4: plugin.Save")
try:
    pi = pcbnew.IO_MGR.GuessPluginFromFileName(out_path)
    pi.Save(out_path, board)
    print(f"  OK: {os.path.exists(out_path)}")
except Exception as e:
    print(f"  FAIL: {e}")
