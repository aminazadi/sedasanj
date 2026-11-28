import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_widget_from_html_core/flutter_widget_from_html_core.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/utils/format.dart';
import '../application/help_providers.dart';
import '../data/help_models.dart';

/// One help article, rendered from the server's sanitised HTML.
class HelpArticleScreen extends ConsumerWidget {
  const HelpArticleScreen({super.key, required this.slug});

  final String slug;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final article = ref.watch(helpArticleProvider(slug));
    return Scaffold(
      appBar: SsAppBar(title: const Text('مقالهٔ راهنما')),
      body: article.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'دریافت مقاله ناموفق بود.',
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: 8),
                Text('$error', textAlign: TextAlign.center),
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  onPressed: () => ref.invalidate(helpArticleProvider(slug)),
                  icon: const Icon(Icons.refresh),
                  label: const Text('تلاش دوباره'),
                ),
              ],
            ),
          ),
        ),
        data: (article) => _ArticleBody(article: article),
      ),
    );
  }
}

class _ArticleBody extends StatelessWidget {
  const _ArticleBody({required this.article});

  final HelpArticle article;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final textStyle = Theme.of(context).textTheme.bodyMedium;
    return ListView(
      padding: EdgeInsets.fromLTRB(
        16,
        16,
        16,
        24 + MediaQuery.paddingOf(context).bottom,
      ),
      children: [
        Text(article.title, style: Theme.of(context).textTheme.titleLarge),
        const SizedBox(height: 6),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            SsBadge(switch (article.kind) {
              'error' => 'کد خطا',
              'faq' => 'سؤال متداول',
              _ => 'مقاله',
            }),
            if (article.categoryTitle != null)
              Text(
                article.categoryTitle!,
                style: Theme.of(
                  context,
                ).textTheme.bodySmall?.copyWith(color: colors.neutral),
              ),
            if (article.updatedAt != null)
              Text(
                'به‌روزرسانی: ${formatJalaliDay(article.updatedAt!)}',
                style: Theme.of(
                  context,
                ).textTheme.bodySmall?.copyWith(color: colors.neutral),
              ),
          ],
        ),
        if (article.summary.isNotEmpty) ...[
          const SizedBox(height: 12),
          Text(
            article.summary,
            style: Theme.of(
              context,
            ).textTheme.bodyMedium?.copyWith(color: colors.neutral),
          ),
        ],
        const SizedBox(height: 16),
        SsCard(
          child: ArticleHtml(html: article.bodyHtml, textStyle: textStyle),
        ),
        if (article.errorCodes.isNotEmpty) ...[
          const SizedBox(height: 20),
          const SsSectionTitle(title: 'کدهای خطای مرتبط'),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final code in article.errorCodes)
                ActionChip(
                  label: Text(toPersianDigits(code)),
                  onPressed: () =>
                      context.push('/help/errors/${Uri.encodeComponent(code)}'),
                ),
            ],
          ),
        ],
      ],
    );
  }
}

/// The server writes article bodies as HTML; this keeps links tappable and
/// the text in the app's own font and line height.
class ArticleHtml extends StatelessWidget {
  const ArticleHtml({super.key, required this.html, this.textStyle});

  final String html;
  final TextStyle? textStyle;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    return HtmlWidget(
      html,
      textStyle: textStyle,
      onTapUrl: (url) async {
        final uri = Uri.tryParse(url);
        if (uri != null) {
          await launchUrl(uri, mode: LaunchMode.externalApplication);
        }
        return true;
      },
      customStylesBuilder: (element) {
        final style = element.localName;
        if (style == 'h1' || style == 'h2' || style == 'h3') {
          return {
            'color': _css(colors.ink),
            'font-weight': '600',
            'margin': '12px 0 6px',
          };
        }
        if (style == 'a') {
          return {'color': _css(colors.primary)};
        }
        if (style == 'code') {
          return {
            'background-color': _css(colors.selected),
            'padding': '1px 4px',
            'direction': 'ltr',
          };
        }
        return null;
      },
    );
  }

  static String _css(Color color) =>
      '#${color.toARGB32().toRadixString(16).padLeft(8, '0').substring(2)}';
}
