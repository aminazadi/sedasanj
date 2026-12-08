import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';

/// Makes a theme change look like the web panel's circular reveal: the old
/// theme is captured as an image, the new theme is applied underneath it, and
/// a circular hole expands from the tapped control until the old image is
/// gone.
class ThemeReveal extends InheritedWidget {
  const ThemeReveal({super.key, required this.reveal, required super.child});

  final void Function(Offset globalPosition, VoidCallback changeTheme) reveal;

  /// Looks the host up without registering a dependency: [revealFrom] runs from
  /// tap handlers, and a dependency there outlives the tapped route long enough
  /// to trip Flutter's inherited-widget deactivation assertion.
  static ThemeReveal? maybeOf(BuildContext context) =>
      context.getInheritedWidgetOfExactType<ThemeReveal>();

  /// Reveals the new theme from the centre of [context]'s widget.
  static void revealFrom(BuildContext context, VoidCallback changeTheme) {
    final host = maybeOf(context);
    if (host == null) {
      changeTheme();
      return;
    }
    final box = context.findRenderObject() as RenderBox?;
    if (box == null || !box.hasSize) {
      host.reveal(Offset.zero, changeTheme);
      return;
    }
    host.reveal(box.localToGlobal(box.size.center(Offset.zero)), changeTheme);
  }

  @override
  bool updateShouldNotify(ThemeReveal oldWidget) => false;
}

class ThemeRevealHost extends StatefulWidget {
  const ThemeRevealHost({super.key, required this.child});

  final Widget child;

  @override
  State<ThemeRevealHost> createState() => _ThemeRevealHostState();
}

class _ThemeRevealHostState extends State<ThemeRevealHost>
    with SingleTickerProviderStateMixin {
  final GlobalKey _boundaryKey = GlobalKey();
  late final AnimationController _controller;

  ui.Image? _oldImage;
  Offset? _origin;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    // Create the controller eagerly: a lazy `late final` would be initialized
    // from dispose() when no theme change ever happened, and creating a ticker
    // after the element is deactivated throws in debug mode.
    _controller =
        AnimationController(
          vsync: this,
          duration: const Duration(milliseconds: 550),
        )..addStatusListener((status) {
          if (status == AnimationStatus.completed) {
            _clear();
          }
        });
  }

  @override
  void dispose() {
    _controller.dispose();
    _oldImage?.dispose();
    super.dispose();
  }

  void _clear() {
    final image = _oldImage;
    if (image == null) return;
    setState(() {
      _oldImage = null;
      _origin = null;
      _busy = false;
    });
    image.dispose();
  }

  void _reveal(Offset globalPosition, VoidCallback changeTheme) {
    if (_busy) {
      changeTheme();
      return;
    }
    final boundary =
        _boundaryKey.currentContext?.findRenderObject()
            as RenderRepaintBoundary?;
    var needsPaint = false;
    assert(() {
      needsPaint = boundary?.debugNeedsPaint ?? false;
      return true;
    }());
    if (boundary == null || needsPaint) {
      changeTheme();
      return;
    }
    final hostBox = context.findRenderObject() as RenderBox?;
    if (hostBox == null || !hostBox.hasSize) {
      changeTheme();
      return;
    }
    ui.Image? image;
    try {
      image = boundary.toImageSync(
        pixelRatio: MediaQuery.devicePixelRatioOf(context),
      );
    } on Object {
      image = null;
    }
    if (image == null || image.width == 0 || image.height == 0) {
      image?.dispose();
      changeTheme();
      return;
    }
    setState(() {
      _oldImage = image;
      _origin = hostBox.globalToLocal(globalPosition);
      _busy = true;
    });
    changeTheme();
    _controller
      ..value = 0
      ..forward();
  }

  @override
  Widget build(BuildContext context) {
    final size = MediaQuery.sizeOf(context);
    final origin = _origin;
    final image = _oldImage;

    return ThemeReveal(
      reveal: _reveal,
      child: Stack(
        fit: StackFit.expand,
        children: [
          RepaintBoundary(key: _boundaryKey, child: widget.child),
          if (image != null && origin != null)
            IgnorePointer(
              child: AnimatedBuilder(
                animation: _controller,
                builder: (context, _) {
                  final corners = <Offset>[
                    Offset.zero,
                    Offset(size.width, 0),
                    Offset(0, size.height),
                    Offset(size.width, size.height),
                  ];
                  final maxRadius = corners
                      .map((corner) => (corner - origin).distance)
                      .fold<double>(0, math.max);
                  return ClipPath(
                    clipper: _InverseCircleClipper(
                      center: origin,
                      radius:
                          Curves.easeInOutCubic.transform(_controller.value) *
                          maxRadius,
                    ),
                    child: RawImage(
                      image: image,
                      width: size.width,
                      height: size.height,
                      fit: BoxFit.fill,
                    ),
                  );
                },
              ),
            ),
        ],
      ),
    );
  }
}

/// Keeps everything except a growing circle, so the new theme shows through
/// the hole while the captured old theme remains around it.
class _InverseCircleClipper extends CustomClipper<Path> {
  const _InverseCircleClipper({required this.center, required this.radius});

  final Offset center;
  final double radius;

  @override
  Path getClip(Size size) {
    final full = Path()..addRect(Offset.zero & size);
    final hole = Path()
      ..addOval(Rect.fromCircle(center: center, radius: radius));
    return Path.combine(PathOperation.difference, full, hole);
  }

  @override
  bool shouldReclip(_InverseCircleClipper oldClipper) =>
      oldClipper.center != center || oldClipper.radius != radius;
}
