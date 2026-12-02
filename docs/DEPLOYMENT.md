# Victory Reels Backend — Deployment Guide

> **Prototype:** Victory Reels has never been deployed to production. This guide
> documents how the stack is designed to run, for reviewers and future use.

Django REST API + video processing microservice for the Victory Reels fitness app.

---

## Production Deployment

### Prerequisites

- A Linux server (Ubuntu 22.04+ recommended) with Docker and Docker Compose installed
- A domain pointed at your server's IP (e.g. `api.victoryreels.com`)
- Ports 80 and 443 open in your firewall

### 1. Clone the repo

```bash
git clone <your-repo-url>
cd victory-reels
```

### 2. Create your environment file

```bash
cp .env.example .env
```

Edit `.env` and fill in every value. Generate a strong secret key with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

At minimum, set:
- `SECRET_KEY` — long random string
- `DJANGO_ALLOWED_HOSTS` — your domain, e.g. `api.victoryreels.com`
- `DB_PASSWORD` — strong random password
- `CORS_ALLOWED_ORIGINS` — your Flutter app origin if applicable
- `SENTRY_DSN` — (optional) from sentry.io for error tracking

### 3. Build images

```bash
docker compose build
```

### 4. Obtain SSL certificate (first time only)

Start Nginx in HTTP-only mode first (comment out the HTTPS server block in
`nginx/nginx.conf`), then run:

```bash
docker compose up -d nginx certbot
docker compose run --rm certbot certonly \
  --webroot --webroot-path /var/www/certbot \
  -d api.victoryreels.com \
  --email your@email.com \
  --agree-tos --no-eff-email
```

Re-enable the HTTPS server block in `nginx/nginx.conf`, then restart Nginx:

```bash
docker compose restart nginx
```

Certificates auto-renew via the certbot container (checks every 12 hours).

### 5. Start all services

```bash
docker compose up -d
```

This starts: PostgreSQL, Redis, Django API (with auto-migration), Celery worker,
video processor, Nginx (reverse proxy + SSL), and certbot (auto-renewal).

### 6. Verify

```bash
curl https://api.victoryreels.com/health/
# {"status": "ok"}
```

### 7. Create a superuser (optional)

```bash
docker compose exec api python manage.py createsuperuser
```

---

## Development (local)

```bash
cd backend

# Linux/Mac
python3 -m venv venv && source venv/bin/activate
# Windows PowerShell
python -m venv venv && .\venv\Scripts\Activate.ps1

pip install -r requirements.txt
export DJANGO_MEDIA_ROOT="$(pwd)/media"
export DJANGO_DEBUG=True
export SECRET_KEY=dev-only-secret
export VIDEO_PROCESSOR_URL="http://127.0.0.1:8001/process/"
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

Video processing service:

```bash
cd video-processor

# Linux/Mac
python3 -m venv .venv && source .venv/bin/activate
# Windows PowerShell
python -m venv .venv && .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
export RAW_MEDIA_ROOT="/path/to/victory-reels/backend/media"
export PROCESSED_MEDIA_ROOT="/path/to/victory-reels/backend/media/processed_videos"
uvicorn main:app --host 127.0.0.1 --port 8001 --reload
```

### Running tests

```bash
cd backend
SECRET_KEY=test-key DJANGO_DEBUG=True python manage.py test --settings=RepBattleBackend.settings_test
```

---

## Services Overview

| Service | Port | Description |
|---|---|---|
| `db` | 5432 (internal) | PostgreSQL 16 |
| `redis` | 6379 (internal) | Celery broker |
| `api` | 8000 (internal) | Django + gunicorn |
| `celery` | — | Background task worker |
| `video_processor` | 8000 (internal) | FastAPI + FFmpeg |
| `nginx` | 80, 443 | Reverse proxy + SSL |
| `certbot` | — | Let's Encrypt auto-renewal |

All services are internal except Nginx, which is the only public entry point.
