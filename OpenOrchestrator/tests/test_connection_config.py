"""Tests for local connection settings loading."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from OpenOrchestrator.common.connection_config import load_connection_settings
class TestConnectionConfig(unittest.TestCase):
    """Test connection string loading."""

    def test_loads_settings_from_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ConnectionString.txt"
            path.write_text("sqlite+pysqlite:///test.db\n", encoding="utf-8")
            self.assertEqual(load_connection_settings(path), "sqlite+pysqlite:///test.db")

    def test_uses_environment_settings_in_ui_tests(self):
        with patch.dict(os.environ, {
            "ORCHESTRATOR_TEST": "True",
            "OpenOrchestratorConnString": "sqlite+pysqlite:///test.db",
        }):
            self.assertEqual(load_connection_settings(), "sqlite+pysqlite:///test.db")


if __name__ == "__main__":
    unittest.main()
