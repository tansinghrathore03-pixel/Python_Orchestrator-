"""This module is the entry point for the Scheduler app. It contains a single class
that when created starts the application."""

import tkinter
from tkinter import ttk, messagebox

from OpenOrchestrator.scheduler import settings_tab, run_tab


class Application(tkinter.Tk):
    """The main application object of the Scheduler app.
    Extends the tkinter.Tk object.
    """
    def __init__(self):
        # Disable pylint duplicate code error since it
        # mostly reacts to the layout code being similar.
        # pylint: disable=R0801
        self.running_jobs = []
        self.running = False

        super().__init__()
        self.title("OpenOrchestrator - Scheduler")
        self.geometry("850x600")
        style = ttk.Style(self)
        style.theme_use('vista')

        notebook = ttk.Notebook(self)
        notebook.pack(expand=True, fill='both')

        run_tab_ = run_tab.RunTab(notebook, self)
        self.settings_tab_ = settings_tab.SettingsTab(notebook)

        notebook.add(run_tab_, text='Run')
        notebook.add(self.settings_tab_, text="Settings")

        notebook.select(0)

        self.protocol('WM_DELETE_WINDOW', self.on_close)

        self.after(100, self._auto_start, run_tab_, notebook)

        self.mainloop()

    def _auto_start(self, run_tab_instance, notebook, attempt: int = 1) -> None:
        """Connect from the desktop settings file and start the Scheduler."""
        self.settings_tab_.reload_connection_string()
        if self.settings_tab_._connect(silent=True):  # pylint: disable=protected-access
            run_tab_instance.run()
            notebook.select(0)
            return

        print(f"Database connection failed (attempt {attempt}/6).")
        if attempt <= 5:
            print("Retrying in 1 minute...")
            self.after(60_000, self._auto_start, run_tab_instance, notebook, attempt + 1)
        else:
            print("Database connection failed after 5 retries.")

    def on_close(self):
        """Checks whether any jobs are still running and prompts the user before closing."""
        if (len(self.running_jobs) == 0
                or messagebox.askyesno('Warning', 'Some processes are still running. Closing the scheduler while processes are running will gum up the trigger tables. Are you sure you want to close?')):
            self.destroy()


if __name__ == '__main__':
    Application()
