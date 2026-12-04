# ARC Prize 2026 · 官方合同与资源核算（已验证）

> 抓取时间：2026-10-21。本文件所有条目来自 **Kaggle API / MCP / 官方前端 bundle**，
> 不是二手笔记。每条标 `VERIFIED`。

---

## 1. 比赛配置（来源：`competitions.CompetitionService/GetCompetition`）

### 1.1 ARC-AGI-2（`competitionId = 133469`）

| 字段 | 值 | 含义 |
|---|---|---|
| `deadline` | `2026-11-02T23:59:00Z` | 最终提交截止 |
| `teamMergerExplicitDeadline` | `2026-10-26T23:59:00Z` | 队合并截止 |
| `prohibitNewEntrantsExplicitDeadline` | `2026-10-26T23:59:00Z` | **新参赛者禁止加入截止** |
| `kernelsPublishingDisabledDeadline` | `2026-10-26T23:59:00Z` | **notebook 停止发布** |
| `leaderboardPercentage` | `50` | Public 榜用 50% 测试数据 |
| `maxDailySubmissions` | **`1`** | **每天只能提交 1 次** |
| `numScoredSubmissions` | **`2`** | **只有 2 次提交计入评奖** |
| `maxTeamSize` | `5` | 队人数上限 |
| `maxCpuRuntimeMinutes` / `maxGpuRuntimeMinutes` | `720` / `720` | **12 小时**，CPU 与 GPU 同上限 |
| `requiredSubmissionFilename` | `submission.json` | |
| `onlyAllowKernelSubmissions` | `True` | 只能提交 notebook |
| `usesSynchronousReruns` | `True` | 提交时同步重跑 |
| `rerunMaxStaggerMinutes` | `10` | 重跑抖动 ±10 分钟 |
| `rulesRequired` | `True` | **必须先 accept 规则** |
| `requiresIdentityVerification` | `True` | **账号需要身份验证**（用户侧确认） |
| `hasSolution` | `True` | 论文赛道可用 |
| `totalTeams` / `totalSubmissions` | `3121` / `28910` | |
| `reward` | `USD 700000`，`$550,000 guaranteed; $150,000 bonus prize.` | |

> ⚠ **`maxDailySubmissions = 1` + `numScoredSubmissions = 2`** 是本赛道最硬的约束：
> 12 天最多约 12 次提交机会，只有 2 次计入评奖。
> → **每一次提交都必须是有准备的**；不能靠"多刷几次取最好的"。

### 1.2 比赛数据文件（`competition_list_files`，`VERIFIED`）

```
arc-agi_evaluation_challenges.json    984,679
arc-agi_evaluation_solutions.json     223,838
arc-agi_test_challenges.json         1,015,295   <- 占位符，重跑时替换为 240 个隐藏任务
arc-agi_training_challenges.json    4,010,050
arc-agi_training_solutions.json       658,743
sample_submission.json                  19,936
```

> 📌 **ARC-AGI-2 的数据只在 Kaggle 上**：
> `github.com/fchollet/ARC-AGI` 里的 `data/` 是 **ARC-AGI-1**（400 训练 + 400 评估），
> **不是 ARC-AGI-2**（ARC-AGI-2 = 1000 训练 + 120 评估 + 240 隐藏）。
> 已 clone 到 `ref/arc_agi_1_official/`，只作 sanity 用，**不作开发集**。
>
> ⚠ **占位符文件泄露了隐藏集的形状（`VERIFIED`）**：
> `arc-agi_test_challenges.json` 的 240 个 task **全部来自那 1000 个训练任务**
> （交集 = 240/240），且测试条目**不带 `output` 键**。
> 真实重跑文件形状完全一致：**240 任务 / 259 个测试输出**，
> 分布为 **223 个任务 1 个输出 / 15 个任务 2 个 / 2 个任务 3 个**。
>
> → 由此得到**与比赛同构的三分法**（`tools/eval_arc2.py` 已实现）：
>
> | split | 来源 | 任务 / 输出 | 用途 |
> |---|---|---|---|
> | **dev** | 训练集去掉占位符那 240 个 | 760 / 817 | 拟合 DSL |
> | **val** | 官方 evaluation 集（与训练集不相交） | 120 / 172 | 选型 |
> | **proxy** | 占位符那 240 个（形状与隐藏集完全一致） | 240 / **259** | 最终体检 |
> | train | 全部 1000 | 1000 / **1076** | 与公开基线对比 |

---

## 2. GPU 配额经济学 ⚠ **本次参赛最硬的约束**

来源：`MCP get_accelerator_quota`（`VERIFIED`, `MEASURED` 2026-10-21）：

