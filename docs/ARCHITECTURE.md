# Architecture — Middle+ target

## Load profile (from ТЗ)

- **1,000,000** comments in the system
- **100,000** unique users per 24 h
- Read/write ratio (measured on comment sites): ~99:1 → **~1 M reads/day + ~10 k writes/day**
- Traffic is bursty: assume **10× peak** over the daily mean → peak ≈ **50 rps reads**, **1 rps writes**
- Attachment ratio: ~30 % of comments carry an image → peak **1 write with file / 3 s**

## Target SLOs

| Path                        | p95    | Error budget |
| --------------------------- | ------ | ------------ |
| `GET /api/comments/`        | 400 ms | 0.5 %        |
| `GET /api/comments/x/replies/` | 300 ms | 0.5 %        |
| `POST /api/comments/`       | 1 s    | 1 %          |
| WebSocket delivery latency  | 500 ms | best-effort  |

## System diagram (text)

```
 Vue SPA ──HTTPS──▶ nginx (LB) ──▶ N × daphne (ASGI) ──▶ Postgres primary
                                    │      │              │
                                    │      │              └──▶ Postgres replica (reads)
                                    │      ├──▶ Redis (cache + Channels + idempotency)
                                    │      ├──▶ RabbitMQ ──▶ Celery workers
                                    │      │                 ├─ images queue
                                    │      │                 ├─ notifications queue
                                    │      │                 └─ search queue ──▶ Elasticsearch
                                    │      └──▶ S3 (attachments) + CloudFront/CDN
                                    │
                                    └──WS──▶ Channels group "comments" (Redis pub/sub)
```

## Scaling levers

### 1. Postgres — the eventual bottleneck

- **Read replica** (`DATABASE_URL_REPLICA` env → `PrimaryReplicaRouter` routes reads).
- **Time-based partitioning** of `comments_comment` by `created_at` (monthly). At
  1 M rows partitioning is optional; wire it up around 10 M so pgvector-style
  index maintenance stays cheap. Migration template lives in
  `db/partitioning.sql` (skeleton — enable via manual DDL step).
- **PgBouncer** in transaction mode between app and DB when concurrency > 200.
- **Indexes** already declared on `created_at DESC`, `parent_id`, `user_name`,
  `email` — matches every allowed sort/filter path.
- Vacuum / auto-vacuum tuned for the write pattern; expected write rate is low
  enough that default settings suffice at 1 M rows.

### 2. Redis — caching + coordination

- **List cache**: `comments:top:v1:<ordering>:<page>` TTL 30 s. First request hits
  DB, subsequent 200 rps peak served from Redis with sub-ms latency.
- **Idempotency store**: `idem:<sha256(...)>` TTL 24 h, absorbs client retries
  and double-submits (see `comments/middleware.py`).
- **Channels layer**: pub/sub for WebSocket fan-out; single cluster serves
  hundreds of thousands of concurrent connections when using Redis 7 + sharded
  channels.

### 3. Message broker — RabbitMQ

- Celery on **AMQP** (RabbitMQ) with 3 named queues: `images`, `notifications`,
  `search`. Each queue can be scaled independently.
- Ack-late (`CELERY_TASK_ACKS_LATE = True`) ensures a killed worker re-queues in-flight tasks.
- `notifications` queue can absorb the email backlog when SMTP is slow, without
  blocking image resize.

### 4. Elasticsearch — search

- Comments indexed asynchronously by `index_comment_to_es` (queue `search`).
- Index sized `3 shards × 1 replica` — comfortable up to ~50 M docs.
- Search endpoint at `/api/search/?q=` with graceful DB fallback if ES is down.

### 5. Attachments — object storage + CDN

- Switch `USE_S3=1` in prod. Files go to S3 (or S3-compatible: MinIO, R2, DO Spaces).
- Set `AWS_S3_CUSTOM_DOMAIN` to a CloudFront/Cloudflare distribution so hot
  images are served from edge PoPs, freeing app-server bandwidth.

### 6. WebSocket fan-out

- `channels-redis` pushes new-comment events to all subscribers in one broker
  round-trip. Horizontal scaling of daphne pods works because Redis is the
  broker.
- **Backpressure**: consumers are unauthenticated read-only; drop slow clients
  after `CHANNEL_LAYER_CAPACITY` overflow (default 100).

### 7. Rate-limiting + idempotency

- POST /api/comments/ is rate-limited per IP (`RATE_LIMIT_POST_COMMENT`, default
  10/min). Blocks credential-stuffing-style spam bots without CAPTCHA farming.
- Idempotency middleware turns retries into cheap Redis reads.

### 8. Observability

- `/metrics` exposes Prometheus counters via `django_prometheus` (HTTP request
  latency, DB query counts, Celery signals).
- Suggested Grafana dashboards: request p95 by endpoint, Postgres pg_stat_activity,
  Redis memory + hit ratio, RabbitMQ queue depth, ES `search.query_current`.

## Cloud deployment

Two supported flavours (both in `deploy/`):

- **Hetzner CX32** — cheapest option, single-VPS single-compose. Fine for
  Junior+/Middle demo. See `deploy/hetzner/README.md`.
- **AWS** — see `deploy/aws/README.md`. Fargate + RDS + ElastiCache + Amazon MQ
  (RabbitMQ) + OpenSearch + S3 + CloudFront + ALB with sticky WS routing.

## Load test

Locust profile at `loadtest/locustfile.py`. See `loadtest/README.md` for how to
run and the traffic mix used.

## What is intentionally **not** included

- Real GDPR / user-deletion flow — outside the scope of a comment SPA test task.
- Multi-region active-active — 1 M msgs / 100 k users fits in one region.
- Anti-spam / anti-toxicity ML — CAPTCHA + rate-limit + bleach are the baseline.
