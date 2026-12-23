#!/usr/bin/env python3
"""Replace the comparison-kernel "remove unavailable forced exports" pass with a
stub pass.

The core UniXNU build-fileset-release-reference.py (commit c0d82c0a) removes
Private.arm64.exports entries whose symbols the freshly built objects cannot
provide, then links again. That deletes 67 Apple-private IOMMU/DART symbols
(pmap_iommu_*, sptm_gen3dart_*, t*00dart_*, IOUnifiedAddressTranslator, ...)
from the comparison kernel, shifting the layout of every later symbol and
turning prelink's order anchoring into missing 38 (qualified baseline 2).

The qualified reference keeps those symbols as real addresses; the comparison
kernel only needs to expose them at a stable layout so emit_prelink can anchor.
Stub them as 8-byte data words instead of deleting them, so the layout is
preserved and prelink matches the original kernelcache.

Idempotent: re-running reports the patch is already applied.
"""
import sys

# The removal pass writes this exact block. Anchor on it.
ANCHOR_START = "    # Forced exports the built objects cannot provide: remove them from this private copy and link again\n"
ANCHOR_END = "    print('removed', len(removed), 'unavailable forced exports; linking again')\n"

NEW_BLOCK = (
    "    # Forced exports the built objects cannot provide: stub them as 8-byte data words instead of\n"
    "    # removing them. Deleting them shifts the layout of every later symbol and breaks the prelink\n"
    "    # order anchor (missing 38 vs qualified baseline 2). A data-word stub keeps the symbol present\n"
    "    # at a stable layout; this comparison kernel never runs, only its layout is read.\n"
    "    objects = linked_objects(output / f'{mode}-obj/RELEASE_ARM64_BCM2837', options.lto)\n"
    "    objects += list(map(str, archives + forced))\n"
    "    names = set()\n"
    "    for i in range(0, len(objects), 100):\n"
    "        listed = subprocess.run(['xcrun', 'nm', '-gUj', *objects[i:i + 100]], capture_output=True, text=True, check=True)\n"
    "        names.update(symbol for symbol in listed.stdout.splitlines() if symbol.startswith('_') and ' ' not in symbol)\n"
    "    removed = []\n"
    "    for filename in ('Private.exports', 'Private.arm64.exports'):\n"
    "        path = output / 'source/config' / filename\n"
    "        lines = path.read_text().splitlines(keepends=True)\n"
    "        rejected = {line.strip() for line in lines\n"
    "                    if line.strip().startswith('_') and ':' not in line and not any(fnmatch.fnmatchcase(n, line.strip()) for n in names)}\n"
    "        removed.extend(sorted(rejected))\n"
    "    import json as _json\n"
    "    record = output / 'omitted-unavailable-forced-exports.json'\n"
    "    previous = _json.loads(record.read_text()) if record.exists() else []\n"
    "    record.write_text(_json.dumps(sorted(set(previous + removed)), indent=2) + chr(10))\n"
    "    # Stub the unavailable exports as data words and link again with them force-loaded.\n"
    "    if removed:/n"
    "        stubs = output / 'native-stubs.c'\n"
    "        existing = stubs.read_text() if stubs.is_file() else ''\n"
    "        extra = ''.join(f'long {name[1:]};\\n' for name in removed if f'long {name[1:]}' not in existing)\n"
    "        if extra:/n"
    "            stubs.write_text(existing + extra)\n"
    "            iphoneos = subprocess.check_output(['xcrun', '--sdk', 'iphoneos', '--show-sdk-path'], text=True).strip()\n"
    "            subprocess.run(['xcrun', 'clang', '-arch', 'arm64e', '-mkernel', '-isysroot', iphoneos, '-c',\n"
    "                            '-o', str(output / 'native-stubs.o'), str(stubs)], check=True)\n"
    "            at = next((i for i, a in enumerate(args) if a.startswith('LD_KERNEL_ARCHIVES=')), None)\n"
    "            if at is not None and f'-Wl,-force_load,{output}/native-stubs.o' not in args[at]:\n"
    "                args[at] += f' -Wl,-force_load,{output}/native-stubs.o'\n"
    "    print('stubbed', len(removed), 'unavailable forced exports; linking again')\n"
)


def main() -> int:
    if len(sys.argv) != 2:
        print('usage: patch_no_remove.py <build-fileset-release-reference.py>', file=sys.stderr)
        return 2
    path = sys.argv[1]
    with open(path, 'r', encoding='utf-8') as stream:
        text = stream.read()

    if "stubbed', len(removed), 'unavailable forced exports" in text:
        print('build-fileset-release-reference.py already stubs unavailable forced exports')
        return 0

    start = text.find(ANCHOR_START)
    if start == -1:
        print('WARNING: removal-pass anchor not found in', path, file=sys.stderr)
        return 1
    end = text.find(ANCHOR_END, start)
    if end == -1:
        print('WARNING: removal-pass tail anchor not found in', path, file=sys.stderr)
        return 1
    end += len(ANCHOR_END)

    text = text[:start] + NEW_BLOCK + text[end:]
    with open(path, 'w', encoding='utf-8') as stream:
        stream.write(text)
    print('patched build-fileset-release-reference.py: removed-pass -> data-word stub pass')
    return 0


if __name__ == '__main__':
    sys.exit(main())
