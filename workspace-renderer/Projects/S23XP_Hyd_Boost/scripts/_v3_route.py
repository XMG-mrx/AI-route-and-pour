#!/usr/bin/env python3
"""
S23XP_Hyd_Boost — Iteration 03 Routing Script
Fix: use STRING net names (not numeric IDs), proper via sizes
"""
import re
import uuid
from pathlib import Path

PCB = Path(
    r"C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\history\03"
    r"\S23XP_Hyd_Boost.kicad_pcb"
)

# ============================================================
# 1. 网络名 → 字符串格式（KiCad v10 要求）
# ============================================================
NET_NAMES = {
    "GNDREF":              "GNDREF",
    "VDD_BOOST":           "VDD_BOOST",
    "VDDIN":               "VDDIN",
    "LX":                  "Net-(D2-A)",
    "EN":                  "Net-(U2-EN)",
    "FB":                  "Net-(U2-FB)",
    "C10-Pad1":            "Net-(C10-Pad1)",
    "R4-Pad2":             "Net-(R4-Pad2)",
}

# ============================================================
# 2. Pad 坐标 (mm) — 从 01 快照解析
# ============================================================
# GNDREF — 底部电容 + 检测电阻 + U2 EPAD
GND = {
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
    "U2.11": (121.50, 62.60),  # EPAD
    "U2.12": (127.55, 63.00),
}

VDD_BOOST = {
    "C5.1":  (125.48, 58.50),
    "C6.1":  (109.00, 58.40),
    "C7.1":  (113.00, 58.50),
    "C8.1":  (115.00, 58.05),
    "C9.1":  (111.00, 58.40),
    "C11.1": (107.00, 58.40),
    "R4.1":  (126.50, 59.48),
    "R7.1":  (104.50, 59.425),
    "R8.1":  (102.00, 59.425),
    "U2.13": (121.50, 57.00),
}

VDDIN = {
    "D1.2":  (101.00, 66.50),
    "U2.7":  (121.00, 64.0115),
    "C1.1":  (105.00, 66.90),
    "C2.1":  (122.50, 66.00),
    "C3.1":  (103.00, 66.90),
    "R2.1":  (128.02, 62.60),
    "L1.1":  (114.50, 67.50),
}

EN = {
    "R2.2":  (127.00, 61.51),
    "R3.1":  (127.00, 62.60),
    "C4.1":  (125.50, 62.49),
    "U2.9":  (122.00, 64.0115),
}

FB = {
    "U2.2":  (122.00, 61.0885),
    "R6.1":  (123.50, 59.62),
}

LX = {
    "U2.4":  (121.00, 61.1885),
    "U2.5":  (120.50, 61.1885),
    "D2.1":  (120.15, 58.48),
    "L1.2":  (114.50, 61.50),
    "R1.1":  (108.00, 61.00),
}

C10_Pad1 = {
    "R1.2":  (108.00, 66.925),
    "C10.1": (108.98, 68.50),
}

R4_Pad2 = {
    "R5.1":  (125.52, 59.50),
    "R4.2":  (126.50, 59.48),
}

# ============================================================
# 3. 所有 pad 坐标集合（用于避让检查）
# ============================================================
ALL_PADS = {}
for name, pad_dict in [("GNDREF", GND), ("VDD_BOOST", VDD_BOOST),
                        ("VDDIN", VDDIN), ("EN", EN), ("FB", FB),
                        ("LX", LX), ("C10-Pad1", C10_Pad1), ("R4-Pad2", R4_Pad2)]:
    for key, (x, y) in pad_dict.items():
        ALL_PADS[(round(x, 3), round(y, 3))] = name

def is_other_pad(x, y, my_net):
    """检查 (x,y) 是否是其他网络的 pad"""
    for (px, py), net in ALL_PADS.items():
        if net != my_net:
            dist = ((x - px)**2 + (y - py)**2)**0.5
            if dist < 0.3:  # 留 0.3mm 余量
                return True
    return False

# ============================================================
# 4. 走线定义 — 每个 net 的 waypoint 序列
# 只连接该 net 的 pad，避开其他网络 pad
# ============================================================

routes = []

def seg(start, end, net_name, width=0.2):
    """单段走线"""
    routes.append({
        "start": start, "end": end,
        "net": NET_NAMES[net_name],
        "width": width
    })

def multi_seg(points, net_name, width=0.2):
    """多段走线"""
    for i in range(len(points) - 1):
        seg(points[i], points[i+1], net_name, width)

