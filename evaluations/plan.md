# 实验账本 · ARC Prize 2026

## 规则（继承自已付过学费的两场比赛）

1. **判据写在跑之前。** 每次实验先建 `attempts/<id>.json`，填 `criteria`，再跑。
   跑完只许填 `readings`，**不许回头改 `criteria`**。改了就作废。
2. **单变量。** 一次对照只改一处。多个改动混在一起的读数无法归因，不算实验。
3. **先测噪声。** 没有任何 σ 之前，所有"提升"都是噪声。采纳门槛统一设为 **提升 > 2σ**。
4. **撤回也留档。** 被否决的机制连同否决理由永久保留，删掉等于没做过。
5. **代理裁判不上报。** 本地小样本只能用于判断方向，永远不能写成比赛分数。
6. **凭据不落盘。**
7. **能做成确定性门禁的，不要写成提示词散文。**

---

## 当前状态

**零真读数（比赛分数）。** 我们还没有在 ARC-AGI-2 / ARC-AGI-3 上跑过一次真模型。
下面所有 `criteria` 都是预注册的，`readings` 全空。
任何人填 `readings` 前，先确认 `criteria` 已经写完。

> ⚠ 例外：`readings` 里**非分数类**的条目（S0 的接入项、ARC-2 的本地基线）
> 是可以填的——它们不是比赛分数，只是工程读数。**比赛分数一栏仍然全空。**

---

## S0 · 接入（阻塞中）

- **目的**：拿到第一个真实读数所需的全部前置条件。
- **判据（预注册）**：
  - `kaggle_auth`: `kaggle competitions list` 成功返回 ≥1 条
  - `rules_accepted`: 两个赛道的网页都显示 "Joined"
  - `gpu_quota_read`: 读到 `totalTimeAllowed` 与 `quotaRefreshTime`
  - `lb_read`: 两个赛道的 Public + Private 榜单都存成 csv
  - `data_downloaded`: AGI-2 的 4 个 json + AGI-3 的 `arc_agi_3_wheels` + `environment_files` 落地
  - `arc2_local_baseline`: 8 对称 + 全局色映射在 evaluation 集本地跑通
    （**参考值 9/1076 = 0.84%**，来自公开讨论帖，标注 `3P`，只作 sanity check 不作目标）
- **不通过怎么办**：不进入 S1。S0 失败说明我们对赛道的理解有误，
  此时任何策略性结论都不可信。

```json
{
  "id": "S0-access",
  "hypothesis": "We can authenticate to Kaggle, join both tracks, read the quota/leaderboards, and download the competition data.",
  "criteria": {
    "kaggle_auth": "pass",
    "rules_accepted": "both tracks",
    "gpu_quota_read": "pass",
    "lb_read": "both tracks, public + private",
    "data_downloaded": "both tracks",
    "arc2_local_baseline": "runs end-to-end"
  },
  "readings": {
    "date": "2026-10-21",
    "kaggle_auth": "pass (flagg111, user_id 27100225, MCP authorize -> 'User is already authorized')",
    "rules_accepted": "pass (2026-10-22, user accepted in browser; both tracks now download data)",
    "gpu_quota_read": "pass (108000s total = 30h/week; 19808s used = 5.5h; refresh 2026-10-24)",
    "lb_read": "pass (both tracks, public, 3122 + 3200 rows captured to evaluations/lb/)",
    "data_downloaded": "pass - AGI-2: all 6 files (1000 train / 120 eval / 240 test-placeholder / sample_submission); AGI-3: 148 files (30 wheels incl arc_agi 0.9.8, 25 official games, 190-game re-arc-3 catalog, official agents repo)",
    "arc2_local_baseline": "pass - dev/val/proxy splits run in 10s: train 12/1076 = 1.12% (published reference baseline = 9/1076 = 0.84%, same denominator); val 0/172; proxy 2/259",
    "label": "PASS: 6 of 6 criteria confirmed (2026-10-22)"
  }
}
```

---

## S1 · AGI-3 第一次端到端

- **目的**：证明提交通道是通的。**要的是链路，不是分数。**
- **判据（预注册）**：
  - `notebook_pushed`: notebook 版本创建成功
  - `machine_shape_echoed`: push 后读回的 `machineShape` 与预期一致
  - `submission_generated`: Kaggle 为 110 个游戏生成了提交文件
  - `lb_score_returned`: 拿到一个非空分数（**哪怕 0.00**）
  - `no_blank_submission`: 产出不为空
- **不通过怎么办**：不进入 S2。

```json
{
  "id": "S1-arc3-e2e",
  "hypothesis": "The duck-harness-derived notebook runs on Kaggle hardware, plays the hidden games, and produces a scored submission.",
  "criteria": {
    "notebook_pushed": "pass",
    "machine_shape_echoed": "pass",
    "submission_generated": "pass",
    "lb_score_returned": "pass (any value, including 0.00)",
    "no_blank_submission": "pass"
  },
  "readings": {}
}
```

### ⭐ 第一个真读数（2026-10-22，kernel v10，官方 25 公开局，离线 Save & Run）
链路全通：dataset 建好 → kernel 推上去 → GPU 形状断言通过
（`NVIDIA RTX PRO 6000 Blackwell Server Edition` ×1）→ 可搬移 CPython 3.12 解压并
校验 SHA256 → cp312 wheelhouse 装好 → **vLLM 起来了，模型真的回答了**
（冒烟测试输出 `Generated: 2 + 2 equals 4.`）→ 25 局真的在打。

```
games reported : 25
mean score     : 0.4608      (4 局非零)
total actions  : 843
total tokens   : 339,641
0-action games : re86, s5i5, sb26, su15, tr87   (5 局没拿到槽位)
非零局: r11l 4.76 (1/6) · lp85 2.78 (1/8) · ls20 1.20 (1/7)
```

**对照社区标定（讨论区 732854，25 公开局）**：
FusuSu 17.34 / 22.26 · Giang Rita 15.7 · Nick Pellegrin 7.6~10.2（35~44 关）
· dfranzen 的 M2 notebook **47.30 / 48.92**（两次跑）· Nick2187 56.76

→ **我们离社区基线还差一个数量级。** 这不是"跑通了但分数低"，而是**配置差距**，差距来源明确：

| 我们的配置 | M2 前三名的配置 | 影响 |
|---|---|---|
| `context_window = 32768` | **131072 / 147072 / 69632** | agent 的历史被截断 → 失忆 |
| `max_model_len = 65536` | 139264 / 147072 / 69632 | 同上 |
| `n_passes = 1`、每局 30 min | 离线评测 2 pass、每局 45 min | 每局探索次数 |
| 25 局 / 并发 10 / **5 局 0 action** | 同并发但每局有时间 | 时间预算被前几波吃光 |

→ **下一个单变量就是上下文长度**（H3.3），这是前三名都明确写出来的最大杠杆。

> 记录一下本轮踩到的 5 个坑，全部已修（见 ADR-0013/0014 与 `docs/06-intel.md`）：
> ① `www.googleapis.com` 不可达 → 上传卡死；② 镜像 Python 升到 3.13，cp312 wheelhouse 装不上；
> ③ 镜像的 `/usr/bin/python3.12` 没有 pip；④ cp312 site-packages 污染 notebook 的 PYTHONPATH；
> ⑤ **在 Windows 上生成的 bundle pickle 里是 `WindowsPath`，Linux 根本反序列化不了**。

---

## S2 · 噪声基线（σ）—— **已有第三方实测值，可直接采用**

- **目的**：算出 σ。**没有 σ，后面所有比较都是自欺欺人。**
- **设计**：同一配置 × ≥2 次重跑（同任务集、同服务会话、同硬件形状）。
- **判据（预注册）**：
  - 得到 per-game score 的样本标准差 σ
  - 后续采纳门槛统一设为 **提升 > 2σ**
- **工具**：AGI-3 用 `ref/duck-harness/ARC3-Inference/inference/tools/significance.py`
  （配对检验 + bootstrap 90% 区间 + `P(true_delta > 0) >= 0.90` 判定）。
- **注意**：σ 若大到 2σ 超过榜首差距，说明必须靠**多次重跑取最好成绩**，
  而不是靠单次提分。

### ⭐ 已有实测值（讨论区 750885，Francise Liang 2026-10-20，`3P`）

公开的 dfranzen M2 notebook，Kaggle RTX Pro 6000，25 公开局 × 2 pass：

```
Run A mean 47.30 / Run B mean 48.92   （同代码，无改动）
逐局分差 std            = 24.0 分
25 局中 7 局差 > 20 分（最大 -78.8 / +50.0）
=> 单次 run 均值的 SE   ≈ ±4.8
=> 只有 ~10 分以上的差异才可信
```

与 Son Pham 的线上复现一致（mean 25.77, std 3.93）。

```json
{
  "id": "S2-sigma",
  "hypothesis": "Run-to-run variance of the AGI-3 harness is small enough to use a 2-sigma adoption threshold.",
  "criteria": {
    "repeats": ">= 2",
    "sigma_computed": "per-game score std",
    "adoption_threshold": "2 * sigma"
  },
  "readings": {
    "date": "2026-10-22",
    "source": "3P - discussion topic 750885 (Francise Liang), public dfranzen M2 notebook, 25 games x 2 passes, Kaggle RTX Pro 6000",
    "run_means": [47.30, 48.92],
    "per_game_delta_std": 24.0,
    "games_differing_gt_20": "7 / 25",
    "run_mean_standard_error": 4.8,
    "trustable_offline_delta": 10.0,
    "cross_check": "Son Pham online copies: mean 25.77, std 3.93",
    "adoption_threshold": "10 points (= 2 * SE)",
    "label": "ADOPTED as the project's noise floor. Our own repeat runs are still owed, but 10 points is the working threshold."
  }
}
```

---

## S3+ · 单变量变体

每个变体一行。**判据必须在跑之前写死。**

| ID | 赛道 | 假设 | 单变量 | 判据 | 读数 |
|---|---|---|---|---|---|
| H3.1 | AGI-3 | 更大的本地模型 / 更大 KV pool 提分 | `server.model` + KV pool | 提升 > **10 分** | — |
| H3.3 | AGI-3 | 上下文长度（server `--max-model-len` + harness `context_window`）提分 | 65536 → 131072 | 提升 > **10 分** | ⏳ C1 运行中（终值行配对尚无结论，见下防早断条目） |
| H3.7 | AGI-3 | FP8 KV cache 使 131k 上下文可用（M2 冠军形态：136k + FP8 KV） | `--kv-cache-dtype fp8` + ctx 65536→131072 | 配对对比 **B1 + 10 以上** 且 actions/game 不降 | ⏳ C2 排队中 |
| H3.4 | AGI-3 | 关卡交接指引（复用上一关机制）提分 | prompt 补丁 | 提升 > **10 分** | — |
| H3.5 | AGI-3 | 策略审计（一局用掉 25% 时间后插入复盘）提分 | prompt 补丁 | 提升 > **10 分** | — |
| H2.1 | AGI-2 | 程序合成 + 符号执行 > 纯神经 | 整条路线 | 提升 > 2σ | — |
| H2.2 | AGI-2 | LLM 出程序比直接出网格更省算力 | 输出空间 | 提升 > 2σ | — |
| H2.3 | AGI-2 | 2 次尝试应分配给**不同族**解法 | 尝试分配策略 | 提升 > 2σ | ⚠ v4 实测 **pass@2 == pass@1**（817 dev 输出无一由第二尝试翻正）；原因不是分配策略，是候选总数太少：dev 30 题 fired 中 28 题**第一猜即对（93%）** → 瓶颈 = 覆盖率（730/760 题零候选），分配策略冻结为"第 2 猜取不同族" |

### ⛔ 已被实测否证（不再做，理由永久保留）

| ID | 原假设 | 否证 | 读数 |
|---|---|---|---|
| ~~H2..color-wrap~~ | 把形状保持家族用 fit_color_map 包组合成新族 | 全 split 与 v6 逐位相同（0 增益）：现有命中族已自带色适配；fit_color_map 在异形/冲突对上恒返 [] | 本地 v7（见读数表） |
| ~~H3.2~~ | 提高并发能提分 | **14 streams 掉 17.4 分**。136k 上下文 + FP8 KV cache 下 10 streams 已近上限；加流后吞吐 600-620 → 280 tok/s | 讨论区 750885 |
| ~~H3.6~~ | 关卡卡住就提前砍掉，腾槽位给还在推进的局 | **110k token 阈值掉 9.1 分**（配对 10 胜 11 负 4 平）。被砍的 r11l level 1/6、ar25 level 6/8 在基线里都被完整通关 | 讨论区 750885 |

