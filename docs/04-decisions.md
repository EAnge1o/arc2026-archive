# 决策日志（ADR）

追加式。已被推翻的决策**不删除**，连同推翻理由永久保留。

---

## ADR-0001 · 双线并行：AGI-3 主线 + AGI-2 副线

- **日期**：2026-10-21
- **状态**：已采纳（用户确认）

**背景**：ARC Prize 2026 有三个赛道，12 天（到 11-02），GPU 配额 30 h/周。

**决策**：
- **主线 = ARC-AGI-3**。理由：① 它是 agent 赛道，与用户已有的 Kaggle agent
  基础设施（本地 vLLM、notebook 生成、kernel 推送、配额账本、确定性门禁）逐条通用；
  ② 有 Apache-2.0 的冠军级开源基线（duck-harness + TAAF），从 0 到 33%+ 只需 fork；
  ③ 它自带我们缺的三件东西：`significance.py`（配对显著性检验）、`viewer/`、
  `COMPETITION_CLONE_RUNS=110`（本地复现提交环境）。
- **副线 = ARC-AGI-2**，但**资源不冲突**：AGI-2 的开发用公开的 evaluation 集
  （有真值）本地评测，**零 GPU 配额消耗**；只有最终提交才烧配额。
- **Paper Track 不排期**。若主线提前收尾再考虑（11-09 截止）。

**推翻了什么**：原设想是"把 ARC-AGI-2 当主线"（因为它有离线评测循环）。
推翻理由是复用度与开源基线质量，不是评测难度。

---

## ADR-0002 · 配额是最硬的约束，一切排期围绕它

- **日期**：2026-10-21
- **状态**：已采纳

**证据**（`VERIFIED`）：
```
gpu_quota.total_time_allowed = 108000 s = 30 h / 周
gpu_quota.time_used          = 19808 s = 5.5 h（gemma4 项目用掉）
quota_refresh_time           = 2026-10-24
```
配额 ≈ 墙钟 × GPU 张数（gemma4 实测 4×L4 比值 ≈ 3.0）。

**决策**：
- 4 卡满跑 12 h = ~36 GPU-h > 现有余额 → **禁止 4 卡满跑**。
- **单卡跑满 12 h** 是 AGI-2 的主力形态（12 GPU-h/次）。
- AGI-3 全量评测 ~7-10 GPU-h/次，**全程只有 ~6 次**。
- 因此：σ 测量、第一次端到端、最终提交各占一次；中间变体靠
  **本地 25 公开局** + **同一局 A/B 的配对检验** 筛选。

---

## ADR-0003 · 复用 `C:\kaggle\ref\wheelhouse.zip` 作为离线 serving 栈

- **日期**：2026-10-21
- **状态**：已采纳

**背景**：两个赛道都禁网，且允许"自由公开的预训练模型"，
所以必须**在 notebook 里本地起一个 OpenAI 兼容服务**。

**证据**：wheelhouse 含 `vllm-0.19.1`（cp38-abi3 → py3.12 可用）、
`transformers-5.13.1`、`xgrammar-0.2.5.post1`、`outlines_core`、`flashinfer_python`、
`bitsandbytes`、`safetensors`、`tokenizers`。**完整一套，且是 py3.12 匹配
Kaggle 镜像的 cp312 轮子。**

**决策**：不重新收集 wheel，直接把这 867 MB 传成 Kaggle dataset。
附带修掉 vllm 0.19.1 的 `max_num_seqs=256` OOM 坑（gemma4 项目实测）。

---

## ADR-0010 · 两个杠杆被实测否证；采纳门槛从"2σ"变成"10 分"

- **日期**：2026-10-22
- **状态**：已采纳（推翻原计划的 H3.2 与 stall-cutoff 变体）

**证据**（讨论区 750885，Francise Liang，2026-10-20，公开 dfranzen M2 notebook，
25 局 × 2 pass，RTX Pro 6000）：

| 实验 | 结果 |
|---|---|
| 同代码两次 run | 47.30 vs 48.92 |
| **逐局分差 std** | **24.0 分**（25 局中 7 局差 >20 分，最大 -78.8 / +50.0） |
| **单次 run 均值的 SE** | **≈ ±4.8** → **只有 ~10 分以上的差异可信** |
| **14 streams vs 10** | **29.90 vs 47.30**（负结果） |
| **110k token 砍局 vs 基线** | **38.97 vs 48.11**（负结果，配对 10 胜 11 负 4 平） |

**决策**：
1. **采纳门槛统一写成 "提升 > 10 分"**（= 2σ，σ(mean) ≈ 4.8），不再写"提升 > 2σ"
   这种没有数字的说法。低于 10 分一律视为噪声。
2. **删除 H3.2「提高并发」**：136k 上下文 + FP8 KV cache 下，10 streams 已接近上限；
   加流会让每条流变慢（吞吐 600-620 → 280 tok/s）。
3. **删除 stall-cutoff 变体**：吃掉 110k token 的关卡通常仍可解
   （基线里被砍掉的 r11l level 1/6、ar25 level 6/8 都被完整通关）。
   19.3% 的 token 浪费是真的，但要用更聪明的办法回收，不能用硬阈值。
4. **实验预算重新分配**：全程 ~6 次离线评测，检出下限 10 分
   → **只做大杠杆**（上下文长度、KV pool、模型选择），放弃小调参。

---

## ADR-0011 · notebook 必须带 10 分钟心跳，否则整次提交 0 分

- **日期**：2026-10-22
- **状态**：已采纳（强制设计要求）

**证据**（讨论区 750173，**Jeroen Cottaar = Tufa Labs = 排行榜第 1 名**）：

