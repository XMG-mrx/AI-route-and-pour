"""Quick test: write a .kicad_pcb file from venv Python."""
import os

test_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output\test.kicad_pcb"
content = "(kicad_pcb (version 20260206) (generator \"test\"))\n"

with open(test_path, 'w', encoding='utf-8') as f:
    f.write(content)
    f.flush()

print(f"Written to: {test_path}")
print(f"Exists (Python): {os.path.exists(test_path)}")
print(f"Size (Python): {os.path.getsize(test_path)}")
