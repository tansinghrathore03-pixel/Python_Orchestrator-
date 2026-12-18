"""This module is responsible for the layout and functionality of the Settings tab
in Orchestrator."""

from nicegui import ui

from OpenOrchestrator.common.connection_frame import ConnectionFrame
from OpenOrchestrator.orchestrator import ui_util


# pylint: disable-next=too-few-public-methods
class SettingsTab():
    """The settings tab object for Orchestrator."""
    def __init__(self, tab_name: str) -> None:
        with ui.tab_panel(tab_name):
            ConnectionFrame()

        ui_util.set_automation_ids(self, "settings_tab")
