# Flutter

Pipeline: `showcase-flutter`. Sample project: `projects/flutter` — a real, hand-written Flutter app
(same precedent as `projects/android` being hand-written rather than an imported OSS project — see
`CLAUDE.md` "Known deviations"), scaffolded with a genuine `flutter create` project layout and a
small native Android platform-channel method so Kotlin compilation actually happens during the
build.

Flutter has **no Flutter-specific Build Cache backend** (spec §6.4): Dart dependencies are key-based
(`~/.pub-cache`), and the native legs use whatever Build Cache mechanism that platform already has —
Gradle for Android, Xcode for iOS. This pass implements the **Android leg only** (deviation from
spec §6.4's full table, which also covers an iOS/CocoaPods leg) — `projects/flutter/android` IS a
real Gradle project under the hood, so it reuses `activate-build-cache-for-gradle` exactly the way
the `android` stack does, with no Flutter-specific wrapping needed.

## Scenarios implemented

| ID | Verdict | Title |
|---|---|---|
| [FL-G01](../scenarios/flutter/FL-G01.md) | ✅ good | Correct setup |
| [FL-B01](../scenarios/flutter/FL-B01.md) | ❌ bad | One key for everything |
| [FL-B02](../scenarios/flutter/FL-B02.md) | ❌ bad | Caching `build/` + `.dart_tool/` |
| [FL-B03](../scenarios/flutter/FL-B03.md) | ❌ bad | "pub cache = Flutter cached" |

## Key mechanics

- **Two independently-scoped caches, not one** (`FL-B01`): the pub cache and Gradle's own cache
  mechanism address completely different content and change independently — folding them into one
  key-based cache keyed on `pubspec.lock` means a Gradle-only change is invisible to that key.
- **Don't cache build outputs** (`FL-B02`): `build/` and `.dart_tool/` are cheap to regenerate;
  caching them just makes every restore/save bigger and slower for no benefit.
- **The pub cache and the native Build Cache are unrelated** (`FL-B03`): a healthy pub cache restore
  says nothing about whether the much more expensive native compile step is cached at all — the
  Flutter-level version of `AND-B01`.

## How the native (Android) leg is built

`tools/run-flutter.sh` installs a pinned Flutter SDK (`3.50.1`) if not already present, runs
`flutter pub get`, then invokes `projects/flutter/android/gradlew assembleDebug` **directly** —
not the `flutter build apk` wrapper — so the exact same `showcase-metrics.init.gradle.kts` init
script the `android` stack uses can be passed straight through via `--init-script`. This is a
legitimate, commonly-used pattern for CI builds that need more control than the `flutter build`
wrapper exposes, and it means Build Cache for Gradle engages exactly the same way it does for
`AND-G01` — no separate verification question needed, unlike iOS's `xcode-build-for-simulator`
wrapping question.

## Known deviations from spec §6.4 for this pass

- No iOS/Xcode leg (`flutter build ios --no-codesign`, CocoaPods cache) — Android leg only, to keep
  this stack's first pass Linux-only and lower-cost. `FL-V01` (does `flutter build ios` go through
  the Xcode shim?) is therefore not yet answered for Flutter specifically — iOS's own
  `IOS-B03`-equivalent question (`docs/stacks/ios.md`) is the closest analogue answered so far.
- `projects/flutter` is a small hand-written app, not one of the bigger real OSS candidates
  researched in `docs/reference/oss-projects.md` (Wonderous) — same precedent as `projects/android`.
