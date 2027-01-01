@echo off
setlocal
cd /d "%USERPROFILE%\MR-FreeMirror" || exit /b 1
set "PYTHONUTF8=1"
set "PY=py -3"
where py >nul 2>nul || set "PY=python"
echo MR FreeMirror - Windows x64 - 0.9.0-alpha1
echo 1. Test isolato
echo 2. Abbina un sito di prova (demo)
echo 3. Avvia agente locale (Ctrl+C per fermare)
echo 4. Stato
echo 5. Esci
choice /c 12345 /n
if errorlevel 5 exit /b
if errorlevel 4 goto status
if errorlevel 3 goto startagent
if errorlevel 2 goto pair
if not errorlevel 1 exit /b
%PY% smoke.py
goto done
:pair
%PY% manage.py add demo
goto done
:startagent
%PY% agent.py
goto done
:status
%PY% agent.py --status
:done
pause
