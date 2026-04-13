# 第一阶段核心类与 API 草案

## 来源范围

- 用户对话中已确认的需求
- 根目录 [CHATGPT.md](/D:/Engineering/self-study/HexCell/CHATGPT.md)

## 当前目标

第一阶段只做六边形地图底座与 `matplotlib` 可视化验证，不引入移动规则、路径规划、元胞自动机和业务语义。

冻结约束如下：

- 坐标系统使用 `axial(q, r)`
- 六边形朝向使用 `pointy-top`
- 地图形状先只支持标准六边形区域
- 渲染层仅作为验证工具，不反向污染底层模型
- 底层保持纯 Python，无 UI 依赖，方便后续迁移到 Web 前端

## 分层方案

### `hexcell.core`

职责：纯几何与拓扑能力。

建议模块：

- `coords.py`
- `grid.py`

建议能力：

- 坐标类型定义
- 邻居方向常量
- `axial <-> cube` 转换
- 六边形距离
- 六边形范围查询
- `axial <-> pixel` 转换
- 屏幕点击后的 `pixel -> axial -> round`
- 标准六边形区域坐标生成

说明：

- 这里不保存对象、不保存业务状态、不判断规则。

### `hexcell.model`

职责：地图状态、对象状态和挂载关系。

建议模块：

- `cell.py`
- `obj.py`
- `world.py`

建议对象：

#### `HexCell`

- `coord: HexCoord`
- `attrs: dict[str, Any]`
- `state: dict[str, Any]`
- `layers: dict[str, set[str]]`

设计意图：

- `attrs` 表示偏静态属性，例如地形类型、预定义标签
- `state` 表示偏动态状态，例如后续 CA 状态、温度、观测值
- `layers` 用于按类型分层挂载对象 ID，而不是用单个 `occupant`

#### `HexObject`

- `id: str`
- `type: str`
- `layer: str`
- `position: HexCoord | None`
- `attrs: dict[str, Any]`
- `state: dict[str, Any]`

设计意图：

- 第一阶段只要求能被地图挂载和查询
- 先不引入行为、控制器和业务规则

#### `HexWorld`

建议持有：

- `grid: HexGrid`
- `cells: dict[HexCoord, HexCell]`
- `objects: dict[str, HexObject]`

建议接口：

- `build_hexagon(radius: int) -> None`
- `has_cell(coord: HexCoord) -> bool`
- `get_cell(coord: HexCoord) -> HexCell | None`
- `add_object(obj: HexObject, coord: HexCoord) -> None`
- `remove_object(obj_id: str) -> None`
- `move_object(obj_id: str, coord: HexCoord) -> None`
- `objects_at(coord: HexCoord, layer: str | None = None) -> list[HexObject]`
- `cell_info(coord: HexCoord) -> dict[str, Any]`

说明：

- `move_object` 在第一阶段只做位置更新，不做规则限制
- 规则是否合法，后续再由系统层或规则层接管

### `hexcell.render`

职责：验证性渲染与交互。

建议模块：

- `mpl_renderer.py`

建议能力：

- 根据 `HexWorld` 绘制六边形地图
- 显示坐标文本
- 绘制对象占位符
- 鼠标点击选中格子
- 高亮选中格
- 控制台与窗口标题同步显示当前选中坐标

### `hexcell.app`

职责：演示入口，不沉淀业务逻辑。

建议模块：

- `demo.py`

能力：

- 构造一个最小世界
- 生成标准六边形地图
- 放置少量示例对象
- 启动 `matplotlib` 交互窗口

## 第一阶段 API 原则

- 逻辑层不依赖 `matplotlib`
- 渲染层只读世界状态，避免直接改底层结构
- 单元对象与格子状态分离
- 单格支持多对象按层共存
- 地图生成和地图状态初始化分离，但第一阶段可由 `HexWorld` 做统一封装

## 明确不做的内容

- 路径规划
- 移动消耗
- 可通行性规则
- 视场传播
- 元胞自动机同步更新
- Web 前端接口

## 风险点

- 第一阶段若把点击拾取写成近似算法，后续坐标反查会不稳定
- 若渲染层直接操作 `cells` 或 `objects`，未来迁移到 Web 会产生耦合
- 若对象层级定义过死，后续业务接入时会返工

## 待确认项

- 后续对象图层枚举是否要固定成常量
- Web 前后端协议是直接暴露 axial 坐标，还是中间再套一层 DTO
- 是否需要在第二阶段引入地图导入导出格式
