# Zero-Budget ARC-AGI-3: A Pre-Registered Decomposition of a 30.26 Kaggle Submission

**Team flagg111** (single operator) · ARC Prize 2026 – Paper Track
**Linked submission:** kernel `flagg111/arc2026-franzen-fork-v12` v3, ref 57854491 (2026-11-01 UTC) — public LB **30.26**, ≈**#854/5,028** teams (snapshot 11-01). Every number comes from our sealed ledger or Kaggle's submissions table.

## Abstract

We document a 30.26-point ARC-AGI-3 entry built by one operator on free GPU quota in two weeks. The contribution is not a new model — the linked entry reuses a public Milestone-2 notebook — but (1) measured scoring and rerun mechanics (per-level `min(115, (baseline/agent)² × 100)`; 15-minute idle termination; single-scorecard races), (2) a control-arm failure ladder 0.00 → 0.57 with autopsies, (3) rerun-to-rerun noise σ ≈ 1.5–2.4, (4) offline-proxy bias of −5 to −10, and (5) a pre-registered submission policy, including a final bet resolved by its pre-registered falsification line. Mid-tier ARC-AGI-3 score is dominated by systems levers; the next tier needs persistent world-model memory.

## 1. Introduction

ARC-AGI-3 [1, 3] is the first interactive ARC benchmark: the system plays unseen games, scored on exploration, planning, memory, learning efficiency. The Kaggle competition [2] reruns a notebook on one RTX Pro 6000-class GPU (no internet, ~9–12 h), once per UTC day, on games hidden behind a gateway; the public leaderboard keeps the best completed score. With one throw per day, the deciding skill is measurement: which lever moved the score, and how do you know you weren't fooled by noise? From day one: criteria before readings; every submission is a pre-registered bet with a falsification line.

## 2. Prior work

duck-harness (Tufa Labs), the Milestone-1 winning stack, Apache-2.0 [4] — lineage of our control arm and offline simulator. dfranzen's public Milestone-2 notebook [5] — the fork base of the linked entry. We claim no model novelty. Our contribution is the measurement layer — rerun σ, proxy bias, the idleness/scorecard race anatomy, pre-registered thresholds — unpublished for this leaderboard to our knowledge.

## 3. The environment, as measured

**Scoring is quadratic action efficiency.** The open framework implements, per level, `score = min(115, (baseline_actions/agent_actions)² × 100)`, aggregated over games (community-documented as a percentage against the human-baseline median [7]). Acting at ≥ 7% fewer actions than the human baseline saturates; every wasted action is quadratically expensive: 2× human actions ≈ 25 points, 3× ≈ 11, 5× ≈ 4. Brute-force probing is nearly worthless (§5).

**Two non-learning ways to score zero.**
1. *Idle death.* A run with no action for 15 minutes terminates with only its score so far. Fix: a daemon thread RESETs a game every 10 minutes until the agent reports liveness, with a five-stage handoff sharing the single scorecard. Verified locally: opening a second scorecard raises HTTP 409; leaked RESETs cannot zero a non-zero game, because game-level scores take `max()` over runs.
2. *Platform kills.* One submission died in a Kaggle-side system error (0-byte log at 5 h 55 m). We now self-terminate first: per-game budgets as daemon threads under `asyncio.wait`, a 4 h global hard-stop writing a placeholder parquet.

**The rerun channel.** Reruns are invisible to kernel status; verdicts arrive only in the submissions table. A produced `submission.parquet` is required, but its content is not scored (a one-row placeholder is legal).

## 4. The linked submission

**Inherited base** (credited, not ours): SGLang serving a Qwen3-8B-class INT4 model with speculative decoding; an agent patch adding per-game persistent **world-model memory**, yield-on-timeout, batching, priority scheduling; true-submission schedule 120 concurrent games × 532 min × 1 pass.

**Our deltas:** (a) gateway-probe rerun detection (any HTTP < 500 counts as ready); (b) 60-minute server-startup tolerance plus `try/finally` parquet guard (v13); (c) budget-aware prompt injection — the §3 quadratic table, log-verified in the shipping branch — plus sampling temperature 0.55 (the linked config); (d) an offline shape (22 × 60 min) consuming no GPU quota.

## 5. The control arm

Before touching the fork we built our own harness (duck lineage, 27B FP8, context 65,536). Its ladder:

| ref | delta | LB | autopsy |
|---|---|---|---|
| 57540653 | SUB-1 baseline | 0.00 | heartbeat env-gated; absent in reruns |
| 57561131 | + heartbeat fix | 0.00 | second scorecard opened → HTTP 409 all run |
| 57611357 | + handoff, probe, hard-stop | 0.18 | pipeline runs end-to-end |
| 57647013 | 48 min/game budget | 0.19 | actions 12–429/game vs 3–152 → quadratic loss |
| 57686372 | 22 × 60 min + redesigned stop | 0.57 | ~2 pts/level: no per-game memory |

Two of three zeroes were **gating failures, not intelligence failures** — the same stack full-clears games locally. This is cheap public evidence that ARC-AGI-3's mid tier is systems-bound, not model-bound.

## 6. The measurement protocol