---

## 读数表

| 实验 | 日期 | 赛道 | 变体 | 规模 | 分数 | σ | 标签 |
|---|---|---|---|---|---|---|---|
| **B1** | 2026-10-22 | AGI-3 | 基线（analyzer ctx 65536 / 每局 30 min / 并发 10 / 1 pass） | 25 公开局 | **前 10 终值局 mean 0.754**；全 25 局中途行 mean 0.4608（4 局非零，843 actions） | — | 第一个真读数，链路全通 |
| **C1** | 2026-10-22 | AGI-3 | ctx **131072**（server 同步）+ 每局 **45 min** | 25 公开局 | ⏳ 运行中；前 10 终值局 mean **0.382** | — | ⚠ 注册时即含双变量（ctx+时长）；机制读数见下 |
| **ARC2-v6** | 2026-10-23 | AGI-2 | 对象层 + 可学习规则 + extend/connect/mirror（非比赛分数，本地基线） | train 1076 / dev 817 / **proxy 259** / val 172 | **train 3.81%**（41/1076）、**proxy 5.02%**（13/259）、val 0%（120 题） | — | 参考基线公开贴 **0.84%**（9/1076）；proxy 形状与隐藏测试完全同构（240/259） |
| ~~ARC2-v7~~ | 2026-10-23 | AGI-2 | 家族 × fit_color_map 组合包装（对 gravity/extend/connect/fill_holes/keep_one/mask） | 同上 | **0 增益**（全 split 数字与 v6 逐位相同） | — | **已否证**：`fit_color_map` 只在同形+全色无冲突时生成映射；现有命中族自身已带色适配（symmetry/crop/mask/recolor_by_rank），组合空转。下一个 AGI-2 杠杆 = 全新原语族或 LLM 程序合成（H2.2），不是色彩包装 |

**任何一行在填入之前，都不代表成绩。**

---

## 方法论修正（2026-10-23 深夜，代价已付）

**1. 日志判读纪律（ADR-0016）。** 日志流每局有 *进度行*（`game: score=.. actions=..`，
随局推进增长）与 *终值行*（`[finished] game state=.. score=.. actions=..`，一局只写一次）。
两者数量级可以差 3 倍以上：同一局 `cn04`，进度行 actions=34 → 终值行 actions=104。
**唯一被误导的读数**：B1 的"全 25 局 mean 0.4608"与 C1 的"mean 0.0000 / 15 局零动作"
都算的是进度行。判分只认 `[finished]` 行（`tools/parse_finished.py`）；
跨 arm 对比必须同类型行、且限于双方都有终值的局。已完成的运行其日志流**不可再取**
（token 无 `kernels.get`，输出下载主机被网络挂死）→ **运行中就必须捞快照**。

**2. 提交机制（ADR-0017，实测）。** code 竞赛提交：
`kaggle competitions submit -c arc-prize-2026-arc-agi-3 -k <owner/slug> -v N -f submission.parquet`。
该 **version 必须已完成一次运行并产出 `submission.parquet`**，否则
`CreateCodeSubmission` 400（v1 还在跑时实测）。所以 SUB-1 的普通运行就是提交的前站。

**3. 防早断条目（C1 vs B1，截至 snapshot 时点仍开放）。**
- B1 已有 **10 局终值**：mean 0.754（r11l 4.76、lp85 2.78，余 8 局 0）。
- C1 已有 **10 局终值**：mean 0.382（lp85 2.78、sp80 0.70、bp35 0.34）。
- 两组不是同 10 局（r11l 在 C1 未完成）→ **前 10 终值均值不可直接比**。
- 同局配对（双方都已完成：lp85/bp35/cn04/m0r0/sp80/wa30∓）：C1 在 sp80 +0.70、
  bp35 +0.34，其余平，**暂无胜负**，等 r11l 及剩余 15 局。
- ⚠ 进度行算出的 "C1 局均动作 33.1 vs B1 55.8"（−40%）同样只是部分样本，
  同局终值动作比才是机制证据；写进决策文档前必须重算。

---

## 已撤回 / 已否决（永久保留）

| 日期 | 机制 | 否决理由 |
|---|---|---|
| ~~2026-10-23~~（**已撤回否决**） | ~~131k 上下文在 1 GPU 上净损失~~ | 提交后自查发现：把进度行的配对比较当成了终值证据——进度行的 actions 差 40% 是部分样本；终值行配对当时 C1 反而 +1.04 分（sp80/bp35）。**在读数未齐前不许写"已否决"**。此行保留作为教训本身。 |

## 2026-10-23(晨)—— 三臂全量终值 + 噪声底标定(全部来自 [finished] 终值行)

### 事实表(25 局官方回合,终值口径)
| 臂 | 配置 | 终值局 | 总分 | mean | 非零局(最高) | 动作 | tokens |
|---|---|---|---|---|---|---|---|
| B1 | 65k ctx / 30 min cap / 10 并发 | 25/25 | 16.52 | 0.6608 | 6(r11l 4.76) | 1510 | 539k |
| SUB-1 正常跑(= B1 同配置) | 同上 | 25/25 | 26.73 | 1.0692 | 5(sb26 **15.03 = 3 关**) | 1401 | 528k |
| C1 | 131k / 45 min | 25/25 | 21.27 | 0.8508 | 8(re86 7.43 = 2 关) | 2364 | 658k |

- B1 的 25 局终值通过**完结会话日志回放**补全(见 ADR-0015 修订):r11l 4.76、lp85 2.78、ar25 2.78、sb26 2.78、su15 2.22、ls20 1.20。
- SUB-1 正常跑的终值同法补全:sb26 15.03、r11l 4.76、sp80 4.11、su15 2.22、bp35 0.61。
- 早期 ls20 1.20 / ar25 2.78 的"进度行口径"疑虑解除:与终值一致。

### 噪声底(B1 vs SUB-1:同配置 × 2 独立跑)
- mean 差 **+0.408**,总分差 **+10.21 分**,赢家集合几乎不重叠(re86:SUB-1 0 / C1 7.43;sb26:SUB-1 15.03 / B1 2.78 / C1 2.78;su15 三臂均为 2.22;r11l B1=SUB-1=4.76)。
- ⇒ 单次 25 局离线臂的可分辨下限 ≈ **10 分(总分)/ ±0.4(mean)**。预注册的 10 分采纳阈值恰好同级:仍适用,但只对大效应有效;**小于 10 分的杠杆离线测不出来**。

### H3.3(ctx 131072)终判:REJECT——效应**不可分辨**
- C1 总分 21.27 落在同配置区间 [16.52, 26.73] 内(其 mean 0.8508 也夹在 0.6608 与 1.0692 之间)。
- 按配对口径,B1 一侧此前看到的"净 +7.7"是子集运气;**两种方向的说法都不成立**。
- 45-min cap 混杂同样无法离线解决;C1 多用 65% 动作拿同量级分 → 每-局-更多-时间无明显收益 → **保持 30-min cap / 65k ctx**( 经两次有效验证、更便宜)。
- 已在跑的 E1(131k + 30 min,caps 匹配)仅供收口:预期仍落噪声区间(届时关闭整个 ctx 枝)。

### H3.7(FP8 KV)终判:作废(根本没测到)
- C2 于 **~7 s** 死亡:cell-2 `RuntimeError: Competition wheelhouse not found` → fp8/vLLM 代码从未执行。
- 根因:该次会话竞赛数据源未挂载(其 kernel-metadata 明确列了 competition_sources;同日 D1/E1 同型构建正常)。记为 Kaggle 侧一次性异常 + 低优先级待查,不重启 C2。
- 因 H3.3 结论,fp8-KV 解锁 131k 的形状已无意义;H3.7 从台账移除,不再排期。

### 提交链状态(核心目标)
- **57540653 提交成功(GET 不到之前)于本地 07:17(UTC 23:17),PENDING = 重跑在 GPU 队列**;V3 时"07:31 ended (COMPLETE)"实为正常跑的状态与日志回放被误认——重跑尚未开始。
- **当前排队中的重跑仍带旧代码(心跳门控 bug 版)**:预期 D1(≈10:00)/E1(≈11:30)让位后启动;若 15 分钟规则按会话起点计时,它将在启动后 ~15 min 被砍(0 分/无输出)。这是已知、自作自受的成本,不是新事故;它的价值只是确认"队列→启动→终结"的链路。
- **第一个带心跳修复的提交 = sub-2**(bundle 已预构建:`runs\kaggle\20261023_074650\kaggle`)。v5 守望器在重跑落定 + 配额投影(used+9500s < 总额-900)满足时自动推 sub-2 正常跑;产出 submission.parquet 后,明日 UTC 0 点(本地 08:00)后提交。

### 方法论承诺
- 台账修正:B1 的"0.4608(0-早口径)"行只作历史注记;**B1 现值为 0.6608(25 终值)**;同配置最优单跑 = SUB-1 1.0692(离线 champion 读数)。
- 结论 ADR-0015 修订:运行\u4e2d流可能 0 字节数小时;**完成后的完整回放是可靠通道**,完成后必须补拍并以其为准(v5 已实现)。


### 同配置噪声地板收口(10-23 上午补充:D1/E1 终值)
| 臂 | 配置 | 终值 | 总分 | mean | 非零 | actions | tokens |
|---|---|---|---|---|---|---|---|
| D1 | 65k ctx / 30 min cap(B1 同款) | 25/25 | 12.18 | 0.4872 | 6 | 1633 | 521k |
| E1 | 131k ctx / 30 min cap(caps 匹配对) | 25/25 | 17.46 | 0.6984 | 8 | 1601 | 528k |

- **同配置(65k/30min)三跑全距:B1 16.52 / SUB-1 26.73 / D1 12.18 → 全距 14.55 分**,mean 0.4872~1.0692。
- D1 vs E1(唯一受控对比,仅 ctx 不同):Δ 5.28 分,**完全落在同配置噪声全距内**。
- 终判:离线 25 局臂不配作调参工具(只能查"崩没崩");此后调参证据只接受赛道 110 局 rerun。H3.3 正式关档:131k 效应不可分辨,维持 65k 默认。离线 A/B 程序关停(D1/E1 为最后两臂)。

## 2026-10-23(晚)挂载谜案破案 + 今晚提交定式

### 破案链(/kaggle/input 竞赛数据)
| 会话 | 结果 | 备注 |
|---|---|---|
| C2(00:54) | 7 s 崩,无竞赛数据 | 昨晨 mystery |
| sub-2 v1(17:24)/v2(17:45) | 7 s 崩(同款) | 同一 kernel 的两次推送 |
| CPU 探针(17:3x) | 挂载完好 | 最小 notebook,1 数据集 |
| GPU 探针(17:4x) | 挂载完好 | 与 sub-2 元数据逐字段相同 |
| sub-2 v3(17:5x,加守卫) | 等 300 s 仍无竞赛目录 | 排除"纯慢挂载" |
| arc2026-sub2-test(17:5x) | 0 等待,第一行即 "Looking in links" | **全新 slug + 同款 bundle 内容** |

- 结论:挂载失败与元数据/内容无关。①会话启动的输入树是**异步成型**,cell-2 的首测存在竞态(已加 ≤300 s 等待守卫);②**arc2026-sub-2 这个 kernel 对象在昨天 17:24 首推时被服务端记坏了挂载清单,后续版本继承**,规避法 = 换全新 slug(旧的不删)。
- 修复落点:taaf_kaggle_run.ipynb cell-2 守卫已补 4 处(bundle kernel 副本 + data\bundles\taaf-kaggle-source + data\bundles\taaf-kaggle-source-bundle-copy + src\arc3 工作根);上游 asset(ref/duck-harness、data\assets)只读不动。

### 今晚定式(约占 2.5h GPU + 提交 1 格)
1. sub2-test(= sub-2 正统载荷:fixed heartbeat ADR-0018 + mount guard + B1 配置 65k/30min/10 并发/1 pass)正在 GPU 上跑,预计 ~21:05 完;
2. 完成后**手工提交**:`kaggle competitions submit -c arc-prize-2026-arc-agi-3 -k flagg111/arc2026-sub2-test -v 1 -f submission.parquet -m "sub2-test: fixed heartbeat (ADR-0018), mount guard, B1 config"`;
3. 离线会话无条件写占位 parquet(cell 9 L52-60),提交 API 只认文件合法;真实打分 = 评测车道 rerun(True-mode,110 局,通宵);
4. 利好:今天 UTC 日(至明天 08:00 本地)的格子今晚用掉;若心跳修复生效,明晨应见 r>0.00 首分。
- `tools\patch_mount_wait.py`:通用挂载守卫注入器(占位符/字面量两种头型通吃)。

