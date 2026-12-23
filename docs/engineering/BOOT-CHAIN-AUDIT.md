# POCO F1 boot-chain audit — SynThink 6.18

Audit date: 2026-12-23
Target: Xiaomi POCO F1 / beryllium / SDM845
Status: evidence collection; no flashable package produced.

## Confirmed device layout

- Boot and DTBO are separate partitions.
- Boot partition was identified as `/dev/block/sde45`; DTBO as `/dev/block/sde37`.
- System and vendor are separate static partitions; no dynamic `super` partition was found.
- The known-good Android 13 boot image was previously supplied by the user and is the required reference. Do not substitute a generic SDM845 boot image or request a replacement unnecessarily.

## Confirmed build output

CI #99 (run `51211830423`) successfully builds and publishes:
- ARM64 `Image.gz`
- EBBG and Tianma DTBs as separate files
- final `.config`, `System.map`, and a SHA-256 manifest

The final config enables `CONFIG_ARM64`, `CONFIG_COMPAT`, `CONFIG_BLK_DEV_INITRD`, `CONFIG_OF` and `CONFIG_OF_FLATTREE`. Kernel command line is empty and `CONFIG_ARM_APPENDED_DTB` is unset. The build artifact is not an Android boot image.

## Required facts before packaging

The following must be extracted from the actual known-good boot image and its matching device metadata; do not infer them from the SoC or from another phone:

- Android boot image header version and exact header fields.
- Page size, kernel/ramdisk/second-stage sizes and offsets, and whether the boot image embeds a DTB.
- Kernel compression/format expected by the bootloader.
- Existing ramdisk contents and required init/fstab/verity integration.
- Boot image command line and bootconfig, preserving required device-specific arguments.
- DTBO image metadata, board/revision entries and overlay selection behavior.
- AVB/vbmeta chain, rollback and signature policy; whether the target recovery/bootloader accepts an unsigned repack.
- Boot partition capacity and alignment constraints.

## Packaging safety rules

1. Never write the standalone `Image.gz` or either standalone DTB directly to the boot partition.
2. Do not append a DTB or choose a header version until the original image proves that layout.
3. Preserve the original ramdisk, command line, bootconfig and required header fields unless a measured incompatibility requires a documented change.
4. Do not rebuild or replace `dtbo.img` merely because two kernel DTBs exist. Determine the actual bootloader overlay flow first.
5. Keep the original known-good boot image as the rollback path.
6. A package may be labelled flashable only after it contains a correctly reconstructed boot image, passes structural inspection and is validated against the target recovery/partition layout. Successful CI compilation alone is not a boot test.

## Current checklist

- [x] Separate boot and DTBO partitions identified.
- [x] Static system/vendor partition layout identified; no dynamic super partition.
- [x] Clean Linux 6.18 ARM64 build and both panel DTBs produced by CI #99.
- [x] Artifact archive and all five payload hashes independently verified.
- [ ] Parse original boot image header and component offsets.
- [ ] Inspect original ramdisk, fstab and bootconfig/cmdline.
- [ ] Inspect original DTBO table and overlay compatibility/selection.
- [ ] Confirm AVB/vbmeta acceptance and boot partition size limits.
- [ ] Implement deterministic boot image reconstruction and structural verifier.
- [ ] Build recovery ZIP with safe backup/rollback behavior.
- [ ] Test boot, display and touch on the POCO F1.
