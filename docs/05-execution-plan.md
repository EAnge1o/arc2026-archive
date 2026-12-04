# 执行计划 · ARC Prize 2026

制定日期：2026-10-21（周三）
最终提交截止：**2026-11-02**（12 天）
Entry Deadline：**2026-10-26**（5 天）· 论文截止：**2026-11-09**

---

## 0. 赛道选择（待用户确认，附推荐）

### 推荐：**双线并行，但资源不冲突**

| | ARC-AGI-3（主线） | ARC-AGI-2（副线） |
|---|---|---|
| 稀缺资源 | **Kaggle GPU 配额** | 本地 CPU/GPU + dataset 上传 |
| 是否互相抢资源 | — | ✅ **不抢**（开发期零配额消耗） |
| 到首分的路径 | fork duck-harness，~1 天 | 移植开源 2025 方案，~2-3 天 |
| 与我们现有资产的匹配度 | ⭐⭐⭐ | ⭐⭐ |
| 可复用的开源冠军基线 | ⭐ duck-harness（Apache-2.0） | NVARC / MindsAI（2025） |
| 本地离线评测 | ❌ 只有 25 公开局 | ⭐⭐⭐ **evaluation 集有真值** |

**为什么主线是 AGI-3 而不是 AGI-2：**

1. **它是 agent 赛道**，用户明确说"我之前有研究过的 agent"——
   `C:\kaggle\gemma4-agent` 的整套 Kaggle agent 基础设施（本地 vLLM、
   notebook 生成、kernel 推送、GPU 配额账本、确定性门禁）**逐条通用**。
2. **有冠军级开源基线**：duck-harness 是 Milestone 1 冠军方案，Apache-2.0，
   Milestone 2 前三名全部基于它。**从 0 到 33%+ 只需要 fork + 跑通。**
3. **它自带我们要造的东西**：`significance.py`（配对显著性检验）解决了
   "σ 先于比较"；`viewer/` 解决了"看不到 agent 为什么犯错"；
   `COMPETITION_CLONE_RUNS=110` 解决了"本地测不了私有局"。
4. **AGI-2 是纯代码赛道**，需要新写求解器，12 天内从零做到 30% 风险远高于
   AGI-3 从 33% 往上磨。

**为什么 AGI-2 仍然要做：** 它的开发**不消耗 Kaggle GPU 配额**（evaluation 集公开带真值），
可以与 AGI-3 的配额受限实验**并行**；而且两条赛道可以同时拿进度奖，
Paper Track 也覆盖两者。

---

## 1. 项目骨架

```
C:\arc2026\
├── README.md
├── docs\
│   ├── 00-research.md          ✅ 比赛调研（事实+证据分级）
│   ├── 02-reuse-map.md         ✅ 复用总账
│   ├── 05-execution-plan.md              ← 本文件
│   ├── 04-decisions.md         ADR 决策日志（追加式）
│   └── agent3\                 AGI-3 专项笔记（每次实验一页）
├── ref\                        只读参考（duck-harness 已 clone）
│   └── duck-harness\
├── vendor\                     从 C:\kaggle / C:\2k\kgg **复制**过来的（不改原件）
│   ├── kaggle_tools\           kernel 推送/等待/日志/配额/榜单
│   └── skills\                 shepsci kaggle skill + intellab kernel 生成器
├── src\
│   ├── arc3\                   我们的 AGI-3 改动（fork duck-harness）
│   └── arc2\                   我们的 AGI-2 solver
├── notebooks\                  Kaggle notebook + kernel-metadata.json
├── tools\                      门禁 / 打包 / 提交 / 记录
└── evaluations\
    ├── plan.md                  实验账本（判据先于读数）
    └── attempts\                每次实验一份 JSON
```

**纪律**：`C:\kaggle` 与 `C:\2k\kgg` **只读**。任何移植都做「复制 → 在副本上改」。

---

## 2. 阶段计划

### P0 · 接入（今天 10-21 → 10-22）

| # | 任务 | 完成判据 | 阻塞于 |
|---|---|---|---|
| P0.1 | 拿到 Kaggle 凭据 | `~/.kaggle/kaggle.json` + `KAGGLE_API_TOKEN` 可用 | **用户** |
| P0.2 | 接受两个赛道的规则 | 网页显示 "Joined" | P0.1 |
| P0.3 | 读 GPU 配额 | `GetAcceleratorQuotaStatistics` 读到 `totalTimeAllowed` / `quotaRefreshTime` | P0.1 |
| P0.4 | 读两个榜单（Public+Private） | 存 `evaluations/lb_*.csv` | P0.1 |
| P0.5 | 下载两个 competition data | AGI-2 的 4 个 json + AGI-3 的 wheels/environment_files | P0.1 |
| P0.6 | vendor 化移植 | `vendor/kaggle_tools` 可跑，`vendor/skills` 可用 | — |
| P0.7 | 建 `src/arc3` | duck-harness 拷进来 + LICENSE/NOTICE 保留 | — |

