# 数据处理与智能融合组代码与文档规范仓库

本仓库用于维护数据处理与智能融合组的统一研发规范，覆盖 Python、C/C++、MATLAB 项目，以及交通雷达、无人机避障雷达、雷视融合、IMU+雷达融合等产品线。

这套规范不是单纯的代码风格手册，而是一套面向“人类开发者 + AI 开发代理”的治理体系，重点约束以下风险：
- AI 高频生成代码导致的结构膨胀、重复实现和边界漂移。
- 代码、接口、实验结论与文档长期失真。
- 产品仓、公共库和实验仓之间的职责混乱。

文档策略采用“两层制”：
- 平时只维护轻量但可追溯的小文档和核心主文档。
- 需要汇报、交付、评审或交接时，再按需合成一份详略得当的 `DETAILED_README`。

## 仓库定位

- `standards/`：正式规范。包含组级总规范、语言规范和产品线规范。
- `governance/`：治理制度。包含 review 节奏、重构机制和 AI 汇总生成文档要求。
- `templates/`：模板资产。包含文档模板、AI 任务模板、评审清单、小文档模板和三类仓库骨架模板。
- `scripts/`：最小自动化工具。用于检查规范文件完整性和关键字段。

## 快速使用

### 1. 新建项目时

根据项目类型复制对应仓库模板：
- `templates/repo/algorithm-library/`
- `templates/repo/product-project/`
- `templates/repo/experiment-project/`

### 2. 为仓库接入 AI 约束

- 保留并按项目实际情况改写根目录 `AGENTS.md`
- 保留并补全项目级 `docs/AI_CONTEXT.md`
- 在任务下发时使用 `templates/ai/AI_TASK_TEMPLATE.md`
- 在开发过程中持续补充 `docs/notes/` 下的小文档

### 3. 需要完整说明书时

- 先确认 `README`、`INTERFACE_SPEC`、`DECISION_LOG`、`AI_CONTEXT` 和 `docs/notes/` 已基本齐全
- 再使用 `templates/ai/DOC_SYNTHESIS_TASK_TEMPLATE.md` 组织输入
- 输出到 `docs/DETAILED_README.md`

### 4. 为仓库接入最小检查

运行：

```powershell
python scripts/check_standards.py --repo-type product-project --target templates/repo/product-project
```

可选仓库类型：
- `algorithm-library`
- `product-project`
- `experiment-project`

## 推荐落地顺序

1. 先采用模板建立新仓库或整理旧仓库目录。
2. 再补齐 `README`、`ARCHITECTURE`、`INTERFACE_SPEC`、`DECISION_LOG`、`AI_CONTEXT` 和 `docs/notes/`。
3. 把评审清单纳入 code review。
4. 把检查脚本接入 CI，只卡关键红线，不做重型门禁。
5. 需要对外汇报、交接或复盘时，再基于代码和小文档生成 `DETAILED_README`。
6. 每周、每月、每季度按治理制度做 review 和结构收敛。

## 使用原则

- 先管结构，再管风格。
- 公共能力优先复用，不允许产品线重复造轮子。
- 文档以代码与仓库内结构化信息为主源，AI 只负责聚合和整理，不负责凭空创造事实。
- 所有 AI 生成代码都要交代变更意图、风险点、测试点和依赖假设。
- 过程文档尽量小而准，完整说明书按需生成。

## 关键入口

- 组级总规范：`standards/L0_GROUP_STANDARD.md`
- AI 约束协议：`AI_RULES.md`
- 简明使用说明：`QUICKSTART.md`
- AI 口令手册：`PROMPT_PLAYBOOK.md`
- 跨项目使用说明：`HOW_TO_USE_IN_OTHER_PROJECTS.md`
- 治理节奏：`governance/REVIEW_AND_RELOAD_POLICY.md`
- 文档生成规则：`governance/AI_DOCUMENTATION_POLICY.md`
- 详细 README 模板：`templates/docs/DETAILED_README_TEMPLATE.md`
- 评审清单：`templates/review/REVIEW_CHECKLIST.md`

## 维护要求

- 规范变更必须同步更新相关模板。
- 模板变更必须保证 `scripts/check_standards.py` 仍可通过。
- 任何新增规范都必须说明它解决什么真实问题，不能为形式而形式化。
