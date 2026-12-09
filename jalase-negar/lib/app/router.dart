import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../features/account/presentation/account_screen.dart';
import '../features/account/presentation/badges_screen.dart';
import '../features/account/presentation/signed_in_gate.dart';
import '../features/account/presentation/devices_screen.dart';
import '../features/account/presentation/credit_grants_screen.dart';
import '../features/account/presentation/order_receipt_screen.dart';
import '../features/account/presentation/credit_ledger_screen.dart';
import '../features/account/presentation/orders_screen.dart';
import '../features/account/presentation/payment_result_screen.dart';
import '../features/account/presentation/usage_history_screen.dart';
import '../features/app_lock/application/app_lock_providers.dart';
import '../features/app_lock/presentation/app_lock_screen.dart';
import '../features/auth/presentation/login_screen.dart';
import '../features/documents/presentation/document_library_screen.dart';
import '../features/guide/presentation/guide_screen.dart';
import '../features/help/presentation/help_article_screen.dart';
import '../features/help/presentation/help_center_screen.dart';
import '../features/help/presentation/help_error_screen.dart';
import '../features/meetings/presentation/meeting_detail_screen.dart';
import '../features/meetings/presentation/meetings_screen.dart';
import '../features/models/presentation/models_screen.dart';
import '../features/onboarding/intro/intro_progress.dart';
import '../features/onboarding/intro/intro_screen.dart';
import '../features/onboarding/permissions_screen.dart';
import '../features/onboarding/tour_overlay.dart';
import '../features/onboarding/tour_progress.dart';
import '../features/onboarding/tour_step.dart';
import '../features/people/presentation/enroll_screen.dart';
import '../features/people/presentation/new_person_screen.dart';
import '../features/people/presentation/people_screen.dart';
import '../features/plans/presentation/plans_screen.dart';
import '../features/plans/presentation/progress_screen.dart';
import '../features/people/presentation/person_screen.dart';
import '../features/recording/presentation/recording_screen.dart';
import '../features/settings/presentation/settings_screen.dart';
import '../features/settings/application/connection_controller.dart';
import 'shell_screen.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final router = GoRouter(
    // Re-runs `redirect` the instant the app-lock state flips, so a resume
    // that locks the app (or a successful unlock) takes effect immediately
    // instead of waiting for the next navigation attempt.
    refreshListenable: ref.watch(appLockRuntimeProvider),
    // The bank page reopens the app with jalasenegar://payment/result; show the
    // plans screen, which re-checks the pending order by itself.
    redirect: (context, state) async {
      if (ref.read(appLockRuntimeProvider).locked) {
        return state.uri.path == '/lock' ? null : '/lock';
      }
      // Unlocked while still sitting on /lock (successful device auth): leave
      // the gate for the home screen. Returning null here kept the user on
      // the lock page after a successful fingerprint.
      if (state.uri.path == '/lock') return '/';
      // The bank page sends buyers back with jalasenegar://payment/result.
      if (state.uri.path == '/result') {
        return Uri(
          path: '/payment/result',
          queryParameters: state.uri.queryParameters,
        ).toString();
      }
      // The account area is only for signed-in personal accounts: a visitor is
      // sent straight to sign-in (with a return target) instead of landing on
      // the account hub's signed-out placeholder. The guided tour is exempt:
      // its connection step points here to explain how to connect, and a
      // first-run user has not signed in yet, so the redirect would end the
      // tour on the sign-in screen instead of showing that step.
      if (state.uri.path.startsWith('/account') &&
          !TourStep.isTourLocation(state.uri)) {
        final signedIn =
            (await ref.read(
              connectionControllerProvider.future,
            )).connection?.personal ==
            true;
        if (!signedIn) {
          return '/login?return=${Uri.encodeComponent(state.uri.toString())}';
        }
      }
      return null;
    },
    routes: [
      GoRoute(
        path: '/lock',
        builder: (context, state) => const AppLockScreen(),
      ),
      ShellRoute(
        builder: (context, state, child) =>
            _withTour(state, ShellScreen(child: child)),
        routes: [
          GoRoute(
            path: '/',
            redirect: (context, state) async {
              if (state.uri.queryParameters.containsKey('tour')) return null;
              if (!await ref.read(introProgressProvider.future)) {
                return '/intro';
              }
              final seen = await ref.read(tourProgressProvider.future);
              return seen ? null : TourStep.welcome.location();
            },
            builder: (context, state) => const MeetingsScreen(),
          ),
          GoRoute(
            path: '/settings',
            builder: (context, state) => const SettingsScreen(),
          ),
          GoRoute(
            path: '/guide',
            builder: (context, state) => const GuideScreen(),
          ),
          GoRoute(
            path: '/account',
            builder: (context, state) => const AccountScreen(),
            routes: [
              GoRoute(
                path: 'credits',
                builder: (context, state) => const CreditGrantsScreen(),
                routes: [
                  GoRoute(
                    path: 'ledger',
                    builder: (context, state) => const CreditLedgerScreen(),
                  ),
                ],
              ),
              GoRoute(
                path: 'usage',
                builder: (context, state) => const UsageHistoryScreen(),
              ),
              GoRoute(
                path: 'devices',
                builder: (context, state) => const DevicesScreen(),
              ),
              GoRoute(
                path: 'badges',
                builder: (context, state) => const BadgesScreen(),
              ),
              GoRoute(
                path: 'orders',
                builder: (context, state) => const OrdersScreen(),
                routes: [
                  GoRoute(
                    path: ':id',
                    builder: (context, state) => OrderReceiptScreen(
                      orderId: state.pathParameters['id']!,
                    ),
                  ),
                ],
              ),
            ],
          ),
          GoRoute(
            path: '/people',
            builder: (context, state) => const PeopleScreen(),
          ),
          GoRoute(
            path: '/badges',
            builder: (context, state) => const SignedInGate(
              returnTo: '/badges',
              child: BadgesScreen(embedded: true),
            ),
          ),
          GoRoute(
            path: '/documents',
            builder: (context, state) => const SignedInGate(
              returnTo: '/documents',
              child: DocumentLibraryScreen(embedded: true),
            ),
          ),
        ],
      ),
      GoRoute(
        path: '/intro',
        builder: (context, state) =>
            IntroScreen(replay: state.uri.queryParameters['replay'] == '1'),
      ),
      GoRoute(
        path: '/login',
        builder: (context, state) => LoginScreen(
          popOnSuccess: state.uri.queryParameters['back'] == '1',
          returnTo: state.uri.queryParameters['return'],
        ),
      ),
      GoRoute(
        path: '/plans',
        builder: (context, state) => PlansScreen(
          openStorage: state.uri.queryParameters['section'] == 'storage',
        ),
      ),
      GoRoute(
        path: '/payment/result',
        builder: (context, state) => PaymentResultScreen(
          orderId: state.uri.queryParameters['order'],
          statusHint: state.uri.queryParameters['status'],
        ),
      ),
      GoRoute(
        path: '/progress',
        builder: (context, state) => const ProgressScreen(),
      ),
      GoRoute(
        path: '/help',
        builder: (context, state) => const HelpCenterScreen(),
      ),
      GoRoute(
        path: '/help/articles/:slug',
        builder: (context, state) =>
            HelpArticleScreen(slug: state.pathParameters['slug']!),
      ),
      GoRoute(
        path: '/help/errors/:code',
        builder: (context, state) =>
            HelpErrorScreen(code: state.pathParameters['code']!),
      ),
      GoRoute(
        path: '/permissions',
        builder: (context, state) => const PermissionsScreen(),
      ),
      GoRoute(
        path: '/record',
        builder: (context, state) => _withTour(state, const RecordingScreen()),
      ),
      GoRoute(
        path: '/meeting/:id',
        builder: (context, state) =>
            MeetingDetailScreen(meetingId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/people/new',
        builder: (context, state) => NewPersonScreen(
          returnPerson: state.uri.queryParameters['return'] == '1',
        ),
      ),
      GoRoute(
        path: '/people/:id',
        builder: (context, state) =>
            PersonScreen(personId: state.pathParameters['id']!),
      ),
      GoRoute(
        path: '/people/:id/enroll',
        builder: (context, state) => EnrollScreen(
          personId: state.pathParameters['id']!,
          popOnFinish: state.uri.queryParameters['return'] == '1',
        ),
      ),
      GoRoute(
        path: '/models',
        builder: (context, state) => _withTour(state, const ModelsScreen()),
      ),
    ],
  );
  ref.onDispose(router.dispose);
  return router;
});

Widget _withTour(GoRouterState state, Widget child) {
  final step = TourStep.fromUri(state.uri);
  if (step == null) return child;
  return TourOverlay(
    step: step,
    fromSettings: state.uri.queryParameters['from'] == 'settings',
    child: child,
  );
}
