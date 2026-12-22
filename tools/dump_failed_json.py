#!/usr/bin/env python3
"""Dump the prelink candidate's regression record (missing/stubbed) for diagnosis.

Reads <path> (kernel.failed.json or kernel.macho.json) and prints the
missing/stubbed symbol counts grouped by kext owner, plus any
native_original_branches. Used by build-uke.yml on prelink failure.
"""
import json
import sys


def main() -> int:
    if len(sys.argv) != 2:
        print('usage: dump_failed_json.py <kernel.failed.json>', file=sys.stderr)
        return 2
    with open(sys.argv[1], 'r', encoding='utf-8') as stream:
        record = json.load(stream)
    for kind in ('missing', 'stubbed'):
        print(f'--- {kind} ---')
        for owner, targets in record.get(kind, {}).items():
            for target, count in targets.items():
                print(f'  {owner}  {target}  -> {count} sites')
    print('--- native_original_branches ---')
    for entry in record.get('native_original_branches', []):
        print('  ', entry.get('symbol'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
