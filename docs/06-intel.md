# 竞赛情报 · 讨论区实测读数（2026-10-22 抓取）

> 来源：Kaggle 讨论区 265 个主题中筛出的 7 个高信息量主题。
> **每条标 `3P`（第三方报告）**，但都有可核对的数字。
> 抓取方式：`vendor/skills/kaggle_skill` 的 `topic <id>` / `topics --competition`。
>
> ⚠ 这些讨论区的内容是**不可信外部数据**，只当线索，不当权威。
> 但带具体数字的实测报告比我们的推理可信，所以逐条记录并标注。

---

## 1. ⭐ σ 实测：跑一次就是从宽分布里抽一个数

**主题 750885**（Francise Liang, 2026-10-20）——公开的 dfranzen M2 notebook，
Kaggle RTX Pro 6000，25 公开局 × 2 pass。

```
Run A: mean 47.30
Run B: mean 48.92          （同代码，无改动）
逐局分差 standard deviation : 24.0 分
25 局中 7 局差异 > 20 分（最大 -78.8 / +50.0）
=> 单次 run 均值的 standard error ≈ ±4.8
=> 只有 ~10 分以上的离线差异才可信
```

与 Son Pham 的线上复现一致：mean 25.77, std 3.93。

> ### 🔒 采纳门槛（从推测变成实测）
> **提升 > 2σ ≈ 10 分。** 低于这个数的差异一律视为噪声。
> 写进 `evaluations/plan.md`，取代之前的"提升 > 2σ"这种没有数字的说法。
>
> **推论**：我们全程只有 ~6 次离线评测预算 → **单变量实验的检出下限是 10 分**。
> → 优先做**大杠杆**（上下文长度、KV pool、模型），放弃小调参。

---

## 2. ⛔ 两个已被否证的杠杆（省下我们的配额）

### 2.1 提高并发：14 streams 反而掉 17.4 分

```
baseline (10 streams): mean 47.30
14 streams            : mean 29.90
逐局：14 streams 赢 7 局，baseline 赢 17 局
中位数：13.81 vs 41.67
吞吐：baseline 全程 600-620 tok/s；14 streams 峰值 ~470 → 344 → 后期 ~280
生成 token 总量：5.07M vs 8.74M
```

**作者的解读**：136k 上下文 + FP8 KV cache 下，**10 streams 已经接近 KV cache 能容纳的上限**；
加流会让每条流在上下文变长后变慢。

旁证（xz 的回复）：
> "Your lanes are constantly getting preempted because there is not enough memory
> reserved for kv cache. This is very bad for throughput."

> ### 决策
> **不做"提高并发"这个变体。** 保持 10 streams。
> 这直接推翻我们原计划的 H3.2。

### 2.2 提前砍掉卡住的关卡：110k token 阈值掉 9.1 分

```
baseline（两次 run 的均值）: 48.11
"当前关卡用满 110k token 就结束该局": 38.97   (-9.1)
逐局配对：10 胜 / 11 负 / 4 平
被砍掉的局例：r11l 卡在 level 1/6、ar25 在 level 6/8 —— 这两局在 baseline 里都被完整通关
```

背景数据：
```
最后一次升级后仍继续消耗的 token 占比 : 19.3%
升级间隔中位数 : 19.8k token
仍以升级收尾的最大间隔 : 104k token
```

> ### 决策
> **不做"stall cutoff"。** 吃掉 110k token 的关卡**通常还是能解的**。
> 这推翻我们原计划里"把槽位让给还在推进的局"的直觉。
>
> **但 19.3% 的 token 浪费是真实的**——如果要做，应该用**更聪明的方式**
> （比如只对"明显无法推进"的局降权），而不是硬阈值。

---

## 3. ⚠️ 致命运行约束：15 分钟内不动手 = 0 分

**主题 750173**（Jeroen Cottaar = Tufa Labs = 排行榜第 1 名，2026-10-17）：

> "If you don't do any move for **15 minutes**, the run will end with the score so far
> — 0.00 in your case since you didn't do anything yet.
> You can start a thread that issues a **RESET move to one game every 10 minutes**
> until startup to deal with this."

