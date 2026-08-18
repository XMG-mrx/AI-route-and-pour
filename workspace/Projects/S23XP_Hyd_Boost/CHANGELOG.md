# S23XP_Hyd_Boost — 版本变更日志

> 每次迭代必须记录。格式：版本号 + 日期 + 改了什么 + 回退来源（如有）
>
> 版本号是树状路径：每迭代一次追加 `.XX`，回退后新分支后缀递增不复用旧号。

---

## 回退类型说明

| 回退类型 | 操作 | 示例 |
|----------|------|------|
| **回退一步** | 末位+1，回退到父节点 | `01.01.01.01` → `01.01.01.02` |
| **回退到中间步骤** | 中间某层+1，回退到某个祖先 | `01.01.01.03.02` → 回退到 `01.01` → `01.02.01` |
| **推倒重来** | 根号+1，回到项目根 | `01.*` → `02` |

---

## 变更记录模板

<!--
## <版本号> | <日期>

- **变更**：<做了什么>
- **回退类型**：<无 / 回退一步 / 回退到中间步骤 / 推倒重来>
- **回退自**：<如果回退，写回退前的版本号>
- **回退到**：<回退到的祖先节点版本号>
- **回退原因**：<为什么回退>

示例：

## 01.01.01.01 | 2026-08-07
- **变更**：首次布局尝试
- **回退类型**：无

## 01.01.01.02 | 2026-08-07
- **变更**：调整元件位置
- **回退类型**：回退一步
- **回退自**：01.01.01.01
- **回退到**：01.01.01
- **回退原因**：布局方案不合理

## 01.02.01 | 2026-08-07
- **变更**：换一种布局思路
- **回退类型**：回退到中间步骤
- **回退自**：01.01.01.03.02
- **回退到**：01.01
- **回退原因**：01.01.01 整条路走偏了

## 02 | 2026-08-08
- **变更**：推倒重来，全新方案
- **回退类型**：推倒重来
- **回退自**：01.03.02
- **回退到**：根
- **回退原因**：01 整条路都不行
-->

## 09 | 2026-08-17

- **变更**：布线前需求对齐与策略确定（未改 PCB）
  - 起点：从当前 root 的 0 布线状态开始，不基于 history/08
  - 顺序：先铺非 GND 网络铜（VDDIN / VDD_BOOST / Net-(D2-A) / U2 相关 pin）→ 再走线 → 最后铺 GNDREF
  - 规则：信号 0.25mm；电源 0.5mm；via 0.6mm/drill 0.3mm；板边 clearance 0.6mm
  - 物料口径：以当前 sch/pcb 为准，修正 CLAUDE 中 D2 = MBR230LSFT1G、L1 = 10uH、R1 = 1.8Ω
  - 网络口径：以当前 sch/pcb 为准，Net-(D2-A) 按 5 pads 处理
  - 执行元数据：agent=`pcb-manager`，model=`sophnet/kimi-k3`，OpenClaw=`2026.7.1-2`，KiCad=`10.0.5`，Python venv=`3.11.5`（与 TOOLS.md 要求 3.12 不一致）
  - 快照：`output/09/pre_route_snapshot.json|md`
- **回退类型**：无

## 09.03 | 2026-08-18

- **变更**：按修复后的工作流重新铺非 GND 铜（不布线）
  - 回退到 `history/09`，推翻 `09.02` 错误坐标铜皮
  - 坐标源改为 `pcbnew.GetPosition()`，不再使用自定义 sexpr 几何快照
  - `Net-(D2-A)` 覆盖 R1.1/L1.2/U2-LX/D2.2：28.081 mm²
  - `VDDIN` 改为一块连续铜皮：56.738 mm²
  - `VDD_BOOST` 只铺输出电容/D2/R7/R8，C5/R4/D1 留走线：12.138 mm²
  - 未移动 footprint，未新增 segments/vias
  - 覆盖校验：通过（允许未铺 C5.1/R4.1/D1.1）
  - DRC：1 warning（lib_footprint_mismatch），26 unconnected（未布线阶段预期）
  - 执行元数据：agent=`pcb-manager`，model=`sophnet/kimi-k3`，OpenClaw=`2026.7.1-2`，KiCad=`10.0.5`，Python venv=`3.11.5`
  - 脚本：`scripts/pour_non_gnd_09_03.py`
  - 产出：`output/09.03/pour_coverage.json`，`output/09.03/drc_non_gnd_pour.json`，渲染输出到 `output/09.03/render_non_gnd_pour/`
