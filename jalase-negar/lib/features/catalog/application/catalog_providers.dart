import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/platform/api_client.dart';
import '../../../core/providers.dart';
import '../../meetings/data/meeting.dart';
import '../../plans/data/billing_models.dart';
import '../../settings/application/connection_controller.dart';
import '../../settings/application/server_endpoint.dart';
import '../data/catalog_repository.dart';

/// The catalogue repository, pointed at the connected server or the default one. It is
/// usable without signing in.
final catalogRepositoryProvider = FutureProvider<CatalogRepository>((
  ref,
) async {
  final db = await ref.watch(appDatabaseProvider.future);
  final configuredServer = await ref.watch(serverEndpointProvider.future);
  final server =
      (await ref.watch(
        connectionControllerProvider.future,
      )).connection?.serverUrl ??
      configuredServer;
  return CatalogRepository(db: db, serverUrl: server);
});

/// The local category stays selectable when the published catalogue is unavailable.
const builtinMeetingMinutes = OutputTypeInfo(
  code: kBuiltinOutputType,
  title: 'صورت جلسه عمومی',
  description: 'صورت‌جلسه‌ی کامل این جلسه',
  automatic: true,
  fields: [],
);

/// Every published category, including the built-in minutes.
final meetingTypesProvider = StreamProvider.autoDispose<List<OutputTypeInfo>>((
  ref,
) async* {
  final repo = await ref.watch(catalogRepositoryProvider.future);
  await for (final value in repo.outputTypes()) {
    yield value.value.any((type) => type.code == kBuiltinOutputType)
        ? value.value
        : [builtinMeetingMinutes, ...value.value];
  }
}, retry: (_, _) => null);

/// Categories for adding another output.
final outputTypesProvider = StreamProvider.autoDispose<List<OutputTypeInfo>>((
  ref,
) async* {
  final repo = await ref.watch(catalogRepositoryProvider.future);
  await for (final value in repo.outputTypes()) {
    yield [
      for (final type in value.value)
        if (type.code != kBuiltinOutputType) type,
    ];
  }
}, retry: (_, _) => null);

/// No automatic retry: the plans screen shows the failure with its own «تلاش دوباره» button,
/// and retrying ten times in the background would only keep a spinner on screen.
final plansProvider = StreamProvider<PlansResult>((ref) async* {
  final repo = await ref.watch(catalogRepositoryProvider.future);
  await for (final value in repo.plans()) {
    yield value.value;
  }
}, retry: (_, _) => null);

final tokenPackagesProvider = StreamProvider<List<PackInfo>>((ref) async* {
  final repo = await ref.watch(catalogRepositoryProvider.future);
  await for (final value in repo.tokenPackages()) {
    yield value.value;
  }
}, retry: (_, _) => null);
