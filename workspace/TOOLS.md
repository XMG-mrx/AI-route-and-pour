# TOOLS.md - Tool Configuration & Constraints

## Python 环境

- **venv 路径:** `.venv/`
- **锁定版本:** Python 3.12（禁止使用 3.13 或 3.14）
- **激活命令 (Windows PowerShell):** `.venv\Scripts\Activate.ps1`

## KiCad CLI

- **Windows 路径:** `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`
- **macOS 路径:** `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`
- **版本要求:** v10
- **用途:** 原理图导出、PCB 渲染、DRC、ERC、Gerber 生成

## 分销商 API 优先级

| 优先级 | 服务 | 适用 locale | Env Var | 状态 |
|--------|------|-------------|---------|------|
| 1st | LCSC (捷配) | CN | —（免 key） | ✅ 可用 |
| 2nd | DigiKey | JP / US | `DIGIKEY_CLIENT_ID` + `DIGIKEY_CLIENT_SECRET` | ✅ Production |
| 3rd | Mouser | JP / US | `MOUSER_SEARCH_API_KEY` | ⚠ 需要时申请 |

**说明：** 中国大陆项目优先 LCSC，覆盖绝大多数标准件；LCSC 无库存或不支持时才用 DigiKey/Mouser 补查。
| Optional | element14 | 多地区 | `ELEMENT14_API_KEY` | ⚠ 需要时申请 |

**首次进 shell 加载 keys:** `set -a && source .env && set +a`（POSIX）

## 第三方库版本约束

| 包名 | 版本 | 用途 |
|------|------|------|
| `circuit-synth` | 0.12.1 | KiCad 原理图源码生成（Python DSL → .kicad_sch） |
| `easyeda2kicad` | 1.0.1 | EasyEDA 转 KiCad 格式 |
| `ksa` | 0.5.6 | 元件库操作辅助 |

> **版本必须锁死。** 大版本升级可能破坏 pipeline 兼容性。

## 工作区基础设施

| 资源 | 路径 |
|------|------|
| Python venv | `.venv/`（Python 3.12，禁 3.13/3.14） |
| 共享元件库 | `lib_external/`（待创建） |
| 外部库 cache | `lib_cache/sources/`（待创建） |

## 可选工具

| 工具 | 用途 | 何时启用 |
|------|------|----------|
| Firecrawl | 网页结构化提取 | 从厂商页面抓 datasheet 元数据但 API 不可用时 |
| Playwright | 浏览器自动化 | JS 渲染的分销商搜索结果页 |

## 🔴 工具级红线（每次 tool call 前自检）

1. **禁止凭记忆构造 MPN / footprint / pinout** — 所有元件属性必须来自 API 结果或 datasheet
2. **禁止字符串拼接 .kicad_pcb 或 .kicad_sch** — 必须通过 KiCad CLI 或 circuit-synth
3. **禁止把 .env 中的 key 提交进 git**
4. **禁止在工作区配置文件（AGENTS.md / SOUL.md / TOOLS.md）写项目专属内容或 domain 铁律**
5. **禁止 SKILL 文件引用具体项目名**（如 `voltage_sensor_2026-05-05`）— 必须跨项目通用化
