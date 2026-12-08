import 'dart:convert';

import 'package:dio/dio.dart';

import '../../features/help/data/help_models.dart';
import '../../features/meetings/data/attendee.dart';
import '../../features/meetings/data/meeting.dart';
import '../../features/plans/data/billing_models.dart';
import '../../features/people/data/speaker_payload.dart';
import 'distribution.dart';
import 'speaker_api.dart';

/// Typed API failure with a Persian message that names the next action.
class ApiException implements Exception {
  const ApiException({
    required this.message,
    this.code,
    this.statusCode,
    this.requiresReconnect = false,
    this.missingSeqs = const [],
    this.details = const {},
  });

  final String message;
  final String? code;
  final int? statusCode;

  /// The token is no longer valid; the user must pair the app again.
  final bool requiresReconnect;

  /// Chunk numbers the server is still missing (`meeting_incomplete_chunks`).
  final List<int> missingSeqs;

  /// Extra fields of the server's error body (e.g. `current` of a speaker
  /// profile conflict).
  final Map<String, Object?> details;

  /// Worth retrying later without any user action.
  bool get retryable =>
      !requiresReconnect &&
      (statusCode == null ||
          statusCode! >= 500 ||
          statusCode == 408 ||
          statusCode == 429);

  @override
  String toString() => message;
}

class PairResult {
  const PairResult({
    required this.token,
    required this.tokenPrefix,
    required this.userName,
    required this.tenantName,
  });

  final String token;
  final String tokenPrefix;
  final String userName;
  final String tenantName;
}

/// Result of the first sign-in step: where to enter the code and how long to wait.
class OtpRequestResult {
  const OtpRequestResult({required this.otpId, required this.resendAfter});

  final String otpId;
  final Duration resendAfter;
}

/// A signed-in stand-alone (personal) account.
class OrgLinkResult {
  const OrgLinkResult({
    required this.linkId,
    this.destination,
    required this.token,
    required this.organization,
    required this.userName,
  });

  final String linkId;
  final String? destination;
  final String token;
  final String organization;
  final String userName;
}

class PersonalLoginResult {
  const PersonalLoginResult({
    required this.token,
    required this.tokenPrefix,
    required this.userName,
    required this.created,
    this.accountId = '',
  });

  final String token;
  final String tokenPrefix;
  final String userName;
  final bool created;
  final String accountId;
}

/// Sign-in errors carry a Persian message that already names the next action;
/// show it as is. 401/403 here mean a wrong code or a closed sign-up, never a
/// revoked token, so they must not trigger the reconnect flow.
ApiException mapLoginError(DioException e) {
  final data = e.response?.data;
  final status = e.response?.statusCode;
  if (status != null && data is Map && data['error'] is Map) {
    final error = data['error'] as Map;
    final message = error['message']?.toString();
    if (message != null && message.trim().isNotEmpty) {
      return ApiException(
        message: message,
        code: error['code']?.toString(),
        statusCode: status,
      );
    }
  }
  return mapDioError(e);
}

/// The selected minutes of a meeting; `markdown` is null until they are ready.
///
/// `processing` and its two progress fields are what tell "still being made"
/// from "stopped": a meeting in `processing` has no markdown yet and will get
/// some, while a `failed_terminal` one will not, and the tab must not show the
/// same "check again later" for both.
class MinutesResult {
  const MinutesResult({
    required this.status,
    this.markdown,
    this.processing = false,
    this.progressPct = 0,
    this.progressDetail,
    this.errorCode,
  });

  factory MinutesResult.fromJson(Map<String, dynamic> json) => MinutesResult(
    status: (json['status'] ?? '') as String,
    markdown: json['markdown'] as String?,
    processing: json['processing'] == true,
    progressPct: (json['progress_pct'] as num?)?.toInt() ?? 0,
    progressDetail: json['progress_detail'] as String?,
    errorCode: json['error_code'] as String?,
  );

  final String status;
  final String? markdown;
  final bool processing;
  final int progressPct;
  final String? progressDetail;
  final String? errorCode;

  /// The server gave up on this meeting; nothing more will arrive by waiting.
  bool get stopped => status.startsWith('failed') || status == 'canceled';
}

/// Plan and remaining allowance of a personal account.
class PersonalProfile {
  const PersonalProfile({
    required this.remainingSeconds,
    this.planName,
    this.monthlyMinutes,
    this.usage,
    this.accountId = '',
    this.displayName,
    this.mobile,
  });

  final UsageInfo? usage;
  final int remainingSeconds;
  final String? planName;
  final int? monthlyMinutes;
  final String accountId;
  final String? displayName;

  /// Masked by the server (e.g. «۰۹۱۲***۴۵۶۷»).
  final String? mobile;
}

/// One input the admin asked for in a category (shown as a form field).
class OutputField {
  const OutputField({
    required this.key,
    required this.label,
    required this.type,
    required this.required,
    this.options = const [],
  });

  final String key;
  final String label;

  /// `text`, `select` or `number`.
  final String type;
  final bool required;
  final List<String> options;
}

/// A conversion category the admin published (counseling, lecture notes, ...).
class OutputTypeInfo {
  const OutputTypeInfo({
    required this.code,
    required this.title,
    required this.description,
    required this.automatic,
    required this.fields,
    this.thumbnailUrl,
  });

  final String code;
  final String title;
  final String description;

  /// The builtin "صورت جلسه عمومی" category; shown first in the pre-recording
  /// picker but left out of the after-the-fact "add another category" list.
  final bool automatic;
  final List<OutputField> fields;
  final String? thumbnailUrl;
}

class DocumentInfo {
  const DocumentInfo({
    required this.id,
    required this.outputType,
    required this.status,
    required this.progressPct,
    this.errorCode,
    this.selectedVersion,
  });

  final String id;
  final String outputType;

  /// `queued`, `running`, `done` or `failed`.
  final String status;
  final int progressPct;
  final String? errorCode;
  final int? selectedVersion;

