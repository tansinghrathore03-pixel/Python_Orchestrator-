# OpenOrchestrator User Guide

This guide explains how to install, configure, operate, and integrate
OpenOrchestrator. It is intended for administrators, infrastructure teams,
and RPA developers.

## 1. What OpenOrchestrator does

OpenOrchestrator is a Windows RPA orchestration solution with three parts:

| Component | Runs on | Purpose |
|---|---|---|
| **Orchestrator** | Administration server | Web interface for triggers, queues, servers, jobs, logs, constants, and credentials |
| **Scheduler** | Each RPA worker machine | Polls the shared database, starts due processes, monitors them, and sends heartbeats |
| **OrchestratorConnection** | Inside each RPA script | Python SDK for logging, constants, credentials, queues, and trigger control |

The components do not call each other directly. They communicate through a
shared SQL database. This makes it possible to run several Scheduler machines
against one Orchestrator installation.

The normal flow is:

```text
Administrator creates a trigger in Orchestrator
                  |
                  v
          Shared SQL database
                  |
                  v
Scheduler checks for eligible triggers
                  |
                  v
Scheduler starts the configured Python process
                  |
                  v
RPA script uses OrchestratorConnection
                  |
                  v
Logs, queue items, constants, credentials, and job status are stored in the database
```

## 2. Main concepts

### 2.1 Triggers

A trigger defines when and where a process should run.

| Trigger type | Runs when |
|---|---|
| **Single** | Once, at a specified date and time |
| **Scheduled** | On a cron schedule |
| **Queue** | Enough new queue items are available |

Each trigger contains:

- Trigger name
- Process name
- Process path or Git repository URL
- Optional Git branch or tag
- Process arguments
- Priority
- Scheduler whitelist
- Whether the process is blocking

### 2.2 Processes

A process is a Python file that is launched by the Scheduler. The Scheduler
passes these values to the process:

1. Process name
2. Database connection string
3. Credential encryption key
4. Process arguments
5. Trigger ID
6. Job ID

The RPA script should call
`OrchestratorConnection.create_connection_from_args()` at startup. This reads
the arguments supplied by the Scheduler.

### 2.3 Jobs

A job is one execution of a process. A job records:

- Process name
- Scheduler machine name
- Start and end time
- Status: `RUNNING`, `DONE`, `FAILED`, or `KILLED`

The Logs screen can be filtered by the Job/Transaction ID.

### 2.4 Queues

A queue is a collection of work items. Queue items have one of these states:

- `New`
- `In Progress`
- `Done`
- `Failed`
- `Abandoned`

A queue can be configured with:

- **Enable Unique Reference**: prevents duplicate non-empty references across
  all queue item statuses.
- **Auto Retry Failed Item**: returns a failed item to `New`.
- **Retry Count**: number of retries after the initial attempt.

Retry count `3` means the item can be attempted once and retried three times,
for a maximum of four attempts.

### 2.5 Constants and credentials

Constants store shared text configuration.

Credentials store a username and password. Passwords are encrypted using the
configured AES encryption key. The key must be identical on the Orchestrator,
all Schedulers, and all RPA processes that access the credentials.

### 2.6 Servers

The Server screen shows registered Scheduler machines. A machine is registered
by sending a heartbeat every six seconds while the Scheduler is running.

The displayed machine name is the Windows computer name returned by the
operating system.

## 3. Database choices

### 3.1 SQLite

SQLite is suitable for:

- A single-machine evaluation
- Development
- A standalone installation with one Scheduler

The MSI creates a local database at:

```text
%LOCALAPPDATA%\OpenOrchestrator\openorchestrator.db
```

Do not place a SQLite database on a network share for several Scheduler
machines. Concurrent SQLite writers can produce locking, corruption, or
unavailable-database errors.

### 3.2 SQL Server

SQL Server is recommended when:

- Multiple Scheduler machines must connect
- High availability is required
- The database must be centrally backed up
- Several administrators use the web application

Example SQL Server connection string:

