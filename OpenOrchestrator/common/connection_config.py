"""Load the Orchestrator database connection settings."""

import os
from pathlib import Path

from OpenOrchestrator.common.app_paths import get_settings_path


def load_connection_settings(path: Path | None = None) -> str:
    """Load a connection string from the Desktop settings file."""
    if path is None and os.environ.get("ORCHESTRATOR_TEST") == "True":
        connection_string = os.environ.get("OpenOrchestratorConnString") or os.environ.get("CONN_STRING")
        return _validate_connection_string(connection_string)

    settings_path = path or get_settings_path()
    try:
        lines = settings_path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        raise FileNotFoundError(f"Unable to read connection settings from '{settings_path}'.") from exc

    if not lines:
        raise ValueError(f"'{settings_path}' must contain a connection string.")

    return _validate_connection_string(lines[0].strip())


def _validate_connection_string(connection_string: str | None) -> str:
    """Validate a loaded connection string."""
    if not connection_string:
        raise ValueError("The connection string is missing from ConnectionString.txt.")
    return connection_string
