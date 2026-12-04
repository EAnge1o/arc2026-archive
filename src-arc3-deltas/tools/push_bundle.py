#!/usr/bin/env python
"""Build and push the ARC-AGI-3 Kaggle bundle with the v3 serving stack.

Why a custom pusher
-------------------
TAAF's own Kaggle deployer writes the bundle and pushes it in one step, which
gives us no place to change two things we *must* change:

1. **The serving stack.** The AGI-3 image now runs **Python 3.13**, but the
   public ``arc3-vllm-h100-wheelhouse-v3`` wheelhouse is **cp312-only** ->
   ``pip install`` rejects every compiled wheel (verified: our B1 run died on
   ``No matching distribution found for aiohttp==3.13.5``).
   The fix is the v3 serving stack: a **relocatable runtime that carries its own
   CPython 3.12** plus the Qwen3.8-Flash-Next NVFP4 model mounted as a Kaggle
   *Model*. That is Python-version independent by construction.

2. **``model_sources``.** Kaggle Models are attached with
   ``model_sources: ["owner/model/framework/instance/version"]``, which TAAF's
   bundle writer hardcodes to ``[]``.

The serving files are copied **verbatim** -- ``serving_setup.py`` verifies its
own SHA256 against ``SOURCE_IDENTITY.json``, so it must not be edited. The
identity check pins only the serving setup, the runtime manifest and the model
manifest, **not** ``src/``, so our own agent code can live in the same bundle.

    python src/arc3/tools/push_bundle.py --base <taaf-bundle> --serving <asset-dir> --push
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[3]
ARC3 = REPO / "src" / "arc3"

#: The relocatable vLLM runtime (carries its own CPython 3.12).
RUNTIME_DATASET = "keithtyser/qwen38-flash-next-vllm-nvfp4-runtime-v1"
#: The relocatable CPython 3.12.14 used to run the pinned serving setup on the
#: Python 3.13 notebook image (the runtime refuses to run under 3.13).
CPYTHON312_DATASET = "destinyfire1/arc3-cpython312-runtime"
#: The Qwen3.8-Flash-Next NVFP4 checkpoint, attached as a Kaggle *Model*.
MODEL_SOURCE = "keithtyser/qwen3-8-flash-next-nvfp4/pytorch/radixark-modelopt-fp4/1"
#: The offline cp312 wheelhouse (duck recipe).
WHEELHOUSE_DATASET = "driessmit1/arc3-vllm-h100-wheelhouse-v3"
#: The 27 GB FP8 checkpoint (duck recipe). Loads in minutes; the 126 GiB NVFP4
#: one needs ~93 min over NFS and blows the pinned 1500 s server-ready timeout.
DUCK_MODEL_DATASET = "driessmit1/vrfai-qwen3-6-27b-fp8-hf-snapshot"

#: Files copied verbatim from the serving bundle.
SERVING_FILES = (
    "serving_setup.py",
    "serving_teardown.py",
    "vllm_server_watchdog.py",
    "SOURCE_IDENTITY.json",
)
SERVING_DIRS = ("vllm-patches",)

#: The notebook/agent stay on the image Python (3.13); only the model server
#: moves to 3.12. The bootstrap re-execs the target script under 3.12.
SETUP_COMMANDS = ['"$PYTHON" "$TAAF_KAGGLE_BUNDLE_DIR/serve_with_py312.py" serving_setup.py']
TEARDOWN_COMMANDS = ['"$PYTHON" "$TAAF_KAGGLE_BUNDLE_DIR/serving_teardown.py"']

#: The duck recipe: our own serving script, no server-ready timeout, 27 GB model.
DUCK_SETUP_COMMANDS = ['"$PYTHON" "$TAAF_KAGGLE_BUNDLE_DIR/serve_with_py312.py" duck_setup.py']
DUCK_TEARDOWN_COMMANDS = ['"$PYTHON" "$TAAF_KAGGLE_BUNDLE_DIR/duck_teardown.py"']


def apply_serving_overlay(
    base: pathlib.Path,
    serving: pathlib.Path,
    stack: str,
    args_max_model_len: int = 65_536,
    kv_cache_dtype: str = "",
    analyzer_context_window: int | None = None,
) -> list[str]:
    """Copy the serving stack into a TAAF-generated bundle.

    ``stack="v3"``   the pinned v3 serving stack (Qwen3.8-Flash-Next NVFP4).
    ``stack="duck"`` the duck's own recipe (cp312 wheelhouse + 27 GB FP8 model).
    """
    copied: list[str] = []
    target = base / "source-dataset"

    if stack == "v3":
        for name in SERVING_FILES:
            src = serving / name
            if not src.is_file():
                raise SystemExit(f"serving file missing: {src}")
            shutil.copy2(src, target / name)
            copied.append(name)
        for name in SERVING_DIRS:
            src = serving / name
            if not src.is_dir():
                raise SystemExit(f"serving dir missing: {src}")
            dst = target / name
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            copied.append(name + "/")
        setup, teardown = SETUP_COMMANDS, TEARDOWN_COMMANDS
    elif stack == "duck":
        sys.path.insert(0, str(ARC3 / "tools"))
        from gen_duck_setup import render  # noqa: PLC0415

        (target / "duck_setup.py").write_text(
            render(
                max_model_len=args_max_model_len,
                kv_cache_dtype=kv_cache_dtype,
                analyzer_context_window=analyzer_context_window,
            ),
            encoding="utf-8",
        )
        from inference.framework.kaggle import _DUCK_VLLM_TEARDOWN_SCRIPT  # noqa: PLC0415

        (target / "duck_teardown.py").write_text(
            _DUCK_VLLM_TEARDOWN_SCRIPT, encoding="utf-8"
        )
        copied += ["duck_setup.py", "duck_teardown.py"]
        setup, teardown = DUCK_SETUP_COMMANDS, DUCK_TEARDOWN_COMMANDS
    else:
        raise SystemExit(f"unknown serving stack: {stack}")

    # Our own 3.12 bootstrap (not hash-pinned, we own it).
    shutil.copy2(ARC3 / "kaggle" / "serve_with_py312.py", target / "serve_with_py312.py")
    shutil.copy2(ARC3 / "kaggle" / "heartbeat.py", target / "heartbeat.py")
    copied += ["serve_with_py312.py", "heartbeat.py"]
    (target / "setup_commands.json").write_text(
        json.dumps(setup, indent=2) + "\n", encoding="utf-8"
    )
    (target / "teardown_commands.json").write_text(
        json.dumps(teardown, indent=2) + "\n", encoding="utf-8"
    )
    copied += ["setup_commands.json (replaced)", "teardown_commands.json (replaced)"]

    # The bundle's pickles were written on this (Windows) machine, so they hold
    # WindowsPath objects that the Linux notebook cannot unpickle.
    sys.path.insert(0, str(ARC3 / "tools"))
    from posix_pickles import sanitize  # noqa: PLC0415

    for name in ("deploy_target.pkl", "benchmark_initial.pkl"):
        p = target / name
        if p.is_file() and sanitize(p):
            copied.append(f"{name} (rewritten to POSIX paths)")
    return copied


def write_kernel_metadata(
    base: pathlib.Path, source_dataset: str, accelerator: str, stack: str
) -> pathlib.Path:
    meta_path = base / "kernel" / "kernel-metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if stack == "v3":
        meta["dataset_sources"] = [source_dataset, RUNTIME_DATASET, CPYTHON312_DATASET]
        meta["model_sources"] = [MODEL_SOURCE]
    else:
        meta["dataset_sources"] = [
            source_dataset,
            WHEELHOUSE_DATASET,
            DUCK_MODEL_DATASET,
            CPYTHON312_DATASET,
        ]
        meta["model_sources"] = []
    meta["machine_shape"] = accelerator
    meta["enable_internet"] = False
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta_path


def upload_dataset(folder: pathlib.Path, dataset_id: str) -> None:
    sys.path.insert(0, str(REPO / "tools"))
    from kaggle_upload import patch_uploads  # noqa: PLC0415

    patch_uploads()
    import importlib  # noqa: PLC0415

    kae = importlib.import_module("kaggle.api.kaggle_api_extended")
    api = kae.KaggleApi()
    api.authenticate()
    meta_path = folder / "dataset-metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["id"] = dataset_id
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"[dataset] creating {dataset_id} from {folder}", flush=True)
    # `dataset_create_new` on an existing id silently no-ops (exit 0, no new
    # version), so check first and publish a version instead.
    try:
        api.dataset_view(dataset_id)
        exists = True
    except Exception:  # noqa: BLE001
        exists = False
    if exists:
        print("[dataset] exists -> publishing a new version", flush=True)
        api.dataset_create_version(
            str(folder),
            version_notes=f"ARC2026 bundle v3 ({time.strftime('%Y-%m-%d %H:%M')})",
            dir_mode="zip",
            convert_to_csv=False,
        )
    else:
        api.dataset_create_new(str(folder), public=False, dir_mode="zip", convert_to_csv=False)
    print("[dataset] done", flush=True)


def push_kernel(base: pathlib.Path) -> None:
    cmd = ["kaggle", "kernels", "push", "-p", str(base / "kernel")]
    print(f"[kernel] {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, check=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=pathlib.Path, required=True, help="TAAF-generated bundle dir")
    ap.add_argument(
        "--serving",
        type=pathlib.Path,
        default=REPO / "data" / "assets" / "agi3-taaf-bundle-v3",
        help="bundle carrying the v3 serving stack",
    )
    ap.add_argument("--dataset-id", default="flagg111/arc2026-taaf-source")
    ap.add_argument("--accelerator", default="NvidiaRtxPro6000")
    ap.add_argument(
        "--stack",
        choices=["v3", "duck"],
        default="duck",
        help=(
            "v3 = pinned Qwen3.8-Flash-Next NVFP4 serving stack (needs the 126 GiB "
            "model to load over NFS, which exceeds its own 1500 s server-ready timeout); "
            "duck = our own recipe, cp312 wheelhouse + 27 GB FP8 model"
        ),
    )
    ap.add_argument("--max-model-len", type=int, default=65_536)
    ap.add_argument(
        "--analyzer-context-window",
        type=int,
        default=0,
        help="the agent's prompt budget; defaults to --max-model-len. The setup "
        "script writes this into setup_env, which is what the agent actually "
        "uses -- so it must be set here, not only in the JSON config.",
    )
    ap.add_argument(
        "--config",
        type=pathlib.Path,
        default=None,
        help="read shared.context_window from here when --analyzer-context-window "
        "is not given",
    )
    ap.add_argument(
        "--kv-cache-dtype",
        default="",
        help="e.g. fp8 -- halves the KV cache per token, which is what makes a "
        "long context affordable on a single GPU",
    )
    ap.add_argument("--upload-dataset", action="store_true")
    ap.add_argument("--push", action="store_true")
    args = ap.parse_args()

    analyzer_ctx = args.analyzer_context_window or None
    if analyzer_ctx is None and args.config:
        cfg = json.loads(args.config.read_text(encoding="utf-8"))
        analyzer_ctx = int(cfg.get("shared", {}).get("context_window", 0)) or None
    copied = apply_serving_overlay(
        args.base,
        args.serving,
        args.stack,
        args.max_model_len,
        args.kv_cache_dtype,
        analyzer_ctx,
    )
    print(f"[overlay] stack={args.stack} copied: {copied}")
    meta_path = write_kernel_metadata(args.base, args.dataset_id, args.accelerator, args.stack)
    print(f"[metadata] {meta_path}")
    print(json.dumps(json.loads(meta_path.read_text(encoding="utf-8")), indent=2))

    if args.upload_dataset:
        upload_dataset(args.base / "source-dataset", args.dataset_id)
    if args.push:
        push_kernel(args.base)
    if not (args.upload_dataset or args.push):
        print("\n[dry] overlay + metadata written; pass --upload-dataset / --push to act")
    return 0


if __name__ == "__main__":
    sys.exit(main())
