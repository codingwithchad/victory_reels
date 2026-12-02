// Tests for Task 12: Android production build setup.
//
// These are Dart unit tests (no Flutter widget engine needed) that verify
// the build config files contain the correct values. Run with:
//   flutter test test/android_build_test.dart

import 'dart:io';
import 'package:flutter_test/flutter_test.dart';

// Resolve paths relative to the project root (two levels up from test/).
final _projectRoot = Directory.current.path;
final _androidDir = '$_projectRoot/android';
final _appDir = '$_androidDir/app';

String _read(String path) => File(path).readAsStringSync();

void main() {
  group('AndroidManifest.xml', () {
    late String manifest;

    setUpAll(() {
      manifest = _read('$_appDir/src/main/AndroidManifest.xml');
    });

    test('does NOT contain usesCleartextTraffic=true', () {
      expect(
        manifest.contains('usesCleartextTraffic="true"'),
        isFalse,
        reason: 'Cleartext traffic must be removed for Play Store approval.',
      );
    });

    test('declares INTERNET permission', () {
      expect(manifest, contains('android.permission.INTERNET'));
    });

    test('declares CAMERA permission', () {
      expect(manifest, contains('android.permission.CAMERA'));
    });

    test('declares VIBRATE permission', () {
      expect(manifest, contains('android.permission.VIBRATE'));
    });

    test('declares READ_EXTERNAL_STORAGE permission', () {
      expect(manifest, contains('android.permission.READ_EXTERNAL_STORAGE'));
    });

    test('declares READ_MEDIA_IMAGES permission for Android 13+', () {
      expect(manifest, contains('android.permission.READ_MEDIA_IMAGES'));
    });

    test('does NOT declare READ_CONTACTS (not needed)', () {
      expect(
        manifest.contains('android.permission.READ_CONTACTS'),
        isFalse,
        reason: 'READ_CONTACTS was a default placeholder and should be removed.',
      );
    });

    test('has victoryreels deep-link intent filter', () {
      expect(manifest, contains('android:scheme="victoryreels"'));
    });
  });

  group('app/build.gradle', () {
    late String gradle;

    setUpAll(() {
      gradle = _read('$_appDir/build.gradle');
    });

    test('applicationId is com.victoryreels.app', () {
      expect(gradle, contains('"com.victoryreels.app"'));
    });

    test('namespace is com.victoryreels.app', () {
      expect(gradle, contains('"com.victoryreels.app"'));
    });

    test('does NOT use com.example namespace', () {
      expect(
        gradle.contains('com.example'),
        isFalse,
        reason: 'Default example namespace must be replaced.',
      );
    });

    test('versionCode is set explicitly', () {
      expect(gradle, contains('versionCode = 1'));
    });

    test('versionName is set explicitly', () {
      expect(gradle, contains('versionName = "1.0.0"'));
    });

    test('signing config loads from key.properties', () {
      expect(gradle, contains('key.properties'));
    });

    test('release build uses release signing config when keystore present', () {
      expect(gradle, contains('signingConfigs.release'));
    });

    test('release build falls back to debug signing when no keystore', () {
      expect(gradle, contains('signingConfigs.debug'));
    });
  });

  group('key.properties.example', () {
    late String example;

    setUpAll(() {
      example = _read('$_androidDir/key.properties.example');
    });

    test('example file exists', () {
      expect(File('$_androidDir/key.properties.example').existsSync(), isTrue);
    });

    test('contains storePassword placeholder', () {
      expect(example, contains('storePassword='));
    });

    test('contains keyPassword placeholder', () {
      expect(example, contains('keyPassword='));
    });

    test('contains keyAlias placeholder', () {
      expect(example, contains('keyAlias='));
    });

    test('contains storeFile placeholder', () {
      expect(example, contains('storeFile='));
    });
  });

  group('.gitignore', () {
    late String gitignore;

    setUpAll(() {
      gitignore = _read('$_androidDir/.gitignore');
    });

    test('key.properties is gitignored', () {
      expect(gitignore, contains('key.properties'));
    });

    test('.jks keystore files are gitignored', () {
      expect(gitignore, contains('.jks'));
    });

    test('.keystore files are gitignored', () {
      expect(gitignore, contains('.keystore'));
    });
  });

  group('MainActivity', () {
    // The manifest declares android:name=".MainActivity", which Android resolves
    // against the Gradle namespace. If the Kotlin file's package doesn't match,
    // the app builds and installs but crashes on launch with ClassNotFoundException.
    test('lives in the package named by the Gradle namespace', () {
      final gradle = _read('$_appDir/build.gradle');
      final namespace =
          RegExp(r'namespace\s*=?\s*"([^"]+)"').firstMatch(gradle)!.group(1)!;

      final activities = Directory('$_appDir/src/main')
          .listSync(recursive: true)
          .whereType<File>()
          .where((f) => RegExp(r'[/\\]MainActivity\.(kt|java)$').hasMatch(f.path))
          .toList();
      expect(activities, hasLength(1), reason: 'Expected exactly one MainActivity');

      final source = activities.single.readAsStringSync();
      final package =
          RegExp(r'^package\s+([\w.]+)', multiLine: true).firstMatch(source)!.group(1);
      expect(package, namespace);
    });
  });

  group('debug-only cleartext HTTP', () {
    test('release (main) manifest does not reference a network security config', () {
      expect(_read('$_appDir/src/main/AndroidManifest.xml'),
          isNot(contains('networkSecurityConfig')));
    });

    test('debug config allows plain HTTP to localhost only', () {
      final config =
          _read('$_appDir/src/debug/res/xml/network_security_config.xml');
      expect(config, isNot(contains('base-config')),
          reason: 'A base-config would allow cleartext to every host');
      final domains = RegExp(r'<domain[^>]*>([^<]+)</domain>')
          .allMatches(config)
          .map((m) => m.group(1))
          .toSet();
      expect(domains, {'localhost', '127.0.0.1'});
    });
  });
}
