---
id: BZ-B02
verdict: bad
stack: bazel
fix_ref: BZ-G01
tags: [volatile-input]
---
# BZ-B02 — Stamping everywhere

**In one sentence:** `--stamp` plus a `--workspace_status_command` that prints a changing
timestamp is applied across the build — including an ordinary binary (`//app:app_stamped`), not
just a single dedicated release target — so its link action misses on every build.

## What the configuration does
`.bitrise/workflows/bazel.yml` `bz-b02__1_seed` / `bz-b02__2_measure`:

```yaml
steps:
- bundle::bazel_build:
    inputs:
    - command: build
    - targets: //...
    - flags: --config=ci --stamp --workspace_status_command=tools/workspace_status.sh   # ← the defect
```

`projects/bazel/tools/workspace_status.sh` prints one stable key (`STABLE_SHOWCASE_PROJECT`) and
one deliberately volatile key (`BUILD_TIMESTAMP $(date +%s)`). `//app:app_stamped` declares
`stamp = 1` explicitly; `//app:app` (stamp left at Bazel's default) also picks up stamping once
`--stamp` is passed under `--compilation_mode=opt` (`--config=ci`'s own setting) — both targets'
link actions become volatile, not just the one meant to carry build metadata.

## What you see
- Log evidence (real, build 41): `bazel_parse: wrote .../bazel.json (processes=43, remote_cache_hit=15)`
  — **identical** to `BZ-G01`'s `15/43` aggregate.
- Metrics: the aggregate `bazel.remote_cache_hit` doesn't move at all relative to the baseline —
  `--stamp` only affects the link actions for `:app`/`:app_stamped`, a tiny fraction (1-2 actions)
  of the 43 total. This is the real, honest finding: a narrow stamping mistake like this one is
  **invisible in an aggregate process-count metric** — it only shows up by inspecting the specific
  stamped targets' link actions directly, not by watching the overall hit-rate number.

## Why this scenario's symptom isn't visible in the numbers above
The catalog's hypothesis ("stamped link actions miss") is still true at the level of those
individual actions — it just doesn't move a 43-action aggregate enough to see. A real audit would
check `bazel build :app_stamped -s` (or equivalent per-target output) directly, rather than trust
an aggregate hit-rate summary, for exactly this reason.

## Why it happens
`BUILD_TIMESTAMP` changes every single invocation by design (that's what distinguishes it from a
`STABLE_` key). Any action that depends on it — every `stamp = 1` target's link step — gets a
different action key every time, regardless of whether the actual source code changed at all.
Applying `--stamp` broadly, instead of scoping it to the one release binary that genuinely needs an
embedded build timestamp, spreads this volatility across the graph.

## How to fix it
```diff
-flags: --config=ci --stamp --workspace_status_command=tools/workspace_status.sh
+flags: --config=ci
```
→ `BZ-G01` (no stamping at all in the baseline; in a real project, stamp *only* the dedicated
release binary target, keep everything else unstamped).

## How to confirm the fix
Link actions for previously-stamped targets start showing real remote cache hits once stamping is
removed or scoped down to just the targets that need it.

## Seen in the wild
The Bazel/C++ analogue of `AND-B03`/`IOS-B04`'s volatile-build-number mistake — any value that
changes every single build, baked into many targets instead of the one that actually needs it,
busts far more of the cache than necessary.

## References
- `docs/PROJECT_SPEC.md` §6.5
- `scenarios/catalog.yml` (`BZ-B02`)
