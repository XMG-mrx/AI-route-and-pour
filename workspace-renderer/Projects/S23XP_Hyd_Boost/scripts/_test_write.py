"""Test file write from KiCad Python."""
import os

test_path = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output\test_write.txt"
print(f"Writing to: {test_path}")
print(f"Dir exists: {os.path.exists(os.path.dirname(test_path))}")

with open(test_path, 'w') as f:
    f.write("Hello from KiCad Python!\n")
    f.flush()

print(f"File exists: {os.path.exists(test_path)}")
print(f"File size: {os.path.getsize(test_path)}")

# List output dir
out_dir = r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\output"
print(f"\nFiles in {out_dir}:")
for f in os.listdir(out_dir):
    fp = os.path.join(out_dir, f)
    print(f"  {f} ({os.path.getsize(fp)} bytes)")
