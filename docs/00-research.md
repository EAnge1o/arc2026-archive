# ARC Prize 2026 · 比赛调研

调研日期：2026-10-21。所有事实带证据标签，**不得混用**。

| 标签 | 含义 |
|---|---|
| `HOST` | 比赛主办方在官方页面明文声明（已抓取原文） |
| `VERIFIED` | 从官方开源代码 / 官方 wheel 源码读出 |
| `MEASURED` | 我们自己跑出来的读数 |
| `3P` | 第三方（其他参赛者 / 论文）报告，未独立验证 |
| `INFERRED` | 推理，无实测 |

---

## 0. 三个赛道，先分清楚

`HOST` arcprize.org/competitions/2026 + 两个 Kaggle 比赛页：

| 赛道 | Kaggle slug | 形态 | 奖金 | 截止 |
|---|---|---|---|---|
| **ARC-AGI-2**（新颖推理） | `arc-prize-2026-arc-agi-2` | 代码/Notebook 比赛，静态网格预测 | $700,000 | Entry **10-26**、Final **11-02** |
| **ARC-AGI-3**（流体推理） | `arc-prize-2026-arc-agi-3` | 代码/Notebook 比赛，**交互式游戏 agent** | $850,000 | Entry **10-26**、Final **11-02** |
| **Paper Track** | `arc-prize-2026-paper-track` | 论文 | $375,000（bonus） | 论文 **11-09** |

> ARC-AGI-2 官方页面原文：**"This is a relaunch of ARC Prize 2025."**
> ARC-AGI-3 原文：**"there are three active competitions for ARC in 2026"**。

**当前日期 2026-10-21 → 距 Entry Deadline（10-26）5 天，距 Final Submission（11-02）12 天。**
Entry Deadline 前必须在 Kaggle 上接受规则，**这需要账号凭据**（当前机器上没有）。

---

## 1. ARC-AGI-2 · 合同

### 1.1 数据（`HOST` Kaggle Data 页原文）

| 文件 | 内容 |
|---|---|
| `arc-agi_training-challenges.json` / `-solutions.json` | 训练任务 + 真值 |
| `arc-agi_evaluation-challenges.json` / `-solutions.json` | 验证任务 + 真值（**本地可自测**） |
| `arc-agi_test-challenges.json` | **240 个隐藏任务**，重跑时替换占位符 |
| `sample_submission.json` | 格式样例 |

任务结构：`{"train": [{"input": [[...]], "output": [[...]]}, ...], "test": [{"input": [[...]]}]}`。
网格 1×1 ~ 30×30，值 0–9。

### 1.2 评分（`HOST`）

- 每个 task output 给 **2 次尝试**（`attempt_1` / `attempt_2`），**任一命中即算对**。
- 最终分 = 各 task output 命中的平均值。
- 提交物：根目录 `submission.json`，**所有 task_id 必须出现**，`attempt_1` 和 `attempt_2` 都必须有（哪怕相同）。

### 1.3 Code Requirements（`HOST`）

- **Notebook 提交**，不是 zip。
- **CPU / GPU Notebook 运行时上限都是 12 小时。**
- **禁止联网。** 允许自由公开的外部数据，**包括预训练模型**。
- 提交文件名必须是 `submission.json`。
- 重跑有随机性：重复提交同一份会有 ±10 分钟运行时抖动。

### 1.4 硬件（`HOST`）

> "This competition has access to Kaggle's pool of powerful new **L4x4** machines!
> These machines offer **96GB of GPU memory**."

- L4x4 = 4× L4，**96 GB 显存** → 这是本赛道最大的杠杆：可以本地起一个 30B~70B 量化模型。
- L4x4 **双倍扣 GPU 配额**；且**只允许用于本比赛**的 notebook。
- **L4 session 必须禁网。**

### 1.5 排行榜现状（`MEASURED` 2026-10-21 抓取）

参与：11,494 entrants / 3,332 participants / 3,106 teams / 28,757 submissions。

抓到的榜单头部（Public/Private 页签切换未彻底确认，见 `02-reuse-map.md` §5）：

```
1  Tufa Labs        88.06   57 entries
2  Yi-Chia Chen     84.72   28
3  rabbithole       80.83   120
4  nvbanana         79.17   148
5  Majkel1337       75.56   46
...
26 Daniel Franzen   57.64   10
```

**但公开 notebook 的分数簇在 30~35%**（"ARC-AGI-2 Champion Solution" 30.28、
"CPRS NVARC Apex SOTA Engine v7" 30.56、"Triple-Pass NVARC+ SOTA" 31.39、
"ARC-AGI-2 Candidate Dump" 30.97、"ARC26 NVARC LB33" 29.72）。

