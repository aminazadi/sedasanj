import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart' show RenderParagraph;

import '../../../app/widgets/brand_illustration.dart';
import '../../../app/theme.dart';
import '../application/live_transcript_session.dart';

/// Live transcript of what is being said during recording.
class LiveTranscriptPanel extends StatefulWidget {
  const LiveTranscriptPanel({
    super.key,
    required this.state,
    this.bare = false,
  });

  final ValueListenable<LiveTranscriptState> state;

  /// Just the text: no frame, no header, no background. The recording screen
  /// uses it at the top of the page.
  final bool bare;

  @override
  State<LiveTranscriptPanel> createState() => _LiveTranscriptPanelState();
}

class _LiveTranscriptPanelState extends State<LiveTranscriptPanel> {
  final ScrollController _scroll = ScrollController();

  /// Lines kept on screen; older ones are not built at all.
  static const int _shownLines = 6;

  List<({Key key, String text, bool fresh})> _rows = [];
  bool _opened = false;
  static final _mark = RegExp(r'\s*\[[^\]]+\]\s*');

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  void _noteLines(List<String> lines) {
    final visible = lines
        .skip(math.max(0, lines.length - _shownLines))
        .toList();
    if (_opened && listEquals(visible, _rows.map((r) => r.text).toList())) {
      return;
    }

    // Match retained rows before assigning revisions. A loose sound can
    // insert a row anywhere, and the oldest row may drop off simultaneously.
    final remaining = _rows.toList();
    final keys = List<Key?>.filled(visible.length, null);
    String speech(String text) => text.replaceAll(_mark, ' ').trim();
    for (final exact in [true, false]) {
      for (var i = 0; i < visible.length; i++) {
        if (keys[i] != null) continue;
        final at = remaining.indexWhere(
          (r) => exact
              ? r.text == visible[i]
              : speech(r.text) == speech(visible[i]),
        );
        if (at >= 0) keys[i] = remaining.removeAt(at).key;
      }
    }
    // Align unmatched revisions with the nearest surviving neighbour.
    for (final row in remaining) {
      final old = _rows.indexOf(row);
      var target = old;
      for (var j = old - 1; j >= 0; j--) {
        final anchor = keys.indexOf(_rows[j].key);
        if (anchor < 0) continue;
        target = anchor + old - j;
        break;
      }
      if (target < keys.length && keys[target] == null) keys[target] = row.key;
    }
    _rows = [
      for (var i = 0; i < visible.length; i++)
        (
          key: keys[i] ?? UniqueKey(),
          text: visible[i],
          fresh: _opened && keys[i] == null,
        ),
    ];
    _opened = true;
    if (visible.isNotEmpty) _followEnd();
  }

