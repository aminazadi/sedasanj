import 'package:flutter/material.dart';

import '../theme.dart';

/// Renders the Markdown subset the document engine writes: headings, bullet and
/// numbered lists, quotes, rules, paragraphs, and **bold** / `code` inline.
///
/// It is deliberately a renderer, not a parser library: the minutes and the
/// documents both come from `render_markdown` on the server, whose output is
/// exactly `#`/`##`/`###` headings, `-` bullets, `1.` numbers and paragraphs.
/// Everything here follows the app theme (tokens from [SsColors]), so the text
/// reads as a document in both light and dark mode instead of one grey block.
/// Text is selectable and follows the surrounding text direction.
class MarkdownView extends StatelessWidget {
  const MarkdownView({super.key, required this.markdown});

  final String markdown;

  @override
  Widget build(BuildContext context) =>
      SelectionArea(child: _document(context));

  Widget _document(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: _blocks(context),
  );

  List<Widget> _blocks(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final body = (theme.textTheme.bodyLarge ?? const TextStyle(fontSize: 16))
        .copyWith(height: 1.9, color: colors.ink);
    final blocks = <Widget>[];
    final paragraph = <String>[];

    void flush() {
      if (paragraph.isEmpty) return;
      blocks.add(
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Text.rich(
            inlineSpans(paragraph.join(' '), body),
            style: body,
            textAlign: TextAlign.justify,
          ),
        ),
      );
      paragraph.clear();
    }

    for (final raw in markdown.replaceAll('\r\n', '\n').split('\n')) {
      final line = raw.trimRight();
      final text = line.trim();
      if (text.isEmpty) {
        flush();
        continue;
      }
      final heading = RegExp(r'^(#{1,6})\s+(.*)$').firstMatch(text);
      if (heading != null) {
        flush();
        final level = heading.group(1)!.length;
        blocks.add(_heading(context, level, heading.group(2)!, body));
        continue;
      }
      if (RegExp(r'^(-{3,}|\*{3,}|_{3,})$').hasMatch(text)) {
        flush();
        blocks.add(
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 10),
            child: Divider(height: 1, color: colors.line),
          ),
        );
        continue;
      }
      final bullet = RegExp(r'^[-*•]\s+(.*)$').firstMatch(text);
      final numbered = RegExp(r'^(\d+)[.)]\s+(.*)$').firstMatch(text);
      if (bullet != null || numbered != null) {
        flush();
        final marker = bullet != null ? '•' : '${numbered!.group(1)}.';
        final content = bullet != null ? bullet.group(1)! : numbered!.group(2)!;
        blocks.add(
          Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SizedBox(
                  width: 26,
                  child: Text(
                    marker,
                    style: body.copyWith(
                      color: colors.primary,
                      fontWeight: FontWeight.w700,
                      height: 1.9,
                    ),
                  ),
                ),
                Expanded(
                  child: Text.rich(inlineSpans(content, body), style: body),
                ),
              ],
            ),
          ),
        );
        continue;
      }
      if (text.startsWith('>')) {
        flush();
        blocks.add(
          Container(
            margin: const EdgeInsets.only(bottom: 10),
            padding: const EdgeInsetsDirectional.only(
              start: 12,
              top: 2,
              bottom: 2,
            ),
            decoration: BoxDecoration(
              border: BorderDirectional(
                start: BorderSide(color: colors.primary, width: 3),
              ),
            ),
            child: Text.rich(
              inlineSpans(
                text.replaceFirst(RegExp(r'^>\s?'), ''),
                body.copyWith(color: colors.neutral),
              ),
              style: body.copyWith(color: colors.neutral),
            ),
          ),
        );
        continue;
      }
      paragraph.add(text);
    }
    flush();
    return blocks;
  }

  /// `#` is the document title: centred, in the brand colour, with a rule under
  /// it. `##` is a section heading and `###` a sub-heading inside the body.
  Widget _heading(
    BuildContext context,
    int level,
    String text,
    TextStyle body,
  ) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    if (level == 1) {
      return Padding(
        padding: const EdgeInsets.only(bottom: 14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text.rich(
              inlineSpans(
                text,
                body.copyWith(
                  fontSize: 21,
                  fontWeight: FontWeight.w700,
                  height: 1.5,
                  color: colors.primaryDark,
                ),
              ),
              textAlign: TextAlign.center,
              style: body.copyWith(
                fontSize: 21,
                fontWeight: FontWeight.w700,
                height: 1.5,
                color: colors.primaryDark,
              ),
            ),
            const SizedBox(height: 12),
            Divider(height: 1, color: colors.line),
          ],
        ),
      );
    }
    if (level == 2) {
      return Padding(
        padding: const EdgeInsets.only(top: 16, bottom: 8),
        child: Row(
          children: [
            Container(
              width: 4,
              height: 18,
              decoration: BoxDecoration(
                color: colors.primary,
                borderRadius: BorderRadius.circular(1),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text.rich(
                inlineSpans(
                  text,
                  body.copyWith(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                    height: 1.5,
                    color: colors.ink,
                  ),
                ),
                style: body.copyWith(
                  fontSize: 17,
                  fontWeight: FontWeight.w700,
                  height: 1.5,
                  color: colors.ink,
                ),
              ),
            ),
          ],
        ),
      );
    }
    final size = level == 3 ? 16.0 : 15.0;
    return Padding(
      padding: const EdgeInsets.only(top: 12, bottom: 4),
      child: Text.rich(
        inlineSpans(
          text,
          (theme.textTheme.titleSmall ?? body).copyWith(
            fontSize: size,
            fontWeight: FontWeight.w700,
            height: 1.6,
            color: colors.primaryDark,
          ),
        ),
        style: (theme.textTheme.titleSmall ?? body).copyWith(
          fontSize: size,
          fontWeight: FontWeight.w700,
          height: 1.6,
          color: colors.primaryDark,
        ),
      ),
    );
  }
}

/// Splits `**bold**` and `` `code` `` out of a line; everything else stays text.
/// Bold keeps the surrounding colour so it reads as emphasis, not a new colour.
@visibleForTesting
TextSpan inlineSpans(String text, TextStyle base) {
  final spans = <InlineSpan>[];
  final pattern = RegExp(r'\*\*(.+?)\*\*|`([^`]+)`');
  var index = 0;
  for (final m in pattern.allMatches(text)) {
    if (m.start > index) {
      spans.add(TextSpan(text: text.substring(index, m.start)));
    }
    if (m.group(1) != null) {
      spans.add(
        TextSpan(
          text: m.group(1),
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
      );
    } else {
      spans.add(
        TextSpan(
          text: m.group(2),
          style: TextStyle(
            fontFamily: 'monospace',
            fontSize: (base.fontSize ?? 16) - 1,
          ),
        ),
      );
    }
    index = m.end;
  }
  if (index < text.length) spans.add(TextSpan(text: text.substring(index)));
  return TextSpan(children: spans, style: base);
}
