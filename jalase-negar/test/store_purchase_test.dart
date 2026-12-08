import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';
import 'package:jalase_negar/features/plans/store_purchase.dart';
import 'package:jalase_negar/features/plans/store_purchase_store.dart';

class _Api extends ApiClient {
  _Api({this.verifyFails = false, this.rejectSkus = const {}})
    : super(serverUrl: 'https://example.test');
  final bool verifyFails;
  final Set<String> rejectSkus;
  final verified = <String>[];

  @override
  Future<StoreCatalogue> storeSkus(String store) async => (
    skuToPlan: {'jn_plus_month': 'jn_plus'},
    skuToPack: <String, String>{},
    storage: const [
      StorageOffer(
        id: 'version',
        name: 'Cloud',
        capacityGib: 2,
        priceToman: 10000,
        termDays: 30,
        sku: 'jn_cloud',
      ),
    ],
    recoverableStorageSkus: const <String>{'jn_cloud', 'jn_retired_cloud'},
    payload: 'tenant-1',
  );

  @override
  Future<void> verifyStorePurchase({
    required String store,
    required String sku,
    required String purchaseToken,
  }) async {
    if (verifyFails || rejectSkus.contains(sku)) {
      throw StateError('server said no');
    }
    verified.add('$store:$sku:$purchaseToken');
  }
}

class _Sdk implements StoreBillingSdk {
  _Sdk(this.token, {List<StoreOwnedProduct> owned = const []})
    : pending = owned;
  final String? token;
  final List<StoreOwnedProduct> pending;
  final payloads = <String>[];
  final consumed = <String>[];

  @override
  Future<String?> purchase(String sku, String developerPayload) async {
    payloads.add(developerPayload);
    return token;
  }

  @override
  Future<void> consume(String purchaseToken) async =>
      consumed.add(purchaseToken);

  @override
  Future<List<StoreOwnedProduct>> owned() async => pending;

  @override
  Future<String?> priceFor(String sku) async => null;
}

class _Pending implements PendingPurchaseStore {
  PendingStorePurchase? value;

  @override
  Future<void> save(PendingStorePurchase purchase) async => value = purchase;

  @override
  Future<PendingStorePurchase?> load() async => value;

  @override
  Future<void> clear() async => value = null;
}

