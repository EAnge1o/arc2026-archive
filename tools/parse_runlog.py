#!/usr/bin/env python
"""Parse an (SSE) Kaggle kernel log stream, tolerating truncation and the two
frames Kaggle uses.

Frame A (interactive/normal kernels): server-sent events, one JSON per event.
Frame B (competition reruns): one big JSON array of
   {"stream_name": "stdout|stderr", "time": <sec>, "data": "<lines>"},
which curl truncates mid-array when the run is still streaming -- so the
parser never trusts the bracketing and simply extracts every event object.

    python tools/parse_runlog.py <stream.txt> <outdir>
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

EVENT_RE = re.compile(r'\{"stream_name":"(\w+)","time":([0-9.]+),"data":(".*?")\}', re.S)
SSE_RE = re.compile(r'"stream_name"\s*:\s*"(\w+)"[\s\S]{0,80}?"data"\s*:\s*("[\s\S]*?")\s*\}')


def _decode(s: str) -> str:
    try:
        return json.loads(s)
    except Exception:  # noqa: BLE001
        return s[1:-1] if len(s) >= 2 else s


def extract(text: str) -> list[tuple[str, float, str]]:
    out = []
    for m in EVENT_RE.finditer(text):
        out.append((m.group(1), float(m.group(2)), _decode(m.group(3))))
    if out:
        return out
    for m in SSE_RE.finditer(text):
        out.append((m.group(1), 0.0, _decode(m.group(2))))
    return out


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src, outdir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    text = src.read_text(encoding="utf-8", errors="replace")
    events = extract(text)
    stdout_lines: list[str] = []
    stderr_lines: list[str] = []
    for name, _t, data in events:
        (stdout_lines if name == "stdout" else stderr_lines).extend(data.splitlines())
    (outdir / "stdout.txt").write_text("\n".join(stdout_lines) + "\n", encoding="utf-8")
    (outdir / "stderr.txt").write_text("\n".join(stderr_lines) + "\n", encoding="utf-8")
    print(f"stdout: {len(stdout_lines)} lines -> {outdir / 'stdout.txt'}")
    print(f"stderr: {len(stderr_lines)} lines -> {outdir / 'stderr.txt'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
