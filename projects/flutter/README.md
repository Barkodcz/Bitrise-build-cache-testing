# projects/flutter

Real `flutter create`-scaffolded app (Flutter 3.50.1, Dart 3.14) used by the Flutter scenarios
(`scenarios/catalog.yml` `FL-*`). Hand-written, same precedent as `projects/android` being a
hand-written Kotlin/JVM project rather than an imported OSS project — see `CLAUDE.md` "Known
deviations" and `docs/reference/oss-projects.md` (Wonderous is the researched upgrade candidate for
a future, bigger-scale pass).

- `lib/leaf.dart` — a single constant, mutated by `tools/simulate-change.sh flutter leaf`.
- `lib/main.dart` — calls a native Android `MethodChannel` (`com.showcase.flutter/greeting`),
  handled by `android/app/.../MainActivity.kt`, so a real Kotlin compile task runs during every
  Android build — not just Dart.
- `android/` — committed as real source (unlike a typical `flutter create` project, this
  `android/.gitignore` does NOT exclude `gradlew`/`gradlew.bat`/`gradle-wrapper.jar` — this repo
  doesn't regenerate the Android project on every run, it commits it directly).

## Android leg only (this pass)

No iOS leg yet — see `docs/stacks/flutter.md` "Known deviations". The Android build is run via
`tools/run-flutter.sh`, which calls `android/gradlew assembleDebug` **directly** (not the
`flutter build apk` wrapper), passing through the same `tools/metrics/gradle/
showcase-metrics.init.gradle.kts` init script the `android` stack uses — `projects/flutter/android`
IS a real Gradle project, so Build Cache for Gradle engages through it identically to `AND-G01`.

Verified locally: `flutter build apk --debug` succeeds end-to-end (Flutter 3.50.1, Android SDK
Platform 36, Gradle 9.5.0, AGP via the Flutter Gradle plugin), and so does the exact CI invocation
path — `android/gradlew assembleDebug --init-script tools/metrics/gradle/
showcase-metrics.init.gradle.kts` — which correctly produced a `gradle.json` metrics fragment.
