# HexCell

一个用于六边形地图建模与可视化验证的 Python 小项目。

当前阶段重点不是业务逻辑，而是先把六边形地图底座做扎实，包括：

- 六边形坐标与拓扑关系
- 地图状态与对象分层存储
- `matplotlib` 可视化验证
- 点击选格、锚点、范围/环/连线等基础探索能力
- 第一版多状态离散型六边形元胞自动机

后续目标是迁移到更正式的前端界面，但当前底层保持纯 Python、无 UI 绑定，方便以后接 Web 前端 + Python 后端。

## 当前能力

- 使用 `axial(q, r)` 作为主坐标系统
- 支持标准六边形区域地图生成
- 支持邻居、距离、范围、环、连线、旋转等通用算法
- 支持格子的静态属性 `attrs` 和动态状态 `state`
- 支持对象按图层 `layer` 分层挂载到格子上
- 支持 `matplotlib` 图形界面查看地图、对象和算法叠加结果
- 支持第一版多状态离散型 CA 的步进、播放、规则切换与调参验证

当前还没有引入这些内容：

- 移动规则
- 路径规划
- Web 接口
- 正式编辑器 UI

## 项目结构

```text
hexcell/
  core/        # 六边形几何与拓扑
  model/       # 地图、格子、对象状态
  render/      # 通用 matplotlib 地图验证器
  automata/    # 六边形元胞自动机
  app/         # demo 入口
tests/         # 单元测试
docs/reports/  # 当前阶段设计说明
docs/assets/   # README 演示资源
scripts/       # 辅助脚本
```

关键文件：

- [`hexcell/core/coords.py`](hexcell/core/coords.py)
- [`hexcell/core/grid.py`](hexcell/core/grid.py)
- [`hexcell/model/world.py`](hexcell/model/world.py)
- [`hexcell/render/mpl_renderer.py`](hexcell/render/mpl_renderer.py)
- [`hexcell/automata/engine.py`](hexcell/automata/engine.py)
- [`hexcell/automata/viewer.py`](hexcell/automata/viewer.py)

## 环境要求

- Python 3.10 及以上
- `matplotlib>=3.8`
- `Pillow`，仅在生成 README GIF 时需要

## 安装

建议先创建虚拟环境，再安装项目依赖。

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

如果你只是想快速运行，也可以直接安装依赖：

```powershell
pip install matplotlib pillow
```

## 演示效果

### 地图 Explorer

![Hex Explorer Demo](docs/assets/hex_explorer.gif)

### CA Viewer

![CA Viewer Demo](docs/assets/ca_viewer.gif)

如果你修改了 demo 或交互逻辑，可以重新生成 GIF：

```powershell
python scripts/generate_demo_gifs.py
```

## 怎么使用这个项目

### 1. 运行地图 demo

```powershell
python -m hexcell.app.demo
```

运行后会弹出一个 `matplotlib` 窗口，默认会：

- 绘制一个标准六边形地图
- 显示每个格子的 `(q, r)` 坐标
- 放置几个示例对象
- 默认选中一个格子并设置一个锚点

### 2. 地图界面交互

- 左键点击：选中一个六边形格子
- 右键点击：设置或取消锚点
- `n`：切换邻居高亮
- `r`：切换环形高亮
- `g`：切换范围高亮
- `l`：切换选中点和锚点之间的连线高亮
- `[`：减小叠加半径
- `]`：增大叠加半径
- `Esc`：清除锚点

图窗会同时显示：

- 主地图
- 当前选中格子的高亮
- 右侧信息面板
- 标题栏中的当前状态

控制台也会打印当前点击的坐标。

### 3. 运行 CA demo

```powershell
python -m hexcell.automata.demo
```

CA demo 会打开一个单独的 viewer，用于验证第一版多状态离散型元胞自动机。

当前 CA 状态定义：

- `0 idle`
- `1 seed`
- `2 active`
- `3 decay`

当前 CA 内置规则：

- `propagation`
- `propagation_strict`
- `cyclic_dominance`

### 4. CA viewer 交互

- 左键点击：选中格子
- `space`：执行一步更新
- `p`：播放/暂停
- `m`：切换规则
- `[` / `]`：调小/调大当前规则主参数
- `c`：清空到 `idle`
- `r`：随机初始化
- `t`：恢复到初始状态
- `0/1/2/3`：把当前选中格设置为对应状态

第一版 CA 目前只考虑格子状态，不考虑对象影响。

### 5. 运行测试

```powershell
python -m unittest discover -s tests -v
```

这些测试当前覆盖：

- 距离、范围、环、连线、旋转
- 像素坐标和 hex 坐标互转
- 地图生成
- 对象放置和移动
- 地图渲染器基础交互
- CA 状态机与双缓冲更新
- CA viewer 基础交互
- 规则切换与参数调节

## 代码里怎么用

下面是一个最小例子：

```python
from hexcell.model.obj import HexObject
from hexcell.model.world import HexWorld

world = HexWorld.from_hexagon(radius=2)

world.set_cell_attr((0, 0), "terrain", "origin")
world.set_cell_state((0, 0), "energy", 1.0)

world.add_object(
    HexObject(id="uav_001", type="uav", layer="unit"),
    (0, 0),
)

print(world.neighbors((0, 0)))
print(world.ring((0, 0), 2))
print(world.line((0, 0), (1, -2)))
print(world.cell_info((0, 0)))
```

## 文档说明

当前仓库里和设计相关的说明在：

- [`docs/reports/01_core_api_design.md`](docs/reports/01_core_api_design.md)
- [`docs/reports/02_render_interaction_flow.md`](docs/reports/02_render_interaction_flow.md)
- [`docs/reports/03_ca_phase1_design.md`](docs/reports/03_ca_phase1_design.md)
- [`docs/reports/04_ca_rule_spec_v1.md`](docs/reports/04_ca_rule_spec_v1.md)

这些报告偏“设计说明”，README 偏“人怎么上手用”。后续如果项目结构、入口命令或交互方式变化，README 应该同步更新，不应该滞后于代码。

## 目前适合做什么

- 六边形网格几何验证
- 地图可视化原型验证
- 多对象分层建模试验
- 六边形 CA 规则实验
- 后续 Web 前端后端底座预研

## 目前不适合做什么

- 直接当正式编辑器用
- 直接承载复杂业务规则
- 直接作为大规模仿真平台终版

## 参考来源

- Red Blob Games 的六边形网格资料：
  [Hexagonal Grids](https://www.redblobgames.com/grids/hexagons/)
- 本地参考实现：
  [`redbloggames_demo.py`](redbloggames_demo.py)
