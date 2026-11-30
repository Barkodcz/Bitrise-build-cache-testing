---
id: FL-B01
verdict: bad
stack: flutter
fix_ref: FL-G01
tags: [too-broad-key, no-activation]
---
# FL-B01 — One key for everything

**In one sentence:** A single key-based cache, keyed only on `pubspec.lock`, covers both the pub
cache and a local `~/.gradle` module cache — used *instead of* a dedicated Gradle Build Cache
activation — so any Gradle-only change is completely invisible to the key.

## What the configuration does
`.bitrise/workflows/flutter.yml` `fl-b01__1_seed` / `fl-b01__2_measure`:

```yaml
steps:
- bundle::setup_checkout: {}
- bundle::setup_showcase: {}
- bundle::simulate_change:       # measure only
    inputs:
    - kind: deps
- bundle::kb_restore:
    inputs:
    - key: flutter-combined-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
    - name: flutter-combined
- bundle::flutter_build_android:
    inputs:
    - flutter_version: 3.50.1
- bundle::kb_save:
    inputs:
    - key: flutter-combined-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
    - paths: |-
        ~/.pub-cache
        ~/.gradle/caches/modules-2
    - name: flutter-combined
- bundle::collect_metrics: {}
- bundle::deploy_metrics: {}
```

Compare with `FL-G01`: no `bundle::gradle_build_cache` step at all — the `~/.gradle` module cache is
folded into the same key-based `restore-cache`/`save-cache` pair as the pub cache, both keyed on
`pubspec.lock`. The measure phase's `change_kind: deps` edits
`projects/flutter/android/app/build.gradle.kts` — a Gradle-only change that never touches
`pubspec.lock`.

## What you see
- Log evidence (real, build 34/35): `keybased_record: restore name=flutter-combined hit=exact`,
  even on the measure build where `tools/simulate-change.sh flutter deps` has already appended a
  comment to `android/app/build.gradle.kts`. No `activate-build-cache-for-gradle` step runs at all
  in this scenario's log — 54 actionable tasks, all `executed`, none `from cache`.
- Metrics: `key_based.restore_hit == exact` even on the measure build, despite the real,
  deliberate Gradle-side change — because the key that governs the restore has no way to see it.

## Why it happens
The cache key is derived entirely from `pubspec.lock`'s checksum. Changing `android/app/
build.gradle.kts` (or any other Gradle input) doesn't change that checksum, so `restore-cache`
reports a perfectly valid "exact" hit for a cache whose Gradle-side content is now stale relative to
the project. And because there's no `activate-build-cache-for-gradle` step at all in this
architecture, there's no second, independently-keyed mechanism to catch what the key-based cache
missed.

## How to fix it
```diff
 steps:
 - bundle::setup_checkout: {}
 - bundle::setup_showcase: {}
 - bundle::simulate_change: {}
+- bundle::kb_restore:
+    inputs:
+    - key: flutter-pub-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
+    - name: flutter-pub
+- bundle::gradle_build_cache: {}
-- bundle::kb_restore:
-    inputs:
-    - key: flutter-combined-...
-    - name: flutter-combined
 - bundle::flutter_build_android: { ... }
+- bundle::kb_save:
+    inputs:
+    - key: flutter-pub-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
+    - paths: ~/.pub-cache
+    - name: flutter-pub
-- bundle::kb_save:
-    inputs:
-    - key: flutter-combined-...
-    - paths: |-
-        ~/.pub-cache
-        ~/.gradle/caches/modules-2
-    - name: flutter-combined
```
→ `FL-G01`.

## How to confirm the fix
`remote_cache.engaged` becomes a meaningful, independent signal once Build Cache for Gradle is
activated separately — a Gradle-only change then shows up as real cache misses on the affected
tasks, instead of being silently absorbed by an unrelated pub-cache key.

## Seen in the wild
The Flutter-specific flavor of combining two differently-scoped caches under one key — same root
lesson as `AND-B01` (key-based caching alone can't replace Build Cache for compiled outputs), but
here the key itself is also too broad, covering content it was never designed to track.

## References
- `docs/PROJECT_SPEC.md` §6.4
- `scenarios/catalog.yml` (`FL-B01`)
