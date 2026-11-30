import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../application/live_audio_waveform.dart';
import '../application/live_transcript_session.dart';
import '../application/recorder_controller.dart';
import 'voice_orb.dart';

/// The live half of the recording page: a voice-reactive orb, the sentence
/// being written right now and a small status pill, all over a drifting
/// aurora background. It replaces the old scrolling transcript plus waveform
/// rows, so the page reads like a voice assistant rather than a log.
class LiveVoiceStage extends StatelessWidget {
  const LiveVoiceStage({
    super.key,
    required this.status,
    required this.interrupted,
    required this.live,
    required this.waveform,
    this.captionOverride,
    this.orbKey,
    this.captionKey,
  });

  final RecorderStatus status;
  final bool interrupted;
  final ValueListenable<LiveTranscriptState> live;
  final LiveAudioWaveform waveform;
  final Key? orbKey;
  final Key? captionKey;

  /// Replaces the typing caption (previews and tests).
  final Widget? captionOverride;

  bool get _active => status == RecorderStatus.recording && !interrupted;

  bool get _paused =>
      status == RecorderStatus.paused ||
      status == RecorderStatus.saving ||
      interrupted;

  @override
  Widget build(BuildContext context) {
    return ClipRect(
      child: Stack(
        fit: StackFit.expand,
        children: [
          AuroraBackdrop(active: _active),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20),
            child: Column(
              children: [
                const SizedBox(height: 4),
                Expanded(
                  child: LayoutBuilder(
                    builder: (context, box) {
                      // Leave room for the caption, then let the orb take the rest of
                      // the height, capped on wide screens.
                      final orbSize = math
                          .min(
                            box.maxWidth * 0.86,
                            (box.maxHeight - 118).clamp(120.0, 300.0),
                          )
                          .clamp(120.0, 300.0);
                      return Align(
                        alignment: const Alignment(0, -0.02),
                        child: FittedBox(
                          fit: BoxFit.scaleDown,
                          child: SizedBox(
                            width: box.maxWidth,
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                SizedBox(
                                  key: orbKey,
                                  width: orbSize,
                                  height: orbSize,
                                  child: VoiceOrb(
                                    waveform: waveform,
                                    active: _active,
                                    paused: _paused,
                                    size: orbSize,
                                  ),
                                ),
                                const SizedBox(height: 4),
                                Transform.translate(
                                  offset: Offset(0, -orbSize * 0.10),
                                  child: SizedBox(
                                    key: captionKey,
                                    height: 88,
                                    child: _LiveCaption(
                                      live: live,
                                      active: _active,
                                      caption: captionOverride,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _LiveCaption extends StatelessWidget {
  const _LiveCaption({required this.live, required this.active, this.caption});

  final ValueListenable<LiveTranscriptState> live;
  final bool active;
  final Widget? caption;

  @override
  Widget build(BuildContext context) {
    if (caption != null) return caption!;
    return ValueListenableBuilder<LiveTranscriptState>(
      valueListenable: live,
      builder: (context, state, _) {
        final line = state.lines.isEmpty ? null : state.lines.last;
        return AnimatedSwitcher(
          duration: const Duration(milliseconds: 420),
          switchInCurve: Curves.easeOutCubic,
          switchOutCurve: Curves.easeInCubic,
          transitionBuilder: (child, animation) => FadeTransition(
            opacity: animation,
            child: SlideTransition(
              position: Tween<Offset>(
                begin: const Offset(0, 0.10),
                end: Offset.zero,
              ).animate(animation),
              child: child,
            ),
          ),
          child: line == null
              ? _CaptionHint(
                  key: const ValueKey('caption-hint'),
                  active: active,
                )
              : _TypedCaption(
                  key: ValueKey('caption-${state.lines.length}-$line'),
                  text: line,
                ),
        );
      },
    );
  }
}

class _CaptionHint extends StatelessWidget {
  const _CaptionHint({super.key, required this.active});

  final bool active;

  @override
  Widget build(BuildContext context) {
    if (!active) return const SizedBox.shrink();
    return Center(
      child: Text(
        'شروع به صحبت کنید؛\nهمین‌جا می‌نویسم.',
        textAlign: TextAlign.center,
        style: Theme.of(context).textTheme.bodySmall?.copyWith(
          color: SsColors.of(context).neutral,
          height: 1.9,
        ),
      ),
    );
  }
}

/// Reveals the newest sentence a character at a time, with the last words
/// still fading in behind a blinking gradient caret. Only the latest sentence
/// stays on screen; older ones cross-fade out, so nothing scrolls upwards.
class _TypedCaption extends StatefulWidget {
  const _TypedCaption({super.key, required this.text});

  final String text;

  @override
  State<_TypedCaption> createState() => _TypedCaptionState();
}

class _TypedCaptionState extends State<_TypedCaption>
    with SingleTickerProviderStateMixin {
  late final AnimationController _caret = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 640),
  );
  Timer? _timer;
  int _shown = 0;
  bool _reduce = false;
  bool _started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reduce = MediaQuery.disableAnimationsOf(context);
    if (!_started) {
      _started = true;
      if (_reduce) {
        _shown = widget.text.length;
      } else {
        _caret.repeat(reverse: true);
        _timer = Timer.periodic(
          const Duration(milliseconds: 16),
          (_) => _tick(),
        );
      }
    }
  }

  void _tick() {
    if (!mounted) {
      _timer?.cancel();
      return;
    }
    if (_shown >= widget.text.length) {
      _timer?.cancel();
      return;
    }
    final remaining = widget.text.length - _shown;
    final step = (1 + remaining ~/ 28).clamp(1, 5);
    setState(() => _shown = math.min(widget.text.length, _shown + step));
  }

  @override
  void dispose() {
    _timer?.cancel();
    _caret.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final done = _shown >= widget.text.length;
    final visible = widget.text.substring(0, _shown);
    final base = Theme.of(context).textTheme.bodyLarge?.copyWith(
      height: 1.9,
      fontWeight: FontWeight.w500,
      shadows: [
        Shadow(
          color: SsColors.of(context).primary.withValues(alpha: 0.10),
          blurRadius: 12,
        ),
      ],
    );
    final color = base?.color ?? SsColors.of(context).ink;
    final words = visible.split(' ');
    const fading = 4;
    final spans = <InlineSpan>[
      for (var i = 0; i < words.length; i++)
        TextSpan(
          text: i == 0 ? words[i] : ' ${words[i]}',
          style: TextStyle(
            color: color.withValues(
              alpha: (words.length - 1 - i) >= fading
                  ? 1
                  : 0.32 + 0.68 * (1 - (words.length - 1 - i) / fading),
            ),
          ),
        ),
      if (!done)
        WidgetSpan(
          alignment: PlaceholderAlignment.middle,
          child: FadeTransition(
            opacity: _caret,
            child: Container(
              width: 2.4,
              height: 17,
              margin: const EdgeInsetsDirectional.only(start: 3),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(2),
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [
                    SsColors.of(context).primary,
                    SsColors.of(context).accent,
                  ],
                ),
              ),
            ),
          ),
        ),
    ];
    return Center(
      child: Text.rich(
        TextSpan(style: base, children: spans),
        textAlign: TextAlign.center,
        maxLines: 3,
        overflow: TextOverflow.ellipsis,
      ),
    );
  }
}
