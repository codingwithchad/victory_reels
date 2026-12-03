# Victory Reels

> **⚠️ Prototype — never deployed.** Victory Reels has not been released or run in
> production. There are no real users and no production data. It was **built with
> AI assistance** (Claude Code as a pair programmer); product direction, design
> decisions, and review are the author's.

Victory Reels is a gym-centric fitness challenge app. A gym runs short, timed
challenges ("max pushups in 60 seconds", "longest plank"). Members record an
attempt on their phone, the reps are counted **on-device** with pose detection,
and the video is shared to a feed that only that gym's members can see.

## How it works

```mermaid
flowchart LR
    A[Flutter app<br/>camera + on-device<br/>rep counting] -- HTTPS + JWT --> N[nginx]
    N --> D[Django REST API]
    D --> P[(PostgreSQL)]
    D -- enqueue --> R[(Redis)] --> C[Celery worker]
    C -- transcode job --> V[Video processor<br/>FastAPI + FFmpeg]
    V --> M[(Media storage<br/>volume / S3)]
```

- **On-device rep counting.** Google ML Kit pose detection runs on the phone, so
  camera frames are never sent anywhere for counting. The count is an *assisted
  count*: the athlete confirms or corrects it, and both numbers travel with the
  video. See [docs/REP_COUNTING_DECISION.md](docs/REP_COUNTING_DECISION.md).
- **Private by default, post-to-unlock.** Only a challenge's participants see its
  attempts, and only after posting their own that day (BeReal-style). This is
  enforced by the API, not the app.
- **Sharing is opt-in on both sides.** The coach who creates a gym challenge can
  open it to the gym; each athlete then chooses per attempt whether every gym
  member may watch it. Only gym members can find and join a gym's challenges.

## Repository layout

| Path | What |
|---|---|
| [`app/`](app/) | Flutter mobile app (Android + iOS) |
| [`backend/`](backend/) | Django REST API: auth, onboarding, challenges, gyms, feeds, notifications |
| [`video-processor/`](video-processor/) | FastAPI service that transcodes uploads with FFmpeg |
| [`docker-compose.yml`](docker-compose.yml), [`nginx/`](nginx/) | The stack as it would be deployed |
| [`docs/`](docs/) | Deployment guide, design decisions, roadmap, test-data policy |
| [`CLAUDE.md`](CLAUDE.md) | Project context used by Claude Code during development |

## Running it locally

[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) walks through the whole stack: Postgres and
Redis in Docker, the API, worker and video processor, and the app on an Android phone over
USB. You'll need your own Firebase project for the app (`flutterfire configure`), because
Firebase config isn't committed.

```bash
# Backend tests (SQLite, no services needed)
cd backend && python manage.py test api --settings=RepBattleBackend.settings_test

# App tests
cd app && flutter test
```

## Security & privacy notes

- **No secrets in this repository.** Configuration comes from environment variables
  ([`.env.example`](.env.example)), and production settings refuse to start without
  them. The repository's history was cleaned before publication.
- Passwords are only ever stored hashed (Django's PBKDF2), and Django's password
  validators run on sign-up, reset, and change.
- Who-can-see-what lives in one place
  ([`backend/api/views/visibility.py`](backend/api/views/visibility.py)) and is
  covered by regression tests
  ([`test_privacy_regressions.py`](backend/api/tests/test_privacy_regressions.py)).
- **Test data stays out of git.** Placeholder images and volunteer exercise videos
  are kept privately. See [docs/TEST_DATA.md](docs/TEST_DATA.md).
- To report a vulnerability, see [SECURITY.md](SECURITY.md).

## Known limitations (it's a prototype)

- **Rep counting hasn't been validated with real users yet.** Pushup and plank
  validation videos are being recorded by consenting volunteers.
- Media files are served by unguessable URL rather than signed, expiring URLs.
  Signed URLs would come before any real launch.
- iOS hasn't been built or tested on a device yet.
- The friends system exists in the API but is hidden in the app. The gym is the
  social unit.

## License

No open-source license has been chosen yet, so all rights are reserved.
