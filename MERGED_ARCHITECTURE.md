# Merged Windows Python Orchestrator Architecture

The merged project retains OpenOrchestrator as the orchestration plane and WSM as the Windows worker-session plane.

## Components

1. **Orchestrator (NiceGUI)** — administration UI and database owner.
2. **Scheduler (tkinter)** — polls shared database and launches bot processes.
3. **Orchestrator SDK** — process-to-database and queue API.
4. **WSM (C# Windows service/CLI)** — creates and maintains the automation account's interactive Windows session.

WSM remains a separate C# project rather than being rewritten in Python.

## Session integration contract

The Python Scheduler invokes WSM's existing CLI:

```text
WSM.exe status --json
WSM.exe reconnect
```

The status command is the session-status interface. Scheduler treats `State: "Active"` as a launchable worker session.

Configure:

```text
OPENORCHESTRATOR_WSM_CLI=C:\path\to\WSM.exe
OPENORCHESTRATOR_WSM_RECONNECT=true
```

- If `OPENORCHESTRATOR_WSM_CLI` is unset, the Scheduler searches `<project>\WindowsSessionManager\publish\Setup\WSM.exe`.
- If no CLI is configured or found, WSM integration is disabled for backward compatibility.
- If the CLI is configured/found but is not Active, triggers are paused and no bot process is launched.
- `OPENORCHESTRATOR_WSM_RECONNECT=true` permits one WSM reconnect attempt before pausing trigger launch.

## Launch flow

```text
Trigger due
  -> Scheduler checks WSM session status
  -> Active: existing trigger priority/blocking/whitelist checks
  -> Launch Python bot
  -> Bot uses OrchestratorConnection
  -> Scheduler updates job/trigger state

  -> Not Active: pause trigger launch and report session error
```

## Deployment boundary

Run OpenOrchestrator Orchestrator on the administration tier. Run Scheduler and WSM on each Windows worker. WSM creates/reconciles the worker desktop; Scheduler and bots run in or have access to that interactive worker session. Both components should run as the intended dedicated automation account according to Windows session policy.

WSM and Scheduler are not a replacement for database-backed trigger/queue/job functionality.
