# Faction Expansion

一个独立于 `hexcell/` 底座的 demo，用来观察“传播 + 衰减 + 竞争”下的势力扩张与前线稳定性。

![Faction Expansion Demo](../docs/assets/faction_expansion.gif)

## 运行

```powershell
python -m faction_expansion.demo
```

如果你修改了参数或交互，也可以重新生成 README 中的演示 GIF：

```powershell
python -m faction_expansion.generate_gif
```

## 规则概念

- 每个格子同时保存多个势力的强度
- 势力从源点持续注入，并向邻域传播
- 每一步都会保留一部分旧强度，同时发生衰减
- 不同势力在同一格会相互压制
- 当前格前两名势力强度接近时，视为争夺区

## 交互

- 左键点击：查看某个格子的势力分布
- `space`：执行一步
- `p`：播放/暂停
- `r`：重置到初始源点
