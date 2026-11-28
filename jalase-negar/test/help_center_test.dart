import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/help/application/help_providers.dart';
import 'package:jalase_negar/features/help/data/help_models.dart';
import 'package:jalase_negar/features/help/presentation/help_article_screen.dart';
import 'package:jalase_negar/features/help/presentation/help_center_screen.dart';

Widget _app(Widget home) {
  return MaterialApp(
    theme: buildAppTheme(),
    locale: const Locale('fa'),
    supportedLocales: const [Locale('fa')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    home: home,
  );
}

void main() {
  test('an article keeps its body, kind and error codes', () {
    final article = HelpArticle.fromJson({
      'slug': 'jalase-negar-store-purchase',
      'title': 'خرید از بازار و مایکت',
      'summary': 'اگر پرداخت انجام شد ولی ساعت اضافه نشد…',
      'body_html': '<p>متن مقاله</p>',
      'kind': 'faq',
      'category_title': 'خرید و اعتبار',
      'error_codes': ['JN-STORE-0001'],
      'updated_at': '2026-11-27T10:00:00Z',
    });

    expect(article.bodyHtml, contains('متن مقاله'));
    expect(article.errorCodes, ['JN-STORE-0001']);
    expect(article.categoryTitle, 'خرید و اعتبار');
    expect(
      HelpArticleSummary.fromJson({'slug': 's', 'kind': 'faq'}).kindLabel,
      'سؤال متداول',
    );
  });

  testWidgets('the help centre lists articles from the server', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          helpSearchProvider.overrideWith(
            (ref, key) async => const HelpArticlesPage(
              total: 1,
              items: [
                HelpArticleSummary(
                  slug: 'buy-hours',
                  title: 'چطور ساعت اضافه بخرم؟',
                  summary: 'از حساب من، بخش پلن و خرید ساعت.',
                  kind: 'faq',
                  categoryTitle: 'خرید و اعتبار',
                ),
              ],
            ),
          ),
        ],
        child: _app(const HelpCenterScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('چطور ساعت اضافه بخرم؟'), findsOneWidget);
    expect(find.text('سؤال متداول · خرید و اعتبار'), findsOneWidget);
    expect(find.text('جست‌وجو در راهنما…'), findsOneWidget);
  });

  testWidgets('an empty search explains what to do next', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          helpSearchProvider.overrideWith(
            (ref, key) async => const HelpArticlesPage(items: [], total: 0),
          ),
        ],
        child: _app(const HelpCenterScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('موردی پیدا نشد'), findsOneWidget);
    expect(
      find.text('عبارت دیگری جست‌وجو کنید یا فیلتر را بردارید.'),
      findsOneWidget,
    );
  });

  testWidgets('an article renders its HTML body', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          helpArticleProvider.overrideWith(
            (ref, slug) async => const HelpArticle(
              slug: 'buy-hours',
              title: 'خرید ساعت اضافه',
              summary: '',
              bodyHtml: '<p>ساعت اضافه از پلن جدا است.</p>',
              kind: 'article',
              errorCodes: ['JN-BILL-0003'],
            ),
          ),
        ],
        child: _app(const HelpArticleScreen(slug: 'buy-hours')),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('خرید ساعت اضافه'), findsOneWidget);
    expect(
      find.textContaining('ساعت اضافه از پلن جدا است', findRichText: true),
      findsOneWidget,
    );
    expect(find.text('کدهای خطای مرتبط'), findsOneWidget);
  });
}
