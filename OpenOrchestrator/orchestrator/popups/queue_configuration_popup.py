"""Dialog for creating or updating queue configuration."""

from typing import Callable

from nicegui import ui

from OpenOrchestrator.database import db_util
from OpenOrchestrator.database.queues import QueueConfiguration
from OpenOrchestrator.orchestrator import ui_util


class QueueConfigurationPopup:
    """Create or edit a queue's settings."""

    def __init__(
        self,
        configuration: QueueConfiguration | None,
        name: str,
        on_save: Callable[[], None],
        allow_name_edit: bool,
    ) -> None:
        self.configuration = configuration
        self.on_save = on_save
        with ui.dialog(value=True).props("persistent") as self.dialog, ui.card().classes("w-full"):
            self.name_input = ui.input("Name", value=name).classes("w-full")
            self.unique_reference_input = ui.checkbox(
                "Enable Unique Reference",
                value=configuration.enable_unique_reference if configuration else False,
            )
            self.auto_retry_input = ui.checkbox(
                "Auto Retry Failed Item",
                value=configuration.auto_retry_failed_item if configuration else False,
            )
            self.retry_count_input = ui.number(
                "Retry Count",
                value=configuration.retry_count if configuration else 3,
                min=0,
                step=1,
            ).classes("w-full")
            if not allow_name_edit:
                self.name_input.disable()
            with ui.row():
                self.save_button = ui.button(
                    "Save" if configuration else "Create",
                    on_click=self._save,
                )
                self.cancel_button = ui.button("Cancel", on_click=self.dialog.close)

        ui_util.set_automation_ids(self, "queue_configuration_popup")

    def _save(self) -> None:
        name = (self.name_input.value or "").strip()
        retry_count = self.retry_count_input.value
        if not name:
            ui.notify("Please enter a queue name.", type="warning")
            return
        if len(name) > 100:
            ui.notify("Queue names must be 100 characters or fewer.", type="warning")
            return
        if retry_count is None or not float(retry_count).is_integer() or retry_count < 0:
            ui.notify("Retry Count must be a non-negative whole number.", type="warning")
            return

        try:
            if self.configuration:
                db_util.update_queue_configuration(
                    self.configuration.name,
                    self.unique_reference_input.value,
                    self.auto_retry_input.value,
                    int(retry_count),
                )
            else:
                db_util.create_queue_configuration(
                    name,
                    self.unique_reference_input.value,
                    self.auto_retry_input.value,
                    int(retry_count),
                )
        except ValueError as exc:
            ui.notify(str(exc), type="negative")
            return

        self.dialog.close()
        self.on_save()
