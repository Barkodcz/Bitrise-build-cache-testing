# Cross-cutting

Pipeline: `showcase-cross-cutting` (spec §6.12 suggests `showcase-key-based` or `smoke`; this repo
auto-derives pipeline names from the catalog's `stack:` value for every stack, so this one follows
that same convention instead — a documented, intentional naming deviation).

These three scenarios are generic, stack-agnostic anti-patterns — not tied to any particular
toolchain — so they reuse the already-implemented `projects/node` fixture instead of needing their
own. The point in each case is the *caching architecture mistake itself*, which can happen in any
stack's pipeline.

## Scenarios implemented

| ID | Verdict | Title |
|---|---|---|
| [X-B01](../scenarios/cross-cutting/X-B01.md) | ❌ bad | Cache step before `git-clone` |
| [X-B02](../scenarios/cross-cutting/X-B02.md) | ❌ bad | Too-broad path (`$HOME`) |
| [X-B03](../scenarios/cross-cutting/X-B03.md) | ❌ bad | Secret-looking file in a cached path |

No `X-G01` "correct setup" baseline exists for this stack — each of these three is simply never the
right way to configure a cache, independent of any other comparison.

## Key mechanics

- **Cache steps must run after checkout** (`X-B01`): a cache key template referencing a repo-local
  path evaluates against nothing if `restore-cache` runs before `git-clone` — and whatever gets
  restored lands somewhere checkout is about to overwrite anyway.
- **Cache only what the tool actually needs** (`X-B02`): `$HOME` (or any similarly broad path)
  drags in every other tool's cache/SDK/toolchain on the same stack image, not just the one
  dependency cache this step is meant to speed up.
- **Never let a credential end up inside a cached path** (`X-B03`): the risk isn't abstract — a
  static check (`tools/lint/cache_lint.py`) can and does catch this class of mistake automatically,
  which is exactly what this scenario demonstrates.

## `tools/lint/cache_lint.py`

Doubles as a teaching tool and a real audit utility: point it at any real project's Bitrise
bundles/workflows and it flags the same two classes of mistake `X-B02`/`X-B03` demonstrate
(secret-looking filenames inside a cached path; `$HOME`/`/`/`~` as a literal cache path) —
run via `make lint`. This repo's own intentional fixtures for those two scenarios are
pre-acknowledged (see the linter's own module docstring) so they don't fail `make lint`, while any
other, unacknowledged occurrence still does.
