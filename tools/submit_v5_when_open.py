"""Submit a completed kernel version in the ARC-AGI-3 competition, then wait.

The submission window is one per UTC day (00:00 UTC == 08:00 Asia/Shanghai).
This helper refuses to submit unless the kernel version is COMPLETE and its
``submission.parquet`` is visible in the output listing, because a version that
never finished has no file to score.

    python tools/submit_v5_when_open.py --dry-run
    python tools/submit_v5_when_open.py --submit --wait-window
    python tools/submit_v5_when_open.py --submit --wait-window --watch
"""

from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

COMPETITION = "arc-prize-2026-arc-agi-3"
SUBMISSIONS_URL = (
    f"https://www.kaggle.com/api/v1/competitions/submissions/list/{COMPETITION}"
)
LOG_STREAM_URL = (
    "https://api.kaggle.com/v1/kernels.KernelsApiService/GetKernelSessionLogsStream"
)
LOG_NOISE = re.compile(
    r"Loading safetensors checkpoint shards|PLE-offload\)|it/s\]|s/it\]",
)


def run_kaggle(*args: str, timeout: float = 600.0) -> str:
    result = subprocess.run(
        [sys.executable, "-m", "kaggle", *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return (result.stdout or "") + (result.stderr or "")


def kernel_state(kernel: str) -> str:
    output = run_kaggle("kernels", "status", kernel, timeout=120)
    match = re.search(r"KernelWorkerStatus\.(\w+)", output)
    return match.group(1) if match else f"UNKNOWN({output.strip()[:120]})"


def output_has(kernel: str, wanted: str) -> bool:
    """Return True when ``wanted`` appears anywhere in the kernel output listing.

    The CLI only prints the first page (200 entries) even with ``--page-size``,
    and a single run can emit thousands of per-game diagnostics, so page
    through the Python API instead of parsing CLI text.
    """
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        api.authenticate()
        token = None
        for _ in range(60):
            page = api.kernels_list_files(kernel, page_token=token, page_size=200)
            for entry in page.files or []:
                if entry.name == wanted or entry.name.endswith("/" + wanted):
                    return True
            token = getattr(page, "nextPageToken", None)
            if not token:
                return False
        print("WARNING: output listing exceeded 60 pages; falling back to CLI")
    except Exception as exc:  # noqa: BLE001 - fall back rather than crash
        print(f"WARNING: paged listing failed ({exc!r}); falling back to CLI")
    output = run_kaggle("kernels", "files", kernel, "--page-size", "200", timeout=180)
    return any(line.strip().startswith(wanted) for line in output.splitlines())


def submissions() -> list[dict]:
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is required to read the submissions table")
    request = urllib.request.Request(SUBMISSIONS_URL)
    request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())


def kernel_log_text(kernel: str, wait_seconds: int = 15, timeout: float = 180.0) -> str:
    """Return the finished session's stdout/stderr as one string.

    Live logs are unreadable while a session runs; after it finishes the SSE
    endpoint replays every frame, which is the only place the hard-stop trace
    and the ``games=``/``mean score`` summary can be seen.
    """
    token = os.environ.get("KAGGLE_API_TOKEN", "").strip()
    if not token:
        raise SystemExit("KAGGLE_API_TOKEN is required to read kernel logs")
    owner, _, slug = kernel.partition("/")
    payload = json.dumps(
        {
            "user_name": owner,
            "kernel_slug": slug,
            "wait_for_logs_url_seconds": wait_seconds,
        }
    ).encode()
    request = urllib.request.Request(LOG_STREAM_URL, data=payload, method="POST")
    request.add_header("Authorization", f"Bearer {token}")
    request.add_header("Content-Type", "application/json")
    request.add_header("Accept-Encoding", "identity")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except http.client.IncompleteRead as exc:
        # A running session's stream is cut mid-chunk; keep what arrived.
        raw = exc.partial or b""
    return "\n".join(
        data for _, data in log_frames(raw) if not LOG_NOISE.search(data)
    )


def log_frames(raw: bytes) -> list[tuple[float, str]]:
    """Parse either a live SSE body or the JSON array a finished session returns."""
    text = raw.decode("utf-8", "replace")
    payload: list = []
    stripped = text.lstrip()
    if stripped.startswith("["):
        try:
            loaded = json.loads(stripped)
        except json.JSONDecodeError:
            loaded = None
        if isinstance(loaded, list):
            payload = loaded
    if not payload:
        for line in text.splitlines():
            if not line.startswith("data:"):
                continue
            try:
                frame = json.loads(line[5:].strip())
            except json.JSONDecodeError:
                continue
            if isinstance(frame, dict):
                payload.append(frame)
    frames: list[tuple[float, str]] = []
    for frame in payload:
        if not isinstance(frame, dict):
            continue
        data = frame.get("data")
        if isinstance(data, str) and data.strip():
            try:
                stamp = float(frame.get("time") or 0.0)
            except (TypeError, ValueError):
                stamp = 0.0
            frames.append((stamp, data.rstrip()))
    return frames


def log_problems(text: str, require_rerun: bool = False) -> list[str]:
    """Return the reasons this log does not describe a completed benchmark.

    A pushed version always logs ``rerun_flag=False`` (it plays the offline
    games); only the session Kaggle starts for a submission carries the live
    scorecard. So the offline flags are fatal only after submitting, when this
    same function is reused to inspect the rerun's log.
    """
    problems: list[str] = []
    if not text.strip():
        return ["log stream is empty (the session died without a stream)"]
    if "[hard-stop]" in text:
        problems.append("hard stop fired: the 4 h watchdog cut the run short")

    final: dict[str, str] = {}
    for line in text.splitlines():
        for key in ("rerun_flag", "competition_rerun", "run_as_submission"):
            match = re.search(key + r"\s*=\s*(True|False)", line)
            if match:
                final[key] = match.group(1)
    if not final:
        problems.append("no rerun_flag/competition_rerun line: deploy never ran")
    offline = [f"{key}={value}" for key, value in final.items() if value == "False"]
    if offline and require_rerun:
        problems.append(
            "offline run (" + ", ".join(offline) + "): no scorecard was played"
        )
    if not re.search(r"mean score|games=", text):
        problems.append("no 'games=' or 'mean score' line: the benchmark never finished")
    return problems


def newest_ref() -> int | None:
    rows = submissions()
    return int(rows[0]["ref"]) if rows else None


def seconds_until_utc_midnight() -> float:
    now = dt.datetime.now(dt.timezone.utc)
    tomorrow = (now + dt.timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return max(0.0, (tomorrow - now).total_seconds())


def preflight(args: argparse.Namespace) -> int | None:
    """Run every pre-submission check; return an exit code when one fails."""
    state = kernel_state(args.kernel)
    print(f"kernel state: {state}")
    if state != "COMPLETE":
        print(f"REFUSING: {args.kernel} is {state}, not COMPLETE")
        return 2
    if not output_has(args.kernel, args.file):
        print(f"REFUSING: {args.file} not found in {args.kernel} output")
        return 2
    print(f"output file present: {args.file}")

    if args.skip_log_check:
        return None
    log = kernel_log_text(args.kernel)
    print(f"log bytes: {len(log)}")
    problems = log_problems(log)
    if not problems:
        final_flags = sorted(
            {
                match.group(0).strip()
                for match in re.finditer(
                    r"(?:rerun_flag|competition_rerun|run_as_submission)\s*=\s*(?:True|False)",
                    log,
                )
            }
        )
        print(
            "log check: PASS (benchmark finished, no hard stop); "
            f"push-run flags: {final_flags or 'none'}"
        )
        return None
    print("LOG CHECK FAILED:")
    for problem in problems:
        print(f"  - {problem}")
    if args.submit:
        print("REFUSING to spend the day's submission on this version")
        return 5
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kernel", default="flagg111/arc2026-sub4")
    parser.add_argument("--version", type=int, default=5)
    parser.add_argument("--file", default="submission.parquet")
    parser.add_argument("--message", default="")
    parser.add_argument(
        "--wait-window",
        action="store_true",
        help="sleep until the next 00:00 UTC before submitting",
    )
    parser.add_argument("--submit", action="store_true", help="actually submit")
    parser.add_argument(
        "--dry-run", action="store_true", help="explicitly skip submitting (default)"
    )
    parser.add_argument("--watch", action="store_true", help="poll until scored")
    parser.add_argument(
        "--skip-log-check",
        action="store_true",
        help="submit even if the session log looks like an offline/hard-stopped run",
    )
    args = parser.parse_args()
    if args.dry_run:
        args.submit = False

    failure = preflight(args)
    if failure is not None:
        return failure

    if args.wait_window:
        delay = seconds_until_utc_midnight()
        if delay > 0:
            print(f"waiting {delay / 60:.1f} min for 00:00 UTC", flush=True)
            time.sleep(delay + 60.0)
        failure = preflight(args)
        if failure is not None:
            return failure

    message = args.message or (
        f"sub4 v{args.version}: ADR-0024 scorecard handoff + ADR-0025 gateway "
        "probe + ADR-0026 hard wall-clock guards"
    )
    command = [
        "competitions", "submit", "-c", COMPETITION,
        "-k", args.kernel, "-v", str(args.version),
        "-f", args.file, "-m", message,
    ]
    print("command: kaggle " + " ".join(command))
    if not args.submit:
        print("DRY RUN: not submitting (pass --submit)")
        return 0

    before = newest_ref()
    output = run_kaggle(*command, timeout=900)
    print(output.strip()[:2000])
    if output.strip() and "remaining today" not in output and "success" not in output.lower():
        print("REFUSING to trust output: neither success nor the ADR-0023 "
              "'remaining today' marker appeared")
        return 3

    ref = None
    for _ in range(12):
        time.sleep(10)
        ref = newest_ref()
        if ref and ref != before:
            break
    if not ref or ref == before:
        print("no new submission row appeared; check the table manually")
        return 4
    print(f"submission ref: {ref}")

    if not args.watch:
        return 0
    probe_at = time.time() + 900.0
    probed = False
    while True:
        if not probed and time.time() >= probe_at:
            probed = True
            rerun_log = kernel_log_text(args.kernel)
            flags = [
                line.strip()
                for line in rerun_log.splitlines()
                if re.search(r"rerun_flag=|competition_rerun\s*=|TAAF RUN_AS_SUBMISSION", line)
            ]
            problems = log_problems(rerun_log, require_rerun=True)
            print(f"[rerun probe] flags={flags[-3:] or 'none yet'}")
            print(f"[rerun probe] problems={problems or 'none'}")
        row = next((r for r in submissions() if int(r["ref"]) == ref), None)
        status = (row or {}).get("status", "?")
        score = (row or {}).get("publicScore", "")
        print(f"{time.strftime('%H:%M:%S')} {ref} status={status} publicScore={score!r}")
        if status.lower() in {"complete", "error", "failed"}:
            print(json.dumps(row, indent=2)[:2000])
            return 0 if score not in ("", "0.00") else 1
        time.sleep(300)


if __name__ == "__main__":
    raise SystemExit(main())