  bool get inProgress => status == 'queued' || status == 'running';
}

class DocumentDetail {
  const DocumentDetail({required this.info, this.markdown});

  final DocumentInfo info;
  final String? markdown;
}

/// One row of the account-wide document library.
class LibraryDocument {
  const LibraryDocument({
    required this.id,
    required this.meetingId,
    required this.meetingTitle,
    required this.outputType,
    required this.status,
    required this.progressPct,
    this.errorCode,
    this.updatedAt,
  });

  factory LibraryDocument.fromJson(Map<String, dynamic> json) =>
      LibraryDocument(
        id: json['id'] as String,
        meetingId: json['meeting_id'] as String? ?? '',
        meetingTitle: (json['meeting_title'] as String?)?.trim() ?? '',
        outputType: json['output_type'] as String? ?? '',
        status: json['status'] as String? ?? '',
        progressPct: (json['progress_pct'] as num?)?.toInt() ?? 0,
        errorCode: json['error_code'] as String?,
        updatedAt: json['updated_at'] is String
            ? DateTime.tryParse(json['updated_at'] as String)
            : null,
      );

  final String id;
  final String meetingId;
  final String meetingTitle;
  final String outputType;
  final String status;
  final int progressPct;
  final String? errorCode;
  final DateTime? updatedAt;

  bool get inProgress => status == 'queued' || status == 'running';
}

class DocumentsLibraryPage {
  const DocumentsLibraryPage({required this.total, required this.items});

  final int total;
  final List<LibraryDocument> items;
}

/// Server messages of these calls already name the next action; keep them, except for a
/// revoked token (401), which must trigger the reconnect flow.
ApiException mapMessageError(DioException e) =>
    e.response?.statusCode == 401 ? mapDioError(e) : mapLoginError(e);

/// Errors of starting a meeting on the server. 401/403 still mean the device
/// must reconnect; the rest keep the server's own message (for example a
/// category that is no longer published), and an exhausted token budget gets a
/// message for personal accounts instead of the organization-credit one.
ApiException mapSessionError(DioException e) {
  final status = e.response?.statusCode;
  if (status == 401 || status == 403) return mapDioError(e);
  final mapped = mapLoginError(e);
  if (status == 402 && mapped.code == 'token_quota_exceeded') {
    return ApiException(
      message:
          'ساعت پلن شما تمام شده است؛ از «پلن و مصرف» پلن بگیرید یا ساعت شارژ کنید.',
      code: mapped.code,
      statusCode: status,
    );
  }
  return mapped;
}

/// A failed download has a byte body; decode the JSON error inside it when there is one.
ApiException _bytesError(DioException e) {
  final raw = e.response?.data;
  if (raw is List<int>) {
    try {
      final decoded = jsonDecode(utf8.decode(raw));
      return mapMessageError(
        DioException(
          requestOptions: e.requestOptions,
          response: Response(
            requestOptions: e.requestOptions,
            statusCode: e.response?.statusCode,
            data: decoded,
          ),
        ),
      );
    } on Object {
      // Not JSON: fall through to the generic mapping.
    }
  }
  return mapMessageError(e);
}

DocumentInfo parseDocumentInfo(Map<String, dynamic> body) => DocumentInfo(
  id: body['id'] as String,
  outputType: body['output_type'] as String,
  status: body['status'] as String,
  progressPct: (body['progress_pct'] as num?)?.toInt() ?? 0,
  errorCode: body['error_code'] as String?,
  selectedVersion: (body['selected_version'] as num?)?.toInt(),
);

class RemoteSession {
  const RemoteSession({
    required this.meetingId,
    required this.status,
    required this.receivedSeqs,
    this.inputKind = 'audio',
  });

  final String meetingId;
  final String status;
  final List<int> receivedSeqs;

  /// 'text' for sessions this app creates; 'audio' for sessions an older app
  /// version opened (they cannot take a transcript).
  final String inputKind;
}

class RemoteStatus {
  const RemoteStatus({
    required this.status,
    required this.receivedSeqs,
    required this.progressPct,
    this.progressDetail,
    this.errorCode,
    this.audioAvailable,
    this.audioExpected = false,
    this.audioErrorCode,
  });

  final String status;
  final List<int> receivedSeqs;
  final int progressPct;
  final String? progressDetail;
  final String? errorCode;

  final bool? audioAvailable;
  final bool audioExpected;
  final String? audioErrorCode;

  bool get isComplete => status == 'complete';
  bool get isFailed => status.startsWith('failed') || status == 'canceled';
}

/// Server calls the upload queue needs; faked in tests.
abstract class MeetingUploadApi {
  Future<RemoteSession> createSession({
    required String clientMeetingId,
    required String title,
    required DateTime startedAt,
    required String appVersion,
    List<Attendee> attendees = const [],
    String outputType = kBuiltinOutputType,
    Map<String, String> outputTypeInputValues = const {},
  });

  Future<void> putChunk({
    required String meetingId,
    required int seq,
    required String filePath,
    required int startMs,
    required int endMs,
    required String sha256,
    String? deviceText,
    bool repair = false,
  });

  /// Replaces the whole transcript of a text session (idempotent).
  Future<void> putTranscript({
    required String meetingId,
    required List<Segment> segments,
    String? asrIdentity,
  });

  Future<RemoteStatus> status(String meetingId);

  Future<RemoteSession> resumeUpload(String meetingId);

  Future<void> finish({
    required String meetingId,
    required DateTime endedAt,
    required int totalChunks,
    required int durationMs,
  });

  /// Ends a session that will never produce text, so the server stops holding
  /// credit for it.  Cancelling an already finished meeting is a no-op.
  Future<void> cancel(String meetingId);

  /// Removes the server copy of a meeting the user deleted on the phone.
  Future<void> deleteMeeting(String meetingId);
  Future<void> finishAudio(String meetingId, int totalChunks);
}