  void _followEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_scroll.hasClients) return;
      final end = _scroll.position.maxScrollExtent;
      if ((end - _scroll.position.pixels).abs() < 0.5) return;
      _scroll.animateTo(
        end,
        duration: const Duration(milliseconds: 320),
        curve: Curves.easeOutQuart,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    return ValueListenableBuilder<LiveTranscriptState>(
      valueListenable: widget.state,
      builder: (context, live, _) {
        _noteLines(live.lines);
        return Semantics(
          container: true,
          label: 'متن زنده‌ی جلسه',
          child: DecoratedBox(
            decoration: widget.bare
                ? const BoxDecoration()
                : BoxDecoration(
                    color: SsColors.of(context).canvas.withValues(alpha: 0.6),
                    border: Border.all(color: SsColors.of(context).line),
                  ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                if (!widget.bare) ...[
                  _Header(live: live),
                  Divider(height: 1, color: SsColors.of(context).line),
                ],
                Expanded(
                  child: live.lines.isEmpty
                      ? _EmptyHint(live: live)
                      : ShaderMask(
                          blendMode: BlendMode.dstIn,
                          shaderCallback: (rect) {
                            // Older lines fade out at the top, but only once
                            // the text has scrolled: the first lines of a
                            // meeting must stay fully readable.
                            final scrolled =
                                _scroll.hasClients && _scroll.offset > 1;
                            final fade = widget.bare ? 72.0 : 0.4 * rect.height;
                            final end = (fade / rect.height).clamp(0.0, 1.0);
                            return LinearGradient(
                              begin: Alignment.topCenter,
                              end: Alignment.bottomCenter,
                              colors: [
                                scrolled ? Colors.transparent : Colors.black,
                                Colors.black,
                              ],
                              stops: [0, end],
                            ).createShader(rect);
                          },
                          child: SingleChildScrollView(
                            controller: _scroll,
                            physics: const NeverScrollableScrollPhysics(),
                            padding: EdgeInsets.fromLTRB(
                              widget.bare ? 4 : 12,
                              widget.bare ? 8 : 28,
                              widget.bare ? 4 : 12,
                              widget.bare ? 4 : 12,
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              spacing: 10,
                              children: [
                                for (final (i, row) in _rows.indexed)
                                  AnimatedOpacity(
                                    key: row.key,
                                    duration: const Duration(milliseconds: 350),
                                    opacity: switch (_rows.length - i - 1) {
                                      0 => 1.0,
                                      1 => 0.82,
                                      2 => 0.68,
                                      _ => 0.55,
                                    },
                                    child: _CaptionLine(
                                      text: row.text,
                                      fresh: row.fresh,
                                      interim:
                                          live.speaking &&
                                          i == _rows.length - 1,
                                      onReveal: _followEnd,
                                      style:
                                          (widget.bare
                                                  ? textTheme.bodyLarge
                                                  : textTheme.bodyMedium)
                                              ?.copyWith(height: 1.8) ??
                                          const TextStyle(),
                                    ),
                                  ),
                              ],
                            ),
                          ),
                        ),
                ),
                if (live.note != null && live.lines.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
                    child: Text(
                      live.note!,
                      style: textTheme.bodySmall?.copyWith(
                        color: live.phase == LivePhase.failed
                            ? SsColors.of(context).danger
                            : SsColors.of(context).warning,
                      ),
                    ),
                  ),
              ],
            ),
          ),
        );
      },
    );
  }
}

class _CaptionLine extends StatefulWidget {
  const _CaptionLine({
    required this.text,
    required this.fresh,
    required this.interim,
    required this.style,
    required this.onReveal,
  });
  final String text;
  final bool fresh;
  final bool interim;
  final TextStyle style;
  final VoidCallback onReveal;

  @override
  State<_CaptionLine> createState() => _CaptionLineState();
}

class _Word {
  _Word(this.text, this.entering);
  final String text;
  bool entering;
}

final _tokens = RegExp(r'\[[^\]]+\]|\S+');

/// Preserve the longest common subsequence, including repeated words and
/// unchanged islands between corrections. Trim the common ends first.
List<_Word> _revise(List<_Word> old, List<String> next, bool animate) {
  final words = [for (final text in next) _Word(text, animate)];
  var start = 0;
  var a = old.length;
  var b = next.length;
  while (start < a && start < b && old[start].text == next[start]) {
    words[start] = old[start];
    start++;
  }
  while (a > start && b > start && old[a - 1].text == next[b - 1]) {
    words[--b] = old[--a];
  }
  if (a == start || b == start) return words;
  final lengths = List.generate(
    a - start + 1,
    (_) => List<int>.filled(b - start + 1, 0),
  );
  for (var i = a - start - 1; i >= 0; i--) {
    for (var j = b - start - 1; j >= 0; j--) {
      lengths[i][j] = old[start + i].text == next[start + j]
          ? lengths[i + 1][j + 1] + 1
          : math.max(lengths[i + 1][j], lengths[i][j + 1]);
    }
  }
  var i = 0;
  var j = 0;
  while (i + start < a && j + start < b) {
    if (old[start + i].text == next[start + j]) {
      words[start + j++] = old[start + i++];
    } else if (lengths[i + 1][j] >= lengths[i][j + 1]) {
      i++;
    } else {
      j++;
    }
  }
  return words;
}

