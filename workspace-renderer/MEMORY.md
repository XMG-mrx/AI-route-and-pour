# MEMORY.md — PCB Renderer Agent Long-term Memory

## 2026-08-10: 项目初始化 + 首次渲染

### 完成的事
- 写了 sexpr 解析器 (`sexpr_parser.py`) 和渲染器 (`render_pcb.py`)
- 成功渲染 S23XP_Hyd_Boost.kicad_pcb (4层板, 23 footprint, 55 pad, 2 segment)
- Boost 拓扑电路 net 验证全部 PASS

### KiCad sexpr 踩坑记录（极其重要）
1. **sexpr tokenizer 必须匹配 bare atoms** — 只匹配 `(`, `)`, 引号字符串会跳过所有关键字
2. **KiCad 用屏幕坐标 (Y-down)** — 旋转公式必须是 CW: `(x*c+y*s, -x*s+y*c)`，用 CCW 会导致所有纵向器件 pad 位置上下颠倒
3. **pad `(size w h)` 在 footprint 坐标系定义** — shape_angle 直接用 pad angle（绝对值），不是 `pad_angle - fp_angle`
4. **property Reference 的 `(at ...)` 有 `hide yes`** — 坐标经常偏到离谱（8mm+），绝对不能用
5. **fp_text user `${REFERENCE}`** — 这才是可见标签位置，用它来画 refdes
6. **refdes 文字角度** = fp_angle + fp_text 的 local_angle

### 调用模式规则（2026-08-13 用户设定）
- **用户直接调用** → 输出到 `workspace-renderer/Projects/pcb-renderer/output/`
- **主 Agent 调用（子 Agent 模式）** → 必须先问主 Agent 输出路径，不要自行决定

## 用户偏好
- 沟通语言：简体中文
- 风格：简洁直接，不废话，直接给代码
- 用户是刚入职的校招硬件工程师
- 输出 PNG 后必须附上 MEDIA 让他看到