```text
mssql+pyodbc://<server>/<database>?driver=ODBC+Driver+17+for+SQL+Server
```

The Microsoft ODBC Driver 17 or 18 for SQL Server must be installed on the
Orchestrator and every Scheduler machine.

## 4. Install with the MSI

The MSI is a self-contained Windows installer. It includes:

- Orchestrator
- Scheduler
- Embedded Python runtime
- Required Python packages
- Database migrations
- Start Menu shortcuts

### 4.1 Install

1. Copy `OpenOrchestrator-1.0.0.msi` to the target Windows computer.
2. Double-click the MSI.
3. Approve the installation.
4. Open the Start Menu.
5. Start **OpenOrchestrator** or **OpenOrchestrator Scheduler**.

The installer does not require an administrator-visible Python installation.

### 4.2 First launch

On the first launch, the application:

1. Creates `%LOCALAPPDATA%\OpenOrchestrator`.
2. Creates `openorchestrator.db`.
3. Creates `ConnectionString.txt`.
4. Generates an encryption key.
5. Applies all database migrations.

The settings file contains:

```text
sqlite+pysqlite:///C:/Users/<user>/AppData/Local/OpenOrchestrator/openorchestrator.db
<AES encryption key>
```

Protect `ConnectionString.txt`. It contains the credential encryption key.

### 4.3 Start the Orchestrator

Use the Start Menu shortcut or run:

```powershell
"C:\Program Files\OpenOrchestrator\OpenOrchestrator.exe" orchestrator
```

The browser address is selected automatically by the application.

### 4.4 Start the Scheduler

Use the Start Menu shortcut or run:

```powershell
"C:\Program Files\OpenOrchestrator\OpenOrchestrator.exe" scheduler
```

The Scheduler opens a desktop window. Configure the database connection in its
Settings tab, then press **Run**.

## 5. Manual Python installation

Use this installation method when developing or deploying without the MSI.

### 5.1 Requirements

- Windows 10 or Windows 11
- Python 3.11 or later
- Git, if Git-based processes are used
- Microsoft ODBC Driver for SQL Server, if SQL Server is used

### 5.2 Create the environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[alembic]"
```

### 5.3 Create or upgrade the database

For a new SQLite database:

```powershell
python -m OpenOrchestrator upgrade "sqlite+pysqlite:///C:/OpenOrchestrator/openorchestrator.db" --new
```

For an existing database:

```powershell
python -m OpenOrchestrator upgrade "<connection string>"
```

The command asks for confirmation before applying migrations.

### 5.4 Start the applications

```powershell
python -m OpenOrchestrator orchestrator
python -m OpenOrchestrator scheduler
```

## 6. Configure the Orchestrator

The Orchestrator opens on the Settings tab.

For the non-MSI installation, create:

```text
%USERPROFILE%\Desktop\ConnectionString.txt
```

The file must contain:

```text
<database connection string>
<AES encryption key>
```

The Orchestrator displays the connection string but hides the encryption key.
After connecting, use the tabs to configure the solution.

## 7. Configure a Scheduler

On each worker machine:

1. Start the Scheduler.
2. Open the **Settings** tab.
3. Enter the shared database connection string.
4. Enter the same encryption key used by the Orchestrator.
5. Select **Only run whitelisted triggers** if this machine should run only
   explicitly assigned triggers.
6. Press **Connect**.
7. Return to the **Run** tab.
8. Press **Run**.

The Scheduler:

- Sends a heartbeat every six seconds.
- Registers the machine in the Server screen.
- Checks for eligible triggers.
- Starts jobs.
- Monitors process exit codes.
- Records job and trigger status.
- Removes temporary Git repositories after a process finishes.

The Scheduler name is the Windows computer name. It is not an arbitrary label
entered in the UI.

## 8. Connect multiple servers to one Orchestrator

Use one central SQL Server database and configure every worker to connect to
it.

### 8.1 Prepare the central database

1. Create a SQL Server database, for example `OpenOrchestrator`.
2. Create a database login with permission to read and write tables.
3. Install the Microsoft ODBC Driver on the Orchestrator and all workers.
4. Apply migrations from the project repository:

```powershell
python -m OpenOrchestrator upgrade `
  "mssql+pyodbc://sql-server/OpenOrchestrator?driver=ODBC+Driver+17+for+SQL+Server"
```

