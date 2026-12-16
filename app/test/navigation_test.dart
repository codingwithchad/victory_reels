import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:victoryreelsapp/widgets/navigation.dart';

void main() {
  testWidgets('the athlete app has no Create tab', (tester) async {
    // Creating challenges lives in the coach section, for coaches only.
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(
        bottomNavigationBar:
            MainNavigation(selectedIndex: 0, onItemTapped: (_) {}),
      ),
    ));
    expect(find.text('Create'), findsNothing);
    expect(find.text('Home'), findsOneWidget);
    expect(find.text('Explore'), findsOneWidget);
    expect(find.text('My Challenges'), findsOneWidget);
    expect(find.text('Profile'), findsOneWidget);
  });
}
