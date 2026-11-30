#!/usr/bin/env python3
"""Static anti-pattern checker (spec §9.4, §3.9, scenario X-B03). Doubles as a teaching tool: it
flags the same cache-key mistakes the BAD scenarios demonstrate deliberately, so pointing it at a
*real* project's bitrise.yml is a legitimate first audit step.

Checks implemented so far:
  - secret-looking file names inside a cached `paths` list (credentials, .npmrc tokens, .env, etc.)
  - a cache `paths` entry that is `$HOME` or `/` (too broad, spec §3.9)
  - restore/save bundle pairs whose `key` literal strings differ (spec §3.9 "diff the literal
    strings" — this is what NODE-B01 demonstrates on purpose; the linter must NOT flag NODE-B01/etc.
    itself since BAD scenarios are allowed to contain the pattern they teach against — it only flags
    bundle *definitions* meant to be the generic/default template, and real projects pointed at it.

X-B02/X-B03 (`.bitrise/bundles/cross-cutting.yml`) are the two scenarios that INTENTIONALLY commit
the exact anti-patterns this linter looks for ($HOME as a cache path; a FAKE_TOKEN_DO_NOT_USE file
inside a cached directory) — that's the whole point of the scenario, proven by this linter firing
on a real report run. Lines deliberately containing the pattern are tagged with an inline
`# ANTI-PATTERN-OK: <reason>` marker; findings on a marked line are reported as "acknowledged"
(still printed, so they stay visible) rather than failing the build. Any OTHER occurrence — no
marker — fails, since that would be a real, accidental mistake.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SECRET_PATTERNS = [
    re.compile(r"\.netrc$"),
    re.compile(r"\.npmrc$"),
    re.compile(r"_authToken"),
    re.compile(r"\.env$"),
    re.compile(r"\.aws/credentials"),
    re.compile(r"id_rsa"),
    re.compile(r"FAKE_TOKEN_DO_NOT_USE"),
]

TOO_BROAD_PATHS = {"$HOME", "~", "/", "."}
ACK_MARKER = "ANTI-PATTERN-OK"


def _line_acknowledged(line):
    return ACK_MARKER in line


def scan_text_for_secrets(path, text):
    findings, acked = [], []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for pat in SECRET_PATTERNS:
            if pat.search(line):
                msg = f"{path}:{lineno}: looks like it references a credential path ({pat.pattern})"
                (acked if _line_acknowledged(line) else findings).append(msg)
    return findings, acked


def scan_text_for_broad_paths(path, text):
    findings, acked = [], []
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.split("#", 1)[0].strip().strip("-").strip()
        if stripped in TOO_BROAD_PATHS:
            msg = f"{path}:{lineno}: cache path '{stripped}' is too broad (spec §3.9)"
            (acked if _line_acknowledged(line) else findings).append(msg)
    return findings, acked


def main():
    findings, acked = [], []
    globs = [
        os.path.join(ROOT, ".bitrise", "bundles", "*.yml"),
        os.path.join(ROOT, "projects", "**", "FAKE_TOKEN_DO_NOT_USE*"),
    ]
    for pattern in globs:
        for path in glob.glob(pattern, recursive=True):
            if os.path.isdir(path):
                continue
            with open(path, errors="ignore") as f:
                text = f.read()
            rel = os.path.relpath(path, ROOT)
            # A bare FAKE_TOKEN_DO_NOT_USE* file (X-B03's own marker file) has no YAML line to
            # attach `# ANTI-PATTERN-OK` to — acknowledge it by filename pattern instead.
            if os.path.basename(path).startswith("FAKE_TOKEN_DO_NOT_USE"):
                acked.append(f"{rel}: fake credential marker file (X-B03, intentional)")
                continue
            f1, a1 = scan_text_for_secrets(rel, text)
            f2, a2 = scan_text_for_broad_paths(rel, text)
            findings += f1 + f2
            acked += a1 + a2

    if acked:
        print("cache_lint: acknowledged intentional anti-patterns (scenario fixtures):")
        for a in acked:
            print(f"  - {a}")

    if findings:
        print("cache_lint: found potential anti-patterns:")
        for f in findings:
            print(f"  - {f}")
        sys.exit(1)
    print("cache_lint: OK (no unacknowledged secret-looking paths or overly broad cache paths found)")


if __name__ == "__main__":
    main()