> ⚠ **两种可能，必须用读数裁决，不能猜**（见 `05-execution-plan.md` S0）：
> (a) 88.06 是 Public，榜上存在断层式集群；
> (b) 88.06 是 Private，Public 榜顶在 35% 附近。
>
> 无论哪种，**"稳定拿到 30%+" 都是进入前 8 名进度奖（$75k→$15k）的必要条件**。
> 若 85% 可达（$150k bonus + $275k grand prize），则目标完全不同。

### 1.6 公开先例（`3P`）

| 来源 | 方法 | 分数 |
|---|---|---|
| **NVARC**（2025 冠军，I. Sorokin & J.-F. Puget） | 合成数据 + TTT + TRM 组件集成 | 2025 private **24.03%**，$0.20/task |
| the ARChitects（2025 亚军） | 2D-aware masked diffusion LLM + 递归自精炼 + 视角评分 | 16.53% |
| MindsAI & Tufa Labs（2025 季军） | CodeT5-Large 剪枝 660M + TTFT + AIRV + 增强集成 | 12.64%（实际 private 15.42%） |
| ARCANA（arXiv 2607.09059, 2026-07） | 多 agent 程序合成：感知落地 / 假设生成 / 符号执行 / 反思精炼 | **32.5% semi-private**，$0.16/task |
| Poetiq Gemini 3 Pro refinement | 商用 API + 精炼循环 | 31% → 54%（**$31/task**，不可用于比赛） |

**2025 官方技术报告（arXiv 2601.10904）核心结论**：
> "The defining theme of the 2025 competition was the emergence of the **refinement loop** —
> a per-task iterative program optimization loop guided by a feedback signal."

同时报告了一个对我们极其重要的警告：
> "current frontier AI reasoning performance remains fundamentally constrained to
> knowledge coverage, giving rise to **new forms of benchmark contamination**."

→ **不要用外部商用 LLM API 背训练过 ARC 数据的模型**。这既污染分数，
比赛也明确要求"novel tasks"，预训练模型要用就得是**通用**模型 + 我们自己的推理/搜索。

### 1.7 ARC-AGI-2 的可复用开源件

- `github.com/jcole75/arc_2025_mindsai` —— 2025 季军完整方案（MIT），含 Kaggle notebook。
- `github.com/Tufalabs/duck-harness` —— ARC-AGI-3 方案（见 §2），与 AGI-2 不通用。

---

## 2. ARC-AGI-3 · 合同

### 2.1 数据（`HOST` Kaggle Data 页原文）

| 目录 | 内容 |
|---|---|
| `ARC-AGI-3-Agents/` | **官方 agent 框架仓库副本**（`is_done` / `choose_action` / `Swarm`） |
| `arc_agi_3_wheels/` | `arc-agi` 包的离线 wheelhouse |
| `environment_files/` | **25 个公开游戏**（本地可练） |

- 私有集 **110 个游戏**；一半算 Public LB，一半算 Private LB。
- 每帧是 JSON：网格最大 **64×64**，值 **0–15**，坐标原点左上 `(0,0)`。
- 游戏状态：`NOT_FINISHED` / `WIN` / `GAME_OVER`；每个游戏有多个难度递增的关卡。

### 2.2 动作（`HOST`）

`RESET`、`ACTION1`~`ACTION5`、`ACTION6`（需 `(x, y)`）、`ACTION7`。
**每个游戏自己定义哪些动作可用、动作含义不同，agent 必须自己探索。**

### 2.3 评分（`HOST`）

```
per-level score = min(human_actions / agent_actions, 1.0) ** 2
per-game score = 按关卡序号(1-indexed)加权的平均
total score     = 所有游戏分数的算术平均   → 0% ~ 100%
```

human baseline = 首次测试者。**动作数越少分越高，但封顶 1.0** → 不能暴力乱走。

### 2.4 Code Requirements（`HOST`）

- Notebook 提交；**CPU / GPU 上限都是 9 小时**（比 AGI-2 少 3 小时）。
- **禁网**；允许公开预训练模型。
- **提交文件自动生成** —— 只要 agent 对任意游戏采取过动作，就为全部游戏生成提交文件。

### 2.5 硬件（`HOST`）

> "we've added **RTX 6000** machines to the ARC-AGI-3 hardware pool! Kaggle uses machine type **g4-standard-48**."

g4-standard-48 = 4× RTX Pro 6000 Blackwell，**96 GB 显存**。
**只有挂在 ARC-AGI-3 的 notebook 能用 RTX**，别处使用会被 Kaggle 审核处罚。

### 2.6 排行榜现状（`MEASURED` 2026-10-21 抓取）

参与：17,846 entrants / 5,042 participants / 4,566 teams / 55,392 submissions。
榜单密集分布在 35~39%，头部（rank 16 = Daniel Franzen 38.85）之上还有 15 队，
**Public 榜顶约 41~42%**。

Milestone 2（9-30）前三名的公开对比（Kaggle 讨论区 `744792`）：

