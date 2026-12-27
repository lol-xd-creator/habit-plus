@echo off
rem Prepara e inicia habit+ en http://localhost:8000
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv || goto error
.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check -r requirements.txt || goto error
.venv\Scripts\python.exe manage.py migrate -v 0 || goto error
echo habit+ listo en http://localhost:8000  (Ctrl+C para detener)
.venv\Scripts\python.exe manage.py runserver 8000
goto :eof
:error
echo No se pudo iniciar. Revisa el mensaje de arriba (se necesita Python 3.12 o superior).
pause
