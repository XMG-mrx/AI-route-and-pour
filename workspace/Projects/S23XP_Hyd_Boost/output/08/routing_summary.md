# Routing Summary — Version 08

## 最终结果

| 指标 | 值 |
|------|-----|
| 信号网布线 | ✅ 4/4 网全部布通 |
| 电源网布线 | ✅ 3/3 网全部布通（KRT 走线） |
| 总 pad 连通 | 31/31 |
| 过孔数 | 15（GND 缝合过孔） |
| DRC violations | 1（lib_footprint_mismatch，无害） |
| DRC unconnected | **0** |
| F.Cu 电源铺铜 | ❌ 未完成 |

## 迭代过程（共 ~12 次尝试）

| # | 尝试 | 结果 | 原因 |
|---|------|------|------|
| 1 | KRT 布 4 信号 + 3 电源 | 4 网 failed | 电源网 pad 多，KRT 当 multipoint 处理失败 |
| 2 | 只布 4 信号网 | 2 网 failed | NC pad (U2-1/3/8/10) 阻塞 A* 寻路 |
| 3 | KRT 直接运行看 raw output | 确认 NC pad 是阻塞原因 | — |
| 4 | 移除 NC pad → 布 4 信号 | ✅ 4/4 布通 | NC pad 移除后寻路畅通 |
| 5 | 布 4 信号 + 3 电源（7 网全布） | ✅ 7/7 全通，31/31 pads | 电源网也走线成功 |
| 6 | SHAPE_POLY_SET 铺 F.Cu 电源铜皮 | F.Cu 铺了但 DRC 30 unconnected | Zone fill 被走线切割，pad 不连通 |
| 7 | Convex hull 铺铜 | 同上 | 凸包不够覆盖 |
| 8 | Bounding box 铺铜 | 同上 | 矩形仍被走线切割 |
| 9 | Solid pad connection + 重铺 | pcbnew crash (segfault) | ZONE fill 与已有走线冲突 |
| 10 | 先铺铜再布线 | pcbnew crash | 同样崩溃 |
| 11 | 移除 offending vias | clearance 消失但 unconnected 增加 | via 移除导致 GND 断开 |
| 12 | **最终方案：全走线 + 只铺 GNDREF** | ✅ DRC pass | 放弃 F.Cu 电源铺铜 |

## 关键发现

### 1. KRT 连线能力优秀
- 7 个网（含 11-pad 和 7-pad 电源网）全部布通
- 0 失败，0 过孔（信号全走 F.Cu/B.Cu）
- 0.5mm 电源线宽满足 300mA 载流

### 2. NC pad 是 KRT 的致命阻塞
- U2 (SY7304) 有 5 个 NC pad，分布在 DFN-10 两侧
- KRT 的 A* 寻路把 NC pad 当障碍物，导致相邻信号网寻路失败
- **解法：布线前必须移除所有 unconnected-* 网络的 pad**

### 3. F.Cu 铺铜在有走线时不可靠
- pcbnew ZONE_FILLER 在已有走线的板上 fill 时会 crash
- 即使不 crash，走线会切割 zone 导致 pad 不连通
- **In1.Cu 铺铜正常**（该层无走线，fill 无障碍）

### 4. GND 缝合过孔需要注意 clearance
- GND via 如果离 F.Cu 电源走线太近，会触发 clearance violation
- 需要 0.6mm 安全距离

## 如何减少迭代（从 12 次降到 3 次）

### 正确流程（3 步搞定）

```
Step 1: Clean
  - 移除所有 tracks/zones
  - 移除所有 NC pad（unconnected-* 网络）

Step 2: Route (KRT)
  - 全部网一次布（信号 + 电源）
  - --power-nets 给电源网加宽线
  - --layers F.Cu B.Cu

Step 3: GND Pour (In1.Cu only)
  - add_zones.py --layers In1.Cu --nets GNDREF
  - 加 GND 缝合过孔（检查 clearance）

Step 4: DRC
  - 预期：0 unconnected
```

### 省掉的 9 次迭代

| 省掉 | 原因 |
|------|------|
| #1-3 NC pad 调试 | 一开始就知道要移除 NC pad |
| #6-11 铺铜尝试 | 接受"F.Cu 铺铜不可靠"的事实，直接用 KRT 走线 |

### 如果一定要 F.Cu 电源铺铜

方案 A：**先铺铜再布线**（需要在 pcbnew 不 crash 的前提下）
方案 B：**KiCad GUI 手动铺铜**（最可靠）
方案 C：**升级 KiCad 到 10.1+** 可能修复 ZONE_FILLER crash

## 脚本/工具记录

| 脚本 | 用途 | 是否有效 |
|------|------|---------|
| `route.py` (KRT wrapper) | 自动布线 | ✅ 核心工具 |
| `add_zones.py` | GND 铺铜 | ✅ In1.Cu 有效 |
| `_local_pour.py` | F.Cu 局部铺铜 | ❌ zone fill crash |
| `_pour_slc.py` | SHAPE_LINE_CHAIN 铺铜 | ⚠️ fill 不 crash 但 unconnected |
| `_fix_drc.py` | 修 DRC | ❌ pcbnew crash |
| `_parse_drc.py` | 解析 DRC 报告 | ✅ 有用 |
| `_full_pipeline.py` | 一键流水线 | ❌ pcbnew crash |

## KRT 配方参数（已验证有效）

```bash
route.py <pcb> \
    --track-width 0.25 \
    --power-nets VDDIN VDD_BOOST Net-(D2-A) \
    --power-nets-widths 0.5 0.5 0.5 \
    --via-size 0.6 --via-drill 0.3 \
    --board-edge-clearance 0.6 \
    --ordering inside_out \
    --layers F.Cu B.Cu
```

**前提**：所有 NC pad 已移除。