> "If you don't do any move for **15 minutes**, the run will end with the score so far
> — 0.00 in your case since you didn't do anything yet.
> You can start a thread that issues a **RESET move to one game every 10 minutes**
> until startup to deal with this."

CPMP 补充："**slow dataset loading** can be the cause for no move within 15 minutes."

**为什么这条对我们特别致命**：启动序列是
「装 5.16 GB wheelhouse → 装 vLLM → 加载 27B 模型 → 起 server」，
**必然超过 15 分钟**。论坛主题 751198 里已经出现了名为 `arc3-heartbeat1` 的 kernel
—— 说明已经有人踩过并实现了心跳。

**决策**：notebook 从**内核启动第一秒**就起一个后台线程，
每 10 分钟对一个局发 RESET，直到真正的 agent 接手。
**这是一条硬性验收项，写进 B1 的判据。**

---

## ADR-0012 · 目标现实化：私有榜 ≈ 公开 25 局 × 0.25~0.6

- **日期**：2026-10-22
- **状态**：已采纳

**证据**（讨论区 732854，社区标定帖，19 赞 / 77 评论）：

| 公开 25 局 | 私有 LB | 比值 |
|---|---|---|
| ~40%（105 关） | 23% | 0.58 |
| 7.6% / 10.2% / 7.7% | 3.35% / 3.05% / 4.42% | 0.44 / 0.30 / 0.57 |
| 22.26 / 17.34 | 5.37 / 6.91 | 0.24 / 0.40 |
| 15.7 | 7.37 | 0.47 |

**决策**：
- **短期目标：私有 25-35%（榜上前 20-100）。**
- **前 5（49.85 分 = $40k）需要公开 25 局做到 85%+** → 11 天内不现实，
  **不写进计划**（写进去就会驱动错误决策）。
- **中期目标：私有 35-40%**（需公开 60-70%），靠上下文长度 / KV pool 这个大杠杆。
- **别在公开 25 局上过拟合**（Nick Pellegrin：
  "doing better on the public set … correlates to weaker private scores"）
  → **主开发集 = re-arc-3 的 190 局**，公开 25 局只作对照与提交体检。
- **逐局看，不要只看均值**（Mark Barney 的 "Slippery Seven"：
  25 局里 7 局是当前方案的硬墙，多数卡在第 2 关）。

---

## ADR-0013 · 比赛镜像已升级到 Python 3.13 —— 整个 serving 栈必须换掉

- **日期**：2026-10-22
- **状态**：已采纳

**证据**（我们自己的 B1 kernel 跑出来的日志，`MEASURED`）：

```
# 第一次 B1 跑（公开 cp312 wheelhouse）
ERROR: Could not find a version that satisfies the requirement aiohttp==3.13.5 (from versions: none)
    ... papermill: /usr/local/lib/python3.13/dist-packages/papermill/execute.py
→ 镜像的 Python 是 3.13，公开 wheelhouse 是 cp312-only → 每个编译轮子都被 pip 拒绝
```

**换掉的方案**：改用 **v3 serving 栈**（`defiaudit/agi3-taaf-bundle-v3` / `keithtyser/duck-qwen38-nvfp4-mtp-vllm-smoke-v1`）：

| 组件 | ref | 作用 |
|---|---|---|
| 可搬移 vLLM runtime | `keithtyser/qwen38-flash-next-vllm-nvfp4-runtime-v1`（6 层 blob + manifest） | 自带 **CPython 3.12**，与镜像 Python 无关 |
| 模型 | Kaggle Model `keithtyser/qwen3-8-flash-next-nvfp4/pytorch/radixark-modelopt-fp4/1` | Qwen3.8-Flash-Next NVFP4，**Milestone 2 前三名的共同选择** |
| serving 脚本 | `serving_setup.py` / `serving_teardown.py` / `vllm_server_watchdog.py` | **逐字复制**，它自校验 SHA256，不能改 |
| PLE 层补丁 | `vllm-patches/` | 逐字复制 |

**新的阻塞点**（同一个跑里暴露的）：

```
VLLM_SETUP_FAILED {"error": "The pinned vLLM runtime requires CPython 3.12, found cpython 3.13"}
```
→ `serving_setup.py` 的 `validate_jit_toolchain()` 检查**当前解释器**版本。
它被 `SOURCE_IDENTITY.json` 的 SHA256 锁住，**不能改**。

**解法**：`src/arc3/kaggle/serve_with_py312.py`（我们自己写的，未被哈希锁定）——
在跑 `serving_setup.py` 之前先找一个 CPython 3.12，然后 `os.execv` 进去：

1. 先探测镜像里有没有 3.12（`/usr/bin/python3.12` 等 6 个候选）；
2. 没有就用 `destinyfire1/arc3-cpython312-runtime`
   （Astral `python-build-standalone` 的 CPython 3.12.14 `install_only` 归档，
   拆成 7 个 16 MB 分片以避开上传卡顿）；
3. 拼接后**校验 SHA256**（`3297691a…66c0`，本地实算并锁定），再解压；
4. `os.execv(py312, [py312, serving_setup.py])`。

> ✅ **实测（我们自己的 B1 kernel 日志）**：
> ```
> [py312] using image interpreter /usr/bin/python3.12
> [py312] exec /usr/bin/python3.12 /kaggle/input/datasets/flagg111/arc2026-taaf-source/serving_setup.py
> ```
> **镜像里本来就有 `/usr/bin/python3.12`**，所以快路径命中，
> **107 MB 的可搬移运行时根本不需要下载**（保留为 fallback）。
> 之后 vLLM 以 `/usr/bin/python3.12 -m vllm.entrypoints.cli.main serve <model>` 启动，
> MTP speculative decoding 与 ModelOpt NVFP4 都被正确识别，
> `PleOffloadWorker` 正常拉起。

