import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/platform/api_client.dart';
import '../../settings/application/connection_controller.dart';

/// The account-wide document library, keyed by the search term.
final documentsLibraryProvider = FutureProvider.autoDispose
    .family<DocumentsLibraryPage, String>((ref, query) async {
      final client = await ref.watch(personalClientProvider.future);
      return client
          .documentsLibrary(query: query, limit: 100)
          .timeout(
            const Duration(seconds: 20),
            onTimeout: () => throw StateError('documents_timeout'),
          );
    });
