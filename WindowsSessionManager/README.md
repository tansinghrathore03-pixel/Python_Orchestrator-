# Windows Session Manager

WSM establishes and maintains an interactive Windows user session on a Windows Server VM. It is designed for Azure Windows Server 2022/2025 hosts and does not execute RPA workloads.

## Prerequisites

- Windows Server 2022 or 2025
- Remote Desktop Services enabled
- A dedicated automation local or domain account
- Remote logon permission for the automation account
- Network Level Authentication enabled
- Administrator access for installation
- Loopback RDP endpoint `127.0.0.2:3389` available

## Build

```powershell
dotnet restore .\WindowsSessionManager.slnx
dotnet build .\WindowsSessionManager.slnx -c Release

dotnet publish .\src\SessionManager.Service\SessionManager.Service.csproj -c Release -r win-x64 --self-contained true -o .\publish\Service
dotnet publish .\src\SessionManager.Setup\SessionManager.Setup.csproj -c Release -r win-x64 --self-contained true -o .\publish\Setup
dotnet publish .\src\SessionManager.SessionAgent\SessionManager.SessionAgent.csproj -c Release -r win-x64 --self-contained true -o .\publish\SessionAgent
```

## Install

Run PowerShell as Administrator:

```powershell
.\install.ps1 -PublishDirectory .\publish\Service
.\publish\Setup\WSM.exe configure
.\publish\Setup\WSM.exe diagnose
.\publish\Setup\WSM.exe start
```

The setup utility prompts for the automation account password and stores it as `TERMSRV/127.0.0.2` using Windows Credential Manager. It is never written to JSON or passed on a process command line.

## CLI

```text
WSM.exe install
WSM.exe configure
WSM.exe start
WSM.exe stop
WSM.exe status [--json]
WSM.exe diagnose [--json]
WSM.exe reconnect
WSM.exe uninstall
```

## Service behavior

The service enumerates WTS sessions, reuses an active/disconnected automation account session when permitted, and starts `mstsc.exe` to establish a session through Windows RDP. It reconciles every 30 seconds and reconnects only for the configured account. It never calls WTSDisconnectSession or process logoff for unrelated sessions.

Use the dedicated automation account for interactive sessions. The Windows service is configured as LocalSystem in the initial implementation; this minimizes setup friction but should be replaced with a least-privilege virtual/gMSA service identity after validating Credential Manager access for that identity.

## Logs

Structured logs: `C:\ProgramData\WindowsSessionManager\Logs`

Windows Event Log source: `WindowsSessionManager`

## Run a screenshot check in the interactive session

The WSM project creates/manages the Windows session; it does not execute Python jobs. A separate sample is provided for validating that an interactive automation desktop is usable:

```powershell
cd .\examples\ScreenshotAutomation
py -3 -m pip install --upgrade pip playwright
py -3 -m playwright install chromium
py -3 .\google_screenshot.py --output-dir .\screenshots
.\setup_task.ps1 -StartTime "09:30" -Once
schtasks.exe /Run /TN "WSM-Google-Screenshot"
.\check_task.ps1
```

Run this from the automation account's interactive desktop after WSM has established that session. See [the screenshot example](/c:/Users/azureuser/.copilot/chats/c6d956ce-48d5-409a-8c5d-8d6d781795e3/examples/ScreenshotAutomation/README.md) for daily scheduling and verification details.
