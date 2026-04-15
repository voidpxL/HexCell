# 势力扩张 Demo 设计

## 来源范围

- 用户对话中确认的 demo 目标
- 当前仓库已有的六边形地图与可视化底座

## 目标

实现一个“势力扩张（带衰减）”demo，用于观察：

- 多个势力从源点向外扩张
- 扩张过程中随距离与时间衰减
- 多势力在前线区域竞争
- 竞争边界在持续演化后是否趋于稳定

## 目录边界

本 demo 放在根目录独立文件夹：

```text
faction_expansion/
```

设计原则：

- 不修改 `hexcell/` 中已有的六边形底座和 CA 模块
- 只复用 `hexcell` 提供的地图、坐标和基础绘制能力
- 势力扩张相关的规则、状态和 viewer 全部独立放在 `faction_expansion/`

## 状态定义

每个格子不再只有单个状态，而是同时维护多个势力的“强度”：

```text
strengths[(q, r)][faction_id] = float
```

补充概念：

- `owner`：当前该格的主导势力
- `contested`：前两名势力强度接近时，认为该格处于争夺区

## 势力定义

每个势力包含：

- `id`
- `name`
- `color`
- `source_coord`
- `source_power`

`source_coord` 是该势力持续注入强度的源点。

## 规则设计

### 1. 传播

某势力在某格的下一步原始强度由两部分组成：

- 当前格残留强度
- 邻域平均传播强度

形式上可写成：

```text
raw = retain_rate * current + spread_rate * mean(neighbor_strengths)
```

### 2. 源点注入

如果当前格是该势力源点，则叠加固定注入：

```text
raw += source_power
```

### 3. 竞争

传播后的各势力并不直接共存，而是要互相压制。

对某势力 `f`：

```text
competitive = max(0, raw_f - competition_rate * strongest_other)
```

其中：

- `strongest_other` 是其他势力中原始强度最大的那个

这个设计的好处是：

- 优势势力可以稳定推进
- 前线附近两边会相互抵消
- 边界不会无限模糊扩散

### 4. 截断

过低强度直接裁剪为 0：

```text
if competitive < min_strength:
    competitive = 0
```

## 前线稳定性判定

为了让“前线”能被看见，viewer 中额外计算：

- top1：当前格最强势力强度
- top2：第二强势力强度

若满足：

```text
top2 / top1 >= contested_ratio
```

则把该格视为争夺区。

这里不强制要求该格已经被某一势力正式占领。
也就是说，即使该格整体强度还较弱，只要两边影响都足够明显且接近，也视为前线缓冲区。

这种定义不追求严格理论，只追求工程上可观察。

## 默认参数

第一版建议参数：

- `retain_rate = 0.78`
- `spread_rate = 0.36`
- `competition_rate = 0.62`
- `min_strength = 0.02`
- `contested_ratio = 0.72`

这些值只是 demo 参数，不写成推荐默认值。

## viewer 目标

第一版 viewer 需要支持：

- 按主导势力着色
- 争夺区单独高亮边框
- 点击格子查看各势力强度
- 单步执行
- 自动播放/暂停
- 重置

## 风险点

- 如果传播和保留系数同时过高，整体强度会过饱和
- 如果竞争项过强，前线会断裂，容易形成大片空白带
- 如果竞争项过弱，边界会发糊，看不到稳定前线

## 待确认项

- 后续是否需要加入地形阻尼
- 后续是否需要让对象成为势力源或扰动源
- 后续是否需要支持动态出生/消失的势力源
