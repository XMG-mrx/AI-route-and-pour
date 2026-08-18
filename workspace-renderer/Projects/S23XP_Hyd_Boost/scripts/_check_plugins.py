"""Find available IO plugins and correct save method."""
import pcbnew

# List all IO_MGR file types
print("IO_MGR file types:")
for attr in dir(pcbnew.IO_MGR):
    if attr.isupper() and not attr.startswith('_'):
        try:
            val = getattr(pcbnew.IO_MGR, attr)
            if isinstance(val, int):
                plugin = pcbnew.IO_MGR.FindPlugin(val)
                print(f"  {attr} = {val}, plugin: {plugin}")
        except:
            pass

# Try to get plugin from loaded board
board = pcbnew.LoadBoard(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb")

# Check if board was loaded with a specific plugin
print(f"\nBoard loaded successfully")
print(f"GetFileName: {board.GetFileName()}")

# Try using SEXPR_IO_MGR directly
print("\nTrying SEXPR_IO_MGR...")
try:
    from pcbnew import SEXPR_IO_MGR
    print(f"  SEXPR_IO_MGR exists: {SEXPR_IO_MGR}")
except:
    print("  SEXPR_IO_MGR not available")

# Try BOARD.Save with plugin from IO_MGR.PluginType
print("\nTrying IO_MGR.GuessPluginFromFileName...")
import os
try:
    pi = pcbnew.IO_MGR.GuessPluginFromFileName(r"test.kicad_pcb")
    print(f"  Guessed plugin: {pi}")
    if pi:
        board.Save(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb", pi)
        print("  Save succeeded!")
except Exception as e:
    print(f"  Error: {e}")

# Check IO_RELEASER
print("\nOther IO classes:")
for attr in dir(pcbnew):
    if 'IO' in attr or 'Plugin' in attr or 'Save' in attr:
        print(f"  {attr}")