| | dfranzen | lordhansolo | sirikilohit |
|---|---|---|---|
| Public LB | **27.89** | 23.84 | 22.53 |
| 方案 | **全部**跑 Tufa Labs 的 **Duck harness** + **TAAF**，服务端 **Qwen3.8-Flash-Next** | 同 | 同 |
| 模型量化 | `Intel/Qwen3.8-Flash-Next-W4A16-AutoRound`（AutoRound W4A16 + BF16 PLE） | 同 | 同 |
| KV pool | 1,011,264 tok | 1,417,100 tok | 1,004,288 tok |
| 上下文（server/harness） | 139,264 / 131,072 | 147,072 / 127,488 | 69,632 / 69,632 |
| 并发游戏数 | 10 | 14 | 16 |
| 调度 | 每游戏先 2,400s 切片，之后 **UCB 调度**给"每 token 清关数"最高者 | 同 | 同 |
| 上下文管理 | 118k 截断 → 一次砍到 ~59k；150 assistant 消息上限，泄到 120 | ~126k 截断 → 目标 81,536 tok | 69,632 起始 |
| 跨关卡继承 | history 保留；Python 函数保留整个游戏 | history + **保存的 Python 模块**保留 | history 保留 |
| 提示词 | Tufa system prompt + 补丁 | 加了**关卡交接指引**、新关卡提示 | 重写 system prompt + 策略审计 |

### 2.7 ARC-AGI-3 的可复用开源件 ⭐ 最重要

**`github.com/Tufalabs/duck-harness`（Apache-2.0，2026-06-30 开源，Milestone 1 冠军方案）**

```
duck-harness/
├── ARC3-Inference/                 # The Duck —— 推理 harness
│   ├── inference/
│   │   ├── agent/tool_agent.py           (91 KB) OpenAI 兼容 tool-calling duck
│   │   ├── agent/python_tool_sandbox.py  (19 KB) 隔离 Python 工具运行时
│   │   ├── agent/prompts.py              (14 KB) 提示词
│   │   ├── agent/action_names.py         UP/DOWN/LEFT/RIGHT/SPACE/MOUSE(row,col)
│   │   ├── agent/vision_context.py
│   │   ├── framework/solver.py           (50 KB) TAAF solver 适配器 / 动作执行 / viewer 事件
│   │   ├── framework/run.py              (53 KB) CLI 入口 + 部署设置
│   │   ├── framework/kaggle.py           (18 KB) Kaggle 部署
│   │   ├── tools/eval.py                 (29 KB) TAAF 打分导出
│   │   ├── tools/significance.py         (32 KB) 配对显著性检验 ⭐
│   │   ├── tools/traces.py               (29 KB) trace 导出
│   │   └── utils/segmentation.py         连通域分割（棋盘对象哈希 / 边界 / 包含 / 邻接）
│   ├── configs/inference.json
│   ├── viewer/                          本地 run 查看器（board / action / reasoning）
│   └── Makefile                         (27 KB) server / interactive / sbatch / kaggle-duck
├── tufa-arc-agi-framework/         # TAAF —— Benchmark / GameAPI 执行框架
│   └── src/taaf/{benchmark,game_api,game,deploy_kaggle,deploy_slurm,solver,...}.py
├── taaf-duck-harness-kaggle-share.ipynb   # ⭐ Kaggle 提交 notebook 模板
└── example-run/                     # 一份完整 benchmark run（25 官方游戏 × 20 pass）
```

**这套东西的关键能力（正好是我们缺什么）：**
1. `tools/significance.py`：按 game 配对、bootstrap 90% 区间、TAAF 配对检验，
   判定门槛 `P(true_delta > 0) >= 0.90`。**这就是我们缺的那个"σ 先于比较"工具。**
2. `make kaggle-duck`：把 TAAF + ARC3-Inference 打成 Kaggle dataset，推 notebook，
   挂模型 + vLLM wheelhouse dataset。**Kaggle 提交流程已实现。**
3. `viewer/`：本地可视化每局的棋盘、动作、模型推理。**调试 agent 的必需品。**
4. `SIMULATE_COMPETITION_ARCADE=true` + `COMPETITION_CLONE_RUNS=110`：
   本地内联模拟 110 局竞赛环境，**不必等 Kaggle 重跑就能抓提交期问题**。

**Kaggle 提交 notebook 的机制（从 notebook 源码读出，`VERIFIED`）：**