### 10-23 20:41 本地:提交 57561131 已成交(PENDING)
- sub2-test v1(70658/108000 配额内完成 25 局:mean 0.906 / 总分 22.65 / 非零 10 —— 同配置第 5 个复现,仍处噪声带 12.18~26.73 内,代码链健康)。
- 提交输出 "0 submissions remaining today" = **成功后的余数播报**,不是拒绝;真实判据 = submissions 表出现新行(与 ADR-0020 "表为唯一权威" 一致)。
- 每日投稿窗 = **1/UTC 日(00:00 UTC 重置 = 本地 08:00)**,非 24h 滚动。10-23 UTC 日额度已被 57561131 用掉;下窗 = 10-24 00:00 UTC = 明早 08:00 本地。
- 离线日志 0 条 [hb] 行:ADR-0018 的心跳 fork 在离线模式不打印 → **离线不可证心跳存活;最终验证只能来自本次 rerun**。
- 明晨动作:查 submissions 表看 57561131 的 PENDING→COMPLETE/ERROR + publicScore;按其结果决定后续迭代,08:00 起有新投稿窗(是否使用等 rerun 结果)。

- 20:5x 本地:API token 轮换(KGAT_<REDACTED>…)已生效并验证;旧 KGAT_<REDACTED>… 作废。更新落点:tools\push_arm.ps1、tools\watch_overnight.ps1、~\.kaggle\kaggle.json(env 模式不受影响)。

## 2026-10-24 —— 心跳 0.00 根因定位与修复(本地验证通过,待提交复测)

### 结论
- 57540653 与 57561131 的 0.00 不是模型/agent 分数问题,而是**提交重跑在模型加载期就失去了唯一的 competition scorecard**。
- 旧心跳在加载期另开 scorecard;competition mode 只允许一张,agent 启动时 `create_scorecard()` 得到 HTTP 409,随后 0 局计分。
- 即使关闭心跳的卡,本地 server 也不会释放该槽位;即使共用 card,competition mode 也拒绝为同一 game 再 `make`。因此修复必须同时做到:**共用 card + 续用 heartbeat 已启动的 guid**。

### 证据
- 本地复现脚本 `repro_scorecard_conflict.py`(本轮会话 work 目录):heartbeat 开卡后 agent 409;关卡后仍 409。
- 官方日志检索:`diagnostics/2026-10-24/raw/sub2test_kernels_logs.txt` 显示 `competition_rerun = False`、`[heartbeat] gateway never became ready; heartbeat disabled`;重跑日志本身不可取。该行来自正常跑,不能当作重跑内心跳已启动的证据。
- 分数语义:`EnvironmentScoreList.score = max(run.score for run in runs)`,不会求和或平均。若 gateway 的 RESET 触发 full reset,心跳的 reset-only run 不会压过 agent 的 run;即使采用 level-only reset,额外 RESET 只计入第一关 actions,最坏为第一关轻微扣分,不会把非零成绩归零。

### 修复
- `src/arc3/kaggle/heartbeat.py`:开唯一卡 → 原子发布 `card_id`/`game_id`/`guid` → 每 10 分钟 RESET 同一 guid → 每 5 秒轮询 agent 停止信号 → 写 stopped ack 后退出。
- `src/arc3/tufa-arc-agi-framework/src/taaf/game_api.py`:agent 采用 heartbeat 的卡;等到 stopped ack 后重读交接(消除 guid 晚写竞态);对 heartbeat 的 game 使用续用 guid 的 remote wrapper,避免重复 `make`。
- 握手文件默认在 `/kaggle/working`;`TAAF_COMPETITION_CARD_FILE` 可覆盖。agent 自己先开卡时不等待心跳。

### 本地验证
- 本轮 work 目录的 `verify_heartbeat_handoff.py`:PASS(同 card、同 guid、心跳停止、第二局新 guid、ACTION 正常)。
- 本轮 work 目录的 `verify_heartbeat_races.py`:PASS(guid 延迟发布 2.78 s、agent 先开卡、心跳 409 后等待交接)。
- 纯本地 dry-run 打包到 `runs/kaggle/20261024_101547/kaggle`;`heartbeat.py` 与 `game_api.py` 的 bundle/工作区 SHA256 一致,两文件在 bundle 内均可编译。未上传、未推送、未提交。
- 两个脚本的 `text_unidecode` metadata 警告与隐藏 baseline 警告均为本地环境已知噪音,不影响结论。

### 下一步
- 重新构建并推送包含这两个文件的新 Kaggle bundle;先跑正常版本确认链路,再在 UTC 投稿窗内提交。
- 只以 `kaggle competitions submissions` 的 `publicScore` 作为成败判据;kernel 状态、正常跑日志、本地 PASS 都不能证明提交通道已得分。

## 2026-10-24(上午)—— 打包链路两处阻塞:notebook 语法错误 + 数据集对象异常

### 1. mount-guard 补丁引入 IndentationError(已修)
- 现象:sub3 kernel 在 GPU 上 40 s–11 min 内 ERROR,日志 `[]`、无任何输出文件;同配置的小探针可正常完成。
- 定位:CPU 探针(无 GPU/无数据集)跑同一 notebook,得到 `IndentationError: expected an indented block after 'if' statement on line 2`(cell 2)。
- 根因:`tools/patch_mount_wait.py` 用 `m.group(0) + GUARD` 保留原有 `if wheelhouse.exists():` 行,GUARD 末尾又追加一行同名 `if`,导致首个 `if` 无缩进体;同时守卫被包进 `if wheelhouse.exists():`,目录尚未挂载时会整段跳过(即使语法正确也失效)。
- 修复:源 notebook 删除多余 `if wheelhouse.exists():`;patch 脚本改为只替换 `wheelhouse = Path(...)` 行(`m.group(1) + GUARD`)。
- 验证:nbformat 校验通过;除 cell 9 顶层 `await` 外全部 code cell 可 compile;CPU 探针现在能打印 cell 1,并停在预期的 `RuntimeError: Competition wheelhouse not found`。

### 2. Kaggle 会话启动抖动(非代码问题)
- 现象:同一配置(competition + 4 datasets + GPU)多次推送,约半数在 40 s 内 ERROR,日志 `[]`、输出文件为空;成功时 20–30 s 完成。
- 对照:GPU hello(无 dataset)、competition-only、datasets-only、competition+单 dataset 均能完成;同一探针 `arc2026-p6` 一次 COMPLETE、一次 ERROR。
- 结论:启动期抢占/抖动,与元数据/内容无关。已知硬限制是账号级 2 个并发 batch GPU 会话(`Kernel push error: Maximum batch GPU session count of 2 reached`;当时 `s1-eval` 与一个探针各占一个)。
- 规避:推送后会话存活 >4 min 视为启动成功,失败则重推;`arc2026-sub4` v3 已过窗口。

### 3. 数据集对象异常(`flagg111/arc2026-taaf-source`)
- 现象:`competition + arc2026-taaf-source` 连续 4 次失败;`competition + arc2026-taaf-source-c2` 曾持续 RUNNING;同内容的新数据集可运行。
- 处置:新建 `flagg111/arc2026-taaf-src-v2`(内容 = 清理掉 `__pycache__` 的 bundle),kernel 改用该 ref;旧数据集保留不删。
- 注意:该现象与会话抖动叠加,单次失败不能单独归因;以真实 kernel 能跑通为准。

### 4. 状态与下一步
- 新 bundle:`runs/kaggle/20261024_111735/kaggle`,`dataset_sources` 首项为 `flagg111/arc2026-taaf-src-v2`;`heartbeat.py`/`game_api.py` 的 SHA256 仍为 `6A08F817…`/`EB955EE4…`。
- `arc2026-sub4` v3 于 11:25 本地推送,11:30 仍 RUNNING;预计 ~2 h 模型加载 + 30 min 对局。
- 提交窗口:2026-10-24 UTC 日可用(最近一次提交 2026-10-23 12:41 UTC)。
- 下一步:sub4 正常跑完成后 `kaggle competitions submit -k flagg111/arc2026-sub4`;只读 submissions 表判定 `publicScore`。

### 5. 2026-10-24(下午)sub4 v3 正常跑结果 + ADR-0025
- v3 正常跑正常结束(13:06 本地 COMPLETE):`games=25, passes=1, runs=25, mean score 0.59`,7 局非零(`r11l 4.76 / lp85 2.78 / sb26 2.78 / su15 2.22 / tu93 1.66 / bp35 0.44 / vc33 0.19`),总动作 1781,总 token 554113。落在预期噪声带内,**代码链健康**。
- 日志仍是"发布后才可取":实时 `kernels logs`/SSE 流在 RUNNING 期间返回空;结束后 SSE 端点给出 1224 条记录,需 `work/analyze_sub4.py` 解析。
- v3 日志关键行:`run_as_submission=False`、`competition_rerun=False`、t=10 s fork 心跳、t=570 s vLLM ready、t=935 s 心跳自禁(900 s 无网关)、t=1224 s 开跑。⇒ 正常跑首个 agent 动作在 20 min,**若无心跳必死在 15 min 规则**。
- 另有两处新识别的失败面(见 ADR-0025):① 心跳探针无鉴权,401/403 会被当成"未就绪";② notebook 仅靠 `KAGGLE_IS_COMPETITION_RERUN` 判定重跑,若该变量在 notebook 进程也不可见,重跑会打离线局、完全不碰 scorecard。
- 修复(ADR-0025):网关可达性参与重跑判定(含 cell 9 零等待复查)、心跳探针带 key 且接受 4xx、开卡 5 分钟重试、续 guid 首帧失败重试 3 次、单局启动失败只跳过该局。
- 产物:`arc2026-taaf-src-v2` version 2(下载核验 SHA256 一致)、`arc2026-sub4` version 4(13:31 本地推送,7 min 后仍 RUNNING,已过启动抖动窗)。
- 提交命令(必须带输出文件名与版本号,否则 CLI 直接 ValueError):
  `kaggle competitions submit -c arc-prize-2026-arc-agi-3 -k flagg111/arc2026-sub4 -v 4 -f submission.parquet -m "sub4 v4: ADR-0024 handoff + ADR-0025 gateway-probe rerun detection"`
- 注意:v4 正常跑结束时才写出 `submission.parquet`(cell 9 的离线占位),提交前需等它 COMPLETE。

### 6. 2026-10-24(傍晚)v3 已提交 + v4 疑似卡在 setup
- 17:11 本地提交 **57589213**(kernel v3,`-f submission.parquet`),返回 `0 submissions remaining today`(ADR-0023:成功后的余数播报),submissions 表同一分钟出现 PENDING 行。REST 记录:`status=pending, totalBytes=0, publicScore=""`。
- v4(`arc2026-sub4` version 4)13:31 推送,至 18:40 仍 RUNNING(5 h+),远超 v3 的 101 min。
  - 上界推算:`max_runtime_s_per_game = 30 min`、并发 10、25 局 = 3 波 ≈ 90 min;`request_timeout_seconds()` 取 `min(120, 单局剩余)`,所以单局不可能超过 30 min。5 h 未结束 ⇒ **benchmark 很可能根本没开始**,卡在 setup(vLLM)。
  - duck 配方对 server-ready **没有超时**(`push_bundle.py` 注释),所以 vLLM 起不来会一直等到 12 h 硬杀。
  - GPU 配额增速 = 1× wall clock(16:55 `33185` → 18:03 `37275`),即只有一个会话占用;提交重跑此刻尚未占用配额(或走独立配额)。
- 明日动作:① 读 v4 的最终状态与 SSE 日志(`snap.ps1`)定位卡点;② 给 duck setup 加**有界** server-ready 等待(例如 25 min 后显式失败),避免再烧 12 h;③ 若 57589213 仍是 0.00,按 ADR-0025 的两条假设(重跑判定 / 心跳探针)与"心跳自身打几分"的插桩方案迭代。

