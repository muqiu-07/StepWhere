@echo off
setlocal EnableExtensions
title StepWhere 演练模式 - 局域网启动（本地规则）

rem ---- 定位仓库 ----
set "REPO="
if exist "%~dp0server\main.py" set "REPO=%~dp0"
if not defined REPO if exist "%~dp0..\server\main.py" set "REPO=%~dp0.."
if not defined REPO if exist "%~dp0..\..\server\main.py" set "REPO=%~dp0..\.."
if not defined REPO (
  echo [错误] 找不到 StepWhere 仓库（需要 server\main.py）。请把本脚本放到仓库根目录后再运行。
  pause
  exit /b 1
)
set "PY=%REPO%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

set "STEPWHERE_PRACTICE_FILE=%REPO%\app\src\fixtures\practice-cases.json"
if not exist "%STEPWHERE_PRACTICE_FILE%" (
  echo [错误] 找不到演练题库：%STEPWHERE_PRACTICE_FILE%
  pause
  exit /b 1
)
if exist "%REPO%\app\dist\index.html" (
  set "STEPWHERE_STATIC_DIR=%REPO%\app\dist"
) else (
  echo [警告] 未找到 app\dist\index.html：手机浏览器打开首页会 404。
  echo        请先在 app 目录执行 npm run build，再重新运行本脚本。
)
set "STEPWHERE_CORS_ORIGINS=*"
set "STEPWHERE_RATE_LIMIT_PER_MIN=0"
set "STEPWHERE_DAILY_DIAGNOSE_LIMIT=0"
set "PORT=8000"
if not "%~1"=="" set "PORT=%~1"
if "%~1"=="" (
  set "FOUND="
  for %%P in (8000 8001 8002 8003 8004 8005 8006 8007 8008 8009 8010) do (
    if not defined FOUND (
      netstat -ano | findstr /C:":%%P " | findstr /C:"LISTENING" >nul
      if errorlevel 1 (
        set "PORT=%%P"
        set "FOUND=1"
      )
    )
  )
  if not defined FOUND (
    echo [错误] 8000-8010 端口都被占用，请先关闭占用端口的程序。
    pause
    exit /b 1
  )
  if not "%PORT%"=="8000" echo [提示] 端口 8000 被占用，已自动改用端口 %PORT%。
)

echo StepWhere 演练模式（局域网）· 本地规则 · 练习数据仅存本机，不计入评测
echo.
echo 正在探测本机局域网 IP ...
"%PY%" -c "import socket;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.connect(('8.8.8.8',80));print(s.getsockname()[0])" > "%TEMP%\stepwhere_lan_ip.txt" 2>nul
set /p LANIP=<"%TEMP%\stepwhere_lan_ip.txt"
if not defined LANIP set "LANIP=127.0.0.1"
echo.
echo 手机与电脑连同一 Wi-Fi / 热点，手机浏览器打开：
echo     http://%LANIP%:%PORT%/#/practice
echo 或在手机 App 顶部「服务器地址」填：http://%LANIP%:%PORT%  再点「保存并重试」
echo 本机浏览器：http://127.0.0.1:%PORT%/#/practice
echo.
echo 已设：演练题库 + 前端静态托管 app\dist（手机浏览器直接打开首页）；CORS=*；限流关（0）；不设模型 key。
echo 用完按 Ctrl+C 或关闭本窗口；后端运行期间手机才能连。
echo.

pushd "%REPO%"
"%PY%" -m uvicorn server.main:app --host 0.0.0.0 --port %PORT%
if errorlevel 1 (
  echo.
  echo [提示] 启动失败：端口可能被占用，换端口重试：start-practice-lan.bat 8001
  pause
)
popd
endlocal
