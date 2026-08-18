"""Test binary copy - preserves exact bytes."""
import os, shutil

orig = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb"
out1 = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_bin.kicad_pcb"
out2 = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost_shutil.kicad_pcb"

# Binary copy
with open(orig, 'rb') as f:
    data = f.read()
with open(out1, 'wb') as f:
    f.write(data)

# shutil copy
shutil.copy2(orig, out2)

print(f"Original: {os.path.getsize(orig)} bytes")
print(f"Binary copy: {os.path.getsize(out1)} bytes")
print(f"Shutil copy: {os.path.getsize(out2)} bytes")

# Check if bytes match
with open(orig, 'rb') as f:
    orig_data = f.read()
with open(out1, 'rb') as f:
    bin_data = f.read()
with open(out2, 'rb') as f:
    shu_data = f.read()

print(f"Binary match: {orig_data == bin_data}")
print(f"Shutil match: {orig_data == shu_data}")

# Check first 20 bytes
print(f"\nOriginal first 20: {orig_data[:20]}")
print(f"Binary first 20:   {bin_data[:20]}")
