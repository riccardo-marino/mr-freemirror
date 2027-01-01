@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PY=py -3"
where py >nul 2>nul || set "PY=python"
%PY% install.py
if errorlevel 1 goto done
%PY% "%USERPROFILE%\MR-FreeMirror\smoke.py"
:done
pause