Offline iteration is free once environments are cached: a 190-game synthetic set (re-arc-3) for development, and the official public 25-game benchmark for ranking candidates. Readings come only from per-game completion lines; every published mean lists its games.

The official-25 mean is a biased, noisy estimator: with within-game σ ≈ 24, the SE of a 25-game mean is ±4.8, so sub-10-point offline deltas are unresolvable; and there is a systematic −5 to −10 shift because the hidden set is a different population. Pre-registered ship rule: offline mean ≥ +3 and expected live effect ≥ +5; below-2σ effects are coin-tosses. On a best-keeping leaderboard (H12), a gated-out day re-throws the current best config: a zero-downside draw.

## 7. Results

Rows 2–3 identical config (base fork), rows 4–5 each add one delta, row 6 repeats row 5 (pre-registered re-roll):

| ref | date (UTC) | config | live LB |
|---|---|---|---|
| 57719270 | 10-28 | fork v12 | 28.00 |
| 57754005 | 10-29 | identical re-throw | 25.61 |
| 57788822 | 10-30 | identical (H12 roll) | 28.42 |
| 57835142 | 10-31 | + startup 60 min, parquet guard (v13) | 23.74 |
| **57854491** | **11-01** | + temp 0.55, budget-aware prompt (v3) | **30.26** ← linked |
| 57888078 | 11-02 | v3 identical re-throw | 25.70 |

**Calibration.** Offline mean → live mean: 32.39 → 27.34 (−5.0); 33.87 → 23.74 (−10.1, n = 1); 36.00 → 27.98 (−8.0). Identical-config live draws give σ ≈ **1.5** (n = 3); pooled over six same-family draws, σ ≈ **2.4**. v13 was below the ship gate offline (+1.48), yet its single live draw sits −2.4σ below the base mean; config-only knobs are not risk-free. The v3 patch measured **+3.6** offline (12 up / 9 down / 4 unchanged; a new full-clear at 83.5), crossing the pre-registered gate; live, +0.6 mean over two draws (≈ +0.5σ) — we claim only "shipped by pre-registration and zero-downside; live effect unresolved."

**The final pre-registered bet** (filed 11-02, before the outcome): μ ≈ 29.7 ± 1.05, σ ≈ 2.2, P(reach the top-10% line of 31.48) ≈ 20%; downside zero (LB keeps max). Outcome: **25.70** — inside the ±2σ band but below the 27 line pre-registered on 11-01 ("a live draw < 27 means the patch does not replicate"): by our own rule the patch does not replicate; the two-draw mean (27.98) barely clears it. Final standing: best **30.26**, ≈ #854/5,028.

**Attribution.** (1) **+27.4** (0.57 → 28.00) from adopting a complete public solution — the honest headline of the campaign. (2) **+0.4** (0.19 → 0.57) from scheduling/budget/hard-stop redesign. (3) Unresolved ≤ ~1σ: temperature + prompt injection, startup tolerance. Nothing else resolved beyond noise.

## 8. Conclusion

From 0 to ~30, the binding constraints, in causal order: produce a valid scorecard at all; never waste wall-clock; act as if the metric is quadratic; inherit per-game persistent memory. Model quality (27B vs 8B) was second-order at this tier. **Why:** the metric prices every wasted action, so the binding resource is remembered structure, not model size — exploration converted into reusable game knowledge pays quadratically; the lever is the world-model memory patch, the benchmark's *memory* skill [3]. **Test:** a memory-only patch should clear the low 30s with no model change; otherwise this tier is model-bound after all. We claim no SOTA and no resolved micro-effects. The reusable artifact is the protocol: pre-register thresholds against measured noise; treat the offline proxy as a biased ranker; use best-keeping rerolls deliberately; instrument every kill path before the platform kills you.

## 9. Companion track note

The same protocol ran our parallel ARC-AGI-2 entry (best public 29.03, ≈ #1887/3,543, 11-06; a TTT fork [6]; a negative leg (27.64); the final-slot rerun later completed at 29.31).

## 10. Open source

Everything ships public: the linked notebook (kaggle.com/code/flagg111/arc2026-franzen-fork-v12; version history includes the linked v3 config), the control-arm bundle (kaggle.com/datasets/flagg111/arc2026-taaf-src-public; SHA256-verified across 999–1,011 files), and the pre-registered ledger (kaggle.com/datasets/flagg111/paper-track-ledger; plan, criteria, all readings).

## References

1. ARC Prize Foundation, ARC Prize 2026 overview (arcprize.org/competitions/2026)
2. Kaggle, ARC Prize 2026, ARC-AGI-3 (rules, discussion, submissions table)
3. ARC Prize Foundation, ARC-AGI-3 preview learnings (arcprize.org/blog/arc-agi-3-preview-30-day-learnings)
4. Tufa Labs, duck-harness (Milestone-1 winning stack, Apache-2.0)
5. dfranzen, ARC-AGI-3 Milestone-2 solution notebook (kaggle.com/code/dfranzen/arc-agi-3-milestone-2-solution)
6. Sorokin & Puget, NVARC solution to ARC-AGI-2 2025 (arcprize.org/blog/nvarc)
7. Knoop, ARC Prize 2025 results and analysis (arcprize.org/blog/arc-prize-2025-results-analysis)