5. Generate or retain one AES encryption key.
6. Back up the key securely.

Do not generate a different key for each worker. Credentials encrypted with
one key cannot be decrypted with another key.

### 8.2 Configure the Orchestrator server

1. Install OpenOrchestrator.
2. Create `ConnectionString.txt` with the central SQL Server connection string
   on line one.
3. Put the shared encryption key on line two.
4. Start Orchestrator.
5. Connect on the Settings tab.

For a packaged installation, the settings file is:

```text
%LOCALAPPDATA%\OpenOrchestrator\ConnectionString.txt
```

### 8.3 Configure each worker

On every RPA server:

1. Install OpenOrchestrator or the MSI.
2. Start Scheduler.
3. Enter the same SQL Server connection string.
4. Enter the same encryption key.
5. Press **Connect**.
6. Press **Run**.

The worker appears in the Orchestrator Server screen under its Windows computer
name.

### 8.4 Assign workers with a whitelist

In the trigger editor:

1. Create or edit a trigger.
2. Enter the worker computer name in **Scheduler whitelist**.
3. Save the trigger.

Example:

```text
RPA-WORKER-01
RPA-WORKER-02
```

When a Scheduler has **Only run whitelisted triggers** enabled:

- It runs triggers that explicitly list its computer name.
- It does not run triggers with no whitelist.

When the option is disabled:

- It runs triggers that explicitly list its computer name.
- It also runs triggers with no whitelist.

The whitelist is exact text matching. The name must match the Server screen
entry.

### 8.5 Control concurrent execution

**Priority**

Higher numeric priority is selected first. A trigger with priority `10` runs
before a trigger with priority `0`.

**Is process blocking?**

- Enabled: the process blocks other work on that Scheduler until it exits.
- Disabled: the Scheduler can run additional processes while this process is
  running.

Blocking is local to one Scheduler. It does not prevent another worker from
running the same trigger.

**Queue triggers**

A queue trigger starts when the queue has at least the configured minimum
number of `New` items. Multiple workers can process items from the same queue,
but each item is claimed by one worker.

### 8.6 Network and firewall requirements

Allow:

- TCP access from every Scheduler to the SQL Server database.
- HTTP/HTTPS access from administrators to the Orchestrator web application.
- Outbound Git access if Git-based processes are used.
- Application-specific network access required by the RPA processes.

The Scheduler does not require a direct connection to the Orchestrator web
server. Both communicate with the database.

## 9. Create a trigger

### 9.1 Single trigger

1. Open **Triggers**.
2. Select **New Single Trigger**.
3. Enter a trigger name and process name.
4. Enter the Python file path.
5. Set the trigger date and time.
6. Enter process arguments if needed.
7. Set priority and blocking behavior.
8. Add a Scheduler whitelist if needed.
9. Save.

### 9.2 Scheduled trigger

1. Create a scheduled trigger.
2. Enter a cron expression.
3. Set the initial trigger time.
4. Configure process details.
5. Save.

The Scheduler calculates the next run after the process finishes.

### 9.3 Queue trigger

1. Create a queue and configure its policy.
2. Add queue items.
3. Create a queue trigger.
4. Enter the queue name.
5. Set the minimum batch size.
6. Configure process details.
7. Save.

The trigger becomes eligible when at least the configured number of `New`
items exist.

### 9.4 Git-based process

Enable **Is path a Git Repo?** and enter:

- Repository URL as the process path
- Optional branch or tag

The Scheduler clones the repository to:

```text
%USERPROFILE%\Desktop\Scheduler_Repos\<unique-id>
```

It searches for `main.py` and runs the first matching file. The repository is
removed after the process completes or fails.

## 10. RPA script development

### 10.1 Minimal script

