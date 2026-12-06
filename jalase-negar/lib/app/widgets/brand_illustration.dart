import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

import '../theme.dart';

class BrandIllustration extends StatelessWidget {
  const BrandIllustration(
    this.asset, {
    super.key,
    this.width,
    this.fit = BoxFit.contain,
  });

  final String asset;
  final double? width;
  final BoxFit fit;

  @override
  Widget build(BuildContext context) => SvgPicture.asset(
    asset,
    width: width,
    fit: fit,
    colorMapper: Theme.of(context).brightness == Brightness.dark
        ? const _BrandColors(SsColors.dark)
        : const _BrandColors(SsColors.light),
  );
}

/// The asset colors identify illustration roles. Keep other colors, including
/// recording and status indicators, as authored.
class _BrandColors extends ColorMapper {
  const _BrandColors(this.colors);

  final SsColors colors;

  @override
  Color substitute(
    String? id,
    String elementName,
    String attributeName,
    Color color,
  ) {
    return switch (color.toARGB32()) {
      0xFF563D5C => colors.primary,
      0xFFA16B78 => colors.accent,
      0xFFF7F4F1 => colors.canvas,
      0xFF47304D => colors.primaryDark,
      0xFFEEE3EF => colors.selected,
      _ => color,
    };
  }
}
