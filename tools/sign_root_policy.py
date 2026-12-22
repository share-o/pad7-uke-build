#!/usr/bin/env python3
"""Sign one root window (OS or SystemOS) directly from its raw disk image.

Same cryptography as UniXNU-uke/scripts/make-root-policy-27.py, but reads the
decrypted raw image file instead of attaching it with hdiutil (the 24A446 OS
image is a raw APFS volume, so hdiutil reports no GUID partition scheme and the
upstream script stops with "Require one whole virtual media mapping").
Outputs manifest.header.bin (544-byte signed header), trusted-key.bin and
verification.json in --output, as expected by scripts/unixnu/root_policies.py.
"""
import argparse
import importlib.util
import json
import subprocess
import tomllib
import uuid
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--component', choices=('OS', 'SystemOS'), required=True)
ap.add_argument('--image', type=Path, required=True)
ap.add_argument('--profile', type=Path, required=True)
ap.add_argument('--verified-root', type=Path, required=True)
ap.add_argument('--output', type=Path, required=True)
ap.add_argument('--key-dir', type=Path, default=None,
                help='directory holding owner.pem / owner-public.pem (shared between OS and SystemOS)')
args = ap.parse_args()

profile = tomllib.loads(args.profile.read_text())
root = profile['root']
prefix = args.component.lower()
expected_uuid = uuid.UUID(root[prefix + '_volume_uuid'])
expected_digest = root[prefix + '_image_sha256']

out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
keys = (args.key_dir.resolve() if args.key_dir else out / 'host' / 'keys')
keys.mkdir(parents=True, exist_ok=True)
if not (keys / 'owner.pem').is_file():
    subprocess.run(['openssl', 'genrsa', '-out', str(keys / 'owner.pem'), '3072'], check=True)
    subprocess.run(['openssl', 'rsa', '-in', str(keys / 'owner.pem'), '-pubout',
                    '-out', str(keys / 'owner-public.pem')], check=True, capture_output=True)

spec = importlib.util.spec_from_file_location('verified_manifest', args.verified_root / 'tools' / 'manifest.py')
manifest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manifest)

image = args.image.resolve()
size = image.stat().st_size
with image.open('rb') as stream:
    record = manifest.make(stream, size, keys / 'owner.pem', keys / 'owner-public.pem', expected_uuid, 1, out)

assert record['image_sha256'] == expected_digest, (record['image_sha256'], expected_digest)
assert record['volume_uuid'] == str(expected_uuid).upper(), record['volume_uuid']
envelope = (out / 'manifest.bin').read_bytes()
assert len(envelope) == 544 + 32 * record['block_count'], len(envelope)
assert envelope[56:88].hex() == expected_digest
(out / 'manifest.header.bin').write_bytes(envelope[:544])

report = dict(
    image_bytes=size,
    blocks_verified=record['block_count'],
    image_sha256=record['image_sha256'],
    volume_uuid=record['volume_uuid'],
    generation=1,
    source_format='RAW',
    host_bus_protocol='raw image file',
    host_media_writable=False,
    trusted_key_sha256=record['trusted_key_sha256'],
    real_c_signature_and_block_verification=True,
    original_image_modified=False,
    host_only=True,
    boot_root_authenticated=False,
    qemu_tested=False,
    hardware_tested=False,
    os_profile=profile['os']['name'],
    component=args.component,
    signature_algorithm=record['signature_algorithm'],
    signature_verified_by_openssl=True,
)
(out / 'verification.json').write_text(json.dumps(report, indent=2) + '\n')
# Keep the complete manifest (manifest.bin = 544-byte header + RSA signature + block hash
# table) and the other manifest.make outputs in place: build-sheng-source-storage.py requires
# manifest.bin to exist (it still prefers the 544-byte manifest.header.bin for bundling) and
# upstream policy directories ship manifest.bin, header.bin and signature.bin too.
print(f"PASS: {profile['os']['name']} {args.component} policy, {record['block_count']} blocks, "
      f"uuid {expected_uuid}, image {expected_digest}")
