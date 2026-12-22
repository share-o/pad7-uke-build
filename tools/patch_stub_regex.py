#!/usr/bin/env python3
"""Fix the RELEASE reference kernel for the uke board: stub the missing board
hooks as real functions instead of data words.

The core UniXNU build-fileset-release-reference.py (commit c0d82c0a, the
CORE_SHA pinned in build-uke.yml) stubs undefined weak symbols with:

    long <name>;      # a DATA word in __DATA

For most hooks (native_*, boot_log_*, boot_cache_input_capture) this is fine,
but the uke board hooks are C functions provided by the device package
(UkeSleep.cpp, UkeBootStages.cpp):

    bool  uke_platform_sleep_ready(void);      # stubbed as `int ... { return 0; }` -- -mkernel has no <stdbool.h>
    void  uke_boot_stage_bind(uintptr_t, unsigned, unsigned, unsigned, unsigned);
    void  uke_boot_stage_unbind(void);

Stubbing them as `long` data words drops them from the reference kernel's
*named_functions* set (fileset_match keys on function start addresses), which
shifts the reference function order and breaks `anchor_reference_order`'s gap
filling -- the symptom is a spurious prelink regression:

    unixnu: prelink regression: missing com.apple.driver.AppleInputDeviceSupport
            original 0xfffffe0007ed5408, 1 sites (allowed 0)

This script does two things to the pinned build-fileset-release-reference.py:
  1. adds uke_platform_sleep_ready to the stub whitelist regex; and
  2. replaces the `long <name>;` stub body with function definitions for the
     three uke_* hooks (empty bodies; the reference kernel never runs).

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
    "stub_names = sorted(set(re.findall(r'^\\s+\"(_(?:native_[a-z0-9_]+|"
    "boot_log_[a-z0-9_]+|boot_cache_input_capture|uke_boot_stage(?:_bind|_unbind)?|"
    "uke_platform_sleep_ready))\"', build_log, re.M)))"
)

# --- The single-line stub-body generator in c0d82c0a, and its function-aware form. ---
# Both anchors include the leading 8-space indent (inside `if stub_names:`) so the
# replacement keeps Python indentation intact.
BODY_OLD = (
    "        (output / 'native-stubs.c').write_text(''.join(f'long {name[1:]};\\n' for name in stub_names))"
    "   # the linker names carry the leading underscore"
)
BODY_NEW = (
    "        uke_signatures = {\n"
    "            '_uke_platform_sleep_ready': 'int uke_platform_sleep_ready(void) { return 0; }',\n"
    "            '_uke_boot_stage_bind': 'void uke_boot_stage_bind(uintptr_t, unsigned, unsigned, unsigned, unsigned) {}',\n"
    "            '_uke_boot_stage_unbind': 'void uke_boot_stage_unbind(void) {}',\n"
    "        }\n"
    "        stub_lines = ['#include <stdint.h>']\n"
    "        for name in stub_names:\n"
    "            stub_lines.append(uke_signatures.get(name, f'long {name[1:]};'))\n"
    "        (output / 'native-stubs.c').write_text('\\n'.join(stub_lines) + '\\n')"
)


def main() -> int:
    if len(sys.argv) != 2:
        print('usage: patch_stub_regex.py <build-fileset-release-reference.py>', file=sys.stderr)
        return 2
    path = sys.argv[1]
    with open(path, 'r', encoding='utf-8') as stream:
        text = stream.read()

    changed = []

    if REGEX_OLD in text:
        text = text.replace(REGEX_OLD, REGEX_NEW)
        changed.append('regex (+uke_platform_sleep_ready)')
    elif 'uke_platform_sleep_ready' in text:
        pass  # already widened

    if BODY_OLD in text:
        text = text.replace(BODY_OLD, BODY_NEW)
        changed.append('stub body (uke_* -> functions)')
    elif 'uke_signatures' in text:
        pass  # already function-aware

    if changed:
        with open(path, 'w', encoding='utf-8') as stream:
            stream.write(text)
        print('patched build-fileset-release-reference.py:', ', '.join(changed))
        return 0

    if 'uke_platform_sleep_ready' in text and 'uke_signatures' in text:
        print('build-fileset-release-reference.py already patched')
        return 0

    print('WARNING: patch anchors not found in', path, file=sys.stderr)
    print('regex_ok=%s body_ok=%s' % (REGEX_OLD in text, BODY_OLD in text), file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
