#!/usr/bin/env python3
"""Widen the RELEASE reference script's undefined-symbol stub whitelist.

The core UniXNU build-fileset-release-reference.py only stubs undefined weak
symbols whose names match a fixed prefix set (native_*, sheng_*, boot_log_*,
boot_progress_*, boot_cache_input_capture, cs_native4k_*).  uke board hooks
such as uke_platform_sleep_ready and uke_boot_stage_bind/unbind are provided by
the device package and are absent from the isolated RELEASE/LTO build, so the
final link fails with "symbol(s) not found for architecture arm64e.kernel".

This script rewrites the whitelist regex to match every linker-named undefined
symbol, mirroring UniXNU-uke/scripts/build-fileset-reference-27.py.  The
comparison kernel never runs; only its symbol layout matters to prelink.
"""
import sys

OLD = """    stub_names = sorted(set(re.findall(
        r'^\\s+"(_(?:native_[a-z0-9_]+|sheng_[a-z0-9_]+|boot_log_[a-z0-9_]+|boot_progress_[a-z0-9_]+|boot_cache_input_capture|cs_native4k_[a-z0-9_]+))"',
        build_log, re.M)))"""

NEW = """    stub_names = sorted(set(re.findall(
        r'^\\s+"(_[A-Za-z_][A-Za-z0-9_]*)"',
        build_log, re.M)))"""


def main() -> int:
    if len(sys.argv) != 2:
        print('usage: patch_stub_regex.py <build-fileset-release-reference.py>', file=sys.stderr)
        return 2
    path = sys.argv[1]
    with open(path, 'r', encoding='utf-8') as stream:
        text = stream.read()
    if OLD in text:
        text = text.replace(OLD, NEW)
        with open(path, 'w', encoding='utf-8') as stream:
            stream.write(text)
        print('patched stub regex in', path)
        return 0
    # Already patched (idempotent) or anchor moved: report but do not fail the build.
    if NEW in text:
        print('stub regex already widened in', path)
        return 0
    print('WARNING: stub regex anchor not found in', path, file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
