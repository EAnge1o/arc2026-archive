#!/usr/bin/env python
"""Snapshot the Kaggle leaderboard for both ARC Prize 2026 tracks.

    python tools/snapshot_lb.py
"""

from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kaggle_mcp import call  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
TRACKS = [
    ("arc-prize-2026-arc-agi-3", "arc3"),
    ("arc-prize-2026-arc-agi-2", "arc2"),
]
RANKS = [0, 1, 2, 4, 9, 19, 49, 99, 199, 499, 999]


def main() -> int:
    out_dir = REPO / "evaluations" / "lb"
    out_dir.mkdir(parents=True, exist_ok=True)
    for slug, track in TRACKS:
        rows: list[dict] = []
        token = None
        while len(rows) < 3200:
            req: dict = {"competitionName": slug, "pageSize": 200}
            if token:
                req["pageToken"] = token
            res = call("get_competition_leaderboard", req)
            data = json.loads(res["result"]["content"][0]["text"])
            rows.extend(data["submissions"])
            token = data.get("next_page_token")
            if not token:
                break
        path = out_dir / f"{track}_public.json"
        path.write_text(json.dumps(rows, indent=1), encoding="utf-8")

        scores = [float(r["score"]) for r in rows if r.get("score") is not None]
        print(f"=== {track}: {len(rows)} rows -> {path.name} ===")
        for i in RANKS:
            if i < len(rows):
                name = str(rows[i].get("team_name", ""))[:26]
                print(f"  rank {i + 1:>5}: {scores[i]:>7.2f}  {name}")
        nonzero = [s for s in scores if s > 0]
        print(f"  teams with a non-zero score: {len(nonzero)} / {len(scores)}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
