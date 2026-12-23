#!/usr/bin/env python3
"""Patch bootimg.py so fdtput -c recurses through missing parent nodes.

board.toml [[bootimg.dtb_node]] adds /reserved-memory/splash_region, but the
ADT generator (make-uke-adt.py) emits reserved regions as top-level nodes
(gmu-memory, pram, ...) and never creates a /reserved-memory parent. A bare
`fdtput -c <file> /reserved-memory/splash_region` then fails with
FDT_ERR_NOTFOUND because fdtput -c does not create missing parents.

`fdtput -c -p` (auto-path) creates every missing node along the path, which is
exactly the semantics the board expects. This patch adds -p to the -c
invocation only; property writes are unchanged.
"""
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        print('usage: patch_fdtput_autopath.py <bootimg.py>', file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    text = path.read_text(encoding='utf-8')

    old = "run([fdtput, '-c', work, node['path']], capture=True)"
    new = "run([fdtput, '-c', '-p', work, node['path']], capture=True)"
    if old not in text:
        print(f'patch_fdtput_autopath: anchor not found in {path}; already patched or upstream changed', file=sys.stderr)
        return 3
    if new in text:
        print('patch_fdtput_autopath: already patched')
        return 0
    path.write_text(text.replace(old, new), encoding='utf-8')
    print('patch_fdtput_autopath: fdtput -c -> -c -p (auto-path) applied')
    return 0


if __name__ == '__main__':
    sys.exit(main())