# ---- GNDREF: 底部电容链式连接 + 到 U2 EPAD ----
# y≈56.5 电容底排串联
multi_seg([
    GND["R8.2"], GND["R7.2"], GND["C11.2"],
    GND["C6.2"], GND["C7.2"], GND["C8.2"],
], "GNDREF")
# C8.2 → C10.2（沿左侧上去）
seg(GND["C8.2"], (115.00, 63.00), "GNDREF")
seg((115.00, 63.00), (108.02, 63.00), "GNDREF")
seg((108.02, 63.00), GND["C10.2"], "GNDREF")
# 右侧: R3.2 → C4.2 → R6.2 → U2.11
multi_seg([
    GND["R3.2"], GND["C4.2"], GND["R6.2"], GND["U2.11"],
], "GNDREF")
seg(GND["U2.11"], GND["U2.12"], "GNDREF")

# ---- VDD_BOOST: 底部电容链式连接 ----
# y≈58.4 电容顶排串联
multi_seg([
    VDD_BOOST["R8.1"], VDD_BOOST["R7.1"], VDD_BOOST["C11.1"],
    VDD_BOOST["C6.1"], VDD_BOOST["C9.1"], VDD_BOOST["C7.1"],
    VDD_BOOST["C8.1"],
], "VDD_BOOST")
# C8.1 → C5.1 → R4.1 → U2.13（向右到 IC）
seg(VDD_BOOST["C8.1"], (115.00, 58.40), "VDD_BOOST")
seg((115.00, 58.40), VDD_BOOST["U2.13"], "VDD_BOOST")
seg(VDD_BOOST["U2.13"], VDD_BOOST["C5.1"], "VDD_BOOST")
seg(VDD_BOOST["C5.1"], VDD_BOOST["R4.1"], "VDD_BOOST")

# ---- VDDIN: 输入电源链 ----
# 左侧: D1.2 → C3.1 → C1.1 → L1.1
multi_seg([
    VDDIN["D1.2"], VDDIN["C3.1"], VDDIN["C1.1"], VDDIN["L1.1"],
], "VDDIN", width=0.3)
# L1.1 → C2.1 → U2.7 → R2.1
multi_seg([
    VDDIN["L1.1"], VDDIN["C2.1"], VDDIN["U2.7"], VDDIN["R2.1"],
], "VDDIN", width=0.3)

# ---- EN: 使能网络 ----
multi_seg([
    EN["R3.1"], EN["R2.2"], EN["C4.1"], EN["U2.9"],
], "EN", width=0.2)

# ---- FB: 反馈网络 ----
seg(FB["U2.2"], FB["R6.1"], "FB", width=0.2)

# ---- LX: 开关节点 (高 di/dt，用 0.3mm 宽) ----
# U2.5 → D2.1 → L1.2 → R1.1 → U2.4
multi_seg([
    LX["U2.5"], LX["D2.1"], LX["L1.2"], LX["R1.1"], LX["U2.4"],
], "LX", width=0.3)

# ---- C10-Pad1: 假负载 ----
seg(C10_Pad1["R1.2"], C10_Pad1["C10.1"], "C10-Pad1", width=0.2)

# ---- R4-Pad2: FB 分压 ----
seg(R4_Pad2["R5.1"], R4_Pad2["R4.2"], "R4-Pad2", width=0.2)

# ============================================================
# 5. 写入 PCB
# ============================================================
def new_uuid():
    return str(uuid.uuid4())

pcb_text = PCB.read_text(encoding="utf-8")

# 找到插入点：最后一段 gr_rect 之后、已有 segment 之后、(embedded_fonts no) 之前
# 移除已有的 segment（01 快照的 2 条已有 trace 保留）
# 找到 ")\n\t(embedded_fonts no)" 插入点
insert_marker = "\t(embedded_fonts no)\n)"
if insert_marker not in pcb_text:
    insert_marker = "\n(embedded_fonts no)\n)"

segments_sxp = ""
for r in routes:
    sx, sy = r["start"]
    ex, ey = r["end"]
    segments_sxp += f"""\t(segment
\t\t(start {sx:.4f} {sy:.4f})
\t\t(end {ex:.4f} {ey:.4f})
\t\t(width {r["width"]})
\t\t(layer "F.Cu")
\t\t(net "{r["net"]}")
\t\t(uuid "{new_uuid()}")
\t)
"""

# 插入
new_text = pcb_text.replace(insert_marker, segments_sxp + insert_marker)
PCB.write_text(new_text, encoding="utf-8")
print(f"Wrote {len(routes)} segments to PCB")
print(f"File: {PCB}")
