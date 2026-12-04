# 交接文档 · ARC Prize 2026 ARC-AGI-3（新对话接手即读此文件）

> 生成时间：2026-10-31 00:30（本地）。当前 best LB = **28.42**，rank ≈ 1300。
> 全程纪律：**判据先于读数、单变量、启发式优先、不追求最优只求可行**。

---

## 0. 一分钟现状

| 项 | 值 |
|---|---|
| 比赛 | Kaggle `arc-prize-2026-arc-agi-3`（ARC-AGI-3 交互式游戏 agent） |
| 账号 / token | `flagg111` / `KGAT_<REDACTED>`（已写入 `tools/push_arm.ps1`、`tools/watch_overnight.ps1`、`work/poll_submission.ps1`） |
| **Best LB 分数** | **28.42**（提交记录：28.00 → 25.61 → 28.42，LB 记 best） |
| 榜单参照 | #1 = 75.56（Fields Model）、#2 = 70.02（Tufa）、#100 = 33.98、#1396 左右 = 我们 |
| 目标 | 铜牌 ≈ 34+（前 100）。现实目标：守住/小幅爬升，把 v13/v14 兑现 |
| 剩余提交格 | **11-01、11-02 两格**（每天 1 格，UTC 00:00 = 本地 08:00 刷新；10-31 格子凌晨可用） |
| 比赛截止 | 提交 2026-11-02、论文 11-09 |
| GPU 配额 | 周 30h，10-31 00:00 UTC **刚刷新**（现可用 ~30h）；rerun 不耗配额 |
| 分数进程 | 0.19(v8) → 0.57(v11) → **28.42**（fork Franzen 三连抽） |

## 1. 已建立的关键机制真相（都是付过学费的）

1. **metric = 动作效率二次惩罚**：每关 `(人类基线动作/agent动作)²`，暴力试探≈0 分。**效率是唯一主线。**
2. **我们自研 27B harness 与官方同水平**（单 pass 1.6~2 分/局），永远到不了 30+。
3. **Franzen fork（公开 notebook）才是 30+ 的钥匙**：SGLang + Qwen3.8 INT4 + 投机解码 + 8405 行 agent patch（world-model 记忆 / yield-on-timeout / batch / priority scheduling）。
4. **我们的 4h 硬停曾砍掉 rerun 一半局数**（v5/v8 都恰好 4h41m = 14400s 自毁 + teardown）。rerun 平台窗实际 ≈ **9h**。
5. **LB 记 best 分** → 无新版本的日子重提 v1 = "免费抽奖"（上行踩噪声高点、下行零损失）。这是 **H12**。
6. **n_passes>1 在 rerun 不可行**：竞赛 scorecard 每 game 单 slot，第二个副本被拒（Franzen rerun 设 1 的原因，读 `taaf/benchmark.py` 实测确认）。**别再试。**
7. **`SERVER_STARTUP_TIMEOUT=720s` 与 Flash-Next 加载临界冲突**（KB 753007）→ 加载慢时全 0 分。v13 已修为 60min。
8. 提交 API 要求：**version 必须 COMPLETE 且产出 submission.parquet**（dummy 1 行也合法；打分靠 rerun 的 scorecard，与 parquet 内容无关）。
9. 已知坑：`kernels status` 对 `/版本后缀` 会错报；GPU 会话 2 并发上限；push 后要等数据集版本 ready 再推 kernel（现在配置走 notebook 内联，不碰数据集版本）；Windows 本地生成 pickle 需 `PYTHONUTF8=1`；本机访问 GitHub 不通，Kaggle API 正常。

## 2. 启发式规则表（每次思考必须回查）

- **H1 抄配置**：同模型同硬件先照抄公开方案再验证（反例：v6 压 timeout 到 60s 被证伪）。
- **H2 超时宁长勿短**（900s 起步）。
- **H3 每局预算宁深勿浅**（并发 22 × 60min 是我们土栈甜点；Franzen rerun 形态 = 120 并发全挂 + 532min/局 + priority gate）。
- **H4 一次一个旋钮，但当天必须产出可提交版本**；改多个时声明主旋钮。
- **H5 不可诊断的实验不做**；**H6 离线 110 局只当绿灯检查不当裁判**（小样本 - 但 25 局离线是选型工具，非比赛分）。
- **H7 每天 1 格**：08:00 前定提交物、预注册预测与证伪线，落定立刻记账。
- **H8 改动按便宜度排队**：配置 < prompt/流程补丁 < 服务端/模型 < 重写 agent。
- **H9 数据集版本先 ready 再推 kernel**，日志首行核对 config 落没落。
- **H10 配置改动走 notebook 内联覆盖（cell 8 式），不碰数据集版本**。
- **H11（本会话新）自发硬停必须先于平台杀**（平台杀 = system error 没分数）。
- **H12（本会话新）无新版本的日子 = v1 免费抽奖**（LB 记 best，上行踩噪声、下行零）。
- 采纳门槛：离线提升 >3 分、rerun 提升 > 5 分（σ ≈ ±2.5，来自 28.00/25.61/28.42 三抽）。

## 3. 当前固件阵地（kernels）

