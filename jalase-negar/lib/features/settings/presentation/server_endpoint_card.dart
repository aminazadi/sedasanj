import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/distribution.dart';
import '../../../core/platform/platform_config.dart';
import '../application/connection_controller.dart';
import '../application/server_endpoint.dart';

class ServerEndpointCard extends ConsumerStatefulWidget {
  const ServerEndpointCard({super.key});

  @override
  ConsumerState<ServerEndpointCard> createState() => _ServerEndpointCardState();
}

class _ServerEndpointCardState extends ConsumerState<ServerEndpointCard> {
  final _url = TextEditingController();
  String? _error;
  bool _busy = false;
  bool _initialized = false;

  @override
  void dispose() {
    _url.dispose();
    super.dispose();
  }

  Future<void> _save(String value) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await ref.read(serverEndpointProvider.notifier).save(value);
      if (mounted) _url.text = ref.read(serverEndpointProvider).requireValue;
    } on ConfigParseException {
      if (mounted) {
        setState(
          () => _error =
              'نشانی معتبر HTTPS وارد کنید و دوباره تلاش کنید. (JN-SERVER-0001)',
        );
      }
    } on Object {
      if (mounted) {
        setState(
          () => _error =
              'ذخیره نشانی ممکن نشد؛ دوباره تلاش کنید. (JN-SERVER-0002)',
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final endpoint = ref.watch(serverEndpointProvider);
    final connection = ref.watch(connectionControllerProvider);
    if (!_initialized && endpoint.value != null) {
      _url.text = endpoint.value!;
      _initialized = true;
    }
    final locked =
        connection.isLoading ||
        connection.hasError ||
        connection.value?.connection != null;
    return SsCard(
      title: 'نشانی سرور',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            locked
                ? 'برای تغییر سرور ابتدا از حساب یا سازمان خارج شوید.'
                : 'برای اتصال به سرور اختصاصی سازمان، نشانی سرور را وارد کنید.',
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _url,
            enabled: !locked && !_busy && endpoint.hasValue,
            textDirection: TextDirection.ltr,
            keyboardType: TextInputType.url,
            decoration: InputDecoration(
              labelText: 'نشانی سرور',
              errorText: _error,
            ),
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            children: [
              OutlinedButton(
                onPressed: locked || _busy || !endpoint.hasValue
                    ? null
                    : () => _save(_url.text),
                child: const Text('ذخیره نشانی'),
              ),
              TextButton(
                onPressed: locked || _busy || !endpoint.hasValue
                    ? null
                    : () => _save(kDefaultServerUrl),
                child: const Text('سرور پیش‌فرض'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
