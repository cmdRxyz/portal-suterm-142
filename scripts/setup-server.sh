#!/usr/bin/env bash
# Automated server bootstrap for Portal SUTERM Seccion 142 (Linux - Debian/Ubuntu).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

echo "=== 1. System dependencies ==="
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -y
  sudo apt-get install -y git curl python3 python3-venv python3-pip nodejs npm docker.io docker-compose-plugin
fi

if ! command -v ollama >/dev/null 2>&1; then
  echo "[INSTALL] Installing Ollama..."
  curl -fsSL https://ollama.com/install.sh | sh
fi

echo "=== 2. Environment file ==="
if [ ! -f "$REPO_ROOT/.env" ]; then
  cp "$REPO_ROOT/.env.example" "$REPO_ROOT/.env"
  echo "[WARN] Created .env from .env.example. Update production secrets before go-live!"
fi

echo "=== 3. Python virtual environment & pip requirements ==="
if [ ! -x "$REPO_ROOT/.venv/bin/python" ]; then
  python3 -m venv "$REPO_ROOT/.venv"
fi
"$REPO_ROOT/.venv/bin/python" -m pip install --upgrade pip
"$REPO_ROOT/.venv/bin/python" -m pip install -r "$REPO_ROOT/requirements.txt"

echo "=== 4. Frontend dependencies & production build ==="
(cd "$REPO_ROOT/frontend" && npm ci && npm run build)

echo "=== 5. Ollama RAG models ==="
ollama pull qwen3-embedding
ollama pull qwen3:0.6b

echo "=== 6. PostgreSQL 16 (Docker Compose) + Alembic + Seed ==="
docker compose up -d
sleep 3
(
  cd "$REPO_ROOT/backend"
  "$REPO_ROOT/.venv/bin/python" -m alembic upgrade head
  "$REPO_ROOT/.venv/bin/python" seed.py
)

echo "=== 7. Backend unit test verification ==="
(cd "$REPO_ROOT/backend" && "$REPO_ROOT/.venv/bin/python" -B -m unittest discover -s tests -v)

echo "[DONE] Server bootstrap complete. Review docs/DESPLIEGUE_SERVIDOR_CTM.md before go-live."
