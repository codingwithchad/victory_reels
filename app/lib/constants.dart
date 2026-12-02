// Base URL is injected at build time via --dart-define=BASE_URL=https://...
// Examples:
//   flutter run --dart-define=BASE_URL=http://10.0.2.2:8000       (Android emulator)
//   flutter run --dart-define=BASE_URL=http://localhost:8000       (iOS simulator)
//   flutter build apk --dart-define=BASE_URL=https://api.victoryreels.com
const String baseUrl = String.fromEnvironment(
  'BASE_URL',
  defaultValue: 'http://10.0.2.2:8000',
);

// Add other constants here as needed
const int connectionTimeout = 5000; // Timeout duration in milliseconds

const String defaultAvatarPath =
    'assets/avatars/default_avatar.png'; // Default profile picture pat
