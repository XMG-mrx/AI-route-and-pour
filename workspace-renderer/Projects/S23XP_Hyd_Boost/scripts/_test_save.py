"""Test Save with different argument types."""
import pcbnew, os

pcb = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
out = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_routed.kicad_pcb"

board = pcbnew.LoadBoard(pcb)
print(f"Loaded. GetFileName: {board.GetFileName()}")

# Remove lock file if exists
lock = out + ".lck" if os.path.exists(out + ".lck") else None
if lock:
    os.remove(lock)
    print(f"Removed lock: {lock}")

# Try various Save signatures
tests = [
    ("Save(path, IO_MGR.KICAD_SEXP)", lambda: board.Save(out, pcbnew.IO_MGR.KICAD_SEXP)),
    ("Save(path, IO_PLUGIN)", lambda: board.Save(out, pcbnew.IO_MGR.FindPlugin(pcbnew.IO_MGR.KICAD_SEXP))),
    ("Save(path, None)", lambda: board.Save(out, None)),
]

for name, fn in tests:
    print(f"\nTrying: {name}")
    try:
        fn()
        if os.path.exists(out):
            print(f"  SUCCESS! Size: {os.path.getsize(out)} bytes")
            break
        else:
            print(f"  No error but file not created")
    except TypeError as e:
        print(f"  TypeError: {e}")
    except Exception as e:
        print(f"  Error: {type(e).__name__}: {e}")

# If all fail, try saving to the original path (overwrite)
print("\n\nTrying Save() with board's own filename...")
try:
    board.Save(pcb)
    print(f"  Saved to original path!")
except Exception as e:
    print(f"  Fail: {e}")
