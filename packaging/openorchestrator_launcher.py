"""Launcher for the packaged OpenOrchestrator application."""

import argparse
from pathlib import Path
import os
import sys

from alembic import command
from alembic.config import Config

from OpenOrchestrator.common import crypto_util
from OpenOrchestrator.common.app_paths import (
    get_database_path,
    get_settings_path,
)
from OpenOrchestrator.__main__ import main


def _connection_string(database_path: Path) -> str:
    """Create a SQLite connection string for an absolute Windows path."""
    return f"sqlite+pysqlite:///{database_path.as_posix()}"


def _resource_path(relative_path: str) -> Path:
    """Resolve resources bundled by PyInstaller."""
    base_path = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    return Path(base_path) / relative_path


def ensure_installed_data() -> tuple[str, str]:
    """Create the data directory, settings file, database, and schema."""
    data_directory = get_settings_path().parent
    data_directory.mkdir(parents=True, exist_ok=True)

    database_path = get_database_path()
    connection_string = _connection_string(database_path)

    settings_path = get_settings_path()
    if settings_path.exists():
        lines = settings_path.read_text(encoding="utf-8-sig").splitlines()
        if len(lines) < 2:
            raise ValueError(
                f"'{settings_path}' must contain a connection string "
                "and encryption key."
            )
        encryption_key = lines[1].strip()
    else:
        encryption_key = crypto_util.generate_key().decode()
        settings_path.write_text(
            f"{connection_string}\n{encryption_key}\n",
            encoding="utf-8",
        )

    alembic_config = Config(str(_resource_path("alembic.ini")))
    alembic_config.set_main_option(
        "script_location",
        str(_resource_path("alembic_migrations")),
    )
    alembic_config.cmd_opts = argparse.Namespace(x=[connection_string])
    command.upgrade(alembic_config, "head")

    os.environ["OpenOrchestratorConnString"] = connection_string
    os.environ["OpenOrchestratorKey"] = encryption_key
    return connection_string, encryption_key


def launch() -> None:
    """Initialize packaged data and dispatch the requested application."""
    args = sys.argv[1:]
    if args and args[0] in {"--help", "-h", "upgrade"}:
        main()
        return

    connection_string, _ = ensure_installed_data()
    if args == ["setup"]:
        print(
            "OpenOrchestrator initialized with database: "
            f"{connection_string}"
        )
        return

    if not args:
        sys.argv = [sys.argv[0], "orchestrator"]
    main()


if __name__ == "__main__":
    launch()
