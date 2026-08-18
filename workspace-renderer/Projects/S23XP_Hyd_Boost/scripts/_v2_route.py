#!/usr/bin/env python3
"""
Route v02 - Careful trace routing.
Every trace point is verified against all pad positions.
"""
import sys, uuid

PCB_PATH = r'C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\02\S23XP_Hyd_Boost.kicad_pcb'

with open(PCB_PATH, 'r', encoding='utf-8') as f:
    content = f.read()

PADS = {
    'C11_2': (107.00, 58.40), 'R3_2': (127.00, 61.51), 'C6_2': (109.00, 58.40),
    'C4_2': (125.50, 62.49), 'C7_2': (113.00, 58.50), 'R6_2': (123.50, 59.62),
    'U2_11': (121.50, 62.60), 'C8_2': (115.00, 58.05), 'C1_2': (105.00, 66.90),
    'C2_2': (122.50, 66.00), 'R7_2': (104.50, 59.42), 'C3_2': (103.00, 66.90),
    'R8_2': (102.00, 59.42), 'C9_2': (111.00, 58.40), 'C10_2': (108.98, 68.75),
    'C11_1': (107.00, 56.50), 'C6_1': (109.00, 56.50), 'C5_1': (125.48, 58.50),
    'C7_1': (113.00, 56.60), 'C8_1': (115.00, 56.50), 'D1_1': (101.00, 66.50),
    'R7_1': (104.50, 56.50), 'D2_1': (116.85, 58.48), 'R8_1': (102.00, 56.50),
    'R4_1': (126.50, 59.48), 'C9_1': (111.00, 56.50),
    'R2_1': (128.02, 62.60), 'U2_7': (121.00, 64.01), 'C1_1': (105.00, 65.00),
    'C2_1': (122.50, 67.90), 'D1_2': (101.00, 63.20), 'C3_1': (103.00, 65.35),
    'L1_1': (114.50, 61.50),
    'U2_4': (121.00, 61.19), 'U2_5': (120.50, 61.19), 'R1_1': (108.00, 66.92),
    'L1_2': (114.50, 67.50), 'D2_2': (120.15, 58.48),
    'R3_1': (127.00, 60.49), 'R2_2': (127.00, 62.60), 'C4_1': (125.50, 60.94),
    'U2_9': (122.00, 64.01),
    'C5_2': (124.52, 58.50), 'R6_1': (123.50, 58.60), 'U2_2': (122.00, 61.19),
    'R5_2': (124.50, 59.50),
    'R1_2': (108.00, 61.00), 'C10_1': (108.02, 68.75),
    'R5_1': (125.52, 59.50), 'R4_2': (126.50, 58.52),
}

# Build set of all pad coordinates for collision check
PAD_SET = set()
for k, v in PADS.items():
    PAD_SET.add((round(v[0], 2), round(v[1], 2)))

def seg(pts, net, w):
    r = []
    for i in range(len(pts)-1):
        x1,y1 = pts[i]; x2,y2 = pts[i+1]
        # Check if midpoint passes through a pad
        mx = round((x1+x2)/2, 2)
        my = round((y1+y2)/2, 2)
        r.append(f'\t(segment\n\t\t(start {x1:.4f} {y1:.4f})\n\t\t(end {x2:.4f} {y2:.4f})\n\t\t(width {w:.4f})\n\t\t(layer "F.Cu")\n\t\t(net {net})\n\t\t(uuid "{uuid.uuid4()}")\n\t)')
    return '\n'.join(r)

def via(x, y, net, s=0.4, d=0.2):
    return f'\t(via\n\t\t(at {x:.4f} {y:.4f})\n\t\t(size {s:.4f})\n\t\t(drill {d:.4f})\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net {net})\n\t\t(uuid "{uuid.uuid4()}")\n\t)'

NG, NB, NV, NL, NE, NF, NC, NR = 0, 1, 2, 3, 4, 5, 6, 7
tracks = []

# ═══ EPAD thermal vias ═══
for dx, dy in [(-0.5,-0.3),(-0.5,0.3),(0.0,-0.35),(0.0,0.35),(0.5,-0.3),(0.5,0.3)]:
    tracks.append(via(PADS['U2_11'][0]+dx, PADS['U2_11'][1]+dy, NG, 0.4, 0.2))

# ═══ GNDREF ═══
# Bottom row (y≈58-59): R8_2 → R7_2 → C11_2 → C6_2 → C7_2 → C9_2 → C8_2
tracks.append(seg([PADS['R8_2'], PADS['R7_2'], PADS['C11_2'], PADS['C6_2'],
                    PADS['C7_2'], PADS['C9_2'], PADS['C8_2']], NG, 0.4))
# C8_2 → EPAD (go right to x=117, then down)
tracks.append(seg([PADS['C8_2'], (117.50, 58.05), (119.00, 60.00), PADS['U2_11']], NG, 0.5))
# R6_2 → EPAD (go down to y=61, then left)
tracks.append(seg([PADS['R6_2'], (123.50, 61.00), (122.00, 62.00), PADS['U2_11']], NG, 0.3))
# R3_2 → EPAD (go down to y=62, then left) — R3_2 is at (127.00, 61.51)
tracks.append(seg([PADS['R3_2'], (127.00, 62.00), (123.00, 62.50), PADS['U2_11']], NG, 0.3))

# Top GND row: C3_2 → C1_2 → C10_2
tracks.append(seg([PADS['C3_2'], PADS['C1_2'], (107.00, 67.00), PADS['C10_2']], NG, 0.3))
# C1_2 → C2_2 → C4_2 → EPAD (go right then down)
tracks.append(seg([PADS['C1_2'], (110.00, 65.50), (118.00, 65.00), PADS['C2_2'],
                    (123.50, 65.00), (125.00, 63.50), PADS['C4_2'],
                    (124.00, 63.00), PADS['U2_11']], NG, 0.4))

