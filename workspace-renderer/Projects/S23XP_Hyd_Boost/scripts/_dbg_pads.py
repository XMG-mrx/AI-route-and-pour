from pathlib import Path
import re

t = Path(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\01\S23XP_Hyd_Boost.kicad_pcb").read_text(encoding="utf-8")

# Find first pad
idx = t.find("(pad ")
print("First pad at:", idx)
print(repr(t[idx:idx+250]))

# Try simpler pattern
m = re.search(r'\(pad\s+"(\d+)"\s+\S+\s+\S+\s+\(at\s+', t)
print("Simple match:", m)
if m:
    print("  Matched:", repr(t[m.start():m.end()]))