该数据集的 README 明确写了这个设计意图：
"The archive is used only to install and run the local vLLM model server.
**The Kaggle notebook and ARC agent continue to run under Kaggle's default Python.**"
→ **notebook 与 agent 留在 3.13，只有模型服务移到 3.12。** 与 ADR-0011 的
15 分钟心跳约束不冲突。

**身份校验的边界（决定了我们能换自己的 agent 代码）**：
`source_identity()` 只校验
① `serving_setup.py` 自身 SHA256、② 模型 manifest、③ runtime manifest、
④ 模型 repo/revision、⑤ runtime image/dataset。
**它不校验 `src/`。** → 所以我们可以在同一个 bundle 里放自己的
`ARC3-Inference` / `TAAF` / `re-arc-3`，只把 serving 那几个文件逐字照抄。

---

## ADR-0014 · 本机的网络有两个硬约束，必须写进所有工具

- **日期**：2026-10-22
- **状态**：已采纳

**约束 1：`www.googleapis.com:443` 不可达。**
DNS 正常解析，但 TCP 连接超时。Kaggle 的 dataset/kernel 上传都走
`https://www.googleapis.com/upload/storage/v1/...` → **必然卡死**，
而 kaggle 客户端的 `Retry(total=10, backoff_factor=0.5)` 会静默退避约 20 分钟。
gemma4 项目的 HANDOFF 里记过这个现象，当时归因为 "chunked 编码"。

**实测结论**：不是 chunked 的问题。GCS 的**同一个上传 API** 在
`storage.googleapis.com` 上可用（HTTP 200，1.5 s）。

**修法**：`.venv-arc3/Lib/site-packages/sitecustomize.py`（Python 启动时自动导入，
所以**连 TAAF shell 出去的 `kaggle` CLI 子进程也会被修到**）把上传 URL 的 host
从 `www.googleapis.com` 换成 `storage.googleapis.com`。
上传从"卡 20 分钟"变成 **28 秒建完一个 11 MB dataset**。

**约束 2：Python 的 TLS 栈在这条网络上会被重置，curl 不会。**
同一个签名 URL：`urllib` → `ConnectionResetError`；`curl.exe` → **HTTP 200，15 MB / 2.9 s**。
→ 所有下载走 `tools/fetch_dataset.py`（curl 优先，urllib 兜底）。
日志流（SSE / chunked）也必须用 curl 取，`tools/fetch_log_curl.py`。

**顺带**：`kaggle datasets create` 对**已存在**的 dataset id 会**静默不新建版本**
（exit 0、无新版本）→ 必须先判存在再走 `datasets version`。
`tools/push_bundle.py` 里已经修好。

---

## ADR-0004 · accept 规则必须由用户在浏览器完成 —— **已解决**

- **日期**：2026-10-21（判定） / 2026-10-22（用户完成）
- **状态**：已采纳并完成

**证据**：
- `competitions.UserService/AcceptRules` 与
  `kernels.KernelsService/AcceptKernelCompetitionRules` **路由存在**（返回 401 而非 404）。
- 带 `Authorization: Bearer KGAT_...` 调用 → `401 UNAUTHENTICATED`。
- 加 `Referer` / `X-Requested-With` / `X-Kaggle-ApiVersion` → 同样 401。
- 浏览器当前是**匿名会话**（`CLIENT-TOKEN` payload 里 `anon: true`）。
- 同一个 token 对读操作（榜单 / 配额 / 比赛配置）完全正常。

**决策**：不再猜路由或尝试绕过。请用户在浏览器登录 Kaggle 账号 `flagg111`
后点击接受规则。**死线 2026-10-26。**

**结果（2026-10-22）**：用户在浏览器完成接受。两个赛道的
`download_competition_data_files` 都从
`"You must accept this competition's rules…"` 变为返回 GCS 签名 URL。
AGI-2 六个文件 + AGI-3 148 个文件全部下载成功。

---

## ADR-0007 · 复用公开的 Kaggle 资产，但正式提交前自建 source bundle

- **日期**：2026-10-22
- **状态**：已采纳

**证据**（`search_datasets` / `list_models`，全部实测可下载）：
- `jeroencottaar/taaf-kaggle-source`（**MIT**，2.3 MB）含 **re-arc-3 快照**
  （190 个本地环境）+ TAAF + ARC3-Inference + 冠军的 `setup_commands.json`（10 KB）。
- `dfranzen/taaf-kaggle-source-bundle-copy`（Milestone 2 用的"Improved"版）。
- `driessmit1/arc3-vllm-h100-wheelhouse-v3`（5.16 GB，vllm 0.19.0 / torch 2.10.0 /
  flashinfer 0.6.6，py3.12）+ 镜像 `mirzamilanfarabi/…`。
- 模型：`driessmit1/vrfai-qwen3-6-27b-fp8-hf-snapshot`、
  `Intel/Qwen3.8-Flash-Next-W4A16-AutoRound`、
  Kaggle Models `keithtyser/qwen3-8-flash-next-nvfp4`。

**决策**：
1. **B1（第一次端到端）直接用现成公开资产** —— 省下的时间比风险更值钱。
2. **正式提交前自建 source bundle**（2.3 MB，很便宜）。理由：
   - Tufa 自己的两个 dataset 页面上已经显示 "[Dataset no longer available]"；
   - 别人 dataset 里含 `deploy_target.pkl`（`username='jeroencottaar'`、
     `kernel_slug='taaf-duck-harness-kaggle'`），直接用会把提交推到别人的
     kernel slug 上 —— **必须换成我们自己的**。
