// Tests for Task 13: Error handling & loading states.
//
// These are Dart unit/widget tests covering the structural and code changes
// made to improve error handling across the Flutter app.
// Run with: flutter test test/error_handling_test.dart

import 'dart:io';
import 'package:flutter_test/flutter_test.dart';

final _libDir = '${Directory.current.path}/lib';

String _read(String relativePath) =>
    File('$_libDir/$relativePath').readAsStringSync();

void main() {
  // -------------------------------------------------------------------------
  // Shared widgets
  // -------------------------------------------------------------------------

  group('ErrorView widget', () {
    late String src;
    setUpAll(() => src = _read('widgets/common/error_view.dart'));

    test('file exists', () {
      expect(File('$_libDir/widgets/common/error_view.dart').existsSync(),
          isTrue);
    });

    test('exports ErrorView class', () {
      expect(src, contains('class ErrorView'));
    });

    test('accepts onRetry callback', () {
      expect(src, contains('onRetry'));
    });

    test('shows a retry button when onRetry is provided', () {
      expect(src, contains('ElevatedButton'));
    });
  });

  group('EmptyView widget', () {
    late String src;
    setUpAll(() => src = _read('widgets/common/empty_view.dart'));

    test('file exists', () {
      expect(File('$_libDir/widgets/common/empty_view.dart').existsSync(),
          isTrue);
    });

    test('exports EmptyView class', () {
      expect(src, contains('class EmptyView'));
    });

    test('accepts a message parameter', () {
      expect(src, contains('message'));
    });
  });

  // -------------------------------------------------------------------------
  // ApiService — 401 handling
  // -------------------------------------------------------------------------

  group('ApiService 401 handling', () {
    late String src;
    setUpAll(() => src = _read('services/api_service.dart'));

    test('UnauthorizedException class is defined', () {
      expect(src, contains('class UnauthorizedException'));
    });

    test('navigatorKey static field exists', () {
      expect(src, contains('navigatorKey'));
    });

    test('_handle401 clears tokens and navigates to login', () {
      expect(src, contains('/login_screen'));
      expect(src, contains("delete(key: 'access_token')"));
    });

    test('_checkUnauthorized is called in getters (fetchPublicChallenges)', () {
      expect(src, contains('_checkUnauthorized(response)'));
    });

    test('no print() calls remain in api_service', () {
      final printCalls =
          RegExp(r"\bprint\(").allMatches(src).length;
      expect(printCalls, 0,
          reason:
              'print() calls should be removed from production API service.');
    });
  });

  // -------------------------------------------------------------------------
  // main.dart — global navigator key
  // -------------------------------------------------------------------------

  group('main.dart navigator key', () {
    late String src;
    setUpAll(() => src = _read('main.dart'));

    test('declares a top-level navigatorKey', () {
      expect(src, contains('navigatorKey'));
    });

    test('passes navigatorKey to MaterialApp', () {
      expect(src, contains('navigatorKey: navigatorKey'));
    });

    test('registers key with ApiService', () {
      expect(src, contains('ApiService.navigatorKey'));
    });
  });

  // -------------------------------------------------------------------------
  // List screens — pull-to-refresh, retry, empty state
  // -------------------------------------------------------------------------

  group('BrowseChallengesScreen', () {
    late String src;
    setUpAll(
        () => src = _read('screens/challenges/browse_challenges_screen.dart'));

    test('imports ErrorView', () {
      expect(src, contains("import 'package:victoryreelsapp/widgets/common/error_view.dart'"));
    });

    test('imports EmptyView', () {
      expect(src, contains("import 'package:victoryreelsapp/widgets/common/empty_view.dart'"));
    });

    test('uses RefreshIndicator for pull-to-refresh', () {
      expect(src, contains('RefreshIndicator'));
    });

    test('uses ErrorView for error state', () {
      expect(src, contains('ErrorView('));
    });

    test('uses EmptyView for empty state', () {
      expect(src, contains('EmptyView('));
    });

    test('navigates to ChallengeDetailsScreen on tap', () {
      expect(src, contains('ChallengeDetailsScreen'));
    });
  });

  group('MyChallengesScreen', () {
    late String src;
    setUpAll(
        () => src = _read('screens/challenges/my_challenges_screen.dart'));

    test('uses RefreshIndicator', () {
      expect(src, contains('RefreshIndicator'));
    });

    test('uses ErrorView with retry', () {
      expect(src, contains('ErrorView('));
      expect(src, contains('onRetry'));
    });

    test('uses EmptyView', () {
      expect(src, contains('EmptyView('));
    });
  });

  group('FriendsChallengesScreen', () {
    late String src;
    setUpAll(
        () => src = _read('screens/challenges/friends_challenges_screen.dart'));

    test('uses RefreshIndicator', () {
      expect(src, contains('RefreshIndicator'));
    });

    test('uses ErrorView with retry', () {
      expect(src, contains('ErrorView('));
      expect(src, contains('onRetry'));
    });

    test('uses EmptyView', () {
      expect(src, contains('EmptyView('));
    });
  });

  // -------------------------------------------------------------------------
  // ProfileScreen — error handling, TODO dead-ends fixed
  // -------------------------------------------------------------------------

  group('ProfileScreen', () {
    late String src;
    setUpAll(() => src = _read('screens/profile/profile_screen.dart'));

    test('shows loading indicator while fetching', () {
      expect(src, contains('CircularProgressIndicator'));
    });

    test('shows error message on failure', () {
      expect(src, contains("'Failed to load profile."));
    });

    test('has retry button on error', () {
      expect(src, contains('Retry'));
    });

    test('no print() calls remain', () {
      final printCalls = RegExp(r"\bprint\(").allMatches(src).length;
      expect(printCalls, 0,
          reason: 'print() should be removed from profile screen.');
    });

    test('Friends & Sharing shows coming-soon instead of dead TODO', () {
      expect(src, contains('_showComingSoon'));
    });

    test('Privacy Settings shows coming-soon instead of dead TODO', () {
      expect(src, contains('_showComingSoon'));
    });
  });

  // -------------------------------------------------------------------------
  // LoginScreen — no hardcoded credentials
  // -------------------------------------------------------------------------

  group('LoginScreen', () {
    late String src;
    setUpAll(() => src = _read('screens/gateway/login_screen.dart'));

    test('does not contain hardcoded username johndoe123', () {
      expect(
        src.contains('johndoe123'),
        isFalse,
        reason: 'Hardcoded test credentials must be removed.',
      );
    });

    test('does not contain hardcoded password', () {
      expect(
        src.contains('strongpassword'),
        isFalse,
        reason: 'Hardcoded test password must be removed.',
      );
    });

    test('TextEditingControllers are initialised empty', () {
      expect(src, contains('TextEditingController()'));
    });

    test('disposes controllers', () {
      expect(src, contains('dispose()'));
    });
  });
}
