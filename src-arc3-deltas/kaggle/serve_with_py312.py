#!/usr/bin/env python
"""Re-exec the pinned serving setup under CPython 3.12.

Why
---
The ARC-AGI-3 notebook image now runs **Python 3.13**, but the pinned vLLM
runtime is built for **CPython 3.12** and refuses to run otherwise:

    The pinned vLLM runtime requires CPython 3.12, found cpython 3.13.

The runtime itself ships a 3.12 interpreter, but it only exists *after*
``serving_setup.py`` extracts the runtime -- and ``serving_setup.py`` is
SHA256-pinned by ``SOURCE_IDENTITY.json``, so it cannot be edited to skip its
own check.

So we run it under a 3.12 interpreter from outside:

1. probe the image for an existing 3.12 (``/usr/bin/python3.12`` and friends);
2. otherwise use the relocatable CPython 3.12.14 ``install_only`` archive from
   the ``destinyfire1/arc3-cpython312-runtime`` dataset, verifying the
   SHA256 of the reassembled archive before extracting it;
3. ``os.execv`` into ``serving_setup.py`` with that interpreter.

The notebook and the ARC agent keep running under the image's own Python
(3.13) -- only the model server moves to 3.12, which is all that needs it.

The archive hash below is the one we audited locally from the downloaded
parts; it is the SHA256 of the seven ``cpython-3.12.14-part-*.bin`` files
concatenated in filename order.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

RUNTIME_DATASET = "destinyfire1/arc3-cpython312-runtime"
PART_GLOB = "cpython-3.12.14-part-*.bin"
ARCHIVE_SHA256 = "3297691ae34f75fed81ac424e040145fccb0bafe8e581cd5cadbddfa1c0766c0"
EXTRACT_DIR = Path("/kaggle/working/cpython312")

#: Interpreters to try in the image before falling back to the dataset.
IMAGE_CANDIDATES = (
    "/usr/bin/python3.12",
    "/usr/local/bin/python3.12",
    "/opt/conda/bin/python3.12",
    "/opt/python/cp312-cp312/bin/python3.12",
    "/usr/bin/python3",
    "/usr/local/bin/python3",
)


def is_py312(exe: str | Path) -> bool:
    try:
        out = subprocess.run(
            [str(exe), "-c", "import sys; print('%d.%d' % sys.version_info[:2])"],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except Exception:  # noqa: BLE001
        return False
    return out.returncode == 0 and out.stdout.strip() == "3.12"


def has_pip(exe: str | Path) -> bool:
    """The image's /usr/bin/python3.12 is a bare interpreter with no pip.

    The duck recipe installs its cp312 wheelhouse with ``python -m pip``, so it
    needs an interpreter that actually has pip -- which the relocatable
    python-build-standalone archive does (pip 25.0.1 is bundled).
    """
    try:
        out = subprocess.run(
            [str(exe), "-m", "pip", "--version"],
            capture_output=True,
            text=True,
            timeout=120,
        )
    except Exception:  # noqa: BLE001
        return False
    return out.returncode == 0


def input_paths() -> dict[str, str]:
    raw = os.environ.get("TAAF_KAGGLE_INPUT_PATHS", "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}


def find_parts_dir() -> Path | None:
    mapped = input_paths().get(RUNTIME_DATASET)
    candidates = [
        Path(mapped) if mapped else None,
        Path("/kaggle/input") / RUNTIME_DATASET.split("/", 1)[1],
        Path("/kaggle/input/datasets") / RUNTIME_DATASET,
    ]
    for candidate in candidates:
        if candidate is None:
            continue
        if candidate.is_dir() and any(candidate.glob(PART_GLOB)):
            return candidate
    return None


def extract_runtime(parts_dir: Path) -> Path | None:
    parts = sorted(parts_dir.glob(PART_GLOB))
    if not parts:
        print(f"[py312] no {PART_GLOB} under {parts_dir}", flush=True)
        return None
    archive = EXTRACT_DIR.parent / "cpython312.tar.gz"
    EXTRACT_DIR.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    with archive.open("wb") as out:
        for part in parts:
            data = part.read_bytes()
            digest.update(data)
            out.write(data)
    actual = digest.hexdigest()
    if actual != ARCHIVE_SHA256:
        print(f"[py312] archive sha256 mismatch: {actual} != {ARCHIVE_SHA256}", flush=True)
        archive.unlink(missing_ok=True)
        return None
    print(f"[py312] archive verified ({len(parts)} parts, {archive.stat().st_size} bytes)", flush=True)
    if EXTRACT_DIR.exists():
        shutil.rmtree(EXTRACT_DIR, ignore_errors=True)
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tf:
        tf.extractall(EXTRACT_DIR)
    archive.unlink(missing_ok=True)
    for candidate in (EXTRACT_DIR / "python" / "bin" / "python3.12", EXTRACT_DIR / "bin" / "python3.12"):
        if candidate.is_file():
            return candidate
    return None


def find_python312() -> str | None:
    """Pick a CPython 3.12 interpreter.

    Preference order:
      1. the relocatable python-build-standalone runtime (it bundles pip),
      2. an interpreter already in the image.

    An image interpreter is only accepted when it has pip, because the duck
    recipe installs its wheelhouse with ``python -m pip`` and the image's
    ``/usr/bin/python3.12`` has none.
    """
    candidates: list[tuple[str, Path]] = []
    parts_dir = find_parts_dir()
    if parts_dir is not None:
        print(f"[py312] extracting relocatable runtime from {parts_dir}", flush=True)
        exe = extract_runtime(parts_dir)
        if exe is not None:
            exe.chmod(0o755)
            candidates.append(("relocatable runtime", exe))
    for name in IMAGE_CANDIDATES:
        path = Path(name)
        if path.is_file():
            candidates.append((f"image {name}", path))

    fallback: str | None = None
    for label, path in candidates:
        if not is_py312(path):
            print(f"[py312] {label} is not CPython 3.12; skipped", flush=True)
            continue
        if has_pip(path):
            print(f"[py312] using {label}: {path} (has pip)", flush=True)
            return str(path)
        print(f"[py312] {label} has no pip; deprioritised", flush=True)
        if fallback is None:
            fallback = str(path)
    if fallback is not None:
        print(f"[py312] falling back to {fallback} (no pip anywhere)", flush=True)
    else:
        print(f"[py312] {RUNTIME_DATASET} not attached and no image 3.12 found", flush=True)
    return fallback


def main() -> int:
    bundle = os.environ.get("TAAF_KAGGLE_BUNDLE_DIR", "").strip()
    if not bundle:
        print("[py312] TAAF_KAGGLE_BUNDLE_DIR is unset", flush=True)
        return 2
    # Which script to run under 3.12. Default is the pinned v3 serving setup;
    # the duck recipe is the alternative (see tools/push_bundle.py).
    target_name = sys.argv[1] if len(sys.argv) > 1 else "serving_setup.py"
    serving = Path(bundle) / target_name
    if not serving.is_file():
        print(f"[py312] missing {serving}", flush=True)
        return 2

    exe = find_python312()
    if exe is None:
        print("[py312] no CPython 3.12 available; cannot satisfy the pinned runtime", flush=True)
        return 3

    # Start the competition-gateway heartbeat *before* the long model load.
    # It is forked into its own process because os.execv below replaces this
    # process (and any thread with it). See heartbeat.py for the why.
    try:
        import heartbeat

        heartbeat.spawn()
    except Exception as exc:  # noqa: BLE001
        print(f"[py312] heartbeat could not start ({type(exc).__name__}: {exc})", flush=True)

    os.environ["TAAF_PYTHON312"] = exe
    print(f"[py312] exec {exe} {serving}", flush=True)
    sys.stdout.flush()
    sys.stderr.flush()
    os.execv(exe, [exe, str(serving)])
    return 0  # unreachable


if __name__ == "__main__":
    sys.exit(main())
