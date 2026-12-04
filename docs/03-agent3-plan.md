# ARC-AGI-3 主线 · 构建计划（已按实测事实重写）

> 2026-10-22 重写。本文件原先基于调研假设；现在每一条都经过实测或官方文件核对。
> 证据标签见 `00-research.md` §0。

---

## 0. 现状（`MEASURED` 2026-10-22）

| 项 | 状态 |
|---|---|
| Kaggle 账号 | ✅ `flagg111`（user_id 27100225），两个赛道都已 accept 规则 |
| 比赛数据 | ✅ AGI-2 六个文件 + AGI-3 148 文件（30 wheel / 190 局环境 / 官方 agents 仓库） |
| 本地运行时 | ✅ `arc_agi 0.9.8` + TAAF + ARC3-Inference 装在 `.venv-arc3`（Python **3.12.14**） |
| **A0** 25 官方局本地跑通 | ✅ 9.9 秒，`diagnostics.html` 产出 |
| **A1** 110 局竞赛 arcade 模拟器 | ✅ 68 秒，零 Kaggle 配额 |
| 冠军的 Kaggle 部署配方 | ✅ 已从公开 bundle 提取，存 `src/arc3/kaggle/setup_command_champion.py.txt` |
| 真模型读数 | ❌ 还没有 |

---

## 1. 提交机制（已从官方 notebook 模板读出，`VERIFIED`）

TAAF 生成的 Kaggle notebook（`src/taaf/kaggle/taaf_kaggle_run.ipynb`）流程：

```
1. 探测 KAGGLE_IS_COMPETITION_RERUN → 决定是否进入"提交模式"
2. pip install --no-index --find-links
     /kaggle/input/competitions/arc-prize-2026-arc-agi-3/arc_agi_3_wheels  arc-agi
3. 把 source bundle 里各 repo 的 src/ 写进 sys.path + .pth
4. 跑 setup_commands.json（装 wheel → 起 vLLM server → 写 setup_env.json）
5. 反序列化 bundle 里的 benchmark_initial.pkl + deploy_target.pkl
6. ★定制钩子（改 bm / bm.games / bm.solver）
7. 跑 benchmark → /kaggle/working
```

### ⭐ 隐藏的 110 局从哪来（关键）

notebook 模板里的 `_competition_games()`：

```python
spec = taaf.game_api.ArcadeSpec(
    operation_mode=arc_agi.OperationMode.COMPETITION,
    arc_base_url=os.environ.get("ARC_BASE_URL", "http://gateway:8001/"),
    environments_dir="",
)
arcade = arc_agi.Arcade(operation_mode=COMPETITION, arc_base_url=spec.arc_base_url, ...)
game_ids = [env.game_id for env in arcade.available_environments]
```

→ **提交重跑时，notebook 连到竞赛网关 `http://gateway:8001/`，枚举它暴露的环境，
那就是隐藏的 110 局。**

**推论（决定整个开发策略）：**
1. **隐藏局本地拿不到。** 离线（debug）跑的是 bundle 里 re-arc-3 快照的 25 官方局。
2. **本地开发必须用 re-arc-3 的 190 局**（官方风格 + 合成/社区局），
   或者自己生成新局。**这才是合法的迭代方式**，也不会污染隐藏集。
3. **`benchmark_initial.pkl` 只有 25 局**（3281 字节），`environments_dir='__auto__'`：
   - 老版 TAAF（冠军 6 月版）把 `__auto__` 解析成 `re_arc/environment_files`；
   - 新版 TAAF（duck-harness main）**直接拒绝** `__auto__`
     （"Offline env files are not bundled in this build"）。
   → **我们必须用新版 + 显式 `environments_dir`，或者自己补上 `__auto__` 解析。**

---

## 2. 可直接复用的公开资产（全部 `VERIFIED`，2026-10-22 实测可下载）

