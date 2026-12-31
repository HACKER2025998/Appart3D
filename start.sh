#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker is required. Install Docker Engine with the Compose plugin, then run this script again." >&2
  exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "Docker Compose v2 is required (the 'docker compose' command)." >&2
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "Docker is installed but its engine is not running. Start Docker and retry." >&2
  exit 1
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example. Add SMTP settings there when you want OTP emails delivered." 
fi

echo "Building and starting the Appart3D API and frontend..."
docker compose up --build -d

for attempt in $(seq 1 60); do
  if curl --silent --fail http://127.0.0.1:8000/api/health >/dev/null \
    && curl --silent --fail http://127.0.0.1:5173/ >/dev/null; then
    echo
    echo "Appart3D is ready: http://localhost:5173"
    echo "API documentation: http://localhost:8000/docs"
    echo "Stop the services with: docker compose down"
    if command -v xdg-open >/dev/null 2>&1; then
      xdg-open http://localhost:5173 >/dev/null 2>&1 || true
    elif command -v open >/dev/null 2>&1; then
      open http://localhost:5173 >/dev/null 2>&1 || true
    fi
    exit 0
  fi
  sleep 2
done

echo "Appart3D did not become ready. Recent container logs:"
docker compose logs --tail=80
exit 1