- **回退类型**：回退一步
- **回退自**：09.02
- **回退到**：09
- **快照**：`history/09.03/`

## 09.02 | 2026-08-17

- **变更**：重新铺非 GND 铜（不布线）
  - 回退到 `history/09`，推翻 `09.01` 的粗铺铜
  - `Net-(D2-A)` 收窄为紧凑开关节点铜：32.939 mm²
  - `VDD_BOOST` 收回 FB 区前：37.057 mm²
  - `VDDIN` 拆成左主岛 + 右侧 C2/U2-IN 小岛：81.618 + 13.378 mm²
  - 未移动 footprint，未新增 segments/vias
  - DRC：1 warning（lib_footprint_mismatch），28 unconnected（未布线阶段预期）
  - 执行元数据：agent=`pcb-manager`，model=`sophnet/kimi-k3`，OpenClaw=`2026.7.1-2`，KiCad=`10.0.5`，Python venv=`3.11.5`
  - 脚本：`scripts/pour_non_gnd_09_02.py`
  - 产出：`output/09.02/drc_non_gnd_pour.json`，渲染输出到 `output/09.02/render_non_gnd_pour/`
- **回退类型**：回退一步
- **回退自**：09.01
- **回退到**：09
- **快照**：`history/09.02/`
- **复盘**：09.02 不能作为布线基础。根因是执行前快照使用自定义 sexpr 坐标变换，KiCad 屏幕坐标系下旋转符号处理错误；rot=±90 的 footprint pad 坐标被镜像，R1/L1/C2/R7/R8 坐标不可信。后续必须用 `pcbnew.GetPosition()` 生成坐标快照。
- **工作流修复**：新增 `scripts/pcb_snapshot_pcbnew.py` 与 `scripts/verify_pour_coverage.py`；铺铜后必须做 pad coverage 校验。旧自定义快照 `output/09/pre_route_snapshot.json|md` 标记为 INVALID，权威快照为 `output/09/pre_route_snapshot.pcbnew.json`。

## 09.01 | 2026-08-17

- **变更**：执行非 GND 铺铜（不布线）
  - 先回滚一次失败的 zone 写入到 `history/09`，再改用 `SHAPE_LINE_CHAIN` 成功写入
  - F.Cu 铺 3 块非 GND 铜：VDDIN / VDD_BOOST / Net-(D2-A)
  - 未移动任何 footprint，未新增 segments/vias
  - DRC：1 warning（lib_footprint_mismatch），29 unconnected（未布线阶段预期）
  - 执行元数据：agent=`pcb-manager`，model=`sophnet/kimi-k3`，OpenClaw=`2026.7.1-2`，KiCad=`10.0.5`，Python venv=`3.11.5`
  - 脚本：`scripts/pour_non_gnd_09.py`
  - 产出：`output/09/drc_non_gnd_pour.json`，渲染输出到 `output/09/render_non_gnd_pour_v2/`
  - 渲染修正：renderer v1 未递归解析 `filled_polygon/pts/xy`，导致只画 pad；已修正并重新渲染
- **回退类型**：无
- **快照**：`history/09.01/`

## 08 | 2026-08-13

- **变更**：KRT 自动布线全流程验证
  - 清理 NC pad（U2 pin 1/3/6/8/10）消除 KRT 寻路阻塞
  - KRT route 全部 7 网（4 信号 + 3 电源），31/31 pads 布通，0 失败，0 过孔
  - GNDREF In1.Cu 整层铺铜 + 15 个缝合过孔
  - DRC：0 unconnected，1 violation（lib_footprint_mismatch 无害）
  - **铺铜未完成**：F.Cu 局部电源铺铜因 zone fill 导致 clearance/unconnected 问题未解决
  - **连线效果优秀**：KRT 走线策略可作为标准工作流
- **回退类型**：无
- **产出**：`_routed.kicad_pcb` + `output/08/` 渲染图 + DRC 报告

## 02 | 2026-08-11

- **变更**：首次布线 + 铺铜迭代（基于用户布局）
  - VDDIN / VDD_BOOST / Net-(D2-A) 铺铜
  - LX (pin 4/5) / IN (pin 7) / EPAD (pin 11) 铺铜
  - FB / EN 细走线
  - GNDREF 内层铺铜 + 缝合过孔
  - 产出：SVG 渲染 + DRC 报告 + board_stats
- **回退类型**：无（首次尝试）