| 资产 | ref | 大小 | 许可 | 用途 |
|---|---|---|---|---|
| **TAAF source bundle** | `jeroencottaar/taaf-kaggle-source` | 2.3 MB | **MIT** | 含 re-arc-3 快照 + TAAF + ARC3-Inference + 冠军的 `setup_commands.json` |
| TAAF source bundle（副本） | `dfranzen/taaf-kaggle-source-bundle-copy` | 0.45 MB | Unknown | Milestone 2 用的是"Improved TAAF Kaggle Source Bundle" |
| **vLLM wheelhouse** | `driessmit1/arc3-vllm-h100-wheelhouse-v3` | 5.16 GB | 指定 | vllm 0.19.0 + torch 2.10.0 + flashinfer 0.6.6，py3.12 |
| vLLM wheelhouse（镜像） | `mirzamilanfarabi/arc3-vllm-h100-wheelhouse-v3` | 5.16 GB | 指定 | 备用 |
| **模型（served）** | `driessmit1/vrfai-qwen3-6-27b-fp8-hf-snapshot` → `vrfai/Qwen3.6-27B-FP8` | — | 指定 | 冠军默认模型 |
| 模型（Milestone 2 赢家） | `Intel/Qwen3.8-Flash-Next-W4A16-AutoRound` | — | 指定 | AutoRound W4A16 + BF16 PLE；1M KV pool 的前提 |
| 模型（Kaggle Models） | `keithtyser/qwen3-8-flash-next-nvfp4` | 135 GB | 指定 | RadixArk/Qwen3.8-Flash-Next-NVFP4 字节对齐副本 |

> ⚠ **依赖别人 dataset 的风险**：Tufa 自己的两个 dataset 在页面上已经显示
> "[Dataset no longer available]"。
> → **B1 可以先用现成的跑通链路；正式提交前必须自建 source bundle**
> （只有 2.3 MB，很便宜），模型与 wheelhouse 视时间再决定是否自建。

### 2.1 冠军的 vLLM 启动参数（逐字提取，`VERIFIED`）

```python
--model <MODEL_PATH>  --served-model-name vrfai/Qwen3.6-27B-FP8
--host 127.0.0.1 --port 1234
--tensor-parallel-size 1
--enable-auto-tool-choice --tool-call-parser qwen3_coder
--generation-config vllm --enable-prefix-caching
--default-chat-template-kwargs '{"preserve_thinking": true}'
--reasoning-parser qwen3
--max-model-len 65536
```
安装方式：`pip install --no-index --find-links <wheelhouse> --requirement requirements.lock
--target <site-packages> --upgrade --ignore-installed --only-binary :all: --no-compile`

### 2.2 冠军的 analyzer 环境变量（= duck 的行为契约）

```
LOCAL_ANALYZER_BASE_URL / OPENAI_BASE_URL = http://127.0.0.1:1234/v1
LOCAL_ANALYZER_PROVIDER / OPENAI_PROVIDER = vllm
LOCAL_ANALYZER_MODEL_ID / INFERENCE_ANALYZER_MODEL = vrfai/Qwen3.6-27B-FP8
LOCAL_ANALYZER_CONTEXT_WINDOW = 32768
LOCAL_ANALYZER_MAX_OUTPUT = 0            LOCAL_ANALYZER_HISTORY_MAX_TURNS = 0
LOCAL_ANALYZER_EVICT_TURNS = 2           LOCAL_ANALYZER_TOOL_STEPS = 0
LOCAL_ANALYZER_TOOL_TIMEOUT = 30         LOCAL_ANALYZER_TOOL_OUTPUT_TOKENS = 1024
LOCAL_ANALYZER_YIELD_SECONDS = 60
LOCAL_ANALYZER_TEMPERATURE = 0.6         TOP_P = 0.95    TOP_K = 20
LOCAL_ANALYZER_ENABLE_THINKING = true
MULTIMODAL_CONTEXT = current_grid        MULTIMODAL_UPSCALE = 4
```

### 2.3 ⭐ 冠军自带的 GPU 形状断言（直接解决 `machine_shape` 静默回落问题）

```python
def assert_expected_cuda_gpu() -> None:
    result = subprocess.run(['nvidia-smi','--query-gpu=name','--format=csv,noheader'], ...)
    expected_gpu_type = os.getenv('KAGGLE_GPU_TYPE', 'rtx-pro-6000').strip().lower()
    expected_count    = os.getenv('KAGGLE_GPU_COUNT', '1')
    assert len(gpu_names) == int(expected_count)      # 张数不对就炸
    patterns = {'rtx-pro-6000': ('rtx pro 6000',), 'h100': ('h100',), 'l4': ('l4',)}
    assert not mismatched                              # 型号不对就炸
```
→ **把"静默回落"变成"显式失败"。** 我们的 notebook 必须带上这段。
`accelerator` 字段在 `deploy_target.pkl` 里是 **`'NvidiaRtxPro6000'`**（冠军用的是这个）。

---

## 3. 本地 190 局目录（开发用）

`data/arc3/environment_files_full/` ← 来自 `jeroencottaar/taaf-kaggle-source`
的 `src/re-arc-3/re_arc/environment_files/`（190 个 `metadata.json`），
含 23/25 个官方风格局 + 大量合成/社区局（`maze`、`snake`、`sokoban`、
`flood_fill`、`gravity_platformer`、`frogger`、`pong_solo_training_walls` …）。

