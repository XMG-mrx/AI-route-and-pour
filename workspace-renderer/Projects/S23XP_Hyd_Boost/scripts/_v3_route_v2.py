#!/usr/bin/env python3
"""
S23XP_Hyd_Boost — Iteration 03 v2 Routing Script
Fix route conflicts identified in DRC 03:
1. GNDREF route through R6.2 shorts to R5.2 (FB net)
2. VDDIN crosses EN trace near U2.7/C4.1
3. LX (D2-A) crosses GND chain at y=56.5
4. Unconnected pads: D1.1(VDD_BOOST), R4.1(VDD_BOOST), C1.2/C2.2(GND), FB chain broken
"""
import uuid
from pathlib import Path

PCB = Path(
    r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\03"
    r"\S23XP_Hyd_Boost.kicad_pcb"
)

# ============================================================
# Pad coordinates (mm)
# ============================================================
P = {
    # GNDREF
    "C1.2":  (105.00, 65.00),
    "C2.2":  (122.50, 67.90),
    "C3.2":  (103.00, 65.35),
    "C4.2":  (125.50, 60.94),
    "C6.2":  (109.00, 56.50),
    "C7.2":  (113.00, 56.60),
    "C8.2":  (115.00, 56.50),
    "C10.2": (108.02, 68.50),
    "C11.2": (107.00, 56.50),
    "R3.2":  (127.00, 60.49),
    "R6.2":  (123.50, 58.60),
    "R7.2":  (104.50, 56.50),
    "R8.2":  (102.00, 56.50),
    "U2.11": (121.50, 62.60),
    "U2.12": (127.55, 63.00),
    # VDD_BOOST
    "C5.1":  (125.48, 58.50),
    "C6.1":  (109.00, 58.40),
    "C7.1":  (113.00, 58.50),
    "C8.1":  (115.00, 58.05),
    "C9.1":  (111.00, 58.40),
    "C11.1": (107.00, 58.40),
    "D1.1":  (101.00, 63.20),
    "R4.1":  (126.50, 59.48),
    "R7.1":  (104.50, 59.425),
    "R8.1":  (102.00, 59.425),
    "U2.13": (121.50, 57.00),
    # VDDIN
    "C1.1":  (105.00, 66.90),
    "C2.1":  (122.50, 66.00),
    "C3.1":  (103.00, 66.90),
    "D1.2":  (101.00, 66.50),
    "L1.1":  (114.50, 67.50),
    "R2.1":  (128.02, 62.60),
    "U2.7":  (121.00, 64.0115),
    # EN
    "C4.1":  (125.50, 62.49),
    "R2.2":  (127.00, 61.51),
    "R3.1":  (127.00, 62.60),
    "U2.9":  (122.00, 64.0115),
    # FB (U2-FB): U2.2 → R6.1  (separate net)
    "U2.2":  (122.00, 61.0885),
    "R6.1":  (123.50, 59.62),
    # FB2 (R4-Pad2): R4.2 → R5.2 → C5.2  (separate net)
    "R4.2":  (126.50, 59.48),
    "R5.2":  (125.52, 59.50),
    "C5.2":  (124.52, 58.50),
    # LX (Net-(D2-A))
    "D2.1":  (120.15, 58.48),
    "L1.2":  (114.50, 61.50),
    "R1.1":  (108.00, 61.00),
    "U2.4":  (121.00, 61.1885),
    "U2.5":  (120.50, 61.1885),
    # Net-(C10-Pad1)
    "C10.1": (108.98, 68.50),
    "R1.2":  (108.00, 66.925),
}

# ============================================================
# Strategy for v2:
# GNDREF:
#   - Bottom chain: R8.2→R7.2→C11.2→C6.2→C7.2→C8.2 (y~56.5, keep)
#   - C8.2 → C10.2: go LEFT first (x=102), then UP to y=68.5, avoiding R1.2
#   - C1.2, C2.2, C3.2: connect separately (top-left and top-right)
#   - Right side: R3.2→C4.2→U2.11→U2.12, AVOID R6.2 (too close to FB pads)
# VDD_BOOST:
#   - Bottom chain: R8.1→R7.1→C11.1→C6.1→C9.1→C7.1→C8.1
#   - C8.1→U2.13→C5.1→R4.1
#   - D1.1 needs connection: connect from left end of chain (R8.1 area) going UP
# VDDIN:
#   - Left: D1.2→C3.1→C1.1→L1.1
#   - Right: L1.1→C2.1→U2.7→R2.1
#   - Route U2.7 from ABOVE (y=65) to avoid EN at y=62-64
# EN:
#   - R3.1→R2.2→C4.1→U2.9
# FB (U2-FB): U2.2→R6.1 (direct, short)
# FB2 (R4-Pad2): R4.2→R5.2→C5.2
# LX (Net-(D2-A)):
#   - U2.5→D2.1→L1.2→R1.1→U2.4
#   - Route ABOVE y=60 to avoid GND chain at y=56.5
# C10-Pad1: R1.2→C10.1
# ============================================================

routes = []
def seg(start, end, net_name, width=0.2):
    routes.append({"start": start, "end": end, "net": net_name, "width": width})

def ms(pts, net, w=0.2):
    for i in range(len(pts)-1):
        seg(pts[i], pts[i+1], net, w)

# ===== GNDREF =====
# Bottom chain (y~56.5)
ms([P["R8.2"], P["R7.2"], P["C11.2"], P["C6.2"], P["C7.2"], P["C8.2"]], "GNDREF")

