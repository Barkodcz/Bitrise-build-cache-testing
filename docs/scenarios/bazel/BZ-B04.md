---
id: BZ-B04
verdict: bad
stack: bazel
fix_ref: BZ-G01
tags: [key-mismatch]
---
# BZ-B04 — Writer/reader flag drift

**In one sentence:** Seed builds with `--config=ci` (`-c opt`), measure builds with Bazel's default
`fastbuild` compilation mode — every action's key (which includes compilation flags) differs
between the two, so nothing restores.

## What the configuration does
`.bitrise/workflows/bazel.yml` `bz-b04__1_seed` / `bz-b04__2_measure`:

```yaml
# seed
- bundle::bazel_build:
    inputs:
    - flags: --config=ci
# measure
- bundle::bazel_build:
    inputs:
    - flags: ''   # ← the defect: no --config=ci at all
```

## What you see
- Log evidence (real, build 41): seed `bazel_parse: wrote .../bazel.json (processes=43, remote_cache_hit=18)`,
  measure `bazel_parse: wrote .../bazel.json (processes=39, remote_cache_hit=13)`.
- Metrics: a real drop in both hit count (`18` → `13`) and total action count (`43` → `39`, fewer
  actions exist under `fastbuild` than under `-c opt`) — a genuine, measurable regression, though
  not all the way to `0`: like `BZ-B01`, `//javalib`'s Java targets aren't affected by a C++-only
  compilation-mode flag, diluting the aggregate. The real, sharper signal is in the C++-specific
  actions, which lose essentially all their hits moving from `-c opt` to `fastbuild`.

## Why it happens
Bazel's action cache key includes the active compilation flags (compilation mode, `--copt`, etc.) —
builds under different flags are, correctly, treated as different builds with different cache
entries. If the workflow(s) that write to the cache and the workflow(s) that read from it don't
agree on which flags to pass, they're effectively writing to and reading from two disjoint key
spaces, and no amount of caching infrastructure can bridge that gap.

## How to fix it
```diff
 # measure
 - bundle::bazel_build:
     inputs:
-    - flags: ''
+    - flags: --config=ci
```
→ `BZ-G01` (same flags on both sides, defined once in `.bazelrc`'s `--config=ci`, not repeated
ad-hoc per workflow).

## How to confirm the fix
`bazel.remote_cache_hit` rises on the measure build once both phases share the exact same flags.

## Seen in the wild
The Bazel equivalent of a restore/save key-template mismatch (`NODE-B01`'s lesson) — here the "key"
is implicit, baked into every single action by whichever compilation flags happen to be active that
build, which makes it easy to drift apart across different workflows/pipelines without anyone
noticing until cache hit rates mysteriously drop.

## References
- `docs/PROJECT_SPEC.md` §6.5
- `scenarios/catalog.yml` (`BZ-B04`)
