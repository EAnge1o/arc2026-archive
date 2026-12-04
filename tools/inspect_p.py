#!/usr/bin/env python
"""Inspect a parsed kernel snapshot (runs\\<slug>_p\\stdout.txt) for provenance.

Reports: file size/mtime, count of setup-phase markers (duplicate sessions?),
count of [finished] rows, all nonzero scored games, first/last timeline hints,
and whether RUN_AS_SUBMISSION appears (submission-mode marker).

    python tools/inspect_p.py runs/arc2026-sub-1_p/stdout.txt
"""
import json
import pathlib
import re
import sys

p = pathlib.Path(sys.argv[1])
text = p.read_text(encoding="utf-8", errors="replace")
print(f"file: {p}  bytes={p.stat().st_size}  mtime={p.stat().st_mtime}")

markers = {
    "RUN_AS_SUBMISSION=True": text.count("RUN_AS_SUBMISSION=True"),
    "py312 extracting": text.count("extracting relocatable runtime"),
    "browser.py launched": text.count("browser.py"),
    "[state] rows": len(re.findall(r"^\[state\]", text, re.M)),
    "[finished] rows": len(re.findall(r"^\[finished\]", text, re.M)),
    "gateway mentions": text.count("gateway"),
    "arcengine load": text.count("arcengine") + text.count("Loading model"),
    "server ready": text.count("server ready") + text.count("Uvicorn running"),
}
for k, v in markers.items():
    print(f"  {k}: {v}")

# finished rows: which games and scores
rows = re.findall(
    r"\[finished\]\s+(\S+):\s+score=([0-9.]+)\s+levels=(\d+/\d+)\s+state=(\w+)",
    text,
)
seen = {}
for name, score, levels, state in rows:
    seen[name] = (float(score), levels, state)
print(f"distinct finished games: {len(seen)}")
nonzero = sorted([v for v in seen.items() if v[1][0] > 0], key=lambda x: -x[1][0])
total = sum(v[0][0] for v in seen.values())
print(f"sum over finished: {total:.2f}  mean={total / max(len(seen), 1):.4f}")
for name, (score, levels, state) in nonzero:
    print(f"  {name}: score={score} levels={levels} state={state}")

finished_lines = [ln for ln in text.splitlines() if ln.startswith("[finished]")]
print("first finished line:", (finished_lines[0][:120]) if finished_lines else "(none)")
print("last finished line: ", (finished_lines[-1][:120]) if finished_lines else "(none)")
