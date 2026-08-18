# openclaw-agent

OpenClaw PCB 布线 agent 的配置与工作区备份。

## 内容

| 目录/文件 | 说明 |
|---|---|
| `workspace/` | 主 agent（布线）工作区：AGENTS/SOUL/IDENTITY/TOOLS/MEMORY/USER、skills/、Projects/、datasheet/、memory/ |
| `workspace-renderer/` | 渲染 agent 工作区（sexpr 解析 + matplotlib 出图） |
| `openclaw.json` | Gateway 配置**脱敏版**——所有 apiKey/token 已替换为 `REDACTED-fill-in-your-own`，使用前需补回真实密钥 |
| `requirements.txt` | 主 venv 的锁定依赖（从源机器 `pip freeze` 导出） |

## 前置依赖

| 依赖 | 版本要求 | 获取 |
|---|---|---|
| Node.js | ≥ 20 | <https://nodejs.org> |
| OpenClaw | 最新 | `npm i -g openclaw` |
| Python | **3.12（禁用 3.13 / 3.14）** | <https://www.python.org/downloads/> |
| KiCad | **v10** | <https://www.kicad.org/download/> |

## 恢复 / 配置步骤

### 1. 克隆仓库

```powershell
cd C:\Users\<你>\Documents\GitHub   # 或任意位置
git clone https://github.com/XMG-mrx/AI-route-and-pour.git openclaw-agent
```

### 2. 恢复工作区

```powershell
# 先确认 OpenClaw 没在运行
robocopy .\openclaw-agent\workspace          C:\Users\<你>\.openclaw\workspace          /E
robocopy .\openclaw-agent\workspace-renderer C:\Users\<你>\.openclaw\workspace-renderer /E
```

### 3. 配置 openclaw.json（补密钥）

打开本仓库的 `openclaw.json`，把所有 `"REDACTED-fill-in-your-own"` 替换为真实密钥（模型 provider 的 apiKey、各 MCP token 等），然后**合并**进 `C:\Users\<你>\.openclaw\openclaw.json`——如果目标机已有配置，逐项合并，不要整体覆盖。

> 真实密钥只应存在于本机 `~/.openclaw/openclaw.json`，**永远不要 commit 进任何仓库**。

### 4. 重建 Python venv

```powershell
cd C:\Users\<你>\.openclaw\workspace
py -3.12 -m venv .venv           # 必须指定 3.12
.\.venv\Scripts\Activate.ps1
pip install -r <仓库路径>\requirements.txt
```

### 5. 验证

```powershell
openclaw status                                    # gateway 正常
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" version   # KiCad v10
.\.venv\Scripts\python.exe -c "import matplotlib, shapely, pdfplumber; print('venv OK')"
```

## 注意事项

- `.venv/`、`openclaw-workspace-state.json`、KiCad lock 文件等运行态内容不入库（见 `.gitignore`）
- `workspace/TOOLS.md` 里的路径（KiCad CLI、venv）是 Windows 路径，换机器/系统需同步修改
- `workspace/USER.md` 含个人偏好档案，如需脱敏可自行删减
