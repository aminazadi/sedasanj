import 'dart:io';

/// Which channel this build was made for. Set with `--dart-define=STORE=<name>`:
/// `direct` (default: our own server, with the in-app updater), `bazaar`, `myket`,
/// `sibapp`, `anardooni`, `desktop` (Windows/macOS). Store builds are updated by the store, never by the app itself.
const String kStoreChannel = String.fromEnvironment(
  'STORE',
  defaultValue: 'direct',
);

/// True only for the direct Android build, the one that may download and install its own APK.
bool get selfUpdateEnabled => kStoreChannel == 'direct' && Platform.isAndroid;

/// Whether [channel] is one of the two stores that forbid another payment channel.
bool isStoreChannel(String channel) =>
    channel == 'bazaar' || channel == 'myket';

/// True for the Cafe Bazaar and Myket builds. Both stores accept only their own payment
/// channel inside the app, so these builds never offer the bank gateway; the server refuses
/// that route too (`payment_store_only`), and the app sends the channel as `X-Client-Channel`.
bool get isStoreBuild => isStoreChannel(kStoreChannel);

/// The store's Persian name, for text that has to say where payment happens.
String storeNameFor(String channel) => switch (channel) {
  'bazaar' => 'کافه‌بازار',
  'myket' => 'مایکت',
  _ => 'فروشگاه',
};

String get storeChannelName => storeNameFor(kStoreChannel);

/// Whether the Settings "check for update" card is shown (only builds that update themselves).
bool get updateCardVisible => kStoreChannel == 'direct';

/// The Android/iOS foreground service keeps recording alive with the screen off; desktops have none.
bool get hasForegroundService => Platform.isAndroid || Platform.isIOS;

/// `mobile_scanner` has no Windows implementation, so QR scanning is hidden there
/// (config file and pasted text still connect the app).
bool get qrScanSupported => !Platform.isWindows;

/// Server used by phone-number sign-in (the stand-alone account). Override with
/// `--dart-define=SERVER_URL=https://host` for staging or local development.
const String kDefaultServerUrl = String.fromEnvironment(
  'SERVER_URL',
  defaultValue: 'https://sedasanj.ir',
);
