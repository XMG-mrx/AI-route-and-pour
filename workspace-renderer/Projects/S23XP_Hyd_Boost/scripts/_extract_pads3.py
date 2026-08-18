from pathlib import Path
t = Path(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\01\S23XP_Hyd_Boost.kicad_pcb").read_text(encoding="utf-8")

# Find all pads
import re
results = []
for m in re.finditer(r'\(pad\s+"(\d+)"\s+(\S+)\s+(\S+)\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)', t):
    pnum = m.group(1)
    px, py, prot = float(m.group(4)), float(m.group(5)), float(m.group(6))
    # Find the net within next 300 chars
    segment = t[m.end():m.end()+300]
    net_m = re.search(r'\(net\s+"([^"]+)"', segment)
    pnet = net_m.group(1) if net_m else "???"
    results.append((pnum, px, py, prot, pnet, m.start()))

# Now we need footprint positions. Let's find them.
fps = {}
for m in re.finditer(r'\(footprint\s+"([^"]+)"\s+\(layer\s+"[^"]+"\)\s+\(uuid\s+"[^"]+"\)\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)', t):
    fx, fy, fr = float(m.group(2)), float(m.group(3)), float(m.group(4))
    # Find reference
    ref_m = re.search(r'\(fp_text\s+reference\s+"([^"]+)"', t[m.start():m.start()+1000])
    ref = ref_m.group(1) if ref_m else "???"
    fps[m.start()] = (fx, fy, fr, ref)

# For each pad, find the footprint it belongs to
import math
for pnum, px, py, prot, pnet, ppos in results:
    # Find nearest preceding footprint
    best_fp = None
    best_dist = float('inf')
    for fpos, (fx, fy, fr, ref) in fps.items():
        if fpos < ppos:
            dist = ppos - fpos
            if dist < best_dist:
                best_dist = dist
                best_fp = (fx, fy, fr, ref)
    if best_fp:
        fx, fy, fr, ref = best_fp
        rad = math.radians(fr)
        ca, sa = math.cos(rad), math.sin(rad)
        gx = fx + px*ca - py*sa
        gy = fy + px*sa + py*ca
        print(f"{ref}.{pnum}: ({gx:.4f}, {gy:.4f}) [{pnet}]")
