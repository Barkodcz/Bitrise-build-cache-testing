# Bazel

Pipeline: `showcase-bazel`. Sample project: `projects/bazel` — a real, hand-written bzlmod
workspace (Bazel 9.3.3, `rules_cc` + `rules_java`), same "small but real" precedent as
`projects/android`/`projects/flutter`. `docs/reference/oss-projects.md` has protobuf researched as
the upgrade candidate for a future, bigger-scale pass.

- `core/` → `leaf/` → `app/` — a small C++ dependency chain, plus `javalib/` (Java) for the
  cross-language mix spec §6.5 asks for.
- `core/BUILD.bazel` has one genrule producing a generated header, whose **command** is swapped via
  `select()` on a `--define` flag: the default branch is deterministic (`BZ-G01`'s dependency), the
  other embeds `date +%s` (`BZ-B01`'s) — same shape, deliberately different hermeticity. (Two
  separate genrules sharing one output path, `select()`-chosen via `deps` instead, is a real Bazel
  error regardless of `select()` — confirmed on real infra, see `docs/reference/verified-facts.md`.)
- `//:fast_tests` — a `test_suite` aggregating the C++ and Java tests (matches spec's exact
  `bazel test //:fast_tests` target name).
- `tools/workspace_status.sh` — for `BZ-B02`'s stamping scenario.

## Scenarios implemented

| ID | Verdict | Title |
|---|---|---|
| [BZ-G01](../scenarios/bazel/BZ-G01.md) | ✅ good | Correct setup |
| [BZ-B01](../scenarios/bazel/BZ-B01.md) | ❌ bad | Non-hermetic genrule |
| [BZ-B02](../scenarios/bazel/BZ-B02.md) | ❌ bad | Stamping everywhere |
| [BZ-B03](../scenarios/bazel/BZ-B03.md) | ❌ bad | Env leak into actions |
| [BZ-B04](../scenarios/bazel/BZ-B04.md) | ❌ bad | Writer/reader flag drift |
| [BZ-B05](../scenarios/bazel/BZ-B05.md) | ❌ bad | Output base key-cached on top |
| [BZ-B06](../scenarios/bazel/BZ-B06.md) | ❌ bad (observational) | `bazel test` caching |

## Key mechanics

- **Hermeticity has to hold all the way down the graph** (`BZ-B01`): one non-deterministic action
  at the root invalidates everything built on top of it, every single time.
- **Stamp only what actually needs it** (`BZ-B02`): `--stamp` applied broadly spreads a volatile
  timestamp into every stamped target's action key, not just the one release binary that needs it.
- **Any `--action_env` value that varies busts the whole graph** (`BZ-B03`): Bazel's action key
  includes the full forwarded environment, regardless of whether a given action's command reads it.
- **Writers and readers must agree on build flags** (`BZ-B04`): compilation mode/flags are part of
  every action's key — drift between pipelines means disjoint key spaces, not stale hits.
- **Don't key-cache Bazel's own output base on top of a remote Build Cache** (`BZ-B05`): it's local,
  ephemeral, machine-scoped state — caching it is redundant with what the remote cache already does,
  and large/slow.

## Local verification note

Full C++ compilation was **not** verified locally in this pass — see `projects/bazel/README.md`:
this development machine's Xcode/Bazel 9.3.3 combination hits an unrelated, environment-wide
`absolute path inclusion(s) found ... SDKSettings.json` error on any `cc_library` at all, confirmed
independent of this project's own BUILD graph via a trivial reproduction. The dependency graph
itself (`select()` resolution, `--stamp`/`--action_env`/`--config=ci` combinations, and a real
Bazel 9.x `rules_java` `java_test` requirement — `main_class` must be explicit when sources don't
live under a conventional `java/`/`src/` root) was verified via `bazel query`/`cquery` across every
flag combination these scenarios use. Real compilation is verified by this stack's first real
Bitrise run (Linux, standard toolchain) — see `docs/reference/verified-facts.md`.
