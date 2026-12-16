# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

Victory Reels is a **prototype** (never deployed) gym-centric fitness challenge app:
gyms run timed challenges (pushups, squats, plank), members record attempts with
on-device rep counting and share "Victory Reels" to a gym-private feed.

One repository, three components:

| Path | Component |
|---|---|
| `backend/` | Django REST API (`api/` app; Django project package is `RepBattleBackend`) |
| `video-processor/` | FastAPI + FFmpeg transcoding microservice |
| `app/` | Flutter mobile client |

Root: `docker-compose.yml` + `nginx/` (production stack), `docker-compose.dev.yml`
(dev Postgres + Redis only), `.env.example`, `docs/`. Local setup: `docs/DEVELOPMENT.md`.
Design context: `docs/REP_COUNTING_DECISION.md` (why counting is on-device),
`docs/ROADMAP.md` (historical plan), `docs/DEPLOYMENT.md`.

## Hard rules

- **No secrets in git.** Config comes from env vars (`.env.example`). Never commit
  `.env`, keystores, `key.properties`, Firebase files (`google-services.json`,
  `GoogleService-Info.plist`, `app/lib/firebase_options.dart`), or service-account JSON.
- **No test data or user media in git.** `test-data/` and `backend/media/` are
  gitignored; volunteer videos are consent-based (see `docs/TEST_DATA.md`).
- **Visibility is enforced server-side** in `backend/api/views/visibility.py`:
  private by default — only the challenge's participants (and its assigned coaches,
  `Challenge.coaches`, who see every reel unlocked), and other people's reels stay locked
  until you post that day. A reel reaches the rest of the gym only if
  the coach set `Challenge.open_to_gym` AND the athlete set `share_with_gym`.
  Locked reels must not include `video`/`caption`/counts (incl. the coach's ruling) in API responses. New endpoints
  that return challenge content must use these helpers, with tests in
  `backend/api/tests/test_privacy_regressions.py`.
- Passwords are only ever stored hashed on `UserProfile`; onboarding records never hold them.

## Backend (Django REST Framework)

- JWT auth (`rest_framework_simplejwt`); default permission `IsAuthenticated`.
- Models (`api/models/`): UserProfile, Challenge, ChallengeParticipant, ChallengeDemo, ChallengeFeed,
  ChallengeInvite, RepLog, VictoryReel, FeedVisibility, Accomplishment,
  FriendRequest, Friendship, Gym, GymMembership, OnboardingSession, OnboardingProfile,
  DeviceToken, Notification.
- Views by feature in `api/views/`, serializers in `api/serializers/`.
- Onboarding uses temporary session IDs; finalize only *creates* new users.
- Challenges: rep-based (pushups/squats) and time-based (plank via `attempt_seconds`);
  `duration` is the challenge length in days. Reels carry `detected_reps` (on-device
  auto count), `claimed_reps` (athlete-entered), and `rep_timestamps`.
- One `VictoryReel` row per attempt, from upload to feed: upload creates it (PROCESSING)
  → Celery task → video processor → PROCESSED. Only `VictoryReel.objects.posted()`
  (PROCESSED) reels reach feeds, unlocks, scores and stats; `viewable_reels_q` enforces it.
- **Coach section** (`/api/coach/`, `api/views/coach_views.py`; rules in `api/coaching.py`):
  coaching is a gym role (`GymMembership.role`: member / coach / admin; the gym owner is
  admin and promotes others). Only coaches/admins create challenges; athletes can't. Whoever
  creates a challenge picks the coaches who run it (`Challenge.coaches`); only those coaches
  see its attempts and share one review list (attempts whose claimed and auto counts differ,
  plus the leaders' best; a ruling sets `VictoryReel.verified_reps`). Coaches also set the
  depth standard (`Challenge.depth_angle`, mirrored in the app's `lib/services/depth_standard.dart`)
  and one demo per movement (`ChallengeDemo`: file or link). Taking part as an athlete is
  separate and optional. `can_create_gym()` is the single gate for starting a gym (open today;
  may become paid).
- Friends system exists in the API but is hidden in the app (gym is the social unit).
- Push via FCM (`FCM_CREDENTIALS_FILE`); media on local disk or S3-compatible storage.

```bash
cd backend
pip install -r requirements.txt
python manage.py test api --settings=RepBattleBackend.settings_test   # SQLite, no services
docker compose -f ../docker-compose.dev.yml up -d --wait                # dev Postgres + Redis
DJANGO_DEBUG=True SECRET_KEY=dev python manage.py runserver 0.0.0.0:8000
```

## Video processor

POST `/process/` (video_id, challenge_id, video_path, filename) → FFmpeg transcode →
returns a path relative to media root. Only reads files inside `RAW_MEDIA_ROOT`.

```bash
cd video-processor && pip install -r requirements.txt
RAW_MEDIA_ROOT=../backend/media PROCESSED_MEDIA_ROOT=../backend/media/processed_videos \
  uvicorn main:app --port 8001 --reload
```

## Flutter app

- API calls in `lib/services/api_service.dart`; base URL via `--dart-define=BASE_URL=...`
  (`lib/constants.dart`). JWTs in `flutter_secure_storage`.
- On-device rep counting: `lib/services/exercise_tracker.dart` (ML Kit pose detection). While
  recording: live depth gauge (`widgets/victory_reel_recording/depth_gauge.dart`) and sound cues
  (`services/cue_player.dart`), both switchable in Profile → Recording.
- Layout: `lib/models/`, `lib/routes/`, `lib/screens/`, `lib/services/`, `lib/widgets/`.
- The coach section is its own area (`lib/screens/coach/`, teal theme), reached from
  Profile → Coach section only by gym coaches/admins. Keep coach features out of athlete screens.
- No state-management framework — plain StatefulWidgets.
- App ID / bundle ID `com.victoryreels.app`; iOS minimum 15.5 (ML Kit).
- Firebase config is generated locally with `flutterfire configure` (not committed).

```bash
cd app && flutter pub get && flutter test
```

## Production stack (docker-compose, never deployed)

`db` (Postgres 16), `redis`, `api` (gunicorn), `celery`, `video_processor`, `nginx`
(TLS, serves `/media/` + `/static/`), `certbot`. `SECRET_KEY` and `DB_PASSWORD`
are required; compose refuses to start without them.