> ⚠ **P0.2 死线 10-26。** 规则不 accept 就不能参赛，**这是唯一不可延后的事**。

### P1 · AGI-3 第一次端到端（10-22 → 10-26）

| # | 任务 | 完成判据 |
|---|---|---|
| P1.1 | 本地跑通 duck-harness | 25 公开游戏能出 score + `diagnostics.html` |
| P1.2 | 重建 Kaggle 依赖 | 自建 source bundle dataset（**不依赖 Tufa 私有 dataset**）+ 模型 dataset + vLLM wheelhouse dataset |
| P1.3 | 推 notebook 并提交 | 拿到**第一个真实 LB 读数**（哪怕 0 分——要证明链路通，不是要分数） |
| P1.4 | AGI-2 本地基线 | 8 对称 + 全局色映射，在 evaluation 集本地打分（已知参考值 9/1076 = 0.84%） |

**P1.3 是整个项目的第一个"真模型读数"**。在此之前所有关于分数的陈述都是 `INFERRED`。

### P2 · 噪声基线 + 单变量（10-26 → 10-30）

| # | 任务 | 完成判据 |
|---|---|---|
| P2.1 | **σ 测量**（AGI-3） | 同配置 ≥2 次重跑，用 `significance.py` 出 Paired delta 与 bootstrap 区间 |
| P2.2 | 第一个变体 | 三选一：**模型** / **并发+UCB 调度** / **上下文管理**。单变量 |
| P2.3 | AGI-2 接入开源基线 | NVARC 或 MindsAI notebook 在本地 evaluation 集出分 |
| P2.4 | AGI-2 第一个变体 | 单变量：DSL 剪枝 / 符号执行 / LLM 验证 |

**采纳门槛统一：提升 > 2σ。** σ 未测出之前，任何"提升"都不算数。

### P3 · 收敛与提交（10-30 → 11-02）

- 每天 1 次提交（两赛道各自配额）。
- 每次提交前跑**零 GPU 门禁**（见 §3）。
- **11-02 前留 6 小时余量做最后一次提交**（重跑有 ±10 min 抖动，别压线）。
- 榜上取最好成绩 → **重跑重提是一等公民操作**（volo 的 `submission_chain.py` 教训）。

### P4 · 论文赛道（11-02 → 11-09，可选）

只有当主赛道稳定后才启动。需要提前留出写 + 截图 + 整理实验数据的时间。

---

## 3. 提交前门禁（零 GPU，秒级，强制）

照抄 `gemma4-agent/src/g4guard` 的范式，重写实现：

| 门禁 | 判 0 的后果 |
|---|---|
| **AGI-2**: `submission.json` 存在、JSON 合法 | 提交直接报错 |
| **AGI-2**: task_id 集合 ⊇ 全部挑战 task_id | 漏题 = 漏分 |
| **AGI-2**: 每个 task 都同时有 `attempt_1` 和 `attempt_2` | 格式校验失败 |
| **AGI-2**: 输出网格是二维 int 数组、值 0–9、尺寸 ≤30×30 | 该题判 0 |
| **AGI-3**: notebook 产出 `/kaggle/working` 下的完整提交 | 白跑一次配额 |
| **通用**: `machine_shape` 写的是**已验证**的名字（`NvidiaL4` = 4×L4；AGI-3 用 g4-standard-48/RTX） | **静默回落**默认 GPU，浪费整轮 |
| **通用**: push 后立刻读回 `machineShape` 核对 | 同上（**只看 push 成功永远发现不了**） |
| **通用**: 禁网 / `enable_internet=false` | 评分环境违规 |
| **通用**: 运行时长估算 < 上限（AGI-2 12h / AGI-3 9h） | 整次提交报错 |
| **通用**: 提交账本追加（`evaluations/ledger.jsonl`，含 SHA-256） | 不知道花了哪些槽位 |

**规则来源**（`VERIFIED`，来自 gemma4 项目的实测教训）：
- `machine_shape` 名字错了 **不报错，静默丢弃**。
- 判断形状的唯一依据是容器内 `torch.cuda.device_count()`。
- `kaggle kernels output` 对 ERROR 状态的 kernel 返回 **404**；
  必须用 `tools/fetch_kernel_log.py` 调 `GetKernelSessionLogsStream` 才能拿到日志。

