# openclaw-agent

OpenClaw PCB 布线 agent 的配置与工作区备份。

## 内容

| 目录/文件 | 说明 |
|---|---|
| `workspace/` | 主 agent（布线）工作区：AGENTS/SOUL/IDENTITY/TOOLS/MEMORY/USER、skills/、Projects/、datasheet/、memory/ |
| `workspace-renderer/` | 渲染 agent 工作区（sexpr 解析 + matplotlib 出图） |
| `openclaw.json` | Gateway 配置**脱敏版**——所有 apiKey/token 已替换为 `REDACTED-fill-in-your-own`，使用前需补回真实密钥 |

## 恢复

1. 安装 OpenClaw
2. 将 `workspace/`、`workspace-renderer/` 放回 `~/.openclaw/`
3. 参照 `openclaw.json` 补填密钥后合并进真实配置
4. 重建 Python venv（`.venv/` 未入库）
