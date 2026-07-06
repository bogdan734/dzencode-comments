# RUNBOOK — запуск и проверка

Полный сценарий: от чистой машины до работающего стенда. Все команды — из
корня репозитория.

---

## Часть 1 · Предварительная настройка (~10 мин один раз)

### 1.1 Установить окружение

```bash
# Docker Desktop
brew install --cask docker
# запустить Docker Desktop.app → дождаться «Docker Desktop is running»
```

### 1.2 Клонировать

```bash
git clone https://github.com/bogdan734/dzencode-comments.git
cd dzencode-comments
```

### 1.3 Env

```bash
cp .env.example .env
# для локального стенда дефолты рабочие, ничего менять не нужно
```

---

## Часть 2 · Первый запуск (~5 мин)

### 2.1 Собрать и поднять

```bash
docker compose up --build -d
```

Что произойдёт (первый раз, ~3–5 мин):
- postgres:16-alpine, redis:7-alpine, rabbitmq:3.13, elasticsearch:8.15.1 — pull
- backend Dockerfile соберётся (pip install requirements.txt)
- frontend Dockerfile соберётся (npm install + vite build → nginx)
- web-контейнер прогонит `python manage.py migrate` автоматически
- Elasticsearch health check ждёт ~30 сек до green/yellow

### 2.2 Проверить, что всё поднялось

В Docker Desktop → **Containers** должно быть 7 зелёных:
- `dzencode-comments-db-1`
- `dzencode-comments-redis-1`
- `dzencode-comments-rabbitmq-1`
- `dzencode-comments-elasticsearch-1`
- `dzencode-comments-web-1`
- `dzencode-comments-worker-1`
- `dzencode-comments-frontend-1`

CLI-проверка:

```bash
docker compose ps
curl -s http://localhost:8000/api/comments/ | head -c 200
curl -s http://localhost:8000/api/captcha/ | head -c 200
curl -s http://localhost:9200/_cluster/health
curl -s http://localhost:8080 | head -c 100   # frontend
```

Ожидаемое:
- `/api/comments/` → `{"count":0,"next":null,"previous":null,"results":[]}`
- `/api/captcha/` → `{"key":"...","image_url":"..."}`
- ES → `{"cluster_name":"docker-cluster","status":"yellow" ...}`
- frontend → `<!doctype html>...`

### 2.3 Если что-то красное

```bash
docker compose logs web         # Django ошибки
docker compose logs worker      # Celery ошибки
docker compose logs elasticsearch | tail -30
```

Частые проблемы:
- **ES OOM** → в `docker-compose.yml` уменьшить `ES_JAVA_OPTS: "-Xms256m -Xmx256m"`
  для слабых машин
- **worker не стартует** → подожди 15 сек, RabbitMQ healthcheck занимает время
- **web ImportError** → пересобрать: `docker compose build --no-cache web`

### 2.4 Создать суперпользователя (для админки)

```bash
docker compose exec web python manage.py createsuperuser
```

### 2.5 Засеять данные (для проверки пагинации нужно ≥26 комментов)

```bash
docker compose exec web python manage.py shell < scripts/seed.py
```

Проверить:
```bash
curl -s "http://localhost:8000/api/comments/?page=1" | python3 -c "
import sys, json; d = json.load(sys.stdin); print('count:', d['count'])"
```

Должно быть `count: 30` или больше.

---

## Часть 3 · Точки входа

| URL | Что |
| --- | --- |
| http://localhost:8080/ | Vue SPA (форма, каскад, сортировка, пагинация, lightbox) |
| http://localhost:8000/api/ | REST API (DRF) |
| http://localhost:8000/graphql/ | GraphiQL playground |
| http://localhost:8000/admin/ | Django admin |
| http://localhost:8000/metrics | Prometheus |
| http://localhost:15672/ | RabbitMQ Management (comments/comments) |
| http://localhost:9200/_cat/indices?v | Elasticsearch индексы |

Проверка WebSocket: открыть `localhost:8080` в двух окнах браузера,
запостить коммент в одном — во втором он появится без перезагрузки.

---

## Часть 4 · Полезные команды

```bash
# запуск/остановка
docker compose up -d --build
docker compose stop
docker compose down -v            # полная очистка volumes

# статус
docker compose ps
docker compose logs -f web worker

# админка + seed
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py shell < scripts/seed.py

# смок-тест API
curl -s http://localhost:8000/api/comments/ | jq
curl -s http://localhost:8000/api/captcha/  | jq
curl -s "http://localhost:8000/api/search/?q=hello" | jq
curl -s http://localhost:8000/metrics | head -20

# JWT
curl -s -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"<your password>"}' | jq

# Redis
docker compose exec redis redis-cli KEYS 'comments:top:*'
docker compose exec redis redis-cli KEYS 'idem:*'

# Elasticsearch
curl -s http://localhost:9200/_cat/indices?v
curl -s http://localhost:9200/comments-v1/_count | jq

# нагрузочный
locust -f loadtest/locustfile.py --host=http://localhost:8000 \
  --users 100 --spawn-rate 10 --run-time 60s --headless --only-summary

# тесты
docker compose exec web pytest -q
```

---

## Часть 5 · Troubleshooting

- **web не поднимается** — `docker compose logs db`. Обычно psycopg ждёт postgres.
  Подожди 20 сек, `docker compose restart web`.
- **worker не берёт таски** — проверь RabbitMQ на `localhost:15672`
  (comments/comments), очереди `images`/`notifications`/`search` появятся
  после первого коммента.
- **ES health красный** — `curl localhost:9200/_cluster/health`; single-node режим
  всегда yellow, red — нехватка памяти, поднять `-Xmx` в compose до 1g.
- **WS не приходят** — DevTools → Network → WS, проверь handshake
  на `/ws/comments/`, ищи 101 Switching Protocols. Если 404 — nginx conf не
  проксирует upgrade.
- **CAPTCHA не решается** — нажми ↻ рядом с картинкой, будет новая.
- **429 на POST** — сработал rate-limit (10/min per IP);
  `docker compose exec redis redis-cli FLUSHALL` сбросит.
- **frontend blank** — Cmd+Shift+R. Если /api/ через nginx не идёт —
  `docker compose logs frontend`.

Полный ресет стенда:

```bash
docker compose down -v
docker compose up -d --build
sleep 20   # дать ES прогреться
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py shell < scripts/seed.py
```

---

## Часть 6 · Деплой

- **Hetzner (single VPS + Caddy)** → `deploy/hetzner/README.md`
- **AWS (Fargate/RDS/OpenSearch/S3+CloudFront)** → `deploy/aws/README.md`