---

## 4. 两条赛道的实验假设（先写下来，跑完只填数）

### AGI-3

| ID | 假设 | 单变量 | 预期 |
|---|---|---|---|
| H3.1 | 换更大的本地模型（KV pool 越大越好）能提分 | `server.model` / KV pool | Milestone 2 三家都靠 Qwen3.8-Flash-Next + 百万级 KV pool |
| H3.2 | 并发 + UCB 调度比均分切片更省 token | `environment.concurrent_jobs` + 调度策略 | 讨论区明确写"UCB 给清关数最高的游戏加时" |
| H3.3 | 上下文管理（截断阈值 + 保留最近 N 轮 + 跨关卡继承）影响长局 | `context` 配置 | 三家三种做法，均有增益 |
| H3.4 | 关卡交接指引（复用上一关的机制）能提分 | prompt 补丁 | lordhansolo 的做法，23.84 vs 22.53 |

### AGI-2

| ID | 假设 | 单变量 | 预期 |
|---|---|---|---|
| H2.1 | 程序合成 + 符号执行验证 > 纯神经预测 | 整条路线 | 2025 冠军 NVARC 走的就是这条 |
| H2.2 | LLM 出程序 + 验证器筛，比直接出网格更省算力 | 输出空间 | 官方报告："refinement loop"是 2025 的主题 |
| H2.3 | 2 次尝试应分配给**不同族**的解法，而非同族 2 个采样 | 尝试分配策略 | 每题 2 次命中机会是最直接的分数杠杆 |

> ⚠ **H2.3 是最容易被忽略的杠杆**：每题 2 次尝试，任一命中即得分。
> 两次都来自同一族假设 = 白送一半机会。

---

## 5. 风险台账

| # | 风险 | 概率 | 影响 | 缓解 |
|---|---|---|---|---|
| R1 | 拿不到 Kaggle 凭据 | 中 | **全盘阻塞** | 立刻向用户要 token；不要自己找 |
| R2 | 错过 10-26 Entry Deadline | 中 | 无法参赛 | P0.2 优先级最高 |
| R3 | GPU 配额不足 | **高** | 只能跑 1-2 次全量 | 优先做**本地**能验的部分；把全量评测留给最后的候选 |
| R4 | duck-harness 的 Kaggle 部署依赖 Tufa 的**私有 dataset** | **高** | 需重建等价物 | P1.2 专攻此项；自建 source bundle |
| R5 | 私有 110 局在 `benchmark_initial.pkl` 里，本地不可测 | 确定 | 只能靠 Kaggle 实测 | 用 25 公开局 + `COMPETITION_CLONE_RUNS=110` 模拟器 |
| R6 | AGI-2 目标分数定错（35% vs 88%） | 中 | 路线错 | P0.4 读榜即裁决 |
| R7 | 12 天同时做两条线导致两边都半成品 | 中 | 0 分 | **主线只押 AGI-3**；AGI-2 是"有空闲就做" |
| R8 | 复用了被污染的预训练模型 | 低 | 分数虚高 / 违规 | 官方报告已警告"benchmark contamination"；只用通用模型 + 自己的搜索 |

---

## 6. 立即要做的三件事（今天）

1. **拿 Kaggle 凭据** → `~/.kaggle/kaggle.json`，或 `KAGGLE_API_TOKEN` 环境变量。
   （gemma4 项目的 HANDOFF 记着"token 曾在对话里出现过多次"，但**磁盘上没有**，
   `C:\Users\32413\.kaggle\kaggle.json` 不存在，环境变量也没有。）
2. **确认赛道优先级**（本文件 §0 的推荐）。
3. **确认是否组队 / 是否做 Paper Track**（组队 ≤5 人；合并截止 10-26）。

---

## 7. 方法纪律（继承自已付过学费的两场比赛）

1. **判据写在跑之前**，跑完只许填读数，不许改判据。
2. **单变量。**
3. **先测噪声。**
4. **撤回也留档。**
5. **代理裁判不上报为比赛分数。**
6. **README 是给人读的规范，代码才是执行的规则。**
7. **能做成确定性门禁的，不要写成提示词散文。**
8. **永远交付最后一个完整产物，不交付空。**
9. **榜上取最好的一次** → 重跑重提是合法的一等操作。

---

## 8. 读数表（跑完才填）

| 实验 | 日期 | 赛道 | 变体 | 规模 | 分数 | σ | 标签 |
|---|---|---|---|---|---|---|---|
| — | — | — | — | — | — | — | — |

**任何一行在填入之前，都不代表成绩。**