class ServerInfo {
  const ServerInfo({
    required this.userName,
    required this.tenantName,
    this.tenantId = '',
    this.userId = '',
  });

  final String userName;
  final String tenantName;
  final String tenantId;
  final String userId;
}

ApiException mapDioError(DioException e) {
  final status = e.response?.statusCode;
  String? code;
  var missing = const <int>[];
  var details = const <String, Object?>{};
  final data = e.response?.data;
  if (data is Map && data['error'] is Map) {
    final error = data['error'] as Map;
    code = error['code']?.toString();
    details = {for (final e in error.entries) e.key.toString(): e.value};
    final rawMissing = error['missing_seqs'];
    if (rawMissing is List) {
      missing = [
        for (final v in rawMissing)
          if (v is int) v,
      ];
    }
  }
  if (status == null) {
    return const ApiException(
      message: 'ارتباط با سرور برقرار نشد؛ اینترنت و آدرس سرور را بررسی کنید.',
    );
  }
  switch (status) {
    case 400:
      if (code == 'meeting_pairing_invalid') {
        return ApiException(
          message: 'کد جفت‌سازی نامعتبر یا منقضی است؛ در پنل کد جدید بسازید.',
          code: code,
          statusCode: status,
        );
      }
    case 401:
    case 403:
      return ApiException(
        message: 'توکن ابطال شده است؛ دوباره به صداسنج متصل شوید.',
        code: code,
        statusCode: status,
        requiresReconnect: true,
      );
    case 402:
      return ApiException(
        message: 'اعتبار سازمان تمام شده است؛ در پنل اعتبار را شارژ کنید.',
        code: code,
        statusCode: status,
      );
    case 409:
      if (code == 'meeting_incomplete_chunks') {
        return ApiException(
          message:
              'بعضی تکه‌ها هنوز به سرور نرسیده‌اند؛ ارسال خودکار تکرار می‌شود.',
          code: code,
          statusCode: status,
          missingSeqs: missing,
        );
      }
      if (code == 'meeting_chunk_conflict') {
        return ApiException(
          message: 'این تکه قبلاً با محتوای دیگری ثبت شده است.',
          code: code,
          statusCode: status,
        );
      }
      if (code == 'meeting_transcript_missing') {
        return ApiException(
          message:
              'متنی برای این جلسه به سرور نرسیده است؛ ارسال دوباره انجام می‌شود.',
          code: code,
          statusCode: status,
        );
      }
      if (code == 'meeting_token_limit') {
        return ApiException(
          message:
              'سقف دستگاه‌های متصل پر است؛ در پنل یکی از دستگاه‌ها را ابطال کنید.',
          code: code,
          statusCode: status,
        );
      }
    case 422:
      if (code == 'meeting_transcript_invalid') {
        return ApiException(
          message:
              'متن جلسه برای سرور معتبر نیست (زمان‌ها یا اندازه)؛ اپ را به‌روز کنید یا جلسه را دوباره ضبط کنید.',
          code: code,
          statusCode: status,
        );
      }
    case 429:
      return ApiException(
        message: 'تعداد درخواست‌ها زیاد است؛ چند دقیقه بعد دوباره تلاش کنید.',
        code: code,
        statusCode: status,
      );
  }
  final speaker = _speakerError(status, code, details);
  if (speaker != null) return speaker;
  return ApiException(
    message: 'خطای سرور (${status.toString()})؛ کمی بعد دوباره تلاش کنید.',
    code: code,
    statusCode: status,
    details: details,
  );
}

/// Persian explanations of the speaker-profile errors, each naming the next
/// action (see the `speaker_*` help articles).
ApiException? _speakerError(
  int status,
  String? code,
  Map<String, Object?> details,
) {
  final message = switch (code) {
    'speaker_profile_conflict' =>
      'این فرد روی دستگاه دیگری تغییر کرده است؛ اپ تغییرات را ادغام می‌کند و دوباره می‌فرستد.',
    'speaker_profile_not_found' =>
      'این فرد روی سرور پیدا نشد؛ فهرست افراد را تازه کنید.',
    'speaker_profile_limit' =>
      'تعداد افراد یا نمونه‌های صدا به سقف رسیده است؛ مواردِ بی‌استفاده را حذف کنید.',
    'speaker_consent_required' =>
      'برای ذخیره‌ی ردصدا باید رضایت همان فرد ثبت شود؛ مرحله‌ی رضایت‌نامه را کامل کنید و تاریخ و ساعت گوشی را بررسی کنید.',
    'speaker_voiceprint_invalid' =>
      'ردصدای ارسالی معتبر نیست؛ نمونه‌ی صدا را دوباره ضبط کنید.',
    'speaker_storage_unavailable' =>
      'ذخیره‌ی امن ردصدا روی سرور آماده نیست؛ چند دقیقه بعد دوباره تلاش می‌شود، و اگر ادامه داشت به مدیر صداسنج اطلاع دهید.',
    _ => null,
  };
  if (message == null) return null;
  return ApiException(
    message: message,
    code: code,
    statusCode: status,
    details: details,
  );
}

/// Thin SedaSanj API client. It never logs headers or bodies.
/// Categories of the public catalogue. One malformed category is skipped on its own so it
/// cannot hide the others.
List<OutputTypeInfo> parseOutputTypes(
  Map<String, dynamic> body,
  String baseUrl,
) {
  final base = baseUrl.replaceAll(RegExp(r'/+$'), '');
  final types = <OutputTypeInfo>[];
  final items = body['items'];
  if (items is! List) {
    throw const FormatException('output types response has no items list');
  }
  for (final raw in items) {
    try {
      final item = raw as Map<String, dynamic>;
      final code = (item['code'] as String).trim();
      final title = (item['title'] as String).trim();
      if (code.isEmpty || title.isEmpty) continue;
      final thumb = item['thumbnail_url'] as String?;
      types.add(
        OutputTypeInfo(
          code: code,
          title: title,
          description: (item['description'] ?? '') as String,
          automatic: item['automatic'] == true,
          thumbnailUrl: thumb == null ? null : '$base$thumb',
          fields: [
            for (final f in (item['input_fields'] as List? ?? const []))
              OutputField(
                key: (f as Map)['key'] as String,
                label: f['label_fa'] as String,
                type: (f['type'] ?? 'text') as String,
                required: f['required'] == true,
                options: [
                  for (final o in (f['options'] as List? ?? const []))
                    o as String,
                ],
              ),
          ],
        ),
      );
    } on Object {
      continue;
    }
  }
  if (items.isNotEmpty && types.isEmpty) {
    throw const FormatException(
      'output types response has no valid categories',
    );
  }
  return types;
}

