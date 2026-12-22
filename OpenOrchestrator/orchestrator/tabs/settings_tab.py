"""This module is responsible for the layout and functionality of the Settings tab
in Orchestrator."""

from nicegui import ui
from OpenOrchestrator.common.connection_frame import ConnectionFrame
from OpenOrchestrator.common.timezones import TIMEZONE_OPTIONS, normalize_timezone
from OpenOrchestrator.database import db_util
from OpenOrchestrator.database.exceptions import ConstantNotFoundError
from OpenOrchestrator.orchestrator import ui_util


# pylint: disable-next=too-few-public-methods
class SettingsTab():
    """The settings tab object for Orchestrator."""
    def __init__(self, tab_name: str) -> None:
        with ui.tab_panel(tab_name):
            ConnectionFrame()
            ui.separator()
            ui.label("Orchestrator Time Zone").classes("text-lg")
            current_timezone = "UTC"
            try:
                current_timezone = db_util.get_constant("ORCHESTRATOR_TIMEZONE").value
            except Exception:
                pass
            timezone_options = list(TIMEZONE_OPTIONS)
            current_timezone = normalize_timezone(current_timezone)
            if current_timezone not in timezone_options:
                timezone_options.append(current_timezone)
            timezone_select = ui.select(timezone_options, value=current_timezone, label="Overall Time Zone")

            def save_timezone():
                try:
                    db_util.update_constant("ORCHESTRATOR_TIMEZONE", timezone_select.value)
                except ConstantNotFoundError:
                    db_util.create_constant("ORCHESTRATOR_TIMEZONE", timezone_select.value)
                ui.notify("Time zone saved.", type="positive")

            ui.button("Save Time Zone", on_click=save_timezone)

        ui_util.set_automation_ids(self, "settings_tab")
