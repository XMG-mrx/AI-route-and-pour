"""Copy original to project root with new name and test."""
import os

orig = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
out = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_test.kicad_pcb"

with open(orig, 'r', encoding='utf-8') as f:
    content = f.read()
with open(out, 'w', encoding='utf-8') as f:
    f.write(content)

print(f"Written: {os.path.getsize(out)} bytes")
