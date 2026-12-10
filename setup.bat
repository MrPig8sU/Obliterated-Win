@echo off
rem Builds Obliterated: runtime\ (Python + PyTorch for NVIDIA GPUs + Heretic) and the Obliterated shortcut.
rem Needs Python 3.10-3.12 and Git. Downloads about 4 GB. Everything stays inside this folder.
setlocal
cd /d "%~dp0"
if not exist data\tmp mkdir data\tmp
set "TEMP=%~dp0data\tmp"
set "TMP=%~dp0data\tmp"
set "PIP_CACHE_DIR=%~dp0data\pip-cache"
set PYTHONNOUSERSITE=1

where git >nul 2>nul || (echo Git is needed to download Heretic: https://git-scm.com/download/win & goto fail)

if exist runtime\Scripts\python.exe goto packages
set "PY="
for %%V in (3.12 3.11 3.10) do if not defined PY py -%%V -c "" >nul 2>nul && set "PY=py -%%V"
if not defined PY python -c "import sys; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,12))" >nul 2>nul && set "PY=python"
if not defined PY (echo Python 3.10, 3.11 or 3.12 is needed: https://www.python.org/downloads/ & goto fail)
echo Creating runtime with %PY% ...
%PY% -m venv runtime || goto fail

:packages
set "RPY=runtime\Scripts\python.exe"
%RPY% -m pip install --upgrade pip || goto fail
echo Installing PyTorch with CUDA (large download)...
%RPY% -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128 || goto fail
echo Installing Heretic and the app's packages...
%RPY% -m pip install -r requirements.txt || goto fail

echo Downloading the GGUF tools (llama.cpp, about 70 MB)...
powershell -NoProfile -ExecutionPolicy Bypass -File app\get_llamacpp.ps1 || goto fail

echo Creating the Obliterated shortcut ...
powershell -NoProfile -ExecutionPolicy Bypass -File app\make_shortcut.ps1 || goto fail

echo Running the self-check...
%RPY% app\test_server.py || goto fail
echo.
echo Done. Start Obliterated (the shortcut in this folder).
pause
exit /b 0

:fail
echo.
echo Setup failed. See the message above.
pause
exit /b 1
