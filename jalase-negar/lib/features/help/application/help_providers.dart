import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/platform/api_client.dart';
import '../../settings/application/connection_controller.dart';
import '../../settings/application/server_endpoint.dart';
import '../data/help_models.dart';

/// Help is public: it uses the connected server when there is one and the
/// default server otherwise, with no token.
final helpClientProvider = FutureProvider<ApiClient>((ref) async {
  final connection = (await ref.watch(
    connectionControllerProvider.future,
  )).connection;
  return ApiClient(
    serverUrl:
        connection?.serverUrl ?? await ref.watch(serverEndpointProvider.future),
  );
});

/// (search text, kind filter, offset) — records compare by value, so the
/// family caches each distinct query.
final helpSearchProvider =
    FutureProvider.family<HelpArticlesPage, (String, String?, int)>((
      ref,
      key,
    ) async {
      final (query, kind, offset) = key;
      final client = await ref.watch(helpClientProvider.future);
      return client.helpArticles(query: query, kind: kind, offset: offset);
    });

final helpArticleProvider = FutureProvider.family<HelpArticle, String>((
  ref,
  slug,
) async {
  final client = await ref.watch(helpClientProvider.future);
  return client.helpArticle(slug);
});

final helpErrorProvider = FutureProvider.family<HelpErrorInfo, String>((
  ref,
  code,
) async {
  final client = await ref.watch(helpClientProvider.future);
  return client.helpError(code);
});
