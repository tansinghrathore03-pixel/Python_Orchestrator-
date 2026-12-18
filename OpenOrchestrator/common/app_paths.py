"""Resolve paths used by packaged and development installations."""

import os
from pathlib import Path
import sys


def get_data_directory() -> Path:
    """Return the writable directory used for application data."""
    configured_directory = os.environ.get("OPENORCHESTRATOR_DATA_DIR")
    if configured_directory:
        return Path(configured_directory).expanduser()

    if getattr(sys, "frozen", False):
        local_app_data = os.environ.get("LOCALAPPDATA")
        if not local_app_data:
            raise RuntimeError("LOCALAPPDATA is unavailable.")
        return Path(local_app_data) / "OpenOrchestrator"

    return Path.home() / "Desktop"


def get_settings_path() -> Path:
    """Return the path to the connection settings file."""
    return get_data_directory() / "ConnectionString.txt"


def get_database_path() -> Path:
    """Return the path to the packaged SQLite database."""
    return get_data_directory() / "openorchestrator.db"