### 7. 2026-10-24(夜)v4 被平台杀、提交转系统错误、ADR-0026 硬墙钟 + v5 推送
- **v4 结局**:13:33 推送 → 19:28:45 `ERROR`,存活 5 h 55 m。SSE 日志 0 字节、输出仍回放 v3 产物 ⇒ **没有栈可查**。查 `deploy_target.pkl` 后确认:正常跑走 `KaggleTarget.max_runtime_s = 43200`,notebook 的软 deadline 落在 11 h 50 m,所以 v4 期间**没有任何机制**会在 ~100 min 收尾;每局 30 min 只在两次 analyzer 调用之间轮询,某次调用真卡住就只能等平台杀。另据被杀时长,`NvidiaRtxPro6000` 会话上限约 6 h。
- **提交 57589213**:kernel v3、17:11 本地成交 → 19:29 转 `status=error`,`errorDescription = "A system error. Please try resubmitting..."`,`totalBytes=0`。这是 **Kaggle 侧系统错误**,既不是 0 分也与我们代码无关,因此 ADR-0024/0025 仍未被真实数据检验;今日额度已被它用掉。
- **修复(ADR-0026,五处)**:① 单局改为 daemon 线程 + `asyncio.wait` 到 `单局上限 + 300 s`,超时标 crashed 后继续;② `teardown()` / `session.close()` 加 900 s 上限;③ notebook cell 1 武装 4 h 守护线程,到点打 `faulthandler.dump_traceback(all_threads=True)`、写占位 parquet、`os._exit(0)`;④ setup 子进程加 6300 s 超时;⑤ 网关枚举加 30 min `SIGALRM` 期限。
- **关键教训**:`asyncio.wait_for` 无法中断已在运行的 executor future(第一版实现实测照样挂 600 s),必须 `asyncio.wait` 到期放弃;但默认 executor 会被 `asyncio.run` join、`ThreadPoolExecutor` 线程非 daemon 会阻止退出,所以被放弃的调用只能跑在 daemon 线程上。
- **验证**:`work/verify_hard_stop.py` 4 项 PASS(挂死局 3.00 s 放弃且其余局照跑;阻塞 teardown 1.00 s 放弃;整条 `Benchmark.run` 3.00 s 返回)、`work/_watchdog_child.py`(用 cell 1 真实文本)到点退出 + 全线程栈 PASS、`work/verify_deadline.py` PASS;回归 `verify_benchmark_competition.py` / `verify_full_sequence.py` / `verify_nb_probe.py` 全 PASS;bundle 内 999 个源文件与工作区 SHA256 全等。
- **产物**:dataset `flagg111/arc2026-taaf-src-v2` version 3(1011 文件,关键 6 文件字节数核对一致)、kernel `flagg111/arc2026-sub4` version 5(19:36 本地推送,`successfully pushed`)。
- **时间预算**:健康 v5 ≈ 20 min 加载 + 90 min 对局 → ~21:40 完成;最迟 23:36 由硬停收尾并留下全线程栈。明早 08:00 本地(00:00 UTC)开窗提交 v5,判据仍是 `publicScore > 0.00`。
- **提交助手修复**:`tools/submit_v5_when_open.py` 原本没有 `--dry-run` 参数(docstring 里写了但 argparse 未注册),且 `output_has()` 靠 `kaggle kernels files` 的文本输出判定,而 CLI 只回第一页 200 条,单次产物实测 **4336 个文件 / 22 页**,`submission.parquet` 完全可能不在首页。现改为 `KaggleApi.kernels_list_files` 分页(失败回落 CLI),并补上 `--dry-run`。实测第 1 页与第 15 页的文件都能命中,页数在 22 页终止;`--dry-run` 在 v5 RUNNING 时正确返回 `REFUSING: ... not COMPLETE`(exit 2)。
- **v6 候选(不影响 v5)**:cell 1 硬停守护无条件写占位 `submission.parquet`,若真实产物已落盘而进程仍卡在收尾,会把好文件覆盖成 1 行占位。建议 v6 改为"仅当目标文件不存在或 0 字节时才写占位"。v5 不改,因为任何源码改动都会让已推送版本失效。
- **实时日志其实可读(新事实)**:`POST https://api.kaggle.com/v1/kernels.KernelsApiService/GetKernelSessionLogsStream` 在会话 RUNNING 期间会回放**到当前为止**的日志(v5 在 t≈2000 s 时已能取到 617 帧 / 159 KB,帧里带 `time` 字段)。之前"日志只有正常结束才可取"只在 v4 成立——那是会话被平台杀、流本身 0 字节。⇒ 明早提交后 **20 min 内**就能确认 `rerun_flag` 到底是 True 还是 False,不必盲等两小时。
- **v5 进行中快照(健康)**:日志里 `benchmark.solver: ... max_runtime_s_per_game=1800.0, concurrency=10 ... game_hard_stop_grace_s=300.0`,ADR-0026 参数确已在线上生效;`deploy.kaggle: rerun_flag=False gateway_reachable=False`、`competition_rerun=False` —— push 运行本来就该走离线路径,符合预期。benchmark 于 12:06:25 UTC(t≈1765 s)开跑,t≈2050 s 的快照为 `ended: in progress`、mean 0.22,已得分 3 局(bp35 0.64 / cn04 2.93 / lf52 1.82),其余多为 `actions=0` 尚未开打,属第一波。
- **analyzer 超时**:10 并发共用单个 vLLM 时大量出现 `analyzer request failed at action N: Read timed out (read timeout=120.0)`。它不阻断收尾(ADR-0026 兜底),但明显压低每局动作数,是 v6 的首要调优点(降并发或调高 timeout/重试)。
- **提交助手新增日志闸门**:`--submit` 前会先拉 SSE 日志,若出现 `[hard-stop]`、`rerun_flag=False`/`competition_rerun=False`/`run_as_submission=False`,或没有 `games=`/`mean score` 行,则拒绝提交(exit 5);`--skip-log-check` 可绕过。离线运行 `--dry-run` 时只打印判定,不拦截。
- **v5 结局(21:39:44 COMPLETE,干净收官)**:会话 7194 s(2 h 00 m),benchmark 12:06:25→13:36:45 UTC(1 h 30 m 19 s),25 局 `mean score 0.98`、median 0.00、total actions 1346、tokens 526039。9 局非零:`ar25 6.78`(2 层)、`ft09 4.76`、`cn04 2.93`、`sb26 2.78`、`su15 2.22`、`lf52 1.82`、`ls20 1.80`、`re86 0.85`、`bp35 0.64`。对照 v3 的 0.59,同一条离线链路明显更好。日志确认 **无 `[hard-stop]`、无 `exceeded`、无 Traceback**,teardown 与 `Stopping vLLM server` 正常,末尾 nbconvert 正常落盘 ⇒ ADR-0026 没有误伤正常路径。
- **v5 的代价**:`analyzer request failed ... Read timed out` 共 212 次;后段 read timeout 从 120.0 降到 ~64.4 s,是因为 `request_timeout_seconds()` 取"单局剩余预算"的较小值。它换来了更少的每局动作(1346 vs v3 的 1781),但分数反而更高。
- **闸门语义修正**:push 运行的日志必然 `rerun_flag=False`,原设计会在提交前自锁。现拆成两段——提交前只拦"硬停 / 没跑完 / 空日志";`rerun_flag`/`competition_rerun` 检查改到**提交后 15 min 的 rerun 探测**(`--watch` 循环里打印 flags 与 problems)。`work/test_log_check.py` 覆盖 5 类样本,PASS。
- **产物新鲜度**:`kernels files` 已从 v3 的 `3:25 am UTC` 刷成 v5 的 `11:36 am UTC`(= 19:36 本地推送时刻),4336 个文件,`submission.parquet` 在位。该 parquet 只由"非真提交"分支写入(cell 9 line 67-77 的 1 行 dummy);真 rerun 不写它,分数来自 scorecard,与文件内容无关。
- **已挂后台等待器**:PID 59808,`tools/submit_v5_when_open.py --submit --wait-window --watch`,日志 `runs/submit_v5_window.out.log`。它现在睡到 00:01 UTC(08:01 本地),醒来后**重新跑一遍 preflight**(状态/产物/日志),通过才提交,并按 5 min 轮询 `publicScore`,提交后 15 min 打印 rerun flags。
- **提交 57611357 出分(第一个非零)**:后台等待器 08:01 前被系统回收(日志停在 waiting,进程消失),故 08:23 手动补交。该条目 `pending` 4 h 41 m 后转 `COMPLETE`,`publicScore = 0.18`、`totalBytes = 3490`、无 `errorDescription`。**ADR-0024/0025 成立**:离线 dummy 只有 1 行(`game_id=1, score=1`),不可能跑出 0.18;分数只能来自竞赛 rerun 的真实 scorecard。
- **两个反直觉证据**:① 排队+运行全程 GPU 配额**一直是 7.85 h 没动**,说明竞赛 rerun 走独立配额/另一套机器,不能用 GPU 小时数判断会话是否在跑;② 产物 `totalBytes=3490` 与我们版本里的 2648 B dummy 不同 ⇒ 提交用的是 rerun 现场生成的 parquet,不是 push 运行的占位。③ rerun 的日志仍未暴露:SSE 端点始终回放 v5 push 日志(160029 B、`RUN_AS_SUBMISSION=False`),内部细节仍不可见。
- **0.18 vs 离线 0.98 的解释**:离线 bench 只跑 25 局(含已调过的公开集),官方 rerun 覆盖更大游戏集(此前记录为 110 局),大量未见游戏拿 0 分,均值被摊薄;这不代表 agent 退化。v6 的方向应是"更多局上的稳定性"(并发/analyzer 120 s 超时 212 次是硬伤),而不是继续优化那 25 局。
- **流程教训**:长驻后台进程(Start-Process)跨会话不可靠,跨小时的任务要用 exec session(如本次 `poll_submission.ps1`)或心跳自动化;下次开窗前 10 min 再起等待器,别提前 10 h 挂。

### 8. 2026-10-25(下午)v6 预注册:把"覆盖"当成第一个单变量
- **v5 的覆盖率反推**:`0.18 / 0.98 × 110 ≈ 20` 局真正跑出内容(110 局里)。20 局 × 30 min ÷ 并发 10 = **60 min**,即 rerun 大约只给了 ~60 min 对局墙钟。现状是"名册 110 局,只打了 18%"。
- **本地基线(已跑)**:`src/arc3/tools/local_smoke.py --mode arcade`(110 入口、随机 solver、40 动作)= **110/110 全部完成,113.7 s**;`benchmark.json` 里 110 条 `game_runs` 全有终值。⇒ 弧线本身没问题,瓶颈在墙钟分配。⚠ Windows 本机写 `diagnostics.html` 会撞 GBK 编码(需 `PYTHONUTF8=1`),Kaggle Linux 无此问题。
- **预注册(v6,v3 版)**:单变量族 = "每局预算" —— `max_runtime_minutes_per_game 30 → 10`、`analyzer_timeout 120 → 60 s`;并发保持 **10** 不变,源码不变(仅配置)。理由:120 s 的 analyzer 超时在 v5 出现 212 次,按 47% 的对局时间在空等;预算压到 10 min 后,不改 timeout 会让单次空等占掉 20% 预算。
- **预测(写死在跑之前)**:
  - 覆盖:`10 × 60 / 10 = 60` 局 ≈ 55%,即 v5 的 3 倍;
  - 分数:`publicScore 0.45 ~ 0.65`(v5 的 2.5–3.6 倍);
  - 证伪线:**< 0.30** ⇒ 覆盖模型错(单位时间产出下降吃掉收益),下一步转"深度/模型"而不是继续压预算;> 0.65 ⇒ 覆盖是主因,v6.1 直接把预算压到 6 min 换满覆盖。
- **产物**:bundle `runs/kaggle/20261025_133507/kaggle`;pickle 校验 `concurrency=10 / max_runtime_s_per_game=600 / analyzer_timeout=60`;`benchmark.py`/`support.py`/`solver.py` 与工作区 SHA256 全等;kernel notebook 与 v5 逐字节相同(ADR-0026 守护未动)。

### 9. 2026-10-25(下午)公开方案情报:方向被证伪,v7 改回"长 timeout + 长预算"
- **情报来源(公开 notebook,按票数排序)**:`dfranzen/arc-agi-3-milestone-2-solution`(1107 票,public 38.85)、`foysalemonshanto/lb-9-arc3-duck-v12-with-qwen-3-8-27b`(296 票,LB-9,同款 Qwen3.8-27B-FP8)、`jeroencottaar/tufa-labs-duck-harness-june-30-milestone-winner`(388 票,里程碑冠军 harness)、`nihilisticneuralnet/0-46-...-persistent-memory-bfs`(0.46,纯搜索)。
- **决定性参数对照**:
  - Franzen(LB 38.85):`max_runtime_s_per_game = 48*60`、`analyzer_timeout = 900 s`、`concurrency = 10`;公开评估跑 25 局 × **4 passes**。
  - LB-9(Qwen 27B,同模型):公开评估 `concurrency = 28`、`max_runtime_s_per_game = 7920 s`。
  - Tufa 冠军 harness:预算直接取 `target.max_runtime_s`(12 h),`n_passes = 1`。
