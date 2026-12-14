#!/usr/bin/env bash
# Деплой обоих репозиториев на VPS.
# Запускается вручную или из GitHub Actions по SSH.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BACKEND="$ROOT/roommate-backend"
FRONTEND="$ROOT/roommate-frontend"

# Не даём двум деплоям из разных репозиториев выполняться одновременно.
exec 9>/tmp/roommate-deploy.lock
flock -w 600 9

echo "==> Обновляем код"
cd "$BACKEND"
git pull --ff-only
cd "$FRONTEND"
git pull --ff-only

echo "==> Пересобираем и запускаем контейнеры"
cd "$BACKEND"
docker compose -f docker-compose.yml up -d --build --wait

echo "==> Статус контейнеров"
docker compose -f docker-compose.yml ps

echo "==> Проверка сайта"
for attempt in $(seq 1 30); do
  if curl -fsS --max-time 5 http://127.0.0.1/health >/dev/null 2>&1; then
    break
  fi
  if [ "$attempt" -eq 30 ]; then
    echo "Сайт не ответил за 60 секунд" >&2
    docker compose -f docker-compose.yml logs --tail=80 api >&2 || true
    exit 1
  fi
  sleep 2
done
curl -fsS --max-time 10 http://127.0.0.1/health

echo
echo "Деплой завершён."
