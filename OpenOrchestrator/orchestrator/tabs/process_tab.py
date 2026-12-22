"""Process management tab."""

from datetime import datetime

from nicegui import ui

from OpenOrchestrator.database import db_util
from OpenOrchestrator.orchestrator import ui_util


COLUMNS = [
    {"name": "Name", "label": "Name", "field": "Name", "sortable": True},
    {"name": "Description", "label": "Description", "field": "Description", "sortable": True},
    {"name": "Script Path", "label": "Script Path", "field": "Script Path"},
    {"name": "GitHub Repo", "label": "GitHub Repo", "field": "GitHub Repo"},
]


class ProcessTab:
    def __init__(self, tab_name: str) -> None:
        with ui.tab_panel(tab_name):
            ui.button("New Process", icon="add", on_click=self._new_process)
            self.table = ui.table(columns=COLUMNS, rows=[], row_key="Name").classes("w-full")
            self.table.on("rowClick", lambda event: self._edit_process(event.args[1]["Name"]))

        ui_util.set_automation_ids(self, "process_tab")

    def update(self) -> None:
        processes = db_util.get_processes()
        self.table.rows = [{
            "Name": process.name,
            "Description": process.description or "",
            "Script Path": process.process_path,
            "GitHub Repo": "Yes" if process.is_git_repo else "No",
        } for process in processes]
        self.table.update()

    def _new_process(self) -> None:
        self._process_dialog()

    def _edit_process(self, name: str) -> None:
        process = db_util.get_process(name)
        if process:
            self._process_dialog(process)

    def _process_dialog(self, process=None) -> None:
        with ui.dialog(value=True) as dialog, ui.card().classes("w-full"):
            ui.label("Update Process" if process else "New Process").classes("text-xl")
            name = ui.input("Name", value=process.name if process else "").classes("w-full")
            description = ui.input("Description", value=process.description if process else "").classes("w-full")
            path = ui.input("Script Path / GitHub URL", value=process.process_path if process else "").classes("w-full")
            args = ui.input("Arguments", value=process.process_args if process else "").classes("w-full")
            is_git = ui.checkbox("Is GitHub Repo?", value=process.is_git_repo if process else False)
            branch = ui.input("Git Branch", value=process.git_branch if process else "")
            blocking = ui.checkbox("Blocking", value=process.is_blocking if process else True)

            async def save():
                if not name.value or not path.value:
                    ui.notify("Name and script path are required.", type="warning")
                    return
                try:
                    if process:
                        db_util.update_process(process.name, description.value or "", path.value, args.value or "",
                                               is_git.value, branch.value or None, blocking.value)
                    else:
                        db_util.create_process(name.value, description.value or "", path.value, args.value or "",
                                               is_git.value, branch.value or None, blocking.value)
                    dialog.close()
                    self.update()
                    ui.notify("Process saved.", type="positive")
                except Exception as exc:
                    ui.notify(str(exc), type="negative")

            async def start_now():
                if not process:
                    ui.notify("Save the process before starting it.", type="warning")
                    return
                db_util.create_single_trigger(
                    f"{process.name} - manual start",
                    process.name,
                    datetime.now(),
                    process.process_path,
                    process.process_args or "",
                    process.is_git_repo,
                    process.is_blocking,
                    0,
                    None,
                    process.git_branch,
                )
                ui.notify("Process queued to start now.", type="positive")

            async def delete():
                if process:
                    db_util.delete_process(process.name)
                    dialog.close()
                    self.update()

            with ui.row():
                ui.button("Save", on_click=save)
                if process:
                    ui.button("Start Now", on_click=start_now)
                    ui.button("Delete", on_click=delete, color="red")
                ui.button("Cancel", on_click=dialog.close)
