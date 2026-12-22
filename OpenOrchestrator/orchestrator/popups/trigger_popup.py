"""Create time and queue triggers using reusable processes."""

from __future__ import annotations
from datetime import datetime
from zoneinfo import ZoneInfoNotFoundError

from cronsim import CronSim, CronSimError
from nicegui import ui

from OpenOrchestrator.database import db_util
from OpenOrchestrator.database.triggers import TriggerType, ScheduledTrigger, QueueTrigger
from OpenOrchestrator.common.timezones import TIMEZONE_OPTIONS, get_zone, is_supported_timezone, normalize_timezone
from OpenOrchestrator.orchestrator import ui_util


WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


class TriggerPopup:
    def __init__(self, trigger_tab, trigger_type: TriggerType, trigger=None):
        self.trigger_tab = trigger_tab
        self.trigger_type = trigger_type
        self.trigger = trigger
        processes = db_util.get_processes()
        process_names = [process.name for process in processes]
        try:
            default_timezone = db_util.get_constant("ORCHESTRATOR_TIMEZONE").value
        except Exception:
            default_timezone = "UTC"
        self.timezones = list(TIMEZONE_OPTIONS)
        selected_timezone = normalize_timezone(getattr(trigger, "timezone", None) or default_timezone)
        if selected_timezone not in self.timezones:
            self.timezones.append(selected_timezone)

        with ui.dialog(value=True) as self.dialog, ui.card().classes("w-full"):
            ui.label(("Update " if trigger else "New ") + ("Time" if trigger_type == TriggerType.SCHEDULED else "Queue") + " Trigger").classes("text-xl")
            self.trigger_name = ui.input("Trigger Name", value=trigger.trigger_name if trigger else "").classes("w-full")
            self.process = ui.select(process_names, label="Process", value=trigger.process_name if trigger and trigger.process_name in process_names else (process_names[0] if process_names else None))
            self.priority = ui.number("Priority", value=trigger.priority if trigger else 0, precision=0)

            if trigger_type == TriggerType.SCHEDULED:
                self.schedule_mode = ui.select(["Daily", "Weekly", "Monthly", "Cron Expression"], label="Schedule", value="Daily")
                self.weekday = ui.select(WEEKDAYS, label="Day", value="Monday")
                self.month_day = ui.number("Date (1-31)", value=1, min=1, max=31, precision=0)
                self.month_weekday = ui.select(["Any"] + WEEKDAYS, label="Also require weekday", value="Any")
                self.time = ui.input("Time (HH:mm)", value="07:00")
                self.cron = ui.input("Cron Expression", value=trigger.cron_expr if trigger and isinstance(trigger, ScheduledTrigger) else "0 7 * * *")
                self.timezone = ui.select(self.timezones, label="Time Zone", value=selected_timezone)
                if trigger and isinstance(trigger, ScheduledTrigger):
                    self.schedule_mode.value = "Cron Expression"

                self.schedule_mode.on_value_change(self._update_schedule_visibility)
                self.weekday.visible = False
                self.month_day.visible = False
                self.month_weekday.visible = False
                self.cron.visible = False
                self._update_schedule_visibility()
            else:
                self.queue_name = ui.input("Queue Name", value=trigger.queue_name if trigger and isinstance(trigger, QueueTrigger) else "").classes("w-full")
                self.batch_size = ui.number("Min Batch Size", value=trigger.min_batch_size if trigger and isinstance(trigger, QueueTrigger) else 1, min=1, precision=0)

            with ui.row():
                ui.button("Save", on_click=self.save)
                ui.button("Cancel", on_click=self.dialog.close)

        ui_util.set_automation_ids(self, "trigger_popup")

    def _update_schedule_visibility(self, *_):
        mode = self.schedule_mode.value
        self.weekday.visible = mode == "Weekly"
        self.month_day.visible = mode == "Monthly"
        self.month_weekday.visible = mode == "Monthly"
        self.time.visible = mode != "Cron Expression"
        self.cron.visible = mode == "Cron Expression"

    def _cron_expression(self) -> str | None:
        mode = self.schedule_mode.value
        try:
            hour, minute = (int(part) for part in self.time.value.split(":"))
            if not (0 <= hour <= 23 and 0 <= minute <= 59):
                return None
        except (AttributeError, ValueError):
            if mode != "Cron Expression":
                return None
            hour = minute = None

        if mode == "Daily":
            return f"{minute} {hour} * * *"
        if mode == "Weekly":
            return f"{minute} {hour} * * {WEEKDAYS.index(self.weekday.value)}"
        if mode == "Monthly":
            day = int(self.month_day.value)
            weekday = self.month_weekday.value
            if weekday != "Any":
                return f"{minute} {hour} {day} * {WEEKDAYS.index(weekday)}"
            return f"{minute} {hour} {day} * *"
        return self.cron.value.strip()

    async def save(self):
        if not self.trigger_name.value:
            ui.notify("Trigger name is required.", type="warning")
            return
        if not self.process.value:
            ui.notify("Select a process.", type="warning")
            return
        process = db_util.get_process(self.process.value)
        if not process:
            ui.notify("Selected process no longer exists.", type="negative")
            return

        if self.trigger_type == TriggerType.SCHEDULED:
            cron_expr = self._cron_expression()
            if not cron_expr:
                ui.notify("Enter a valid HH:mm time.", type="warning")
                return
            try:
                if not self.timezone.value or self.timezone.value not in self.timezones:
                    raise ZoneInfoNotFoundError(str(self.timezone.value))
                if not is_supported_timezone(self.timezone.value):
                    raise ZoneInfoNotFoundError(self.timezone.value)
                local_now = datetime.now(get_zone(self.timezone.value))
                next_run = next(CronSim(cron_expr, local_now.replace(tzinfo=None)))
                CronSim(cron_expr, local_now.replace(tzinfo=None))
            except (CronSimError, ZoneInfoNotFoundError, StopIteration):
                ui.notify("Invalid cron expression or time zone.", type="negative")
                return

            try:
                if self.trigger is None:
                    db_util.create_scheduled_trigger(
                        self.trigger_name.value, process.name, cron_expr, next_run,
                        process.process_path, process.process_args or "", process.is_git_repo,
                        process.is_blocking, int(self.priority.value or 0), None,
                        process.git_branch, timezone=self.timezone.value,
                    )
                else:
                    self.trigger.trigger_name = self.trigger_name.value
                    self.trigger.process_name = process.name
                    self.trigger.process_path = process.process_path
                    self.trigger.process_args = process.process_args or ""
                    self.trigger.is_git_repo = process.is_git_repo
                    self.trigger.is_blocking = process.is_blocking
                    self.trigger.git_branch = process.git_branch
                    self.trigger.priority = int(self.priority.value or 0)
                    self.trigger.cron_expr = cron_expr
                    self.trigger.next_run = next_run
                    self.trigger.timezone = self.timezone.value
                    db_util.update_trigger(self.trigger)
            except Exception as exc:
                ui.notify(f"Could not save trigger: {exc}", type="negative")
                return
        else:
            if not self.queue_name.value:
                ui.notify("Queue name is required.", type="warning")
                return
            try:
                if self.trigger is None:
                    db_util.create_queue_trigger(
                        self.trigger_name.value, process.name, self.queue_name.value,
                        process.process_path, process.process_args or "", process.is_git_repo,
                        process.is_blocking, int(self.batch_size.value or 1),
                        int(self.priority.value or 0), None, process.git_branch,
                    )
                else:
                    self.trigger.trigger_name = self.trigger_name.value
                    self.trigger.process_name = process.name
                    self.trigger.process_path = process.process_path
                    self.trigger.process_args = process.process_args or ""
                    self.trigger.is_git_repo = process.is_git_repo
                    self.trigger.is_blocking = process.is_blocking
                    self.trigger.git_branch = process.git_branch
                    self.trigger.priority = int(self.priority.value or 0)
                    self.trigger.queue_name = self.queue_name.value
                    self.trigger.min_batch_size = int(self.batch_size.value or 1)
                    db_util.update_trigger(self.trigger)
            except Exception as exc:
                ui.notify(f"Could not save trigger: {exc}", type="negative")
                return

        ui.notify("Trigger saved.", type="positive")
        self.dialog.close()
        self.trigger_tab.update()
