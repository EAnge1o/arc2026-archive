#!/usr/bin/env python
"""Compare two AGI-3 arms on the games they *both* actually played.

The offline runs are confounded by the model load: a bigger context window
makes vLLM's startup much slower, which eats the wall clock and starves later
games of a turn. Comparing the mean over all 25 games then measures "who
loaded faster", not "who plays better".

This script restricts the comparison to the games that both arms played with at
least one action, and reports the paired per-game delta (the same paired
comparison the duck harness's ``significance.py`` does).

    python tools/compare_arms.py runs/live16_parsed/stdout.txt runs/live_c1d_parsed/stdout.txt
"""

from __future__ import annotations

import pathlib
import re
import sys

ROW = re.compile(
    r"([a-z0-9]{4}-[a-z0-9]{8}): score=([0-9.]+), levels=([0-9.]+)/(\d+), "
    r"actions=(\d+), tokens=(\d+)"
)


def parse(path: pathlib.Path) -> dict[str, tuple[float, float, int, int]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    out: dict[str, tuple[float, float, int, int]] = {}
    for g, s, lv, _tot, a, tk in ROW.findall(text):
        out[g] = (float(s), float(lv), int(a), int(tk))
    return out


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    a_path = pathlib.Path(sys.argv[1])
    b_path = pathlib.Path(sys.argv[2])
    A = parse(a_path)
    B = parse(b_path)
    print(f"A = {a_path.name}: {len(A)} games")
    print(f"B = {b_path.name}: {len(B)} games")

    played = {g for g, v in A.items() if v[2] > 0} & {g for g, v in B.items() if v[2] > 0}
    print(f"\ngames played by BOTH (>=1 action): {len(played)}")
    if not played:
        print("no common played games -- the arms are not comparable")
        return 1

    a_scores = [A[g][0] for g in played]
    b_scores = [B[g][0] for g in played]
    a_mean = sum(a_scores) / len(a_scores)
    b_mean = sum(b_scores) / len(b_scores)
    print(f"  A mean on common games : {a_mean:.4f}  ({sum(a_scores):.2f} total)")
    print(f"  B mean on common games : {b_mean:.4f}  ({sum(b_scores):.2f} total)")
    print(f"  delta (B - A)          : {b_mean - a_mean:+.4f}  "
          f"({'B better' if b_mean > a_mean else 'A better' if b_mean < a_mean else 'tie'})")

    wins = sum(1 for g in played if B[g][0] > A[g][0])
    losses = sum(1 for g in played if B[g][0] < A[g][0])
    ties = len(played) - wins - losses
    print(f"  paired per-game: B wins {wins}, loses {losses}, ties {ties}")

    a_act = sum(A[g][2] for g in played) / len(played)
    b_act = sum(B[g][2] for g in played) / len(played)
    a_tok = sum(A[g][3] for g in played) / len(played)
    b_tok = sum(B[g][3] for g in played) / len(played)
    print(f"  avg actions/game : A {a_act:.1f}  B {b_act:.1f}")
    print(f"  avg tokens/game  : A {a_tok:.0f}  B {b_tok:.0f}")

    print("\n  per game (A -> B):")
    for g in sorted(played, key=lambda g: -A[g][0]):
        flag = ""
        if B[g][0] > A[g][0]:
            flag = "  <-- B better"
        elif B[g][0] < A[g][0]:
            flag = "  <-- A better"
        print(f"    {g}: {A[g][0]:6.2f} -> {B[g][0]:6.2f}   "
              f"acts {A[g][2]:3d}->{B[g][2]:3d}  tok {A[g][3]:6d}->{B[g][3]:6d}{flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
