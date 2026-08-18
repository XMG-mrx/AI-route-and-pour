# CLAUDE.md — PCB Renderer

## 项目概述

纯 Python 解析 KiCad `.kicad_pcb` (sexpr 格式)，用 matplotlib 渲染分层分 net 彩色 PNG。
零 KiCad 安装依赖，headless 可运行。

## 文件结构

```
pcb-renderer/
├── scripts/
│   ├── sexpr_parser.py    # 通用 sexpr 解析器
│   └── render_pcb.py      # PCB 解析 + 渲染（主程序）
├── output/                # 渲染输出 PNG
└── CLAUDE.md
```

## 用法

```bash
python scripts/render_pcb.py <file.kicad_pcb> [-o output_dir] [--dpi 200]
```

## 关键 KiCad 坐标系知识（踩坑记录）

1. **屏幕坐标 Y 向下**：旋转用 CW (顺时针)，`rot(x,y,a) = (x*cos+y*sin, -x*sin+y*cos)`
2. **footprint `(at x y angle)`**：板级绝对坐标，angle 是绝对角度
3. **pad `(at x y angle)`**：坐标和角度都是**相对 footprint** 的局部值
4. **pad `(size w h)`**：定义在 **footprint 坐标系**，不是 pad 自身坐标系
5. **pad shape rotation**：用 `pad["at"][2]` 的绝对角度（已含 fp_angle）
6. **property Reference `(at ...)`**：有 `hide yes` 时坐标经常严重偏离，不要用
7. **fp_text user `${REFERENCE}`**：这才是可见标签的真实位置，用这个

## 渲染特性

- 4 铜层全部渲染（即使无内容）
- pad 按 net 着色，支持 roundrect/oval/circle/rect 多边形
- 丝印 (fp_line/fp_rect/fp_poly/fp_circle/fp_arc) 叠加
- refdes 标签 (fp_text user ${REFERENCE})
- IC pin-1 圆点标记
- 板框 Edge.Cuts 白色实线
- 暗色背景 (#0f1620) + 网格

## Python 环境

- 路径: `C:\Users\runxun.ma\.openclaw\workspace\.venv\Scripts\python.exe`
- 依赖: matplotlib, Pillow, numpy (已装)

## 颜色方案

| Net 类型 | 颜色 |
|---------|------|
| GND/GNDREF | #27ae60 绿 |
| VDD/VDDIN | #e74c3c 红 |
| VDD_BOOST | #e67e22 橙 |
| SW node | #00bcd4 青 |
| EN | #9b59b6 紫 |
| FB | #3498db 蓝 |
| 信号 | 自动分配 PALETTE |