class _CaptionLineState extends State<_CaptionLine>
    with SingleTickerProviderStateMixin {
  final _paragraph = GlobalKey();
  late final _blink = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 700),
  );
  List<_Word> _words = [];
  List<RegExpMatch> _matches = [];
  Timer? _reveal;
  int _shown = 0;
  bool _initialized = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!_initialized) {
      _update(first: true);
      _initialized = true;
    }
    if (MediaQuery.disableAnimationsOf(context)) {
      _reveal?.cancel();
      _shown = _words.length;
      for (final word in _words) {
        word.entering = false;
      }
    }
    _syncCaret();
  }

  @override
  void didUpdateWidget(_CaptionLine old) {
    super.didUpdateWidget(old);
    if (old.text != widget.text) _update(first: false);
    if (widget.interim) {
      _reveal?.cancel();
      _shown = _words.length;
    }
    _syncCaret();
  }

  void _syncCaret() {
    if (widget.interim && !MediaQuery.disableAnimationsOf(context)) {
      if (!_blink.isAnimating) _blink.repeat(reverse: true);
    } else if (_blink.isAnimating) {
      _blink.stop();
    }
  }

  void _update({required bool first}) {
    _reveal?.cancel();
    _matches = _tokens.allMatches(widget.text).toList();
    final animate =
        !MediaQuery.disableAnimationsOf(context) && (!first || widget.fresh);
    _words = _revise(_words, [for (final m in _matches) m[0]!], animate);
    _shown = _words.length;
    // Only a newly appended final sentence gets a brief, whole-word reveal.
    if (first && animate && !widget.interim && _shown > 3) {
      final step = (_shown / 12).ceil();
      _shown = step;
      _reveal = Timer.periodic(const Duration(milliseconds: 32), (timer) {
        setState(() => _shown = math.min(_shown + step, _words.length));
        if (_shown == _words.length) timer.cancel();
        widget.onReveal();
      });
    }
  }

  @override
  void dispose() {
    _reveal?.cancel();
    _blink.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final palette = SsColors.of(context);
    final style = DefaultTextStyle.of(context).style.merge(widget.style);
    final spans = <InlineSpan>[];
    final overlays = <Widget>[];
    var offset = 0;
    for (var i = 0; i < _shown; i++) {
      final word = _words[i];
      if (!word.entering) continue;
      final match = _matches[i];
      spans.add(TextSpan(text: widget.text.substring(offset, match.start)));
      spans.add(
        TextSpan(
          text: word.text,
          style: const TextStyle(color: Colors.transparent),
        ),
      );
      offset = match.end;
      overlays.add(
        TweenAnimationBuilder<double>(
          key: ObjectKey(word),
          duration: const Duration(milliseconds: 400),
          tween: Tween(begin: 0, end: 1),
          onEnd: () => setState(() => word.entering = false),
          builder: (context, t, _) => CustomPaint(
            painter: _CaptionPainter(
              paragraph: _paragraph,
              color: Color.lerp(
                palette.primary,
                style.color ?? palette.ink,
                t,
              )!.withValues(alpha: 0.4 + 0.6 * t),
              match: match,
              style: style,
              dy: 8 * (1 - Curves.easeOutBack.transform(t)),
            ),
          ),
        ),
      );
    }
    final end = _shown == _words.length
        ? widget.text.length
        : _matches[_shown - 1].end;
    spans.add(TextSpan(text: widget.text.substring(offset, end)));
    return Stack(
      fit: StackFit.passthrough,
      children: [
        RepaintBoundary(
          child: Text.rich(
            TextSpan(children: spans),
            key: _paragraph,
            style: style,
          ),
        ),
        Positioned.fill(
          child: Stack(
            fit: StackFit.expand,
            clipBehavior: Clip.none,
            children: [
              ...overlays,
              if (widget.interim)
                CustomPaint(
                  key: const ValueKey('caption-caret'),
                  painter: _CaptionPainter(
                    paragraph: _paragraph,
                    color: palette.primary,
                    blink: MediaQuery.disableAnimationsOf(context)
                        ? null
                        : _blink,
                    end: end,
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }
}

/// The paragraph owns shaping, wrapping and accessibility. Paint entering
/// words at its actual glyph positions without relaying out text on each tick.
class _CaptionPainter extends CustomPainter {
  _CaptionPainter({
    required this.paragraph,
    required this.color,
    this.match,
    this.style,
    this.dy = 0,
    this.blink,
    this.end = 0,
  }) : super(repaint: blink);
  final GlobalKey paragraph;
  final Color color;
  final RegExpMatch? match;
  final TextStyle? style;
  final double dy;
  final Animation<double>? blink;
  final int end;

  @override
  void paint(Canvas canvas, Size size) {
    final render =
        paragraph.currentContext?.findRenderObject() as RenderParagraph?;
    if (render == null) return;
    final token = match;
    if (token == null) {
      final position = TextPosition(offset: end);
      final height = render.getFullHeightForCaret(position);
      final point = render.getOffsetForCaret(position, Rect.zero);
      canvas.drawRect(
        Rect.fromLTWH(
          (point.dx - 2).clamp(0, math.max(0.0, size.width - 2)),
          point.dy + height * 0.15,
          2,
          height * 0.7,
        ),
        Paint()..color = color.withValues(alpha: blink?.value ?? 1),
      );
      return;
    }
    final boxes = render.getBoxesForSelection(
      TextSelection(baseOffset: token.start, extentOffset: token.end),
    );
    if (boxes.isEmpty) return;
    // A wrapped marker or mixed-direction token needs the surrounding
    // layout to preserve its line breaks and bidirectional runs.
    final split = boxes.length > 1;
    final word = TextSpan(
      text: token[0],
      style: style!.copyWith(color: color),
    );
    final painter = TextPainter(
      text: split
          ? TextSpan(
              style: style!.copyWith(color: Colors.transparent),
              children: [
                TextSpan(text: token.input.substring(0, token.start)),
                word,
                TextSpan(text: token.input.substring(token.end)),
              ],
            )
          : word,
      textDirection: render.textDirection,
      textScaler: render.textScaler,
      locale: render.locale,
      textHeightBehavior: render.textHeightBehavior,
    )..layout(minWidth: split ? size.width : 0, maxWidth: size.width);
    var origin = Offset.zero;
    if (!split) {
      // Tight selection boxes exclude part of the line's leading.
      final local = painter.getBoxesForSelection(
        TextSelection(baseOffset: 0, extentOffset: token.end - token.start),
      );
      if (local.isNotEmpty) {
        origin = boxes.first.toRect().topLeft - local.first.toRect().topLeft;
      }
    }
    painter.paint(canvas, origin.translate(0, dy));
    painter.dispose();
  }

  @override
  bool shouldRepaint(_CaptionPainter oldDelegate) => true;
}

class _Header extends StatelessWidget {
  const _Header({required this.live});

  final LiveTranscriptState live;

  @override
  Widget build(BuildContext context) {
    final (label, color) = switch (live.phase) {
      LivePhase.preparing => (
        'در حال آماده‌سازی…',
        SsColors.of(context).warning,
      ),
      LivePhase.listening when live.speaking => (
        'در حال شنیدن…',
        SsColors.of(context).primary,
      ),
      LivePhase.listening => ('زنده', SsColors.of(context).success),
      LivePhase.lagging => ('کمی عقب است', SsColors.of(context).warning),
      LivePhase.failed => ('متوقف شد', SsColors.of(context).danger),
      LivePhase.off => ('خاموش', SsColors.of(context).neutral),
    };
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      child: Row(
        children: [
          Icon(
            Icons.subtitles_outlined,
            size: 18,
            color: SsColors.of(context).ink,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              'متن زنده',
              style: Theme.of(context).textTheme.titleSmall,
            ),
          ),
          const SizedBox(width: 6),
          Container(
            width: 8,
            height: 8,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle),
          ),
          const SizedBox(width: 6),
          Text(
            label,
            style: Theme.of(
              context,
            ).textTheme.bodySmall?.copyWith(color: color),
          ),
        ],
      ),
    );
  }
}

class _EmptyHint extends StatelessWidget {
  const _EmptyHint({required this.live});

  final LiveTranscriptState live;

  @override
  Widget build(BuildContext context) {
    // live.note is always a "no live text" reason (missing/incomplete
    // models); its own copy already names the fix, so it keeps that text
    // but reads as an audio-only state, not an error, with its own
    // illustration and a short headline above it.
    final waiting =
        live.note == null &&
        live.phase != LivePhase.preparing &&
        live.phase != LivePhase.failed;
    final (
      double iconSize,
      Widget Function(double size) buildVisual,
      String? title,
      String body,
    ) = switch (live.note) {
      final note? => (
        148,
        (size) => const _AudioOnlyArt(),
        'فقط ضبط صدا',
        note,
      ),
      null => switch (live.phase) {
        LivePhase.preparing => (
          34,
          (size) => Icon(
            Icons.hourglass_top_outlined,
            size: size,
            color: SsColors.of(context).neutral,
          ),
          null,
          'مدل در حال آماده‌سازی است؛ ضبط از همین حالا انجام می‌شود.',
        ),
        LivePhase.failed => (
          34,
          (size) => Icon(
            Icons.error_outline,
            size: size,
            color: SsColors.of(context).neutral,
          ),
          null,
          'متن زنده در دسترس نیست.',
        ),
        _ => (
          64,
          (size) => Icon(
            Icons.mic_none,
            size: size,
            color: SsColors.of(context).neutral,
          ),
          null,
          'شروع به صحبت کنید\nهر جمله پس از یک مکث\nکوتاه اینجا ظاهر می‌شود.',
        ),
      },
    };
    return LayoutBuilder(
      builder: (context, constraints) {
        // Fills the whole panel instead of sitting at a fixed size: the icon
        // scales with the available height, up to a comfortable cap.
        final size = waiting
            ? (constraints.maxHeight * 0.22).clamp(48.0, 96.0)
            : iconSize;
        return SizedBox.expand(
          child: Center(
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  buildVisual(size),
                  const SizedBox(height: 16),
                  if (title != null) ...[
                    Text(
                      title,
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                        color: SsColors.of(context).ink,
                      ),
                    ),
                    const SizedBox(height: 4),
                  ],
                  _TypedText(
                    key: ValueKey(body),
                    text: body,
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

/// Reveals [text] one character at a time, as if it were being typed, with a
/// blinking caret following the last character until it is done. Runs once
/// whenever [text] changes (give it a [ValueKey] per distinct text so a
/// switch to new copy restarts the animation).
class _TypedText extends StatefulWidget {
  const _TypedText({
    super.key,
    required this.text,
    required this.style,
    this.textAlign,
  });

  final String text;
  final TextStyle? style;
  final TextAlign? textAlign;

  @override
  State<_TypedText> createState() => _TypedTextState();
}

class _TypedTextState extends State<_TypedText>
    with SingleTickerProviderStateMixin {
  late final AnimationController _blink = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 700),
  )..repeat(reverse: true);
  Timer? _timer;
  int _shown = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _start());
  }

  void _start() {
    if (!mounted) return;
    if (MediaQuery.disableAnimationsOf(context)) {
      setState(() => _shown = widget.text.length);
      return;
    }
    _timer = Timer.periodic(const Duration(milliseconds: 35), (_) {
      if (!mounted || _shown >= widget.text.length) {
        _timer?.cancel();
        return;
      }
      setState(() => _shown++);
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    _blink.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final done = _shown >= widget.text.length;
    final color = widget.style?.color ?? SsColors.of(context).ink;
    return Text.rich(
      TextSpan(
        style: widget.style,
        children: [
          TextSpan(text: widget.text.substring(0, _shown)),
          if (!done)
            WidgetSpan(
              alignment: PlaceholderAlignment.middle,
              child: FadeTransition(
                opacity: _blink,
                child: Container(
                  width: 2,
                  height: (widget.style?.fontSize ?? 14) * 0.9,
                  margin: const EdgeInsetsDirectional.only(start: 2),
                  color: color,
                ),
              ),
            ),
        ],
      ),
      textAlign: widget.textAlign ?? TextAlign.start,
    );
  }
}

/// A waveform card with a crossed-out captions badge: audio is still being
/// recorded, there's just no live text for it right now.
class _AudioOnlyArt extends StatelessWidget {
  const _AudioOnlyArt();

  @override
  Widget build(BuildContext context) => ExcludeSemantics(
    child: SizedBox(
      width: 148,
      child: AspectRatio(
        aspectRatio: 300 / 330,
        child: BrandIllustration(
          'assets/images/brand/audio-only-recording.svg',
          fit: BoxFit.contain,
        ),
      ),
    ),
  );
}
