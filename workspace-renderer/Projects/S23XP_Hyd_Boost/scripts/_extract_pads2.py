import re, math
from pathlib import Path

PCB = Path(r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\01\S23XP_Hyd_Boost.kicad_pcb")
text = PCB.read_text(encoding="utf-8")

pos = 0
while True:
    idx = text.find("(footprint ", pos)
    if idx == -1:
        break
    block_head = text[idx:idx+500]
    at_m = re.search(r"\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)", block_head)
    ref_m = re.search(r'\(fp_text\s+reference\s+"([^"]+)"', block_head)
    if not at_m or not ref_m:
        pos = idx + 1
        continue
    fx, fy, fr = float(at_m.group(1)), float(at_m.group(2)), float(at_m.group(3))
    ref = ref_m.group(1)
    depth = 0
    end = idx
    for i in range(idx, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                end = i
                break
    block = text[idx:end+1]
    rad = math.radians(fr)
    ca, sa = math.cos(rad), math.sin(rad)
    pads = re.findall(
        r'\(pad\s+"(\d+)"\s+\S+\s+\S+\s+\(at\s+([\d.-]+)\s+([\d.-]+)\s+([\d.-]+)\)\s+\(size\s+[\d.]+\s+[\d.]+\)\s+\(layers\s+"[^"]+"\)(?:\s+\(roundrect_rratio\s+[\d.]+\))?\s+\(net\s+"([^"]+)"\)',
        block
    )
    for pnum, px, py, prot, pnet in pads:
        px, py = float(px), float(py)
        gx = fx + px*ca - py*sa
        gy = fy + px*sa + py*ca
        print(f"{ref}.{pnum}: ({gx:.4f}, {gy:.4f}) [{pnet}]")
    pos = end + 1
