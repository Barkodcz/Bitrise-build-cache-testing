---
id: BZ-B01
verdict: bad
stack: bazel
fix_ref: BZ-G01
tags: [non-hermetic]
---
# BZ-B01 — Non-hermetic genrule

**In one sentence:** The root genrule `//core:gen_marker`'s command embeds `date +%s` (selected via
`--define=showcase_nonhermetic_genrule=true`), so its output — and the action key of every target
that depends on it, directly or transitively — changes on every single build.

## What the configuration does
`.bitrise/workflows/bazel.yml` `bz-b01__1_seed` / `bz-b01__2_measure`:

```yaml
steps:
- bundle::bazel_build_cache: {}
- bundle::bazel_build:
    inputs:
    - command: build
    - targets: //...
    - flags: --config=ci --define=showcase_nonhermetic_genrule=true   # ← the defect
```

`projects/bazel/core/BUILD.bazel` has ONE genrule (`//core:gen_marker`) producing `core/marker.h`,
whose `cmd` attribute itself is `select()`-driven on this `--define` flag: the default branch
(`echo '#define MARKER 1'`, `BZ-G01`'s dependency) is deterministic, the other
(`echo "#define MARKER $(date +%s)"`, this scenario's) is not. (An earlier draft of this scenario
used two separate genrule targets with different `select()`-chosen `deps` instead — that doesn't
work: two genrules both declaring the same output path is a real Bazel "conflicts with existing
generated file" error regardless of `select()`, confirmed on real infra — see
`docs/reference/verified-facts.md`.)

## What you see
- Log evidence: `> _To be captured from a real run._`
- Metrics: `bazel.remote_cache_hit` expected near `0` relative to `bazel.processes` on both seed
  and measure — unlike every other `BZ-B*` scenario, this one should show **no improvement at all**
  between seed and measure, since the root genrule's output is different on literally every
  invocation, seed included.

## Why it happens
Bazel's action cache key includes the hash of every input, including generated files. A genrule
that embeds `date +%s` produces a different output file every time it runs — so its own action key
differs every build, and because `//core` (and everything downstream: `//leaf`, `//app`) depends on
that output, their keys differ too. Hermeticity has to hold all the way down the graph; one
non-deterministic leaf at the root is enough to defeat caching for the whole tree built on top of
it.

## How to fix it
```diff
-flags: --config=ci --define=showcase_nonhermetic_genrule=true
+flags: --config=ci
```
→ `BZ-G01` (the default `select()` branch picks the hermetic genrule).

## How to confirm the fix
`bazel.remote_cache_hit` rises from seed to measure once the dependency is swapped back to the
deterministic genrule.

## Seen in the wild
The single most impactful hermeticity mistake possible in a Bazel graph — a timestamp, a random
UUID, or an unsorted directory listing anywhere near the root of the dependency graph can silently
defeat remote caching for an entire monorepo, while every other target still "looks" correctly
configured.

## References
- `docs/PROJECT_SPEC.md` §6.5
- `scenarios/catalog.yml` (`BZ-B01`)
