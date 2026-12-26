import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/platform/api_client.dart';
import 'social_launch_io.dart'
    if (dart.library.js_interop) 'social_launch_web.dart';

const _labels = {
  'google': 'گوگل',
  'github': 'گیت‌هاب',
  'telegram': 'تلگرام',
  'bale': 'بله',
  'bazaar': 'بازار',
};

typedef SocialLauncher = Future<bool> Function(Uri target, String token);

typedef SocialConfirmation = Future<bool> Function(Map<String, dynamic> proof);

class SocialSignIn extends StatefulWidget {
  const SocialSignIn({
    super.key,
    required this.client,
    this.onConfirm,
    this.onSignedIn,
    this.manage = false,
    this.launcher = launchSocial,
  });

  final SocialLauncher launcher;
  final ApiClient client;
  final SocialConfirmation? onConfirm;
  final VoidCallback? onSignedIn;
  final bool manage;

  @override
  State<SocialSignIn> createState() => _SocialSignInState();
}

class _SocialSignInState extends State<SocialSignIn> {
  List<String> _available = [];
  List<String> _linked = [];
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final options = await widget.client.social('providers/jalase');
      final links = widget.manage ? await widget.client.socialLinks() : null;
      if (!mounted) return;
      setState(() {
        _available = (options['providers'] as List)
            .whereType<String>()
            .toList();
        _linked = (links?['providers'] as List? ?? [])
            .whereType<String>()
            .toList();
        _error = null;
      });
    } on ApiException catch (error) {
      if (mounted && widget.manage) setState(() => _error = error.message);
    }
  }

  Future<void> _open(String provider) async {
    final signedIn = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (context) => _SocialDialog(
        api: widget.client,
        launcher: widget.launcher,
        provider: provider,
        manage: widget.manage,
        disconnect: _linked.contains(provider),
        confirm: widget.onConfirm,
      ),
    );
    if (!mounted) return;
    if (signedIn == true) widget.onSignedIn?.call();
    if (widget.manage) await _load();
  }

  @override
  Widget build(BuildContext context) {
    final providers = _labels.keys
        .where((key) => _available.contains(key) || _linked.contains(key))
        .toList();
    if (_error != null) {
      return TextButton(onPressed: _load, child: Text(_error!));
    }
    if (providers.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (widget.manage) ...[
            Text(
              'حساب‌های اجتماعی',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
          ] else
            const Divider(),
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth < 300
                  ? constraints.maxWidth
                  : (constraints.maxWidth - 8) / 2;
              return Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final provider in providers)
                    SizedBox(
                      width: width,
                      child: OutlinedButton(
                        style: OutlinedButton.styleFrom(
                          minimumSize: const Size.fromHeight(48),
                          shape: const RoundedRectangleBorder(
                            borderRadius: BorderRadius.all(Radius.circular(4)),
                          ),
                          padding: const EdgeInsets.symmetric(horizontal: 6),
                        ),
                        onPressed: () => _open(provider),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            _Brand(provider),
                            const SizedBox(width: 8),
                            Flexible(
                              child: Text(
                                '${_linked.contains(provider)
                                    ? 'قطع اتصال'
                                    : widget.manage
                                    ? 'اتصال به'
                                    : 'ادامه با'} ${_labels[provider]}',
                                textAlign: TextAlign.center,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

class _Brand extends StatelessWidget {
  const _Brand(this.provider);

  final String provider;

  @override
  Widget build(BuildContext context) {
    final base = 'assets/images/brand/social-$provider';
    if (provider == 'telegram' || provider == 'bale' || provider == 'bazaar') {
      return Image.asset(
        '$base.webp',
        width: 20,
        height: 20,
        excludeFromSemantics: true,
      );
    }
    return SvgPicture.asset(
      '$base.svg',
      width: 20,
      height: 20,
      excludeFromSemantics: true,
      colorFilter: provider == 'github'
          ? ColorFilter.mode(
              Theme.of(context).colorScheme.onSurface,
              BlendMode.srcIn,
            )
          : null,
    );
  }
}

enum _Stage { browser, mobile, sms, account, email, details, finish }

class _SocialDialog extends StatefulWidget {
  const _SocialDialog({
    required this.api,
    required this.launcher,
    required this.provider,
    required this.manage,
    required this.disconnect,
    required this.confirm,
  });

  final SocialLauncher launcher;
  final ApiClient api;
  final String provider;
  final bool manage;
  final bool disconnect;
  final SocialConfirmation? confirm;

  @override
  State<_SocialDialog> createState() => _SocialDialogState();
}

class _SocialDialogState extends State<_SocialDialog>
    with WidgetsBindingObserver {
  final _form = GlobalKey<FormState>();
  final _bale = TextEditingController();
  final _mobile = TextEditingController();
  final _sms = TextEditingController();
  final _email = TextEditingController();
  final _mailCode = TextEditingController();
  final _organization = TextEditingController();
  final _manager = TextEditingController();
  final _totp = TextEditingController();
  Map<String, dynamic>? _flow;
  String? _otp;
  String? _mobileGrant;
  List<Map<String, dynamic>> _accounts = [];
  String? _account;
  String? _error;
  bool _busy = false;
  bool _twoFactor = false;
  bool _baleSent = false;
  _Stage _stage = _Stage.browser;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    if (widget.disconnect) {
      _stage = _Stage.mobile;
    } else {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _run(_start);
      });
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed &&
        !_busy &&
        _flow != null &&
        widget.provider != 'bale' &&
        _stage == _Stage.browser) {
      _run(_verifyProvider);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    for (final field in [
      _bale,
      _mobile,
      _sms,
      _email,
      _mailCode,
      _organization,
      _manager,
      _totp,
    ]) {
      field.dispose();
    }
    super.dispose();
  }

  String _digits(String value) => value.replaceAllMapped(
    RegExp('[۰-۹٠-٩]'),
    (match) => (match[0]!.codeUnitAt(0) & 15).toString(),
  );

  Map<String, dynamic> get _proof => {
    'flow_id': _flow?['flow_id'],
    'proof': _flow?['proof'],
  };

  Future<void> _run(Future<void> Function() action) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await action();
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } on Object {
      if (mounted) {
        setState(() => _error = 'ارتباط برقرار نشد. دوباره تلاش کنید.');
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _start() async {
    final flow = await widget.api.social('start', {
      'provider': widget.provider,
      'surface': 'jalase',
      'automatic': true,
    });
    if (!mounted) return;
    if (widget.provider != 'bale' && flow['launch_token'] == null) {
      throw const ApiException(
        message: 'ورود اجتماعی در دسترس نیست. روش دیگری را انتخاب کنید.',
      );
    }
    setState(() => _flow = flow);
    if (widget.provider != 'bale') await _openBrowser();
  }

  Future<void> _openBrowser() async {
    if (widget.provider != 'bale' && _flow!['launch_token'] == null) {
      return _start();
    }
    final url = Uri.parse(_flow!['url'] as String);
    final opened = widget.provider == 'bale'
        ? await launchUrl(url, mode: LaunchMode.externalApplication)
        : await widget.launcher(url, _flow!['launch_token'] as String);
    if (opened) _flow!.remove('launch_token');
    if (!opened) {
      throw const ApiException(message: 'مرورگر باز نشد. دوباره تلاش کنید.');
    }
  }

  Future<void> _checkBale() async {
    final result = await widget.api.social('bale/check', _proof);
    if (result['sent'] != true) {
      throw const ApiException(
        message: 'ابتدا دستور بالا را برای بازو بفرستید.',
      );
    }
    if (mounted) setState(() => _baleSent = true);
  }

  Future<void> _verifyProvider() async {
    if (_flow == null) return _start();
    if (widget.provider == 'bale') {
      await widget.api.social('bale', {..._proof, 'code': _digits(_bale.text)});
    }
    final status = await widget.api.social('status', _proof);
    if (status['verified'] != true) {
      throw const ApiException(
        message: 'پس از تأیید در مرورگر، دوباره ادامه را بزنید.',
      );
    }
    if (!mounted) return;
    setState(() {
      _email.text = (status['email'] as String?) ?? '';
      _twoFactor = status['requires_totp'] == true;
      _stage = !widget.manage && status['linked'] == true
          ? _Stage.finish
          : _Stage.mobile;
    });
    if (_stage == _Stage.finish && !_twoFactor && widget.provider != 'bale') {
      await _finish();
    }
  }

  Future<void> _sendSms() async {
    final otp = await widget.api.requestOtp(_digits(_mobile.text.trim()));
    if (!mounted) return;
    setState(() {
      _otp = otp.otpId;
      _sms.clear();
      _stage = _Stage.sms;
    });
  }

  Future<void> _verifySms() async {
    final code = _digits(_sms.text.trim());
    if (widget.disconnect) {
      final verified = await widget.api.verifyOtp(otpId: _otp!, code: code);
      _mobileGrant = verified.token;
      if (mounted) setState(() => _stage = _Stage.finish);
      return;
    }
    final result = await widget.api.social('mobile/verify', {
      ..._proof,
      'otp_id': _otp,
      'code': code,
    });
    if (!mounted) return;
    setState(() {
      _accounts = List<Map<String, dynamic>>.from(result['accounts'] as List);
      _mobileGrant = result['verified_token'] as String;
      if (widget.manage) {
        _stage = _Stage.finish;
      } else if (_accounts.isEmpty) {
        _stage = _Stage.email;
      } else {
        _account = _accounts.length == 1
            ? _accounts.first['user_id'] as String
            : null;
        _stage = _Stage.account;
      }
    });
  }

  Future<void> _sendEmail() async {
    await widget.api.social('email', {..._proof, 'email': _email.text.trim()});
    if (mounted) {
      setState(() {
        _mailCode.clear();
        _stage = _Stage.details;
      });
    }
  }

  bool get _accountTotp => _accounts.any(
    (account) =>
        account['user_id'] == _account && account['requires_totp'] == true,
  );

  Future<void> _finish() async {
    final data = <String, dynamic>{
      if (!widget.disconnect) ..._proof,
      if (_mobileGrant != null) 'mobile_grant': _mobileGrant,
      if (_totp.text.isNotEmpty) 'totp': _digits(_totp.text),
    };
    if (widget.manage) {
      await widget.api.socialLinks(
        widget.disconnect ? '/${widget.provider}/disconnect' : '',
        data,
      );
      if (mounted) Navigator.pop(context);
      return;
    }
    if (_account != null) data['user_id'] = _account;
    if (_stage == _Stage.details) {
      data.addAll({
        'email': _email.text.trim(),
        'email_code': _digits(_mailCode.text),
        'organization': _organization.text.trim(),
        'manager': _manager.text.trim(),
      });
    }
    final signedIn = await widget.confirm?.call(data);
    if (mounted && signedIn == true) Navigator.pop(context, true);
  }

  Widget _field(
    String label,
    TextEditingController controller, {
    TextInputType? keyboard,
    bool sixDigits = false,
    bool required = true,
  }) => TextFormField(
    controller: controller,
    keyboardType: keyboard,
    textDirection: keyboard == null ? null : TextDirection.ltr,
    decoration: InputDecoration(labelText: label),
    validator: (value) {
      final text = value?.trim() ?? '';
      if (required && text.isEmpty) return 'این فیلد را کامل کنید.';
      if (sixDigits &&
          text.isNotEmpty &&
          !RegExp(r'^\d{6}$').hasMatch(_digits(text))) {
        return 'کد شش‌رقمی وارد کنید.';
      }
      return null;
    },
  );

  @override
  Widget build(BuildContext context) {
    final command = _flow?['bale_command'] as String?;
    final fields = <Widget>[
      if (_stage == _Stage.browser && _flow != null) ...[
        TextButton(
          onPressed: _busy ? null : () => _run(_openBrowser),
          child: Text('باز کردن ${_labels[widget.provider]}'),
        ),
        if (command != null) ...[
          const Text('دستور را به بازو بفرستید و کد دریافتی را وارد کنید.'),
          SelectableText(command, textDirection: TextDirection.ltr),
          TextButton(
            onPressed: () => Clipboard.setData(ClipboardData(text: command)),
            child: const Text('کپی دستور'),
          ),
          TextButton(
            onPressed: _busy ? null : () => _run(_checkBale),
            child: const Text('بررسی پیام و ارسال کد'),
          ),
          if (_baleSent) const Text('کد در گفت‌وگوی بازو ارسال شد.'),
          _field(
            'کد بله',
            _bale,
            keyboard: TextInputType.number,
            sixDigits: true,
          ),
        ] else ...[
          const Text('پس از تأیید در مرورگر به جلسه‌نگار برگردید.'),
        ],
      ],
      if (_stage == _Stage.mobile)
        _field('شماره موبایل', _mobile, keyboard: TextInputType.phone),
      if (_stage == _Stage.sms) ...[
        _field(
          'کد پیامک',
          _sms,
          keyboard: TextInputType.number,
          sixDigits: true,
        ),
        TextButton(
          onPressed: _busy ? null : () => _run(_sendSms),
          child: const Text('ارسال دوباره'),
        ),
      ],
      if (_stage == _Stage.account)
        DropdownButtonFormField<String>(
          initialValue: _account,
          decoration: const InputDecoration(
            labelText: 'حسابی که می‌خواهید متصل کنید',
          ),
          items: _accounts
              .map(
                (item) => DropdownMenuItem(
                  value: item['user_id'] as String,
                  enabled: item['active'] == true,
                  child: Text(item['organization_name'] as String),
                ),
              )
              .toList(),
          validator: (value) => value == null ? 'سازمان را انتخاب کنید.' : null,
          onChanged: (value) => setState(() => _account = value),
        ),
      if (_stage == _Stage.email)
        _field('ایمیل', _email, keyboard: TextInputType.emailAddress),
      if (_stage == _Stage.details) ...[
        _field(
          'کد ایمیل',
          _mailCode,
          keyboard: TextInputType.number,
          sixDigits: true,
        ),
        TextButton(
          onPressed: _busy ? null : () => _run(_sendEmail),
          child: const Text('ارسال دوبارهٔ ایمیل'),
        ),
        _field('نام سازمان', _organization),
        _field('نام صاحب حساب', _manager),
      ],
      if ((_stage == _Stage.finish && (_twoFactor || widget.manage)) ||
          (_stage == _Stage.account && _accountTotp))
        _field(
          widget.manage ? 'کد دومرحله‌ای (در صورت فعال بودن)' : 'کد دومرحله‌ای',
          _totp,
          keyboard: TextInputType.number,
          sixDigits: true,
          required: !widget.manage,
        ),
      if (_error != null)
        Padding(
          padding: const EdgeInsets.only(top: 12),
          child: Text(
            _error!,
            style: TextStyle(color: Theme.of(context).colorScheme.error),
          ),
        ),
    ];
    return AlertDialog(
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(8)),
      ),
      scrollable: true,
      title: Text(
        '${widget.disconnect ? 'قطع اتصال' : 'ادامه با'} ${_labels[widget.provider]}',
      ),
      content: Form(
        key: _form,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: fields,
        ),
      ),
      actions: [
        TextButton(
          onPressed: _busy ? null : () => Navigator.pop(context),
          child: const Text('بازگشت'),
        ),
        FilledButton(
          onPressed: _busy
              ? null
              : () {
                  if (_form.currentState?.validate() != true) return;
                  _run(switch (_stage) {
                    _Stage.browser => _verifyProvider,
                    _Stage.mobile => _sendSms,
                    _Stage.sms => _verifySms,
                    _Stage.email => _sendEmail,
                    _Stage.account ||
                    _Stage.details ||
                    _Stage.finish => _finish,
                  });
                },
          child: Text(
            _busy
                ? 'در حال بررسی…'
                : switch (_stage) {
                    _Stage.account => 'تأیید اتصال و ورود',
                    _Stage.mobile => 'ارسال پیامک',
                    _Stage.email => 'ارسال کد ایمیل',
                    _Stage.finish when widget.disconnect => 'قطع اتصال',
                    _ => 'ادامه',
                  },
          ),
        ),
      ],
    );
  }
}
