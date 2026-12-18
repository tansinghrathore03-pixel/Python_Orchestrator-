$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$buildTools = Join-Path $projectRoot "build-tools"
$wixDirectory = Join-Path $buildTools "wix"
$pythonDirectory = Join-Path $buildTools "python"
$runtimeDirectory = Join-Path $projectRoot "dist\OpenOrchestrator\runtime"
$pythonZip = Join-Path $env:TEMP "python-3.13.0-embed-amd64.zip"
$pythonUrl = "https://www.python.org/ftp/python/3.13.0/python-3.13.0-embed-amd64.zip"
$outputDirectory = Join-Path $projectRoot "dist"
$msiPath = Join-Path $outputDirectory "OpenOrchestrator-1.0.0.msi"
$pythonHome = & (Join-Path $projectRoot "orchestrator\Scripts\python.exe") `
    -c "import sys; print(sys.base_prefix)"
$env:TCL_LIBRARY = Join-Path $pythonHome "tcl\tcl8.6"
$env:TK_LIBRARY = Join-Path $pythonHome "tcl\tk8.6"

Set-Location $projectRoot

if (-not (Test-Path (Join-Path $wixDirectory "candle.exe"))) {
    throw "WiX binaries were not found in '$wixDirectory'."
}

Remove-Item -LiteralPath (Join-Path $projectRoot "build\OpenOrchestrator") -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath (Join-Path $projectRoot "dist\OpenOrchestrator") -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $msiPath -Force -ErrorAction SilentlyContinue

& (Join-Path $projectRoot "orchestrator\Scripts\python.exe") `
    -m PyInstaller `
    --clean `
    --noconfirm `
    (Join-Path $PSScriptRoot "OpenOrchestrator.spec")
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed."
}

if (-not (Test-Path $pythonDirectory)) {
    New-Item -ItemType Directory -Path $pythonDirectory | Out-Null
    Invoke-WebRequest -Uri $pythonUrl -OutFile $pythonZip
    Expand-Archive -LiteralPath $pythonZip -DestinationPath $pythonDirectory -Force
}

New-Item -ItemType Directory -Path $runtimeDirectory -Force | Out-Null
Get-ChildItem -LiteralPath $pythonDirectory | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $runtimeDirectory -Recurse -Force
}

$runtimeTclDirectory = Join-Path $runtimeDirectory "tcl"
New-Item -ItemType Directory -Path $runtimeTclDirectory -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $pythonHome "DLLs\_tkinter.pyd") -Destination $runtimeDirectory -Force
Copy-Item -LiteralPath (Join-Path $pythonHome "DLLs\tcl86t.dll") -Destination $runtimeDirectory -Force
Copy-Item -LiteralPath (Join-Path $pythonHome "DLLs\tk86t.dll") -Destination $runtimeDirectory -Force
Copy-Item -LiteralPath (Join-Path $pythonHome "tcl\tcl8.6") -Destination $runtimeTclDirectory -Recurse -Force
Copy-Item -LiteralPath (Join-Path $pythonHome "tcl\tk8.6") -Destination $runtimeTclDirectory -Recurse -Force
$runtimeTkinterDirectory = Join-Path $runtimeDirectory "Lib\tkinter"
New-Item -ItemType Directory -Path $runtimeTkinterDirectory -Force | Out-Null
Get-ChildItem -LiteralPath (Join-Path $pythonHome "Lib\tkinter") | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $runtimeTkinterDirectory -Recurse -Force
}

$runtimeSitePackages = Join-Path $runtimeDirectory "Lib\site-packages"
New-Item -ItemType Directory -Path $runtimeSitePackages -Force | Out-Null
& (Join-Path $projectRoot "orchestrator\Scripts\python.exe") `
    -m pip install `
    --disable-pip-version-check `
    --target $runtimeSitePackages `
    $projectRoot
if ($LASTEXITCODE -ne 0) {
    throw "Could not install the application runtime."
}

$pythonPathFile = Join-Path $runtimeDirectory "python313._pth"
@"
python313.zip
.
Lib
Lib\site-packages
import site
"@ | Set-Content -LiteralPath $pythonPathFile -Encoding ASCII

$generatedWxs = Join-Path $PSScriptRoot "ApplicationFiles.wxs"
& (Join-Path $wixDirectory "heat.exe") `
    dir (Join-Path $projectRoot "dist\OpenOrchestrator") `
    -dr INSTALLFOLDER `
    -cg ApplicationFiles `
    -sreg `
    -sfrag `
    -srd `
    -ag `
    -var var.SourceDir `
    -out $generatedWxs
if ($LASTEXITCODE -ne 0) {
    throw "WiX Heat failed."
}

$objectsDirectory = Join-Path $PSScriptRoot "objects"
New-Item -ItemType Directory -Path $objectsDirectory -Force | Out-Null
& (Join-Path $wixDirectory "candle.exe") `
    -ext (Join-Path $wixDirectory "WixUtilExtension.dll") `
    -arch x64 `
    -dSourceDir="$((Join-Path $projectRoot "dist\OpenOrchestrator"))" `
    -out "$objectsDirectory\\" `
    (Join-Path $PSScriptRoot "OpenOrchestrator.wxs") `
    $generatedWxs
if ($LASTEXITCODE -ne 0) {
    throw "WiX Candle failed."
}

& (Join-Path $wixDirectory "light.exe") `
    -ext (Join-Path $wixDirectory "WixUtilExtension.dll") `
    -out $msiPath `
    (Join-Path $objectsDirectory "OpenOrchestrator.wixobj") `
    (Join-Path $objectsDirectory "ApplicationFiles.wixobj")
if ($LASTEXITCODE -ne 0) {
    throw "WiX Light failed."
}

Remove-Item -LiteralPath $generatedWxs -Force
Remove-Item -LiteralPath $objectsDirectory -Recurse -Force
Write-Host "Created $msiPath"
