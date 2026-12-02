# Victory Reels – Production Roadmap

> **Historical planning document.** This is the plan written to take the prototype
> toward a launch. "Complete" below means the engineering tasks were built. **The app
> was never deployed or published to an app store.**

## MVP Definition

A real user can: register, find a friend, create a **Pushups or Squats** challenge with up to 4 people, invite that friend, log daily reps, record a Victory Reel, and see the leaderboard — all over HTTPS on a live Android app downloaded from the Play Store.

---

## Where We Are vs. Production

### What Works Today
- JWT auth + multi-step onboarding
- Challenge CRUD, friend requests, video upload + FFmpeg transcoding
- 37 Flutter screens covering most user flows
- 25+ API endpoints

### Hard Blockers (must fix before real users)

| Issue | Risk |
|---|---|
| `DEBUG=True` + hardcoded `SECRET_KEY` | Full server compromise |
| SQLite database | Data corruption under concurrent use |
| Sync video processing (120s HTTP timeout) | App hangs/crashes on upload |
| `baseUrl = 'http://192.168.x.x' (a LAN IP)` hardcoded | App broken for anyone not on local WiFi |
| `usesCleartextTraffic=true` in AndroidManifest | Play Store rejection; plaintext data |
| No cloud media storage | Videos lost on server restart |

---

## Phases

```
Phase 1 (Foundation)   → Tasks 1–3   → Security, Postgres, Env config
Phase 2 (Core MVP)     → Tasks 4–7   → Pushups/Squats, join/invite, rep logging, password reset
Phase 3 (Media/Notif)  → Tasks 8–10  → Async video, S3 storage, push notifications
Phase 4 (Polish)       → Tasks 11–14 → Deploy backend, Android build, error handling, pagination
Phase 5 (Ship It)      → Tasks 15–16 → Play Store submission, monitoring
```

---

## Phase 1 — Foundation

---

## Phase 2 — Core MVP Features

---

## Phase 3 — Media & Notifications

---

## Phase 4 — Polish & Production

---

## Phase 5 — Ship It

---

_All engineering tasks complete. Launch steps (store submission, monitoring accounts) were never carried out; the project remains a prototype._