3. **wheelhouse 与模型是否自建，看 B1 之后的时间**。风险：被删就断链。

**附带收获**：冠军的 `setup_commands.json` 是一份**完整可用的生产配方**
（装 wheel → 起 vLLM → 写 setup_env → 冒烟测试 → GPU 形状断言），
已存为 `src/arc3/kaggle/setup_command_champion.py.txt`。
其中的 `assert_expected_cuda_gpu()` 把 `machine_shape` 的**静默回落**
变成**显式失败** —— 直接解决 gemma4 项目里花两次 push 才学会的坑。

---

## ADR-0008 · 对 TAAF 做一处最小上游修复：把 `environments_dir` 透传给竞赛模拟器

- **日期**：2026-10-22
- **状态**：已采纳（已改在我们自己的 fork `src/arc3/`）

**问题**：本地跑 110 局竞赛 arcade 模拟器时，
`CompetitionArcadeServer.official_110()` 硬编码 `environments_dir="__auto__"`，
而新版 TAAF 的 `_resolve_environments_dir` **明确拒绝** `__auto__`
（"Offline env files are not bundled in this build"）→ 本地根本跑不起来。

**改动**（2 处，各 1 行 + 文档）：
- `competition_arcade.py`：`official_110()` 增加 `environments_dir` 形参并转发；
- `game_api.py`：`_build_arcade()` 把 `spec.environments_dir` 传进去。

**为什么值得改**：官方 `ARC3-Inference/run.py` 的 `_enter_competition_arcade`
**本来就有**这个透传逻辑——只有我们直接调用
`make_benchmark_kaggle_official_110(competition_sim=True)` 的路径没有。
→ 这是补齐上游不一致，不是发明新东西。

**结果**：A1 ✅ —— 110 局模拟器本地 68 秒跑通，零 Kaggle 配额。

---

## ADR-0009 · AGI-3 的隐藏 110 局在竞赛网关后面，本地不可得

- **日期**：2026-10-22
- **状态**：已采纳（它决定了整个开发策略）

**证据**（从 TAAF 的 Kaggle notebook 模板 `taaf_kaggle_run.ipynb` 读出，`VERIFIED`）：

```python
def _competition_games():
    spec = taaf.game_api.ArcadeSpec(
        operation_mode=arc_agi.OperationMode.COMPETITION,
        arc_base_url=os.environ.get("ARC_BASE_URL", "http://gateway:8001/"),
        environments_dir="",
    )
    arcade = arc_agi.Arcade(operation_mode=COMPETITION, arc_base_url=spec.arc_base_url, ...)
    game_ids = [env.game_id for env in arcade.available_environments]
```
且 `benchmark_initial.pkl` 只有 **25 局**（3281 字节），`environments_dir='__auto__'`。

**结论**：
1. 提交重跑时 notebook 连 `http://gateway:8001/` 枚举环境 → **那就是隐藏的 110 局**。
2. 离线 debug 跑的是 bundle 里 re-arc-3 快照的 25 官方局。
3. **隐藏局本地拿不到，也没有必要去拿。**

**决策**：
- 本地开发集 = **re-arc-3 的 190 局**（23 个官方风格 + ≈165 个合成/社区局），
  已复制到 `data/arc3/environment_files_full/`。
- **红线**：不做任何针对具体隐藏局的特化；不试图复现隐藏局；
  所有泛化性判断建立在 re-arc-3 与 25 官方局上。
  这既是竞赛精神（"novel tasks"），也是防止自己把测试集调过拟合的唯一办法。

---

## ADR-0005 · AGI-2 的基线：在**正确的** ARC-AGI-2 数据上重测

- **日期**：2026-10-21（初版） / 2026-10-22（更正）
- **状态**：已采纳（初版读数作废，被更正取代）

### ⚠ 更正：初版读数跑在了错误的数据集上

初版用 `ref/arc_agi_official/data/evaluation` 跑出 0/419，结论是"与公开参考基线同量级"。
**这是错的**：`github.com/fchollet/ARC-AGI` 的 `data/` 是 **ARC-AGI-1**（400+400），
不是 ARC-AGI-2。目录已改名 `ref/arc_agi_1_official/`，且不再作开发集。

### 正确读数（`MEASURED` 2026-10-22，Kaggle 官方 ARC-AGI-2 文件）

```
train  1000 tasks / 1076 outputs : pass@1 = 0.0112   (12/1076)
dev     760 tasks /  817 outputs : pass@1 = 0.0122
val     120 tasks /  172 outputs : pass@1 = 0.0000
proxy   240 tasks /  259 outputs : pass@1 = 0.0077
```

### ⭐ 校准锚点

公开讨论帖给的参考基线（8 对称 + 全局色映射，pass@2）是
**"9/1076 public-training outputs (0.84%)"** —— **1076 正是我们 train split 的输出数**。
两者同分母、同口径：

| | 分母 | 命中 | 比率 |
|---|---|---|---|
| 公开参考基线 | 1076 | 9 | 0.84% |
| **我们当前 DSL** | 1076 | **12** | **1.12%** |

→ **我们已经略微超过公开参考基线。** 这个数字是后续所有 DSL 扩充的起跑线。
（注意：pass@2 == pass@1，说明第二次尝试从未提供额外命中 —— **两次尝试必须来自不同族**，
这是 DSL 家族多样性要解决的问题。）

### 决策

