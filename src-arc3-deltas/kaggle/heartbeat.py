#!/usr/bin/env python
"""Competition-gateway heartbeat: keep the run alive while the model loads.

Why this exists
---------------
Jeroen Cottaar (Tufa Labs, rank 1) on the competition forum, 2026-10-17:

    "If you don't do any move for **15 minutes**, the run will end with the score
    so far -- 0.00 in your case since you didn't do anything yet. You can start a
    thread that issues a RESET move to one game every 10 minutes until startup
    to deal with this."

Our serving stack needs **~93 minutes** to load the 135 GB NVFP4 checkpoint
from the Kaggle Models mount, and that happens *before* the agent gets to play
anything. Without a heartbeat every competition submission would end at 0.00.

Design (ADR-0024)
-----------------
* Runs as a **separate process** (``os.fork``), because the setup path ends in
  ``os.execv`` into the pinned serving setup, which would kill any thread.
* **Shares the one competition scorecard with the agent.** Competition mode
  rejects a second ``/api/scorecard/open`` with HTTP 409. The old design opened
  its own card during the model load, so the agent's later ``create_scorecard``
  failed and every game scored 0. The heartbeat now publishes the card id (and
  the one game/guid it is resetting) to a handoff file; the agent adopts that
  card and resumes the same guid. A second file is the agent's stop signal, so
  the heartbeat never resets a game the solver is playing.
* **Fail-safe**: any error disables the heartbeat but never breaks the run.
* Only active when a competition gateway is reachable; a plain Save & Run has
  no gateway and needs no heartbeat.
"""

from __future__ import annotations

import json
import os
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GATEWAY_URL = os.environ.get("ARC_BASE_URL", "http://gateway:8001/")
HEARTBEAT_INTERVAL_S = 600  # 10 minutes, per the forum guidance
POLL_INTERVAL_S = 5  # how often the child notices the agent's stop signal
CARD_OPEN_RETRY_S = 300  # keep trying to open the one competition card this long
LOG_PREFIX = "[heartbeat]"
CARD_FILE_ENV = "TAAF_COMPETITION_CARD_FILE"


def _log(message: str) -> None:
    print(f"{LOG_PREFIX} {message}", flush=True)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _card_paths() -> tuple[Path, Path, Path]:
    """Return (card handoff, agent state, heartbeat-stopped ack) paths."""
    explicit = os.environ.get(CARD_FILE_ENV, "").strip()
    if explicit:
        card = Path(explicit)
    else:
        work = os.environ.get("TAAF_KAGGLE_WORKING_DIR", "").strip()
        card = (
            Path(work) / "competition_scorecard.json"
            if work
            else Path("/kaggle/working/competition_scorecard.json")
        )
    return (
        card,
        card.with_name(f"{card.stem}.agent.json"),
        card.with_name(f"{card.stem}.heartbeat-stopped.json"),
    )


