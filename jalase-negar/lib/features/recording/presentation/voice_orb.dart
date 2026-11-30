import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/scheduler.dart';

import '../../../app/theme.dart';
import '../application/live_audio_waveform.dart';

/// Soft, slowly drifting colour fields behind the live recording stage.
///
/// Three blurred blobs of the brand greens and gold move on a long loop, so
/// the page feels alive without competing with the text or the controls. When
/// reduced motion is on (or [active] is false) the scene stays still.
class AuroraBackdrop extends StatefulWidget {
  const AuroraBackdrop({super.key, this.active = true});

  final bool active;

  @override
  State<AuroraBackdrop> createState() => _AuroraBackdropState();
}

class _AuroraBackdropState extends State<AuroraBackdrop>
    with SingleTickerProviderStateMixin {
  late final AnimationController _drift = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 34),
  );
  bool _reduce = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final reduce = MediaQuery.disableAnimationsOf(context);
    if (reduce != _reduce) {
      _reduce = reduce;
      if (reduce) {
        _drift.stop();
        _drift.value = 0.28;
      }
    }
    if (!_reduce && widget.active && !_drift.isAnimating) _drift.repeat();
  }

  @override
  void didUpdateWidget(AuroraBackdrop old) {
    super.didUpdateWidget(old);
    if (old.active == widget.active) return;
    if (!widget.active) {
      _drift.stop();
    } else if (!_reduce && !_drift.isAnimating) {
      _drift.repeat();
    }
  }

  @override
  void dispose() {
    _drift.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ExcludeSemantics(
      child: RepaintBoundary(
        child: CustomPaint(
          painter: _AuroraPainter(
            drift: _drift,
            colors: SsColors.of(context),
            dark: Theme.of(context).brightness == Brightness.dark,
            active: widget.active && !_reduce,
          ),
          child: const SizedBox.expand(),
        ),
      ),
    );
  }
}

class _AuroraPainter extends CustomPainter {
  _AuroraPainter({
    required this.drift,
    required this.colors,
    required this.dark,
    required this.active,
  }) : super(repaint: drift);

  final Animation<double> drift;
  final SsColors colors;
  final bool dark;
  final bool active;

  @override
  void paint(Canvas canvas, Size size) {
    final short = math.min(size.width, size.height);
    final t = drift.value * 2 * math.pi;
    final calm = active ? 1.0 : 0.55;

    // A faint vertical wash so the date/status pill and the text keep
    // contrast over the moving colour.
    canvas.drawRect(
      Offset.zero & size,
      Paint()
        ..shader = LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: [
            colors.canvas,
            Color.lerp(colors.canvas, colors.selected, 0.55)!,
            colors.canvas,
          ],
          stops: const [0, 0.55, 1],
        ).createShader(Offset.zero & size),
    );

    void blob(Offset center, double radius, Color color) {
      final rect = Rect.fromCircle(center: center, radius: radius);
      canvas.drawCircle(
        center,
        radius,
        Paint()
          ..shader = RadialGradient(
            colors: [color, color.withValues(alpha: 0)],
            stops: const [0, 0.72],
          ).createShader(rect),
      );
    }

    final base = dark ? 0.16 : 0.10;
    blob(
      Offset(
        size.width * (0.20 + 0.06 * math.sin(t)),
        size.height * (0.24 + 0.05 * math.cos(t * 0.8)),
      ),
      short * 0.58,
      colors.primary.withValues(alpha: base * 1.25 * calm),
    );
    blob(
      Offset(
        size.width * (0.86 + 0.05 * math.cos(t * 0.62)),
        size.height * (0.64 + 0.06 * math.sin(t * 0.92)),
      ),
      short * 0.64,
      colors.accent.withValues(alpha: base * 1.15 * calm),
    );
    blob(
      Offset(
        size.width * (0.48 + 0.12 * math.sin(t * 0.45 + 1.2)),
        size.height * (0.03 + 0.04 * math.cos(t * 0.7)),
      ),
      short * 0.46,
      colors.success.withValues(alpha: base * 0.9 * calm),
    );
    if (dark) {
      blob(
        Offset(
          size.width * (0.12 + 0.04 * math.cos(t * 0.5)),
          size.height * (0.92 + 0.03 * math.sin(t * 0.6)),
        ),
        short * 0.5,
        colors.primary.withValues(alpha: base * 0.8 * calm),
      );
    }
  }

  @override
  bool shouldRepaint(_AuroraPainter old) =>
      colors != old.colors || dark != old.dark || active != old.active;
}

/// The audio-reactive sphere shown while a meeting is being recorded.
///
/// A soft glassy sphere breathes with the microphone level: it swells, its
/// halo brightens, a ring of bars dances around it, slow light arcs circle it
/// and small sparks drift outward on louder syllables. The sphere settles to a
/// slow breath when recording is paused or interrupted.
class VoiceOrb extends StatefulWidget {
  const VoiceOrb({
    super.key,
    required this.waveform,
    required this.active,
    this.paused = false,
    this.size = 220,
  });

  final LiveAudioWaveform waveform;
  final bool active;
  final bool paused;
  final double size;

  @override
  State<VoiceOrb> createState() => _VoiceOrbState();
}

