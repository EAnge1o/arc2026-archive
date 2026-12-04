#!/usr/bin/env python
"""Profile the ARC-AGI-2 tasks our DSL cannot solve.

Coverage, not attempt diversity, is the bottleneck: 969/1000 tasks have no
hypothesis at all. This script classifies the unsolved tasks by cheap
structural signals (shape change, colour change, size change, palette
preserved, ...) so the next DSL family can be chosen from a profile instead
of a guess.

    python tools/arc2_gap.py --split train
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from arc2 import grid as G  # noqa: E402
from arc2 import objects as O  # noqa: E402
from arc2 import solver as S  # noqa: E402

sys.path.insert(0, str(REPO / "tools"))
from eval_arc2 import build_splits  # noqa: E402


def signals(task: S.Task) -> list[str]:
    out: list[str] = []
    src, dst = task.train[0][0], task.train[0][1]
    sh_in = (len(src), len(src[0]))
    sh_out = (len(dst), len(dst[0]))
    c_in = set(O.color_counts(src))
    c_out = set(O.color_counts(dst))
    if sh_in == sh_out:
        out.append("same_shape")
    else:
        if sh_out[0] < sh_in[0] and sh_out[1] < sh_in[1]:
            out.append("cropped")
        elif sh_out[0] % sh_in[0] == 0 and sh_out[1] % sh_in[1] == 0:
            out.append("scaled_or_tiled")
        else:
            out.append("reshaped")
    if c_in == c_out:
        out.append("palette_preserved")
    else:
        out.append("palette_changed")
    if len(c_out) < len(c_in):
        out.append("fewer_colors")
    elif len(c_out) > len(c_in):
        out.append("more_colors")
    n_in = len(O.components(src))
    n_out = len(O.components(dst))
    if n_out < n_in:
        out.append("fewer_objects")
    elif n_out > n_in:
        out.append("more_objects")
    if dst == src:
        out.append("identity")
    if all(
        sorted(O.color_counts(s).values()) == sorted(O.color_counts(d).values())
        for s, d in task.train
    ):
        out.append("same_histogram")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="train")
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()

    splits = build_splits()
    tasks = splits[args.split]
    families = Counter()
    signals_all = Counter()
    signals_unsolved = Counter()
    near_miss = Counter()
    n_solved = 0

    for task in tasks:
        for sig in signals(task):
            signals_all[sig] += 1
        truth = task.test_outputs
        hyps = S.find_hypotheses(task)
        preds = S.solve(task, max_attempts=2)
        solved = False
        for i, want in enumerate(truth):
            guesses = preds[i] if i < len(preds) else []
            if any(G.eq(g, want) for g in guesses):
                solved = True
        if solved:
            n_solved += 1
            continue
        if hyps:
            near_miss[hyps[0].family] += 1
        else:
            for sig in signals(task):
                signals_unsolved[sig] += 1

    total = len(tasks)
    print(f"split={args.split}  tasks={total}  solved={n_solved}")
    print(f"\n--- signals across ALL tasks ---")
    for sig, n in signals_all.most_common():
        print(f"  {sig:22} {n:5}  ({100 * n / total:5.1f}%)")
    print(f"\n--- signals among the {total - n_solved} UNSOLVED tasks ---")
    for sig, n in signals_unsolved.most_common():
        print(f"  {sig:22} {n:5}  ({100 * n / (total - n_solved):5.1f}% of unsolved)")
    print(f"\n--- near misses (a hypothesis exists but the test is wrong) ---")
    for fam, n in near_miss.most_common():
        print(f"  {fam:22} {n:5}")
    if args.json:
        args.json.write_text(
            json.dumps(
                {
                    "split": args.split,
                    "tasks": total,
                    "solved": n_solved,
                    "signals_all": dict(signals_all),
                    "signals_unsolved": dict(signals_unsolved),
                    "near_miss_families": dict(near_miss),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
