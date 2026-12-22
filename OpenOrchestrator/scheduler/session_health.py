"""Windows Session Manager status integration for the Scheduler."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
import subprocess
from typing import Any


@dataclass(frozen=True)
class SessionHealth:
    available: bool
    active: bool
    state: str | None = None
    session_id: int | None = None
    account: str | None = None
    error: str | None = None


def wsm_cli_path() -> str | None:
    """Return the configured WSM CLI path, or None when integration is disabled."""
    configured = os.getenv("OPENORCHESTRATOR_WSM_CLI")
    if configured:
        return configured

    default = Path(__file__).resolve().parents[2] / "WindowsSessionManager" / "publish" / "Setup" / "WSM.exe"
    return str(default) if default.is_file() else None


def _run_wsm(arguments: list[str], timeout: int = 30) -> tuple[int, str, str]:
    executable = wsm_cli_path()
    if not executable:
        return 0, "", "WSM integration is disabled."
    if not Path(executable).is_file():
        return 1, "", f"WSM executable not found: {executable}"

    try:
        result = subprocess.run(
            [executable, *arguments],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)


def _parse_status(stdout: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(stdout)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


def get_session_health() -> SessionHealth:
    """Query WSM status. Integration is disabled if no WSM CLI is configured/found."""
    executable = wsm_cli_path()
    if not executable:
        return SessionHealth(available=False, active=False)

    returncode, stdout, stderr = _run_wsm(["status", "--json"])
    status = _parse_status(stdout)
    if status is None:
        error = stderr or f"WSM status returned invalid JSON (exit code {returncode})."
        return SessionHealth(available=True, active=False, error=error)

    state = status.get("State")
    if str(state).lower() in ("stopped", "none", ""):
        # A published-but-not-configured/not-running WSM is not an active
        # Scheduler integration. Do not prevent trigger execution in that case.
        return SessionHealth(available=False, active=False)
    session_id = status.get("SessionId")
    account = status.get("Account")
    active = str(state).lower() == "active"
    return SessionHealth(
        available=True,
        active=active,
        state=str(state) if state is not None else None,
        session_id=int(session_id) if isinstance(session_id, int) else None,
        account=account,
        error=None if active else f"WSM session state is {state or 'unknown'}.",
    )


def ensure_active_session(reconnect: bool = False) -> SessionHealth:
    """Return Active session health, optionally reconnecting once through WSM."""
    health = get_session_health()
    if health.available and not health.active and reconnect:
        returncode, stdout, stderr = _run_wsm(["reconnect"])
        if returncode != 0:
            return SessionHealth(
                available=True,
                active=False,
                error=stderr or f"WSM reconnect failed (exit code {returncode}).",
            )
        reconnected = _parse_status(stdout)
        if reconnected:
            state = reconnected.get("State")
            active = str(state).lower() == "active"
            return SessionHealth(
                available=True,
                active=active,
                state=str(state) if state is not None else None,
                session_id=reconnected.get("SessionId"),
                account=reconnected.get("Account"),
                error=None if active else f"WSM session state is {state or 'unknown'}.",
            )
        return get_session_health()
    return health
