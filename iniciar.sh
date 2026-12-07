#!/usr/bin/env bash
# Inicia Criterio Ciudadano en macOS / Linux
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "Creando entorno virtual..."
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q -r requirements.txt

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Se creó el archivo .env. Abrilo y agregá tus claves (ANTHROPIC_API_KEY, X_BEARER_TOKEN...)."
fi

echo ""
echo "Criterio Ciudadano corriendo en http://localhost:8000  (Ctrl+C para detener)"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
