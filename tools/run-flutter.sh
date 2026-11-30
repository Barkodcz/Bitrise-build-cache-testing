#!/usr/bin/env bash
# tools/run-flutter.sh <flutter_version> [gradle_tasks]
#
# Installs (and caches locally, outside the key-based cache) the pinned Flutter SDK if not already
# present, runs `flutter pub get` (timed as dependency_install), then builds projects/flutter's
# Android debug APK via its own `android/gradlew` directly — not the `flutter build apk` wrapper —
# so the exact same showcase-metrics.init.gradle.kts init script used by the Android stack
# (spec §8.2) can be passed straight through. Flutter's android/ folder IS a real Gradle project
# under the hood, so Build Cache for Gradle engages through it exactly the same way AND-G01 does;
# no Flutter-specific Build Cache backend exists (spec §6.4).
set -euo pipefail

flutter_version="${1:?usage: run-flutter.sh <flutter_version> [gradle_tasks]}"
gradle_tasks="${2:-assembleDebug}"

toolchains_dir="$HOME/.flutter-toolchains"
flutter_dir="$toolchains_dir/flutter-${flutter_version}"

if [ ! -x "$flutter_dir/bin/flutter" ]; then
  mkdir -p "$toolchains_dir"
  os="$(uname -s)"
  if [ "$os" = "Darwin" ]; then
    arch="$(uname -m)"
    if [ "$arch" = "arm64" ]; then
      tarball="flutter_macos_arm64_${flutter_version}-stable.zip"
    else
      tarball="flutter_macos_${flutter_version}-stable.zip"
    fi
    url="https://storage.googleapis.com/flutter_infra_release/releases/stable/macos/${tarball}"
  else
    tarball="flutter_linux_${flutter_version}-stable.tar.xz"
    url="https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/${tarball}"
  fi
  curl -fsSL "$url" -o "/tmp/${tarball}"
  tmp_extract="$(mktemp -d)"
  case "$tarball" in
    *.zip) unzip -q "/tmp/${tarball}" -d "$tmp_extract" ;;
    *.tar.xz) tar -C "$tmp_extract" -xJf "/tmp/${tarball}" ;;
  esac
  mv "$tmp_extract/flutter" "$flutter_dir"
  rm -rf "/tmp/${tarball}" "$tmp_extract"
fi

export PATH="$flutter_dir/bin:$PATH"
export PUB_CACHE="$HOME/.pub-cache"

cd "$BITRISE_SOURCE_DIR/projects/flutter"
flutter config --no-analytics >/dev/null 2>&1 || true

: "${SHOWCASE_METRICS_DIR:?}"
: "${SHOWCASE_SCENARIO_ID:?}"
: "${SHOWCASE_PHASE:?}"
: "${SHOWCASE_NS:?SHOWCASE_NS must be exported by tools/namespace.sh first}"

log_dir="$SHOWCASE_METRICS_DIR/.fragments/${SHOWCASE_SCENARIO_ID}__${SHOWCASE_PHASE}"
mkdir -p "$log_dir"

"$BITRISE_SOURCE_DIR"/tools/metrics/timing.sh start dependency_install
flutter pub get
"$BITRISE_SOURCE_DIR"/tools/metrics/timing.sh stop dependency_install

cd android
"$BITRISE_SOURCE_DIR"/tools/metrics/timing.sh start build_step
# shellcheck disable=SC2086
./gradlew $gradle_tasks \
  --console=plain \
  --init-script "$BITRISE_SOURCE_DIR/tools/metrics/gradle/showcase-metrics.init.gradle.kts" \
  -PshowcaseNs="$SHOWCASE_NS" \
  -Dorg.gradle.internal.showcase.ns="$SHOWCASE_NS" \
  2>&1 | tee "$log_dir/gradle-build.log"
"$BITRISE_SOURCE_DIR"/tools/metrics/timing.sh stop build_step

from_cache_grep_count="$(grep -c 'FROM-CACHE' "$log_dir/gradle-build.log" || true)"
echo "showcase: grep cross-check FROM-CACHE lines = ${from_cache_grep_count}"
