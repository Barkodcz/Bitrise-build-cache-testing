---
id: BZ-B06
verdict: bad
stack: bazel
fix_ref: null
tags: [observational]
---
# BZ-B06 — `bazel test` caching (observational)

**In one sentence:** Runs `bazel test //:fast_tests --config=ci` under the exact same correct
configuration as `BZ-G01`, purely to record whether test actions show real remote cache hits —
field reports on test-action cacheability vary, so this scenario observes rather than asserts.

## What the configuration does
`.bitrise/workflows/bazel.yml` `bz-b06__1_seed` / `bz-b06__2_measure`:

```yaml
steps:
- bundle::bazel_build_cache: {}
- bundle::bazel_build:
    inputs:
    - command: test
    - targets: //:fast_tests
    - flags: --config=ci
```

`//:fast_tests` is a `test_suite` aggregating `//app:app_test` (C++) and `//javalib:javalib_test`
(Java) — the same correctly-configured activation and flags as `BZ-G01`, just targeting `bazel
test` instead of `bazel build`.

## What you see
- Log evidence (real, build 41): `bazel_parse: wrote .../bazel.json (processes=27, remote_cache_hit=13)`.
- Metrics: `bazel.remote_cache_hit = 13` out of `27` test-related actions (~48%) — **the real
  answer**: test actions in this setup do show real, substantial remote cache hits under the exact
  same correct configuration as `BZ-G01`. No `expectations` are set in the catalog for this
  scenario; it exists to observe, not to pass/fail — this number is the observation.

## Why it's marked `[VERIFY]`
Test actions have historically been reported inconsistently across different Bazel/CI setups as
less reliably remote-cacheable than ordinary build actions (test result caching has its own
separate semantics — `--cache_test_results` — distinct from action output caching). Rather than
assume either way, this scenario exists purely to capture this repo's own real, direct observation.

## Seen in the wild
Whether `bazel test` benefits from remote caching the same way `bazel build` does is a recurring,
inconsistently-answered question across teams adopting Bazel — recording a real, concrete
observation here is more useful than repeating an unverified claim either way.

## References
- `docs/PROJECT_SPEC.md` §6.5
- `scenarios/catalog.yml` (`BZ-B06`)