```
quota_refresh_time  : 2026-10-24T00:00:00Z
gpu_quota.time_used : 19808.241 s   (= 5.50 h, 已被 gemma4 项目用掉)
gpu_quota.total     : 108000 s      (= 30.0 h / 周)
tpu_quota.total     : 72000 s       (= 20.0 h / 周)
```

### 2.1 扣费规律（来自 gemma4 项目的实测，`VERIFIED`）

> v9 实测：墙钟 20.8 min，配额消耗 62.2 min，**比值 ≈ 3.0**，机器是 4×NVIDIA L4。

→ **配额消耗 ≈ 墙钟时长 × GPU 张数（4 卡时约 3×，不是 4×，因启动与空闲不计满）**。

### 2.2 可支配预算

| 时间窗 | 额度 |
|---|---|
| 现在 → 10-24 刷新前 | 108000 − 19808 = **88192 s ≈ 24.5 GPU-h** |
| 10-24 刷新后 | +30 GPU-h |
| **全程（到 11-02）** | **≈ 54.5 GPU-h** |

### 2.3 换算成"能跑几次"

| 赛道 | 机器 | 单次墙钟 | 单次配额 | 能跑几次 |
|---|---|---|---|---|
| AGI-2 | 4×L4 | 12 h（上限） | ~36 GPU-h | ❌ **一次都跑不满**（> 24.5） |
| AGI-2 | 1×T4/P100 | 12 h（上限） | ~12 GPU-h | ✅ 全程 4 次 |
| AGI-2 | 4×L4 | 2 h | ~6 GPU-h | ✅ 全程 9 次 |
| AGI-3 | 4×RTX Pro 6000 | 2.4 h（Tufa 参考跑） | ~7-9.6 GPU-h | ✅ 全程 6-7 次 |
| AGI-3 | 1×RTX Pro 6000 | 9 h（上限） | ~9 GPU-h | ✅ 全程 6 次 |

### 2.4 由此得出的三条硬规则

1. **不要用 4× 卡跑满 12 小时。** 单次 4 卡满跑 = 36 GPU-h = 全部剩余额度的 2/3。
2. **单卡跑满 12 h 是 AGI-2 的主力形态**（12 GPU-h/次），4 卡只用于短跑。
3. **每一次 Kaggle 重跑都是不可再生的资源。** → 提交前必须过本地门禁；
   → 实验必须单变量；→ 必须先测 σ。

> 📌 **AGI-3 的每次完整评测都要烧 7-10 GPU-h。** 我们全程只能做 **6 次左右**。
> 这意味着：**σ 测量、第一次端到端、以及最终提交，各占一次**，中间的变体
> 必须靠**本地 25 公开局**做筛选，不能靠 Kaggle。

---

## 3. 排行榜实况（`MEASURED` 2026-10-21，`tools/snapshot_lb.py`）

### 3.1 ARC-AGI-2 公共榜（Public，50% 测试数据，3122 队）

```
rank     1:   88.06  Tufa Labs          ← 唯一断层
rank     2:   84.72  Yi-Chia Chen
rank     3:   80.83  rabbithole
rank     5:   75.56  Majkel1337
rank    10:   70.83  Dawid Kopiczko
rank    20:   64.31  matu997
rank    50:   42.36  Varstern 6037
rank   100:   33.61  gurume
rank   200:   32.22  Ahmet Pamuk
rank   500:   31.39  Thomas #2
rank  1000:   30.56  Prabhav Semwal
```

> **`overridePublic=true` 与 `false` 返回完全相同的数据**，键名固定为
> `publicLeaderboard`。→ **88.06 就是公共（半私有）榜的头部**。
>
> ⚠ **形状是"断层 + 大簇"**：
> - 断层：rank 1-20 从 88 掉到 64；
> - 大簇：**rank 100-3122 全挤在 30-33%**（2283/3122 队有分）——
>   这就是公开 notebook 全是 2025 冠军方案变体的那个簇。
>
> 📌 **进度奖（第 8 名 ≈ 71.81 分）在 12 天内几乎不可达。**
> AGI-2 的现实目标改为：**进前 50（≈42%）+ 拿到可公开的方案与 writeup**，
> 而不是争进度奖奖金。**AGI-2 是练习场与信誉资产，不是奖金来源。**

### 3.2 ARC-AGI-3 公共榜（4566 队）

```
rank     1:   68.91  Tufa Labs
rank     2:   67.49  Yi-Chia Chen
rank     3:   52.82  Team Turducken
rank     5:   49.85  the last dance
rank    10:   43.94  NVARC3
rank    20:   37.92  Tong Hui Kang
rank    50:   34.99  pensukesan
rank   100:   33.46  NilsySKillzy
rank   200:   32.52  tact
rank   500:   30.71  HINAGI
rank  1000:   28.69  Nguyen Tran Thanh Binh
```

