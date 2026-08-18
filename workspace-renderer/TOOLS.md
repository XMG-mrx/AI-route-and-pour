# TOOLS.md — PCB Renderer 工具配置

## Python 环境

- **venv 路径（共享）:** `C:\Users\runxun.ma\.openclaw\workspace\.venv`
- **Python 命令:** `C:\Users\runxun.ma\.openclaw\workspace\.venv\Scripts\python.exe`
- **锁定版本:** Python 3.12
- **已装包:** matplotlib 3.11.1, Pillow 12.3.0, numpy

## 测试数据

- **示例 PCB:** `C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\S23XP_Hyd_Boost.kicad_pcb`
  - 4 层板（F.Cu / In1.Cu / In2.Cu / B.Cu）
  - 23 个 footprint，55 个 pad，8 个有效 net
  - 适合做 parser 验证