- **结论(推翻 v6 假设)**:v5 的 212 次 `Read timed out (120 s)` 不是"模型太慢要砍",而是**timeout 定得太短**——27B 在 10 路并发下生成长响应经常 >120 s,超时把已经算了一半的 token 全丢掉再重试。v6 把 timeout 压到 60 s 会让它更糟。正确方向是**放宽到 900 s,并把每局预算从 30 min 提到 48 min**(Franzen 的实测配置)。
- **其他可借鉴点(未采用,留待 v7.1)**:Franzen 的 `_yield_on_timeout`(超时只让出回合、保留 history)、`priority gate`(限制活跃 stream)、动作批量提交、`max_states_per_level=512` 的状态搜索、level-transfer 提示补丁;LB-9 把 27B 换成 repacked Kaggle Model(层分片,加载更快)。
- **v7 决定(单变量:预算 + 超时)**:`analyzer_timeout 120 → 900`、`max_runtime_minutes_per_game 30 → 48`、并发保持 10。预测:v5 的 0.18 → 0.5 以上;若 timeout 真是主因,动作数与分数应同时显著上升(日志里 `Read timed out` 次数应从 212 掉到接近 0)。v6(10 min / 60 s)不作为提交候选,只留作对照。
- **v6 读数(对照,已落地)**:离线 25 局 `mean 0.258`(v5 是 0.98)、651 actions、**110 次 `Read timed out`**、读超时被预算钳到 13.5~24.8 s、对局仅 30m20s。⇒ H2/H3 双重证实:60 s 超时仍然一杀一大片(27B 在 10 并发下经常 >60 s 才回),10 min 预算把动作压到 26/局(v5 是 54/局)。v6 不提交,只做墓碑。
- **v7 状态(进行中)**:15:37 起 GPU 重新燃烧(15:37 `9.94h` → 15:54 `10.22h`),预计 3 波 × 48 min + 30 min setup ≈ **18:00 落定**;`kernels status` 对 `/7` 后缀会错报 COMPLETE,GPU 配额才是真信号。落定后抓 `benchmark.json` + `stdout.log` 核对 `analyzer_timeout=900` 是否生效、timeout 次数是否归零。
- **v7 实况(挂错版本,已修)**:v7 的会话实际只跑 50m42s,日志 `analyzer_timeout=60.0` ⇒ 它挂载的是 **v6 的旧数据集版本**。根因:我 13:41:30 push kernel 时,13:41:47 才 ready 的 v7 数据集版本还没生效,Kaggle 把 kernel 的 dataset ref 钉在了上一个 ready 版本上。教训(新增启发式 **H9:数据集版本必须先 ready、再推 kernel**,并在日志首行核对 `benchmark.solver` 的 config)。已下载并反序列化当前数据集,确认内容就是 `48 min / 900 s`;随后重推 **v8**(同一 notebook,数据集不动),16:16 `successfully pushed`,16:03 起 QUEUED。v8 预计 ~3 h,≈19:15 落定;开跑约 35 min 后核对日志 config 行,确认 `analyzer_timeout=900.0`。

### 10.5 "为什么还是 0.18"的启发式归因(2026-10-25,事后复盘)
- **0.18 属于 v5,不属于任何启发式改动**:v5 于 08:23 提交(30 min/局、120 s 超时、并发 10),而 H1-H9、v6/v7/v8 全部发生在之后。每天只有 1 格,今天这一格已经花在 v5 上,启发式改动的第一个成绩单最早明早 08:00 才能出。循环本身就是 1 天 1 步。
- **两段式归因**:分数 = 覆盖率 × 单局产出。
  - 覆盖率:v5 的 110 局只打了约 20 局(30 min × 20 ÷ 10 ≈ 60 min 对局墙钟;ADR-0026 的 4 h 硬停进一步封顶)。v8 的 48 min/局在同样墙钟下覆盖 43%~50%,但 900 s 超时把"空等"去掉,单局产出应升。
  - 单局产出:v5 离线每局 ≈ 1 分;LB-9 那套(同 27B)约 13 分/局,Franzen 约 39 分/局。**这是能力差,不是配置差**——他们的 agent 循环(批量动作、level-transfer、yield-on-timeout、搜索)我们还没有。
- **判别实验(预注册)**:若 v8 提交后 ≈ 0.5~1.0 ⇒ 覆盖率是主因,继续按 H3 加预算/并发;若仍 ≈ 0.2 ⇒ rerun 环境里单局产出塌了(网关/卡槽),转去调试 rerun 路径而不是再调配置。
- **自我批判(已记)**:① 第一次提交前没读公开方案,违反了"H1 先抄配置"——Franzen 的 48 min/900 s 早在 10-03 就公开;② v6 在情报之前就做反了方向(60 s);③ 从 ADR-0009 那天起就该算"110 局 × 每局时长 ÷ 并发"这条覆盖账,拖到出分才补。三点都已写进本节,后续按 §10 的规则表执行。

### 10.6 v8 读数(2026-10-25 晚):H2/H3 得到实测证实
- **v8 落定**:19:42 核对,会话 10362 s(2h53m),无 `[hard-stop]`,teardown 正常。日志首行 `benchmark.solver ... analyzer_timeout=900.0` ⇒ **config 这次真的生效了**(H9 已守)。
- **三档对照(同一 25 局离线集)**:v5(30 min/120 s)= mean 0.98 / 1346 actions / 212 次超时;v6(10 min/60 s)= 0.258 / 651 / 110;v8(48 min/900 s)= **mean 2.00 / 3302 actions / 48 次超时**。48 min 让 3 局解锁第 2/3 层(`ar25 11.91` 3 层、`ft09 14.29` 2 层、`re86 8.33` 2 层)。
- **剩余 48 次超时里最长 286 s**(900 s 也没盖住的最坏尾巴)⇒ **v7.1 第一刀仍是 `yield-on-timeout`**。
- **修正预注册(明早提交 v8)**:离线 2.00 × 覆盖率。rerun 墙钟 ≈ 4h ⇒ 覆盖率 ~43%,预测 `publicScore ≈ 0.6~0.9`;rerun 给到 9h+ ⇒ 覆盖 100%,≈ 2.0。证伪线维持 **< 0.30**。
- **提交命令(08:00 本地)**:`python tools/submit_v5_when_open.py --submit --watch --version 8 --message "sub4 v8: leader-aligned config (48 min/run, 900 s analyzer timeout)"`。
- **2026-10-26 08:15 已提交**:ref **57647013**,`-v 8`,消息 "sub4 v8: leader-aligned config (48 min/run, 900 s analyzer timeout)"。preflight 全 PASS(kernel COMPLETE / `submission.parquet` 在位 / 日志 mean 2.00 且无 hard-stop),CLI 返回 `0 submissions remaining today`。状态 `pending`,watch 循环 5 min 一轮,15 min 后做 rerun flags 探测。预注册:预测 `publicScore ≈ 0.6~0.9`(rerun ~4h)/ `≈ 2.0`(rerun ≥9h),证伪线 < 0.30。

### 10.7 v7.1 预注册(今晚只预注册,不改代码、不推版本)
- **依据**:v8 仍有 48 次 `Read timed out`、最长 286 s——900 s 也盖不住的最坏尾巴。Franzen 的公开补丁为此设计了两层:① 回合级 yield(`LOCAL_ANALYZER_YIELD_SECONDS/YIELD_TOKENS`,到预算就截断本轮生成、保留工具结果、追加"继续不要重来"的 resume 提示);② 在-place 重试连接类异常、但 ReadTimeout 专门走 yield 路径。
- **两档候选(H8 便宜优先)**:
  - **A(便宜)**:给 analyzer 请求加 `max_tokens` 上限(如 4096,~25 tok/s ≈ 160 s/请求),把"长生成→超时→全丢"变成"短生成→完成"。改动约 1 行配置级;本地无法用真模型验证(6 GB 卡),只能靠线上读数。
  - **B(中)**:移植 yield-on-timeout(回合级预算 + resume 提示 + priority gate)。约 100+ 行,且本机不能端到端测 27B,风险最高,放 A 之后。
- **判据(跑之前写死)**:无论 A/B,离线 25 局要求 `Read timed out` 从 48 → ≤ 10,且 `mean score ≥ 1.8`(允许 ±10% 噪声,采纳线是"不劣于 v8");两个条件都过才值得再烧一格提交。
- **纪律**:v8 分数出来前不 push;明天格子只属于 v8;A/B 只在 v8 出分后按本节顺序动工。

### 10.8 v8 出分 0.19(证伪)与 metric 真相(2026-10-26)
- **读数**:ref 57647013 于 08:15 提交,12:56 落定(又是 **4h41m**,和 v5 一模一样),`publicScore 0.19`、totalBytes 3530。预注册证伪线 < 0.30 被击穿 ⇒ **"覆盖率/超时"不是主因,停止调这两个旋钮**。rerun 的 15-min 探针读到的仍是 push 日志(rerun 内部依旧不可见)。
- **metric 真相(Tufa 冠军博客 + 官方仓库)**:分数 = **动作效率**,每关 `level_score = min(115, (human_baseline_actions / agent_actions)^2 * 100)`;总分与人类基线中位数对比成百分比。**暴力试探 = 接近 0%**。公共榜在 25 个公开局上、无计算限制;半私有/私有集才限制单 GPU。
- **因此 0.19 的根因是效率,不是配置**:v8 离线一局 12~429 个动作(v5 一局 3~152),quadratic 惩罚把绝大多数分杀掉。Tufa 的最终 agent 是"Python REPL + 图像感知 + 短上下文"的编码 agent,以接近人类的动作数求解;其仓库里 500 局(25×20 passes)transcript 全公开。
- **公开资产(已拉取)**:`Tufalabs/duck-harness`(README/notebook/example-run 17 MB benchmark.json + 25×20 局 transcripts)、`arcprize/ARC-AGI-3-Agents`(官方 main.py/样例)、Franzen/LB-9 notebook 已在 `work/v6/intel/`。
- **下一步(v9,单旋钮=并发)**:公共榜同款 27B 的 LB-9 配置用 `concurrency=28`;110 局 × 48 min ÷ 28 ≈ **3.1 h**,能塞进 rerun 的 ~4.5 h 窗口(现在 10 并发只能盖 ~45%)。v9 = 并发 10→28,其余不动。预测:覆盖率 45%→100%,分数 0.19 → 0.4 左右;这是"便宜到不能再便宜"的一格。
- **v10(效率主线,在 v9 之后)**:动作批量、减少试探(REPL 风格)、level-transfer 提示;目标是把每关动作数砍到接近 baseline,quadratic 会放大每一刀。判据:离线 25 局 total actions 3302 → 显著下降且 mean 不降。
- **H10(新启发式,今天交的学费)**:配置改动走 notebook 内联覆盖(在 cell 8 的 hook 里改 `bm.solver.*`),**不碰数据集版本**——数据集上传单文件可能卡 5–15 min(网络时好时坏),而 kernel push 只要 5 s。v9 已用此法:`concurrency=28 / 2880 s / 900 s` 写死在 notebook cell 8(源码与 bundle 均验证),kernel version 9 于 14:05 推送,数据集保持 v8 版本不动。预期离线跑 ~1h20m(28 并发 1 波 × 48 min + setup)。

## 10. 方法论修正(v7 起,长期有效):启发式优先,不追求最优

> 目标函数从"找最优解"改为"更快拿到一个可行的更好解"。每次思考必须同时输入三样东西:
> ① Kaggle 高分公开方案(先读 `work/v6/intel/` 与榜单,再动脑);
> ② 下面的经验规则表(启发式);
> ③ 三个 skill 的纪律(判据预注册、runtime 信号、checkpoint/traceability)。

