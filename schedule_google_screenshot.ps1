[CmdletBinding()]
param(
    [string]$Time = "07:00"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Script = Join-Path $ProjectRoot "examples\open_google_screenshot.py"
$TaskName = "OpenOrchestrator Google Screenshot"

if (-not (Test-Path $Python)) {
    throw "Virtual environment Python not found at '$Python'. Run install.ps1 first."
}
if (-not (Test-Path $Script)) {
    throw "Screenshot script not found at '$Script'."
}

try {
    $scheduleTime = [datetime]::ParseExact($Time, "HH:mm", $null)
}
catch {
    throw "Time must use 24-hour HH:mm format, for example 07:00."
}

$action = New-ScheduledTaskAction `
    -Execute $Python `
    -Argument "`"$Script`"" `
    -WorkingDirectory $ProjectRoot
$trigger = New-ScheduledTaskTrigger -Daily -At $scheduleTime
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -WakeToRun `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "Open Google and save a screenshot every day at $Time." `
    -Force | Out-Null

Write-Host "Scheduled '$TaskName' daily at $Time."