def _read_json(path: Path) -> dict[str, object] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _write_json(path: Path, data: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _agent_state(path: Path, card_id: str) -> str | None:
    data = _read_json(path)
    if not data or data.get("card_id") != card_id:
        return None
    state = data.get("state")
    return str(state) if state is not None else None


def _wait_for_card(path: Path, timeout_s: float) -> dict[str, object] | None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        data = _read_json(path)
        if data and data.get("card_id"):
            return data
        time.sleep(2.0)
    return None


def _publish_stop(path: Path, card_id: str) -> None:
    try:
        _write_json(path, {"card_id": card_id, "state": "stopped", "updated_at": _now()})
    except OSError as exc:
        _log(f"could not publish heartbeat-stopped ack: {type(exc).__name__}: {exc}")


def _install_gateway_env() -> None:
    os.environ.setdefault("ARC_API_KEY", "test-key-123")
    os.environ.setdefault("ARC_BASE_URL", GATEWAY_URL)
    os.environ.setdefault("SCHEME", "http")
    os.environ.setdefault("HOST", "gateway")
    os.environ.setdefault("PORT", "8001")
    os.environ.setdefault("OPERATION_MODE", "competition")
    os.environ.setdefault("ENVIRONMENTS_DIR", "")
    os.environ.setdefault("ONLY_RESET_LEVELS", "true")


def _probe_gateway(games_url: str) -> bool:
    """True when something is serving the gateway API.

    `/api/games` authenticates with `X-Api-Key`, so an unauthenticated
    probe can legitimately answer 401/403. Any answer below 500 proves the
    service is listening, which is all this gate needs; sending the key first
    keeps the probe working if anonymous calls are rejected outright.
    """
    import urllib.error
    import urllib.request

    request = urllib.request.Request(
        games_url,
        headers={
            "X-Api-Key": os.environ.get("ARC_API_KEY", "test-key-123"),
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as resp:
            return resp.status < 500
    except urllib.error.HTTPError as exc:
        return exc.code < 500
    except Exception:  # noqa: BLE001
        return False


def _wait_for_gateway(timeout_s: float = 900.0) -> bool:
    games_url = f"{GATEWAY_URL.rstrip('/')}/api/games"
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if _probe_gateway(games_url):
            return True
        time.sleep(5)
    return False


def _open_or_adopt_card(arcade: Any, card_path: Path) -> tuple[dict[str, object] | None, bool]:
    """Return (card, created_by_heartbeat).

    If a card already exists, adopt it. If opening races the agent, wait for
    the agent's handoff instead of retrying ``open`` (which would keep 409ing).
    """
    existing = _read_json(card_path)
    if existing and existing.get("card_id"):
        return existing, False

    # The gateway can answer `/api/games` a little before the scorecard
    # service is ready, so a single failure is not conclusive. Retry for a
    # bounded window (re-reading the handoff first: the agent may win the
    # race and publish its own card while we wait) before giving up.
    deadline = time.monotonic() + CARD_OPEN_RETRY_S
    while True:
        try:
            card_id = arcade.create_scorecard()
            break
        except Exception as exc:  # noqa: BLE001
            existing = _read_json(card_path)
            if existing and existing.get("card_id"):
                _log("scorecard open failed; adopting a card published meanwhile")
                return existing, False
            if time.monotonic() >= deadline:
                _log(f"scorecard open failed ({type(exc).__name__}: {exc}); waiting for handoff")
                return _wait_for_card(card_path, 60.0), False
            _log(f"scorecard open failed ({type(exc).__name__}: {exc}); retrying in 10s")
            # Watch the handoff while waiting so an agent that opens its card
            # mid-window is picked up within a second, not after the sleep.
            wake = min(deadline, time.monotonic() + 10.0)
            while time.monotonic() < wake:
                time.sleep(1.0)
                existing = _read_json(card_path)
                if existing and existing.get("card_id"):
                    _log("scorecard open failed; adopting a card published meanwhile")
                    return existing, False

    card: dict[str, object] = {
        "card_id": card_id,
        "owner": "heartbeat",
        "created_at": _now(),
        "updated_at": _now(),
    }
    _write_json(card_path, card)
    _log(f"opened shared competition scorecard {card_id}")
    return card, True


def run_forever() -> None:
    """Reset one game every HEARTBEAT_INTERVAL_S until the agent takes over."""
    _install_gateway_env()
    if not _wait_for_gateway():
        _log("gateway never became ready; heartbeat disabled")
        return

    import arc_agi
    import arcengine

    _log(f"connecting to {GATEWAY_URL}")
    arcade = arc_agi.Arcade(
        operation_mode=arc_agi.OperationMode.COMPETITION,
        arc_base_url=os.environ["ARC_BASE_URL"],
        environments_dir="",
    )
    game_ids = [env.game_id for env in arcade.available_environments]
    if not game_ids:
        _log("gateway exposed no environments; heartbeat disabled")
        return
    target = game_ids[0]

    card_path, agent_path, stopped_path = _card_paths()
    card = _read_json(card_path)
    if card and card.get("card_id"):
        card_id = str(card["card_id"])
        if card.get("owner") != "heartbeat":
            _log("competition card is owned by the agent; heartbeat exits")
            return
        if _agent_state(agent_path, card_id) in {"agent_active", "closed"}:
            _log("agent is already active; heartbeat exits")
            _publish_stop(stopped_path, card_id)
            return
    else:
        card, created = _open_or_adopt_card(arcade, card_path)
        if not card or not card.get("card_id"):
            _log("no competition card available; heartbeat disabled")
            return
        card_id = str(card["card_id"])
        if not created:
            _log("adopted a card, but it is owned by the agent; heartbeat exits")
            return

    # The heartbeat's reset is a real move on this card. The agent resumes the
    # same guid instead of opening the game again (competition mode forbids a
    # second environment for an already-played game).
    env = arcade.make(target, scorecard_id=card_id)
    if env is None or env.observation_space is None:
        _publish_stop(stopped_path, card_id)
        _log(f"could not start heartbeat game {target}; heartbeat disabled")
        return
    guid = getattr(env, "_guid", None)
    if guid is None:
        _publish_stop(stopped_path, card_id)
        _log(f"game {target} started without a guid; heartbeat disabled")
        return
    current = _read_json(card_path) or card
    if current.get("card_id") == card_id and current.get("owner") == "heartbeat":
        current.update({"game_id": target, "guid": guid, "updated_at": _now()})
        _write_json(card_path, current)
    _log(f"heartbeat active on {target} guid={guid} every {HEARTBEAT_INTERVAL_S}s")

    reset = arcengine.GameAction.from_id(0)  # 0 == RESET
    while True:
        state = _agent_state(agent_path, card_id)
        if state in {"agent_active", "closed"}:
            _publish_stop(stopped_path, card_id)
            _log("agent took over the scorecard; heartbeat stopped")
            return
        current = _read_json(card_path)
        if not current or current.get("card_id") != card_id or current.get("owner") != "heartbeat":
            _log("card handoff disappeared; heartbeat stopped")
            return

        frame = env.step(reset)
        if frame is None:
            # RemoteEnvironmentWrapper swallows HTTP errors and returns None.
            _log("RESET failed; retrying the same card in 60s")
            time.sleep(60)
            continue
        _log(f"RESET sent to {target}")

        deadline = time.monotonic() + HEARTBEAT_INTERVAL_S
        while time.monotonic() < deadline:
            if _agent_state(agent_path, card_id) in {"agent_active", "closed"}:
                _publish_stop(stopped_path, card_id)
                _log("agent took over the scorecard; heartbeat stopped")
                return
            time.sleep(POLL_INTERVAL_S)


def spawn() -> int:
    """Fork the heartbeat into its own process. Returns the child pid (0 in parent).

    Gate design (ADR-0018): the gate is **unconditional**. The original gate
    required ``KAGGLE_IS_COMPETITION_RERUN`` truthy, but measured evidence
    (submission 57540653, 2026-10-23) shows that variable is *not* injected
    into the setup command's environment by the time ``serve_with_py312.py``
    runs, so the gated heartbeat silently never started and the rerun would
    hit the 15-minute no-move rule during the model load. Now the heartbeat
    forks always and disables itself after 900 s without a gateway, so an
    offline run pays one idle process and a rerun never loses the rule.
    Set ``TAAF_HEARTBEAT_OFF=1`` to opt out (local debugging).
    """
    if os.environ.get("TAAF_HEARTBEAT_OFF", "").strip().lower() in {"1", "true", "yes", "on"}:
        _log("TAAF_HEARTBEAT_OFF set; heartbeat disabled")
        return 0
    try:
        pid = os.fork()
    except Exception as exc:  # noqa: BLE001
        _log(f"could not fork the heartbeat: {type(exc).__name__}: {exc}")
        return 0
    if pid == 0:
        # child
        try:
            run_forever()
        except Exception:  # noqa: BLE001
            _log("heartbeat crashed:\n" + traceback.format_exc())
        finally:
            os._exit(0)
    # parent
    try:
        os.setsid()
    except Exception:  # noqa: BLE001
        pass
    _log(f"heartbeat child pid {pid}")
    return pid


if __name__ == "__main__":
    spawn()
    print(f"{LOG_PREFIX} spawn() called directly", flush=True)
