# projects/bazel

Real, hand-written bzlmod Bazel workspace (Bazel 9.3.3, `rules_cc` + `rules_java`) used by the
Bazel scenarios (`scenarios/catalog.yml` `BZ-*`). Small-but-real, same precedent as
`projects/android`/`projects/flutter` — see `docs/reference/oss-projects.md` for the researched
upgrade candidate (protobuf) for a future, bigger-scale pass.

- `core/` — a `cc_library` depending on a generated header (`marker.h`) produced by one genrule
  (`gen_marker`) whose **command** (not its output path or deps) is `select()`-driven on
  `--define=showcase_nonhermetic_genrule=true`: the default branch is deterministic (`BZ-G01`'s
  dependency), the other embeds `date +%s` on every invocation (`BZ-B01`'s). Two separate genrules
  both declaring the same output path is a real Bazel error regardless of `select()` — confirmed
  the hard way on real infra (build 37) before switching to a single genrule with `select()` on
  `cmd` — see `docs/reference/verified-facts.md`.
- `leaf/` — depends on `core`; `leaf/leaf.cc`'s `leaf_value()` string is mutated by
  `tools/simulate-change.sh bazel leaf`.
- `app/` — `cc_binary` (`:app`, `:app_stamped` for `BZ-B02`'s "stamping everywhere") + `cc_test`.
- `javalib/` — a small `java_library` + `java_test`, for the cross-language mix spec §6.5 asks for.
- `//:fast_tests` — a `test_suite` aggregating `app_test` + `javalib_test` (matches the exact
  target name spec §6.5 uses: `bazel test //:fast_tests`).
- `tools/workspace_status.sh` — passed via `--workspace_status_command` for `BZ-B02`: prints one
  `STABLE_` key (unchanging) and one deliberately volatile `BUILD_TIMESTAMP` key.

## Verification note

Compilation itself was **not** verified locally in this pass — this machine's Xcode/Bazel 9.3.3
combination hits an unrelated, environment-wide `absolute path inclusion(s) found ... SDKSettings
.json` error on *any* `cc_library` (confirmed with a trivial 2-line reproduction outside this
project), independent of anything in this BUILD graph. The dependency graph itself — `select()`
resolution for the hermetic/non-hermetic genrule swap, `--stamp`/`--workspace_status_command`,
`--action_env`, `--config=ci` vs. no config, and the `java_test` `main_class` requirement (Bazel
9.x's `rules_java` needs it explicit when sources don't live under a conventional `java/`/`src/`
root) — was verified via `bazel query`/`cquery` across every flag combination the scenarios use.
Real compilation is verified by this stack's first real Bitrise run (Linux, standard toolchain, no
Apple SDK module quirk) — see `docs/reference/verified-facts.md`.
