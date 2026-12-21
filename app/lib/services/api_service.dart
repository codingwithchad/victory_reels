import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../constants.dart';
import 'dart:io';

/// Thrown when the server returns 401 Unauthorized.
/// The global handler in main.dart listens for this and redirects to login.
class UnauthorizedException implements Exception {
  const UnauthorizedException();
  @override
  String toString() => 'Session expired. Please log in again.';
}

class ApiService {
  static const _storage = FlutterSecureStorage();

  /// Set this in main.dart so that a 401 response can redirect to login
  /// from anywhere in the app without needing a BuildContext.
  static GlobalKey<NavigatorState>? navigatorKey;

  /// Called whenever any API call gets a 401. Clears tokens and redirects.
  static Future<void> _handle401() async {
    await _storage.delete(key: 'access_token');
    await _storage.delete(key: 'refresh_token');
    navigatorKey?.currentState?.pushNamedAndRemoveUntil(
      '/login_screen',
      (route) => false,
    );
  }

  /// Inspect [response] and throw [UnauthorizedException] on 401.
  static void _checkUnauthorized(http.Response response) {
    if (response.statusCode == 401) {
      _handle401();
      throw const UnauthorizedException();
    }
  }

  /// A refresh already under way, shared by every call that needs it.
  static Future<String>? _refreshing;

  /// When a JWT expires, or null if it can't be read.
  static DateTime? tokenExpiry(String jwt) {
    try {
      final parts = jwt.split('.');
      if (parts.length != 3) return null;
      final payload = json.decode(
          utf8.decode(base64Url.decode(base64Url.normalize(parts[1]))));
      final exp = payload['exp'];
      if (exp is! num) return null;
      return DateTime.fromMillisecondsSinceEpoch((exp * 1000).round(),
          isUtc: true);
    } catch (_) {
      return null;
    }
  }

  /// Still valid for at least [margin]?
  static bool tokenIsFresh(String jwt,
      {Duration margin = const Duration(minutes: 5), DateTime? now}) {
    final exp = tokenExpiry(jwt);
    return exp != null &&
        exp.isAfter((now ?? DateTime.now()).toUtc().add(margin));
  }

  /// The access token for the next request. When it has expired (or is
  /// about to), it is first renewed with the refresh token, so people stay
  /// signed in between visits instead of logging in every day.
  static Future<String> _getAccessToken() async {
    final token = await _storage.read(key: 'access_token') ?? '';
    if (token.isEmpty || tokenIsFresh(token)) return token;
    return _refreshing ??=
        _refreshAccessToken(token).whenComplete(() => _refreshing = null);
  }

  /// Returns the new access token; the old one if the server can't be
  /// reached (the request then fails as it would have); or '' after clearing
  /// the session when the server rejects the refresh token.
  static Future<String> _refreshAccessToken(String current) async {
    final refresh = await _storage.read(key: 'refresh_token') ?? '';
    if (refresh.isEmpty) return current;
    try {
      final response = await http
          .post(
            Uri.parse('$baseUrl/api/token/refresh/'),
            headers: {'Content-Type': 'application/json'},
            body: json.encode({'refresh': refresh}),
          )
          .timeout(const Duration(seconds: 15));
      if (response.statusCode == 200) {
        final data = json.decode(response.body) as Map<String, dynamic>;
        final access = data['access'] as String;
        await _saveAccessToken(access);
        // The server rotates refresh tokens: keep the newest.
        if (data['refresh'] is String) {
          await _storage.write(key: 'refresh_token', value: data['refresh']);
        }
        return access;
      }
      if (response.statusCode == 401 || response.statusCode == 400) {
        await logout();
        return '';
      }
    } catch (_) {
      // Offline or timed out: keep the session and let the caller's own
      // request report the problem.
    }
    return current;
  }

  /// Is someone signed in on this phone? Used at launch to skip the login
  /// screen. Renews the session when it can.
  static Future<bool> hasSession() async {
    final token = await _getAccessToken();
    if (token.isEmpty) return false;
    if (tokenIsFresh(token, margin: Duration.zero)) return true;
    // Expired and not renewed (offline): still signed in if the refresh
    // token is good, so the app opens and shows its own retry screens.
    final refresh = await _storage.read(key: 'refresh_token') ?? '';
    return tokenIsFresh(refresh, margin: Duration.zero);
  }

  /// Save the access token securely
  static Future<void> _saveAccessToken(String token) async {
    await _storage.write(key: 'access_token', value: token);
  }

