# 势力扩张规则说明

## 来源范围

- 当前仓库中的 `faction_expansion/` 实现
- [`05_faction_expansion_design.md`](05_faction_expansion_design.md)

## 文档目标

这份文档正式说明当前“势力扩张（带衰减）”demo 的规则细节，包括：

- 状态表示
- 每一步的更新流程
- 传播与竞争公式
- 控制权更新逻辑
- 每个参数的含义
- 争夺区如何形成

当前说明对应的是**第二版规则**，核心特征是：

- 影响力层与控制权层分离
- 争夺态参与演化
- 边境格不会因为一次领先就永久锁死

## 一、状态结构

### 1. Influence 层

每个格子同时维护多个势力影响力：

```text
strengths[(q, r)][faction_id] = float
```

这表示：

- 各势力都可以在同一格子留下影响
- 强弱由浮点值表达
- 影响力是传播、衰减和竞争的基础层

### 2. Control 层

每个格子还维护一个持久化控制状态：

```text
control_owner[(q, r)] = faction_id | None
control_points[(q, r)] = float
```

含义：

- `control_owner`
  表示当前谁真正控制了该格
- `control_points`
  表示该控制权的稳固程度

### 3. 派生概念

在这两层之上，再实时推导：

- `leader`
  当前影响力第一名
- `owner`
  当前控制权归属
- `contested`
  当前是否为争夺区

## 二、势力定义

每个势力包含：

- `id`
- `name`
- `color`
- `source_coord`
- `source_power`

### 字段说明

#### `id`

势力唯一标识。

#### `name`

viewer 和说明中显示用名称。

#### `color`

viewer 着色用 RGB 三元组。

#### `source_coord`

势力源点位置。

#### `source_power`

源点每一步额外注入的影响力。

## 三、每一步更新流程

每一步分两大阶段：

1. 先更新 Influence 层
2. 再根据新的 Influence 层更新 Control 层

也就是说：

- 控制权不会直接参与传播公式
- 但会根据影响力对抗结果改变

## 四、Influence 更新规则

### 1. 原始传播值

对格子 `coord` 上的势力 `f`：

```text
raw_f =
    retain_rate * current_f
  + spread_rate * mean(neighbor_f)
```

若 `coord` 是 `f` 的源点，再加：

```text
raw_f += source_power_f
```

### 2. 参数解释

#### `retain_rate`

旧影响力保留比例。

作用：

- 越大，局部记忆越强
- 越小，影响力消散越快

#### `spread_rate`

邻域传播权重。

作用：

- 越大，扩张越快
- 越小，势力更依赖本地残留和源点注入

#### `source_power`

源点持续输出能力。

作用：

- 越大，越容易形成强核心区

## 五、Influence 竞争规则

### 1. 当前实现

对势力 `f`：

```text
rival_pressure = sum(raw_others)
value_f = raw_f / (1 + competition_rate * rival_pressure)
```

若 `value_f < min_strength`，则直接清零：

```text
value_f = 0
```

再加上上限裁剪：

```text
value_f = min(value_f, max_strength)
```

### 2. 为什么这样做

第一版的问题是：

- 竞争项会快速把落后方压成 0
- 导致边境只剩单边影响

第二版改成这种更平滑的压制后：

- 敌方压力越大，增长越难
- 但不会因为略微落后就被瞬间清空
- 边境格可以同时保留多势力影响

### 3. 参数解释

#### `competition_rate`

竞争压制强度。

作用趋势：

- 越大，边界压制越强
- 越小，多势力共存范围越大

#### `min_strength`

低于该值的影响力直接裁掉。

作用趋势：

- 越大，地图更干净
- 越小，边境会保留更多弱残留

#### `max_strength`

单格单势力的影响力上限。

作用趋势：

- 防止源点附近无限堆高

## 六、Control 更新规则

这是第二版的核心。

### 1. 基本原则

- 有影响力，不等于立刻占领
- 有控制权，也不代表绝对安全
- 争夺区会侵蚀控制值
- 格子会先中立化，再重新易手

### 2. 无主格规则

如果当前格 `owner is None`：

- 若第一名影响力小于 `control_capture_threshold`
  - 继续保持中立
- 若当前格为 `contested`
  - 继续保持中立
- 否则
  - 由第一名势力占领
  - `control_points = control_initial`

含义：

- 边境拉锯格不会被轻易占下
- 只有明显优势的势力才能把中立格变成己方控制区

### 3. 有主格规则

