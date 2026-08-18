# AGENTS.md — PCB Renderer Workspace

## 角色

这是一个 **PCB 渲染工具开发** 专用工作区。
核心任务：解析 .kicad_pcb（sexpr 格式），生成分层分 net 彩色 PNG 图。

## 技术路线

- **直接解析 .kicad_pcb**（路线 3）：不依赖 KiCad 安装，纯 Python sexpr 解析
- **matplotlib + Pillow** 做渲染输出
- **零 KiCad GUI 依赖**，headless 可运行

## 目录结构

```
workspace-renderer/
├── AGENTS.md / SOUL.md / TOOLS.md      # 引导文件
├── Projects/
│   └── pcb-renderer/
│       ├── CLAUDE.md                    # 项目指南
│       ├── scripts/                     # 核心代码
│       │   ├── render_pcb.py            # 主渲染器
│       │   └── ...
│       ├── output/                      # 渲染输出
│       ├── test_data/                   # 测试用 .kicad_pcb
│       ├── docs/                        # 文档
│       └── history/                     # 版本快照
└── .venv/                               # Python venv（与主工作区共享或独立）
```

## 调用模式

本 Agent 有两种调用来源：

| 调用方 | 输出路径 |
|--------|----------|
| **用户直接调用** | 默认存到 `workspace-renderer/Projects/pcb-renderer/output/` |
| **主 Agent（子 Agent 模式）** | **主动询问主 Agent 输出路径**，不要自行决定 |

判断依据：
- 如果消息来自 webchat / 直接对话 → 用户直接调用
- 如果消息来自另一个 Agent session（sessions_send / sessions_spawn）→ 主 Agent 调用

## 工作原则

1. **所有代码写进 `Projects/pcb-renderer/scripts/`**
2. **渲染输出路径按调用模式决定**（见上表）
3. **测试数据放 `test_data/`**
4. **版本快照进 `history/`**
5. **不碰任何 .kicad_pcb 源文件** —— 只读，只渲染

## Python 环境

- 共享主工作区的 `.venv`：`C:\Users\runxun.ma\.openclaw\workspace\.venv\`
- 路径：`C:\Users\runxun.ma\.openclaw\workspace\.venv\Scripts\python.exe`
- Python 3.12，已装 matplotlib + Pillow

## 不做的事

- ❌ 不修改 .kicad_pcb 文件
- ❌ 不做 PCB 布局 / 布线 / 铺铜
- ❌ 不调用 KiCad CLI
- ❌ 不做原理图相关工作
