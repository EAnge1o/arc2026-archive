#!/usr/bin/env python
"""Local ARC-AGI-3 smoke test — A0 + A1, zero Kaggle quota.

Purpose: prove the whole game-execution pipeline works *before* spending a
Kaggle GPU run on it. It exercises the same code path the submission uses:

    TAAF Benchmark -> GameAPI -> local competition-Arcade simulator
                   -> 110 competition-shaped game entries (25 official x clones)
                   -> solver -> scoring -> run artifacts

Two modes:

  --mode games    the 25 official games once (fast sanity check)
  --mode arcade   the submission-shaped 110-entry competition arcade simulator

The default solver is TAAF's ``SolverRandom`` (no LLM, CPU only). Point
``--solver`` at the duck agent once a local model server is available.

    python src/arc3/tools/local_smoke.py --mode arcade --max-actions 40
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[3]
DEFAULT_ENVIRONMENTS = REPO / "data" / "arc3" / "environment_files"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["games", "arcade"], default="arcade")
    ap.add_argument("--environments-dir", type=pathlib.Path, default=DEFAULT_ENVIRONMENTS)
    ap.add_argument("--run-dir", type=pathlib.Path, default=REPO / "runs" / "local_smoke")
    ap.add_argument("--max-actions", type=int, default=40)
    ap.add_argument("--delay-move", type=float, default=0.0)
    ap.add_argument("--max-runtime-minutes", type=float, default=10.0)
    ap.add_argument("--solver", default="random", help="random | duck")
    ap.add_argument("--base-url", default=os.environ.get("LOCAL_BASE_URL", ""))
    ap.add_argument("--model", default=os.environ.get("LOCAL_MODEL", ""))
    ap.add_argument("--json", type=pathlib.Path)
    args = ap.parse_args()

    if not args.environments_dir.exists():
        print(f"environments dir missing: {args.environments_dir}")
        return 2
    os.environ["ENVIRONMENTS_DIR"] = str(args.environments_dir)
    # same knob the Kaggle notebook pins
    os.environ["ONLY_RESET_LEVELS"] = "true"

    import taaf.benchmark
    import taaf.competition_arcade
    import taaf.game_api
    import taaf.solver_examples
    import taaf.standard_benchmarks

    solver = taaf.solver_examples.SolverRandom(
        label="solver-random",
        max_actions_per_game=args.max_actions,
        delay_move=args.delay_move,
    )

    # The offline Arcade refuses the "__auto__" sentinel in this build, so the
    # env-files dir must be passed explicitly through the ArcadeSpec.
    spec = taaf.game_api.ArcadeSpec(
        environments_dir=str(args.environments_dir),
        competition_sim=(args.mode == "arcade"),
    )

    if args.mode == "arcade":
        bench = taaf.standard_benchmarks.make_benchmark_kaggle_official_110(
            solver, arcade_spec=spec, competition_clone_ids=True
        )
    else:
        ids = list(taaf.competition_arcade.official_game_ids())
        games = [taaf.game_api.GameAPI(env_name=g, arcade_spec=spec) for g in ids]
        bench = taaf.benchmark.Benchmark(
            label="official_25", games=games, solver=solver, n_passes=1
        )

    args.run_dir.mkdir(parents=True, exist_ok=True)
    bench.job_dir = args.run_dir
    print(f"mode={args.mode} games={len(bench.games)} job_dir={bench.job_dir}")

    t0 = time.time()
    asyncio.run(bench.run())
    elapsed = time.time() - t0

    summary = {
        "mode": args.mode,
        "games": len(bench.games),
        "seconds": round(elapsed, 2),
        "job_dir": str(bench.job_dir),
    }
    scores = _collect_scores(bench)
    if scores:
        summary["scores"] = scores

    print(json.dumps(summary, indent=2, default=str))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return 0


def _collect_scores(bench) -> dict:
    """Pull per-game final scores out of the benchmark's game runs."""
    out: dict[str, float] = {}
    for run in getattr(bench, "game_runs", None) or []:
        game = getattr(run, "game", None)
        gid = getattr(game, "external_game_id", None) or getattr(game, "env_name", None)
        score = getattr(run, "final_score", None)
        if gid is not None and score is not None:
            out[str(gid)] = round(float(score), 6)
    if not out:
        return {}
    vals = list(out.values())
    return {
        "n_scored": len(vals),
        "mean": round(sum(vals) / len(vals), 6),
        "max": max(vals),
        "nonzero": sum(1 for v in vals if v > 0),
        "per_game": out,
    }


if __name__ == "__main__":
    sys.exit(main())
