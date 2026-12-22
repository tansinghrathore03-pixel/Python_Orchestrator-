"""Tests for the optional Windows Session Manager integration."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from OpenOrchestrator.scheduler.session_health import get_session_health, wsm_cli_path


class SessionHealthTests(unittest.TestCase):
    def setUp(self):
        self.original = os.environ.get("OPENORCHESTRATOR_WSM_CLI")

    def tearDown(self):
        if self.original is None:
            os.environ.pop("OPENORCHESTRATOR_WSM_CLI", None)
        else:
            os.environ["OPENORCHESTRATOR_WSM_CLI"] = self.original

    def test_integration_is_disabled_without_wsm_cli(self):
        os.environ.pop("OPENORCHESTRATOR_WSM_CLI", None)
        with patch(
            "OpenOrchestrator.scheduler.session_health.wsm_cli_path",
            return_value=None,
        ):
            health = get_session_health()
        self.assertFalse(health.available)
        self.assertFalse(health.active)

    def test_configured_cli_is_returned(self):
        os.environ["OPENORCHESTRATOR_WSM_CLI"] = r"C:\Tools\WSM.exe"
        self.assertEqual(wsm_cli_path(), r"C:\Tools\WSM.exe")

    def test_active_status_is_parsed(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "WSM.exe"
            executable.write_text("", encoding="utf-8")
            os.environ["OPENORCHESTRATOR_WSM_CLI"] = str(executable)

            with patch(
                "OpenOrchestrator.scheduler.session_health.subprocess.run",
                return_value=unittest.mock.Mock(
                    returncode=0,
                    stdout='{"State":"Active","SessionId":42,"Account":"MACHINE\\\\user"}',
                    stderr="",
                ),
            ):
                health = get_session_health()

        self.assertTrue(health.available)
        self.assertTrue(health.active)
        self.assertEqual(health.state, "Active")
        self.assertEqual(health.session_id, 42)

    def test_stopped_status_does_not_block_scheduler(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "WSM.exe"
            executable.write_text("", encoding="utf-8")
            os.environ["OPENORCHESTRATOR_WSM_CLI"] = str(executable)

            with patch(
                "OpenOrchestrator.scheduler.session_health.subprocess.run",
                return_value=unittest.mock.Mock(
                    returncode=3,
                    stdout='{"State":"Stopped"}',
                    stderr="",
                ),
            ):
                health = get_session_health()

        self.assertFalse(health.available)
        self.assertFalse(health.active)