class CloudMeeting {
  CloudMeeting.fromJson(Map<String, dynamic> json)
    : id = json['id'] as String,
      clientId = json['client_meeting_id'] as String,
      title = json['title'] as String?,
      startedAt = DateTime.parse(json['started_at'] as String).toLocal(),
      duration = Duration(milliseconds: json['duration_ms'] as int? ?? 0),
      status = json['status'] as String,
      outputTypeCode = json['output_type_code'] as String?;

  final String id;
  final String clientId;
  final String? title;
  final DateTime startedAt;
  final Duration duration;
  final String status;
  final String? outputTypeCode;
}

class ApiClient implements MeetingUploadApi, SpeakerSyncApi {
  ApiClient({required String serverUrl, String? token, Dio? dio})
    : _dio =
          dio ??
          Dio(
            BaseOptions(
              baseUrl: serverUrl,
              connectTimeout: const Duration(seconds: 15),
              receiveTimeout: const Duration(seconds: 30),
              sendTimeout: const Duration(seconds: 60),
              headers: {
                // Tells the server which build this is. Bazaar and Myket forbid another payment
                // channel inside their builds, so the server refuses its bank pay route for a
                // store build (`payment_store_only`). It is a path guard, not authentication.
                'X-Client-Channel': kStoreChannel,
                if (token != null) 'Authorization': 'Bearer $token',
              },
            ),
          );

  final Dio _dio;

