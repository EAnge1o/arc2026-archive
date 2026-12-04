存档记录本次kaggle

# ARC Prize 2026 参赛存档

本仓库归档 Kaggle ARC Prize 2026 参赛过程中的研究与实验记录。归档日期：2026-12-04。仅收录自研与自测部分，公开 fork 的代码不入库（以 diff 形式记录本地改动）。

## 结果

| 赛道 | 最好成绩 | 排名 | 说明 |
|---|---|---|---|
| ARC-AGI-3 | **30.26** | ≈ #854 / 5,028（11-01 快照） | 铜牌线约 31.5，未获奖；最后一天重抽 25.70，榜单记最好成绩 |
| ARC-AGI-2 | 29.03 | ≈ #1,887 / 3,543（11-06 快照） | 最终一抽 29.31 |

论文赛道 writeup 已于 2026-11-07 提交（1,446 词），配套 notebook 与两个公开数据集均已匿名验证可访问。

## 工作归属

ARC-AGI-3 的最终提交基于 dfranzen 公开的 Milestone-2 notebook：world-model memory、priority scheduling、yield-on-timeout 均来自该公开方案。论文亦声明 *"We claim no model novelty."*

本次工作自行完成的部分集中在工程实现与实验方法：

- 自研 27B harness 作为控制臂，峰值 0.57 分；调度与硬停改造贡献 +0.4 分；temperature 0.55 与预算提示注入的线上效应未获复现，最后一抽低于预注册证伪线。
- ARC-AGI-2 solver 为自写代码（31 个假设族），算法采用标准模板；该赛道最好成绩来自 NVARC fork。
- 定位两次 0.00 分的根因——competition 模式单 scorecard 的 HTTP 409 竞态，以原子交接文件 + guid 续用修复（ADR-0018→0024）。
- 实测 `asyncio.wait_for` 无法中断 executor future，改用 daemon 线程 + `asyncio.wait`（ADR-0026）。
- 预注册 + 证伪实验账本：判据先于读数、单变量、σ 门槛、被推翻决策不删、失败读数如实记录。
- ARC-AGI-2 自测：首次命中率 93%，瓶颈为假设覆盖率而非尝试分配。

## 仓库内容

| 路径 | 内容 |
|---|---|
| `evaluations/plan.md` | 主账本（898 行）：全部判据、读数、27 条实验、预注册与证伪 |
| `evaluations/*.json`, `evaluations/lb/` | 基线、gap/misses、Kaggle 榜单快照等证据数据 |
| `docs/04-decisions.md` | ADR 决策日志（27 条，含被推翻的决策） |
| `docs/00-research.md` ~ `07-handoff.md` | 调研、合同与预算、复用总账、两条赛道计划、情报、交接 |
| `paper/` | 提交的论文、正文、提交清单、封面图 |
| `src/arc2/` | 自研 ARC-AGI-2 solver（1,480 行，31 个族） |
| `src-arc3-deltas/patches/` | 对 duck-harness 的 5 份 unified diff（仅本地改动） |
| `src-arc3-deltas/kaggle/` | 自写心跳（gateway 探测、单 scorecard 交接）与 py312 引导 |
| `src-arc3-deltas/tools/`, `configs/`, `build/` | 自写工具链、配置、v13/v14 构建脚本 |
| `tools/` | 自写评测/诊断工具 |

## 来源与许可

公开资产均已标注出处，未复制入本仓库：`ref/duck-harness`（Tufa Labs，Apache-2.0）、dfranzen 的公开 Milestone-2 notebook、NVARC、re-arc-3（MIT）、`vendor/` 下其他比赛的模板。引用详见 `docs/02-reuse-map.md` 与论文 §2/§10。

## 凭据

仓库内脚本通过环境变量或本地 Kaggle 凭据文件读取 API 凭据；归档版本不包含任何 token。