1. **本地评测三分法**（dev / val / proxy）固定下来，与比赛同构。
2. **扩充 DSL 家族**，目标：先把 `val`（官方 120 题）从 0 拉起来，
   再看 `proxy`（259 输出，与隐藏集同形）。
3. **在本地拿到非零读数之前，不许声称 AGI-2 有任何进展。**
4. **每次 DSL 扩充算一次实验**，读数填 `evaluations/arc2_baseline.json` 的对应 split。

---

## ADR-0006 · `C:\kaggle` 与 `C:\2k\kgg` 只读

- **日期**：2026-10-21
- **状态**：已采纳

**证据**：全量 grep（3737 文件）在 `C:\2k\kgg` 五个项目里
搜 `ARC-AGI|ARC_AGI|arc-agi|AGI-3|Tufa|Kaggle` → **0 命中**。
那些项目里的 "ARC" 是 **ARC-Bench**（Web 应用工厂黑客松），
`smoke-agent/agent/grid_probes.py` 是**电子表格**语义，
`volo-factory-finals/scripts/arc_read.py` 是 ARC-Bench CLI 封装。

**决策**：任何移植一律 **复制 → 在 `C:\arc2026\vendor` 或 `src/` 的副本上改**。
`vendor/` 已在 `.gitignore` 里，不进版本库，但保留在工作区随时可用。

---

## ADR-0015 · 日志判读纪律：只认终值行，且完成即失联（2026-10-23）

- **状态**：已采纳（学费：B1 0.4608 与 C1 "0.0000/15 局零动作" 两个错误读数）
- **证据**：同一局 `cn04` 进度行 actions=34 → 终值行 actions=104（3 倍）；
  C1 前 10 终值 mean 0.382 vs 进度快照 0.0000。

**规则**：
1. 任何跨局评分只认 `[finished]` 行（`tools/parse_finished.py`）。
2. 运行未结束时**不许写结论**——包括"基于进度行的机制推断"。
3. 已完成的 Kaggle 运行：日志流返回空、本 token 无 `kernels.get`（输出下载
   端点 403）→ **终值必须在运行中周期性快照捞取**（`tools/watch_overnight.ps1`
   已实现：每周期抓全量流快照）。
4. "前 N 局终值" 与 "同局配对" 是两种口径；局集合不同时前者不可比（ADR-0017）。

## ADR-0016 · 提交机制与本 token 的 API 面（2026-10-23，实测）

- code 竞赛提交命令：
  `kaggle competitions submit -c arc-prize-2026-arc-agi-3 -k flagg111/arc2026-sub-1 -v N -f submission.parquet`。
- **前提（实测 400）**：目标 version 已完成一次运行并产出 `submission.parquet`。
  → SUB-1 先以普通 kernel 版本跑完一次 = 提交的前站，不是浪费。
- 提交重跑时 Kaggle 注入 `KAGGLE_IS_COMPETITION_RERUN`；heartbeat 在 setup 前
  fork（`serve_with_py312.py`，spawn 全程 try/except）→ **先跑普通版本验证同
  代码路径，再提交**，否则 heartbeat/网关首试即赌上正式提交。
- 本 token 无 `kernels.get`、`kernelSessions.get/cancel`：不能取消会话、不能下载
  已完成运行的产物；并发 GPU 会话上限 2（`Maximum batch GPU session count`）。
  → 调度纪律：两路同跑，第三路排队；盯梢脚本**只推不杀**。

## ADR-0017 · "完赛均值"副口径必须附局名清单（2026-10-23）

- 主口径：**同局配对 + 10 门槛**（ADR-0010）。
- 副口径：如果一定要报"已完成局"的均值，必须附**局名 + 分数清单**，
  因为各 arm 的完成顺序不同，均值会被选择偏差污染
  （B1 前 10 恰含 r11l 4.76 与 lp85 2.78，C1 前 10 恰缺 r11l）。
- 在 C1 仍在跑时：前 10 终值 B1 0.754 vs C1 0.382 **不构成比较**。


## ADR-0015(修订,2026-10-23):完结会话的完整日志可以回放
- 原纪律保持:只认 `[finished]` 终值行,运行中快照是 best-effort。
- 修订:`GetKernelSessionLogsStream` 对**已完结**会话返回完整重放(arc2026-sub-1 与 arc2026-duck-b1 当日验证;JSON 事件数组格式,curl 截断安全)。因此:
  - 运行中 stream 为 0 字节 ≠ 数据丢失;
  - 状态转 COMPLETE/ERROR 后必须**补拍一次**并以回放为准(v5 的 `Record()` 已实现);
  - 任何比较仍必须列明两者是否同为终值口径(ADR-0017 加固)。

## ADR-0018(2026-10-23):心跳门控改为无条件 fork
- 证据:提交 57540653(V1 代码)的重跑无法看到 `[hb]` 行;`spawn()` 只认 `KAGGLE_IS_COMPETITION_RERUN`,该变量在正常跑不可见(重跑中是否注入未证实,守旧解释风险过高)。
- 决策:`heartbeat.spawn()` **无条件 fork**;子进程 900 s 内连不上网关即自禁(离线运行只付一个轻量探询进程);`TAAF_HEARTBEAT_OFF=1` 为兜底开关。
- 已随 `flagg111/arc2026-taaf-source`(2026-10-23 版)与 `arc2026-taaf-source-c2`(E1 配置版)发布。
- 首次真验证 = sub-2 的提交重跑(明天)。旧代码的任何重跑在"15 分钟全局计时"假设下预计阵亡——排队中的 57540653 就是这样一条,预期损失为 0 分,不再修。
- **修订(2026-10-24,见 ADR-0024)**:无条件 fork 只解决"心跳有没有启动",不足以让提交得分。旧心跳在模型加载期**自己另开一张 scorecard**,而 competition mode 只允许一张;agent 随后 `create_scorecard()` 收到 HTTP 409,一局都没跑,最终仍是 0.00。

