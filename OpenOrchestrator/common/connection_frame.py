"""This module contains a single class: ConnectionFrame."""

import os

from nicegui import ui

from OpenOrchestrator.common import crypto_util
from OpenOrchestrator.common.connection_config import load_connection_settings
from OpenOrchestrator.database import db_util
from OpenOrchestrator.orchestrator import ui_util
from OpenOrchestrator.orchestrator.popups import generic_popups


# pylint: disable-next=too-few-public-methods
class ConnectionFrame():
    """A ui module containing input and buttons for connecting to the database."""
    def __init__(self):
        self.conn_input = ui.input("Connection String").classes("w-4/6")
        self.crypto_key: str | None = None
        if os.environ.get("ORCHESTRATOR_TEST") != "True":
            self.conn_input.props("readonly")
            ui.label(
                "Desktop\\ConnectionString.txt: connection string on line 1, encryption key on line 2."
            ).classes("text-caption text-grey")
        self.conn_input._validation = {"Please enter a connection string": bool}  # pylint: disable=protected-access
        with ui.row().classes("w-full"):
            self.conn_button = ui.button("Connect", on_click=self._connect)
            self.disconn_button = ui.button("Disconnect", on_click=self._disconnect, )
            self.disconn_button.disable()

        self._load_initial_settings()
        ui_util.set_automation_ids(self, "connection_frame")

    async def _connect(self) -> None:
        """Validate the connection string and encryption key
        and connect to the database.
        """
        try:
            conn_string, crypto_key = load_connection_settings()
        except (FileNotFoundError, ValueError) as exc:
            ui.notify(str(exc), type='negative')
            return

        self.conn_input.value = conn_string

        if db_util.connect(conn_string):
            crypto_util.set_key(crypto_key)
            self.crypto_key = crypto_key
            self._set_state(True)
            ui.notify("Connected!", type='positive', timeout=1000)

            if not os.getenv("ORCHESTRATOR_TEST") and not db_util.check_database_revision():
                await generic_popups.info_popup("This version of Orchestrator doesn't match the version of the connected database. Unexpected errors might occur.")
        else:
            ui.notify("Could not connect to the database. Check the connection string in Desktop\\ConnectionString.txt.", type="negative")

    def _disconnect(self) -> None:
        db_util.disconnect()
        crypto_util.set_key(None)
        self._set_state(False)
        ui.notify("Disconnected!", type='positive')

    def _set_state(self, connected: bool) -> None:
        if connected:
            self.conn_input.disable()
            self.conn_button.disable()
            self.disconn_button.enable()
        else:
            if os.environ.get("ORCHESTRATOR_TEST") == "True":
                self.conn_input.enable()
            self.conn_button.enable()
            self.disconn_button.disable()

    def _load_initial_settings(self) -> None:
        """Load the connection string from the local settings source."""
        try:
            conn_string, self.crypto_key = load_connection_settings()
            self.conn_input.value = conn_string
        except (FileNotFoundError, ValueError):
            self.conn_input.value = ""
