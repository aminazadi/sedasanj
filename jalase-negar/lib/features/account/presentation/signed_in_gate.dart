import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/widgets/ss_widgets.dart';
import '../../settings/application/connection_controller.dart';

/// Shows [child] only for a signed-in personal account. A visitor gets an
/// invitation to sign in and come back to [returnTo] instead of a page that
/// can only show an error.
class SignedInGate extends ConsumerWidget {
  const SignedInGate({super.key, required this.returnTo, required this.child});

  final String returnTo;
  final Widget child;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final connection = ref.watch(connectionControllerProvider);
    return connection.when(
      loading: () => const Center(child: SsProcessingMark(size: 30)),
      error: (error, _) => _RetryCard(
        onRetry: () => ref.invalidate(connectionControllerProvider),
      ),
      data: (state) => state.connection?.personal == true
          ? child
          : _SignInPrompt(returnTo: returnTo),
    );
  }
}

class _SignInPrompt extends StatelessWidget {
  const _SignInPrompt({required this.returnTo});

  final String returnTo;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return ListView(
      padding: EdgeInsets.fromLTRB(
        16,
        16,
        16,
        24 + MediaQuery.paddingOf(context).bottom,
      ),
      children: [
        SsCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('حساب شخصی ندارید', style: theme.textTheme.titleMedium),
              const SizedBox(height: 6),
              Text(
                'با شمارهٔ موبایل وارد شوید تا نشان‌ها، اسناد و ساعت‌های '
                'باقی‌مانده حسابتان همین‌جا باشد.',
                style: theme.textTheme.bodySmall,
              ),
              const SizedBox(height: 14),
              FilledButton(
                onPressed: () => context.push(
                  '/login?return=${Uri.encodeComponent(returnTo)}',
                ),
                child: const Text('ورود یا ثبت‌نام'),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _RetryCard extends StatelessWidget {
  const _RetryCard({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return ListView(
      padding: EdgeInsets.fromLTRB(
        16,
        16,
        16,
        24 + MediaQuery.paddingOf(context).bottom,
      ),
      children: [
        SsCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('وضعیت حساب خوانده نشد', style: theme.textTheme.titleMedium),
              const SizedBox(height: 10),
              OutlinedButton(
                onPressed: onRetry,
                child: const Text('تلاش دوباره'),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
