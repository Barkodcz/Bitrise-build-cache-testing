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
- Log evidence: `> _To be captured from a real run._`
- Metrics: `bazel.remote_cache_hit` expected at or near `0` relative to `bazel.processes` on
  **every** build, seed included — every single action's key is affected, not just a subset.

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