```python
from OpenOrchestrator.orchestrator_connection.connection import (
    OrchestratorConnection,
)


def main() -> None:
    connection = OrchestratorConnection.create_connection_from_args()
    connection.log_info("RPA process started.")

    try:
        # Automation logic
        connection.log_info("RPA process completed.")
    except Exception as exc:
        connection.log_error(f"RPA process failed: {exc}")
        raise


if __name__ == "__main__":
    main()
```

The script must accept the arguments supplied by the Scheduler. Using
`create_connection_from_args()` handles the argument mapping automatically.

### 10.2 Logging

```python
connection.log_trace("Detailed diagnostic message")
connection.log_info("Normal process message")
connection.log_error("Error message")
```

Logs are linked to the current job ID and can be filtered in the Logs screen.

### 10.3 Constants

```python
constant = connection.get_constant("InvoiceFolder")
folder = constant.value

connection.update_constant("InvoiceFolder", r"C:\Invoices")
```

Constants are shared by all processes. Avoid storing secrets in constants
because constants are not encrypted.

### 10.4 Credentials

```python
credential = connection.get_credential("FinanceSystem")

username = credential.username
password = credential.password

connection.update_credential(
    "FinanceSystem",
    "new-user",
    "new-password",
)
```

The SDK decrypts credentials using the encryption key supplied by the
Scheduler.

### 10.5 Queue items

Create one item:

```python
element = connection.create_queue_element(
    queue_name="Invoices",
    reference="invoice-1001",
    data='{"invoice_id": 1001}',
    created_by="Invoice intake",
)
```

Create many items:

```python
connection.bulk_create_queue_elements(
    queue_name="Invoices",
    references=("invoice-1001", "invoice-1002"),
    data=('{"invoice_id": 1001}', '{"invoice_id": 1002}'),
    created_by="Invoice intake",
)
```

Claim the next item:

```python
element = connection.get_next_queue_element(
    queue_name="Invoices",
    reference=None,
)

if element is None:
    raise RuntimeError("No queue item was available.")
```

This sets the item to `In Progress` and records its start time.

Complete or fail an item:

```python
connection.set_queue_element_status(
    element.id,
    QueueStatus.DONE,
    "Invoice processed successfully.",
)
```

```python
connection.set_queue_element_status(
    element.id,
    QueueStatus.FAILED,
    "Supplier record was not found.",
)
```

Import the status enum:

```python
from OpenOrchestrator.database.queues import QueueStatus
```

When automatic retry is enabled, a failed item is returned to `New` until the
configured retry count is reached.

### 10.6 Complete RPA example

```python
import json

from OpenOrchestrator.database.queues import QueueStatus
from OpenOrchestrator.orchestrator_connection.connection import (
    OrchestratorConnection,
)


def main() -> None:
    connection = OrchestratorConnection.create_connection_from_args()
    connection.log_info("Invoice process started.")

    item = connection.get_next_queue_element("Invoices")
    if item is None:
        connection.log_info("No invoice queue items are available.")
        return

    try:
        payload = json.loads(item.data or "{}")
        invoice_id = payload["invoice_id"]

        credential = connection.get_credential("FinanceSystem")
        connection.log_info(
            f"Processing invoice {invoice_id} with user "
            f"{credential.username}."
        )

        # Perform the automation.

        connection.set_queue_element_status(
            item.id,
            QueueStatus.DONE,
            "Invoice processed.",
        )
        connection.log_info(f"Invoice {invoice_id} completed.")
    except Exception as exc:
        connection.set_queue_element_status(
            item.id,
            QueueStatus.FAILED,
            str(exc),
        )
        connection.log_error(f"Invoice processing failed: {exc}")
        raise


if __name__ == "__main__":
    main()
```

### 10.7 Pause a trigger from a process

```python
if connection.is_trigger_pausing():
    connection.log_info("Pause requested; stopping gracefully.")
    return

# For a long-running process, check periodically.
connection.pause_my_trigger()
```

The process should stop gracefully after requesting a pause.

