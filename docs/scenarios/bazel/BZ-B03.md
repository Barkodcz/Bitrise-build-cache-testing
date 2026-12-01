---
id: BZ-B03
verdict: bad
stack: bazel
fix_ref: BZ-G01
tags: [volatile-input]
---
# BZ-B03 — Env leak into actions

**In one sentence:** `--action_env=BITRISE_BUILD_NUMBER` forwards a value that changes on every
single Bitrise build into **every** action's environment — and therefore its cache key — even
actions whose own command never references it.

## What the configuration does
`.bitrise/workflows/bazel.yml` `bz-b03__1_seed` / `bz-b03__2_measure`:

```yaml
steps:
- bundle::bazel_build:
    inputs:
    - command: build
    - targets: //...
    - flags: --config=ci --action_env=BITRISE_BUILD_NUMBER   # ← the defect
```

## What you see
- Log evidence (real, build 41): `bazel_parse: wrote .../bazel.json (processes=43, remote_cache_hit=15)`
  — **identical** to `BZ-G01`'s `15/43`. `BITRISE_BUILD_NUMBER:41` appears identically in both the
  seed and measure workflow logs.
- **Real finding: this scenario's intended symptom is invisible to this repo's seed-vs-measure-in-
  one-pipeline-run methodology.** Bitrise assigns one build number per *pipeline trigger*, shared by
  every workflow inside it — so seed and measure both saw `BITRISE_BUILD_NUMBER=41` here, meaning
  the "volatile" value this scenario forwards via `--action_env` was, in this comparison,
  completely constant. The defect is real and would show up comparing hit rates **across separate
  pipeline triggers** (different build numbers each time) — something this project's current
  per-scenario seed/measure report doesn't do. Documented honestly rather than claimed without
  evidence; see `docs/reference/verified-facts.md`.

## Why it happens
`--action_env=VAR` tells Bazel to forward the named environment variable's current value into
every action's sandboxed environment — and Bazel's action cache key includes the full action
environment, not just the files and flags an action's command happens to reference.
`BITRISE_BUILD_NUMBER` increments on every single Bitrise build, so every action's key changes
every build, regardless of whether that action's own `cmd` ever reads the variable.

## How to fix it
```diff
-flags: --config=ci --action_env=BITRISE_BUILD_NUMBER
+flags: --config=ci
```
→ `BZ-G01`. If build metadata like a build number genuinely needs to reach Bazel, use
`--repo_env` scoped to the one repository rule that needs it, or pass it only through
`--workspace_status_command` (stamping) applied to the one target that embeds it — not a blanket
`--action_env` across the whole invocation.

## How to confirm the fix
`bazel.remote_cache_hit` rises from seed to measure once the blanket `--action_env` is removed.

## Seen in the wild
A very easy mistake to make when plumbing CI metadata through to a build tool — reaching for
`--action_env` because "it's just one extra variable" busts the *entire* graph's cache, not just
the one target that might plausibly need that value.

## References
- `docs/PROJECT_SPEC.md` §6.5
- `scenarios/catalog.yml` (`BZ-B03`)