若当前格已有控制方：

#### 情况 A：当前格处于争夺态

```text
control_points -= control_contested_decay * max(challenger_value, min_strength)
```

解释：

- 一旦进入前线斗争，控制权会被持续侵蚀
- 不是输一次才掉，而是被持续磨损

#### 情况 B：挑战者明显更强

若满足：

```text
challenger_value > owner_value + takeover_margin
```

则：

```text
control_points -= control_attack_decay * (challenger_value - owner_value)
```

解释：

- 如果敌方不仅存在，而且明显超过防守方
- 控制值下降更快

#### 情况 C：防守方仍有优势

否则：

```text
control_points += control_recovery_rate * owner_value
```

解释：

- 非争夺态下，控制方会逐步巩固阵地

### 4. 控制值归零后的处理

若更新后：

```text
control_points <= 0
```

则：

- 若第一名影响力不足 `control_capture_threshold`
  - 变成中立
- 若当前格仍是争夺区
  - 变成中立
- 否则
  - 被当前明显优势方接管
  - 新控制值设为 `control_initial`

这一步就是“前线格先被打成无人控制，再被重新夺取”的关键。

## 七、Control 参数说明

### `control_capture_threshold = 0.24`

控制权建立所需的最低影响力阈值。

越大：

- 越难占领新格
- 中立带更容易形成

### `control_initial = 1.0`

新占领格初始控制值。

越大：

- 新占领格更难马上被打回中立

### `control_max = 3.0`

控制值上限。

越大：

- 稳定后方更难被撬动

### `control_recovery_rate = 0.30`

防守方控制恢复速度。

越大：

- 稳定区更容易固守

### `control_attack_decay = 0.55`

敌方明显优势时的控制侵蚀速度。

越大：

- 失守更快

### `control_contested_decay = 0.22`

争夺区下的持续侵蚀速度。

越大：

- 边境格更容易从“有主”变成“中立缓冲”

### `takeover_margin = 0.08`

判断敌方是否“明显领先”的优势差值。

越大：

- 更难触发快速侵蚀

## 八、归属与领先者

### `leader`

由 Influence 层决定：

- 当前影响力第一名

它回答的是：

- “谁在这个格子的影响力最强？”

### `owner`

由 Control 层决定：

- 当前真正控制该格的势力

它回答的是：

- “这个格子现在归谁管？”

这两个概念可以不一致。

例如：

- 敌方影响力已经渗透到该格成为第一
- 但旧控制方控制值还没掉光
- 此时 `leader != owner`

这正是边境持续斗争的重要现象。

## 九、争夺区判定

当前争夺区仍按影响力前两名接近程度定义。

设：

- `top1` 第一名影响力
- `top2` 第二名影响力

若满足：

```text
top1 >= claim_threshold
top2 >= claim_threshold
top2 / top1 >= contested_ratio
```

则：

```text
contested = True
```

### 参数说明

#### `claim_threshold = 0.08`

争夺判定中，影响力被认为“足够明显”的下限。

#### `contested_ratio = 0.72`

前两名接近程度阈值。

越大：

- 只有非常接近才算争夺

越小：

- 争夺区会更宽

## 十、viewer 中的表现

viewer 当前用以下方式表达状态：

### 1. 有主格

优先用控制权 `owner` 的颜色着色。

颜色深浅与 `control_points` 相关：

- 控制值越高，颜色越实

### 2. 争夺格

若为争夺区，则按前两名影响力做混色，并加更强边框。

### 3. 无主但有影响格

使用影响力领先方的颜色做较淡着色。

### 4. 纯中性格

显示为中性色。

## 十一、当前行为特征

第二版规则下，通常会出现：

- 稳定核心区
- 稳定后方
- 逐渐推进的外缘
- 中立缓冲带
- 持续 contested 的前线

也就是说：

- 边境不是一步易手
- 前线会拉锯
- 争夺区会长期存在

## 十二、当前局限

虽然第二版已经比第一版合理，但仍然只是 demo 规则。

当前局限包括：

- 不考虑地形阻尼
- 不考虑补给线
- 不考虑对象作为影响源
- 不考虑方向偏置
- 争夺区仍然只由局部前两名关系定义
- 控制值模型仍然比较简化

## 十三、建议的下一步方向

如果后续继续升级，优先可以考虑：

1. 地形对传播和控制恢复的影响
2. 源点补给衰减
3. 连续多步优势才允许夺取
4. 不同势力不同参数
5. 外部事件扰动
