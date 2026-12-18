"""Tests for local connection settings loading."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from OpenOrchestrator.common.connection_config import load_connection_settings
from OpenOrchestrator.common.crypto_util import generate_key


class TestConnectionConfig(unittest.TestCase):
    """Test connection string and encryption-key loading."""

    def test_loads_settings_from_two_line_file(self):
        key = generate_key().decode()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ConnectionString.txt"
            path.write_text(f"sqlite+pysqlite:///test.db\n{key}\n", encoding="utf-8")

            self.assertEqual(
                load_connection_settings(path),
                ("sqlite+pysqlite:///test.db", key),
            )

    def test_rejects_file_without_encryption_key(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ConnectionString.txt"
            path.write_text("sqlite+pysqlite:///test.db\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "line 2"):
                load_connection_settings(path)

    def test_rejects_invalid_encryption_key(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ConnectionString.txt"
            path.write_text("sqlite+pysqlite:///test.db\ninvalid-key\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "missing or invalid"):
                load_connection_settings(path)

    def test_uses_environment_settings_in_ui_tests(self):
        key = generate_key().decode()
        with patch.dict(os.environ, {
            "ORCHESTRATOR_TEST": "True",
            "OpenOrchestratorConnString": "sqlite+pysqlite:///test.db",
            "OpenOrchestratorKey": key,
        }):
            self.assertEqual(
                load_connection_settings(),
                ("sqlite+pysqlite:///test.db", key),
            )


if __name__ == "__main__":
    unittest.main()
