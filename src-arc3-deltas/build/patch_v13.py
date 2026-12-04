"""v13 patch on the fork: (1) SERVER_STARTUP_TIMEOUT 12m -> 60m (753007 one-line fix),
(2) cell 16 offline ultra-light (25 streams x 10 min) so the push session fits the
remaining 0.7h GPU quota, (3) cell 20: always write submission.parquet in a finally."""
import json, re

NB = r"C:\arc2026\work\v6\franzen_fork\arc-agi-3-milestone-2-solution.ipynb"
nb = json.load(open(NB, encoding="utf-8"))

# ---- 1. cell 4 timeout ---------------------------------------------------
c4 = "".join(nb["cells"][4].get("source", []))
assert "SERVER_STARTUP_TIMEOUT = 12 * 60" in c4
c4 = c4.replace("SERVER_STARTUP_TIMEOUT = 12 * 60",
                "SERVER_STARTUP_TIMEOUT = 60 * 60  # ARC2026 v13: KB 753007 one-line fix (12m deadline no longer covers Flash-Next load)")
nb["cells"][4]["source"] = c4.splitlines(keepends=True)
print("1. startup timeout patched")

# ---- 2. cell 16 offline ultra-light ---------------------------------------
new_else = (
    "else:\n"
    "    # ARC2026 v13: ultra-light offline shape so the push session finishes inside\n"
    "    # the remaining GPU quota (~0.7h). Scores here are not used -- the push run\n"
    "    # only needs to COMPLETE and write submission.parquet. TRUE_SUBMISSION keeps\n"
    "    # Franzen's original shape (priority scheduling, 120 streams, 532 min/run).\n"
    "    bm.solver.concurrency = 25\n"
    "    bm.solver.max_runtime_s_per_game = 10*60\n"
    "    bm.solver.analyzer_timeout = 180.0\n"
    "    bm.solver.max_actions_per_game = None\n"
    "    bm.solver.save_request_logs = True\n"
    "    bm.n_passes = 1\n"
    "    bm.game_weights = None\n"
    "\n"
    "# show config\n"
    "print('benchmark.solver:', bm.solver)\n"
)
c16 = "".join(nb["cells"][16].get("source", []))
c16 = c16[: c16.index("else:")] + new_else
nb["cells"][16]["source"] = c16.splitlines(keepends=True)
print("2. cell 16 patched")

# ---- 3. cell 20 try/finally parquet ----------------------------------------
c20 = "".join(nb["cells"][20].get("source", []))
old_block = """# Play the benchmark; teardown commands run even if the run raises.
await bm.run(soft_end_time=soft_end, runtime_environment=target, minimal_diagnostics=TRUE_SUBMISSION)
if not TRUE_SUBMISSION:
    # An offline run isn't scored, but Kaggle still expects a submission.parquet output.
    import pandas as pd

    pd.DataFrame(
        [["1_0", "1", True, 1]],
        columns=["row_id", "game_id", "end_of_game", "score"],
    ).to_parquet(WORKING_DIR / "submission.parquet", index=False)"""
new_block = """# Play the benchmark; teardown commands run even if the run raises.
# ARC2026 v13: wrap in try/finally so an offline push run ALWAYS leaves a
# submission.parquet behind (a COMPLETE version with a parquet is what the
# submit API requires; scoring happens in the rerun, not here).
try:
    await bm.run(soft_end_time=soft_end, runtime_environment=target, minimal_diagnostics=TRUE_SUBMISSION)
finally:
    if not TRUE_SUBMISSION:
        import pandas as pd

        pd.DataFrame(
            [["1_0", "1", True, 1]],
            columns=["row_id", "game_id", "end_of_game", "score"],
        ).to_parquet(WORKING_DIR / "submission.parquet", index=False)
    print("v13: submission.parquet guarded", flush=True)"""
assert old_block in c20
c20 = c20.replace(old_block, new_block, 1)
nb["cells"][20]["source"] = c20.splitlines(keepends=True)
print("3. cell 20 patched")

json.dump(nb, open(NB, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
open(NB, "a", encoding="utf-8").write("\n")

import nbformat
nbformat.read(NB, as_version=4)
print("nbformat OK")