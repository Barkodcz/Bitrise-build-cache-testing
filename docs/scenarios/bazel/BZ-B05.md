---
id: BZ-B05
verdict: bad
stack: bazel
fix_ref: BZ-G01
tags: [too-broad-cache-path]
---
# BZ-B05 — Output base key-cached on top

**In one sentence:** `~/.cache/bazel` (Bazel's local output base / disk cache) is wrapped in a
key-based `restore-cache`/`save-cache` pair, layered redundantly on top of Build Cache for Bazel —
a large, slow archive restore/save that duplicates what the remote cache already provides.

## What the configuration does
`.bitrise/workflows/bazel.yml` `bz-b05__1_seed` / `bz-b05__2_measure`:

```yaml
steps:
- bundle::bazel_build_cache: {}
- bundle::kb_restore:          # ← the defect
    inputs:
    - key: bazel-output-base-...
    - name: bazel-output-base
- bundle::bazel_build: { ... }
- bundle::kb_save:              # ← the defect
    inputs:
    - key: bazel-output-base-...
    - paths: ~/.cache/bazel
    - name: bazel-output-base
```

Compare with `BZ-G01`: identical `bundle::bazel_build_cache` activation and build command — the
only difference visible in the generated YAML is the extra `kb_restore`/`kb_save` pair wrapping
`~/.cache/bazel`.

## What you see
- Log evidence (real, build 41): `13 processes: 30 action cache hit, 5 internal, 8 linux-sandbox.`
  — note **"action cache hit"**, not "remote cache hit".
- Metrics: `key_based.saved == true`; `remote_cache.engaged == false` (`bazel.remote_cache_hit` is
  `null`) — this is the strongest possible real confirmation of the scenario's own point: Bazel
  satisfied 30 of its actions from its own **local** action cache (restored from the `~/.cache/bazel`
  key-based cache) without ever consulting the remote Build Cache for them. Layering a local cache
  on top of a remote one doesn't just waste archive restore/save time — it can make the remote
  cache go completely unused.

## Why it happens
Bazel's local output base holds a disk cache, the action graph, and various local bookkeeping —
it's local, ephemeral, machine-scoped state, not something meant to be portable between fresh VMs.
Once a remote Build Cache is active, Bazel queries it directly for action outputs; key-caching the
entire output base on top doesn't make the remote cache faster, it just adds a large, slow local
archive restore/save around every build, duplicating work the remote cache is already doing.

## How to fix it
```diff
 steps:
 - bundle::bazel_build_cache: {}
-- bundle::kb_restore: { ... }
 - bundle::bazel_build: { ... }
-- bundle::kb_save: { ... }
```
→ `BZ-G01` (no key-based cache at all — just the remote Build Cache activation).

## How to confirm the fix
Total workflow time drops by roughly the archive restore+save time once the redundant key-based
cache is removed, with no change in `remote_cache.engaged`/`bazel.remote_cache_hit`.

## Seen in the wild
Same architectural mistake as `FL-B01` (layering a local key-based cache on top of a remote Build
Cache instead of relying on the remote one alone) — Bazel's especially large local output base just
makes the wasted cost more visible than most other stacks.

## References
- `docs/PROJECT_SPEC.md` §6.5, §3.9
- `scenarios/catalog.yml` (`BZ-B05`)
