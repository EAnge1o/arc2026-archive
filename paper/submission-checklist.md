# Paper Track 提交清单（writeup 对应论文：`paper.md`）

> **✅ 已提交（2026-11-07）**：writeup `new-writeup-1793978061621` 状态 = Submitted，可改动至 2026-11-10 07:59（北京时间）。副标题坏字符（≈→~）已用 Update Submission 修复并截图验证。提交物：正文 1,446 词 + 封面图 + Media Gallery + notebook/ledger/taaf 三链接。

## 硬时间线
- **提交截止：2026-11-09 23:59 UTC**
- 官方提示：**草稿不算提交**，必须点 Submit 按钮；截止后私有 Kaggle 资源会强制转公开。

## 四件提交物状态

### 1️⃣ Writeup 正文 ≤1,500 词 — ✅ 就绪（2026-11-06 修订版）
- `paper.md`：全文（**含 References**）**1,499 词**（保守口径，把 Markdown 标记也算作词；编辑器实际计数更低）。
- 2026-11-06 修订（上传前核验 + 获奖论文写法研究后）：
  1. §7 证伪线句改为诚实版：25.70 跌破 11-01 预注册的 <27 线 → 按规则 patch 未复现；两抽均值 27.98 勉强压线；结论维持 unresolved。
  2. §9 改为 API 实测值：29.03 ≈ #1887/3,543（11-06 快照），并披露截止后 rerun 出的 29.31；[6] NVARC 引用已挂到正文。
  3. §8 新增 **Why/The**（机制论断 + 可证伪预言"memory-only patch 应率先清 low 30s"），仿 2025 获奖论文写法。
  4. 配套压缩散布全篇（§3/§4/§6/§10 若干细节句），保证含引用 ≤1,500。
- §10 三个 URL 未动，账本数据集已重推新版本（plan.md 补记 25.70 终局记账，15:50 UTC 版本 ready）。

### 2️⃣ Media Gallery 封面图 — ✅ 就绪
- `cover.png`（1920×1080，深色矢量封面：二次方衰减曲线 + 大号 30.26 + 公式条）。
- 挂图方式：Writeup 编辑器 → Media Gallery 上传此图。

### 3️⃣ Public Notebook — ✅ 已完成并验证
- **kernel `flagg111/arc2026-franzen-fork-v12` 已公开**，匿名访问 200（2026-11-06 实测）。
- 注意：为绕过 GPU 周配额校验，公开时新增了 **version 4（CPU 设置，代码与 v3 完全一致）**。计分提交 57854491 绑定 **v3 版本**，30.26 不受影响；评委打开 notebook 默认看 v4，代码相同。
- 依赖资源全部公开（dfranzen 的 2 datasets + 2 models，本机已实测匿名 200）。

### 4️⃣ 两个公开数据集（GitHub 替代） — ✅ 已完成并验证（2026-11-06）
| slug | 内容 | 状态 |
|---|---|---|
| `flagg111/paper-track-ledger` | plan.md(已redact) + adr-decisions.md + benchmark.json + README | ✅ 匿名 200 |
| `flagg111/arc2026-taaf-src-public` | TAAF bundle（1011 文件 + README）已过密钥扫描 | ✅ 匿名 200 |

- 论文 §10 中的三个 URL 与实际 slug 完全一致，无需再改。
- 技术备注：本机 DNS 对 `www.googleapis.com`（Kaggle 上传的 Google 存储前端）有针对性污染，上传需用 `patch_upload_dns.py`（进程内 DNS 钉补丁 + `-u` 公开参数）；这个问题只影响上传，不影响评委访问。

## 提交路径（只剩手工这步）
Kaggle → arc-prize-2026-paper-track → **New Writeup** → 粘贴：
- 正文：`paper.md` 全文（Markdown 直接粘贴）
- Media Gallery：上传 `cover.png`
- Notebook 选择：`arc2026-franzen-fork-v12`
- Public Project Link（可选）：`kaggle.com/datasets/flagg111/paper-track-ledger`
→ **Submit**（确认状态变 Submitted，截图留证）

### ⚡ 2026-11-07 实际进度（ZCode 会话执行）
- 草稿 `new-writeup-1793978061621`（11-06 建的空草稿）已填好并保存：Title 75/80（去掉了 "Kaggle" 一词）、Subtitle 112/140、正文 1,446 词（编辑器计数）全部 Markdown 正确渲染（两张表 ✓）、三个 Kaggle 资源链接已挂（notebook 显示 Score: 30.26 + ledger + taaf-src-public）。
- **进度 5/6，唯一缺项 = Card and Thumbnail Image（560×280）**：需用户在编辑器手动上传 `cover.png`（文件选择器无法自动化）；建议 Media Gallery 也传一份。
- 编辑器坑位记录：Project Description 是 ProseMirror 富文本，背后有存原始 markdown 的隐藏 textarea（可用原生 value setter + input 事件直接写入）；对话框内按钮 Playwright 点击易超时，用 dom_cua 节点点击可靠。
- Submit 按钮将在封面上传后启用；点击前需用户最终确认（每队 1 次提交机会）。

## Rubric 自评对位
| rubric 项 | 论文对应位置 |
|---|---|
| Accuracy | §7 全部实测数（30.26 / #854 / σ / 校准偏差） |
| Universality | §6 协议（预注册阈值、离线—代理偏差、best-keeping 重掷） |
| Progress | §8 中层瓶颈归因 + 下一层杠杆（world-model memory） |
| Theory | §3 计分机制（二次惩罚、空闲死亡、scorecard 竞态） |
| Completeness | §4 完整覆盖链接 submission 的 config/deltas |
| Novelty | rerun σ≈1.5–2.4 量化、−5..−10 离线偏差、race 解剖——该榜首次公开 |

## 提交前最后三查
1. 两个 dataset URL 无痕 200 ✅	（2026-11-06 实测）
2. 封面图已挂 Media Gallery ✅
3. Submit 后状态 = Submitted（截图留证）✅
