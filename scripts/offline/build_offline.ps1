param(
    [string]$OutputRoot = 'D:\WorkBuddy\2026-12-20-17-22-35\offline',
    [string]$PipIndex = 'https://pypi.org/simple',
    [string]$Version = '1.3.1'
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$Python = Join-Path $RepoRoot '.venv\Scripts\python.exe'
$Launcher = Join-Path $RepoRoot 'scripts\offline\launcher.py'
$DistDir = Join-Path $RepoRoot 'app\dist'
$PracticeFile = Join-Path $RepoRoot 'app\src\fixtures\practice-cases.json'
$Quickstart = Join-Path $RepoRoot 'docs\offline\quickstart.md'

foreach ($Required in @($Python, $Launcher, $DistDir, $PracticeFile, $Quickstart)) {
    if (-not (Test-Path -LiteralPath $Required)) {
        throw "离线构建前置缺失：$Required"
    }
}

New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null
$VersionSuffix = $Version -replace '[^0-9A-Za-z._-]', '-'
$PyInstallerRoot = Join-Path $OutputRoot "_pyinstaller-v$VersionSuffix"
$PyDist = Join-Path $PyInstallerRoot 'dist'
$PyWork = Join-Path $PyInstallerRoot 'work'
$PySpec = Join-Path $PyInstallerRoot 'spec'
New-Item -ItemType Directory -Path $PyDist, $PyWork, $PySpec -Force | Out-Null

& $Python -c 'import importlib.util, sys; sys.exit(0 if importlib.util.find_spec(''PyInstaller'') else 1)'
if ($LASTEXITCODE -ne 0) {
    & $Python -m pip install --index-url $PipIndex pyinstaller
    if ($LASTEXITCODE -ne 0) {
        throw 'PyInstaller 安装失败，未能产出 exe'
    }
}

$PyInstallerArgs = @(
    '-m', 'PyInstaller',
    '--noconfirm',
    '--clean',
    '--onefile',
    '--name', 'StepWhere-Offline',
    '--distpath', $PyDist,
    '--workpath', $PyWork,
    '--specpath', $PySpec,
    '--add-data', "$DistDir;app/dist",
    '--add-data', "$(Join-Path $RepoRoot 'eval\cases');eval/cases",
    '--add-data', "$(Join-Path $RepoRoot 'server\prompts');server/prompts",
    '--add-data', "$PracticeFile;app/src/fixtures",
    '--collect-submodules', 'uvicorn',
    '--hidden-import', 'server.main',
    $Launcher
)

& $Python @PyInstallerArgs
if ($LASTEXITCODE -ne 0) {
    throw 'PyInstaller 构建失败，未能产出 exe'
}

$BuiltExe = Join-Path $PyDist 'StepWhere-Offline.exe'
if (-not (Test-Path -LiteralPath $BuiltExe)) {
    throw 'PyInstaller 已返回成功，但未找到 StepWhere-Offline.exe'
}

$PackageDir = (Join-Path $OutputRoot "StepWhere-Offline-win64-v$VersionSuffix").ToString()
New-Item -ItemType Directory -Path $PackageDir -Force | Out-Null
Copy-Item -LiteralPath $BuiltExe -Destination (Join-Path $PackageDir 'StepWhere-Offline.exe') -Force
$QuickstartText = [IO.File]::ReadAllText($Quickstart, [Text.Encoding]::UTF8)
$QuickstartText = $QuickstartText.Replace(
    'StepWhere-Offline-win64.zip',
    "StepWhere-Offline-win64-v$VersionSuffix.zip"
)
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[IO.File]::WriteAllText(
    (Join-Path $PackageDir 'quickstart.md'),
    $QuickstartText,
    $Utf8NoBom
)

$StartBat = @'
@echo off
setlocal
cd /d "%~dp0"
"%~dp0StepWhere-Offline.exe" %*
if errorlevel 1 pause
'@
$LanBat = @'
@echo off
setlocal
cd /d "%~dp0"
"%~dp0StepWhere-Offline.exe" --lan %*
if errorlevel 1 pause
'@
$PracticeLanBat = @'
@echo off
setlocal
cd /d "%~dp0"
"%~dp0StepWhere-Offline.exe" --lan %*
if errorlevel 1 pause
'@
Set-Content -LiteralPath (Join-Path $PackageDir 'start-offline.bat') -Value $StartBat -Encoding ASCII -Force
Set-Content -LiteralPath (Join-Path $PackageDir 'start-offline-lan.bat') -Value $LanBat -Encoding ASCII -Force
Set-Content -LiteralPath (Join-Path $PackageDir 'start-practice-lan.bat') -Value $PracticeLanBat -Encoding ASCII -Force

$ZipPath = Join-Path $OutputRoot "StepWhere-Offline-win64-v$VersionSuffix.zip"
Compress-Archive -Path $PackageDir -DestinationPath $ZipPath -Force

$Exe = Get-Item -LiteralPath (Join-Path $PackageDir 'StepWhere-Offline.exe')
$Zip = Get-Item -LiteralPath $ZipPath
[pscustomobject]@{
    PackageDir = $PackageDir
    ExePath = $Exe.FullName
    ExeBytes = $Exe.Length
    ExeSha256 = (Get-FileHash -LiteralPath $Exe.FullName -Algorithm SHA256).Hash.ToLower()
    ZipPath = $Zip.FullName
    ZipBytes = $Zip.Length
    ZipSha256 = (Get-FileHash -LiteralPath $Zip.FullName -Algorithm SHA256).Hash.ToLower()
} | Format-List