void main() {
  test('a plan is bought through the store product mapped to it', () async {
    final api = _Api();
    final sdk = _Sdk('tok-4');
    await buyFromStore(
      api: api,
      sdk: sdk,
      store: 'bazaar',
      planCode: 'jn_plus',
    );
    expect(api.verified, ['bazaar:jn_plus_month:tok-4']);
    await expectLater(
      buyFromStore(api: api, sdk: sdk, store: 'bazaar', planCode: 'jn_gold'),
      throwsStateError,
    );
  });

  test(
    'the server confirms first and the purchase is consumed only afterwards',
    () async {
      final api = _Api();
      final sdk = _Sdk('tok-1');
      final result = await buyFromStore(
        api: api,
        sdk: sdk,
        store: 'myket',
        sku: 'jn_plus_month',
      );
      expect(result.activated, isTrue);
      expect(api.verified, ['myket:jn_plus_month:tok-1']);
      expect(sdk.payloads, ['tenant-1']);
      expect(sdk.consumed, ['tok-1']);
    },
  );

  test('a cancelled store sheet changes nothing', () async {
    final api = _Api();
    final sdk = _Sdk(null);
    final result = await buyFromStore(
      api: api,
      sdk: sdk,
      store: 'bazaar',
      sku: 'jn_plus_month',
    );
    expect(result.activated, isFalse);
    expect(api.verified, isEmpty);
    expect(sdk.consumed, isEmpty);
  });

  test(
    'a storage SKU is bought and retired storage can still be recovered',
    () async {
      final api = _Api();
      final sdk = _Sdk(
        'new-token',
        owned: const [
          StoreOwnedProduct(sku: 'jn_retired_cloud', token: 'old-token'),
        ],
      );
      await buyFromStore(api: api, sdk: sdk, store: 'bazaar', sku: 'jn_cloud');
      final catalogue = await api.storeSkus('bazaar');
      expect(
        await recoverStorePurchases(
          api: api,
          sdk: sdk,
          store: 'bazaar',
          skus: catalogue.recoverableStorageSkus,
        ),
        1,
      );
      expect(api.verified, [
        'bazaar:jn_cloud:new-token',
        'bazaar:jn_retired_cloud:old-token',
      ]);
      expect(sdk.consumed, ['new-token', 'old-token']);
      await expectLater(
        buyFromStore(
          api: api,
          sdk: sdk,
          store: 'bazaar',
          sku: 'jn_retired_cloud',
        ),
        throwsStateError,
      );
    },
  );

  test(
    'a rejected verification keeps the purchase unconsumed for a retry',
    () async {
      final sdk = _Sdk('tok-2');
      await expectLater(
        buyFromStore(
          api: _Api(verifyFails: true),
          sdk: sdk,
          store: 'bazaar',
          sku: 'jn_plus_month',
        ),
        throwsStateError,
      );
      expect(sdk.consumed, isEmpty);
    },
  );

  test('a paid token survives a failed confirmation and is retried', () async {
    final pending = _Pending();
    final sdk = _Sdk('tok-5');
    await expectLater(
      buyFromStore(
        api: _Api(verifyFails: true),
        sdk: sdk,
        store: 'bazaar',
        sku: 'jn_plus_month',
        pending: pending,
      ),
      throwsStateError,
    );
    expect(pending.value?.token, 'tok-5');
    expect(sdk.consumed, isEmpty);

    final api = _Api();
    final done = await retryPendingPurchase(
      api: api,
      sdk: sdk,
      pending: pending,
    );
    expect(done, isTrue);
    expect(api.verified, ['bazaar:jn_plus_month:tok-5']);
    expect(sdk.consumed, ['tok-5']);
    expect(pending.value, isNull);
  });

  test(
    'a product the server does not sell is refused before any payment',
    () async {
      final sdk = _Sdk('tok-3');
      await expectLater(
        buyFromStore(api: _Api(), sdk: sdk, store: 'myket', sku: 'unknown'),
        throwsStateError,
      );
      expect(sdk.payloads, isEmpty);
    },
  );

  test(
    'purchases left in the store inventory are confirmed and consumed at start',
    () async {
      final api = _Api();
      final sdk = _Sdk(
        null,
        owned: const [
          StoreOwnedProduct(sku: 'jn_plus_month', token: 'inv-1'),
          StoreOwnedProduct(sku: 'jn_plus_month', token: 'inv-2'),
        ],
      );
      final recovered = await recoverStorePurchases(
        api: api,
        sdk: sdk,
        store: 'myket',
        skus: {'jn_plus_month'},
      );
      expect(recovered, 2);
      expect(api.verified, [
        'myket:jn_plus_month:inv-1',
        'myket:jn_plus_month:inv-2',
      ]);
      expect(sdk.consumed, ['inv-1', 'inv-2']);
    },
  );

  test('one rejected recovery does not stop the rest', () async {
    final api = _Api(rejectSkus: {'jn_plus_month'});
    final sdk = _Sdk(
      null,
      owned: const [
        StoreOwnedProduct(sku: 'jn_plus_month', token: 'bad'),
        StoreOwnedProduct(sku: 'jn_pack_4', token: 'good'),
      ],
    );
    final recovered = await recoverStorePurchases(
      api: api,
      sdk: sdk,
      store: 'bazaar',
      skus: {'jn_plus_month', 'jn_pack_4'},
    );
    expect(recovered, 1);
    expect(api.verified, ['bazaar:jn_pack_4:good']);
    // The rejected token stays in the store for a later retry, never consumed.
    expect(sdk.consumed, ['good']);
  });

  test(
    'a SKU the app no longer sells is left for support, not retried',
    () async {
      final api = _Api();
      final sdk = _Sdk(
        null,
        owned: const [StoreOwnedProduct(sku: 'jn_gone', token: 'old')],
      );
      final recovered = await recoverStorePurchases(
        api: api,
        sdk: sdk,
        store: 'bazaar',
        skus: {'jn_plus_month'},
      );
      expect(recovered, 0);
      expect(api.verified, isEmpty);
      expect(sdk.consumed, isEmpty);
    },
  );

  test('a store that cannot read its inventory changes nothing', () async {
    final sdk = _OfflineSdk();
    final recovered = await recoverStorePurchases(
      api: _Api(),
      sdk: sdk,
      store: 'myket',
      skus: {'jn_plus_month'},
    );
    expect(recovered, 0);
    expect(sdk.consumed, isEmpty);
  });
}

/// A store app that is not installed or has no account: reading its inventory throws.
class _OfflineSdk implements StoreBillingSdk {
  final consumed = <String>[];

  @override
  Future<String?> purchase(String sku, String developerPayload) async => null;

  @override
  Future<void> consume(String purchaseToken) async =>
      consumed.add(purchaseToken);

  @override
  Future<List<StoreOwnedProduct>> owned() async =>
      throw StateError('store not installed');

  @override
  Future<String?> priceFor(String sku) async => null;
}
