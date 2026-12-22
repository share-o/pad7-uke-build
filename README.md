# pad7-uke-build

Automation for building the UniXNU iPadOS 27.0.1 (24A446) boot images for the
Xiaomi Pad 7 (uke): `.github/workflows/build-uke.yml` runs on a macOS runner,
assembles `boot.img` and `vendor_boot.img`, and publishes them as the short-lived
artifact `uke-image-<run id>`.

- Sources are pinned checkouts of public repositories (`UniXNU/UniXNU`,
  `NSR-XINE/UniXNU-uke`, `Allenwdk/uefi-uke`).
- Device-specific inputs (firmware cache, trust cache bundle, stock
  `vendor_boot` base, prebuilt UEFI firmware volume) are stored encrypted in
  `inputs/private-inputs.tar.gz.enc` and decrypted only inside the runner.
- The owner Data seed and the signed root policies are generated on the runner
  from the public 24A446 IPSW; no seed is stored here.
