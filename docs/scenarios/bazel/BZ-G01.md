---
id: BZ-G01
verdict: good
stack: bazel
fix_ref: null
tags: [placement-ok, hermetic]
---
# BZ-G01 — Correct setup

**In one sentence:** `activate-build-cache-for-bazel` runs before any `bazel` invocation; every
target's inputs are hermetic; seed and measure share the exact same build flags (`--config=ci`).

## What the configuration does
`.bitrise/workflows/bazel.yml` `bz-g01__1_seed` / `bz-g01__2_measure`:

```yaml
steps:
- bundle::setup_checkout: {}
- bundle::setup_showcase: {}
- bundle::bazel_build_cache: {}
- bundle::bazel_build:
    inputs:
    - command: build
    - targets: //...
    - flags: --config=ci
- bundle::bazel_collect_metrics: {}
- bundle::collect_metrics: {}
- bundle::deploy_metrics: {}
```

`tools/run-bazel.sh` installs the pinned Bazelisk launcher if needed and runs
`bazel build //... --config=ci` against `projects/bazel` — a real bzlmod workspace (C++ `core` →
`leaf` → `app`, plus a small `java_library`/`java_test`), teeing output so
`bundle::bazel_collect_metrics` can parse Bazel's own `INFO: N processes: ... remote cache hit.`
summary line out of it afterwards.

## What you see
- Log evidence: `> _To be captured from a real run._`
- Metrics: `remote_cache.engaged` true with a real `bazel.remote_cache_hit` count on the measure
  build, rising from whatever the seed build showed, once `//core`'s only change (the one touched
  by `tools/simulate-change.sh bazel leaf`) propagates through the graph.

## Why it doesn't need a fix
N/A — this is the GOOD baseline. Every `BZ-B*` scenario's "How to fix it" section points back here.

## How to confirm it's working
`remote_cache.engaged` is `true` and `bazel.remote_cache_hit` is well above `0` relative to
`bazel.processes` on the measure run.

## Seen in the wild
Baseline every `BZ-B*` scenario is compared against.

## References
- `docs/PROJECT_SPEC.md` §6.5
- `scenarios/catalog.yml` (`BZ-G01`)
