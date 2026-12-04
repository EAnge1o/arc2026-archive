#!/usr/bin/env python
"""Local evaluation harness for ARC-AGI-2 (Kaggle competition format).

The competition ships four labelled files plus one unlabelled placeholder:

    arc-agi_training_challenges.json   1000 tasks   + arc-agi_training_solutions.json
    arc-agi_evaluation_challenges.json  120 tasks   + arc-agi_evaluation_solutions.json
    arc-agi_test_challenges.json        240 tasks   (NO labels, no "output" key)

The placeholder is **a subset of the 1000 training tasks** (verified: 240/240
overlap), and the real hidden rerun file has the same shape:
240 tasks / 259 test entries, distribution 223x1 + 15x2 + 2x3.

That gives us a three-way split that mirrors the competition exactly:

    dev    = 760 training tasks  (training minus the placeholder's 240)   -> fit the DSL
    val    = 120 official evaluation tasks (disjoint from training)      -> model selection
    proxy  = 240 placeholder tasks (shape-identical to the hidden set)   -> final sanity check

Usage:
    python tools/eval_arc2.py --split val
    python tools/eval_arc2.py --split all --json evaluations/arc2_baseline.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from arc2 import grid as G  # noqa: E402
from arc2 import solver as S  # noqa: E402

DATA = REPO / "data" / "arc2"


def _load(name: str) -> dict:
    path = DATA / name
    if not path.exists():
        raise SystemExit(
            f"missing {path}. Run tools/kaggle_bootstrap.py --track arc2 first "
            "(needs the competition rules accepted)."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def build_splits() -> dict[str, list[S.Task]]:
    tr_ch = _load("arc-agi_training_challenges.json")
    tr_sol = _load("arc-agi_training_solutions.json")
    ev_ch = _load("arc-agi_evaluation_challenges.json")
    ev_sol = _load("arc-agi_evaluation_solutions.json")
    te_ch = _load("arc-agi_test_challenges.json")

    placeholder_ids = set(te_ch)

    def labelled(challenges: dict, solutions: dict) -> list[S.Task]:
        out = []
        for tid, blob in challenges.items():
            want = solutions.get(tid) or []
            task = S.parse_task(tid, blob)
            if task is None:
                continue
            # the solutions file is the authoritative label (test entries in the
            # challenge file carry no "output")
            task.test_outputs = [w for w in want if G.is_grid(w)]
            out.append(task)
        out.sort(key=lambda t: t.task_id)
        return out

    training = labelled(tr_ch, tr_sol)
    dev = [t for t in training if t.task_id not in placeholder_ids]
    proxy = [t for t in training if t.task_id in placeholder_ids]
    val = labelled(ev_ch, ev_sol)

    return {"dev": dev, "val": val, "proxy": proxy, "train": training}


def evaluate(tasks: list[S.Task], max_attempts: int = 2) -> dict:
    n_outputs = 0
    hit1 = 0
    hit2 = 0
    solved_tasks = 0
    families: Counter[str] = Counter()
    unsolved: list[str] = []
    t0 = time.time()

    for task in tasks:
        truth = task.test_outputs
        preds = S.solve(task, max_attempts=max_attempts)
        task_ok = False
        for i, want in enumerate(truth):
            n_outputs += 1
            guesses = preds[i] if i < len(preds) else []
            if guesses and G.eq(guesses[0], want):
                hit1 += 1
                task_ok = True
            elif len(guesses) > 1 and G.eq(guesses[1], want):
                hit2 += 1
                task_ok = True
        if task_ok:
            solved_tasks += 1
        else:
            unsolved.append(task.task_id)
        hyps = S.find_hypotheses(task)
        families[hyps[0].family if hyps else "NO_HYPOTHESIS"] += 1

    elapsed = time.time() - t0
    return {
        "tasks": len(tasks),
        "outputs": n_outputs,
        "solved_tasks": solved_tasks,
        "pass_at_1_outputs": hit1,
        "pass_at_2_outputs": hit1 + hit2,
        "pass_at_1": round(hit1 / n_outputs, 6) if n_outputs else 0.0,
        "pass_at_2": round((hit1 + hit2) / n_outputs, 6) if n_outputs else 0.0,
        "task_accuracy": round(solved_tasks / len(tasks), 6) if tasks else 0.0,
        "hypothesis_coverage": dict(families.most_common()),
        "unsolved": unsolved,
        "seconds": round(elapsed, 2),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "val", "proxy", "train", "all"], default="all")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    splits = build_splits()
    names = list(splits) if args.split == "all" else [args.split]
    report = {}
    for name in names:
        tasks = splits[name]
        if args.limit:
            tasks = tasks[: args.limit]
        r = evaluate(tasks)
        report[name] = r
        print(
            f"[{name}] tasks={r['tasks']} outputs={r['outputs']} "
            f"pass@1={r['pass_at_1']:.4f} pass@2={r['pass_at_2']:.4f} "
            f"task_acc={r['task_accuracy']:.4f} ({r['seconds']}s)"
        )
        cov = r["hypothesis_coverage"]
        print(f"        hypothesis coverage: {cov}")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nwrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