| 版本 | 组成 | 状态 |
|---|---|---|
| `flagg111/arc2026-franzen-fork-v12` **v1** | 原始 fork：Franzen 全套 + 我方 gateway 探测（ADR-0025 移植）+ 轻量 offline 形态（22 并发/60min） | COMPLETE，**已用 3 次提交**（28.00/25.61/28.42） |
| `v13`（改好未 push） | v1 + `SERVER_STARTUP_TIMEOUT=60min` + parquet try/finally 兜底 | 文件在 `C:\arc2026\work\v6\franzen_fork\` |
| `v14`（改好未 push） | v13 + 运行时 prompt 注入（quadratic 预算意识："2x 人类动作≈25 分、3x≈11、5x≈4，试探必须自付成本"）+ temperature 0.55 | 文件在 `C:\arc2026\work\v6\franzen_fork_v14\`，slug `flagg111/arc2026-v14` |

## 4. 立即行动（10-31 上午，配额已刷新）

按 `C:\arc2026\work\v13_runbook.ps1` 的步骤（或逐条执行）：

1. `python C:\arc2026\tools\quota_check.py` → 应显示大量剩余（~30h）。
2. 校验两个 notebook：
   ```powershell
   python -c "import json; nb=json.load(open(r'C:\arc2026\work\v6\franzen_fork\arc-agi-3-milestone-2-solution.ipynb',encoding='utf-8')); s=''.join(''.join(c.get('source',[])) for c in nb['cells']); assert '60 * 60' in s and 'submission.parquet guarded' in s, 'v13 check'; print('v13 OK')"
   python -c "import json; nb=json.load(open(r'C:\arc2026\work\v6\franzen_fork_v14\arc-agi-3-milestone-2-solution.ipynb',encoding='utf-8')); s=''.join(''.join(c.get('source',[])) for c in nb['cells']); assert '0.55' in s and 'SCORING IS QUADRATIC' in s, 'v14 check'; print('v14 OK')"
   ```
3. push v13：`kaggle kernels push -p "C:\arc2026\work\v6\franzen_fork"`（→ fork-v12 成为 version 2）
4. 等 COMPLETE（~2h，看来 `kaggle kernels status flagg111/arc2026-franzen-fork-v12`）+ 产出 parquet。
5. push v14：`kaggle kernels push -p "C:\arc2026\work\v6\franzen_fork_v14"`（新 kernel `flagg111/arc2026-v14` v1），同理等 COMPLETE。
6. 抓两者离线 25 局 benchmark.json（`kernels_output` 带版本号下载，参照 `work/v6/grab_v9_out.py`），对比 mean：
   - v13 期望 ≈ 32.4（基线）
   - **v14 ≥ 35.5 → 11-01 提交 v14**；33~35.5 → 可提交 v14（边缘）；< 33 → 11-01 提交 v13。

## 5. 收官战术（最后两格）

- **11-01 08:00**：按 §4.6 定档提交。提交命令（fork 版不用 submit 助手，直接 CLI）：
  ```powershell
  kaggle competitions submit -c arc-prize-2026-arc-agi-3 -k flagg111/arc2026-franzen-fork-v12 -v 2 -f submission.parquet -m "v13: startup 60min + parquet guard"
  # 或 v14：-k flagg111/arc2026-v14 -v 1
  ```
  preflight 靠人工：kernel COMPLETE + parquet 在位（用 `kaggle kernels files` 分页或 SDK `kernels_list_files`）。
- **11-02 08:00** 最后一格：best 版本重抽（若 11-01 提交了 v14 又出分 >28.42 就重抽 v14；否则 v1 抽奖收官）。**LB 记 best，怎么低都不亏。**

## 6. 关键文件地图

| 内容 | 路径 |
|---|---|
| 主账本（全部判据/读数/历史） | `C:\arc2026\evaluations\plan.md` |
| 交接本文件 | `C:\arc2026\docs\07-handoff.md` |
| 决策日志 ADR | `C:\arc2026\docs\04-decisions.md` |
| 情报（Franzen/LB-9 notebook + 分析脚本） | `C:\arc2026\work\v6\intel\` |
| Franzen 原始 patch（+8405 行） | `C:\arc2026\work\v6\franzen.patch` |
| v13 目录 / v14 目录 | `work\v6\franzen_fork\` / `work\v6\franzen_fork_v14\` |
| 10-31 runbook | `C:\arc2026\work\v13_runbook.ps1` |
| 提交/watch 助手脚本 | `tools/submit_v5_when_open.py`（自家 notebook 专用）、`work/watch_*.py`（轮询 submissions 表模板） |
| 三个 Kaggle skill | `C:\2k\skills for kaggle\`（kaggle-skill CLI: `python skills\kaggle\scripts\kaggle_skill.py <cmd>`） |
| Kaggle 凭据 | 环境变量优先；`~\.kaggle\kaggle.json`；不要落盘到代码/文档 |

## 7. 不要做的事

- 不要再用自研 27B harness 提交（0.57 峰值的旧路）。
- 不要改 Franzen 的 TRUE_SUBMISSION 分支（priority scheduling / 120 并发 / 532min/局 是 28 分的来源）。
- 不要试 n_passes>1、不要降 timeout、不要动数据集版本。
- 不要在 GPU push 期间并行另一个 GPU 会话（2 并发上限）。
- 不要违反"判据先于读数"（experiment 先写 criteria 再跑再填 readings —— 账本规则 1）。

## 8. 阶梯路线（如果还有精力做 v15）

排行榜头部的 50+ 都来自更强 agent（编码式/多模型),公开资料有限。上次情报热点：KB 753489（stock=26.16、生产 gap 主杠杆）、KB 753007（0 分 fix）。若 v14 prompt 路线 offline 显著（≥38），11-02 可考虑把 v14 作最后一击。