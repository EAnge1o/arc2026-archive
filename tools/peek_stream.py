#!/usr/bin/env python
"""Show the tail of a rerun JSON log stream (runs\\*_stream.txt).

    python tools/peek_stream.py runs/arc2026-sub-1_stream.txt [count]
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

text = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
print("stream bytes:", len(text))
events = re.findall(
    r'\{"stream_name":("[^"]+"),"time":([0-9.]+),"data":("(?:[^"\\]|\\.)*")\}',
    text,
    re.S,
)
print("events parsed:", len(events))
if not events:
    sys.exit(0)
tail_n = int(sys.argv[2]) if len(sys.argv) > 2 else 16
for name, tt, data in events[-tail_n:]:
    try:
        d = json.loads(data)
    except Exception:  # noqa: BLE001
        d = (data or "")[1:-1]
    for line in str(d).splitlines():
        s = line.strip()
        if s:
            print(f"  [{float(tt):7.1f}s] {name}: {s[:150]}")
