#!/usr/bin/env python
"""Launch the ARC-AGI-3 duck harness on Kaggle, from a JSON config.

This is a Windows-friendly reimplementation of what the upstream
``ARC3-Inference/Makefile`` does: read ``configs/inference.json`` with
``inference/tools/config_value.py`` semantics, export the analyzer/server env
vars, then call ``inference-taaf-run`` with the right flags.

The upstream Makefile is bash-only, and calling the CLI directly skips its
``export`` block -- which is where the analyzer context window, temperature,
tool budget and multimodal settings actually come from. Reproducing it here
keeps one source of truth: the JSON config.

    python src/arc3/tools/kaggle_launch.py --config src/arc3/configs/inference.arc2026.json --dry-run
    python src/arc3/tools/kaggle_launch.py --config src/arc3/configs/inference.arc2026.json --push

Every run is recorded to ``evaluations/launches.jsonl``.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import time
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parents[3]
ARC3 = REPO / "src" / "arc3"
INFERENCE = ARC3 / "ARC3-Inference"


# ---------------------------------------------------------------------------
# config access (same dotted-path semantics as inference/tools/config_value.py)
# ---------------------------------------------------------------------------
def config_value(config: dict, dotted: str, default: str | None = None) -> str | None:
    node: object = config
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    if node is None:
        return default
    if isinstance(node, bool):
        return "true" if node else "false"
    if isinstance(node, (list, tuple)):
        return json.dumps(list(node))
    return str(node)


def build_env(config: dict) -> dict[str, str]:
    """Replicate the Makefile's export block."""
    env = os.environ.copy()

    def v(key: str, default: str | None = None) -> str | None:
        return config_value(config, key, default)

    shared_model = v("shared.model_name", "")
    server_served = v("server.served_model_name", shared_model)
    shared_ctx = v("shared.context_window", "65536")

    exports: dict[str, str | None] = {
        "LOCAL_ANALYZER_BASE_URL": v("analyzer.base_url", v("shared.base_url", "http://127.0.0.1:1234/v1")),
        "LOCAL_ANALYZER_PROVIDER": v("analyzer.provider", v("shared.provider", "vllm")),
        "LOCAL_ANALYZER_MODEL_ID": v("analyzer.model_id", server_served),
        "LOCAL_ANALYZER_CONTEXT_WINDOW": v("analyzer.context_window", shared_ctx),
        "LOCAL_ANALYZER_MAX_OUTPUT": v("analyzer.max_output", "0"),
        "LOCAL_ANALYZER_TIMEOUT": v("analyzer.timeout", "120"),
        "LOCAL_ANALYZER_TEMPERATURE": v("analyzer.temperature", "0.6"),
        "LOCAL_ANALYZER_TOP_P": v("analyzer.top_p", "0.95"),
        "LOCAL_ANALYZER_TOP_K": v("analyzer.top_k", "20"),
        "LOCAL_ANALYZER_TOOL_STEPS": v("analyzer.tool_steps", "0"),
        "LOCAL_ANALYZER_TOOL_TIMEOUT": v("analyzer.tool_timeout", "30"),
        "LOCAL_ANALYZER_TOOL_OUTPUT_TOKENS": v("analyzer.tool_output_tokens", "1024"),
        "LOCAL_ANALYZER_YIELD_SECONDS": v("analyzer.yield_seconds", "60"),
        "LOCAL_ANALYZER_ENABLE_THINKING": v("analyzer.thinking", "true"),
        "LOCAL_ANALYZER_APP_NAME": v("analyzer.app_name", "ARC3 Agent Harness"),
        "MULTIMODAL_CONTEXT": v("multimodal.context", "current_grid"),
        "MULTIMODAL_UPSCALE": v("multimodal.upscale", "4"),
        "CHAT_BASE_URL": v("chat.base_url", v("analyzer.base_url", "http://127.0.0.1:1234/v1")),
        "CHAT_PROVIDER": v("chat.provider", v("analyzer.provider", "vllm")),
        "CHAT_MAX_TOKENS": v("chat.max_tokens", "2048"),
        "CHAT_TEMPERATURE": v("chat.temperature", "0.7"),
        "CHAT_TOP_P": v("chat.top_p", "0.8"),
        "CHAT_TOP_K": v("chat.top_k", "20"),
        "CHAT_THINKING": v("chat.thinking", "true"),
    }
    for key, value in exports.items():
        if value is not None:
            env[key] = value
    env["ARC3_SERVER_PORT_EXPLICIT"] = "1"
    env["SERVER_PORT"] = v("server.port", "1234")
    return env


