from pathlib import Path
import re, math

t = Path(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\01\S23XP_Hyd_Boost.kicad_pcb").read_text(encoding="utf-8")

# Find footprint positions with flexible whitespace
fps = {}
for m in re.finditer(r'\(footprint\s+"([^"]+)"', t):
    fpos = m.start()
    fname = m.group(1)
    # Search for (at ...) in next 1000 chars
    seg = t[m.start():m.start()+1000]
    at_m = re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)', seg)
    ref_m = re.search(r'\(fp_text\s+reference\s+"([^"]+)"', seg)
    if at_m and ref_m:
        fx, fy, fr = float(at_m.group(1)), float(at_m.group(2)), float(at_m.group(3))
        ref = ref_m.group(1)
        fps[fpos] = (fx, fy, fr, ref)

print(f"Found {len(fps)} footprints")

# Find all pads
results = []
for m in re.finditer(r'\(pad\s+"(\d+)"\s+(\S+)\s+(\S+)\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)', t):
    ppos = m.start()
    pnum = m.group(1)
    px, py, prot = float(m.group(4)), float(m.group(5)), float(m.group(6))
    # Find net in next 300 chars
    seg = t[m.end():m.end()+300]
    net_m = re.search(r'\(net\s+"([^"]+)"', seg)
    pnet = net_m.group(1) if net_m else "???"
    # Find parent footprint
    best_fp = None
    best_dist = float('inf')
    for fpos, val in fps.items():
        if fpos < ppos:
            d = ppos - fpos
            if d < best_dist:
                best_dist = d
                best_fp = val
    if best_fp:
        fx, fy, fr, ref = best_fp
        rad = math.radians(fr)
        ca, sa = math.cos(rad), math.sin(rad)
        gx = fx + px*ca - py*sa
        gy = fy + px*sa + py*ca
        results.append((ref, pnum, gx, gy, pnet))

for ref, pnum, gx, gy, pnet in sorted(results, key=lambda x: (x[4], x[0], int(x[1]))):
    print(f"{ref}.{pnum}: ({gx:.4f}, {gy:.4f}) [{pnet}]")