> **形状比 AGI-2 好得多：顶部 68.91 之后是一大片 30-38 的稠密区。**
> - **进度奖只有前 5 名**（$40k/$15k/$10k/$5k/$5k）→ **第 5 名 ≈ 49.85 分**。
> - **第 3 名 52.82 与第 10 名 43.94 之间只隔 9 分** → 这段是可以靠
>   "模型 + 上下文 + 调度 + 提示词"四个已知杠杆吃下来的。
> - 稠密区 30-33 = 所有人复制的 duck-harness 分数。
>
> 📌 **AGI-3 才是奖金赛道。** 目标设定：
> **短期 35-40（前 20~50），中期 50+（前 5，进奖金区）。**
> 这个差距 ≈ 第 1 名到稠密区的距离，而**第 1 名到第 3 名的差距是 16 分**，
> 说明头部有我们还没看到的东西 → 但 3→10 的 9 分是公开杠杆能覆盖的。

### 3.3 公开 notebook 分数簇

`ARC-AGI-2 Champion Solution` 30.28 · `CPRS Apex SOTA Engine v7` 30.56 ·
`Triple-Pass NVARC+ SOTA` 31.39 · `ARC-AGI-2 Candidate Dump` 30.97 ·
`ARC26 NVARC LB33` 29.72 · `Fine-tuning NVARC` 29.17 · `ARC AGI2 LB33.89` 30.14

→ 公开 notebook 全是 2025 冠军方案的变体，**簇在 30% 上下**，
**正好落在榜上那个大簇里** → 复制公开 notebook = 30% = 榜上第 200-1000 名。

### 3.4 Milestone 2（9-30）前三名公开对比（讨论区 744792）

| | dfranzen | lordhansolo | sirikilohit |
|---|---|---|---|
| Public LB | **27.89** | 23.84 | 22.53 |
| 方案 | **全部** = Duck harness + TAAF + `Qwen3.8-Flash-Next` | 同 | 同 |
| 量化 | `Intel/Qwen3.8-Flash-Next-W4A16-AutoRound`（W4A16 + BF16 PLE） | 同 | 同 |
| KV pool | 1,011,264 tok | 1,417,100 tok | 1,004,288 tok |
| server / harness 上下文 | 139,264 / 131,072 | 147,072 / 127,488 | 69,632 / 69,632 |
| 并发局数 | 10 | 14 | 16 |
| 调度 | 每局先 2,400 s 切片，之后 **UCB** 给"每 token 清关数"最高者 | 同 | 同 |
| 上下文管理 | 118k 截断 → 一次砍到 ~59k；150 assistant 上限，泄到 120 | ~126k → 81,536 tok | 69,632 起始 |
| 跨关卡继承 | history + **Python 函数**保留整个游戏 | history + **保存的 Python 模块** | history |
| 提示词 | Tufa system prompt + 补丁 | 加**关卡交接指引** | 重写 + **策略审计** |

> ⚠ Duck harness 默认配置（`configs/inference.json`）只有 `context_window: 32768`、
> `concurrent_jobs: 32`、`model_name: vrfai/Qwen3.6-27B-FP8`。
> **前三名都把上下文和 KV pool 拉到 7-10 倍** → **这是最明确、最便宜的提升杠杆**
> （配置项，不用改代码）。

---

## 4. Kaggle API 访问图谱（本次摸出来的，`VERIFIED`）

### 4.1 三条可用通道