def build_args(config: dict, args: argparse.Namespace) -> list[str]:
    source_repos = [
        str((INFERENCE.parent / "tufa-arc-agi-framework").resolve()),
        str(INFERENCE.resolve()),
    ]
    if not args.no_rearc:
        rearc = (ARC3 / "re-arc-3").resolve()
        if rearc.is_dir():
            # Bundled so the offline ("__auto__") env-files dir resolves, which
            # is what makes a local Save & Run possible without the gateway.
            source_repos.append(str(rearc))
    cli: list[str] = [
        "--deployment-target",
        "kaggle",
        "--agent",
        args.agent,
        "--model",
        args.model,
        "--deployment-source-repos",
        json.dumps(source_repos),
        "--experiments-dir",
        str((REPO / "runs" / "kaggle").resolve()),
    ]

    if args.dry_run:
        cli.append("--kaggle-dry-run")

    if args.public_harness:
        cli.append("--kaggle-duck-public-harness")

    # The upstream Makefile forwards the game selection from the JSON config;
    # without it the runner ends up with an empty game list and exits 1.
    include_tags = config_value(config, "environment.include_tags")
    if include_tags and not args.public_harness:
        tags = json.loads(include_tags) if include_tags.strip().startswith("[") else include_tags
        if tags:
            cli += ["--include-tags", tags if isinstance(tags, str) else ",".join(tags)]
    games = config_value(config, "environment.games")
    if games and games.strip() not in ("[]", ""):
        cli += ["--game", games]
    max_steps = config_value(config, "environment.max_steps")
    if max_steps:
        cli += ["--max-actions", max_steps]

    if args.kernel_slug:
        cli += ["--kaggle-kernel-slug", args.kernel_slug]
    if args.kernel_title:
        cli += ["--kaggle-kernel-title", args.kernel_title]
    if args.dataset_ref:
        cli += ["--kaggle-dataset-ref", args.dataset_ref]
    # NOTE: repeated flags, never space-separated (the CLI rejects the latter).
    for src in args.additional_dataset_sources or []:
        cli += ["--kaggle-additional-dataset-sources", src]
    if args.username:
        cli += ["--kaggle-username", args.username]
    if args.accelerator:
        cli += ["--kaggle-accelerator", args.accelerator]
    if args.run_as_submission:
        cli.append("--kaggle-run-as-submission")
    if args.enable_internet:
        cli.append("--kaggle-enable-internet")
    if args.public:
        cli.append("--kaggle-public")
    if args.max_runtime_minutes:
        cli += ["--max-runtime-minutes", str(args.max_runtime_minutes)]
    if args.n_passes:
        cli += ["--n-passes", str(args.n_passes)]
    if args.concurrent_jobs:
        cli += ["--concurrent-jobs", str(args.concurrent_jobs)]
    if args.max_actions:
        cli += ["--max-actions", str(args.max_actions)]
    if args.dataset_message:
        cli += ["--kaggle-dataset-version-message", args.dataset_message]
    return cli


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=pathlib.Path, default=ARC3 / "configs" / "inference.arc2026.json")
    ap.add_argument("--agent", default="duck-harness")
    ap.add_argument("--model", default="local")
    ap.add_argument("--kernel-slug", default="")
    ap.add_argument("--kernel-title", default="")
    ap.add_argument("--dataset-ref", default="")
    ap.add_argument("--additional-dataset-sources", action="append", default=[])
    ap.add_argument("--username", default=os.environ.get("KAGGLE_USERNAME", ""))
    ap.add_argument("--accelerator", default="NvidiaRtxPro6000")
    ap.add_argument("--run-as-submission", action="store_true")
    ap.add_argument("--enable-internet", action="store_true")
    ap.add_argument("--public", action="store_true")
    ap.add_argument("--public-harness", action="store_true", help="16 public games")
    ap.add_argument("--max-runtime-minutes", type=float, default=0)
    ap.add_argument("--n-passes", type=int, default=0)
    ap.add_argument("--concurrent-jobs", type=int, default=0)
    ap.add_argument("--max-actions", type=int, default=0)
    ap.add_argument("--dataset-message", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--push", action="store_true")
    ap.add_argument(
        "--no-rearc",
        action="store_true",
        help="do not bundle re-arc-3 (submission reruns use the gateway instead)",
    )
    args = ap.parse_args()

    if not args.dry_run and not args.push:
        ap.error("pass exactly one of --dry-run / --push")

    config = json.loads(args.config.read_text(encoding="utf-8"))
    env = build_env(config)
    cli = build_args(config, args)

    exe = REPO / ".venv-arc3" / "Scripts" / "inference-taaf-run.exe"
    if not exe.exists():
        exe = pathlib.Path("inference-taaf-run")

    print("=" * 78)
    print(f"config      : {args.config}")
    print(f"mode        : {'DRY RUN (nothing pushed)' if args.dry_run else 'PUSH'}")
    print(f"kernel      : {args.kernel_slug or '(default)'}")
    print(f"source ds   : {args.dataset_ref or '(default)'}")
    print(f"extra ds    : {args.additional_dataset_sources}")
    print(f"accelerator : {args.accelerator}   submission={args.run_as_submission}")
    print("-" * 78)
    print("analyzer env actually exported:")
    for key in sorted(k for k in env if k.startswith(("LOCAL_ANALYZER", "MULTIMODAL"))):
        print(f"  {key}={env[key]}")
    print("-" * 78)
    print("cli:")
    print("  " + " ".join(cli))
    print("=" * 78)

    if args.dry_run:
        # Still run it: --kaggle-dry-run makes the deployer print instead of push.
        pass

    cmd = [str(exe), *cli]
    started = time.time()
    proc = subprocess.run(cmd, env=env, cwd=str(INFERENCE))
    elapsed = round(time.time() - started, 1)

    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "config": str(args.config),
        "mode": "dry-run" if args.dry_run else "push",
        "kernel_slug": args.kernel_slug,
        "dataset_ref": args.dataset_ref,
        "additional_dataset_sources": args.additional_dataset_sources,
        "accelerator": args.accelerator,
        "run_as_submission": args.run_as_submission,
        "public_harness": args.public_harness,
        "max_runtime_minutes": args.max_runtime_minutes,
        "n_passes": args.n_passes,
        "concurrent_jobs": args.concurrent_jobs,
        "exit_code": proc.returncode,
        "seconds": elapsed,
    }
    log = REPO / "evaluations" / "launches.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"\n[{record['ts']}] exit={proc.returncode} in {elapsed}s -> {log}")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
