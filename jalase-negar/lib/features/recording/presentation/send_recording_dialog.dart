import 'package:flutter/material.dart';

import '../../../app/theme.dart';

class SendRecordingChoice {
  const SendRecordingChoice({required this.send, required this.remember});

  final bool send;
  final bool remember;
}

class SendRecordingDialog extends StatefulWidget {
  const SendRecordingDialog({super.key});

  @override
  State<SendRecordingDialog> createState() => _SendRecordingDialogState();
}

class _SendRecordingDialogState extends State<SendRecordingDialog> {
  bool _remember = false;

  void _choose(bool send) {
    Navigator.of(
      context,
    ).pop(SendRecordingChoice(send: send, remember: _remember));
  }

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final text = Theme.of(context).textTheme;
    return Dialog(
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(8)),
      ),
      insetPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 420),
        child: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Container(
                height: 110,
                color: colors.selected,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    PositionedDirectional(
                      start: 22,
                      child: Transform.rotate(
                        angle: 0.785398,
                        child: Container(
                          width: 56,
                          height: 56,
                          decoration: BoxDecoration(
                            border: Border.all(color: colors.lineStrong),
                          ),
                        ),
                      ),
                    ),
                    PositionedDirectional(
                      end: 28,
                      child: Transform.rotate(
                        angle: 0.785398,
                        child: Container(
                          width: 34,
                          height: 34,
                          decoration: BoxDecoration(
                            border: Border.all(color: colors.accent),
                          ),
                        ),
                      ),
                    ),
                    Transform.rotate(
                      angle: 0.785398,
                      child: Container(
                        width: 62,
                        height: 62,
                        color: colors.primary,
                      ),
                    ),
                    Icon(
                      Icons.cloud_upload_outlined,
                      size: 32,
                      color: Theme.of(context).colorScheme.onPrimary,
                    ),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      'ارسال به صداسنج',
                      style: text.titleLarge?.copyWith(color: colors.ink),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      'ضبط جلسه ذخیره شد. صدا و متن جلسه برای پردازش به صداسنج ارسال شود؟',
                      style: text.bodyMedium?.copyWith(
                        color: colors.neutral,
                        height: 1.7,
                      ),
                    ),
                    const SizedBox(height: 20),
                    Container(
                      decoration: BoxDecoration(
                        border: Border.all(color: colors.line),
                      ),
                      child: CheckboxListTile(
                        value: _remember,
                        onChanged: (value) =>
                            setState(() => _remember = value ?? false),
                        title: const Text('ذخیره انتخاب برای ضبط‌های بعدی'),
                        subtitle: const Text(
                          'این تنظیم را بعداً می‌توانید تغییر دهید.',
                        ),
                        controlAffinity: ListTileControlAffinity.leading,
                        contentPadding: const EdgeInsets.symmetric(
                          horizontal: 12,
                          vertical: 4,
                        ),
                      ),
                    ),
                    const SizedBox(height: 20),
                    FilledButton.icon(
                      onPressed: () => _choose(true),
                      icon: const Icon(Icons.arrow_upward),
                      label: const Text('ارسال به صداسنج'),
                    ),
                    const SizedBox(height: 8),
                    OutlinedButton(
                      onPressed: () => _choose(false),
                      child: const Text('فعلاً ارسال نشود'),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
