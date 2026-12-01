# Flutter
-keep class io.flutter.app.** { *; }
-keep class io.flutter.plugin.** { *; }
-keep class io.flutter.util.** { *; }
-keep class io.flutter.view.** { *; }
-keep class io.flutter.** { *; }
-keep class io.flutter.plugins.** { *; }

# sherpa_onnx
-keep class com.k2fsa.sherpa.onnx.** { *; }

# Manifest-declared providers and receivers the system instantiates by name before any Dart code
# runs. If one is missing, the process dies at launch with ClassNotFoundException inside
# ActivityThread.installProvider instead of a Dart exception, so a lost class must never survive
# into a release: `scripts/check-jalase-negar-android-release.sh` verifies them in the APK.
-keep class dev.fluttercommunity.plus.share.ShareFileProvider { *; }
-keep class dev.fluttercommunity.plus.share.SharePlusPendingIntent { *; }

# Kotlin
-keepattributes *Annotation*
-keepattributes SourceFile,LineNumberTable

# Keep native methods
-keepclasseswithmembernames class * {
    native <methods>;
}

# Play Core / Split Install (used by Flutter deferred components)
-dontwarn com.google.android.play.core.**
