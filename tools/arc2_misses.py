#!/usr/bin/env python
"""Classify the ARC-AGI-2 tasks where our DSL *fires* but the test is wrong.

The gap profiler said coverage is the bottleneck, but the fired-but-wrong
bucket is the one where a better *parameter* (colour map, rank order ...)
could flip the answer. For every wrong first-guess this reports, per family:

  same_shape   -- the prediction has the truth's shape (likely a param error)
  palette_only -- same shape AND same colour histogram (pure recolour error)
  n_cells_off  -- how many cells differ (0 = palette-only)

    python tools/arc2_misses.py --split dev
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools"))

from arc2 import grid as G  # noqa: E402
from arc2 import objects as O  # noqa: E402
from arc2 import solver as S  # noqa: E402
from eval_arc2 import build_splits  # noqa: E402


def describe(pred: G.Grid, truth: G.Grid) -> dict:
    ps, ts = (len(pred), len(pred[0])), (len(truth), len(truth[0]))
    same_shape = ps == ts
    same_hist = same_shape and sorted(
        O.color_counts(pred).values()
    ) == sorted(O.color_counts(truth).values())
    off = 0
    if same_shape:
        for pr, tr in zip(pred, truth):
            for a, b in zip(pr, tr):
                if a != b:
                    off += 1
    return {
        "same_shape": same_shape,
        "palette_only": same_hist,
        "n_cells_off": off,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()

    splits = build_splits()
    tasks = splits[args.split]
    per_family = defaultdict(Counter)

    for task in tasks:
        hyps = S.find_hypotheses(task)
        if not hyps:
            continue
        preds = S.solve(task, max_attempts=2)
        for i, want in enumerate(task.test_outputs):
            first = preds[i][0] if i < len(preds) and preds[i] else None
            if first is not None and G.eq(first, want):
                continue
            fam = hyps[0].family if hyps else "?"
            info = (
                describe(first, want)
                if first is not None
                else {"no_pred": True}
            )
            c = per_family[fam]
            c["outputs"] += 1
            if info.get("no_pred"):
                c["no_prediction"] += 1
                continue
            if info["same_shape"]:
                c["same_shape"] += 1
                if info["palette_only"]:
                    c["palette_only"] += 1
                elif info["n_cells_off"] <= 5:
                    c[f"off<={info['n_cells_off']}"] += 1

    total = Counter()
    for fam, c in per_family.items():
        print(f"\n--- family {fam} ({c['outputs']} wrong test outputs) ---")
        for k, v in sorted(c.items(), key=lambda kv: -kv[1]):
            if k != "outputs":
                print(f"  {k:16} {v:4} ({100 * v / c['outputs']:.0f}%)")
        total.update(c)
    print(f"\n=== all families: {total['outputs']} outputs fired but wrong ===")
    for k, v in sorted(total.items(), key=lambda kv: -kv[1]):
        if k != "outputs":
            print(f"  {k:16} {v:4}")
    if args.json:
        args.json.write_text(
            json.dumps({f: dict(c) for f, c in per_family.items()}, indent=2),
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
