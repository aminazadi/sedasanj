import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/features/catalog/application/catalog_providers.dart';
import 'package:jalase_negar/features/documents/application/library_providers.dart';
import 'package:jalase_negar/features/documents/presentation/document_library_screen.dart';

void main() {
  testWidgets('the library lists documents with their meeting and type', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          outputTypesProvider.overrideWith((ref) => Stream.value(const [])),
          documentsLibraryProvider.overrideWith(
            (ref, query) async => const DocumentsLibraryPage(
              total: 1,
              items: [
                LibraryDocument(
                  id: 'd1',
                  meetingId: 'm1',
                  meetingTitle: 'جلسهٔ هیئت‌مدیره',
                  outputType: 'minutes',
                  status: 'done',
                  progressPct: 100,
                ),
              ],
            ),
          ),
        ],
        child: const MaterialApp(home: DocumentLibraryScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('جلسهٔ هیئت‌مدیره'), findsOneWidget);
    expect(find.text('آماده'), findsOneWidget);
    expect(find.textContaining('۱ سند'), findsOneWidget);
  });

  testWidgets('an empty library explains what will appear there', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          outputTypesProvider.overrideWith((ref) => Stream.value(const [])),
          documentsLibraryProvider.overrideWith(
            (ref, query) async =>
                const DocumentsLibraryPage(total: 0, items: []),
          ),
        ],
        child: const MaterialApp(home: DocumentLibraryScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('سندی پیدا نشد'), findsOneWidget);
    expect(find.textContaining('بعد از پردازش جلسه'), findsOneWidget);
  });
}
