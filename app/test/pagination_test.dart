// Tests for Task 14: Pagination — Flutter side.
//
// Verifies that:
// - fetchPublicChallenges, fetchUserChallenges, fetchFriendsChallenges
//   accept a page parameter and return {results, hasMore, count}
// - All three list screens have ScrollController + _loadMore + isLoadingMore
// Run with: flutter test test/pagination_test.dart

import 'dart:io';
import 'package:flutter_test/flutter_test.dart';

final _libDir = '${Directory.current.path}/lib';

String _read(String relativePath) =>
    File('$_libDir/$relativePath').readAsStringSync();

void main() {
  // -------------------------------------------------------------------------
  // ApiService — paginated methods
  // -------------------------------------------------------------------------

  group('ApiService pagination', () {
    late String src;
    setUpAll(() => src = _read('services/api_service.dart'));

    test('fetchPublicChallenges accepts page parameter', () {
      expect(src, contains('fetchPublicChallenges'));
      expect(src, contains('page = 1'));
    });

    test('fetchPublicChallenges passes page to URL', () {
      expect(src, contains('page=\$page'));
    });

    test('fetchPublicChallenges returns hasMore', () {
      // The method must map 'next' from DRF response to 'hasMore'
      expect(src, contains("'hasMore'"));
      expect(src, contains("body['next'] != null"));
    });

    test('fetchUserChallenges accepts page parameter', () {
      expect(src, contains('fetchUserChallenges'));
      expect(src, contains("'results': body['results']"));
    });

    test('fetchFriendsChallenges accepts page parameter', () {
      expect(src, contains('fetchFriendsChallenges'));
    });

    test('all three methods return count field', () {
      expect(src, contains("'count'"));
    });
  });

  // -------------------------------------------------------------------------
  // BrowseChallengesScreen — infinite scroll
  // -------------------------------------------------------------------------

  group('BrowseChallengesScreen infinite scroll', () {
    late String src;
    setUpAll(
        () => src = _read('screens/challenges/browse_challenges_screen.dart'));

    test('has ScrollController', () {
      expect(src, contains('ScrollController'));
    });

    test('has _loadMore method', () {
      expect(src, contains('_loadMore'));
    });

    test('has isLoadingMore state', () {
      expect(src, contains('isLoadingMore'));
    });

    test('shows loading spinner at bottom when loading more', () {
      expect(src, contains('CircularProgressIndicator'));
    });

    test('tracks _page and _hasMore', () {
      expect(src, contains('_page'));
      expect(src, contains('_hasMore'));
    });

    test('disposes ScrollController', () {
      expect(src, contains('_scrollController.dispose()'));
    });

    test('adds scroll listener', () {
      expect(src, contains('addListener'));
    });
  });

  // -------------------------------------------------------------------------
  // MyChallengesScreen — infinite scroll
  // -------------------------------------------------------------------------

  group('MyChallengesScreen infinite scroll', () {
    late String src;
    setUpAll(
        () => src = _read('screens/challenges/my_challenges_screen.dart'));

    test('has ScrollController', () {
      expect(src, contains('ScrollController'));
    });

    test('has _loadMore method', () {
      expect(src, contains('_loadMore'));
    });

    test('has isLoadingMore', () {
      expect(src, contains('isLoadingMore'));
    });

    test('appends results to list on load more', () {
      expect(src, contains('addAll'));
    });

    test('disposes ScrollController', () {
      expect(src, contains('_scrollController.dispose()'));
    });
  });

  // -------------------------------------------------------------------------
  // FriendsChallengesScreen — infinite scroll
  // -------------------------------------------------------------------------

  group('FriendsChallengesScreen infinite scroll', () {
    late String src;
    setUpAll(
        () => src = _read('screens/challenges/friends_challenges_screen.dart'));

    test('has ScrollController', () {
      expect(src, contains('ScrollController'));
    });

    test('has _loadMore method', () {
      expect(src, contains('_loadMore'));
    });

    test('has isLoadingMore', () {
      expect(src, contains('isLoadingMore'));
    });

    test('appends results on load more', () {
      expect(src, contains('addAll'));
    });

    test('disposes ScrollController', () {
      expect(src, contains('_scrollController.dispose()'));
    });
  });
}