## 11. Monitor operations

### Servers

Use the Server screen to verify:

- The worker is registered.
- The heartbeat is recent.
- The latest trigger is expected.
- The latest trigger time is recent.

A heartbeat older than one minute is shown in red.

### Jobs

Use Jobs to inspect:

- Running processes
- Completed processes
- Failed processes
- Killed processes
- Worker machine
- Start and end times

Click a job to open its logs.

### Logs

Use Logs to:

- Filter by log level
- Filter by process
- Filter by Job/Transaction ID
- Inspect trace, information, and error messages

### Queues

Use Queues to:

- Add queue configurations
- Add queue items
- Filter by status or reference
- Inspect item data and messages
- Retry or abandon items manually

## 12. Security recommendations

1. Protect `ConnectionString.txt`; it contains the encryption key.
2. Use a dedicated SQL Server account with minimum required permissions.
3. Use Windows authentication or a securely managed database credential.
4. Restrict access to the Orchestrator web application.
5. Use HTTPS when exposing Orchestrator beyond a trusted network.
6. Back up the database and encryption key.
7. Never store the encryption key in RPA source code.
8. Do not store secrets in constants.
9. Keep the MSI, Python runtime, and application version consistent across
   machines.
10. Restrict access to process folders and Git repositories.

If the encryption key is lost, existing encrypted credentials cannot be
decrypted.

## 13. Backup and recovery

Back up:

- The database
- The encryption key
- Process source code
- Git repositories or repository URLs
- Configuration files

For SQL Server:

1. Configure regular database backups.
2. Store the encryption key separately from the database backup.
3. Test restoration on a non-production system.

For SQLite:

1. Stop the application before copying the database.
2. Back up the database and settings file together.

## 14. Troubleshooting

### Scheduler does not appear in Server

- Confirm the Scheduler is connected.
- Press **Run**.
- Verify the database connection string.
- Verify network access to the database.
- Check that the database schema is current.

### Trigger does not run

- Confirm the trigger is enabled.
- Confirm the trigger time or cron expression.
- Confirm the Scheduler whitelist.
- Confirm the Scheduler is running.
- Confirm the process path exists.
- Confirm the process is a `.py` file.
- Confirm no blocking process is running.
- Confirm queue trigger batch size requirements.

### Credential decryption fails

- Confirm the Scheduler and Orchestrator use the same encryption key.
- Confirm the key is a valid AES key.
- Confirm the key was not changed after credentials were created.

### Database revision warning

The application reports a warning when the database revision does not match the
application version. Apply migrations from the matching repository version:

```powershell
python -m OpenOrchestrator upgrade "<connection string>"
```

### Process exits immediately

- Check its Job log.
- Verify the script accepts the Scheduler arguments.
- Verify dependencies are installed in the runtime used by the process.
- Verify process paths and Git branch names.
- Verify database and credential access.

### SQLite database is locked

- Stop concurrent processes using the database.
- Move to SQL Server for multiple worker machines.
- Do not use a network-mounted SQLite file.

## 15. Deployment checklist

Before production:

- [ ] SQL Server is configured for multiple workers.
- [ ] ODBC drivers are installed on every machine.
- [ ] Database migrations are applied.
- [ ] Encryption key is generated and securely stored.
- [ ] Orchestrator is connected.
- [ ] Every Scheduler is connected.
- [ ] Server heartbeats appear in the UI.
- [ ] Trigger whitelist values match Windows computer names.
- [ ] Process paths and dependencies are validated.
- [ ] Queue policies and retry counts are configured.
- [ ] Logging and job monitoring are tested.
- [ ] Database backup and recovery are tested.
- [ ] Firewall rules permit database and application traffic.

## 16. Rebuild the MSI

From the project directory:

```powershell
.\packaging\build_installer.ps1
```

The installer is written to:

```text
dist\OpenOrchestrator-1.0.0.msi
```

The build script creates a bundled Python runtime, packages the application,
includes Alembic migrations, and creates the MSI using WiX.