**经验规则表(编号后必须能回溯到某次决策)**
- **H1 抄配置**:同模型、同硬件的公开方案,配置先照抄、再实测验证,不自己从头推。反面教材:v6 把 timeout 压到 60 s。
- **H2 超时宁长勿短**:LLM 长生成被 timeout 杀掉等于全损;起步 900 s(Franzen 实测),必要时只保留 `yield-on-timeout` 而不降 timeout。
- **H3 每局预算宁深勿浅**:经验值 48 min;38.85 分方案在 10 并发下就是 48 min。深度 > 覆盖面。
- **H4 一次一个旋钮,但当天必须产出可提交版本**:时间盒优先于完美单变量;改多个时在 plan 里声明主旋钮。
- **H5 不可诊断的实验不做**:没有日志/栈的盲跑不烧格子。
- **H6 本地 110 入口弧线只当"绿灯检查",不当分数裁判**(规则 5 的延续)。
- **H7 每天 1 格**:08:00 前定提交物,预注册预测值与证伪线;落定后立刻记账。
- **H8 改动按便宜程度排队**:配置 < prompt/流程补丁 < 服务端/模型 < 重写 agent。

**v7.1 候选队列(按 ROI 排序,来源=公开方案)**
1. `yield-on-timeout`:超时只让出回合、保留 history(Franzen;直接治"算一半丢掉")。
2. 动作批量提交:`action([a1,a2,...])` 减少往返(Franzen/Tufa 提示词里就有)。
3. level-transfer 指引:提示里加"复用上一关已验证的机制"(Franzen 的 opt-in 补丁)。
4. `priority gate`:限制活跃 stream 数,防吞吐塌方(Franzen)。
5. repacked 27B Kaggle Model + 更快的 serving(LB-9)。
6. 早期放弃启发:关卡长时间无进展就换局 —— 与 H3 冲突,**暂挂**,等 v7 读数。
每个候选落地前先在 plan/traceability 预注册 attempt id 与 criteria。

---

## 2026-10-26(晚) —— 三个交接发现 + v10 预注册

### 发现 1(决定性):rerun 的 4h41m 是我们自己的 4h 硬停守护砍的,不是平台
- 证据链:v5(30 min/局)与 v8(48 min/局)两次 rerun **恰好同为 4h41m** —— 若由
  各自局预算决定,两者应差 ~40%。唯一同时解释的机制 = cell 1 的
  `HARD_STOP_SECONDS=14400` + `os._exit(0)`(ADR-0026),rerun 与 push 正常跑
  共用同一 notebook、守护无条件武装。4h 守护 + ~40 min teardown = 4h41m。
- 后果:v5/v8 的 rerun 各只打了 ~45 局(4h×10 并发÷局上限),**其余 ~65 局 0 分**;
  "rerun 窗口 ≈ 4.5h" 旧判断不成立 —— 平台从未砍过 rerun(它砍过的是 push 会话
  v4,5h55m)。
- Franzen 反证:他 rerun 里 `max_runtime_s_per_game=532*60`(8.9h),notebook 还
  断言 32400 s(9h)软预算 —— 头部选手认为 rerun 可跑接近平台上限。

### 发现 2(Franzen notebook 全配置,work/v6/intel 已落盘)
- 模型:`Intel/Qwen3.8-Flash-Next-W4A16-AutoRound`(INT4) + 草稿
  `albucino/...-W4A16-FP8PLE`(speculative decode);推理 = **SGLang fork**
  (sglang-rtxpro6000 v2.5.3),不是 vLLM;ctx 136k;KV fp8_e4m3。
- rerun 分支:`n_passes=1`、`concurrency=120` + priority scheduling、
  `max_runtime_s_per_game=532min` —— 110 局全挂、算力聚给有戏的局。
- demo 分支:`n_passes=4`、`concurrency=25×n_passes=100` 流、每局理论 8h。
  **每局 4 次独立尝试取最好** —— 我们 n_passes=1,是"2.0 vs 30"差距的候选主因
  之一(与模型代差、SGLang 吞吐并列)。
- agent 循环大 patch:world-model/Plan/Action-model 持久记忆、level-transfer、
  yield-on-timeout、batch actions、状态搜索(512 states/16 actions per state)、
  priority gate。base = duck-harness commit `7652836`(本地 git 无此对象,apply
  需 fetch upstream 或改用 da-fr/arc-agi-3-solution 仓库)。

### 发现 3:硬停必须永远先于平台杀
- 平台 push 会话杀点 ≈ 5h55m(v4 前科);平台强杀 = system error(57589213)没分数。
- rerun 上限未知:用 v9(自然结束 ~3.3h)→ v10(自然结束 ~5.3h)逐格阶梯探测。

### v10 预注册(判据先于读数)
- **单旋钮 = 每局预算**:并发 28(同 v9)、`max_runtime_s_per_game` 48→70 min、
  analyzer_timeout 900 s(同);cell 1 硬停:RUN_AS_SUBMISSION 时 5.3h(19080 s)、
  push 正常跑保持 4h。
- **判据(离线 25 局,push 正常跑)**:`Read timed out` ≤ 48(v8 水平) 且
  `mean ≥ v9_mean`,两条件都过才占一格提交。
- **判据(rerun)**:publicScore > 0.19(v8);预测 0.35~0.55(110 局全覆盖 ×
  每局 +46% 深度);证伪线 ≤ 0.19 ⇒ 深度/覆盖旋钮到此为止,转 v11 效率主线。
- **v9 使命(明早 08:00 提交)**:并发 10→28 的覆盖修复,兼测 rerun 是否能
  ~3.3h 自然结束(验证"4h41m=自砍"的旁证)。

### v11 预置(效率主线,占 10-29 以后的格子;动工在 v10 出分后)
候选便宜度排队:① `n_passes=4` + 高并发 demo 形态(先确认公共榜 25 局是否才是
可影响分母);② yield-on-timeout(Franzen,治最坏尾巴);③ batch actions +
level-transfer 提示词;④ priority scheduling(抄 Franzen rerun 形态);
⑤ Qwen3.8 + SGLang 栈(贵、风险高,仅在前四项耗尽后评估)。

---

## 2026-10-26(夜) —— v9 读数:并发 28 被实测否证 → 改 v10b

### v9 终值(25 局,并发 28 / 48 min / 900 s,无 hard-stop 正常结束)
- mean **0.5267** / 总分 13.17 / 非零 5 局 / total actions **804** / 超时 25 次。
- 对照 v8(并发 10,同预算):mean 2.00 / 总分 ~50 / 3302 actions / 48 次超时。
- 25 局**全部 gave_up**,连 v8 的可靠局(lp85)也只打了 4 个动作。
- **判读**:28 流挤一台 vLLM(无 priority-gate),每流吞吐 ÷2.8 → 每局 32 动作
  (v8 是 132)。H1 教训升级:LB-9 的 28 并发是与 priority gate 配套的,单抄
  并发不抄 gate 就是本轮下场。**v9 不提交**(offline 判据已击穿 rerun 0.4 预测)。

### v10b 预注册(替换 v10,明早 08:00 提交候选)
- **主旋钮 = 并发落地**:并发 28→**22**、每局 **60 min**、timeout 900 s、
  rerun 硬停 5.3h(19080 s)不变。110 局 = 5 波 × 60 min ≈ 5 h < 5.3 h → 全覆盖,
  单流算力 ≈ v8 的 10/22 但每局 +25% 时长。
- **判据(离线 25 局)**:mean ≥ **1.0**(v9 的 2 倍,v8 的一半)且超时 ≤ 40。
- **判据(rerun)**:publicScore > 0.19;预测 **0.28~0.45**(全 110 局 × 每局
  ~0.9-1.2);证伪线 ≤ 0.19 → 并发族关闭,转 v11 效率主线。
- 明早选择:若 v10b 离线 ≥ 1.0 提交 v10b;否则提交 v9(至少全覆盖,保底)。

### v10b 读数(2026-10-27 晨,25 局终值)
- mean **1.672** / 总分 41.80 / 非零 9 局;v9 的 3.2 倍、v8(2.00)的 84%。
- 亮点局:ft09 **14.29(2 关,11 动作=近人类效率)**、vc33 9.04(2 关)、cn04 4.76。
- 判据 mean ≥ 1.0 达成 → **按预注册提交 v11**(ref **57686372**,10-27 10:29)。
- 预测 rerun 0.28~0.45;rerun 自然结束 ≈ 5 波 × 60 min + load ≈ 5.3h ≈ 硬停沿。
- 出分后记账:>0.19 继续并发/时长旋钮;≤0.19 → 并发族全关,直转效率主线(v12)。

### ⭐ v11 出分 0.57(2026-10-27):配置族到顶,效率主线启动
- **读数**:publicScore **0.57**(v8 的 3.0 倍),**超过预注册上限 0.45** —— 4h 硬停
  自砍的修复 + 覆盖/时长旋钮全部兑现,且超出预期。
- **但**:0.57 → 铜牌(30+)还差 ~50 倍。0.18→0.57 来自修 bug+调参;配置族
  (并发/时长/超时)剩余边际已衰竭,**不再在其上烧格子**(H 规则)。
- **结论(与专家评审一致)**:剩余 6 格全部给**效率主线**。三个差距源全部在
  Franzen 公开 notebook 里:模型(Qwen3.8 INT4 + SGLang 投机解码)、agent 循环
  (yield-on-timeout/batch/world-model/priority scheduling)、rerun 形态(120 并发
  全挂 + 532min/局 + priority gate 聚算力)。
- **v12 = fork Franzen**(arc-agi-3-milestone-2-solution):
  - kernel-metadata id → `flagg111/arc2026-franzen-fork`,保留他全部
    dataset_sources/model_sources;**docker_image = BYOD 镜像,先验证本账号可用**,
    不可用则换标准镜像 + 靠 pennyroyal wheelhouse 装 SGLang。
  - notebook 改动(最小集):cell 16 的 offline 分支改为轻量(22 并发/60min/1 pass,
    同 v10b)使 push 正常跑 ~2h COMPLETE 产 parquet;**TRUE_SUBMISSION 分支保留
    原样**(n_passes=1、120 并发、532min/局、priority scheduling);加"兜底写
    dummy parquet"守卫防 push 会话早死。
  - GPU 预算:仅剩 3.9h(10-31 刷新)——offline 轻量跑 ~2h 恰好;rerun 不耗配额
    (v5/v8 观测过)。
  - 提交:10-28 格,`-k flagg111/arc2026-franzen-fork -v 1`。
  - **判据(rerun)**:publicScore ≫ 0.57;若 ≤ 0.57 → SGLang/投入栈在 rerun 下
    失败(日志不可见的失败面),转兜底:当前 harness + n_passes=4∧并发 100 的
    demo 形态定量 pass@4 增益,再决定最后几格。

### ⭐ v12 fork 离线读数(2026-10-27 午):19.4 倍跃迁,SGLang 栈全通
- **25 局 mean 32.3872 / 总分 809.68 / 22 局非零 / 4 局 won**
  (我们 harness 同 25 局 = 1.672 → **19.4 倍**)。
- 满分局:lp85 **100.00**(8 关通关,159 动作)、ft09 **100.00**(6 关,91 动作)、
  sb26 95.60(8 关,state=won)。动作数层级直接进入人类基线量级。
- **栈验证全通过**:BYOD docker 镜像可用、pennyroyal SGLang wheelhouse 装上、
  Qwen3.8 INT4 + drafter 加载、harness patch(+8405 行)应用成功、我们移植的
  gateway 探测未误报。
- kernel ref = **`flagg111/arc2026-franzen-fork-v12`** v1(COMPLETE,
  submission.parquet 2648B dummy 在位),10-28 08:00 直接 CLI 提交
  (提交助手的 log 闸门不匹配他的日志格式,不用它)。
- GPU 配额剩 **0.7h**(fork offline 烧 2.16h),10-31 刷新;rerun 不耗配额。
- **预测** rerun:若 110 局质量 ≈ 25 局 ×(0.34 难度系数,来自我们 27B 栈的
  观测)→ ~11;即使打对折也 ≫ 0.57。判据不变:≫ 0.57 成立。

### 提交 57719270(2026-10-28 09:1x)
- fork v1 提交,mess拉 25 局离线 32.39 作为对照读数。rerun 时长不可预期
  (他的形态 = 120 并发全挂 + 532min/局 + priority 调度,平台若给 5-12h 窗、
  聚算力给高进展局)。
- 出分判据:≫ 0.57 成立(预期 ~11);5~15 = 按计划沿 fork 线继续优化
  (v13 叠加我们的硬停/心跳 + n_passes 调优);≤ 0.57 = SGLang 在 rerun 下
  有失败面,转兜底(现有 harness 4-pass demo 形态)。

