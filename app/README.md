# Victory Reels — Flutter App

Flutter client for Victory Reels (Android; iOS configured but not yet tested on a device). Gym members join timed pushup/squat/plank challenges, record an attempt with live on-device rep counting, and share it as a "Victory Reel" to their gym's feed.

> Prototype — never deployed. See the [root README](../README.md).

---

## Requirements

- Flutter SDK ≥ 3.5.3 / Dart ≥ 3.5.3
- Android Studio or VS Code with Flutter extension
- A running Victory Reels backend (see [`docs/DEVELOPMENT.md`](../docs/DEVELOPMENT.md))

---

## Setup

```bash
cd app
flutterfire configure   # generates lib/firebase_options.dart + platform config (not committed)
flutter pub get
```

---

## Running the app

The backend URL is injected at build/run time via `--dart-define`. It defaults to `http://10.0.2.2:8000` (Android emulator → host machine port 8000).

### Android emulator (default — no flag needed)

```bash
flutter run
# Connects to http://10.0.2.2:8000 automatically
```

### Physical Android device (USB)

Forward the phone's port 8000 to your machine over the cable, then point the app at `localhost`:

```bash
adb reverse tcp:8000 tcp:8000
flutter run --dart-define=BASE_URL=http://localhost:8000
```

This works even when the backend runs inside WSL2, where a phone on Wi-Fi can't reach it.
Re-run `adb reverse` after reconnecting the phone. Full walkthrough: [`docs/DEVELOPMENT.md`](../docs/DEVELOPMENT.md).

### iOS simulator

```bash
flutter run --dart-define=BASE_URL=http://localhost:8000
```

### Against production backend

```bash
flutter run --dart-define=BASE_URL=https://api.victoryreels.com
```

---

## Building for release

### Debug APK (for testing on a device)

```bash
flutter build apk --dart-define=BASE_URL=https://api.victoryreels.com
# Output: build/app/outputs/flutter-apk/app-release.apk
adb install build/app/outputs/flutter-apk/app-release.apk
```

### Release AAB (for Play Store upload)

Requires `android/key.properties` to be set up first — see `android/key.properties.example`.

```bash
flutter build appbundle --release \
  --dart-define=BASE_URL=https://api.victoryreels.com
# Output: build/app/outputs/bundle/release/app-release.aab
```

---

## Project structure

```
lib/
  main.dart                    — App entry point; sets ApiService.navigatorKey
  constants.dart               — baseUrl (from --dart-define), timeouts
  services/
    api_service.dart           — All HTTP calls to the backend; JWT token storage;
                                 global 401 handler (auto-redirects to login)
  screens/
    gateway/                   — Login, registration, splash, onboarding
    challenges/                — Browse, My Challenges, Friends Challenges,
                                 Challenge Details, Create Challenge
    profile/                   — Profile screen, settings
    video/                     — Victory Reel recording and playback
  widgets/
    common/
      custom_app_bar.dart
      error_view.dart          — Full-screen error with retry button
      empty_view.dart          — Full-screen empty state
    challenge/
      challenge_card.dart
```

---

## Running tests

```bash
flutter test
```

Tests live in `test/` and check source-code structure (no backend connection needed):

| File | What it covers |
|---|---|
| `android_build_test.dart` | applicationId, signing config, AndroidManifest permissions |
| `error_handling_test.dart` | ErrorView, EmptyView, global 401 handler, removed hardcoded creds |
| `pagination_test.dart` | Infinite scroll on all three challenge list screens |

---

## Key configuration

| Thing | Where to change it |
|---|---|
| Backend URL | `--dart-define=BASE_URL=...` at build/run time |
| JWT token storage | `flutter_secure_storage` in `ApiService` |
| App ID / version | `android/app/build.gradle` (`applicationId`, `versionCode`, `versionName`) |
| Release signing | `android/key.properties` (gitignored — see `android/key.properties.example`) |
| Push notifications | Firebase — `google-services.json` in `android/app/` |

---

## Common issues

**`Connection refused` on emulator** — backend not running, or wrong BASE_URL. Default `10.0.2.2:8000` maps to your host machine's localhost port 8000.

**`401 Unauthorized` loops** — token expired. The app auto-clears tokens and redirects to login; just log in again.

**Camera/storage permission denied** — accept permissions on first launch, or reset them in Android Settings → Apps → Victory Reels → Permissions.
