"""Minimal test: add one segment to original PCB and check if kicad-cli can read it."""
import os, uuid

orig = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
out = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output\test_minimal.kicad_pcb"

with open(orig, 'r', encoding='utf-8') as f:
    content = f.read()

# Add one simple segment before the last ')'
last = content.rfind(')')
segment = f'\n\t(segment (start 80.0 55.0) (end 81.0 55.0) (width 0.5) (layer "F.Cu") (net 1) (tstamp "{uuid.uuid4()}"))\n'
final = content[:last] + segment + content[last:]

with open(out, 'w', encoding='utf-8') as f:
    f.write(final)
    f.flush()

sz = os.path.getsize(out)
print(f"Written: {sz} bytes (original: {os.path.getsize(orig)} bytes)")

# Also try: just copy the original
out2 = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output\test_copy.kicad_pcb"
with open(orig, 'r', encoding='utf-8') as f:
    orig_content = f.read()
with open(out2, 'w', encoding='utf-8') as f:
    f.write(orig_content)
print(f"Copy: {os.path.getsize(out2)} bytes")