  Future<PairResult> pair({
    required String pairingCode,
    required String deviceLabel,
    required String appVersion,
    required String platform,
  }) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/meetings/devices/pair',
        data: {
          'pairing_code': pairingCode,
          'device_label': deviceLabel,
          'app_version': appVersion,
          'platform': platform,
        },
      );
      final body = res.data!;
      return PairResult(
        token: body['token'] as String,
        tokenPrefix: (body['token_prefix'] ?? '') as String,
        userName: ((body['user'] as Map?)?['display_name'] ?? '') as String,
        tenantName: ((body['tenant'] as Map?)?['name'] ?? '') as String,
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  /// Step 1 of phone sign-in: sends the SMS code.
  Future<OtpRequestResult> requestOtp(String mobile) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/auth/request',
        data: {'mobile': mobile},
      );
      final body = res.data!;
      return OtpRequestResult(
        otpId: body['otp_id'] as String,
        resendAfter: Duration(
          seconds: (body['resend_after'] as num?)?.toInt() ?? 60,
        ),
      );
    } on DioException catch (e) {
      throw mapLoginError(e);
    }
  }

  /// Step 2: checks the code; returns the short-lived token for step 3.
  Future<({String token, bool hasAccount})> verifyOtp({
    required String otpId,
    required String code,
  }) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/auth/verify',
        data: {'otp_id': otpId, 'code': code},
      );
      final body = res.data!;
      return (
        token: body['verified_token'] as String,
        hasAccount: body['has_account'] == true,
      );
    } on DioException catch (e) {
      throw mapLoginError(e);
    }
  }

  /// Step 3: signs in (or signs up) and returns the device token.
  Future<PersonalLoginResult> completeLogin({
    required String verifiedToken,
    required String deviceName,
    required String platform,
    required String appVersion,
    String? displayName,
  }) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/auth/complete',
        data: {
          'verified_token': verifiedToken,
          if (displayName != null && displayName.trim().isNotEmpty)
            'display_name': displayName.trim(),
          'device_name': deviceName,
          'platform': platform,
          'app_version': appVersion,
        },
      );
      final body = res.data!;
      return _personalLogin(body);
    } on DioException catch (e) {
      throw mapLoginError(e);
    }
  }

  PersonalLoginResult _personalLogin(Map<String, dynamic> body) {
    return PersonalLoginResult(
      token: body['token'] as String,
      tokenPrefix: (body['token_prefix'] ?? '') as String,
      userName: ((body['user'] as Map?)?['display_name'] ?? '') as String,
      created: body['created'] == true,
      accountId: (body['tenant_id'] ?? '') as String,
    );
  }

  Future<Map<String, dynamic>> social(
    String action, [
    Map<String, dynamic>? data,
  ]) async {
    return _socialRequest('/v1/social-auth/$action', data);
  }

  Future<Map<String, dynamic>> socialLinks([
    String suffix = '',
    Map<String, dynamic>? data,
  ]) async {
    return _socialRequest('/v1/jalase-negar/auth/social-links$suffix', data);
  }

  Future<Map<String, dynamic>> _socialRequest(
    String path,
    Map<String, dynamic>? data,
  ) async {
    try {
      final result = data == null
          ? await _dio.get<Map<String, dynamic>>(path)
          : await _dio.post<Map<String, dynamic>>(path, data: data);
      return result.data ?? {};
    } on DioException catch (error) {
      throw mapLoginError(error);
    }
  }

  Future<PersonalLoginResult> completeSocialLogin(
    Map<String, dynamic> confirmation, {
    required String deviceName,
    required String platform,
    required String appVersion,
  }) async {
    final result = await social('complete', {
      ...confirmation,
      'device_name': deviceName,
      'device_platform': platform,
      'app_version': appVersion,
    });
    return _personalLogin(result);
  }

  /// Minutes of one of the signed-in user's meetings (personal accounts only).
  Future<MinutesResult> minutes(String remoteMeetingId) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/meetings/$remoteMeetingId/minutes',
      );
      return MinutesResult.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  Future<PersonalProfile> personalProfile() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>('/v1/jalase-negar/me');
      final body = res.data!;
      final plan = body['plan'] as Map?;
      final usage = body['usage'];
      final user = body['user'] as Map?;
      return PersonalProfile(
        remainingSeconds: (body['remaining_seconds'] as num?)?.toInt() ?? 0,
        planName: plan?['name'] as String?,
        monthlyMinutes: (plan?['monthly_minutes'] as num?)?.toInt(),
        usage: usage is Map<String, dynamic> ? UsageInfo.fromJson(usage) : null,
        accountId: (body['tenant_id'] ?? '') as String,
        displayName: user?['display_name'] as String?,
        mobile: user?['mobile'] as String?,
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  /// Changes the name shown on the account and invoices.
  Future<String> updateDisplayName(String displayName) async {
    try {
      final res = await _dio.patch<Map<String, dynamic>>(
        '/v1/jalase-negar/me',
        data: {'display_name': displayName},
      );
      return res.data!['display_name'] as String;
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Hours left this month and bought or gift hours (personal accounts).
  Future<UsageInfo> usage() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/usage',
      );
      return UsageInfo.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    } on Object {
      // Null or malformed body (TypeError/FormatException): report it as a
      // server problem rather than letting a raw error reach the UI.
      throw const ApiException(
        message: 'پاسخ سرور برای پلن معتبر نبود.',
        code: 'usage_parse_failed',
      );
    }
  }

  /// Provider-reported tokens per Tehran day, for «تاریخچهٔ مصرف».
  Future<UsageHistory> usageHistory({int days = 30}) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/usage/history',
        queryParameters: {'days': days},
      );
      return UsageHistory.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Open token grants (purchases, badges, invites, staff gifts).
  Future<CreditGrants> creditGrants() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/credit/grants',
      );
      return CreditGrants.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Every movement of bought or gift hours, newest first.
  Future<CreditLedgerPage> creditLedger({
    int offset = 0,
    int limit = 50,
  }) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/credit/ledger',
        queryParameters: {'offset': offset, 'limit': limit},
      );
      return CreditLedgerPage.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Phones signed in to this account; revoking the current one signs it out.
  Future<List<DeviceSession>> sessions() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/me/sessions',
      );
      return [
        for (final raw in (res.data!['items'] as List? ?? const []))
          DeviceSession.fromJson(raw as Map<String, dynamic>),
      ];
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<void> revokeSession(String sessionId) async {
    try {
      await _dio.delete<void>('/v1/jalase-negar/me/sessions/$sessionId');
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Public plans from the catalogue (no sign-in needed).
  Future<PlansResult> plans() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/catalog/plans',
      );
      return PlansResult.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<List<PackInfo>> tokenPackages() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/catalog/token-packages',
      );
      return [
        for (final raw in (res.data!['items'] as List? ?? const []))
          PackInfo.fromJson(raw as Map<String, dynamic>),
      ];
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Public help articles; works without signing in.
  Future<HelpArticlesPage> helpArticles({
    String? query,
    String? kind,
    int offset = 0,
    int limit = 20,
  }) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/help/articles',
        queryParameters: {
          if (query != null && query.trim().isNotEmpty) 'q': query.trim(),
          if (kind != null && kind.isNotEmpty) 'kind': kind,
          'offset': offset,
          'limit': limit,
        },
      );
      return HelpArticlesPage.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<HelpArticle> helpArticle(String slug) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/help/articles/$slug',
      );
      return HelpArticle.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Looks up an error code such as `JN-AUTH-0001` and its article.
  Future<HelpErrorInfo> helpError(String code) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/help/errors/${Uri.encodeComponent(code.trim())}',
      );
      return HelpErrorInfo.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Creates the order for a plan (`planCode`) or a token pack (`packageId`), then returns the
  /// payment page address and the order id. `idempotencyKey` makes a retry reuse the order.
  /// Creates the order and returns its server-computed total (toman, tax
  /// included). Paying is a separate step so the person can see the exact
  /// amount before the bank page opens.
  Future<({String orderId, int amountToman})> createPurchaseOrder({
    String? planCode,
    String? packageId,
    required String idempotencyKey,
  }) async {
    assert((planCode == null) != (packageId == null));
    try {
      final created = await _dio.post<Map<String, dynamic>>(
        planCode != null
            ? '/v1/jalase-negar/orders'
            : '/v1/jalase-negar/token-orders',
        data: planCode != null
            ? {'plan_code': planCode}
            : {'package_id': packageId},
        options: Options(headers: {'Idempotency-Key': idempotencyKey}),
      );
      return (
        orderId: created.data!['id'] as String,
        amountToman: (created.data!['amount_toman'] as num).toInt(),
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<({String orderId, int amountToman})> createStorageOrder({
    required String versionId,
    required String idempotencyKey,
  }) async {
    try {
      final result = await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/storage/orders',
        data: {'version_id': versionId},
        options: Options(headers: {'Idempotency-Key': idempotencyKey}),
      );
      return (
        orderId: result.data!['id'] as String,
        amountToman: (result.data!['amount_toman'] as num).toInt(),
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<List<StorageOffer>> storageOffers() async {
    try {
      final result = await _dio.get<List<dynamic>>(
        '/v1/jalase-negar/storage/plans',
      );
      return result.data!
          .map((row) => StorageOffer.fromJson(row as Map<String, dynamic>))
          .toList();
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<StorageUsageInfo> storageUsage() async {
    try {
      final result = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/storage',
      );
      return StorageUsageInfo.fromJson(result.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Starts a payment for an order created by [createPurchaseOrder] and
  /// returns the bank page to open.
  Future<String> payPurchaseOrder(String orderId, {String? gateway}) async {
    try {
      final paid = await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/orders/$orderId/pay',
        data: {if (gateway != null) 'gateway': gateway},
      );
      return paid.data!['redirect_url'] as String;
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Picks the first enabled gateway that accepts this amount, then starts the
  /// payment. The plans sheet lets the person choose; the list and receipt
  /// pages only need "pay this pending order now".
  Future<String> payOrderWithAvailableGateway(
    String orderId,
    int amountToman,
  ) async {
    final methods = (await paymentMethods(
      amountToman: amountToman,
    )).where((method) => method.available).toList();
    if (methods.isEmpty) {
      throw const ApiException(
        message:
            'در حال حاضر هیچ درگاه پرداختی برای این مبلغ فعال نیست؛ بعداً دوباره تلاش کنید یا با پشتیبانی تماس بگیرید.',
        code: 'payment_gateway_unavailable',
      );
    }
    return payPurchaseOrder(orderId, gateway: methods.first.code);
  }

  /// (the account id; the stores echo it so the server can match the purchase to the account).
  Future<StoreCatalogue> storeSkus(String store) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/store/skus',
        queryParameters: {'store': store},
      );
      final plans = <String, String>{};
      final packs = <String, String>{};
      for (final raw in (res.data!['skus'] as List<dynamic>)) {
        final row = raw as Map<String, dynamic>;
        if (row['kind'] == 'plan') {
          plans[row['sku'] as String] = row['plan_code'] as String;
        } else {
          packs[row['sku'] as String] = row['package_id'] as String;
        }
      }
      return (
        skuToPlan: plans,
        skuToPack: packs,
        storage: [
          for (final row
              in res.data!['storage_skus'] as List<dynamic>? ?? const [])
            StorageOffer.fromJson(
              row['plan'] as Map<String, dynamic>,
              sku: row['sku'] as String,
            ),
        ],
        recoverableStorageSkus: Set<String>.from(
          res.data!['recoverable_storage_skus'] as List<dynamic>? ?? const [],
        ),
        payload: res.data!['developer_payload'] as String,
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Hands a store purchase token to the server, which checks it with the store and activates
  /// the plan or token pack. Safe to repeat for the same token.
  Future<void> verifyStorePurchase({
    required String store,
    required String sku,
    required String purchaseToken,
  }) async {
    try {
      await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/store/verify',
        data: {'store': store, 'sku': sku, 'purchase_token': purchaseToken},
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<OrderStatus> orderStatus(String orderId) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/orders/$orderId',
      );
      return OrderStatus(status: (res.data!['status'] ?? '') as String);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// The current monthly term, its end date and the price of a manual renewal.
  Future<SubscriptionInfo> subscription() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/subscription',
      );
      return SubscriptionInfo.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Stops the next manual renewal; the paid term stays usable until its end.
  Future<void> cancelSubscription() async {
    try {
      await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/subscription/cancel',
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<void> resumeSubscription() async {
    try {
      await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/subscription/resume',
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Chooses the plan for the next term; the paid term is not cut short.
  Future<void> changePlan(String planCode) async {
    try {
      await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/subscription/change',
        data: {'plan_code': planCode},
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<void> cancelPlanChange() async {
    try {
      await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/subscription/change/cancel',
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// The person's own purchases, newest first.
  Future<OrdersPage> orders({int offset = 0, int limit = 20}) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/orders',
        queryParameters: {'offset': offset, 'limit': limit},
      );
      return OrdersPage.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// One order with its lines, invoice and the payment that settled it.
  Future<OrderReceipt> orderReceipt(String orderId) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/orders/$orderId',
      );
      return OrderReceipt.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// The invoice PDF bytes; the server marks them private and never cached.
  Future<List<int>> invoicePdf(String invoiceId) async {
    try {
      final res = await _dio.get<List<int>>(
        '/v1/jalase-negar/invoices/$invoiceId/pdf',
        options: Options(
          responseType: ResponseType.bytes,
          receiveTimeout: const Duration(minutes: 2),
        ),
      );
      return res.data!;
    } on DioException catch (e) {
      throw _bytesError(e);
    }
  }

  /// Gateways that can take this amount right now, so checkout can offer a
  /// real choice instead of relying on the server's default.
  Future<List<PaymentMethodInfo>> paymentMethods({int? amountToman}) async {
    try {
      final res = await _dio.get<List<dynamic>>(
        '/v1/jalase-negar/payment-methods',
        queryParameters: {if (amountToman != null) 'amount_toman': amountToman},
      );
      return [
        for (final raw in res.data ?? const [])
          PaymentMethodInfo.fromJson(raw as Map<String, dynamic>),
      ];
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Level, badges and gift allowance; the server also awards any badge just reached.
  Future<ProgressInfo> progress() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/progress',
      );
      return ProgressInfo.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<InviteInfo> invite() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/invite',
      );
      return InviteInfo.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<void> redeemInvite(String code) async {
    try {
      await _dio.post<Object?>(
        '/v1/jalase-negar/invite/redeem',
        data: {'code': code.trim()},
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Revokes the device token on the server.
  /// Swaps an organization's pairing code for an organization device key.
  Future<OrgLinkResult> linkOrganization({
    required String pairingCode,
    required String deviceLabel,
    required String appVersion,
    required String platform,
  }) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/link',
        data: {
          'pairing_code': pairingCode,
          'device_label': deviceLabel,
          'app_version': appVersion,
          'platform': platform,
        },
      );
      final body = res.data!;
      return OrgLinkResult(
        linkId: body['link_id'] as String,
        destination: body['organization_owner'] as String?,
        token: body['token'] as String,
        organization: (body['organization'] ?? '') as String,
        userName: (body['user'] ?? '') as String,
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  /// Copies finished personal meetings (by their server ids) into the
  /// organization; returns how many were copied now and how many were there.
  Future<({int imported, int existing})> importToOrganization(
    String linkId,
    List<String> remoteMeetingIds,
  ) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/link/$linkId/import',
        data: {'meeting_ids': remoteMeetingIds},
      );
      final body = res.data!;
      return (
        imported: (body['imported'] as List).length,
        existing: (body['already_imported'] as List).length,
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  Future<void> unlinkOrganization(String linkId) async {
    try {
      await _dio.delete<Object?>('/v1/jalase-negar/link/$linkId');
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  /// Deletes the account for good; [verifiedToken] comes from a fresh SMS check
  /// of the account's own number.
  Future<void> deleteAccount(String verifiedToken) async {
    try {
      await _dio.delete<Object?>(
        '/v1/jalase-negar/me',
        data: {'verified_token': verifiedToken},
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  Future<void> logout() async {
    try {
      await _dio.post<Object?>('/v1/jalase-negar/auth/logout');
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  /// Published categories from the public catalogue (no sign-in needed).
  Future<List<OutputTypeInfo>> outputTypes() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/catalog/output-types',
      );
      return parseOutputTypes(res.data!, _dio.options.baseUrl);
    } on DioException catch (e) {
      throw mapMessageError(e);
    } on Object {
      throw const ApiException(
        message: 'پاسخ سرور برای فهرست دسته‌ها معتبر نبود؛ دوباره تلاش کنید.',
        code: 'output_types_parse_failed',
      );
    }
  }

  Future<List<DocumentInfo>> createDocuments(
    String remoteMeetingId,
    List<({String code, Map<String, String> values})> items,
  ) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/jalase-negar/meetings/$remoteMeetingId/documents',
        data: {
          'items': [
            for (final i in items)
              {'output_type': i.code, 'input_values': i.values},
          ],
        },
      );
      return [
        for (final d in (res.data!['items'] as List))
          parseDocumentInfo(d as Map<String, dynamic>),
      ];
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<({int total, List<CloudMeeting> items})> meetingsPage(
    int page, {
    CancelToken? cancelToken,
  }) async {
    try {
      final result = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/meetings',
        queryParameters: {'page': page, 'page_size': 100},
        cancelToken: cancelToken,
      );
      return (
        total: result.data!['total'] as int,
        items: [
          for (final item in result.data!['items'] as List)
            CloudMeeting.fromJson(item as Map<String, dynamic>),
        ],
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<String> meetingTranscript(
    String meetingId, {
    CancelToken? cancelToken,
  }) async {
    try {
      final result = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/meetings/$meetingId/transcript',
        cancelToken: cancelToken,
      );
      return result.data!['text'] as String;
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// Every document of the account, newest first, for the library screen.
  Future<DocumentsLibraryPage> documentsLibrary({
    String? query,
    int offset = 0,
    int limit = 30,
  }) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/documents',
        queryParameters: {
          if ((query ?? '').trim().isNotEmpty) 'q': query!.trim(),
          'offset': offset,
          'limit': limit,
        },
      );
      return DocumentsLibraryPage(
        total: (res.data!['total'] as num?)?.toInt() ?? 0,
        items: [
          for (final raw in (res.data!['items'] as List? ?? const []))
            LibraryDocument.fromJson(raw as Map<String, dynamic>),
        ],
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<List<DocumentInfo>> listDocuments(String remoteMeetingId) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/meetings/$remoteMeetingId/documents',
      );
      return [
        for (final d in (res.data!['items'] as List))
          parseDocumentInfo(d as Map<String, dynamic>),
      ];
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<DocumentDetail> getDocument(String documentId) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/jalase-negar/documents/$documentId',
      );
      final body = res.data!;
      return DocumentDetail(
        info: parseDocumentInfo(body),
        markdown: body['markdown'] as String?,
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<void> editDocument(String documentId, String markdown) async {
    try {
      await _dio.patch<Object?>(
        '/v1/jalase-negar/documents/$documentId',
        data: {'markdown': markdown},
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  /// The selected version as a `pdf` or `docx` file's bytes.
  Future<List<int>> exportDocument(String documentId, String format) async {
    try {
      final res = await _dio.get<List<int>>(
        '/v1/jalase-negar/documents/$documentId/export',
        queryParameters: {'format': format},
        options: Options(
          responseType: ResponseType.bytes,
          receiveTimeout: const Duration(minutes: 2),
        ),
      );
      return res.data!;
    } on DioException catch (e) {
      throw _bytesError(e);
    }
  }

  Future<void> regenerateDocument(String documentId) async {
    try {
      await _dio.post<Object?>(
        '/v1/jalase-negar/documents/$documentId/regenerate',
        data: <String, Object?>{},
      );
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }

  Future<ServerInfo> validate() async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/meetings/config/validate',
      );
      final body = res.data!;
      return ServerInfo(
        userName: ((body['user'] as Map?)?['display_name'] ?? '') as String,
        tenantName: ((body['tenant'] as Map?)?['name'] ?? '') as String,
        tenantId: ((body['tenant'] as Map?)?['id'] ?? '') as String,
        userId: body['user_id'] as String? ?? '',
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  List<int> _ints(Object? raw) => [
    for (final v in (raw as List? ?? const [])) (v as num).toInt(),
  ];

  RemoteSession _remoteSession(Map<String, dynamic> body) => RemoteSession(
    meetingId: body['meeting_id'] as String,
    status: body['status'] as String,
    receivedSeqs: _ints(body['received_seqs']),
    inputKind: (body['input_kind'] as String?) ?? 'audio',
  );

  @override
  Future<RemoteSession> resumeUpload(String meetingId) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/meetings/$meetingId/resume-upload',
      );
      return _remoteSession(res.data!);
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  @override
  Future<RemoteSession> createSession({
    required String clientMeetingId,
    required String title,
    required DateTime startedAt,
    required String appVersion,
    List<Attendee> attendees = const [],
    String outputType = kBuiltinOutputType,
    Map<String, String> outputTypeInputValues = const {},
  }) async {
    try {
      final res = await _dio.post<Map<String, dynamic>>(
        '/v1/meetings/sessions',
        data: {
          'client_meeting_id': clientMeetingId,
          'title': title,
          'started_at': startedAt.toUtc().toIso8601String(),
          'sample_rate': 16000,
          'channels': 1,
          'app_version': appVersion,
          'input_kind': 'text',
          'output_type': outputType,
          'output_type_input_values': outputTypeInputValues,
          if (attendees.isNotEmpty)
            'attendees': [
              for (final a in attendees)
                {'profile_client_id': a.personId, 'name': a.name},
            ],
        },
      );
      return _remoteSession(res.data!);
    } on DioException catch (e) {
      throw mapSessionError(e);
    }
  }

  @override
  Future<void> putChunk({
    required String meetingId,
    required int seq,
    required String filePath,
    required int startMs,
    required int endMs,
    required String sha256,
    String? deviceText,
    bool repair = false,
  }) async {
    try {
      await _dio.put<Object?>(
        '/v1/meetings/$meetingId/chunks/$seq',
        queryParameters: repair ? {'repair': true} : null,
        data: FormData.fromMap({
          'audio': await MultipartFile.fromFile(filePath, filename: '$seq.wav'),
          't_start_ms': startMs,
          't_end_ms': endMs,
          'sha256': sha256,
          if (deviceText != null) 'device_text': deviceText,
        }),
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  @override
  Future<void> putTranscript({
    required String meetingId,
    required List<Segment> segments,
    String? asrIdentity,
  }) async {
    try {
      final payload = buildTranscriptPayload(segments);
      await _dio.put<Object?>(
        '/v1/meetings/$meetingId/transcript',
        data: {
          'segments': payload.segments,
          'asr_identity': ?asrIdentity,
          if (payload.speakers.isNotEmpty) 'speakers': payload.speakers,
        },
        options: Options(sendTimeout: const Duration(minutes: 2)),
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  @override
  Future<RemoteChanges> changes({required int cursor, int? limit}) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/meetings/speaker-profiles/changes',
        queryParameters: {'cursor': cursor, 'limit': ?limit},
      );
      final body = res.data!;
      return RemoteChanges(
        items: [
          for (final item in (body['items'] as List? ?? const []))
            RemoteProfile.fromJson(item as Map<String, dynamic>),
        ],
        nextCursor: (body['next_cursor'] as num).toInt(),
        hasMore: body['has_more'] == true,
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  @override
  Future<RemoteProfile> putProfile(
    String clientId,
    ProfilePutRequest request,
  ) async {
    try {
      final res = await _dio.put<Map<String, dynamic>>(
        '/v1/meetings/speaker-profiles/$clientId',
        data: request.toJson(),
        options: Options(sendTimeout: const Duration(minutes: 2)),
      );
      return RemoteProfile.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  @override
  Future<RemoteProfile> deleteProfile(String clientId) async {
    try {
      final res = await _dio.delete<Map<String, dynamic>>(
        '/v1/meetings/speaker-profiles/$clientId',
      );
      return RemoteProfile.fromJson(res.data!);
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  @override
  Future<RemoteStatus> status(String meetingId) async {
    try {
      final res = await _dio.get<Map<String, dynamic>>(
        '/v1/meetings/$meetingId/status',
      );
      final body = res.data!;
      return RemoteStatus(
        status: body['status'] as String,
        receivedSeqs: _ints(body['received_seqs']),
        progressPct: (body['progress_pct'] as num?)?.toInt() ?? 0,
        progressDetail: body['progress_detail'] as String?,
        errorCode: body['error_code'] as String?,
        audioAvailable: body['audio_available'] as bool?,
        audioExpected: body['audio_expected'] == true,
        audioErrorCode: body['audio_error_code'] as String?,
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  @override
  Future<void> finish({
    required String meetingId,
    required DateTime endedAt,
    required int totalChunks,
    required int durationMs,
  }) async {
    try {
      await _dio.post<Object?>(
        '/v1/meetings/$meetingId/finish',
        data: {
          'ended_at': endedAt.toUtc().toIso8601String(),
          'total_chunks': totalChunks,
          'duration_ms': durationMs,
        },
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  @override
  Future<void> cancel(String meetingId) async {
    try {
      await _dio.post<Object?>('/v1/meetings/$meetingId/cancel');
    } on DioException catch (e) {
      // A meeting the server already closed needs no second cancel.
      if (e.response?.statusCode == 409) return;
      throw mapDioError(e);
    }
  }

  @override
  Future<void> finishAudio(String meetingId, int totalChunks) async {
    try {
      await _dio.post<Object?>(
        '/v1/meetings/$meetingId/audio/finish',
        data: {
          'total_chunks': totalChunks,
          'duration_ms': 0,
          'ended_at': DateTime.now().toUtc().toIso8601String(),
        },
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  Future<void> deleteMeetingByClientId(String clientId) async {
    try {
      await _dio.delete<Object?>(
        '/v1/jalase-negar/meetings/by-client/$clientId',
      );
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  Future<void> retryPersonalMeeting(String meetingId) async {
    try {
      await _dio.post<Object?>('/v1/jalase-negar/meetings/$meetingId/retry');
    } on DioException catch (e) {
      throw mapDioError(e);
    }
  }

  /// Deletes a personal meeting on the server, including its audio and documents.
  @override
  Future<void> deleteMeeting(String meetingId) async {
    try {
      await _dio.delete<Object?>('/v1/jalase-negar/meetings/$meetingId');
    } on DioException catch (e) {
      // Already gone is the outcome the caller wanted.
      if (e.response?.statusCode == 404) return;
      throw mapDioError(e);
    }
  }

  /// The app has shown the new-badge notice; the server stops repeating it.
  Future<void> markProgressSeen() async {
    try {
      await _dio.post<Object?>('/v1/jalase-negar/progress/seen');
    } on DioException catch (e) {
      throw mapMessageError(e);
    }
  }
}
