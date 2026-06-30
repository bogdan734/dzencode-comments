# dZENcode Comments SPA — Test Task

Cascading-comments SPA with image/text attachments, CAPTCHA, real-time updates via WebSocket, async tasks, and JWT auth.

## Stack

**Backend**
- Django 5 + Django REST Framework
- Django Channels (WebSocket, real-time new comments)
- Celery + Redis (async image resize, email events)
- PostgreSQL
- SimpleJWT (optional auth — anonymous comments allowed)
- bleach (HTML allowlist), Pillow (image resize), django-simple-captcha

**Frontend**
- Vue 3 + Vite + Pinia
- Axios, native WebSocket
- Lightbox via CSS modal + transition

**Infra**
- Docker Compose: web (Django+Daphne), worker (Celery), postgres, redis, frontend (nginx serving Vue build)

## Features

### Required
- Form: User Name (latin+digits), Email, Home page (URL, optional), CAPTCHA, Text
- Allowed HTML in Text: `<a href="" title="">`, `<code>`, `<i>`, `<strong>` (XHTML validated — tag closure check)
- Cascading replies (unlimited depth)
- Top-level comments table — sortable by User Name / Email / Date (asc + desc)
- Pagination 25/page
- Default order LIFO (newest first)
- XSS + SQLi protection (bleach + Django ORM)
- File attachments:
  - Image JPG/GIF/PNG → auto-resize to max 320×240 (proportional)
  - Text file TXT → max 100 KB
- Lightbox-style file preview
- Live preview without page reload
- HTML-tag insert buttons `[i] [strong] [code] [a]`
- Server + client validation

### Junior+ extras
- **Queue**: Celery tasks (image resize, email notifications)
- **Cache**: Redis caches top-level comment listing
- **Events**: Django signals broadcast new comments to WS group
- **JWT**: SimpleJWT (optional login — anonymous still allowed)

## Quick start

```bash
cp .env.example .env
docker compose up --build
# Frontend → http://localhost:8080
# API      → http://localhost:8000/api/
# Admin    → http://localhost:8000/admin/
```

## Layout

```
dzencode-comments/
├── backend/         # Django project
├── frontend/        # Vue 3 SPA
├── nginx/           # Vue build serve config
├── db/              # schema.sql + ER (MySQL Workbench)
├── docs/            # additional docs
├── docker-compose.yml
└── .env.example
```

## DB schema

See `db/schema.sql`. Compatible with MySQL Workbench import for ER diagram.

## Self-check

```bash
docker compose down -v
docker compose up --build
# verify frontend, post comment, see WS update in second tab, attach image
```
