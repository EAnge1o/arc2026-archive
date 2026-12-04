import json
import re
import sys

GUARD = (
    "\n"
    "# Mount race guard: /kaggle/input materializes asynchronously; wait up to\n"
    "# 5 minutes for the competition data to appear before giving up.\n"
    "_mount_deadline = time.time() + 300.0\n"
    'while not (wheelhouse.is_dir() and any(wheelhouse.glob("*.whl"))):\n'
    '    print(f"[{time.time() - NOTEBOOK_START_EPOCH:6.1f}s] competition input not '
    'materialized yet; waiting: {wheelhouse}", flush=True)\n'
    "    if time.time() >= _mount_deadline:\n"
    "        break\n"
    "    time.sleep(5.0)\n"
    "if wheelhouse.exists():"
)

pat = re.compile(r'(wheelhouse = Path\([^\n]*\n)if wheelhouse\.exists\(\):')

for path in sys.argv[1:]:
    with open(path, encoding="utf-8-sig") as f:
        nb = json.load(f)
    src = "".join(nb["cells"][2]["source"])
    if pat.search(src) is None:
        if "_mount_deadline" in src:
            print(path + ": already patched")
            continue
        raise AssertionError(path + ": pattern not found")
    src = pat.sub(lambda m: m.group(1) + GUARD, src, count=1)
    nb["cells"][2]["source"] = src.splitlines(keepends=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(path + ": PATCHED")
