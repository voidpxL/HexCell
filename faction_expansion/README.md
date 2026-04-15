# Faction Expansion

一个独立于 `hexcell/` 底座的 demo，用来观察“传播 + 衰减 + 竞争 + 控制权侵蚀”下的势力扩张与边境持续斗争。

![Faction Expansion Demo](../docs/assets/faction_expansion.gif)

## 运行

```powershell
python -m faction_expansion.demo
```

如果你修改了参数或交互，也可以重新生成 README 中的演示 GIF：

```powershell
python -m faction_expansion.generate_gif
```

## 当前模型

这个 demo 现在有两层状态：

1. `influence`
   每个格子同时保存多个势力的影响力强度
2. `control`
   每个格子保存当前控制方和控制稳固度

这意味着：

- 某格可能影响力领先者已经变化
- 但控制权还没丢
- 或者某格已经被打成无主，但仍在持续争夺

## 规则概念

- 势力从源点持续注入影响力
- 影响力向邻域传播，并保留一部分旧值
- 不同势力在同一格会相互压制，但不会轻易把对方瞬间清零
- 边境格如果前两名势力足够接近，会进入争夺态
- 争夺态会持续侵蚀控制值
- 控制值耗尽后，格子先中立化，只有在明显优势下才重新被占领

## 交互

- 左键点击：查看某个格子的影响力分布和控制状态
- `space`：执行一步
- `p`：播放/暂停
- `r`：重置到初始源点

## 你会看到什么

- 源点附近的稳定核心区
- 向外扩张的势力范围
- 边境上的中立缓冲带
- 长时间保持争夺的前线区域

## 相关文档

- [`../docs/reports/05_faction_expansion_design.md`](../docs/reports/05_faction_expansion_design.md)
- [`../docs/reports/06_faction_expansion_rule_spec.md`](../docs/reports/06_faction_expansion_rule_spec.md)
