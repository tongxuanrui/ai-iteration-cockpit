@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "delivery_orchestrator\__main__.py" (
  echo Extract the entire ZIP before starting the demo.
  goto failed
)
set "runner=py -3"
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 goto ready
set "runner=python"
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 goto ready
set "runner=python3"
python3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if not errorlevel 1 goto ready
echo Install Python 3.11 or later, then reopen this file.
goto failed

:ready
echo Keep this window open. If the browser does not open, visit the local URL below.
%runner% -m delivery_orchestrator demo --full --ui
if errorlevel 1 goto failed
popd
exit /b 0

:failed
popd
pause
exit /b 1
