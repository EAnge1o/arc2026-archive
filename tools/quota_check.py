#!/usr/bin/env python
"""Print Kaggle GPU quota as a `used|total|refresh` line for the watcher.

    python tools/quota_check.py
"""
import json
import sys

sys.path.insert(0, "tools")
from kaggle_mcp import call  # noqa: E402

q = json.loads(call("get_accelerator_quota", {})["result"]["content"][0]["text"])
g = q["gpu_quota"]
used = int(round(float(str(g["time_used"]).rstrip("s"))))
total = int(str(g["total_time_allowed"]).rstrip("s"))
print(f"{used}|{total}|{q.get('quota_refresh_time', '')}")