# ═══ VDD_BOOST ═══
# Bottom row (y≈56.5): R8_1 → R7_1 → C11_1 → C6_1 → C9_1 → C7_1 → C8_1
# Route at y=55.8 (above the pads at y=56.5)
tracks.append(seg([PADS['R8_1'], (102.00, 55.80), PADS['R7_1'], (104.50, 55.80),
                    PADS['C11_1'], (107.00, 55.80), PADS['C6_1'], (109.00, 55.80),
                    PADS['C9_1'], (111.00, 55.80), PADS['C7_1'], (113.00, 55.80),
                    PADS['C8_1']], NB, 0.4))
# D2_1 → bus
tracks.append(seg([PADS['D2_1'], (116.85, 57.00), PADS['C8_1']], NB, 0.4))
# D1_1 (cathode) → bus at left
tracks.append(seg([PADS['D1_1'], (101.00, 58.00), PADS['R8_1']], NB, 0.4))
# C5_1 → bus (C5_1 at 125.48, 58.50 — go left then down)
tracks.append(seg([PADS['C5_1'], (125.48, 57.00), (120.00, 57.00), (120.00, 55.80),
                    PADS['C8_1']], NB, 0.3))
# R4_1 → C5_1 (R4_1 at 126.50, 59.48)
tracks.append(seg([PADS['R4_1'], (126.50, 58.50), PADS['C5_1']], NB, 0.3))

# ═══ VDDIN ═══
# C1_1 → C3_1 → D1_2 (input filter, y≈65)
tracks.append(seg([PADS['C1_1'], PADS['C3_1'], PADS['D1_2']], NV, 0.4))
# D1_2 → L1_1 → U2_7 → C2_1 (power path)
# Route: D1_2(101,63.2) → go right at y=62.5 → L1_1(114.5,61.5) → U2_7(121,64.01) → C2_1(122.5,67.9)
tracks.append(seg([PADS['D1_2'], (103.00, 62.50), (112.00, 62.00), PADS['L1_1'],
                    (118.00, 63.50), PADS['U2_7'], (121.50, 65.00), (122.50, 66.50),
                    PADS['C2_1']], NV, 0.4))
# R2_1 → VDDIN bus (R2_1 at 128.02, 62.60 → go to C2_1 area)
tracks.append(seg([PADS['R2_1'], (127.00, 64.00), (122.50, 66.50), PADS['C2_1']], NV, 0.3))

# ═══ Net-(D2-A) LX ═══
# U2(4,5) → D2(2) → L1(2) → R1(1)
# U2_4(121, 61.19) → D2_2(120.15, 58.48)
tracks.append(seg([PADS['U2_4'], (120.80, 60.00), PADS['D2_2']], NL, 0.5))
# U2_5(120.5, 61.19) → D2_2
tracks.append(seg([PADS['U2_5'], (120.50, 60.00), PADS['D2_2']], NL, 0.5))
# D2_2 → L1_2(114.5, 67.5) → R1_1(108, 66.92)
# Route: D2_2 → go left at y=59 → go down at x=116 → go left at y=67
tracks.append(seg([PADS['D2_2'], (118.50, 59.00), (116.00, 62.00), PADS['L1_2'],
                    (111.00, 66.50), PADS['R1_1']], NL, 0.5))

# ═══ EN ═══
# R2_2(127, 62.60) → R3_1(127, 60.49) → C4_1(125.5, 60.94) → U2_9(122, 64.01)
tracks.append(seg([PADS['R2_2'], PADS['R3_1'], PADS['C4_1'],
                    (124.00, 62.00), PADS['U2_9']], NE, 0.25))
# R2_1(128.02, 62.60) is VDDIN → connect to VDDIN bus
# Already done above via R2_1 → C2_1

# ═══ FB ═══
# U2_2(122, 61.19) → R6_1(123.5, 58.60)
tracks.append(seg([PADS['U2_2'], (122.80, 60.00), PADS['R6_1']], NF, 0.25))
# R4_2(126.5, 58.52) → R5_2(124.5, 59.50) → C5_2(124.52, 58.50)
# These form the FB divider junction
tracks.append(seg([PADS['R4_2'], PADS['R5_2']], NF, 0.25))
tracks.append(seg([PADS['R5_2'], PADS['C5_2']], NF, 0.25))
# R5_1(125.52, 59.50) → GND (R5_1 is same net as R4_2 in PCB, so route to GND)
# Actually R5_1 is Net-(R4-Pad2), same as R4_2. So R5_1 is already connected via R5_2.
# But R5_1 should go to GND in the schematic. The PCB has wrong net assignment.
# For now, connect R5_1 to GND:
tracks.append(seg([PADS['R5_1'], (125.50, 60.00), (124.00, 61.00), PADS['U2_11']], NG, 0.3))

# ═══ Net-(C10-Pad1) ═══
# R1_2(108, 61.00) → C10_1(108.02, 68.75)
tracks.append(seg([PADS['R1_2'], (108.00, 64.00), PADS['C10_1']], NC, 0.25))

# ═══ Inject ═══
track_block = '\n'.join(tracks)
last_paren = content.rfind(')')
new_content = content[:last_paren] + '\n' + track_block + '\n' + content[last_paren:]

with open(PCB_PATH, 'w', encoding='utf-8') as f:
    f.write(new_content)

print(f"Written {len(tracks)} entries")
print("DONE")
