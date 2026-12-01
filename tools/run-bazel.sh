#!/usr/bin/env bash
# tools/run-bazel.sh <command> <targets> [extra_flags...]
#
# Installs (and caches locally, outside the key-based cache) the pinned Bazelisk launcher if not
# already present, then runs `bazel <command> <targets> <extra_flags>` against projects/bazel,
# timed as build_step. Bazelisk itself reads projects/bazel/.bazelversion and downloads the exact
# pinned Bazel release the first time it's needed — same "pin a real, specific version from
# scratch" pattern as tools/run-go.sh/tools/run-rust.sh.
set -euo pipefail

command="${1:?usage: run-bazel.sh <command> <targets> [extra_flags...]}"
targets="${2:?usage: run-bazel.sh <command> <targets> [extra_flags...]}"
shift 2
extra_flags=("$@")

bazelisk_version="v1.31.0"
toolchains_dir="$HOME/.bazel-toolchains"
bazelisk_bin="$toolchains_dir/bazelisk-${bazelisk_version}"

if [ ! -x "$bazelisk_bin" ]; then
  mkdir -p "$toolchains_dir"
  os="$(uname -s)"
  arch="$(uname -m)"
  case "$os" in
    Darwin) os_part="darwin" ;;
    *) os_part="linux" ;;
  esac
  case "$arch" in
    arm64|aarch64) arch_part="arm64" ;;
    *) arch_part="amd64" ;;
  esac
  url="https://github.com/bazelbuild/bazelisk/releases/download/${bazelisk_version}/bazelisk-${os_part}-${arch_part}"
  curl -fsSL --retry 5 --retry-delay 2 --retry-all-errors "$url" -o "$bazelisk_bin"
  chmod +x "$bazelisk_bin"
fi

cd "$BITRISE_SOURCE_DIR/projects/bazel"

: "${SHOWCASE_METRICS_DIR:?}"
: "${SHOWCASE_SCENARIO_ID:?}"
: "${SHOWCASE_PHASE:?}"

log_dir="$SHOWCASE_METRICS_DIR/.fragments/${SHOWCASE_SCENARIO_ID}__${SHOWCASE_PHASE}"
mkdir -p "$log_dir"

"$BITRISE_SOURCE_DIR"/tools/metrics/timing.sh start build_step
# shellcheck disable=SC2086
"$bazelisk_bin" "$command" $targets "${extra_flags[@]}" 2>&1 | tee -a "$log_dir/bazel-build.log"
"$BITRISE_SOURCE_DIR"/tools/metrics/timing.sh stop build_step