## ADR-0019(2026-10-23):守望器 v5 状态机
- `seen_running` 门:terminal 状态必须先观察到本会话 RUNNING 才计数,防止把别的会话(如竞赛 kernel 的正常跑回放)误认成本会话结局;
- `runs\watch_state.json` 状态文件:重启安全,已推过的 kernel 绝不重推;
- `kaggle kernels status` 一律在 Start-Job 内 60 s 硬超时(v3 曾单点吊死 6 小时,提交从未到达);
- sub-2 推送闸门:57540653 落定 ∧ 配额投影 used+9500s < total-900 ∧ 竞赛 wheelhouse 正常;
- 快照引擎:parse_runlog.py(双帧格式、截断安全),完成后 Record() 补拍为准。


## ADR-0020(2026-10-23):官方重跑是独立评估通道,与 kernel 状态机完全不可见
- 证据链(提交 57540653):创建 07:17(UTC 23:17)→ 整个上午 `kernels status` 始终指向旧正常跑(COMPLETE)→ 流端点持续回放旧正常跑的日志 → `submissions.listEpisodes` 被拒 → 提交状态**自己**从 PENDING 变为 COMPLETE 且 publicScore=0.00,期间 kernel status 无任何翻转。
- 结论:提交重跑不占用"2 个 kernel GPU 会话"的名额(它在独立评估通道),也不产生可通过流端点/剧集接口访问的日志(至少对该 token 权限集)。
- 因此:**提交通道的一切判定只能读 `kaggle competitions submissions` 表**(PENDING=在途;COMPLETE/ERROR=落定),绝不能拿 kernel status 推断重跑死活(v5 的原 sub-1 臂因此永远不触发,已修)。
- 心跳失败的死亡模式(15 分钟无动作)从时间线高度吻合(07:17 创建→08:0x 前后落定为 0.00),但**日志缺失**使它无法与"其他早期失败"严格区分——此点记为开放问题,sub-2 将带心跳修复重测。
- 今天这条 0.00 是 de-risk 计划的**预期成本**(提前在比赛计分阶段前暴露死模式),价值已兑现。

## 台账:57540653(sub-1 v1)最终记录
- 2026-10-23 UTC 23:17 提交,同日落定,**publicScore 0.00**,无 kernels.get/sessions.get/cancel/episodes 权限,重跑日志不可取。
- 使用代码:旧心跳(门控版,ADR-0018 之前的失败模式)。
- 下一步:sub-2(65k/30min + 无条件心跳,同 B1 配置)→ 自动由 v5.1 推送其正常跑,产出 parquet 后于下一个 UTC 日(本地 08:00 后)自动提交。


## ADR-0021(2026-10-23):kaggle CLI push 失败时 exit code 仍为 0
- 证据:08:31:53 守望器推送输出 `Kernel push error: Maximum batch GPU session count of 2 reached.`,而 `$LASTEXITCODE=0` → 被误记"已推送" → sub-2 kernel 根本未创建,状态 404 轮询 9 小时。
- 规则:推送成败以**输出文本含 `successfully pushed`** 为判据;退出码仅参考。修复点记入 v5.2(watch_overnight.ps1 的推门),今夜手工流程不受影响。
- 连带:自动提交闸门的触发条件应为"当 UTC 日无对应 submission 行"(而非 GPU 配额窗刷新);v5.1 的闸门以 2026-10-24T00:00Z 为触发,错过今天 UTC 日。已手工接管,守望器(含孤儿 PID 4104)已停,明日如需自动流再修。

## ADR-0022(2026-10-23):Kaggle 输入挂载竞态与"死 kernel 对象"继承坏挂载
- 证据链:见 evaluations/plan.md 晚间破案链(三会话无竞赛目录 vs 三探针+全新 slug 全部完好)。
- 两条机理:①会话级异步挂载竞态(cell-2 首测 5 s 内失败)——cell-2 加 ≤300 s 等待守卫(目录 + ≥1 个 wheel 才放行);②kernel 对象级污染(sub-2 首推会话把该对象的挂载状态记坏)——规避 = 全新 slug 重推,C2/sub-2 弃用。
- 提交机制备注:离线会话无条件写**占位 submission.parquet**(cell 9 L52-60);真实打分由评测车道对 kernel 版本的 rerun 完成(KAGGLE_IS_COMPETITION_RERUN=True,昨夜 sub-1 的 7592s True-mode 回放即其样本)。

## ADR-0023(2026-10-23):提交成败只认 submissions 表;"0 submissions remaining today" 是成功后的余数播报
- 证据:20:41 本地 submit 输出该句,同分钟 submissions 表出现 57561131(PENDING,10-23 12:41 UTC)→ "0 remaining" = 用掉当日额度后的状态,不是 400 拒绝;真拒绝(如 ADR-0016 的 parquet 校验失败)给的是 400 文本。
- 连带校正:投稿窗 = **1/UTC 日(00:00 UTC 重置)**,排除"24h 滚动"与"周窗"猜想;窗开 = 本地 08:00。
- 自动提交器(v5.2 若重启)的闸门判据:仅当"最近一行 submission 的 date 早于今天 UTC 00:00"才允许提交;不认本地时钟、不认 GPU 配额窗口。