> 📌 这是 AGI-3 的**本地评测集**。与 AGI-2 的 dev/val/proxy 三分法对应：
> - **dev**：合成/社区局（≈165 局）——调 agent 行为；
> - **val**：25 官方局——选型；
> - **proxy**：110 局竞赛 arcade 模拟器——提交形状体检。
>
> ⚠ **红线**：隐藏 110 局在竞赛网关后面，本地拿不到，
> **不做任何针对具体隐藏局的特化**。

---

## 4. 我们的差异化（相对 Duck harness 的默认配置）

Duck 默认值 vs Milestone 2 前三名的公开值：

| 项 | Duck 默认 | M2 前三名 | 我们的目标 | 依据 |
|---|---|---|---|---|
| `shared.context_window` | 32768 | 131072 / 147072 / 69632 | **131072** | 纯配置项 |
| server `--max-model-len` | — | 139264 / 147072 / 69632 | **131072** | 纯配置项 |
| KV pool tokens | 小 | 1,011,264 / 1,417,100 / 1,004,288 | **~1,000,000** | 纯配置项 |
| 并发局数 | 32 | 10 / 14 / 16 | 按卡分摊 | 纯配置项 |
| 每局时间片 | 固定 | **2400 s 起步 + UCB 动态追加** | UCB | 需改 TAAF 调度 |
| 跨关卡继承 | history | history + **Python 模块/函数**保留 | 保留 | 需改沙箱 |
| 关卡交接指引 | 无 | 两家有 | 加 | prompt 补丁 |
| 策略审计 | 无 | 一家有 | 加 | prompt 补丁 |

> 📌 **前四项全是配置，不改代码** → 一次 Kaggle 提交就能同时验证
> （虽然按纪律仍应逐个，但可以先做"大配置"整体验证，再逐项消融）。
> **后面四项需要改代码**，是真正的差异化投入。

---

## 5. 执行顺序（按配额成本从低到高）

| 步 | 动作 | 配额 | 产出 | 状态 |
|---|---|---|---|---|
| **A0** | 本地 25 官方局 + SolverRandom | 0 | 管线通 | ✅ 9.9 s |
| **A1** | 本地 110 局竞赛 arcade 模拟器 | 0 | 提交形状复现 | ✅ 68 s |
| **A2** | 本地 190 局目录 + 小模型跑 duck | 0 | agent 循环验证 | ⬜ |
| **A3** | 重新生成 re-arc-3 新局做泛化检查 | 0 | 过拟合检测 | ⬜ |
| **B1** | **Kaggle 短跑**：2-3 局，验证 notebook 链路 | ~1-2 GPU-h | **第一个真读数** | ⬜ |
| **B2** | Kaggle 全量 110 局，基线配置 | ~7-10 GPU-h | **第一个真实 LB 分数** | ⬜ |
| **C1+** | 单变量变体 | ~7-10 GPU-h/次 | σ → 采纳 | ⬜ |

> 📌 **B1 是最关键的一步**：notebook 链路（装 wheel → 找 bundle → 起 vLLM →
> 连网关枚举 110 局 → 打分 → 写 /kaggle/working）最容易出错，
> 用 1-2 局小跑验证远比直接烧 8 GPU-h 划算。
> 「只要 agent 对任意游戏采取过动作，就会为全部游戏生成提交文件」→
> 2 局也能拿到提交（其余 0 分），**足够验证链路**。

---

## 6. 风险台账（AGI-3 专版）

| 风险 | 缓解 |
|---|---|
| 依赖别人的 dataset 被删 | 自建 source bundle（2.3 MB）；wheelhouse/模型按需自建 |
| `machine_shape` 静默回落 | 用冠军的 `assert_expected_cuda_gpu()`，并 push 后读回 `machineShape` |
| vllm 0.19.x 在 Blackwell 上不兼容 | wheelhouse 是 H100 调优的；退路是 competition wheelhouse 自带版本或 1×T4/L4 |
| 27B FP8 单卡 96 GB 装得下但 KV pool 抢显存 | 先 1 卡 1 server；4 卡各起一个 server，每卡 3-4 局并发 |
| 每次评测方差极大（4000 份复制的分数分布 20-34） | **重跑重提取最好**；用 `significance.py` 配对判定 |
| 配额只剩 ~24.5 GPU-h（10-24 刷新） | 严格按 §5 顺序；每个变体先本地筛 |