  /// Handles login requests to the backend
  static Future<Map<String, dynamic>> login(
      String username, String password) async {
    final url = Uri.parse('$baseUrl/api/token/');

    final response = await http.post(
      url,
      headers: {'Content-Type': 'application/json'},
      body: json.encode({'username': username, 'password': password}),
    );

    if (response.statusCode == 200) {
      final data = json.decode(response.body);
      await _saveAccessToken(data['access']);
      if (data['refresh'] is String) {
        await _storage.write(key: 'refresh_token', value: data['refresh']);
      }
      return data;
    } else {
      throw Exception('Login failed: ${response.body}');
    }
  }

  /// Join a challenge by ID
  static Future<void> joinChallenge(String challengeId) async {
    final url = Uri.parse('$baseUrl/api/challenges/$challengeId/join/');
    final accessToken = await _getAccessToken();

    final response = await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
    );

    _checkUnauthorized(response);
    if (response.statusCode != 200 && response.statusCode != 201) {
      throw Exception('Failed to join the challenge: ${response.body}');
    }
  }

  /// Fetch challenge details by ID
  static Future<Map<String, dynamic>> getChallengeDetails(String id) async {
    final url = Uri.parse('$baseUrl/api/challenges/$id/');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Failed to fetch challenge details: ${response.body}');
    }
  }

  /// Logout user by clearing stored access token
  static Future<void> logout() async {
    await _storage.delete(key: 'access_token');
    await _storage.delete(key: 'refresh_token');
  }

  /// Returns `{results, hasMore, count}`.
  static Future<Map<String, dynamic>> fetchPublicChallenges(
    String status, {
    int page = 1,
  }) async {
    final url =
        Uri.parse('$baseUrl/api/challenges/public/?status=$status&page=$page');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      final body = json.decode(response.body) as Map<String, dynamic>;
      return {
        'results': body['results'] ?? [],
        'hasMore': body['next'] != null,
        'count': body['count'] ?? 0,
      };
    } else {
      throw Exception('Failed to fetch public challenges: ${response.body}');
    }
  }

  /// Upload a challenge video — returns immediately with video_id and status=PROCESSING.
  static Future<Map<String, dynamic>> uploadChallengeVideo({
    required String challengeId,
    required String videoPath,
    required String caption,
    int? detectedReps,
    int? claimedReps,
    List<double>? repTimestamps,
    bool shareWithGym = false,
  }) async {
    final file = File(videoPath);
    if (!file.existsSync()) {
      throw Exception('Video file not found at $videoPath');
    }

    final url = Uri.parse('$baseUrl/api/challenges/$challengeId/upload/');
    final accessToken = await _getAccessToken();

    final request = http.MultipartRequest('POST', url)
      ..headers['Authorization'] = 'Bearer $accessToken'
      ..fields['caption'] = caption
      ..files.add(await http.MultipartFile.fromPath('video_file', videoPath));
    if (detectedReps != null) {
      request.fields['detected_reps'] = '$detectedReps';
    }
    if (claimedReps != null) {
      request.fields['claimed_reps'] = '$claimedReps';
    }
    if (repTimestamps != null && repTimestamps.isNotEmpty) {
      request.fields['rep_timestamps'] = json.encode(repTimestamps);
    }
    request.fields['share_with_gym'] = shareWithGym ? 'true' : 'false';

    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode == 401) {
      await _handle401();
      throw const UnauthorizedException();
    }
    if (response.statusCode != 201) {
      throw Exception(
          'Failed to upload challenge video: ${response.reasonPhrase}. Response: ${response.body}');
    }
    return json.decode(response.body);
  }

  // ── Coach section (/api/coach/: gym coaches and admins only) ───────────

  static Future<dynamic> _coachRequest(String method, String path,
      {Object? body, int expect = 200}) async {
    final url = Uri.parse('$baseUrl/api/coach/$path');
    final headers = {
      'Authorization': 'Bearer ${await _getAccessToken()}',
      if (body != null) 'Content-Type': 'application/json',
    };
    final encoded = body == null ? null : json.encode(body);
    final response = switch (method) {
      'GET' => await http.get(url, headers: headers),
      'POST' => await http.post(url, headers: headers, body: encoded),
      'PATCH' => await http.patch(url, headers: headers, body: encoded),
      'PUT' => await http.put(url, headers: headers, body: encoded),
      'DELETE' => await http.delete(url, headers: headers),
      _ => throw ArgumentError(method),
    };
    _checkUnauthorized(response);
    if (response.statusCode != expect) {
      throw Exception('Coach request failed ($method $path): '
          '${response.statusCode} ${response.body}');
    }
    return response.body.isEmpty ? null : json.decode(response.body);
  }

  /// `{has_coach_access, can_create_gym, gyms: [{id, name, role}]}`. Open to
  /// everyone signed in: decides whether to show the way into the coach
  /// section.
  static Future<Map<String, dynamic>> fetchCoachMe() async =>
      await _coachRequest('GET', 'me/') as Map<String, dynamic>;

  /// Challenges you run (admins: every challenge at their gyms).
  /// One page: `{results, next, count}`.
  static Future<Map<String, dynamic>> fetchCoachChallenges(
          {int page = 1}) async =>
      await _coachRequest('GET', 'challenges/?page=$page')
          as Map<String, dynamic>;

  static Future<Map<String, dynamic>> fetchCoachChallenge(String id) async =>
      await _coachRequest('GET', 'challenges/$id/') as Map<String, dynamic>;

  /// Create a challenge (coaches and admins only). Pass `gym`, and
  /// optionally `coach_ids` and `join_as_participant`.
  static Future<Map<String, dynamic>> createChallenge(
          Map<String, dynamic> challengeData) async =>
      await _coachRequest('POST', 'challenges/',
          body: challengeData, expect: 201) as Map<String, dynamic>;

  /// Change a challenge's coaches (`coach_ids`), depth standard, etc.
  static Future<Map<String, dynamic>> updateCoachChallenge(
          String id, Map<String, dynamic> changes) async =>
      await _coachRequest('PATCH', 'challenges/$id/', body: changes)
          as Map<String, dynamic>;

  /// One page of the shared review list across the challenges you run:
  /// `{flagged_count, count, next, results}`. [show] is 'flagged' or 'all'.
  static Future<Map<String, dynamic>> fetchReviewQueue(
      {String? challengeId, String show = 'flagged', int page = 1}) async {
    final query = [
      'show=$show',
      'page=$page',
      if (challengeId != null) 'challenge=$challengeId',
    ].join('&');
    return await _coachRequest('GET', 'reviews/?$query')
        as Map<String, dynamic>;
  }

  /// Rule on the count that stands for one attempt.
  static Future<Map<String, dynamic>> reviewReel(String reelId,
          {required int verifiedReps, String note = ''}) async =>
      await _coachRequest('POST', 'reviews/$reelId/',
              body: {'verified_reps': verifiedReps, 'review_note': note})
          as Map<String, dynamic>;

  /// The gym's members with their roles (member / coach / admin).
  static Future<List<dynamic>> fetchGymStaff(String gymId) async =>
      _asResults(await _coachRequest('GET', 'gyms/$gymId/staff/'));

  /// Admins only: give or take away the coach/admin role.
  static Future<void> setGymMemberRole(
          String gymId, int userId, String role) async =>
      _coachRequest('PATCH', 'gyms/$gymId/staff/$userId/',
          body: {'role': role});

  /// Upload (or replace) the demo with a video recorded or picked on the phone.
  static Future<Map<String, dynamic>> setDemoVideo(
      String challengeId, String movement, String videoPath) async {
    final url = Uri.parse(
        '$baseUrl/api/coach/challenges/$challengeId/demos/$movement/');
    final request = http.MultipartRequest('PUT', url)
      ..headers['Authorization'] = 'Bearer ${await _getAccessToken()}'
      ..files.add(await http.MultipartFile.fromPath('video_file', videoPath));
    final response = await http.Response.fromStream(await request.send());
    _checkUnauthorized(response);
    if (response.statusCode != 200) {
      throw Exception('Failed to upload the demo: ${response.body}');
    }
    return json.decode(response.body) as Map<String, dynamic>;
  }

  /// Set (or replace) the demo with a link, e.g. a YouTube video.
  static Future<Map<String, dynamic>> setDemoLink(
          String challengeId, String movement, String link) async =>
      await _coachRequest('PUT', 'challenges/$challengeId/demos/$movement/',
          body: {'video_url': link}) as Map<String, dynamic>;

  static Future<void> deleteDemo(String challengeId, String movement) async =>
      _coachRequest('DELETE', 'challenges/$challengeId/demos/$movement/',
          expect: 204);

  /// Returns `{results, hasMore, count}`.
  static Future<Map<String, dynamic>> fetchUserChallenges(
      {int page = 1}) async {
    final url = Uri.parse('$baseUrl/api/challenges/my/?page=$page');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      final body = json.decode(response.body) as Map<String, dynamic>;
      return {
        'results': body['results'] ?? [],
        'hasMore': body['next'] != null,
        'count': body['count'] ?? 0,
      };
    } else {
      throw Exception('Failed to fetch user challenges: ${response.body}');
    }
  }

  /// Returns `{results, hasMore, count}`.
  static Future<Map<String, dynamic>> fetchFriendsChallenges(
      {int page = 1}) async {
    final url = Uri.parse('$baseUrl/api/challenges/friends/?page=$page');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      final body = json.decode(response.body) as Map<String, dynamic>;
      return {
        'results': body['results'] ?? [],
        'hasMore': body['next'] != null,
        'count': body['count'] ?? 0,
      };
    } else {
      throw Exception('Failed to fetch friends challenges: ${response.body}');
    }
  }

  static Future<Map<String, dynamic>> fetchUserProfile() async {
    final url = Uri.parse('$baseUrl/api/user/profile/');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Failed to fetch user profile: ${response.body}');
    }
  }

  static Future<void> updateUserProfile({
    required String firstName,
    required String lastName,
    required String bio,
    String? profilePicturePath,
  }) async {
    final url = Uri.parse('$baseUrl/api/user/profile/');
    final accessToken = await _getAccessToken();

    final request = http.MultipartRequest('PUT', url)
      ..headers['Authorization'] = 'Bearer $accessToken'
      ..fields['first_name'] = firstName
      ..fields['last_name'] = lastName
      ..fields['bio'] = bio;

    if (profilePicturePath != null && File(profilePicturePath).existsSync()) {
      request.files.add(await http.MultipartFile.fromPath(
        'profile_picture',
        profilePicturePath,
      ));
    }

    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode == 401) {
      await _handle401();
      throw const UnauthorizedException();
    }
    if (response.statusCode != 200) {
      throw Exception(
          'Failed to update user profile: ${response.reasonPhrase}');
    }
  }

  static Future<void> changePassword({
    required String oldPassword,
    required String newPassword,
  }) async {
    final url = Uri.parse('$baseUrl/api/user/change-password/');
    final accessToken = await _getAccessToken();

    final response = await http.post(
      url,
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer $accessToken',
      },
      body: json.encode({
        'old_password': oldPassword,
        'new_password': newPassword,
      }),
    );

    _checkUnauthorized(response);
    if (response.statusCode != 200) {
      throw Exception('Failed to change password: ${response.body}');
    }
  }

  /// Accepts either a bare JSON list or a DRF-paginated `{results: [...]}`.
  static List<dynamic> _asResults(dynamic decoded) {
    if (decoded is Map<String, dynamic>) {
      return decoded['results'] as List<dynamic>? ?? [];
    }
    return decoded as List<dynamic>;
  }

  static Future<List<dynamic>> fetchVictoryReels(String challengeId) async {
    final url =
        Uri.parse('$baseUrl/api/challenges/$challengeId/victory-reels/');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return _asResults(json.decode(response.body));
    } else {
      throw Exception('Failed to fetch victory reels: ${response.body}');
    }
  }

  // ── Gyms ──────────────────────────────────────────────────────────────
  // The gym is the social boundary: members see every reel from all of the
  // gym's challenges in the gym feed. No billing in MVP.

  static Future<Map<String, dynamic>> createGym(String name) async {
    final url = Uri.parse('$baseUrl/api/gyms/create/');
    final accessToken = await _getAccessToken();
    final response = await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
      body: json.encode({'name': name}),
    );
    _checkUnauthorized(response);
    if (response.statusCode != 201) {
      throw Exception('Failed to create gym: ${response.body}');
    }
    return json.decode(response.body);
  }

  static Future<Map<String, dynamic>> joinGym(String inviteCode) async {
    final url = Uri.parse('$baseUrl/api/gyms/join/');
    final accessToken = await _getAccessToken();
    final response = await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
      body: json.encode({'invite_code': inviteCode}),
    );
    _checkUnauthorized(response);
    if (response.statusCode != 200 && response.statusCode != 201) {
      throw Exception('Failed to join gym: ${response.body}');
    }
    return json.decode(response.body);
  }

  static Future<List<dynamic>> fetchMyGyms() async {
    final url = Uri.parse('$baseUrl/api/gyms/my/');
    final accessToken = await _getAccessToken();
    final response =
        await http.get(url, headers: {'Authorization': 'Bearer $accessToken'});
    _checkUnauthorized(response);
    if (response.statusCode != 200) {
      throw Exception('Failed to fetch gyms: ${response.body}');
    }
    return _asResults(json.decode(response.body));
  }

  /// The gym feed: every Victory Reel from all of this gym's challenges.
  static Future<List<dynamic>> fetchGymVictoryReels(String gymId) async {
    final url = Uri.parse('$baseUrl/api/gyms/$gymId/victory-reels/');
    final accessToken = await _getAccessToken();
    final response =
        await http.get(url, headers: {'Authorization': 'Bearer $accessToken'});
    _checkUnauthorized(response);
    if (response.statusCode != 200) {
      throw Exception('Failed to fetch gym feed: ${response.body}');
    }
    return _asResults(json.decode(response.body));
  }

  static Future<List<dynamic>> fetchGymChallenges(String gymId) async {
    final url = Uri.parse('$baseUrl/api/gyms/$gymId/challenges/');
    final accessToken = await _getAccessToken();
    final response =
        await http.get(url, headers: {'Authorization': 'Bearer $accessToken'});
    _checkUnauthorized(response);
    if (response.statusCode != 200) {
      throw Exception('Failed to fetch gym challenges: ${response.body}');
    }
    return _asResults(json.decode(response.body));
  }

  /// Gym-mates (excluding the requester) — used to pick invitees when
  /// creating a challenge.
  static Future<List<dynamic>> fetchGymMembers(String gymId) async {
    final url = Uri.parse('$baseUrl/api/gyms/$gymId/members/');
    final accessToken = await _getAccessToken();
    final response =
        await http.get(url, headers: {'Authorization': 'Bearer $accessToken'});
    _checkUnauthorized(response);
    if (response.statusCode != 200) {
      throw Exception('Failed to fetch gym members: ${response.body}');
    }
    return _asResults(json.decode(response.body));
  }

  /// Search users for friend search
  static Future<List<dynamic>> searchUsers(String query) async {
    final url = Uri.parse('$baseUrl/api/friends/search/?q=$query');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Failed to search users: ${response.body}');
    }
  }

  /// Send friend request
  static Future<Map<String, dynamic>> sendFriendRequest(
      String receiverId) async {
    final url = Uri.parse('$baseUrl/api/friends/request/');
    final accessToken = await _getAccessToken();

    final response = await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
      body: json.encode({'receiver': receiverId}),
    );

    _checkUnauthorized(response);
    if (response.statusCode == 201) {
      return json.decode(response.body);
    } else {
      throw Exception('Failed to send friend request: ${response.body}');
    }
  }

  /// Get friends list
  static Future<List<dynamic>> getFriendsList() async {
    final url = Uri.parse('$baseUrl/api/friends/list/');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Failed to fetch friends list: ${response.body}');
    }
  }

  /// Get challenge leaderboard
  static Future<List<dynamic>> getChallengeLeaderboard(
      String challengeId) async {
    final url = Uri.parse('$baseUrl/api/challenges/$challengeId/leaderboard/');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Failed to fetch leaderboard: ${response.body}');
    }
  }

  /// Get user statistics
  static Future<Map<String, dynamic>> getUserStatistics() async {
    final url = Uri.parse('$baseUrl/api/user/statistics/');
    final accessToken = await _getAccessToken();

    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    } else {
      throw Exception('Failed to fetch user statistics: ${response.body}');
    }
  }

  /// Log reps for a challenge
  static Future<Map<String, dynamic>> logReps({
    required String challengeId,
    required int repsCompleted,
    String? loggedAt,
    String notes = '',
  }) async {
    final url = Uri.parse('$baseUrl/api/challenges/$challengeId/log-reps/');
    final accessToken = await _getAccessToken();
    final body = <String, dynamic>{
      'reps_completed': repsCompleted,
      'notes': notes,
    };
    if (loggedAt != null) body['logged_at'] = loggedAt;

    final response = await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
      body: json.encode(body),
    );
    _checkUnauthorized(response);
    if (response.statusCode == 200 || response.statusCode == 201) {
      return json.decode(response.body);
    }
    throw Exception('Failed to log reps: ${response.body}');
  }

  /// Fetch the current user's progress in a challenge
  static Future<Map<String, dynamic>> fetchMyProgress(
      String challengeId) async {
    final url = Uri.parse('$baseUrl/api/challenges/$challengeId/my-progress/');
    final accessToken = await _getAccessToken();
    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );
    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    }
    throw Exception('Failed to fetch progress: ${response.body}');
  }

  /// Leave a challenge
  static Future<void> leaveChallenge(String challengeId) async {
    final url = Uri.parse('$baseUrl/api/challenges/$challengeId/leave/');
    final accessToken = await _getAccessToken();
    final response = await http.delete(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );
    _checkUnauthorized(response);
    if (response.statusCode != 204) {
      throw Exception('Failed to leave challenge: ${response.body}');
    }
  }

  /// Invite a user to a challenge
  static Future<Map<String, dynamic>> inviteToChallenge(
      String challengeId, String userId) async {
    final url = Uri.parse('$baseUrl/api/challenges/$challengeId/invite/');
    final accessToken = await _getAccessToken();
    final response = await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
      body: json.encode({'user_id': userId}),
    );
    _checkUnauthorized(response);
    if (response.statusCode == 201) {
      return json.decode(response.body);
    }
    throw Exception('Failed to send invite: ${response.body}');
  }

  /// Fetch pending challenge invites for the current user
  static Future<List<dynamic>> fetchPendingInvites() async {
    final url = Uri.parse('$baseUrl/api/challenges/invites/');
    final accessToken = await _getAccessToken();
    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );
    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    }
    throw Exception('Failed to fetch invites: ${response.body}');
  }

  /// Accept or decline a challenge invite
  static Future<void> respondToInvite(int inviteId, String action) async {
    final url = Uri.parse('$baseUrl/api/challenges/invites/$inviteId/respond/');
    final accessToken = await _getAccessToken();
    final response = await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
      body: json.encode({'action': action}),
    );
    _checkUnauthorized(response);
    if (response.statusCode != 200) {
      throw Exception('Failed to respond to invite: ${response.body}');
    }
  }

  /// Register an FCM device token
  static Future<void> registerDeviceToken({
    required String token,
    String platform = 'android',
  }) async {
    final url = Uri.parse('$baseUrl/api/notifications/register-device/');
    final accessToken = await _getAccessToken();
    await http.post(
      url,
      headers: {
        'Authorization': 'Bearer $accessToken',
        'Content-Type': 'application/json',
      },
      body: json.encode({'token': token, 'platform': platform}),
    );
    // Fire-and-forget — don't throw on failure
  }

  /// Fetch notifications with unread count
  static Future<Map<String, dynamic>> fetchNotifications() async {
    final url = Uri.parse('$baseUrl/api/notifications/');
    final accessToken = await _getAccessToken();
    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );
    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    }
    throw Exception('Failed to fetch notifications: ${response.body}');
  }

  /// Mark all notifications as read
  static Future<void> markAllNotificationsRead() async {
    final url = Uri.parse('$baseUrl/api/notifications/read-all/');
    final accessToken = await _getAccessToken();
    await http.post(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );
  }

  /// Poll video processing status
  static Future<Map<String, dynamic>> getVideoStatus(String videoId) async {
    final url = Uri.parse('$baseUrl/api/challenges/videos/$videoId/status/');
    final accessToken = await _getAccessToken();
    final response = await http.get(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );
    _checkUnauthorized(response);
    if (response.statusCode == 200) {
      return json.decode(response.body);
    }
    throw Exception('Failed to fetch video status: ${response.body}');
  }

  /// Send forgot-password email
  static Future<void> forgotPassword(String email) async {
    final url = Uri.parse('$baseUrl/api/auth/forgot-password/');
    final response = await http.post(
      url,
      headers: {'Content-Type': 'application/json'},
      body: json.encode({'email': email}),
    );
    if (response.statusCode != 200) {
      throw Exception('Request failed: ${response.body}');
    }
  }

  /// Reset password with uid + token from deep link
  static Future<void> resetPassword({
    required String uid,
    required String token,
    required String newPassword,
  }) async {
    final url = Uri.parse('$baseUrl/api/auth/reset-password/');
    final response = await http.post(
      url,
      headers: {'Content-Type': 'application/json'},
      body: json
          .encode({'uid': uid, 'token': token, 'new_password': newPassword}),
    );
    if (response.statusCode != 200) {
      final body = json.decode(response.body);
      throw Exception(body['error'] ?? 'Reset failed');
    }
  }

  /// Remove friend
  static Future<void> removeFriend(String friendId) async {
    final url = Uri.parse('$baseUrl/api/friends/$friendId/remove/');
    final accessToken = await _getAccessToken();

    final response = await http.delete(
      url,
      headers: {'Authorization': 'Bearer $accessToken'},
    );

    _checkUnauthorized(response);
    if (response.statusCode != 204) {
      throw Exception('Failed to remove friend: ${response.body}');
    }
  }
}
