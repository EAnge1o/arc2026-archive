"""Build v14 = v13 (startup fix + parquet guard) + agent-level budget-awareness:
- temperature 0.7 -> 0.55 (fewer random probes, shorter action sequences)
- runtime prompt injection: explicit quadratic scoring awareness into prompts.py
Copied from franzen_fork into franzen_fork_v14 so v13 stays intact."""
import json, shutil, os

SRC = r"C:\arc2026\work\v6\franzen_fork"
DST = r"C:\arc2026\work\v6\franzen_fork_v14"
if os.path.exists(DST):
    shutil.rmtree(DST)
shutil.copytree(SRC, DST)
NB = os.path.join(DST, "arc-agi-3-milestone-2-solution.ipynb")
nb = json.load(open(NB, encoding="utf-8"))

# ---- 1. temperature -------------------------------------------------------
c4 = "".join(nb["cells"][4].get("source", []))
assert "'LOCAL_ANALYZER_TEMPERATURE': '0.7'" in c4
c4 = c4.replace("'LOCAL_ANALYZER_TEMPERATURE': '0.7'",
                "'LOCAL_ANALYZER_TEMPERATURE': '0.55'  # ARC2026 v14: fewer random probes")
nb["cells"][4]["source"] = c4.splitlines(keepends=True)
print("1. temperature 0.7 -> 0.55")

# ---- 2. prompt injection cell (insert before cell 16) ----------------------
injection = (
    "# ARC2026 v14: inject explicit quadratic-budget awareness into the system prompt.\n"
    "# The harness patch is already applied, so we edit the patched prompts.py in place.\n"
    "PROMPTS_PATH = BUNDLE_DIR / 'src' / 'ARC3-Inference' / 'inference' / 'agent' / 'prompts.py'\n"
    "_prompts_text = PROMPTS_PATH.read_text(encoding='utf-8')\n"
    "_anchor = 'Optimize for the shortest reliable sequence'\n"
    "_budget_note = (\n"
    "    'SCORING IS QUADRATIC IN ACTIONS: finishing a level with 2x the human baseline scores ~25, '\n"
    "    '3x scores ~11, 5x scores ~4 (per level, out of 100). Plan first, observe, then act; '\n"
    "    'every probe must pay for itself. Avoid redundant wandering - if a level stalls after a few '\n"
    "    'actions, re-plan from your world model instead of repeating moves.'\n"
    ")\n"
    "if _anchor in _prompts_text and 'SCORING IS QUADRATIC' not in _prompts_text:\n"
    "    _prompts_text = _prompts_text.replace(_anchor, _budget_note + '\\n' + _anchor, 1)\n"
    "    PROMPTS_PATH.write_text(_prompts_text, encoding='utf-8')\n"
    "    print('v14: budget-awareness injected into prompts.py', flush=True)\n"
    "else:\n"
    "    print(f'v14: prompt injection skipped (anchor={_anchor in _prompts_text}, already={\"SCORING IS QUADRATIC\" in _prompts_text})', flush=True)\n"
)
cell = {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": injection.splitlines(keepends=True)}
nb["cells"].insert(16, cell)
print("2. prompt injection cell inserted at index 16")

json.dump(nb, open(NB, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
open(NB, "a", encoding="utf-8").write("\n")
import nbformat
nbformat.read(NB, as_version=4)
print("v14 nbformat OK")