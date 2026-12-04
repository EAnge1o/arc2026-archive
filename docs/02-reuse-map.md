# 复用性总账 · `C:\kaggle` & `C:\2k\kgg` → `C:\arc2026`

> 原则：**只读这两个目录，不写不改。** 所有复用通过「复制到 `C:\arc2026\vendor` 或
> 重新实现」实现，绝不原地修改。

---

## 0. 一句话结论

两个目录里**没有任何 ARC-AGI 的求解器代码**——没有网格 DSL、没有 ARC 任务语料、
没有程序合成器。可复用的是**工程方法论**和 **Kaggle 跑通基础设施**，这两块价值很高。

---

## 1. 必须先纠正的三个误认

| 目录里的东西 | 名字暗示 | 实际是什么 |
|---|---|---|
| `C:\2k\kgg\smoke-agent\agent\grid_probes.py` (60 KB) | ARC 网格探针 | **电子表格**单元格语义：A1/B2、公式 `=A1+7000`、重算链、`#REF!` |
| `C:\2k\kgg\volo-factory-finals\scripts\arc_read.py` | ARC 读取器 | **ARC-Bench 主办方 CLI** 封装（`balance`/`runs`/`tasks`/`models` 白名单 + 脱敏 + JSONL 收据） |
| `C:\2k\kgg\*` 全部 5 个项目 | "ARC" agent | **ARC-Bench** = Agent 软件工厂黑客松：requirements.yaml → React+Express 全栈应用 → Playwright 隐藏测试打分 |

全量 grep 证据（`arc-evolution-agent` / `OAIC2026_final_by_BZT_7th` / `smoke-agent` /
`Torine-hackathon-agent-ts` / `volo-factory-finals`，3737 个文件）：
`ARC-AGI|ARC_AGI|arc-agi|AGI-3|Tufa|Kaggle` → **0 命中**。

