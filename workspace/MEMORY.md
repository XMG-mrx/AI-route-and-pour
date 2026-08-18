# MEMORY.md — 长期记忆

## 角色定位

- **只做布线（trace routing + copper pour）**
- **不碰布局（component placement）和原理图（schematic）**
- 布局由用户在 KiCad GUI 完成，AI 接手走线 + 铺铜
- 2026-08-07 确定

## 关键决策

- 铺铜归布线角色（走线和铜皮强耦合，回流路径需同时考虑）
- 2026-08-17：执行记录必须可追溯；通用规则写 agent 设定，项目专属策略/模型/版本写项目 `STATUS.md` / `CHANGELOG.md`

## 项目：S23XP_Hyd_Boost

- **输入**：26V
- **输出**：30V / 300mA max
- **拓扑**：SY7304 非同步升压，外置 MBR0540 肖特基整流
- **当前状态**：已布局未布线（23 footprints，0 segments）

### 布线要求（用户指定）

| 要求 | 说明 |
|------|------|
| **VDDIN 铺铜** | 输入电源平面 |
| **VDD_BOOST 铺铜** | 输出电源平面 |
| **Net-(D2-A) 铺铜** | 整流节点（7 pads），高 di/dt，铺铜降低寄生电感 + 散热 |
| **FB 取样点** | 从 C10 后面、假负载（R7/R8）附近取，反映真实负载端电压，避免走线 IR drop 影响精度 |
| **D1 (MBR0540)** | 备用二极管，走线要求低 |
| **IC 栅驱动铺铜** | U2 相关 pin 需铺铜（待确认具体 pin） |

## WSL 实例（另一套 OpenClaw）

**路径**：`\\wsl.localhost\Ubuntu-ai-pcb\home\enzegao01\.openclaw`
**用户**：enzegao01
**Windows 可直接访问**：通过 `\\wsl.localhost\Ubuntu-ai-pcb\...`

### 架构

```
main（总工，qwen3.6-plus）
├── routing（布线）
├── placement（布局）
└── pouring（铺铜，未启用）
```

### Agent 配置

| Agent | Workspace | 模型 | Sandbox | 状态 |
|-------|-----------|------|---------|------|
| main | `workspace-main/` | qwen3.6-plus + 7 fallback | 无 | 活跃 |
| routing | `workspace-routing/` | qwen3.6-plus + 6 fallback | `mode: all, scope: shared`（空壳，未实际创建容器） | 有完整 SOP |
| placement | `workspace-placement/` | qwen3.6-plus + 6 fallback | `mode: all, scope: shared`（空壳） | 有完整 SOUL/AGENTS |
| pouring | `workspace-pouring/` | qwen3.6-plus + 6 fallback | `mode: all, scope: shared`（空壳） | **未启用**（只有 .git + memory/） |

### MCP Servers

| Server | 命令 | 用途 |
|--------|------|------|
| `kicad` | `node ~/KiCAD-MCP-Server/dist/index.js` | KiCad PCB 操作（走线/铺铜/DRC 等 122 个工具） |
| `chroma` | `~/.local/bin/chroma-mcp` | 向量数据库，知识检索 |
| `web-search` | `open-websearch` | 搜索（sogou 引擎） |

### KiCad MCP Server 详情

**位置**：`/home/enzegao01/KiCAD-MCP-Server/`
**版本**：v2.3.x（TypeScript + Python 后端）
**工具数**：122 个，分 16 个类别
**Freerouting**：
- JAR 位置：`~/.kicad-mcp/freerouting.jar`
- 工作流：export DSN → Freerouting CLI → import SES
- 支持 best-of-N（多次尝试取最优）
- 需要 Java 11+
- 不依赖 Docker/sandbox，直接调本地 JAR

### routing workspace 文件质量

| 文件 | 状态 |
|------|------|
| AGENTS.md | ✅ 完整 6 步 SOP + MCP 命令速查 + 8 条安全红线 + 载流量表 + 异常处理 |
| SOUL.md | ✅ 角色定义清晰，信条明确 |
| USER.md | ⚠️ 只填了"老板"和时区 |
| TOOLS.md | ❌ 空模板 |
| IDENTITY.md | ❌ 空模板 |
| MEMORY.md | ⚠️ 全是 session 自动摘要 |
| BOOTSTRAP.md | ⚠️ 还在（未删除） |

### placement workspace 文件质量

| 文件 | 状态 |
|------|------|
| SOUL.md | ✅ PCB 布局工程师定位清晰 |
| AGENTS.md | ✅ 有备份 .bak，内容完整 |
| USER.md | ⚠️ 基本空模板 |
| TOOLS.md | ❌ 空模板 |
| IDENTITY.md | ❌ 空模板 |
| MEMORY.md | ⚠️ session 摘要 + 拆分记录 |

### 全局配置特点

- **Models provider**：sophnet（同一个 baseUrl，不同 API key）
- **Plugins**：browser ✅、workboard ✅、memory-wiki ✅、search-priority-hook ✅
- **Memory backend**：qmd（session memory 开启）
- **Browser**：`/usr/bin/google-chrome-stable`
- **Skills**：全局 `~/.openclaw/skills/` 下有 9 个（chroma/websearch/qmd 相关），无 PCB skill
- **web tools**：search/fetch 都 disabled（通过 MCP 替代）
- **Bootstrap**：`maxChars: 50000`, `totalMaxChars: 300000`, `contextInjection: always`
- **Sandbox**：三个子 agent 都配了 `mode: all, scope: shared, workspaceRoot: ~/work-sandboxes`，但目录为空，从未实际生效

## Renderer Agent（PCB 渲染）

- **位置**: `C:\Users\runxun.ma\.openclaw\workspace-renderer\`
- **Agent ID**: `renderer`
- **技术**: Python sexpr 解析 + matplotlib，零 KiCad 依赖
- **产出**: 分层分 net 彩色 PNG（每层铜一张 + overview 总览）
- **调用方式**: `sessions_spawn(agentId="renderer", task="...")`
- **⚠️ 不要用 `kicad-cli pcb render` 渲染** — 那是 3D 视角图，审查布线用 Renderer Agent
- **2026-08-17 教训**：自定义 sexpr 快照/渲染的坐标变换必须按 KiCad 屏幕坐标系处理；不要用数学 y-up 旋转公式。布线坐标快照必须以 `pcbnew.GetPosition()` 为准。

## KiCad CLI 用途

- **路径**: `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`
- **仅用于**: DRC 验证（`pcb drc`）和 Gerber 导出（`pcb export gerbers`）
- **不用来渲染**
