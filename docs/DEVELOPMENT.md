# Local development

How to run the whole stack on one Windows machine and use the app on an Android
phone over USB. Production deployment is a separate guide: [DEPLOYMENT.md](DEPLOYMENT.md).

## Where everything runs

| Piece | Runs in | Why |
|---|---|---|
| Postgres 16, Redis 7 | Docker (`docker-compose.dev.yml`) | Same images as production, isolated from other projects, easy to reset |
| Django API, Celery worker, video processor | WSL2 (Ubuntu) | Python and FFmpeg live here; the servers auto-reload while you code |
| Flutter build and install | Windows | The Android SDK and `adb` are installed on the Windows side |
| Phone → API | USB, via `adb reverse` | The phone's `localhost:8000` is forwarded to your PC, so no IP addresses or firewall rules |

```
Pixel ──USB── adb reverse ──► Windows localhost:8000 ──► WSL: Django ──► Docker: Postgres
                                                             │
                                                             └─► Docker: Redis ──► Celery ──► video processor (FFmpeg)
```

WSL2 uses NAT networking, so a phone on Wi-Fi can't reach a server inside WSL directly.
That's why an older version of this setup ran Django on Windows. `adb reverse` avoids
the problem entirely for a phone on a cable.

## One-time setup

**1. Docker Desktop.** Install it and enable it for your WSL distro: Docker Desktop →
Settings → Resources → WSL integration. Check from WSL with `docker version`.

If Postgres or Redis are also installed in WSL through apt, stop them so they don't hold
ports 5432 and 6379:

```bash
sudo systemctl disable --now postgresql redis-server
```

**2. Python environments** (in WSL, from the repo root):

```bash
sudo apt-get install -y python3-venv ffmpeg

cd backend
python3 -m venv venv
venv/bin/pip install -r requirements.txt
cd ../video-processor
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**3. Firebase config for the app.** It isn't committed (see the root README). From `app/`, run
`flutterfire configure` to generate `lib/firebase_options.dart`. The backend runs without
Firebase; push notifications are simply off unless `FCM_CREDENTIALS_FILE` is set.

**4. Flutter and Android on Windows.** Install Flutter and Android Studio, then accept the
SDK licenses in PowerShell: `flutter doctor --android-licenses`.

**5. The phone.** Turn on Developer options (Settings → About phone → tap *Build number* 7
times), then turn on USB debugging (Settings → System → Developer options). Plug it in and
tap **Allow** on the "Allow USB debugging?" prompt. `adb devices` should list it.

## Every session: the quick way

From a WSL tab in Windows Terminal, with the phone plugged in:

```bash
cd /mnt/e/code/victory_reels
scripts/dev-up.sh            # or: scripts/dev-up.sh --no-app
```

It starts Postgres and Redis, applies migrations, creates the demo accounts (below), and opens tabs for the API, the Celery
worker and the video processor. It also runs `adb reverse`, then opens a PowerShell tab
running `flutter run`. Each tab keeps a shell in its folder after you stop its server with
Ctrl+C, so you can read errors and restart with the up arrow. When you're done:
`scripts/dev-up.sh down`.

The manual steps below do the same thing one at a time.

## Every session: by hand

Open three WSL terminals and one PowerShell window.

**WSL terminal 1: databases and API**

```bash
cd /mnt/e/code/victory_reels
docker compose -f docker-compose.dev.yml up -d --wait

cd backend
source venv/bin/activate
export DJANGO_DEBUG=True SECRET_KEY=dev-only-secret
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

`DJANGO_DEBUG=True` matters: without it, the settings assume production and refuse to
start without a real `SECRET_KEY` and database password. Don't run plain
`docker compose up` for development either. That's the production stack, and it stops
until real secrets are set.

**WSL terminal 2: Celery worker** (picks up video-processing jobs from Redis)

```bash
cd /mnt/e/code/victory_reels/backend
source venv/bin/activate
export DJANGO_DEBUG=True SECRET_KEY=dev-only-secret
celery -A RepBattleBackend worker --loglevel=info
```

**WSL terminal 3: video processor**

```bash
cd /mnt/e/code/victory_reels/video-processor
source .venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8001 --reload
```

It reads and writes `backend/media/` by default, and Django expects it on port 8001, so no
environment variables are needed.

**PowerShell: install and run the app on the phone**

```powershell
cd E:\code\victory_reels\app
adb reverse tcp:8000 tcp:8000
flutter pub get
flutter run --dart-define=BASE_URL=http://localhost:8000
```

`adb reverse` is reset when you unplug the phone, so run it again after reconnecting.
Plain HTTP to `localhost` is allowed in **debug builds only**
(`android/app/src/debug/res/xml/network_security_config.xml`); release builds are HTTPS-only.

### Demo accounts

So you can log in and show the app right away, without going through sign-up:

```bash
cd backend
DJANGO_DEBUG=True SECRET_KEY=dev-only-secret venv/bin/python manage.py seed_demo
```

It creates **Victory Demo Gym** with three members (`demo`, `alex`, `sam`, all with the
password `VictoryDemo!2026`) and three active challenges: pushups, squats and plank. It's
safe to run again, and `scripts/dev-up.sh` runs it for you. It only runs with
`DJANGO_DEBUG=True`, so it can't touch a production database. Pick your own password with
`--password`.

### Stopping

Press Ctrl+C in each terminal, then:

```bash
docker compose -f docker-compose.dev.yml down       # keeps the database
docker compose -f docker-compose.dev.yml down -v    # also wipes it
```

## Tests

```bash
# Backend, on SQLite (no services needed)
cd backend && venv/bin/python manage.py test api --settings=RepBattleBackend.settings_test

# Backend, against the dev Postgres container (needs it running)
cd backend && DJANGO_DEBUG=True SECRET_KEY=dev-only-secret venv/bin/python manage.py test api

# App
cd app && flutter test
```

## After changing a model

```bash
cd backend
DJANGO_DEBUG=True SECRET_KEY=dev-only-secret venv/bin/python manage.py makemigrations api
DJANGO_DEBUG=True SECRET_KEY=dev-only-secret venv/bin/python manage.py migrate
```

Check that a new migration also applies to a **fresh** Postgres database
(`docker compose -f docker-compose.dev.yml down -v`, then `up` and `migrate`). SQLite,
which the tests use, accepts some schema changes that Postgres refuses.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `SECRET_KEY environment variable must be set in production` | `DJANGO_DEBUG=True` isn't set in that terminal. Run the `export` line. |
| `connection to server at "localhost" ... port 5432 failed: Connection refused` | Postgres isn't running. Run `docker compose -f docker-compose.dev.yml up -d --wait`. |
| `password authentication failed for user "victoryreels"` | Something other than the container is on port 5432, usually an apt-installed Postgres. Stop it (see one-time setup). |
| `docker: command not found` in WSL | Docker Desktop isn't running, or WSL integration is off for this distro. |
| `required variable DB_PASSWORD is missing a value` | You ran the production `docker-compose.yml`. Use `-f docker-compose.dev.yml`. |
| Upload stays at `PROCESSING` | Celery or the video processor isn't running. Check terminals 2 and 3. |
| App shows connection errors | Re-run `adb reverse tcp:8000 tcp:8000`, and check that `runserver` is up. |
| Videos won't play in the app | Make sure it's a debug build (`flutter run`), which allows HTTP to localhost. |

## Testing with friends

This setup only reaches a phone on a USB cable. For friends' phones, the backend has to be
reachable over the internet (a deployed server or a tunnel). iPhones also need an iOS
build, which requires a Mac, plus an Apple Developer account to distribute it through TestFlight.
