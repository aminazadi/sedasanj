import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/recording/application/live_audio_waveform.dart';
import 'package:jalase_negar/features/recording/presentation/voice_orb.dart';

void main() {
  testWidgets('the voice orb follows the microphone and calms down', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    final wave = LiveAudioWaveform(sampleRate: 16000);
    addTearDown(wave.dispose);

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        home: Scaffold(
          body: Center(
            child: VoiceOrb(waveform: wave, active: true, size: 220),
          ),
        ),
      ),
    );
    expect(find.byType(VoiceOrb), findsOneWidget);
    expect(
      find.bySemanticsLabel(
        'دایرهٔ صدا؛ میله‌ها با صدای میکروفون بالا و پایین می‌روند',
      ),
      findsOneWidget,
    );

    for (var i = 0; i < 14; i++) {
      wave.addPower(0.08);
      await tester.pump(const Duration(milliseconds: 32));
    }
    expect(tester.takeException(), isNull);

    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        home: Scaffold(
          body: Center(
            child: VoiceOrb(
              waveform: wave,
              active: false,
              paused: true,
              size: 220,
            ),
          ),
        ),
      ),
    );
    await tester.pump(const Duration(milliseconds: 250));
    expect(tester.takeException(), isNull);
    expect(find.bySemanticsLabel('دایرهٔ صدا؛ ضبط متوقف است'), findsOneWidget);
    semantics.dispose();
  });

  testWidgets('the orb keeps painting with reduced motion', (tester) async {
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final wave = LiveAudioWaveform(sampleRate: 16000);
    addTearDown(wave.dispose);

    await tester.pumpWidget(
      MediaQuery(
        data: const MediaQueryData(disableAnimations: true),
        child: MaterialApp(
          theme: buildAppTheme(),
          home: Scaffold(
            body: Center(
              child: VoiceOrb(waveform: wave, active: true, size: 200),
            ),
          ),
        ),
      ),
    );
    wave.addPower(0.4);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    expect(tester.takeException(), isNull);
    expect(find.byType(CustomPaint), findsWidgets);
  });
}
