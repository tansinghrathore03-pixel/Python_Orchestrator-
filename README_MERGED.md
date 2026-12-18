# Python Orchestrator with Windows Session Manager

This project combines:

- OpenOrchestrator for web administration, triggers, queues, jobs, logs and bot SDK.
- WSM for Windows interactive-session creation and recovery.

WSM remains a separate C# Windows service/CLI under [`WindowsSessionManager/`](./WindowsSessionManager).

## Development

Requirements:

- Windows
- Python 3.11+
- SQLite or MSSQL
- For WSM integration: build/publish WSM and ensure it is accessible to Scheduler

Create an environment:

```powershell
cd C:\Users\azureuser\source\PythonOrchestrator
py -3.11 -m venv .venv
.\\.venv\Scripts\Activate.ps1
python -m pip install -e .[alembic]
```

Run tests:

```powershell
python -m unittest discover -s OpenOrchestrator\tests -p "test_*.py"
```

Run Orchestrator:

```powershell
python -m OpenOrchestrator o
```

Run Scheduler:

```powershell
python -m OpenOrchestrator s
```

## Enable WSM session gating

Set the WSM CLI path for the worker account:

```powershell
$env:OPENORCHESTRATOR_WSM_CLI = "C:\path\to\WSM.exe"
$env:OPENORCHESTRATOR_WSM_RECONNECT = "true"
python -m OpenOrchestrator s
```

Scheduler will call `WSM.exe status --json` and:

- launch bots only when WSM reports `State = Active`;
- pause trigger launch while WSM is inactive;
- optionally call `WSM.exe reconnect` once when reconnect is enabled.

If the variable is unset and no default published WSM CLI is found, the integration remains disabled for compatibility.

See [MERGED_ARCHITECTURE.md](./MERGED_ARCHITECTURE.md).
