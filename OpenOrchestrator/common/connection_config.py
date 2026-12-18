"""Load the Orchestrator database connection settings."""

import os
from pathlib import Path

from OpenOrchestrator.common.app_paths import get_settings_path
from OpenOrchestrator.common import crypto_util


def load_connection_settings(path: Path | None = None) -> tuple[str, str]:
    """Load a connection string and encryption key from the Desktop settings file.

    The file must contain the connection string on the first line and the
    encryption key on the second line. UI tests may provide these values via
    environment variables instead.
    """
    if path is None and os.environ.get("ORCHESTRATOR_TEST") == "True":
        connection_string = os.environ.get("OpenOrchestratorConnString") or os.environ.get("CONN_STRING")
        encryption_key = os.environ.get("OpenOrchestratorKey")
        return _validate_settings(connection_string, encryption_key)

    settings_path = path or get_settings_path()
    try:
        lines = settings_path.read_text(encoding="utf-8-sig").splitlines()
    except OSError as exc:
        raise FileNotFoundError(f"Unable to read connection settings from '{settings_path}'.") from exc

    if len(lines) < 2:
        raise ValueError(
            f"'{settings_path}' must contain the connection string on line 1 and encryption key on line 2."
        )

    return _validate_settings(lines[0].strip(), lines[1].strip())


def _validate_settings(connection_string: str | None, encryption_key: str | None) -> tuple[str, str]:
    """Validate loaded settings without exposing the encryption key."""
    if not connection_string:
        raise ValueError("The connection string is missing from ConnectionString.txt.")
    if not encryption_key or not crypto_util.validate_key(encryption_key):
        raise ValueError("The encryption key is missing or invalid in ConnectionString.txt.")
    return connection_string, encryption_key
