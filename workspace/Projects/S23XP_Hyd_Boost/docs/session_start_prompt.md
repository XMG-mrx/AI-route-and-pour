# S23XP_Hyd_Boost — 新 Session 布线对齐提示词

复制下面这段给新 Session：

---

请先不要修改任何文件，只做只读检查，然后输出「布线对齐卡」。

按这个顺序读取：

1. `Projects/S23XP_Hyd_Boost/STATUS.md` 顶部 JSON quick context
2. `USER.md` §0
3. `Projects/S23XP_Hyd_Boost/CLAUDE.md`
4. `Projects/S23XP_Hyd_Boost/STATUS.md` 全文
5. `Projects/S23XP_Hyd_Boost/CHANGELOG.md` 最近 2 条
6. 当前 `Projects/S23XP_Hyd_Boost/S23XP_Hyd_Boost.kicad_pcb` 只读统计：
   - footprints / segments / vias / zones
   - net list + 每个 net 的 pad 数
   - 板框尺寸
6. 工具版本：
   - 当前模型
   - OpenClaw 版本
   - KiCad CLI 版本
   - Python venv 版本

硬性要求：

- 坐标/焊盘位置只能用 `pcbnew.GetPosition()` 生成的快照
- 自定义 sexpr 解析结果只能做可视化，不能作为铺铜/布线几何依据
- 铺铜后必须运行 pad coverage 校验：目标网络的每个 pad 都要 `HitTestFilledArea=true`，除非明确记录为“留给走线”

输出格式固定：

## 布线对齐卡

### 1. 输入状态

- 项目：
- 当前 PCB 状态：
- 板框：
- 网络摘要：

### 2. 已确认需求

- 布线起点：
- 铺铜顺序：
- 线宽/过孔规则：
- 物料口径：
- 网络口径：

### 3. 冲突 / 缺失

- 

### 4. 风险

- 

### 5. 拟执行策略

- Step 1：
- Step 2：
- Step 3：
- Step 4：

### 6. 需要你确认

- 

规则：

- 读不到就写 `UNKNOWN`，不要猜
- 项目文件与 agent 设定冲突时，以项目文件为准，但必须列出来
- 不要移动任何 footprint
- 不要改原理图
- 我回复「开始」之前，禁止写入 `.kicad_pcb`
