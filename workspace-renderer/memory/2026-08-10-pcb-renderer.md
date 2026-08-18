# 2026-08-10 PCB Renderer 开发日志

## 时间线

1. **自检**: 确认 agent 能力、环境、工具链
2. **解析器开发**: 写 sexpr_parser.py，发现 tokenizer 漏匹配 bare atoms (kicad_pcb, version 等)，修复
3. **渲染器 v1**: render_pcb.py 初版，解析出 0 个 footprint → 发现 sexpr 解析 bug
4. **渲染器 v2**: 修复 tokenizer 后成功解析 23 footprint, 55 pad
5. **Bug: pad 方向错**: 用户反馈纵向器件 pad 不对
   - 根因: rot() 用 CCW (数学坐标系)，KiCad 用 CW (屏幕坐标系 Y-down)
   - 修复: rot() 改为 CW 公式
6. **Bug: pad 上下反了**: 同一根因，CW 修复后位置也对了
7. **Bug: refdes 位置错**: 用了 property Reference (hide=yes) 的坐标
   - 修复: 改用 fp_text user ${REFERENCE} 节点
8. **Bug: pad shape 横竖错**: shape_angle 用 `pad_angle - fp_angle` 导致反向
   - 根因: pad size 定义在 footprint 坐标系，shape_angle 应该直接用 pad_angle
9. **Bug: D2 颜色太近**: VDD_BOOST 和 Net-(D2-A) 都是暖色
   - 修复: 显式指定 Net-(D2-A)=#00bcd4(青色) vs VDD_BOOST=#e67e22(橙色)
10. **用户确认输出正确** ✓

## 最终代码结构
```
Projects/pcb-renderer/
├── scripts/
│   ├── sexpr_parser.py   # 通用 sexpr 解析 (parse_sexpr, find_all, get_value)
│   └── render_pcb.py     # PCB 解析 + matplotlib 渲染
├── output/               # PNG 输出
└── CLAUDE.md             # 项目指南
```

## 关键技术决策
- 直接解析 sexpr → 不依赖 KiCad 安装
- matplotlib Agg backend → headless PNG
- 4 铜层全部渲染（即使空层）
- pad shape 用 Polygon 多边形绘制（roundrect/oval/rect 统一）
- 暗色背景 #0f1620 + 网格

## 测试数据
- S23XP_Hyd_Boost.kicad_pcb: 4层, 23 fp, 55 pad, 2 segment, 0 via, 0 zone
- 文件位置: C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost\
