# MSSQL and background startup

## SQL Server

The development machine is configured with SQL Server 2022 Express and ODBC Driver 18.

- SQL instance: `WSM-DEV01\SQLEXPRESS`
- Database: `OpenOrchestrator`
- Authentication: Windows Authentication
- ODBC: `ODBC Driver 18 for SQL Server`

The SQLAlchemy connection used for this machine is:

```text
mssql+pyodbc://@WSM-DEV01\SQLEXPRESS/OpenOrchestrator?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes&TrustServerCertificate=yes
```

The Express instance name is `SQLEXPRESS`, not `MSSQLSERVER`.

## Shared settings

The service account and desktop Scheduler use:

```text
C:\ProgramData\OpenOrchestrator\ConnectionString.txt
```

The file contains the SQLAlchemy connection string on line 1 and the shared Fernet key on line 2.

Protect this file: it contains an application encryption key.

## Orchestrator service

The `PythonOrchestrator` Windows service:

- runs under `LocalSystem`;
- runs at automatic startup;
- serves the web application on port 8087;
- reads `C:\ProgramData\OpenOrchestrator\ConnectionString.txt`;
- is managed by NSSM.

Check it:

```powershell
Get-Service PythonOrchestrator
Invoke-WebRequest http://localhost:8087/
nssm status PythonOrchestrator
```

Open:

```text
http://localhost:8087
```

The service does not require an administrator or `azureuser` desktop session.

## Scheduler interactive task

The upstream OpenOrchestrator Scheduler is a tkinter desktop application. It is registered as:

```text
PythonOrchestrator-Scheduler-Interactive
```

It runs for `azureuser` on an interactive logon trigger and has `OPENORCHESTRATOR_AUTO_START=1` enabled.

This task cannot provide an unattended desktop while `azureuser` is logged off. For desktop automation, use WSM to establish the `azureuser` interactive session and/or log on first.

When auto-start is enabled, the merged Scheduler:

1. Loads `OpenOrchestratorConnString` and `OpenOrchestratorKey` from task environment variables.
2. Connects.
3. Starts the existing Run loop.
4. Opens the Run tab.

Check:

```powershell
Get-ScheduledTask PythonOrchestrator-Scheduler-Interactive
Get-ScheduledTaskInfo PythonOrchestrator-Scheduler-Interactive
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object CommandLine -Match 'OpenOrchestrator s'
```

## Limitations

- The `azureuser` logon task is interactive; it is not an always-running Session 0 service.
- Running Scheduler under a desktopless SYSTEM account is not supported by the upstream tkinter application.
- A proper unattended headless Scheduler requires a separate headless Scheduler implementation or Windows session integration and should not be conflated with the current tkinter process.
- Restart the VM and verify SQL, Orchestrator service, interactive Scheduler and WSM session behavior after reboot.
