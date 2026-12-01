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

# Store billing. An activity declared in a manifest is instantiated by the system by its class
# name, so R8 must not touch the four entry points of the two store SDKs: the Bazaar payment
# activity and Myket's proxy, custom-tab and callback activity plus its purchase receiver. The
# Myket plugin already ships its own keep file; the Bazaar one does not. This is the same class of
# bug as the providers above, so `scripts/check-jalase-negar-android-release.sh` reads the merged
# manifest, which includes these activities, and fails the build if one is absent from the dex.
-keep class ir.cafebazaar.flutter_poolakey.PaymentActivity { *; }
-keep class ir.myket.billingclient.web.activities.CustomTabLauncherActivity { *; }
-keep class ir.myket.billingclient.web.activities.PaymentCallbackActivity { *; }
-keep class ir.myket.billingclient.util.ProxyBillingActivity { *; }
-keep class ir.myket.billingclient.util.IABReceiver { *; }

# Kotlin
-keepattributes *Annotation*
-keepattributes SourceFile,LineNumberTable

# Keep native methods
-keepclasseswithmembernames class * {
    native <methods>;
}

# Play Core / Split Install (used by Flutter deferred components)
-dontwarn com.google.android.play.core.**