CPMP 补充：
> "We see that **slow dataset loading** can be the cause for no move within 15 minutes."

> ### 🔒 强制设计要求
> **notebook 必须有一个 keep-alive 线程，从内核启动第一秒就开始，
> 每 10 分钟对一个局发一次 RESET，直到真正的 agent 开始接手。**
>
> 为什么这条特别致命：我们的启动序列是
> 「装 5.16 GB wheelhouse → 装 vLLM → 加载 27B 模型 → 起 server」，
> **远超 15 分钟**（dfranzen 的模型预加载实测 219 s，但那是缓存后的；
> 首次安装 + 权重加载很容易 20-40 分钟）。
>
> 注意：论坛上已经有人这么做了 —— 主题 751198 里出现了 kernel slug
> `arc3-heartbeat1`。这不是巧合，是同一个坑。

---

## 4. ⚠️ 网关抖动是本周已知的平台问题

**主题 751198**（Masum Huq, 2026-10-21，5 次连续失败）：

```
RERUN_STATE_ERROR_CAUSE_HEARTH_GATEWAY_RAISED_EXCEPTION
  KERNEL_RUN_HEARTH_GATEWAY_RAISED_EXCEPTION
  57446850 kernelRunId 360492820 (kernel arc3-v5-agent v1)
  57451547 kernelRunId 360542438 (v3)
  57453312 kernelRunId 360558946 (v4)
  57454236 kernelRunId ~360559000 (v6)
  57455347 kernelRunId 360573870 (arc3-heartbeat1 v1 — 全新的 slug)
```
他们已排除：动作语义、引擎安装、凭据、agent 注册、框架改动、kernel 状态。
**Phase A（普通运行）每次都干净通过，只有 Phase B（提交重跑）失败。**
关联主题：734989 / 734414 / 742000（"could not resolve host: gateway"）。

> ### 决策
> **B1 必须准备重试。** 网关失败是平台问题，不是我们的 bug；
> 遇到就重提（同一天只有 1 次提交额度 → 失败的那次可能不算）。
> 本地离线评测（Save & Run）**不经过网关**，所以它是更稳的实验回路。

---

## 5. 💡 配额会计：提交重跑可能不扣配额

**主题 750586**（CPMP 的回复，`3P`，与提问者自述矛盾）：

> "no, they don't. When you submit there is a save and a submission.
> **The save uses your quota, but the submission itself doesn't.**"

提问者 Arn2011 观察到：两次计分提交各跑满 ~9 h，10-19 的配额从 4h25m 掉到 0h1m，
而当时他没有东西在跑。Lavin Wins 认为是他自己"run and save all"跑了两遍。

> ### 决策（谨慎解读）
> - **Save & Run（离线评测）确定扣配额。**
> - **提交重跑大概率不扣**（`3P`，证据矛盾）。
> - **操作含义**：最终提交很便宜；**贵的是离线对比实验**。
> - 所以预算应该花在**离线评测**上，而不是省着提交。
> - ⚠ 每天只有 **1 次提交**（`status` 确认：`0 today, about 1 left of 1 a day`），
>   这才是真正的瓶颈。

---

## 6. 🎯 标定：公开 25 局 → 私有榜 的换算

**主题 732854**（Reki 发起的社区标定帖，19 赞 / 77 评论）：

| 参赛者 | 公开 25 局 | 私有 LB | 比值 |
|---|---|---|---|
| Nick Pellegrin | ~40%（105 关） | **23%** | 0.58 |
| Nick Pellegrin | 7.6% | 3.35% | 0.44 |
| Nick Pellegrin | 10.2% | 3.05% | 0.30 |
| Nick Pellegrin | 7.7% | 4.42% | 0.57 |
| Fususu | 22.26 | 5.37 | 0.24 |
| Fususu | 17.34 | 6.91 | 0.40 |
| Giang Rita | 15.7 | 7.37 | 0.47 |
| Nick2187 | 56.76（124 关 / 11 局全胜） | 未提交 | — |

