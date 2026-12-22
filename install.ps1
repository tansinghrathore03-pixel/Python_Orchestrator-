[CmdletBinding()]
param(
    [switch]$SkipPythonInstall
)

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
$VenvDir = Join-Path $ProjectRoot ".venv"
Set-Location $ProjectRoot

function Refresh-Path {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = (@($machinePath, $userPath, $env:Path) | Where-Object { $_ }) -join ";"
}

function Get-SuitablePython {
    $candidates = @(
        (Get-Command python.exe -ErrorAction SilentlyContinue),
        (Get-Command python -ErrorAction SilentlyContinue)
    )

    foreach ($candidate in $candidates | Where-Object { $_ }) {
        try {
            $version = & $candidate.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
            if ([version]$version -ge [version]"3.11") {
                return $candidate.Source
            }
        }
        catch {
        }
    }

    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) {
        foreach ($minor in 14, 13, 12, 11) {
            try {
                $pythonExe = & $py.Source "-3.$minor" -c "import sys; print(sys.executable)"
                if ($LASTEXITCODE -eq 0 -and (Test-Path $pythonExe)) {
                    return $pythonExe.Trim()
                }
            }
            catch {
            }
        }
    }

    $typicalRoots = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python"),
        (Join-Path ${env:ProgramFiles} "Python")
    )
    foreach ($root in $typicalRoots | Where-Object { $_ -and (Test-Path $_) }) {
        $pythonExe = Get-ChildItem $root -Filter python.exe -Recurse -ErrorAction SilentlyContinue |
            Where-Object {
                $version = & $_.FullName -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
                [version]$version -ge [version]"3.11"
            } |
            Select-Object -First 1
        if ($pythonExe) {
            return $pythonExe.FullName
        }
    }

    return $null
}

Write-Host "OpenOrchestrator prerequisite installer" -ForegroundColor Cyan

$pythonExe = Get-SuitablePython
if (-not $pythonExe) {
    if ($SkipPythonInstall) {
        throw "Python 3.11 or newer is required. Install Python 3.11+ and rerun this script."
    }

    $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
    if (-not $winget) {
        throw "Python 3.11+ was not found and winget is unavailable. Install Python 3.11+ manually and rerun this script."
    }

    Write-Host "Python was not found. Installing Python 3.13 with winget..." -ForegroundColor Yellow
    & $winget.Source install --id Python.Python.3.13 --exact --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        throw "Python installation failed."
    }

    Refresh-Path
    $pythonExe = Get-SuitablePython
}

if (-not $pythonExe) {
    throw "Python 3.11+ could not be located after installation."
}

$winget = Get-Command winget.exe -ErrorAction SilentlyContinue
$odbcInstalled = $false
foreach ($registryPath in @(
    "Registry::HKEY_LOCAL_MACHINE\SOFTWARE\ODBC\ODBCINST.INI",
    "Registry::HKEY_LOCAL_MACHINE\SOFTWARE\Wow6432Node\ODBC\ODBCINST.INI"
)) {
    if (Test-Path $registryPath) {
        $odbcInstalled = [bool](Get-ChildItem $registryPath -ErrorAction SilentlyContinue |
            Where-Object { $_.PSChildName -match "ODBC Driver .* for SQL Server" } |
            Select-Object -First 1)
        if ($odbcInstalled) { break }
    }
}
if (-not $odbcInstalled -and $winget) {
    Write-Host "Microsoft ODBC Driver for SQL Server was not detected. Installing version 18..." -ForegroundColor Yellow
    & $winget.Source install --id Microsoft.ODBCDriver.18ForSQLServer --exact --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Automatic ODBC driver installation failed. Install Microsoft ODBC Driver 18 for SQL Server manually if the project uses SQL Server."
    }
}

$version = & $pythonExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
Write-Host "Using Python $version at $pythonExe" -ForegroundColor Green

& $pythonExe -c "import tkinter" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "Python tkinter support is unavailable. Reinstall Python 3.11+ with tcl/tk and IDLE enabled."
}

if (-not (Test-Path $VenvDir)) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    & $pythonExe -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) {
        throw "Virtual environment creation failed."
    }
}

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    throw "Virtual environment Python executable was not created."
}

Write-Host "Installing/upgrading pip and project dependencies..." -ForegroundColor Cyan
& $VenvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "pip upgrade failed."
}
& $VenvPython -m pip install --upgrade -e ".[alembic,dev]"
if ($LASTEXITCODE -ne 0) {
    throw "Project dependency installation failed."
}

$Desktop = [Environment]::GetFolderPath("Desktop")
$WshShell = New-Object -ComObject WScript.Shell

function New-DesktopShortcut {
    param(
        [string]$Name,
        [string]$Arguments
    )

    $shortcutPath = Join-Path $Desktop "$Name.lnk"
    $shortcut = $WshShell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = $VenvPython
    $shortcut.Arguments = $Arguments
    $shortcut.WorkingDirectory = $ProjectRoot
    $shortcut.Description = "$Name for OpenOrchestrator"
    $shortcut.Save()
    Write-Host "Created desktop shortcut: $shortcutPath" -ForegroundColor Green
}

New-DesktopShortcut -Name "OpenOrchestrator Scheduler" -Arguments "-m OpenOrchestrator s"
New-DesktopShortcut -Name "OpenOrchestrator Orchestrator" -Arguments "-m OpenOrchestrator o"

Write-Host ""
Write-Host "Installation complete." -ForegroundColor Green
Write-Host "Virtual environment: $VenvDir"
Write-Host "Desktop shortcuts: OpenOrchestrator Scheduler and OpenOrchestrator Orchestrator"
