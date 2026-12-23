#!/usr/bin/env python3
"""Inject XNU_KERNEL_CHAINED_FIXUPS=1 into the RELEASE reference kernel build.

The uke board's defconfig sets CONFIG_XNU_KERNEL_CHAINED_FIXUPS=y
(UniXNU-uke/configs/uke_ipados27_defconfig). The main-kernel path
(build-xnu-4k-baseline.sh) turns that into the make variable
XNU_KERNEL_CHAINED_FIXUPS=1, so the native kernel carries chained fixups and
split-segment records.

The comparison/reference kernel (build-fileset-release-reference.py) builds its
own make command line and never forwards that variable, so it links with the
default XNU_KERNEL_CHAINED_FIXUPS=0. The differing symbol layout then fails the
nm -gUj export audit, dropping 67 "unavailable forced exports", which surfaces
downstream as prelink missing 38 (qualified baseline: 2 missing / 24 stubbed).

The qualified content-pinned reference (Actions 41449626495, SHA256 2f9eabe4...)
was built "RELEASE LTO ... with XNU_KERNEL_CHAINED_FIXUPS=1" (see
UniXNU/docs/.vitepress/device-records/uke-*.toml). This script adds the missing
make variable right after BUILD_LTO=... so the comparison kernel matches it.
Idempotent.
"""
import sys

ANCHOR = "f'BUILD_LTO={int(options.lto)}','BOUND_CHECKS=0','BUILD_WERROR=0','MAKEJOBS=-j8',"


def main() -> int:
    if len(sys.argv) != 2:
        print('usage: patch_chained_fixups.py <build-fileset-release-reference.py>', file=sys.stderr)
        return 2
    path = sys.argv[1]
    with open(path, 'r', encoding='utf-8') as stream:
        text = stream.read()

    if "XNU_KERNEL_CHAINED_FIXUPS=1" in text:
        print('build-fileset-release-reference.py already carries XNU_KERNEL_CHAINED_FIXUPS=1')
        return 0

    if ANCHOR not in text:
        print('WARNING: BUILD_LTO anchor not found in', path, file=sys.stderr)
        return 1

    patched = text.replace(
        ANCHOR,
        "f'BUILD_LTO={int(options.lto)}','XNU_KERNEL_CHAINED_FIXUPS=1','BOUND_CHECKS=0','BUILD_WERROR=0','MAKEJOBS=-j8',",
    )
    with open(path, 'w', encoding='utf-8') as stream:
        stream.write(patched)
    print('patched build-fileset-release-reference.py: XNU_KERNEL_CHAINED_FIXUPS=1 added to the reference make args')
    return 0


if __name__ == '__main__':
    sys.exit(main())