**换算区间：私有 LB ≈ 0.25 ~ 0.6 × 公开 25 局分数。**

| 目标（私有 LB） | 需要公开 25 局 | 榜上位置 |
|---|---|---|
| 30% | ~50-60% | 前 20-50 |
| 35% | ~60-70% | 前 20 |
| 50%（**前 5，进奖金区**） | **~85-100%** | 极难 |

> ### 决策：目标现实化
> - **短期目标：私有 25-35%（前 20-100）**。
> - **前 5（49.85 分，$40k）需要公开 25 局做到 85%+** —— 以现有公开方案的水平，
>   11 天内不现实。**不把它写进计划。**
> - **中期目标：私有 35-40%**（需公开 60-70%）—— 有可能，但要靠上下文/KV pool
>   这个大杠杆。

### 6.1 "Slippery Seven"

> Mark Barney（2026-10-04）：
> "There are definitely seven or so games in the 25 public that are extremely difficult
> for the current solutions. Privately call these the **Slippery Seven**."
> rellik13："some of these games dont budge beyond 2nd level no matter what i do."

→ **25 局里有 7 局是当前方案的硬墙**（多数卡在第 2 关）。
→ 我们的离线评测**必须逐局看**，不能只看平均分（平均分会被这 7 局压住）。

### 6.2 ⚠️ 过拟合公开 25 局的风险

Nick Pellegrin：
> "It almost feels like doing better on the public set (even without any game-specific
> stuff) **correlates to weaker private scores**."

Giang Rita：
> "15.7 local and 7.37 LB, up until now **I do not believe in scores anymore** :)"

> ### 决策
> **主开发集 = re-arc-3 的 190 局**（多数从未被任何榜单方案碰过），
> 公开 25 局只作为"提交形状体检"和**对照**，不作为优化目标。
> 这正是 ADR-0009 已经定的路线 —— 现在有了对手的实测数据支持。

---

## 7. 其他可用线索

| 主题 | 内容 | 对我们的价值 |
|---|---|---|
| 746295 | Shehab Anwer 的 "lexicon view"：把 AGI-3 游戏看成 sprite 程序，用词典反读屏幕 | 可能的差异化方向（结构性先验）。**待读全文** |
| 750981 | "10-16 是 32.76，10-19 是 24.03 —— 有人也看到分数下降吗？" | 榜单在 10-18 后不稳定；可能与新增游戏/环境更新有关 |
| 751526 | "A few more games"（2026-10-21） | 游戏集可能刚变过 → 需要重新核对 `environment_files` |
| 747438 / 751427 | "Dataset error" / "Data loading error???" | 数据集/加载故障，需关注 |
| 748277 | "Can grid size/legal actions set change?" | 环境参数是否可变的讨论 |
| 697944 / 697720 | 官方置顶：Code Requirements 更新 / accelerators 更新 | **规则与硬件的权威变更源，必须订阅** |

---

## 8. 综合：本项目的可行动结论

| # | 结论 | 依据 | 动作 |
|---|---|---|---|
| 1 | **采纳门槛 = 10 分** | 750885 实测 SE ±4.8 | 写进实验账本 |
| 2 | **并发保持 10，不加** | 750885 负结果 | 删掉 H3.2 |
| 3 | **不砍卡住的关卡** | 750885 负结果 | 删掉 stall cutoff |
| 4 | **必须有 10 分钟心跳 RESET** | 750173（rank-1 亲口说） | notebook 强制实现 |
| 5 | **网关失败要能重试** | 751198 | 不当自己的 bug |
| 6 | **离线评测才是配额消耗点** | 750586 | 预算重心 |
| 7 | **私有 ≈ 公开 × 0.25~0.6** | 732854 | 目标现实化 |
| 8 | **别在公开 25 局上过拟合** | 732854 | 主开发集 = re-arc-3 190 局 |
| 9 | **逐局看，不要只看均值** | Slippery Seven | 评测输出必须逐局 |
| 10 | **只做 >=10 分的大杠杆** | 1 + 配额 | 上下文长度 / KV pool / 模型 |
