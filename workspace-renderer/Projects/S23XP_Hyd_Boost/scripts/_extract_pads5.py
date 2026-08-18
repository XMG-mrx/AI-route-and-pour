from pathlib import Path
import re, math

t = Path(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\01\S23XP_Hyd_Boost.kicad_pcb").read_text(encoding="utf-8")

# Debug: check if the pattern matches
m = re.search(r'\(footprint\s+"([^"]+)"', t)
print("Debug match:", m)
if m:
    print("  Full:", repr(m.group(0)))
    print("  Name:", m.group(1))

# Try all matches
all_fps = list(re.finditer(r'\(footprint\s+"([^"]+)"', t))
print(f"Found {len(all_fps)} footprint entries")

# Now let's parse properly
for m in all_fps:
    fpos = m.start()
    seg = t[m.start():m.start()+1500]
    at_m = re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)', seg)
    ref_m = re.search(r'\(fp_text\s+reference\s+"([^"]+)"', seg)
    if at_m:
        fx, fy, fr = float(at_m.group(1)), float(at_m.group(2)), float(at_m.group(3))
        ref = ref_m.group(1) if ref_m else "???"
        # Find pads in this segment
        for pm in re.finditer(r'\(pad\s+"(\d+)"\s+\S+\s+\S+\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)', seg):
            pnum = pm.group(1)
            px, py, prot = float(pm.group(2)), float(pm.group(3)), float(pm.group(4))
            # Find net
            pseg = seg[pm.end():pm.end()+300]
            net_m = re.search(r'\(net\s+"([^"]+)"', pseg)
            pnet = net_m.group(1) if net_m else "???"
            rad = math.radians(fr)
            ca, sa = math.cos(rad), math.sin(rad)
            gx = fx + px*ca - py*sa
            gy = fy + px*sa + py*ca
            print(f"{ref}.{pnum}: ({gx:.4f}, {gy:.4f}) [{pnet}]")
