#!/usr/bin/env python
"""Extract the *final* per-game numbers from a TAAF AGI-3 log.

The log stream contains two kinds of per-game lines and they must not be
confused:

*  ``game slug-8hex: score=..., actions=...``  -- periodic progress rows for
   games that are *still playing*; the numbers only grow and can be hours old
   by the time a log snapshot is taken.
*  ``[finished] game slug-8hex state=... score=... actions=... tokens=...`` --
   the per-game grand total, written once, when the game is given up.

Scores compared between runs must come from ``[finished]`` rows (the progress
rows of the loser of a race look artificially small).

    python tools/parse_finished.py runs/<dir>/stdout.txt [--json out.json]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re

FINISHED = re.compile(
    r"\[finished\]\s+(?P<game>[a-z0-9]{4}-[a-z0-9]{8})\s+"
    r"state=(?P<state>\S+)\s+level=(?P<level>[\d.]+)/(?P<levels>\d+)\s+"
    r"score=(?P<score>[\d.]+)\s+actions=(?P<actions>\d+)\s+tokens=(?P<tokens>\d+)"
)


def read(path: pathlib.Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="replace")
    rows = [m.groupdict() for m in FINISHED.finditer(text)]
    # keep the LAST row per game (a game cannot finish twice, but a retried
    # kernel run appends its rows to the same stream)
    last: dict[str, dict] = {}
    for row in rows:
        last[row["game"]] = row
    return list(last.values())


def summarise(path: pathlib.Path) -> dict:
    rows = read(path)
    scores = [float(r["score"]) for r in rows]
    return {
        "log": str(path),
        "games": len(rows),
        "mean": sum(scores) / len(scores) if scores else 0.0,
        "nonzero": sum(1 for s in scores if s > 0),
        "actions": sum(int(r["actions"]) for r in rows),
        "tokens": sum(int(r["tokens"]) for r in rows),
        "zero_action": sum(1 for r in rows if int(r["actions"]) == 0),
        "states": {k: sum(1 for r in rows if r["state"] == k) for k in sorted({r["state"] for r in rows})},
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+", type=pathlib.Path)
    ap.add_argument("--json", type=pathlib.Path)
    args = ap.parse_args()

    payload = []
    for log in args.logs:
        s = summarise(log)
        print(
            f"{log}: games={s['games']} mean={s['mean']:.4f} nonzero={s['nonzero']} "
            f"actions={s['actions']} tokens={s['tokens']} zero_action={s['zero_action']} "
            f"states={s['states']}"
        )
        for r in sorted(s["rows"], key=lambda r: -float(r["score"])):
            if float(r["score"]) > 0:
                print(
                    f"    {r['game']}: score={r['score']} levels={r['level']}/{r['levels']} "
                    f"state={r['state']} actions={r['actions']} tokens={r['tokens']}"
                )
        payload.append({k: v for k, v in s.items() if k != "rows"})
    if args.json:
        args.json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