# C8.2 → C10.2: go LEFT to x=100, UP to y=68.5, then RIGHT to C10.2
# This avoids R1.2 (108.0, 66.925) and GND at y=56.5
seg(P["C8.2"], (100.00, 56.50), "GNDREF")
seg((100.00, 56.50), (100.00, 68.50), "GNDREF")
seg((100.00, 68.50), P["C10.2"], "GNDREF")

# Top-left GND: C3.2 → C1.2
ms([P["C3.2"], P["C1.2"]], "GNDREF")

# Top-right GND: C2.2 → U2.12 → U2.11 → C4.2 → R3.2
# Route C2.2 down to U2.12 area
seg(P["C2.2"], P["U2.12"], "GNDREF")
ms([P["U2.12"], P["U2.11"], P["C4.2"], P["R3.2"]], "GNDREF")

# ===== VDD_BOOST =====
# Bottom chain
ms([P["R8.1"], P["R7.1"], P["C11.1"], P["C6.1"], P["C9.1"], P["C7.1"], P["C8.1"]], "VDD_BOOST")

# C8.1 → U2.13 → C5.1 → R4.1
ms([P["C8.1"], P["U2.13"], P["C5.1"], P["R4.1"]], "VDD_BOOST")

# D1.1 connection: from R8.1 area, go UP and LEFT to D1.1
seg(P["R8.1"], (102.00, 61.00), "VDD_BOOST")
seg((102.00, 61.00), P["D1.1"], "VDD_BOOST")

# ===== VDDIN =====
# Left side: D1.2 → C3.1 → C1.1 → L1.1
ms([P["D1.2"], P["C3.1"], P["C1.1"], P["L1.1"]], "VDDIN", w=0.3)

# Right side: L1.1 → C2.1 → route ABOVE U2 to U2.7 → R2.1
# Go from C2.1 to U2.7 via y=65.5 (above EN which is at y=62-64)
ms([P["L1.1"], P["C2.1"]], "VDDIN", w=0.3)
seg(P["C2.1"], (122.50, 65.50), "VDDIN", width=0.3)
seg((122.50, 65.50), (121.00, 65.50), "VDDIN", width=0.3)
seg((121.00, 65.50), P["U2.7"], "VDDIN", width=0.3)
seg(P["U2.7"], P["R2.1"], "VDDIN", width=0.3)

# ===== EN =====
# R3.1 → R2.2 → C4.1 → U2.9
ms([P["R3.1"], P["R2.2"], P["C4.1"], P["U2.9"]], "EN")

# ===== FB (U2-FB): U2.2 → R6.1 =====
seg(P["U2.2"], P["R6.1"], "Net-(U2-FB)")

# ===== FB2 (R4-Pad2): R4.2 → R5.2 → C5.2 =====
ms([P["R4.2"], P["R5.2"], P["C5.2"]], "Net-(R4-Pad2)")

# ===== LX (Net-(D2-A)) =====
# U2.5 → D2.1 → L1.2 → R1.1 → U2.4
# Route ABOVE the GND chain: go from D2.1 UP to y=60, LEFT to L1.2
seg(P["U2.5"], P["D2.1"], "Net-(D2-A)", width=0.3)
seg(P["D2.1"], (120.15, 60.00), "Net-(D2-A)", width=0.3)
seg((120.15, 60.00), (114.50, 60.00), "Net-(D2-A)", width=0.3)
seg((114.50, 60.00), P["L1.2"], "Net-(D2-A)", width=0.3)
seg(P["L1.2"], P["R1.1"], "Net-(D2-A)", width=0.3)
seg(P["R1.1"], P["U2.4"], "Net-(D2-A)", width=0.3)

# ===== Net-(C10-Pad1): R1.2 → C10.1 =====
seg(P["R1.2"], P["C10.1"], "Net-(C10-Pad1)")

# ============================================================
# Write PCB
# ============================================================
pcb_text = PCB.read_text(encoding="utf-8")

# Remove old segments (keep the 2 original ones from 01 snapshot)
# Find segments that we wrote (between the original 2 and embedded_fonts)
# The original file ends with:
# \t(segment ...(Net-(U2-EN))...)
# \t(segment ...(Net-(U2-FB))...)
# \t(embedded_fonts no)\n)

# We need to remove ALL our added segments and re-add
# Strategy: find the last original segment and insert after it
marker = '\t(uuid "bb039545-6765-4061-8fce-9f2f71328e59")\n\t)'
idx = pcb_text.find(marker)
if idx == -1:
    print("ERROR: Could not find insertion marker")
    exit(1)

# Find the end of that segment block
insert_point = pcb_text.find("\n", idx + len(marker))
after_marker = pcb_text[insert_point:]

segments_sxp = ""
for r in routes:
    sx, sy = r["start"]
    ex, ey = r["end"]
    segments_sxp += f"""\n\t(segment
\t\t(start {sx:.4f} {sy:.4f})
\t\t(end {ex:.4f} {ey:.4f})
\t\t(width {r["width"]})
\t\t(layer "F.Cu")
\t\t(net "{r["net"]}")
\t\t(uuid "{uuid.uuid4()}")
\t)"""

new_text = pcb_text[:insert_point] + segments_sxp + after_marker
PCB.write_text(new_text, encoding="utf-8")
print(f"Wrote {len(routes)} segments")
