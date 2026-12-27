@echo off
rem Genera dist\habit-plus.exe. Solo hace falta para publicar una version nueva.
cd /d "%~dp0.."
if not exist .venv\Scripts\python.exe python -m venv .venv || goto error
.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check -r requirements.txt pyinstaller || goto error
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --log-level WARN portable\habit-plus.spec || goto error
echo Listo: dist\habit-plus.exe
goto :eof
:error
echo No se pudo generar el portable.
exit /b 1