```
1. 环境探测：KAGGLE_IS_COMPETITION_RERUN → 真实重跑时关掉诊断、启用软 deadline
2. 从 competition wheelhouse 离线装 arc-agi：
   pip install --no-index --find-links \
     /kaggle/input/competitions/arc-prize-2026-arc-agi-3/arc_agi_3_wheels arc-agi
3. 定位 source bundle：递归找标记文件 taaf-kaggle-bundle.json（不写死挂载路径）★
4. 解析每个挂载输入的真实路径（/kaggle/input/<slug> 或 /kaggle/input/datasets/<owner>/<slug>）
5. 把 bundle 里各 repo 的 src/ 写进 sys.path + .pth，并跑 setup_commands.json
   （装 wheel、拉模型权重、起 vLLM server）
6. 反序列化 deploy_target.pkl + benchmark_initial.pkl（★真正的题面在这里）
7. ★自定义钩子：改 bm / bm.games / bm.solver
8. 跑 benchmark → 写 /kaggle/working
```

> ★ **第 3 步和第 6 步是整个赛道的关键**：
> 隐藏的 110 个游戏藏在 `benchmark_initial.pkl` 里，notebook 反序列化它就能拿到。
> `deploy_target.pkl` 决定部署形态。

---

## 3. 两条赛道的对比（决策用）

| 维度 | ARC-AGI-2 | ARC-AGI-3 |
|---|---|---|
| 提交形态 | 生成 `submission.json`（2 次尝试/题） | 自动生成（只要动过手） |
| 运行时上限 | 12 h | 9 h |
| 评测规模 | 240 题 / 259 输出 | 110 局 × 多关卡 |
| 本地可测性 | ⭐⭐⭐ **evaluation 集有真值，可离线自测** | ⭐ **只有 25 个公开游戏，私有集无真值** |
| 迭代速度 | 快（本地 CPU 就能跑） | 慢（每次真实读数要烧 Kaggle GPU 配额） |
| 开源基线 | NVARC / MindsAI（2025） | ⭐ **duck-harness + TAAF（冠军级，Apache-2.0）** |
| 我们已有 agent 资产的复用度 | 中（要新写 solver） | ⭐⭐⭐ **高（agent harness / vLLM / notebook / 配额管理全部通用）** |
| SOTA 量级 | 未知（35%? 88%?） | ~41% |
| 纯靠提示词能拿的分 | 低 | 高（开源 harness 直接就 33%+） |
| 进度奖 | 前 8 名 $75k→$15k | 前 5 名 $40k→$5k |
| 大奖 | 85% → $150k bonus + $275k grand prize | 100% → $700k grand prize（无人达到） |
| 论文赛道 | 可文档化任一预测赛道 | 同左，**11-09 截止** |

---

## 4. 未解决 / 需要裁决

| # | 问题 | 影响 | 裁决方式 |
|---|---|---|---|
| U1 | Kaggle 凭据 | **一切的前提** | 用户提供 `KAGGLE_API_TOKEN` / `kaggle.json` |
| U2 | ARC-AGI-2 榜单 88.06 是 Public 还是 Private | 目标分数差 2.5 倍 | 登录后读榜 / 提交一次看分数 |
| U3 | AGI-2 到底能不能本地跑 LLM | 决定 12h 怎么花 | 读 competition data + 试跑 |
| U4 | ARC-AGI-3 私有游戏的 `benchmark_initial.pkl` 在重跑时才出现 | 决定本地能不能测私有集 | 不能。只能用 25 公开局 + Kaggle 实测 |
| U5 | 两赛道各自的 GPU 配额规则 | 决定我们能跑多少次实验 | 读 `GetAcceleratorQuotaStatistics` |
| U6 | 团队合并 / 人数上限 | 影响能否组队 | 读 Rules 页 |
| U7 | 论文赛道是否参加 | 11-09 截止，需要提前留出写作时间 | 用户决定 |

---

## 5. 复用性总账（`C:\kaggle` + `C:\2k\kgg`）

> **重要更正**：用户记忆中"研究过的 agent"全部位于 `C:\kaggle` 与 `C:\2k\kgg`。
> 经全量 grep 验证：
>
> - `C:\2k\kgg\{arc-evolution-agent, OAIC2026_final_by_BZT_7th, smoke-agent,
>   Torine-hackathon-agent-ts, agentic-software-factory}` 里的 "ARC" 指的是
>   **ARC-Bench（api.arc-bench.com）** —— 一个"用 requirements.yaml 生成 Web 应用、
>   用 Playwright 判分"的 Agent 软件工厂黑客松。**与 ARC-AGI 网格任务毫无关系。**
>   （`smoke-agent/agent/grid_probes.py` 是**电子表格**单元格语义；
>   `volo-factory-finals/scripts/arc_read.py` 是 ARC-Bench CLI 封装，都不是网格 ARC。）
> - `C:\kaggle\gemma4-agent` 是 **Gemma 4 Developer Agent** 比赛（SWE-bench 式），
>   也不是 ARC-AGI。
>
> **结论：两处都没有任何 ARC-AGI 的求解器代码。可复用的是工程方法与 Kaggle 基础设施，
> 不是领域逻辑。** 详见 `02-reuse-map.md`。
