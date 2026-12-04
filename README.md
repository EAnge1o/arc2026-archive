存档记录本次kaggle

# ARC Prize 2026 参赛存档

Kaggle `arc-prize-2026` 的本地研究成果归档，整理于 2026-12-04。比赛已结束，此处只保留**自研与自测部分**，公开 fork 的代码不入库（仅以 diff 形式记录我们自己的改动）。

## 结果

| 赛道 | 最好成绩 | 排名 | 说明 |
|---|---|---|---|
| ARC-AGI-3 | **30.26** | ≈ #854 / 5,028（11-01 快照） | 铜牌线约 31.5，未获奖；最后一天重抽 25.70，榜单记最好成绩 |
| ARC-AGI-2 | 29.03 | ≈ #1,887 / 3,543（11-06 快照） | 最终一抽 29.31 |

论文赛道 writeup 已于 2026-11-07 提交（1,446 词），配套 notebook 与两个公开数据集均已匿名验证可访问。

## 诚实归因

**没有算法或模型原创。** 论文原话：*"We claim no model novelty."*

- ARC-AGI-3 的 **+27.4 分**来自采用 dfranzen 的公开 Milestone-2 notebook；world-model 记忆、priority scheduling、yield-on-timeout 均非自研。
- 自研 27B harness 峰值 **0.57 分**；自己的改造（调度/硬停）贡献 **+0.4 分**；temperature 0.55 + 预算提示注入线上未复现，最后一抽跌破预注册证伪线。
- ARC-AGI-2 的 solver 为自写代码（31 个假设族），但算法是标准模板，最好成绩来自 NVARC fork。

真正属于本次工作的是**工程排雷与实验方法**：
- 定位两次 0.00 分的根因——competition 模式单 scorecard 的 HTTP 409 竞态，以原子交接文件 + guid 续用修复（ADR-0018→0024）。
- `asyncio.wait_for` 无法中断 executor future，改用 daemon 线程 + `asyncio.wait`（ADR-0026）。
- 完整预注册 + 证伪账本：判据先于读数、单变量、σ 门槛、被推翻决策不删、最后一抽如实记账。
- 首次命中率 93% → 瓶颈是假设覆盖率而非尝试分配（ARC-AGI-2 自测）。

## 仓库内容

| 路径 | 内容 |
|---|---|
| `evaluations/plan.md` | **主账本**（898 行）：全部判据、读数、27 条实验、预注册与证伪 |
| `evaluations/*.json`, `evaluations/lb/` | 基线、gap/misses、Kaggle 榜单快照等证据数据 |
| `docs/04-decisions.md` | **ADR 决策日志**（27 条，含被推翻的决策） |
| `docs/00-research.md` ~ `07-handoff.md` | 调研、合同与预算、复用总账、两条赛道计划、情报、交接 |
| `paper/` | 提交的论文、正文、提交清单、封面图 |
| `src/arc2/` | 自研 ARC-AGI-2 solver（1,480 行，31 个族） |
| `src-arc3-deltas/patches/` | 对 duck-harness 的 5 份 unified diff（只含我们的改动） |
| `src-arc3-deltas/kaggle/` | 自写心跳（gateway 探测、单 scorecard 交接）与 py312 引导 |
| `src-arc3-deltas/tools/`, `configs/`, `build/` | 自写工具链、配置、v13/v14 构建脚本 |
| `tools/` | 自写评测/诊断工具 |

## 来源与许可

公开资产均已标注出处，未复制入本仓库：`ref/duck-harness`（Tufa Labs，Apache-2.0）、dfranzen 的公开 Milestone-2 notebook、NVARC、re-arc-3（MIT）、`vendor/` 下其他比赛的模板。引用详见 `docs/02-reuse-map.md` 与论文 §2/§10。

## 安全说明

归档时已清除所有硬编码的 Kaggle API token（原明文散落在多个脚本与文档中）。**这些 token 可能仍然有效，建议在 Kaggle 账户设置中吊销并轮换。**
