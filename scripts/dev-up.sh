#!/usr/bin/env bash
# Start the local dev stack in Windows Terminal tabs (WSL2). See docs/DEVELOPMENT.md.
#
#   scripts/dev-up.sh              start everything:
#                                    - Postgres + Redis in Docker, migrations, demo accounts
#                                    - tabs for the API, Celery worker and video processor
#                                    - adb reverse for a USB-connected phone
#                                    - a PowerShell tab running `flutter run`
#   scripts/dev-up.sh --no-app     same, without the Flutter tab
#   scripts/dev-up.sh down         stop the Docker databases (data kept)
#
# Each tab stays open with a shell in the right folder after its server stops (Ctrl+C),
# so you can read errors and restart it with the up arrow.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SELF="$ROOT/scripts/dev-up.sh"
COMPOSE=(docker compose -f "$ROOT/docker-compose.dev.yml")
# The challenge day turns over at midnight Pacific (the test group is around Seattle).
DEV_ENV=(DJANGO_DEBUG=True SECRET_KEY=dev-only-secret DJANGO_TIME_ZONE=America/Los_Angeles)

# Run one service in the current terminal, then leave an interactive shell behind.
run_service() {
  case "$1" in
    api)
      cd "$ROOT/backend"
      export "${DEV_ENV[@]}"
      source venv/bin/activate
      python manage.py runserver 0.0.0.0:8000 || true
      ;;
    celery)
      cd "$ROOT/backend"
      export "${DEV_ENV[@]}"
      source venv/bin/activate
      celery -A RepBattleBackend worker --loglevel=info || true
      ;;
    processor)
      cd "$ROOT/video-processor"
      source .venv/bin/activate
      uvicorn main:app --host 127.0.0.1 --port 8001 --reload || true
      ;;
  esac
  # Keep the tab open in the service's folder. The venv's PATH and the dev env vars
  # are exported, so they carry over into this shell.
  exec bash -i
}

case "${1:-}" in
  api|celery|processor) run_service "$1" ;;
  down)
    "${COMPOSE[@]}" down
    exit 0
    ;;
  ""|--no-app) ;;
  *)
    echo "usage: scripts/dev-up.sh [--no-app | down]" >&2
    exit 2
    ;;
esac

for cmd in docker wt.exe; do
  if ! command -v "$cmd" >/dev/null; then
    echo "error: '$cmd' not found." >&2
    [ "$cmd" = docker ] && echo "Start Docker Desktop and enable WSL integration for this distro." >&2
    [ "$cmd" = wt.exe ] && echo "This script opens Windows Terminal tabs; run the steps in docs/DEVELOPMENT.md by hand instead." >&2
    exit 1
  fi
done

# Docker Desktop links its Linux CLI into WSL only while it runs with WSL integration on.
# Without that link, bash falls through to the Windows docker.exe, which can't read WSL paths.
if [[ "$(command -v docker)" == /mnt/* ]]; then
  echo "error: 'docker' is the Windows CLI ($(command -v docker))." >&2
  echo "Start Docker Desktop and wait for 'Engine running'. If this persists, turn on" >&2
  echo "Settings > Resources > WSL integration for '${WSL_DISTRO_NAME:-this distro}', or run 'wsl --shutdown' and reopen." >&2
  exit 1
fi

for port in 8000 8001; do
  if ss -ltn | grep -q ":$port\b"; then
    echo "error: port $port is already in use. Is the stack already running?" >&2
    exit 1
  fi
done

echo "==> Starting Postgres and Redis"
"${COMPOSE[@]}" up -d --wait

echo "==> Applying migrations"
(cd "$ROOT/backend" && env "${DEV_ENV[@]}" venv/bin/python manage.py migrate --noinput -v0)

echo "==> Seeding demo accounts"
(cd "$ROOT/backend" && env "${DEV_ENV[@]}" venv/bin/python manage.py seed_demo)

echo "==> Opening tabs: API, Celery, Processor"
DISTRO="${WSL_DISTRO_NAME:?not running inside WSL}"
tab() { echo nt --title "$1" wsl.exe -d "$DISTRO" --cd "$ROOT" -- bash "$SELF" "$2"; }
# shellcheck disable=SC2046  # word splitting is intended: these are wt.exe arguments
wt.exe -w 0 $(tab API api) \; $(tab Celery celery) \; $(tab Processor processor)

if [ "${1:-}" != --no-app ]; then
  ADB="$(command -v adb.exe || true)"
  if [ -n "$ADB" ] && "$ADB" devices | tr -d '\r' | grep -qw device$; then
    echo "==> Phone found: forwarding its port 8000 to this machine"
    "$ADB" reverse tcp:8000 tcp:8000 >/dev/null
    echo "==> Opening App tab (PowerShell): flutter run"
    wt.exe -w 0 nt --title App -d "$(wslpath -w "$ROOT/app")" \
      powershell.exe -NoExit -Command flutter run --dart-define=BASE_URL=http://localhost:8000
  else
    echo "==> No phone connected (adb devices). Plug it in, then in PowerShell:"
    echo "      adb reverse tcp:8000 tcp:8000"
    echo "      flutter run --dart-define=BASE_URL=http://localhost:8000"
  fi
fi

echo "==> Done. API: http://localhost:8000   Stop: Ctrl+C in each tab, then scripts/dev-up.sh down"
