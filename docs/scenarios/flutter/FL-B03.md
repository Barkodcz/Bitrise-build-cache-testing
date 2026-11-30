---
id: FL-B03
verdict: bad
stack: flutter
fix_ref: FL-G01
tags: [no-activation]
---
# FL-B03 — "pub cache = Flutter cached"

**In one sentence:** Only the pub cache is configured; there is no `activate-build-cache-for-gradle`
step anywhere in the workflow, so native Android compile times are completely unaffected by the
change between seed and measure.

## What the configuration does
`.bitrise/workflows/flutter.yml` `fl-b03__1_seed` / `fl-b03__2_measure` (no activation bundle at all):

```yaml
steps:
- bundle::setup_checkout: {}
- bundle::setup_showcase: {}
- bundle::kb_restore:
    inputs:
    - key: flutter-pub-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
    - name: flutter-pub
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

Compare with `FL-G01`: the only difference visible in the generated YAML is the **absence** of the
`bundle::gradle_build_cache` step — exactly `AND-B01`'s mistake, one layer up at the Flutter level.

## What you see
- Log evidence (real, build 34/35): `54 actionable tasks: 54 executed` — every single Gradle task
  executed from scratch, zero `from cache` mentions anywhere in the log, no
  `activate-build-cache-for-gradle` step at all in the workflow.
- Metrics: `key_based.restore_hit == exact` for the pub cache (it's doing its one job correctly),
  but `remote_cache.engaged == false` and `gradle.from_cache_share == 0` — native build duration on
  the measure run is unchanged from the seed build.

## Why it happens
`flutter pub get` restoring cleanly from the pub cache only ever addresses Dart package resolution
— it has nothing to do with the native Android build, which Gradle still executes from scratch every
time because there's no remote cache endpoint configured for it at all. It's easy to look at a green
pub cache restore and assume "the build is cached," when the far more expensive native compile leg
never engaged any caching mechanism whatsoever.

## How to fix it
```diff
 steps:
 - bundle::setup_checkout: {}
 - bundle::setup_showcase: {}
 - bundle::kb_restore: { ... }
+- bundle::gradle_build_cache: {}
 - bundle::flutter_build_android: { ... }
 - bundle::kb_save: { ... }
```
→ `FL-G01`.

## How to confirm the fix
`remote_cache.engaged` flips to `true` and `gradle.from_cache_share` rises well above `0` on the
measure run once the activation step is added.

## Seen in the wild
The Flutter-specific version of `AND-B01` — believing the package manager's own dependency cache is
a substitute for a real build/compilation cache, when they address two completely different parts
of the build.

## References
- `docs/PROJECT_SPEC.md` §6.4
- `scenarios/catalog.yml` (`FL-B03`)
