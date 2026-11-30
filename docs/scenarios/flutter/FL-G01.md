---
id: FL-G01
verdict: good
stack: flutter
fix_ref: null
tags: [placement-ok, separate-caches]
---
# FL-G01 — Correct setup

**In one sentence:** Dart dependencies are cached with a dedicated key-based cache scoped to
`pubspec.lock`, kept completely separate from `activate-build-cache-for-gradle`, which engages for
the native Android leg exactly the way it does for the `android` stack — because
`projects/flutter/android` IS a real Gradle project under the hood.

## What the configuration does
`.bitrise/workflows/flutter.yml` `fl-g01__1_seed` / `fl-g01__2_measure`:

```yaml
steps:
- bundle::setup_checkout: {}
- bundle::setup_showcase: {}
- bundle::kb_restore:
    inputs:
    - key: flutter-pub-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
    - name: flutter-pub
- bundle::gradle_build_cache: {}
- bundle::flutter_build_android:
    inputs:
    - flutter_version: 3.50.1
- bundle::kb_save:
    inputs:
    - key: flutter-pub-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
    - paths: ~/.pub-cache
    - name: flutter-pub
- bundle::collect_metrics: {}
- bundle::deploy_metrics: {}
```

`bundle::flutter_build_android` (`tools/run-flutter.sh`) installs the pinned Flutter SDK if needed,
runs `flutter pub get`, then builds `android/gradlew assembleDebug` directly — not the
`flutter build apk` wrapper — passing through the same `showcase-metrics.init.gradle.kts` init
script the `android` stack uses, so Gradle task outcomes (`FROM-CACHE`/`EXECUTED`/etc.) are
classified identically.

## What you see
- Log evidence: `> _To be captured from a real run._`
- Metrics: `key_based.restore_hit == exact` for the `flutter-pub` entry on an unchanged `pubspec.lock`,
  and `remote_cache.engaged == true` with a real `gradle.from_cache_share` on the measure build once
  Kotlin/Java compile tasks genuinely hit the remote cache.

## Why it doesn't need a fix
N/A — this is the GOOD baseline. Every `FL-B*` scenario's "How to fix it" section points back here.

## How to confirm it's working
`remote_cache.engaged` is `true` and `gradle.from_cache_share` is well above `0` on the measure run;
`key_based.restore_hit` is `exact` for the pub cache on an unchanged `pubspec.lock`.

## Seen in the wild
Baseline every `FL-B*` scenario is compared against.

## References
- `docs/PROJECT_SPEC.md` §6.4
- `scenarios/catalog.yml` (`FL-G01`)
