import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/platform/distribution.dart';
import '../../../core/platform/platform_config.dart';
import '../../../core/providers.dart';

const _serverKey = 'custom_server_url';

final serverEndpointProvider = AsyncNotifierProvider<ServerEndpoint, String>(
  ServerEndpoint.new,
);

class ServerEndpoint extends AsyncNotifier<String> {
  @override
  Future<String> build() async {
    final db = await ref.watch(appDatabaseProvider.future);
    return await db.getSetting(_serverKey) ?? kDefaultServerUrl;
  }

  Future<void> save(String value) async {
    final uri = Uri.tryParse(value.trim());
    if (uri == null ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment) {
      throw const ConfigParseException('Invalid server address');
    }
    final url = normalizeServerUrl(value);
    final db = await ref.read(appDatabaseProvider.future);
    await db.setSetting(_serverKey, url);
    state = AsyncData(url);
  }
}