| 通道 | 端点 | 凭据 | 能做什么 |
|---|---|---|---|
| **REST v1** | `https://www.kaggle.com/api/v1/...` | `Authorization: Bearer KGAT_...` | 读比赛列表、下载数据（需 accept） |
| **内部 i/** | `https://www.kaggle.com/api/i/<Service>/<Method>` | 同上 | 读比赛配置、读榜单 |
| **MCP** | `https://www.kaggle.com/mcp`（JSON-RPC over SSE） | 同上 | **76 个工具**，含 `list_submission_episodes`、`get_episode_agent_logs`、`get_episode_replay`、`get_accelerator_quota`、`create_code_competition_submission` |

### 4.2 关键内部路由（从前端 bundle 扫出来）

```
competitions.CompetitionService/GetCompetition
competitions.LeaderboardService/GetLeaderboard
competitions.UserService/AcceptRules            <- 401：API token 不够，需要 web 会话
kernels.KernelsService/AcceptKernelCompetitionRules  <- 同上
competitions.TeamService/AcceptTeamMerge
```

### 4.3 ⚠ accept 规则的结论

- API token 读操作全部正常（榜单、配额、比赛配置）。
- **accept 规则是写操作，API token 返回 `401 UNAUTHENTICATED`**（路由存在，不是 404）。
- 浏览器当前是**匿名会话**（`CLIENT-TOKEN` 里 `anon: true`）。
- **→ 必须由用户在浏览器里登录 Kaggle 账号 `flagg111` 后点击接受。**
- 工具已就绪：`tools/accept_rules.py`（API 路径）、`tools/probe_auth.py`（诊断）。

### 4.4 `machine_shape` 命名坑（从 gemma4 项目继承，`VERIFIED`）

`L4x4` 和 `NvidiaL4x4` 都会被 Kaggle **静默丢弃**并回落默认 GPU。
唯一正确写法是 **`NvidiaL4`**（字面像 1 张，实际是 4 张）。
**规矩：push 之后立刻读回 `machineShape`；判断形状的唯一依据是容器内
`torch.cuda.device_count()`。**

ARC-AGI-2 用 `NvidiaL4`；ARC-AGI-3 用 `g4-standard-48`（4× RTX Pro 6000）。
TAAF 的 `deploy_kaggle.py` 已有 `machine_shape = accelerator` 的处理，
但**我们必须读回验证**，不能只看 push 成功。

---

## 5. 可直接复用的离线资产（`VERIFIED`）

### 5.1 `C:\kaggle\ref\wheelhouse.zip` —— 867 MB，**完整 vLLM 服务栈（py3.12）**

```
vllm-0.19.1 (cp38-abi3)   transformers-5.13.1   tokenizers-0.22.2
safetensors-0.8.0         xgrammar-0.2.5.post1  outlines_core-0.2.11
llguidance-1.3.0           partial_json_parser   bitsandbytes-0.46.1
flashinfer_python-0.6.6   compressed_tensors    apache_tvm_ffi
nvidia_cudnn_frontend     xgrammar/outlines 的 tool-call 约束支持
openai_harmony-0.0.8      gpt-oss / harmony 格式
```

→ **AGI-3 与 AGI-2 都需要"禁网环境下本地起一个 OpenAI 兼容服务"**，
这个 wheelhouse 正好覆盖。**不需要联网 pip install。**

### 5.2 `ref/duck-harness`（Apache-2.0）—— AGI-3 冠军级基线

| 组件 | 路径 | 用途 |
|---|---|---|
| Duck agent | `ARC3-Inference/inference/agent/tool_agent.py` (91 KB) | tool-calling 主体 |
| Python 沙箱 | `agent/python_tool_sandbox.py` (19 KB) | 单次调用的隔离解释器 |
| 提示词 | `agent/prompts.py` (14 KB) | system prompt |
| 分割 | `utils/segmentation.py` | 连通域 / 对象哈希 / 邻接 |
| TAAF | `tufa-arc-agi-framework/src/taaf/` | Benchmark / GameAPI / Kaggle 部署 |
| **Kaggle 部署** | `taaf/deploy_kaggle.py` (37 KB) | 打 source dataset、渲染 notebook、push |
| **显著性检验** | `inference/tools/significance.py` (32 KB) | 配对检验 + bootstrap + `P(Δ>0)≥0.90` |
| **本地模拟器** | `--deployment-target inline` + `SIMULATE_COMPETITION_ARCADE=true` + `COMPETITION_CLONE_RUNS=110` | **零配额复现 110 局提交环境** |
| Viewer | `ARC3-Inference/viewer/` | 本地看棋盘 / 动作 / 推理 |

### 5.3 `ref/arc_agi_3_agents`（官方 ARC-AGI-3-Agents 仓库）

`agents/agent.py`（`is_done` / `choose_action`）、`agents/swarm.py`、
`agents/templates/{reasoning_agent,llm_agents,multimodal,langgraph_*}.py`。
**官方框架的参考实现**，可与 Duck 交叉验证。

---

## 6. 当前状态与阻塞

| 项 | 状态 |
|---|---|
| Kaggle 认证 | ✅ `flagg111`（user_id 27100225），读操作全部可用 |
| **accept 规则** | ❌ **阻塞**：需用户在浏览器登录后接受（死线 10-26） |
| 比赛配置 / 榜单 / 配额 | ✅ 已抓取并落盘 `evaluations/` |
| AGI-2 公开数据 | ✅ `ref/arc_agi_official`（training + evaluation，含真值） |
| AGI-2 本地基线 | ✅ 评测循环跑通；当前 DSL 覆盖度 **0/419**（诚实读数） |
| AGI-3 基线 | ✅ duck-harness + TAAF + 官方 agents 仓库就位 |
| 离线 serving 栈 | ✅ `C:\kaggle\ref\wheelhouse.zip`（vllm 0.19.1 / py3.12） |
| 本机 GPU | ⚠ RTX 3060 Laptop **仅 6 GB** → 本地跑不动 27B，只能做 CPU 侧的验证 |
