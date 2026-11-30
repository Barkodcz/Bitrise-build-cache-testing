import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:showcase_flutter/main.dart';

void main() {
  testWidgets('Shows leaf value and native-call button', (WidgetTester tester) async {
    await tester.pumpWidget(const MyApp());

    expect(find.textContaining('leaf:'), findsOneWidget);
    expect(find.textContaining('native:'), findsOneWidget);
    expect(find.byIcon(Icons.phone_android), findsOneWidget);
  });
}
