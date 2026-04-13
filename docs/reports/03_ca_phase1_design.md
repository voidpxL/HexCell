# 第一阶段六边形元胞自动机设计

## 来源范围

- 用户对话中已确认的 CA 需求
- 当前仓库已有 `hexcell` 地图底座实现
- Red Blob Games 六边形网格资料中的坐标、邻域与离散空间操作思路

## 目标

第一阶段在现有六边形地图底座上接入一个多状态离散型元胞自动机，用于验证：

- 六边形格子上的同步离散更新
- 多状态传播与衰减
- 颜色可视化
- 选中查看、单步执行和自动播放

当前阶段不考虑对象影响，不引入业务规则。

## 分层边界

### `hexcell.core`

职责：

- 坐标系统
- 几何变换
- 邻域、范围、环、连线等拓扑操作

不得感知 CA。

### `hexcell.model`

职责：

- 地图
- 格子
- 对象
- 通用状态容器

不得内置 CA 规则或播放控制逻辑。

### `hexcell.render`

职责：

- 通用地图渲染与探索能力

不直接绑定具体 CA 模型。

### `hexcell.automata`

职责：

- CA 状态定义
- CA 规则
- CA 双缓冲更新
- CA viewer 与交互控制

说明：

- `automata` 可以依赖 `core/model/render`
- `core/model/render` 不反向依赖 `automata`

## 文件结构

```text
hexcell/automata/
  __init__.py
  state.py
  rules.py
  engine.py
  viewer.py
```

## 状态设计

第一版使用 4 个离散状态：

- `0 idle`
- `1 seed`
- `2 active`
- `3 decay`

设计动机：

- 状态足够少，便于调试
- 又不是二值模型，能验证多状态离散更新
- 容易观察传播和回落过程

状态由 `automata` 自己维护，不把 `HexCell.state` 当作唯一真相。

## 规则设计原则

- 同步双缓冲
- 规则只读当前轮状态
- 规则输入为当前格状态和邻域状态
- 规则输出为该格下一状态

第一版采用确定性规则，不加随机项。

## 引擎设计

`HexCAEngine` 负责：

- 维护 `current_states`
- 维护初始状态快照
- 持有当前 CA 规则
- 执行 `step()`
- `reset()`
- `set_state()`
- `clear()`
- `randomize()`
- `set_rule()`
- 统计各状态数量

## 可视化目标

第一版 viewer 需要支持：

- 每个格子按 CA 状态着色
- 点击格子查看坐标和状态
- 键盘单步执行
- 自动播放与暂停
- 选中格直接赋状态
- 随机初始化
- 多规则切换
- 当前规则主参数调整

## 与现有地图层的关系

`HexWorld` 负责：

- 哪些格子存在
- 邻居怎么查
- 坐标怎么显示

`HexCAEngine` 负责：

- 每个格子的 CA 状态是什么
- 下一步如何更新

两者是组合关系，不是继承或互相嵌套。

## 规则系统设计

第一版不再把规则写死为单一实现，而是使用统一规则接口。

建议结构：

- `BaseCARule`
- `DiscretePropagationRule`
- `CyclicDominanceRule`

能力要求：

- 每条规则可以自描述
- 每条规则可以暴露参数字典
- 每条规则可以在运行时调整一个主参数

说明：

- 这不是为了做“万能框架”
- 只是为了把规则切换和参数调节从 viewer / engine 中解耦出来

## 当前支持的规则

### `propagation`

- `idle` 在活跃邻居数达到阈值后转为 `seed`
- `seed -> active -> decay -> idle`

主参数：

- `activation_threshold`

### `propagation_strict`

和 `propagation` 相同，但阈值更高，用于快速比较传播灵敏度差异。

### `cyclic_dominance`

状态按 `idle -> seed -> active -> decay -> idle` 的顺序循环。

当邻域中“下一状态”的数量达到阈值时，当前格才会推进到下一状态。

主参数：

- `domination_threshold`

## 风险点

- 如果 CA 状态直接写死进 `HexCell.state`，边界会被破坏
- 如果播放控制写进通用 renderer，后续非 CA 场景会被污染
- 如果一开始追求“万能规则框架”，容易过度抽象

## 待确认项

- 第二版是否引入对象对 CA 的外部源项影响
- 第二版是否支持多规则切换
- 是否需要把 CA 状态导出为 Web 前端友好的结构
