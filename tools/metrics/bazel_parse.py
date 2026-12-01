#!/usr/bin/env python3
"""tools/metrics/bazel_parse.py — extract Build Cache for Bazel signals from a raw bazel
build/test log (docs/reference/metrics-schema.json "bazel" object, spec §6.5/§8.2).

Bazel's own execution summary line looks like:
  INFO: 15 processes: 3 internal, 2 linux-sandbox, 10 remote cache hit.
The exact breakdown varies (local/sandboxed/remote-executed/cache-hit counts, and their labels,
differ by Bazel version and execution strategy) — this script is deliberately defensive: if the
summary line's format doesn't match, it writes every field `null` rather than fabricating numbers
(spec §8.3 "never fabricate").
"""
import argparse
import json
import os
import re

SUMMARY_RE = re.compile(r"INFO:\s*(\d+)\s*processes?:\s*(.+?)\.\s*$", re.MULTILINE)
COUNT_RE = re.compile(r"(\d+)\s+([a-zA-Z][a-zA-Z0-9_ \-]*)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-log", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    result = {"processes": None, "remote_cache_hit": None, "local": None, "remote": None}

    if args.raw_log and os.path.exists(args.raw_log):
        with open(args.raw_log, errors="ignore") as f:
            text = f.read()
        matches = SUMMARY_RE.findall(text)
        if matches:
            # The LAST summary line in the log is the final one for this invocation (bazel build
            # followed by bazel test in the same log would each print their own).
            total, breakdown = matches[-1]
            result["processes"] = int(total)
            for count, label in COUNT_RE.findall(breakdown):
                label = label.strip().lower()
                n = int(count)
                if "remote cache hit" in label:
                    result["remote_cache_hit"] = n
                elif label == "internal":
                    pass  # not a real action, doesn't count as local or remote
                elif "remote" in label:
                    result["remote"] = (result["remote"] or 0) + n
                else:
                    result["local"] = (result["local"] or 0) + n

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(result, f, indent=2)
    print(f"bazel_parse: wrote {args.out} (processes={result['processes']}, "
          f"remote_cache_hit={result['remote_cache_hit']})")


if __name__ == "__main__":
    main()
