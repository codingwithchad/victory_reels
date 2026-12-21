// Staying signed in: reading a JWT's expiry decides when the app renews it.
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:victoryreelsapp/services/api_service.dart';

String jwtExpiring(DateTime at) {
  String part(Object o) =>
      base64Url.encode(utf8.encode(json.encode(o))).replaceAll('=', '');
  return '${part({'alg': 'HS256'})}.'
      '${part({'exp': at.millisecondsSinceEpoch ~/ 1000})}.sig';
}

void main() {
  final now = DateTime.utc(2027, 1, 5, 12);

  test('reads the expiry out of a token', () {
    final at = DateTime.utc(2027, 1, 6, 12);
    expect(ApiService.tokenExpiry(jwtExpiring(at)), at);
  });

  test('a token that is not a JWT has no expiry and is never fresh', () {
    expect(ApiService.tokenExpiry('nonsense'), isNull);
    expect(ApiService.tokenExpiry(''), isNull);
    expect(ApiService.tokenIsFresh('a.b.c', now: now), isFalse);
  });

  test('fresh until the margin before expiry', () {
    final token = jwtExpiring(now.add(const Duration(minutes: 10)));
    expect(ApiService.tokenIsFresh(token, now: now), isTrue);
    expect(
        ApiService.tokenIsFresh(token,
            now: now, margin: const Duration(minutes: 15)),
        isFalse);
  });

  test('an expired token is not fresh', () {
    final token = jwtExpiring(now.subtract(const Duration(seconds: 1)));
    expect(ApiService.tokenIsFresh(token, now: now, margin: Duration.zero),
        isFalse);
  });
}
