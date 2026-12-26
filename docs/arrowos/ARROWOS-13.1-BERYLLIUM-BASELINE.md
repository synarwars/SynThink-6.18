# ArrowOS 13.1 Vanilla — Beryllium / SynThink 6.18

## Branch and scope

- Integration branch: `arrow-6.18`
- Kernel source: this repository's SynThink 6.18 tree.
- ROM family: ArrowOS Android 13.1 (Tiramisu), Vanilla (no GApps).
- Device: Xiaomi POCO F1 (`beryllium`).
- Recovery baseline: `twrp-beryllium-v3.7.0-A12-V2.img`.
- Preserve the existing non-dynamic partition layout. Do not introduce `super` or dynamic-partition metadata.

## Verified ArrowOS ROM reference

ArrowOS OTA metadata lists this exact Beryllium Vanilla package:

- File: `Arrow-v13.1-beryllium-UNOFFICIAL-20230602-VANILLA.zip`
- Build date: 2023-06-02
- Maintainer in OTA metadata: Sourav (resist15)
- SHA-256: `6ab89b8e6b39744859cd80e862f2ccd375e6f09b5230b983b9c9ee98906ef70a`
- OTA index: https://github.com/ArrowOS/arrow_ota/blob/master/arrow-13.1_vanilla_builds_unofficial.json

This is a historical prebuilt ROM reference, not proof that it can be combined safely with the current 6.18 kernel. The Android 13.0 official Beryllium Vanilla OTA entry is also recorded in the same ArrowOS OTA repository (2023-01-18). The 13.1 package is selected as the initial compatibility reference.

## ArrowOS source initialization

The upstream ArrowOS manifest documents Android 13.1 initialization as:

```sh
repo init -u https://github.com/ArrowOS/android_manifest.git -b df3205b97248c9b95e5c98d02655873e978d2679
```

The complete Android source is a multi-repository Repo checkout (many GB). `scripts/arrowos/sync-source.sh` initializes the exact manifest commit, applies `local_manifests/arrow-6.18.xml`, syncs the projects and writes a resolved `arrowos-manifest.lock.xml` into the ROM workspace. It must not be copied into this kernel Git repository as one giant commit.

## Exact recovery / partition contract

Based on the supplied recovery and fstab evidence:

| Mount point | Physical partition | Filesystem / role |
|---|---|---|
| `/` (system-as-root) | `system` (`/dev/block/sde48`) | ext4 |
| `/vendor` | `vendor` (`/dev/block/sde47`) | ext4 |
| `/system_ext` | `cust` (`/dev/block/sda18`) | ext4 |
| `/data` | `userdata` | user data |
| `/cache` | `cache` | cache |
| boot image | `boot` (`/dev/block/sde45` in supplied fstab) | boot |

- `cust` is the physical partition mounted at `/system_ext`; it is not a separate physical `system_ext` partition.
- No `super` partition was present in the supplied fstab. Do not convert this target to dynamic partitions.
- The recovery's own `recovery.fstab` did not declare a boot entry. Installer logic must resolve the boot partition safely from device/by-name metadata and validate it before writing; never blindly hardcode a path.
- Keep the kernel installer separate from the ROM installer. A combined flashable package must not overwrite vendor/system/cust with guessed images.

## Required integration gates (not yet passed)

1. Import or pin the exact ArrowOS 13.1 manifest revision and record it.
2. Identify and pin Beryllium device tree, common device tree, proprietary vendor blobs, firmware requirements, and kernel source revisions from verifiable upstream repositories.
3. Compare the ROM's fstab, init, vendor interfaces, VINTF, SELinux policy, kernel modules, and boot image format against this recovery and SynThink 6.18.
4. Build the ROM's required images and the kernel from the same integration manifest.
5. Audit the single recovery ZIP: one kernel image with the required five-DTB handling, no separate DTB ZIPs/folders, no extra image payload, and no restore-previous-boot utility.
6. Run static image/partition checks, ZIP integrity checks, AVB/vbmeta and boot-header checks, then install-test.
7. Mark bootanimation and homescreen as PASS only after a real device boot. A successful compile or ZIP creation is not a boot test.

## Current status

- [x] Created isolated `arrow-6.18` branch from current `main`.
- [x] Verified ArrowOS Android 13.1 Vanilla OTA metadata for Beryllium.
- [x] Verified upstream Android 13.1 manifest repository and branch name.
- [x] Recorded the supplied TWRP/non-dynamic partition layout.
- [ ] Full ArrowOS source sync and pinned manifest revision.
- [ ] Verified Beryllium device/common/vendor source revisions.
- [ ] ROM + SynThink 6.18 integration and clean build.
- [ ] Flashable package audit.
- [ ] Physical boot to bootanimation and homescreen.

**Do not flash an integration build while any required gate above is pending.**
