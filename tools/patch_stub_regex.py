#!/usr/bin/env python3
"""Add the uke_platform_sleep_ready board hook to the RELEASE reference stub whitelist.

The core UniXNU build-fileset-release-reference.py (commit c0d82c0a, the CORE_SHA
pinned in build-uke.yml) stubs undefined weak symbols whose names match:

    native_[a-z0-9_]+ | boot_log_[a-z0-9_]+ | boot_cache_input_capture | uke_boot_stage(?:_bind|_unbind)?

This already covers uke_boot_stage_bind / uke_boot_stage_unbind, but it misses
uke_platform_sleep_ready -- the hook declared weak_import in
uke-sleep-readiness.patch and referenced through an authenticated pointer
(l_uke_platform_sleep_ready$auth_ptr$ia$...).  That single missing stub is what
makes the RELEASE/LTO link fail with:

    "_uke_platform_sleep_ready", referenced from:
        l_uke_platform_sleep_ready$auth_ptr$ia$42271 in IOPMrootDomain.cpo
    ld: symbol(s) not found for architecture arm64e.kernel

This script inserts uke_platform_sleep_ready into the whitelist regex.  The
comparison kernel never runs; only its symbol layout matters to prelink.
"""
import sys

# Exact single-line anchor present in c0d82c0a's build-fileset-release-reference.py.
ANCHOR = (
    "stub_names = sorted(set(re.findall(r'^\\s+\"(_(?:native_[a-z0-9_]+|"
    "boot_log_[a-z0-9_]+|boot_cache_input_capture|uke_boot_stage(?:_bind|_unbind)?))\"', "
    "build_log, re.M)))"
)

# Same line with uke_platform_sleep_ready added to the alternation.
REPLACEMENT = (
    "stub_names = sorted(set(re.findall(r'^\\s+\"(_(?:native_[a-z0-9_]+|"
    "boot_log_[a-z0-9_]+|boot_cache_input_capture|uke_boot_stage(?:_bind|_unbind)?|"
    "uke_platform_sleep_ready))\"', build_log, re.M)))"
)


def main() -> int:
    if len(sys.argv) != 2:
        print('usage: patch_stub_regex.py <build-fileset-release-reference.py>', file=sys.stderr)
        return 2
    path = sys.argv[1]
    with open(path, 'r', encoding='utf-8') as stream:
        text = stream.read()

    if ANCHOR in text:
        text = text.replace(ANCHOR, REPLACEMENT)
        with open(path, 'w', encoding='utf-8') as stream:
            stream.write(text)
        print('patched stub regex: added uke_platform_sleep_ready')
        return 0

    if 'uke_platform_sleep_ready' in text:
        print('stub regex already covers uke_platform_sleep_ready')
        return 0

    print('WARNING: stub regex anchor not found in', path, file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
