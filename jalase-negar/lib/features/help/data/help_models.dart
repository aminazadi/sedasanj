/// Help-centre articles and error codes as the public API sends them.
library;

class HelpArticleSummary {
  const HelpArticleSummary({
    required this.slug,
    required this.title,
    required this.summary,
    required this.kind,
    this.categoryTitle,
    this.updatedAt,
  });

  factory HelpArticleSummary.fromJson(Map<String, dynamic> json) =>
      HelpArticleSummary(
        slug: json['slug'] as String,
        title: json['title'] as String? ?? '',
        summary: json['summary'] as String? ?? '',
        kind: json['kind'] as String? ?? 'article',
        categoryTitle: json['category_title'] as String?,
        updatedAt: json['updated_at'] is String
            ? DateTime.tryParse(json['updated_at'] as String)
            : null,
      );

  final String slug;
  final String title;
  final String summary;
  final String kind;
  final String? categoryTitle;
  final DateTime? updatedAt;

  String get kindLabel => switch (kind) {
    'error' => 'کد خطا',
    'faq' => 'سؤال متداول',
    _ => 'مقاله',
  };
}

class HelpArticlesPage {
  const HelpArticlesPage({required this.items, required this.total});

  factory HelpArticlesPage.fromJson(Map<String, dynamic> json) =>
      HelpArticlesPage(
        items: [
          for (final raw in (json['items'] as List? ?? const []))
            HelpArticleSummary.fromJson(raw as Map<String, dynamic>),
        ],
        total: (json['total'] as num?)?.toInt() ?? 0,
      );

  final List<HelpArticleSummary> items;
  final int total;
}

class HelpArticle {
  const HelpArticle({
    required this.slug,
    required this.title,
    required this.summary,
    required this.bodyHtml,
    required this.kind,
    this.categoryTitle,
    this.errorCodes = const [],
    this.updatedAt,
  });

  factory HelpArticle.fromJson(Map<String, dynamic> json) => HelpArticle(
    slug: json['slug'] as String,
    title: json['title'] as String? ?? '',
    summary: json['summary'] as String? ?? '',
    bodyHtml: json['body_html'] as String? ?? '',
    kind: json['kind'] as String? ?? 'article',
    categoryTitle: json['category_title'] as String?,
    errorCodes: [
      for (final raw in (json['error_codes'] as List? ?? const []))
        raw as String,
    ],
    updatedAt: json['updated_at'] is String
        ? DateTime.tryParse(json['updated_at'] as String)
        : null,
  );

  final String slug;
  final String title;
  final String summary;
  final String bodyHtml;
  final String kind;
  final String? categoryTitle;
  final List<String> errorCodes;
  final DateTime? updatedAt;
}

class HelpErrorInfo {
  const HelpErrorInfo({
    required this.code,
    required this.title,
    required this.quickAction,
    this.severity = 'error',
    this.articleSlug,
    this.articleTitle,
    this.articlePublished = false,
  });

  factory HelpErrorInfo.fromJson(Map<String, dynamic> json) => HelpErrorInfo(
    code: json['code'] as String? ?? '',
    title: json['title'] as String? ?? '',
    quickAction: json['quick_action'] as String? ?? '',
    severity: json['severity'] as String? ?? 'error',
    articleSlug: json['article_slug'] as String?,
    articleTitle: json['article_title'] as String?,
    articlePublished: json['article_published'] == true,
  );

  final String code;
  final String title;
  final String quickAction;
  final String severity;
  final String? articleSlug;
  final String? articleTitle;
  final bool articlePublished;
}
