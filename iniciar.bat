@echo off
REM Inicia Criterio Ciudadano en Windows
cd /d "%~dp0"

if not exist .venv (
  echo Creando entorno virtual...
  py -3 -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt

if not exist .env (
  copy .env.example .env >nul
  echo Se creo el archivo .env. Abrilo y agrega tus claves.
)

echo.
echo Criterio Ciudadano corriendo en http://localhost:8000  (Ctrl+C para detener)
start "" http://localhost:8000
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