### ⭐⭐⭐ 出分 28.00(2026-10-28):49 倍跃迁,从榜尾到前 ~200 名
- **publicScore = 28.00**(0.57 → 28,+4900%)。rerun **pending ≈ 9h** ——
  平台 rerun 窗 ≈ 9-12h 的第二个证据;priority scheduling 在该窗内聚算力。
- 我的预测(~11,0.34 难度系数)被超出 2.5 倍:Franzen 栈对陌生局的泛化
  远好于 27B 栈,难度系数不是常数。
- 榜单定位:rank 100 = 33.46、rank 200 = 32.52 → 我们 ≈ **rank 200-300**
  (4566+ 队中 top ~5%)。铜牌线(用户目标)≈ 38-43,还差 10-15 分。
- 剩余格子:10-29/30/31、11-01、11-02 = **5 格**;GPU 配额 10-31 刷新 +30h。
- **下一格候选(R1=最贵预期最高)**:
  R1 v13: TRUE_SUBMISSION 分支 n_passes 1→2(每局 2 次独立尝试取 max,
  EnvironmentScoreList 对同 game 多 run 取 max;Tufa 20-pass 数据显示
  pass-max 增益 3x,2-pass 推估 +40~80%)→ 预期 38-45。
  R2 v13b: 同 v1 重提交测 σ(纯信息格)。
  R3 情报:查 top 公开讨论/最新方案找 rerun 特化旋钮。
- 10-29 格建议 = R1(若离线证据不足则 R2 保底);判据:>35 继 pass 族线;
  28~35 接受并转其它旋钮;<28 回 v1 稳收。

### 情报整合(10-28 下午,三条都改了计划)
1. **kosmorin 对照**(753489):stock Franzen + 90min server wait = **LB 26.16**;
   其本地 ~47.39 → "生产 gap ~20 分是剩余日子主杠杆"。→ 我们 fork 28.00
   略高于 stock(我们的 gateway 探测/等待反而小赚)。
2. **0 分 one-line fix**(753007):`SERVER_STARTUP_TIMEOUT=12*60` 与 Flash-Next
   ~700-760s 加载临界冲突 → 慢时全 0 分。**我们 fork 用的正是 720s 原值**,
   28 分这次是加载没超时的运气。fix = 60*60(无成本,/health 200 即破循环)。
3. **rerun 预算 = 9h**(xz 评论确认),加载慢直接吃掉其中 ~20-30min。

### v13(已备好,待 10-31 08:00 配额刷新后 push)
- 改动:① `SERVER_STARTUP_TIMEOUT 12*60 → 60*60`(防 0 分尾险);
  ② cell 20 的 dummy parquet 移入 try/finally(任何失败也落 parquet →
  COMPLETE+parquet 保证);③ offline 保持 22 并发/60min 轻量;TRUE_SUBMISSION
  原样(priority scheduling, 120 并发, 532min/局)。
- GPU 配额现在仅 **0.43h**(push 正常跑需 ~2h) → 不等,10-31 00:00 UTC
  (本地 08:00) 刷新 +30h 后立刻 push → 同日 COMPLETE → **11-1 提 v13**。
- 中间格子:
  - **10-29:重提 v1**(σ 数据点 2,验证 28 的可重复性;窗口 08:00 UTC+8 即
    UTC 日最早时隙,规避平台清晨噪音)。
  - 10-30:空置或视 10-29 读数再定。
  - 11-2:最后一格,防御性提交当时最强的 COMPLETE 版本。

### 执行记录(10-29)
- σ 格提交 ref **57754005**(同 fork v1;判据:mean(28, x) 的极差 = σ 量级;
  若 x 落在 24~32,σ 可信且 28 的排名稳定性成立)。
- v13 push runbook 落盘 `work/v13_runbook.ps1`(10-31 08:00 配额刷新后执行:
  核验 quota >5h → 校验 notebook 三处改动 → GPU push → COMPLETE ~2h →
  11-1 08:00 提交 v2)。
- watch 后台轮询 57754005。

### σ 结果(10-29 晚):25.61 —— 噪声地板 ±2.5 分,采纳门槛 5 分
- 两次同配置:28.00 / **25.61**,mean 26.8,极差 2.39 ⇒ rerun σ ≈ ±2.5。
- 25.61 落在预注册区间 → 28 分可信、榜位 ~200-300 稳定。
- **关键推论**:我们 fork(28.00)与 stock Franzen(26.16)差距 ≈ 噪声,**fork 的
  基础设施差异化无实质提分**;到 40+ 的唯一路径 = agent 级改动。
- 之后所有 rerun 判据升级:**提升 > 5 分(2σ)才算数**。
- 剩余格:10-30(空)、10-31 push v13、11-1 提 v13、11-2 最后格。
- **v14 候选(n_passes=2)**:10-31 配额到账后紧排一个 demo 形态 2-pass 对照
  (25 局 offline,~2.5h GPU),若 pass@2 增益 ≥ +30% 则 v14 = TRUE_SUBMISSION
  n_passes 1→2,11-2 押注;否则 11-2 重提最高分版本锁定终盘。

### agent 级改动落地(10-30)—— n_passes 被源码否证,改做 prompt 预算主线
- **n_passes 否证(读 TAAF benchmark.py)**:pass = 每 game deepcopy 副本同时
  进 solver;但竞赛 scorecard 每 game 单一 slot(ADR-0018 的 make 冲突),同
  game 第二副本 start_game 会被拒 → rerun 多 pass 只空耗。**Franzen rerun
  设 n_passes=1 的原因找到了**。候选关闭。
- priority_scheduler 为历史 transcript 拟合(1417 关卡 Kaplan-Meier 成本),
  无可调旋钮。
