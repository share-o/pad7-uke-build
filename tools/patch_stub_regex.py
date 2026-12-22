#!/usr/bin/env python3
"""Widen the RELEASE reference kernel's stub regex to match every linker-named
undefined symbol.

The core UniXNU build-fileset-release-reference.py (commit c0d82c0a, the
CORE_SHA pinned in build-uke.yml) stubs undefined weak symbols with a
whitelist regex:

    native_* | boot_log_* | boot_cache_input_capture | uke_boot_stage(?:_bind|_unbind)?

The uke board's `uke-sleep-readiness.patch` also references
`uke_platform_sleep_ready` (a package hook provided by UkeSleep.cpp), which the
whitelist misses, so the reference link fails with an undefined symbol.

Upstream UniXNU already widened this exact regex to match any linker-named
undefined symbol (see UniXNU/UniXNU commit 6281515, where the pattern is
`(_[A-Za-z_][A-Za-z0-9_]*)`). This script applies the same widening to the
pinned c0d82c0a copy, keeping the `long <name>;` data-word stub unchanged --
the upstream and the qualified baseline both stub as data words, and the
comparison kernel never runs (only its layout is read).

It is idempotent: re-running reports the patch is already present.
"""
import sys

# --- The single-line regex anchor in c0d82c0a, and its widened form. ---
REGEX_OLD = (
    "stub_names = sorted(set(re.findall(r'^\\s+\"(_(?:native_[a-z0-9_]+|"
    "boot_log_[a-z0-9_]+|boot_cache_input_capture|uke_boot_stage(?:_bind|_unbind)?))\"', "
    "build_log, re.M)))"
)
REGEX_NEW = (
    "stub_names = sorted(set(re.findall(r'^\\s+\"(_[A-Za-z_][A-Za-z0-9_]*)\"', "
    "build_log, re.M)))"
)


def main() -> int:
    if len(sys.argv) != 2:
        print('usage: patch_stub_regex.py <build-fileset-release-reference.py>', file=sys.stderr)
        return 2
    path = sys.argv[1]
    with open(path, 'r', encoding='utf-8') as stream:
        text = stream.read()

    if REGEX_OLD in text:
        with open(path, 'w', encoding='utf-8') as stream:
            stream.write(text.replace(REGEX_OLD, REGEX_NEW))
        print('patched build-fileset-release-reference.py: regex -> generic stub match')
        return 0

    if 'uke_platform_sleep_ready' in text or REGEX_NEW in text:
        print('build-fileset-release-reference.py stub regex already widened')
        return 0

    print('WARNING: stub regex anchor not found in', path, file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
