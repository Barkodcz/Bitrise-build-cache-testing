#!/usr/bin/env bash
# Passed via --workspace_status_command (spec §6.5 BZ-B02). STABLE_ keys don't bust the cache when
# they're unchanged (Bazel treats them as separate from the volatile status file); BUILD_TIMESTAMP
# is deliberately volatile -- it changes on every single invocation.
set -euo pipefail
echo "STABLE_SHOWCASE_PROJECT showcase_bazel"
echo "BUILD_TIMESTAMP $(date +%s)"
