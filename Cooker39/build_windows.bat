@echo off
REM Builds dist\CookerAnalyzer\CookerAnalyzer.exe
setlocal
cd /d "%~dp0"
call :findpython
if not defined PY goto :nopython
%PY% -m venv .venv-build || goto :fail
call .venv-build\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt || goto :fail
python setup_models.py || goto :fail
python -m unittest discover -s tests -t . || goto :fail
pyinstaller --noconfirm packaging\cooker.spec || goto :fail
if exist models xcopy /E /I /Y models dist\CookerAnalyzer\models >nul
echo.
echo Done: dist\CookerAnalyzer\CookerAnalyzer.exe
echo Keep the whole CookerAnalyzer folder together.
pause
exit /b 0

:fail
echo.
echo The build failed. The message above says why.
pause
exit /b 1

:findpython
REM Versions that can run the AI models come first; the others still run the app.
set "PY="
for %%V in (3.14 3.13 3.12 3.15 3.11 3) do if not defined PY py -%%V -c "import struct,sys; sys.exit(0 if sys.version_info[:2]>=(3,11) and struct.calcsize('P')==8 else 1)" >nul 2>&1 && set "PY=py -%%V"
if not defined PY python -c "import struct,sys; sys.exit(0 if sys.version_info[:2]>=(3,11) and struct.calcsize('P')==8 else 1)" >nul 2>&1 && set "PY=python"
exit /b 0

:nopython
echo.
echo This app needs 64-bit Python 3.11 or newer, and none was found.
echo.
echo Install it by pasting this into a Command Prompt:
echo     winget install Python.Python.3.14
echo Then run this file again.
echo.
pause
exit /b 1