class _VoiceOrbState extends State<VoiceOrb>
    with SingleTickerProviderStateMixin {
  final _OrbModel _model = _OrbModel();
  late final Ticker _ticker = createTicker(_tick);
  Duration _last = Duration.zero;
  bool _reduce = false;

  @override
  void initState() {
    super.initState();
    widget.waveform.addListener(_onAudio);
    _syncTicker();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final reduce = MediaQuery.disableAnimationsOf(context);
    if (reduce != _reduce) {
      _reduce = reduce;
      _syncTicker();
    }
  }

  @override
  void didUpdateWidget(VoiceOrb old) {
    super.didUpdateWidget(old);
    if (old.waveform != widget.waveform) {
      old.waveform.removeListener(_onAudio);
      widget.waveform.addListener(_onAudio);
    }
    if (old.active != widget.active) _syncTicker();
  }

  @override
  void dispose() {
    widget.waveform.removeListener(_onAudio);
    _ticker.dispose();
    _model.dispose();
    super.dispose();
  }

  double get _targetLevel {
    if (!widget.active) return 0;
    var peak = 0.0;
    var sum = 0.0;
    const window = 9;
    for (var i = 0; i < window; i++) {
      final value = widget.waveform.amplitudeAt(
        LiveAudioWaveform.barCount - 1 - i,
      );
      if (value > peak) peak = value;
      sum += value;
    }
    return (sum / window * 0.55 + peak * 0.45).clamp(0.0, 1.0).toDouble();
  }

  void _syncTicker() {
    final run = widget.active && !_reduce;
    if (run) {
      if (!_ticker.isActive) {
        _last = Duration.zero;
        _ticker.start();
      }
    } else {
      if (_ticker.isActive) _ticker.stop();
      _model
        ..level = _targetLevel
        ..angle = 0
        ..bump();
    }
  }

  void _onAudio() {
    if (_ticker.isActive) return;
    _model
      ..level = _targetLevel
      ..bump();
  }

  void _tick(Duration elapsed) {
    final dt = _last == Duration.zero
        ? 1 / 60
        : ((elapsed - _last).inMicroseconds / 1e6).clamp(0.0, 0.05).toDouble();
    _last = elapsed;
    final target = _targetLevel;
    final rate = target > _model.level ? 22.0 : 3.6;
    _model.level += (target - _model.level) * (1 - math.exp(-rate * dt));
    _model.angle += dt * (0.18 + _model.level * 0.95);
    _model.bump();
  }

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: widget.active
          ? 'دایرهٔ صدا؛ میله‌ها با صدای میکروفون بالا و پایین می‌روند'
          : 'دایرهٔ صدا؛ ضبط متوقف است',
      child: ExcludeSemantics(
        child: RepaintBoundary(
          child: CustomPaint(
            size: Size.square(widget.size),
            painter: _OrbPainter(
              model: _model,
              waveform: widget.waveform,
              colors: SsColors.of(context),
              active: widget.active && !widget.paused,
              paused: widget.paused,
            ),
          ),
        ),
      ),
    );
  }
}

class _OrbModel extends ChangeNotifier {
  double level = 0;
  double angle = 0;

  void bump() => notifyListeners();
}

class _OrbPainter extends CustomPainter {
  _OrbPainter({
    required this.model,
    required this.waveform,
    required this.colors,
    required this.active,
    required this.paused,
  }) : super(repaint: model);

  final _OrbModel model;
  final LiveAudioWaveform waveform;
  final SsColors colors;
  final bool active;
  final bool paused;

  @override
  void paint(Canvas canvas, Size size) {
    final short = math.min(size.width, size.height);
    final center = Offset(size.width / 2, size.height / 2);
    final level = active ? model.level.clamp(0.0, 1.0).toDouble() : 0.0;
    final calm = paused || !active;
    final alpha = calm ? 0.75 : 1.0;

    // Four rounded bars, no disc: the equaliser itself is the visual.
    final maxHeight = short * 0.70;
    final barWidth = short * 0.115;
    final gap = short * 0.06;
    final total = barWidth * 4 + gap * 3;
    final left = center.dx - total / 2;
    const weights = [0.55, 1.0, 1.0, 0.55];
    for (var i = 0; i < 4; i++) {
      final sample = active
          ? waveform.amplitudeAt(LiveAudioWaveform.barCount - 1 - i * 3)
          : 0.0;
      final quiet = 0.45 + 0.55 * sample;
      final push = 0.55 + 0.45 * level;
      final normalized = (weights[i] * quiet * push).clamp(0.0, 1.0).toDouble();
      final wobble = 0.03 * math.sin(model.angle * (1.1 + i * 0.18) + i * 1.6);
      final height = (maxHeight * (0.20 + 0.80 * normalized + wobble))
          .clamp(maxHeight * 0.12, maxHeight)
          .toDouble();
      final barCenter = Offset(
        left + barWidth / 2 + i * (barWidth + gap),
        center.dy,
      );
      final rect = Rect.fromCenter(
        center: barCenter,
        width: barWidth,
        height: height,
      );
      final shape = RRect.fromRectAndRadius(
        rect,
        Radius.circular(barWidth / 2),
      );
      canvas.drawRRect(
        shape,
        Paint()..color = colors.primary.withValues(alpha: 0.95 * alpha),
      );
    }
  }

  @override
  bool shouldRepaint(_OrbPainter old) =>
      old.model != model ||
      old.waveform != waveform ||
      old.colors != colors ||
      old.active != active ||
      old.paused != paused;
}
