# Load test — Locust

**Target profile (from ТЗ Middle+):** 1,000,000 comments, 100,000 users / 24h.
Average = ~1.15 req/s; realistic peak = ~50 rps (10× burst factor).
Test aims to sustain **200 rps mixed read/write** for 15 min with p95 ≤ 400 ms reads,
p95 ≤ 1 s writes, error rate < 0.5 %.

## Traffic mix
- 85 % list top comments (`GET /api/comments/?page=<random 1–40>`)
- 10 % view replies (`GET /api/comments/<id>/replies/`)
-  4 % preview (`POST /api/preview/`)
-  1 % create comment (`POST /api/comments/` with pre-fetched CAPTCHA)

The write ratio (1 %) matches "100k users / day, each posting ~1 comment" —
100k writes vs ~10M reads.

## Run

```bash
pip install locust
locust -f loadtest/locustfile.py --host=http://localhost:8000
# UI at http://localhost:8089
```

Headless CI-style run:
```bash
locust -f loadtest/locustfile.py --host=http://localhost:8000 \
  --users 200 --spawn-rate 20 --run-time 15m --headless --csv=out/lt
```

## Scaling checklist

Before running against a "real" cluster:

1. Bump `DATABASE_URL_REPLICA` → routes reads to a replica (see `PrimaryReplicaRouter`).
2. Increase daphne workers: `-w 4` per web pod, 3 pods behind the LB.
3. Increase Celery concurrency per queue (`-c 8`), separate pods per queue.
4. Warm Redis cache; drop TTL to 10 s if the top page changes fast.
5. Turn on Prometheus scrape (`/metrics`) and watch pg_stat_activity, redis
   memory, RabbitMQ queue depth, ES `search.query_current`.

## Expected findings

- Bottleneck moves from DB CPU (single node) → app-server CPU (with replica).
- CAPTCHA store growth requires a periodic Celery beat cleanup task.
- Attachment path saturates single-node disk; switch `USE_S3=1` before 500 rps.
