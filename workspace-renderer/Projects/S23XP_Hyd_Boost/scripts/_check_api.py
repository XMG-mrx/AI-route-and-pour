"""Check available pcbnew save methods."""
import pcbnew

board = pcbnew.LoadBoard(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb")

# Check board methods
methods = [m for m in dir(board) if 'save' in m.lower() or 'Save' in m]
print(f"Board save methods: {methods}")

# Check Save signature
import inspect
try:
    sig = inspect.signature(board.Save)
    print(f"Save signature: {sig}")
except:
    print("Cannot get Save signature")

# Check SaveBoard
try:
    sig = inspect.signature(pcbnew.SaveBoard)
    print(f"SaveBoard signature: {sig}")
except:
    print("Cannot get SaveBoard signature")

# Try Save with BOARD pointer
print("\nTrying board.Save() with no args...")
try:
    board.Save()
    print("  OK (no args)")
except Exception as e:
    print(f"  FAIL: {e}")

# Check if board has a file path set
print(f"\nboard.GetFileName(): {board.GetFileName()}")
