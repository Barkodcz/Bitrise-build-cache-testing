---
id: FL-B02
verdict: bad
stack: flutter
fix_ref: FL-G01
tags: [too-broad-cache-path]
---
# FL-B02 — Caching `build/` + `.dart_tool/`

**In one sentence:** Same architecture as `FL-G01` (separate pub cache, separate Build Cache for
Gradle), but the pub cache's `paths` also include `projects/flutter/build` and
`projects/flutter/.dart_tool` — build output directories that are cheap to regenerate and don't
need to be cached.

## What the configuration does
`.bitrise/workflows/flutter.yml` `fl-b02__1_seed` / `fl-b02__2_measure`:

```yaml
steps:
- bundle::setup_checkout: {}
- bundle::setup_showcase: {}
- bundle::kb_restore:
    inputs:
    - key: flutter-pub-bloated-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
    - name: flutter-pub-bloated
- bundle::gradle_build_cache: {}
- bundle::flutter_build_android:
    inputs:
    - flutter_version: 3.50.1
- bundle::kb_save:
    inputs:
    - key: flutter-pub-bloated-{{ getenv "SHOWCASE_NS" }}-{{ .OS }}-{{ checksum "projects/flutter/pubspec.lock" }}
    - paths: |-
        ~/.pub-cache
        projects/flutter/build
        projects/flutter/.dart_tool
    - name: flutter-pub-bloated
- bundle::collect_metrics: {}
- bundle::deploy_metrics: {}
```

Compare with `FL-G01`: identical activation of Build Cache for Gradle, identical key template — the
only difference visible in the generated YAML is the extra two lines in `save-cache`'s `paths`.

## What you see
- Log evidence (real, build 35): `keybased_record: restore name=flutter-pub-bloated hit=exact`,
  `keybased_record: save name=flutter-pub-bloated ...`.
- Metrics: `key_based.saved == true`, with `archive_bytes` markedly larger than `FL-G01`'s
  pub-cache-only archive for the same dependency set.
- Note: on this same run, Gradle's own hit count for this scenario happened to be `0/59` on the
  measure build (down from `1/59` on seed) — a real example of the cold-cache/cross-datacenter
  variance also seen on `FL-G01`'s first run (`docs/reference/verified-facts.md`), **not** evidence
  that the bloated cache paths affect Gradle Build Cache hit rate (they're unrelated mechanisms;
  this scenario's actual point is archive size/bloat, which the real numbers above confirm
  correctly).

## Why it happens
`build/` and `.dart_tool/` are regenerated from scratch by `flutter pub get` and the Gradle build
itself every run — they aren't inputs anyone needs to restore, they're outputs. Caching them just
makes every restore/save slower and the archive bigger, with occasional staleness risk if a stale
`.dart_tool/package_config.json` ever gets restored against a newer `pubspec.lock`-driven dependency
resolution.

## How to fix it
```diff
 - bundle::kb_save:
     inputs:
     - key: flutter-pub-bloated-...
     - paths: |-
         ~/.pub-cache
-        projects/flutter/build
-        projects/flutter/.dart_tool
     - name: flutter-pub-bloated
```
→ `FL-G01` (just `~/.pub-cache`).

## How to confirm the fix
`archive_bytes` for the pub cache entry drops to roughly `FL-G01`'s size for the same
`pubspec.lock`, with no change in `remote_cache.engaged`/`gradle.from_cache_share`.

## Seen in the wild
The same "too-broad path" mistake as `AND-B11`/`IOS-B09`/`PY-B02`/`MVN-B02` — caching build output
directories instead of just the package manager's own dependency cache.

## References
- `docs/PROJECT_SPEC.md` §6.4
- `scenarios/catalog.yml` (`FL-B02`)