## ADR-0024(2026-10-24):心跳必须与 agent 共用唯一 competition scorecard,并续用同一个 guid
- 状态:已采纳;本地端到端与竞态测试通过,**尚待一次真实提交的 publicScore 验证**。
- 证据:
  - 提交 57540653 与 57561131 均为 publicScore 0.00;官方重跑日志不可取,不能靠 kernel 状态推断重跑内部发生了什么。
  - 本地 competition simulator 复现:heartbeat 先开卡并 RESET 后,agent `create_scorecard()` 返回 HTTP 409 `cannot open multiple scorecards in competition mode`;heartbeat 关闭该卡后,同一 server 仍返回 409。
  - `arc_agi/api.py::_get_or_create_environment` 还会拒绝为同一张 competition card **重复 make 已存在的 game**。因此"只共用 card_id、agent 再 make 一次"也不可行。
- 根因:旧心跳在约 93 分钟的模型加载期另开 scorecard。agent 启动时唯一槽位已被占用,`_CompetitionScorecard.open_run()` 抛 409,之后没有任何游戏被创建或计分。
- 决策:
  1. heartbeat 负责开**唯一**的 competition scorecard,原子写入 `/kaggle/working/competition_scorecard.json`(`card_id`、`owner=heartbeat`)。
  2. heartbeat 启动首个 game 后把 `game_id` 与 `guid` 写回同一文件;每 10 分钟对同一 guid 发 RESET。
  3. agent 读到 heartbeat 的交接后采用同一 `card_id`,写 `agent_active` 停止信号;等到 `heartbeat-stopped` ack(上限 30 s)后**重读交接文件**,再用客户端 `RemoteEnvironmentWrapper` 续用 heartbeat 的 guid,绝不对该 game 再调 `arcade.make()`。
  4. heartbeat 每 5 s 检查停止信号;看到 `agent_active`/`closed` 后先确认没有 RESET 在途,再退出。agent 接管后心跳不再碰该游戏。
  5. 文件缺失、损坏或 agent 先开卡时均 fail-safe:能开卡就开卡,不能开卡则等待对端交接;错误不得中断 agent。
- 分数安全性:`EnvironmentScoreList.score` 取同一 game 各 run 的 `max`,不是求和或平均。若 gateway 的多余 RESET 触发 full reset,心跳会留下独立 run,`max` 不会选中它;即使 gateway 采用 level-only reset,额外 RESET 也只计入第一关的 actions,最坏是轻微降低第一关分,不会把非零成绩归零。
- 已纠正 ADR-0018 的隐含假设:"心跳无条件启动"不等于"心跳可有自己的 scorecard"。ADR-0011 的 10 分钟有动作要求仍成立,但动作必须发生在与 agent 共用的唯一卡上。
- 验证:本地 e2e(heartbeat 先开卡 → agent 续同一 guid → heartbeat 退出 → 第二局正常开新 guid → ACTION 可执行)通过;另测 guid 延迟发布、agent 先开卡、心跳遇到 409 后等待 agent 交接三条竞态,全部通过。
- 未决风险:真实 gateway 下跨进程仅凭 `X-API-Key` 复用 card/guid 尚未实测;首个可信判据只能是新提交后 `kaggle competitions submissions` 出现 `publicScore > 0.00`。

## ADR-0025(2026-10-24):重跑识别改为"网关可达";心跳探针接受 4xx;单局启动失败不得拖垮全量
- 状态:已实现,本地四项验证通过;**待一次真实提交的 publicScore 验证**。
- 证据:
  - sub4(v3)正常跑 t=10 s fork 心跳,t=935 s 打印 `[heartbeat] gateway never became ready; heartbeat disabled`——正好是 900 s 探针预算用尽。正常跑无网关,符合预期;但也说明该探针在"服务在监听但拒绝匿名请求"时同样会耗尽预算。
  - 旧探针用**无鉴权** `GET /api/games`,而 `arc_agi/base.py::_fetch_from_api` 对同一端点发送 `X-Api-Key`。若网关对匿名请求回 401/403,`urllib` 抛 `HTTPError`,旧实现判"未就绪"→ 心跳自禁 → 15 分钟无动作死亡(与 publicScore 0.00 自洽)。
  - notebook 用 `KAGGLE_IS_COMPETITION_RERUN` 决定走竞赛网关,而 ADR-0018 已记录该变量在 setup 子进程不可见。若 notebook 进程同样看不到,重跑会**回落到离线局**,根本不碰竞赛 scorecard——这条失败面 ADR-0024 未覆盖,且同样给出 0.00。
- 决策:
  1. notebook cell 7:`true_submission = KAGGLE_IS_COMPETITION_RERUN or 网关可达`。`_gateway_reachable` 先做 DNS 判定(正常跑快速返回,不浪费预算),再接受任何 <500 的 HTTP 应答作为"网关在监听";cell 9 开跑前做一次零等待复查,网关晚到也能升级。
  2. 心跳 `_probe_gateway` 携带 `X-Api-Key`,并把 401/403/404 视为"已就绪"。
  3. 心跳开卡改为 5 分钟有界重试;每次重试前重读交接文件,agent 抢先开卡时立即采用。
  4. agent 续用 heartbeat guid 时,首帧为空最多再 RESET 3 次(competition 模式不允许重新 `make`)。
  5. `Benchmark.run` 中单局 `start_game()` 失败只跳过该局并打印 traceback;全部失败才显式报错。避免一局失败让 25 局全部归零。