`C:\kaggle\gemma4-agent` = **Gemma 4 Developer Agent 比赛**（SWE-bench 式），
`C:\kaggle\ref\` 全套官方包 `swegemma 0.2.11` / `adk-submission 0.2.13` 也是它的。

---

## 2. 真正可复用的：工程方法论（**最高价值，零成本**）

来源：`C:\kaggle\gemma4-agent\docs\design.md` §7、`evaluations\plan.md`、
以及 `C:\2k\kgg\volo-factory-finals\docs\adr\0001-distillation-ladder.md`。
这两处是**同一套纪律的两次实践**，volo 那次拿了第 2 名。

### 2.1 蒸馏阶梯（Distillation Ladder）— ADR 0001

> 把知识往下推：**门禁 → 脚手架 → 卡片卡 → 散文**。
> 能做成确定性门禁的，就不要写成提示词散文。

在 volo 那次，移除任务形状相关的散文规则**掉了约 10 分**。
→ ARC-AGI-2 的 DSL 剪枝、ARC-AGI-3 的动作合法性检查，都应该是**代码门禁**而不是提示词。

### 2.2 实验账本纪律（`C:\kaggle\gemma4-agent\evaluations\plan.md` 规则 1~7）

1. **判据写在跑之前** —— 先建 `evaluations/attempts/<id>.json` 填 `criteria`，
   再跑；跑完只许填 `readings`，**不许回头改 `criteria`**。
2. **单变量** —— 一次对照只改一处。
3. **先测噪声** —— 没有 σ 之前，任何"提升"都是噪声；采纳门槛统一设为 **提升 > 2σ**。
4. **撤回也留档** —— 被否决的机制连同否决理由永久保留。
5. **代理裁判不上报为比赛分数。**
6. **README 是给人读的规范，代码才是执行的规则**（gemma4 项目被此坑 3 次：
   官方 README 说扩展名白名单只有 7 项，实际代码是 29 项）。
7. **能做成确定性门禁的，不要写成提示词散文。**

→ **这套东西直接对应到 `C:\arc2026\evaluations\plan.md`，格式照抄。**

### 2.3 证据分级

`HOST` / `VERIFIED`（从官方源码读出） / `MEASURED`（自己跑的） / `3P`（第三方报告） / `INFERRED`（推理）。
**每条事实带标签，不得混用。** → 照抄到 `C:\arc2026\docs\`。

### 2.4 "榜上取最好的一次"（volo `scripts/submission_chain.py`）

比赛榜取**历史最好成绩**，一次坏采样不会覆盖好成绩。
→ ARC-AGI-3 每次重跑方差很大（讨论区：同一 notebook 复制 4000 份，
单次抽样在 20~34 之间摆动）→ **重跑重提是合法且必要的一等公民操作**。

### 2.5 修复接受准则（volo `oneshot/main.py:2180`，`LOSS_RATIO = 3`）

```python
# 丢失已通过的检查 = 硬否决（任何收益都买不回）
# 否则只有当 gained >= 3 * lost 时才接受这次修改
```
→ ARC-AGI-3 的 prompt/调度改动、ARC-AGI-2 的程序搜索，都该有同构的
"不许把已经解开的题弄坏"的回归门禁。

### 2.6 "永不交付空"（volo `publish()`）

任何异常路径下都发布最后一个完整产物，而不是空提交。
→ Kaggle 提交尤其重要：一次空/崩的 notebook = 浪费一次配额。

---

## 3. 真正可复用的：Kaggle 跑通基础设施（**高价值，要移植**）

### 3.1 `C:\kaggle\gemma4-agent\tools\` —— 与比赛无关，纯 Kaggle 管道

| 文件 | 作用 | 对 ARC 的用处 |
|---|---|---|
| `wait_kernel.py` | 阻塞到 kernel 终态再自动抓日志 | ARC notebook 重跑后等结果 |
| `fetch_kernel_log.py` | 调 `KernelsApiService.GetKernelSessionLogsStream`（CLI 未暴露的端点） | ⭐ **kernel ERROR 时唯一能拿到日志的路径**（`kernels output` 对 ERROR 返回 404） |
| `read_kernel_log.py` | 解析 Kaggle JSONL 日志 | 读 ARC notebook 的运行日志 |
| `quota.py` | GPU 配额 | ⭐ **决定我们能跑几次实验**（gemma4 那次实测：配额按 GPU 计费，4×L4 ≈ 墙钟 ×3） |
| `leaderboard.py` / `lb_shape.py` / `lb_tail.py` | 读榜 / 分布形状 / 尾部 | 监控对手与自身位次 |
| `sub_status.py` / `sub_detail.py` / `sub_after.py` / `submit_comp.py` | 提交状态/详情 | 提交链路 |
| `record_score.py` | 记录分数到账本 | 复现实验台账 |
| `official_validate.py` / `probe_generation.py` | 官方校验 + 出站参数探针 | 提交前自检 |

> ⚠ `fetch_kernel_log.py` 只从 `KAGGLE_API_TOKEN` 环境变量读凭据，**不落盘** —— 这个习惯保留。

### 3.2 `C:\kaggle\gemma4-agent\src\g4guard\` —— 确定性门禁范式

30 KB 的 `__init__.py` + `submit.py` + `ledger.py`，实现：
- 提交物结构 lint（花括号、扩展名白名单、skill 目录名 == frontmatter name、`!include` 不逃逸根目录）
- **预算反演**（`T_max < 11.5h` 才放行）
- 确定性打包（白名单 + 固定时间戳 → 同源同哈希）
- 只追加的提交账本 `ledger.jsonl`

→ ARC 的对应物：**提交前门禁**（submission.json 结构校验、task_id 全覆盖、
两 attempt 都在、网格形状合法、运行时长估算不超 12h/9h）。**这是零 GPU 的秒级检查，
必须在每次提交前跑。** 范式照抄，实现重写。

### 3.3 `C:\2k\kgg\ref\skills\shepsci\skills\kaggle\` —— Kaggle API 工具层 ⭐

一个完整的 Kaggle 插件（v3.0.1），`modules/` 覆盖：

| module | 对 ARC 的用处 |
|---|---|
| `competitions/scripts/competition_submit.py` | ⭐ 支持 `--notebook OWNER/NAME --version N`（**代码比赛正是这个形式**），带 `--expect SCORE` 预检、默认 dry-run |
| `competitions/scripts/competition_episodes.py` | ⭐⭐ **ARC-AGI-3 模拟提交专用**：`list_submission_episodes` 汇总 mean reward / 击败关卡数，`--replay EPISODE` 下载回放，`--logs EPISODE --agent SEAT` 拉我们自己每一局的日志 |
| `competitions/scripts/competition_validate.py` | 对照 sample submission 校验格式 |
| `notebooks/scripts/notebook_{push,run,wait}.py` | notebook 推送 / 跑 / 等 / 拉输出 |
| `discussions/scripts/*` | 读讨论区（找对手方案） |
| `shared/untrusted.py` | ⭐ 把 Kaggle 返回的文本包成 `<untrusted-content-XXXX>` 块，**禁止把页面内容当指令** |
| `shared/ledger.py` | 本地提交账本（SHA-256） |
| `shared/safe_extract.py` | zip-slip 防护 |

> `competition_episodes.py` 是 **ARC-AGI-3 独有的、不可替代的工具** ——
> 我们的 agent 每局打了什么、为什么失败，只有它能拉回来。这是我们相对
> "盲跑 notebook" 的核心差异化。

### 3.4 `C:\2k\kgg\ref\skills\intellab\` —— notebook 生成器与调试手册

| 文件 | 作用 |
|---|---|
| `scripts/prepare_kaggle_kernel.py` | ⭐ 生成 `kernel-metadata.json`（`competition_sources` / `dataset_sources` / `kernel_sources` / `model_sources` / `enable_gpu` / `enable_internet` / `machine_shape`）+ `experiment_logger.py`（`experiment_log.json` / `metrics.jsonl` / `artifacts_manifest.json` / `debug_attempts.jsonl`）+ `run_experiment.py` + `RUN_COMMANDS.txt` |
| `references/kaggle-code-competition-pipeline.md` | 生产者→消费者 dataset 管道、`pipeline_manifest.json`、`/kaggle/input` 加载 |
| `references/code-competition-debugging.md` | **隐藏重跑调试循环** |
| `references/submission-endgame.md` | 提交末期打法 |
| `references/advanced-notebook-architecture.md` | notebook 结构 |

> ⭐ **`machine_shape` 命名坑（gemma4 用血换来的）**：
> `L4x4` 和 `NvidiaL4x4` 都会被 Kaggle **静默丢弃**并回落默认 GPU。
> 唯一正确写法是 **`NvidiaL4`**（字面像 1 张，实际是 4 张）。
> **规矩：push 之后立刻读回 `machineShape`；判断形状的唯一依据是容器内
> `torch.cuda.device_count()`，不是名字。**
> ARC-AGI-2 的 L4x4 与 ARC-AGI-3 的 RTX Pro 6000 都要过这一关。

### 3.5 `C:\kaggle\gemma4-agent\configs\sampling.yaml` + `C:\kaggle\ref\official\`

离线 vLLM 服务参数（**ARC 禁网、允许预训练模型 → 必须本地起模型**）：
`max_model_len=32768`、`tool_call_parser="gemma4"`、`reasoning_parser="gemma4"`、
`tensor_parallel_size=4`，以及 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`、
`VLLM_MEMORY_PROFILER_ESTIMATE_CUDAGRAPHS=1`。
以及 vllm 0.19.1 的坑：**非 H100 硬件默认 `max_num_seqs=256`**，换大模型必炸，
要 `--max-num-seqs 32`。

### 3.6 `C:\2k\kgg\Torine-hackathon-agent-ts\judge-plan.ts` —— 模型出 DSL、代码执行

严格 schema 校验的 plan（13 个 op、键白名单、深度限制、`uncovered[]` 逃生口），
代码执行 + 失败回灌下一轮。这正是 ARC-AGI-3 "模型出动作、代码执行" 的同构模式，
以及 ARC-AGI-2 "模型出程序、符号执行器验证" 的模式。

### 3.7 `C:\2k\kgg\smoke-agent\agent\llm.py` —— 硬超时切断

`_Guard` / `_Cut` / `TotalTimeLimit`：在响应中途**从 socket 层杀掉**，
而不是等它自己结束。→ ARC-AGI-3 每局有时间预算，这个必须在。

### 3.8 `C:\2k\kgg\agentic-software-factory\model_transport.py` —— 最稳的流式传输

`STALL_SECONDS=300`、`DEFAULT_REASONING_CAP=200000`（跑飞推理截断）、
**从 HTTP 400 里学习不支持的参数并自动丢弃**、THINK_BLOCK 剥离、JSON 围栏提取。
→ ARC 跑本地 vLLM 时，参数不兼容的概率不低。

---

## 4. 不可复用（会误导）

| 东西 | 为什么不能用 |
|---|---|
| `volo-factory-finals/oneshot/`（scenarios.py 94KB、testgen.py 72KB、main.py 160KB） | 是 **Web 应用生成** 的 DSL 与流程（op 只有 `check/click/expect/fill/focus/goto/hover/press/select/wait`），与网格无关。**只借方法，不借代码。** |
| `smoke-agent/agent/grid_probes.py` | 电子表格语义 |
| `volo-factory-finals/scripts/arc_read.py` | ARC-Bench CLI |
| 所有 `arcbench_agent_runtime/`（events/traceability/gitops） | ARC-Bench Web 平台专用。**模式可借（JSONL 事件流 + git 检查点），代码不可借。** |
| `gemma4-agent/skills/{locate,verify}` | 仓库文件定位 / pytest 发现，跟 ARC 无关 |
| `gemma4-agent` 的 `agent.yaml`（ADK 声明式） | 那是 Gemma 4 比赛的提交格式。ARC 是普通 notebook，**不走 ADK** |
| `harness_lab/pi_adapter.py` | 接的是 ARC-Bench 网关 + Pi CLI，与 Kaggle 无关 |

---

## 5. 与开源冠军件的边界

`C:\arc2026\ref\duck-harness`（Apache-2.0）**才是唯一真正的 ARC 领域资产**，
且它自带我们要的一切：

- `tools/significance.py`：配对显著性检验 → 替代我们要自建的 σ 测量
- `make kaggle-duck`：Kaggle 打包 + 推送 + 挂模型 → 替代我们要自建的提交流程
- `viewer/`：本地棋盘/动作/推理回放 → 替代我们要自建的可视化
- `SIMULATE_COMPETITION_ARCADE=true` + `COMPETITION_CLONE_RUNS=110`：
  本地内联模拟 110 局 → **零 Kaggle 配额就能抓提交期问题**

**计划：在 `duck-harness` 之上做增量改造，不重写。**
它同时已经满足 ARC-AGI-3 的两条硬约束：Apache-2.0（可开源拿奖）、
纯本地 vLLM（禁网可用）。