- **v14 落盘**(`work/v6/franzen_fork_v14`,slug flagg111/arc2026-v14):
  ① v13 全部保险改动;② temperature 0.7→0.55(少随机试探);
  ③ 运行时 prompt 注入:显式 quadratic 计分预算意识("2x 人类动作≈25 分、
  3x≈11、5x≈4;让每次试探自付成本;卡住先重规划别重复动作")。
- 预注册:10-31 push v13+v14 双版本(各 ~2h GPU);
  提交判据 = v14 离线 25 局 mean ≥ 35.5(基线 32.4 + 3) → 11-1 提交 v14;
  否则 11-1 提交 v13,11-2 重提最高分收尾。

### 关键机制确认(10-29 晚):LB 记 best 分,重提 = 免费抽奖
- 榜上我们 = **28.0**(σ 格 25.61 没有顶掉 28;rank ≈ 1396/3200)。
  ⇒ Kaggle LB 取**最佳**提交,差的成绩不下榜。
- 由此新增启发式 **H12:当天的格子若没有新版本,用 v1 重提当免费抽奖**
  (上行 = 踩中 >28 的噪声点;下行 = 0,28.0 保留)。成本仅 1 格。
- 提交流程再确认(用户问):新版本必须 push → COMPLETE → 产 parquet 才能
  提交(ADR-0017);已 COMPLETE 的版本可无限重提,无需再 push。
- 格子排期更新:
  - 10-30 08:00:v1 免费抽奖格。
  - 10-31:早 push v13(arm 1),COMPLETE 后 push v14。
  - 11-1:offline 读数定档:v14 ≥35.5 → 提 v14;33~35.5 → 提 v14 边缘;
    <33 → 提 v13。
  - 11-2:最后一格 = 提 11-1 版本重抽 或 v1 抽奖收官。

### 新会话接手 + 10-31 执行预注册(2026-10-31 11:0x,判据先于读数)
- **现状核对**:GPU 配额 16780/108000s(剩 ~25.3h,11-07 刷新);v13/v14
  notebook 校验通过,v13 确认不含 v14 改动(单变量完好)。
- **格子修正**:提交史显示 10-28/29/30 UTC 三格已用(28.00/25.61/28.42),
  **10-31 UTC 格空闲 → 实际剩 3 格**(交接文档"2 格"少算一天)。
- **事件**:10:55 push v13 被 "Maximum batch GPU session count of 2" 拒。
  诊断:账号上 `nlp-disaster-deberta-gpu` RUNNING(用户另一比赛,不动),
  `arc-agi2-ttt-run1` 已 COMPLETE(等回收)。处置 = 后台自动重试循环
  (`work/push_v13_when_free.sh`,5 min 间隔,仅容量错误继续等)。
- **修坑记录(H9)**:本地 v13 kernel-metadata.json 的 id 是陈旧的
  `flagg111/arc2026-franzen-fork`(该 kernel 不存在),已改
  `flagg111/arc2026-franzen-fork-v12` 再推,否则会推错/新建 kernel。
- **预注册 E1(push v13 = fork-v12 v2)**:判据 = COMPLETE +
  submission.parquet 在位 + 离线 25 局 mean ∈ [29.4, 35.4](基线 32.39±3
  绿灯带,H6)。通过 → **当日 UTC 格提交 v13**。预测 LB 27.3±2.5(v1 三抽
  均值 ±σ);上行源 = 60min startup 修复回收 rerun 里隐性加载损失。
  证伪线:LB ≤ 0.5 → v13 链路在 rerun 有坏面,11-1 回退提 v1;
  离线 mean < 29.4 → 不提交,先诊断差异。
- **预注册 E2(push v14 = arc2026-v14 v1,v13 COMPLETE 后立刻推)**:
  判据沿用 = 离线 25 局 mean ≥ 35.5 强 / [33, 35.5) 边缘 / < 33 否。
  11-1 提交按档位;11-2 重抽收官。
- **排期(修正版)**:10-31 = push v13+v14 + 提 v13;
  11-01 = 按 v14 离线档位定提交;11-02 = 最高分版本重抽收官。
- 工具新增:`work/v6/grab_bench.py <slug> <outdir>`(抓最新 benchmark.json/
  stdout.log/parquet + 直接出 mean/非零/日志体检)。
- **push 阶段事件链(10-31 上午)**:
  - 10:57-13:06 push 被容量挡(用户另两个比赛 run 占 2 GPU 槽)。
  - 坑1(H9 案例):v14 metadata title "ARC2026 v14 budget-aware fork" slug 化
    ≠ id `arc2026-v14` → SaveKernel 409 Conflict。**教训:title 必须 slug 化等于
    id**。修 title 为 "ARC2026 v14" 后消失。
  - 坑2:本机瞬时网络错误(10053 连接被中止)会让循环误判致命退出。
    **教训:push 循环三分类** = 容量错→等 5min / 瞬时网络错→等 1min /
    真拒绝(409、权限、metadata)→退出。
  - 11:49 v14 v1 push 成功(QUEUED),13:11 v13 v2 push 成功(attempt 17)。
  - **事件:v14 排队 82min 后于 13:11 QUEUED→ERROR,从未 RUNNING、无任何输出
    文件** → 判定为排队会话被平台丢弃(槽位竞争,时间点与 v13 push 成功同
    分钟)。notebook 代码问题被排除(若代码错会先 RUNNING ~10min 加载才死)。
    处置 = 重推 v14(v2),预计 v13 COMPLETE 或用户 run 结束后进槽。
- **⭐ v13 v2 读数 + 提交(10-31 17:55-18:05)**:
  - 运行轨迹:13:11 push ✓ → QUEUED 2.6h(等用户 run)→ 15:49 RUNNING →
    17:55 COMPLETE(RUNNING 2h07m ≈ v1 的 2.16h,健康)。v14 在 13:11 的
    槽位交接竞争中被丢弃的判定成立(v13 无恙,同窗口无再丢)。
  - **离线 25 局 mean = 33.87**(总分 846.63,非零 20,4 局 full-100:
    ft09/tr87/cd82/sb26)。vs v1 32.39:配对 Δ=+1.48(9↑/10↓/6=)
    → 噪声级,H6 判读 = v13 ≡ v1 分布(安全网改动符合预期)。
    逐局 churn 大(lp85 100→77.8,tr87 未满→100)再证 rerun σ 来源。
  - files API 的 size 字段不是字节(benchmark.json 实际 983KB vs v1 999KB);
    /output 直连与 zip 端点均 404,`kaggle kernels output -p` CLI 可用。
  - **提交 ref 57835142**(fork-v12 v2,"0 submissions remaining today" 确认
    当日格消耗)。预注册预测:LB **27.3±2.5**;证伪线 ≤0.5 → v13 rerun 链路
    坏,11-1 回退提 v1。上行源 = 60min startup 修复回收隐性加载损失。
  - rerun 预计 ~9h → 明晨出分。v14 v2(17:58 push ✓)排队/运行中,
    COMPLETE 后抓离线定 11-1 档位。
- **⭐ v14 两次失败根因确诊 + Plan B(10-31 18:30)**:
  - v14 v2 同 signatures 死亡(QUEUED 18:09-18:25 → 18:30 ERROR,从未
    RUNNING)。这次留了 3745B 日志 → **真因 = build_v14.py 改 temperature
    时丢了行尾逗号**:`'0.55'  # comment,` → cell 2 line 108 SyntaxError,
    papermill 5.6s 即死,0 输出。**"排队被丢"判定是错的**——两次死亡与槽位
    事件的巧合是烟雾弹(cell 边界内的行号被拼接源行号误导)。
  - **新教训 H9b:push 前必须对 notebook 每个 code cell 做语法检查**
    (compile(),跳过 %% 魔法 cell、中性化 !/% 行、flags=PyCF_ALLOW_TOP_LEVEL_
    AWAIT)。diff 审计查语义不查语法,差点烧掉一整天。
  - 修复逗号 + 全 cell 语法检查(0 real errors)后,**Plan B:推为 fork-v12
    v3**(18:37 push ✓)。理由:v13(=v2)已提交不受影响;fork-v12 实体 3 次
    成功起会话;v2→v3 diff 恰好 = v14 单变量(temp+prompt),实验更干净。
    11-1 若提 v14 档 → `-k flagg111/arc2026-franzen-fork-v12 -v 3`。
  -franzen_fork_v14 目录保留修复后的 notebook(逗号已补),v14_on_fork/ 为
    Plan B push 目录。
- **⭐⭐ v3(=v14 内容)离线读数(10-31 21:10 COMPLETE,运行 2.5h)**:
  - **25 局 mean = 36.00**(总分 900.08,**非零 24** 局,**5 局通关**:
    r11l/ar25/cd82/sb26/**tr87 首通 83.5**)。
  - vs v1 32.39:配对 Δ **+3.62**(12↑/9↓/4=);vs v13 33.87(同日同 kernel
    更干净):Δ **+2.14**(11↑/8↓/6=)。方向一致为正,非零局 20→24。
  - **判读**:prompt 预算意识("试探自付成本")首次正证据;但 H6 提醒 n=25
    逐局 churn 大,Δ 的置信有限。按预注册档位 **36.00 ≥ 35.5 = 强信号**。
  - **11-01 决策(预注册锁定)**:提交 `-k flagg111/arc2026-franzen-fork-v12
    -v 3`。证伪分支:若 v13 rerun(57835142)出分 ≤ 0.5 → rerun 链路坏,
    v3 同链路必坏 → 回退提 v1。无出分 ≠ 证伪(8:05 仍照提 v3)。
  - 待办:日志注入标记验证 —— **✓ 已验证(21:4x)**:日志含
    "v14: budget-awareness injected into prompts.py"(注入真实执行),
    TRUE_SUBMISSION=False,日志 mean 36.00 与 benchmark.json 一致。
    证据链闭合:读数 → 档位 → 决策 → 08:05 自动化机械执行。
  - **自动化已设(automation-d435237f)**:11-01 08:05 一次性,预注册决策树
    (57835142 出分 ≤0.5 → 回退提 v1;否则/无出分 → 提 v3 -v 3;
    预测 LB 29~32,证伪线 ≤27;结果记账后汇报)。

### ⭐ 11-01 执行读数 + v3 提交(2026-11-01 08:05,自动化按树执行)
- **v13 rerun 出分 = 23.74**(COMPLETE)。四抽 28.00/25.61/28.42/23.74
  → 均值 **26.44**(11-01 上午误记 27.19,已更正;样本 σ ≈ 2.2),
  本次 -1.2σ,fork 抽样噪声范围内;证伪线(≤0.5)未击穿
  → rerun 链路健康。机制排误:60min timeout 不可能降分(加载正常时
  /health 200 即破循环,零额外等待)。
- **决策树走主分支 → 提交 v3,ref 57854491**(08:06,"0 submissions
  remaining today" 确认当日格消耗;PENDING,rerun ~9h → 预计 17:00
  本地出分,距截止余量充足)。
- **预测登记(判据先于读数)**:v3 rerun 预测 LB **29~32**(离线 36.00 经
  v1 映射 32.39→27.3 ≈ -5;考虑 23.74 展宽了实际抽样带宽,中央估计
  ~31,带 ~26-33)。**证伪线 = LB ≤ 27**:若 v3 ≤ v1 四抽均值,说明
  prompt/temp 改动在 rerun 无正效应甚至负面,11-02 收官回退 v1 抽奖;
  若 ≥ 29 → prompt 主线证实,11-02 重抽 v3。
- 11-02 最后一格(UTC 日 00:00 = 本地 08:00 开):v3 出分 > 28.42 →
  重抽 v3;否则 v1 抽奖收官(LB 记 best,下行零)。
- **⭐ 11-02 决策树修订(11-01 上午,v3 出分前——判据先于读数)**:
  原"否则 v1"是在 v1 均值 27.3 的假设下写的;四抽均值更正为 **26.44**
  (σ≈2.2)后,中间带回 v1 是错的:
  - v1 抽奖:P(>28.42) ≈ 18%(26.44±2.2 推)。
  - v3 重抽:即使只抽到 27~28,均值后验 ~28±1.5 → P ≈ 40-48%。
  - **修订树:v3(57854491)出分 < 27 → 提 v1(证伪:prompt/temp 在 rerun
    有负面面);出分 ≥ 27 或未出分 → 重抽 v3**(-k fork-v12 -v 3)。
  - 证伪线 27 本身不动(昨日预注册)。未出分不等于证伪,且 v3 链路已被
    v13 的 23.74 证明健康 → 未出分默认提 v3。
  - **执行方式**:11-02 自动化无法在本会话创建(本会话属 11-01 定时任务,
    平台限制)→ 用户明早在此会话喊执行,或新会话建自动化;树以本条为准。

### ⭐⭐ 奖牌线修正 + 冲线评估(11-01 11:4x,全量榜单 5020 队)
- **铜牌线修正:前 10% = 前 ~502 名 = 31.44 分**(漂移预测 31.6-32.0)。
  交接文档"铜牌 34+/前100"系早期 ~1000 队时 top10%≈100 的混淆;
  34.25(前100)实为银牌区中部,银牌线 = 前 5% = #250 = 32.73,
  金牌线 = #10 = 46.82。分数线实测:≥30→#932,≥31→#623,≥32→#376,
  ≥33→#222,≥34→#117。
- 我们 = #1387 @ 28.42;[28.5,34.0] 区间挤了 1251 队。
- **冲铜牌(≥31.8)胜率(2 抽,v3 今晚 + 11-02)**:μ3=28.5→13%;
  μ3=30→37%;μ3=31.5→75%。预测带中央 30 → **~30-40%,真实可打**。
  银(≥32.9)~20-40%;前100(≥34.4)~5-15% 彩票。
- **v4 自由期权(预注册)**:今晚 v3 出分 ≥31 → 傍晚推 v4 = temp 0.55→0.45
  (同机制单旋钮,H9b 语法检查),离线门槛 **≥39**;过 → 11-02 提 v4,
  不过 → 重抽 v3。零下行(格子决策后置到门槛读数)。v3 <29 → 不推 v4,
  铜牌 <15%,目标降为 29-30 收官(rank ~1000)。GPU 余 ~20h,v4 ~2.2h。

### ⭐⭐⭐ v3 出分 30.26 —— 新 best(11-01 ~12:0x 读数)
- **publicScore 30.26**(COMPLETE),预注册带 29~32 正中中央 ✓,证伪线 ≤27
  未触发 ✓。**LB best 28.42 → 30.26,rank #1397 → #854(+543)**。
- 最新线(11-01 09:14 UTC 快照,5028 队):铜牌 = top10% = 前503 = **31.48**
  (会漂到 ~31.6);银 = 前251 = 32.77。
- **后验 μ₃ ≈ 29.7±1.05**(先验 N(29.5,1.2²) × 观测 30.26/σ2.2);
  P(无效应下抽到 30.26) ≈ 4% → prompt/temp 效应大概率真,幅度中等。
- **v4 触发器不触发(30.26 < 31),纪律维持**。诚实分析:v4(temp 0.45)的
  离线门槛 ≥39 会被离线噪声主导(v13 vs v1 同配置离线差 +1.48 = 噪声直接
  测量,σ_offline ≈ 1.5-2),过门槛 ≠ 真均值高 → v4 全流程期望胜率 ≈
  重抽 v3(~20%),自由期权不值行权价。
- **铜牌概率(11-02 最后一抽 ≥31.6)**:≈ **20%**;P(≥31.0)≈32%(~#620),
  P(≥30.3)≈44%(小涨);下行零(LB 记 best)。
- **收官动作(无条件)**:11-02 08:00 后重抽 v3:
  `kaggle competitions submit -c arc-prize-2026-arc-agi-3 -k flagg111/arc2026-franzen-fork-v12 -v 3 -f submission.parquet -m "final slot: v3 re-draw (mean-optimized; v3 scored 30.26, bronze line 31.48)"`
  11-02 自动化仍无法在本会话创建(会话锁随 11-01 任务)→ 用户到点喊执行
  或新会话建。rerun ~9h,出分最晚 ~11-02 20:00 UTC 前,距 23:59 UTC 截止
  有余量。
- **11-02 自动化已由用户在新会话创建(11-01 晚)**:
  `automation-a3270093-8de7-49f4-9564-042ffad12bea`,cron 5 8 2 11 * 一次性,
  内容 = 上述收官命令 + 先查当日记录防重复 + 记账 + 报错即停。本会话
  CronList 看不到它(工作区隔离)——已让用户在新会话/Automations 页自验
  active 状态。
- **⚠ 双路径防撞条款(11-02 执行本条前必读)**:明早若用户在本会话喊执行,
  **必须先查 submissions 是否已有 11-02 UTC 日的提交记录**(automation 已跑
  则跳过提交,只做记账),严禁不查就提交。兜底:自动化失败时,提交窗口开到
  11-03 07:59 本地,随时可手动补。

### ⭐⭐⭐ 最后一格已提交:v3 重抽 ref 57888078 —— 赛程收官(11-02 08:06 执行)
- **automation-a3270093(5 8 2 11 *一次性)按时触发,机械化执行,零人工干预**:
  先查 11-02 UTC 日无提交记录(最新 = 11-01 00:06 ref 57854491/30.26,无重复)
  → 提交 kernel flagg111/arc2026-franzen-fork-v12 v3 成功,API 返回
  **"0 submissions remaining today"**(最后一格用尽,本赛程提交终结)
  → 复查列表:**ref 57888078,2026-11-02 00:06:07 UTC,SubmissionStatus.PENDING** ✓。
- **出分预计**:rerun ~9h → 11-02 ~09:00 UTC(本地 ~17:00)前;距 23:59 UTC 截止
  余量 ~15h,无截断风险。
- **最终预测(预注册,重抽 v3)**:μ≈29.7±1.05,σ≈2.2;
  **P(≥31.6 铜牌)≈20%,P(≥30.3)≈44%**;**下行零** —— LB 记 best,
  best 30.26(rank #854)已锁定,最后一抽纯上行。
- **收官声明**:57888078 = 本账号 ARC Prize 2026 最后一笔提交。最终成绩 =
  max(30.26, 57888078);无任何后续动作(不补提交/不建新自动化/不改 kernel),
  等待 11-02 23:59 UTC 收官后官方分数线与排名固化。

### ⭐⭐⭐ 最终读数:57888078 出分 25.70 —— 赛程终局记账(2026-11-06 补记,读数来自 Kaggle submissions 表)
- publicScore **25.70**(COMPLETE;2026-11-02 00:06 UTC 提交的 v3 重抽)。
- **11-01 预注册证伪线(LB ≤ 27)被击穿**:按预注册规则,prompt/temp patch 在 rerun 未复现("does not replicate")。两抽均值 27.98 勉强高于证伪线;最终口径 = live effect unresolved(与论文 §7 一致)。
- bet 复盘:μ≈29.7±1.05 vs 实际 25.70 → −1.8σ,±2σ 带内;P(≥31.6 铜牌)≈20% 未兑现;下行零兑现(best 30.26 保持)。
- 赛程终结:无后续提交;最终成绩 = best 30.26(11-01;rank #854/5,028 @ 11-01 快照;11-06 实测 #887/4,923,因截止后对手分数仍在结算)。