- 跨进程凭据复核:`arc_agi/api.py` 的 guid 复用只依赖网关进程内 `_environmentCache` 与 `api_key` 匹配(第 289 行),与 cookie/session 无关;心跳与 agent 都用 `ARC_API_KEY=test-key-123`,故跨进程续用成立。ADR-0024 的"未决风险"据此降级。
- 本地验证:`verify_heartbeat_handoff.py` PASS;`verify_heartbeat_races.py` 三条竞态全 PASS;新增 `verify_hardening.py`(401/403/404/5xx/拒连/DNS 不解析 + 单局失败跳过 + 全失败显式报错)PASS;`verify_nb_probe.py`(直接执行 notebook cell 7 的真函数)PASS。
- 产物:`flagg111/arc2026-taaf-src-v2` version 2(heartbeat.py 下载后 SHA256 与工作区一致)、kernel `flagg111/arc2026-sub4` version 4。

## ADR-0026(2026-10-24):会话必须能自己收尾;提交 57589213 是 Kaggle 系统错误
- 状态:已实现,本地四项验证通过;kernel version 5 已推送,待一次正常跑 + 一次提交验证。
- 证据:
  - v4(kernel version 4)13:33 推送,正常跑,19:28:45 被置为 ERROR,存活 5 h 55 m。SSE 日志 0 字节、输出仍回放 v3 的产物 ⇒ **没有任何栈信息**,无法定位卡点。
  - `source-dataset/deploy_target.pkl` 里 `KaggleTarget.max_runtime_s = 43200.0`(12 h),而 notebook 的 `soft_end = NOTEBOOK_START + (max_runtime_s - 600)` = **11 h 50 m**。正常跑根本没有"预期 ~100 分钟"的边界。
  - 历史 `benchmark.json` 显示每局都跑满 `max_runtime_s_per_game = 1800`,25 局 / 并发 10 = 3 波,`final_wallclock_seconds` 恰好是 1801/3601/5400。健康形貌 = ~20 min 加载 + ~90 min 对局。
  - `max_runtime_s_per_game` 只在 worker 线程两次 analyzer 调用之间被 `should_stop()` 轮询。某次调用真正卡住时 `asyncio.gather` 永不返回,而 `_cancel_at` 在 11.8 h 之后 ⇒ 会话只能等平台杀。
  - `played_solver.teardown()` 与 `session.close()` 是同步调用,competition 模式下含无超时的 HTTP;原先在 `finally` 里裸调,同样可无限阻塞。
  - `asyncio.wait_for` **不能**中断正在运行的 executor future(实测:第一版 `wait_for(run_in_executor(...))` 面对 600 s 阻塞线程照样挂住)。必须用 `asyncio.wait` 到期即放弃;而默认 executor 会在 `asyncio.run` 收尾时被 join、`ThreadPoolExecutor` 的线程非 daemon 会阻止解释器退出 ⇒ 被放弃的调用必须跑在 **daemon 线程**上。
  - 提交 **57589213** 17:11 本地成交 → 19:29(pending 2 h 18 m)转为 `status=error`,`errorDescription = "A system error. Please try resubmitting..."`,`totalBytes=0`。**这是 Kaggle 侧系统错误**,既不能证实也不能否定 ADR-0024/0025;当日额度已被它用掉。
  - 平台侧上限旁证:`NvidiaRtxPro6000` 会话在 5 h 55 m 被杀,按 ~6 h 计。
- 决策:
  1. `HarnessSolver._run_games`:每局跑在 daemon 线程,用 `asyncio.wait` 等到 `max_runtime_s_per_game + game_hard_stop_grace_s`(默认 300 s);超时则把该局标 `crashed`、写 `solver_note`、放弃该线程并继续下一局。不再使用 `ThreadPoolExecutor`(并发上限已由 `Semaphore` 保证)。
  2. `Benchmark`:新增 `teardown_timeout_s`(默认 900 s);`teardown()` 与 `session.close()` 改为 daemon 线程 + `asyncio.wait`,超时打印一行后继续。
  3. notebook cell 1:武装 `taaf-hard-stop` 守护线程,默认 `TAAF_HARD_STOP_SECONDS=14400`。到点后 `faulthandler.dump_traceback(all_threads=True)`(被平台杀的会话日志不可取,全线程栈是唯一可得的死后证据)、写占位 `submission.parquet`、`os._exit(0)`,使版本仍能 COMPLETE。
  4. notebook cell 5:setup 子进程加 `timeout`(默认 `TAAF_SETUP_COMMAND_TIMEOUT_SECONDS=6300`),超时显式报错而不是干等。
  5. notebook cell 6/9:新增 `_deadline`(`SIGALRM`;非 Linux 或非主线程自动降级为 no-op),给 `_competition_games()` 的网关枚举加 30 min 上限。
- 本地验证:`work/verify_hard_stop.py` 4 项 PASS(挂死局在 3.00 s 被放弃且其余局照跑;阻塞 teardown 1.00 s 放弃;整条 `Benchmark.run` 在挂死局下 3.00 s 返回);`work/_watchdog_child.py` 直接执行 cell 1 的真实文本,验证到点退出 + 全线程栈 + 占位文件;`work/verify_deadline.py` 验证降级路径;回归 `verify_benchmark_competition.py` / `verify_full_sequence.py` / `verify_nb_probe.py` 全 PASS。
- 产物:dataset `flagg111/arc2026-taaf-src-v2` version 3(线上 1011 文件,6 个关键文件字节数逐一核对一致);kernel `flagg111/arc2026-sub4` version 5(19:36 本地推送,bundle 内 999 个源文件与工作区 SHA256 全等)。
- 待验证:① v5 能否在 ~2 h 内 COMPLETE;② 若仍卡住,4 h 的全线程栈会直接指出卡点;③ 明早 08:00 本地(00:00 UTC)用 v5 提交,只有 `publicScore > 0.00` 才算 ADR-0024/0025 成立。
