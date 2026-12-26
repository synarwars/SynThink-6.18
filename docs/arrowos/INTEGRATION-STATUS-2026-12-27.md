# ArrowOS 13.1 + SynThink 6.18 — Beryllium integration status

Date: 2026-12-27
Branch: `arrow-6.18`
Target: POCO F1 / Beryllium / SDM845
ROM flavor: ArrowOS 13.1 Vanilla (no GApps)

## Source selection and pins

The source lock is `sources.lock.json`; the repo sync manifest is `local_manifests/arrow-6.18.xml`.

| Layer | Source | Pinned revision | Purpose |
|---|---|---|---|
| ROM framework | ArrowOS/android_manifest | `df3205b97248c9b95e5c98d02655873e978d2679` | ArrowOS 13.1 framework, Android 13.0.0_r75 base |
| Arrow vendor | ArrowOS/android_vendor_arrow | `8623df9497f3dab1869c4f1e56e055d30756dce4` | ArrowOS product config and packages |
| Device | LineageOS/android_device_xiaomi_beryllium | `30581c3f82849ad13dac61ea0917e758eb99027b` | Android 13 device-specific init, fstab, VINTF, overlays and hardware config |
| SDM845 common | LineageOS/android_device_xiaomi_sdm845-common | `1b44daa6f589c4ada505537641c42276d733256f` | SDM845 board, graphics, audio and partition baseline |
| Device blobs | TheMuppets/proprietary_vendor_xiaomi_beryllium | `59e1029e647d95d3624951a53609e48e9fcc454e` | Beryllium proprietary HALs/blobs |
| Common blobs | TheMuppets/proprietary_vendor_xiaomi_sdm845-common | `71cb379dea1ee34be2d3cf976bf31347d33046d9` | SDM845 common proprietary HALs/blobs |
| Kernel | synarwars/SynThink-6.18 | `arrow-6.18` | Linux 6.18.70, KGSL/DRM, both NVT+FTS drivers and ten board DTB source variants |

The LineageOS 20 device/common trees and TheMuppets Lineage 20 vendor trees are used as the Android 13 device/vendor baseline; the product makefile is converted to ArrowOS by the integration overlay. They are not represented as upstream ArrowOS-owned Beryllium trees.

## Rejected source candidates

- `resist15/device_xiaomi_beryllium:topaz` (commit `35207bb269d602aedd9e21b24ea3b8c2b073c45e`) is not used as the ROM device source. Its BoardConfig still points to the 4.9 kernel and the repository root does not contain the product makefiles required for a clean lunch target.
- `resist15/vendor_xiaomi_beryllium:fourteen` is not used. Its branch is not an Android 13 pin.
- ArrowOS-Devices' archived Beryllium device tree and SDM845 common repository only expose ArrowOS 11-era branches, so they are not silently mixed into Android 13.1.

## Recovery and partition contract

The selected Android 13 Beryllium fstab and the supplied TWRP baseline agree on:
- `/system` from physical `system` (ext4, first-stage mount).
- `/system_ext` from physical `cust` (ext4, first-stage mount).
- `/vendor` from physical `vendor` (ext4, first-stage mount).
- No `super`, logical partitions or dynamic-partition metadata.

The SDM845 common BoardConfig sizes are system 3,221,225,472 bytes, system_ext/cust 872,415,232 bytes, vendor 1,073,741,824 bytes and boot 67,092,480 bytes. Boot header v1 and 4096-byte pages are retained. Partition sizes and non-dynamic layout are recorded as build requirements. The current ROM build script deliberately fails closed before creating a ZIP until one-ROM panel auto-selection is implemented.

## Kernel integration

The Android build does not attempt to build Linux 6.18 with Arrow's legacy default kernel config. Instead:
1. `build-kernel-prebuilt.sh` merges `defconfig` with `synthink_beryllium.config`.
2. It runs the existing SynThink KGSL/DRM/display/touch/config validation checks.
3. It builds one `Image.gz` with both NVT and FTS drivers and both panel drivers enabled, all ten DTBs, and configured kernel modules.
4. `build_five_dtb_image.py` validates board IDs, MSM revisions, Adreno 630 KGSL chip ID and panel/touch bindings, then appends exactly five DTBs to one `Image.gz-dtb`.
5. The product overlay sets `TARGET_PREBUILT_KERNEL` to that image and installs generated modules into the vendor image.
6. `build-rom.sh` unpacks the resulting boot image and byte-compares its kernel payload against the generated SynThink `Image.gz-dtb`.

Both touchscreen stacks and both display panel drivers are enabled in one universal kernel configuration. The FocalTech Kconfig is sourced from the parent touchscreen menu, and its Makefile directory is selected by CONFIG_TOUCHSCREEN_FTS_MI. The CI builds the same kernel once, validates all ten DTBs, and emits two DTB-specific appended payloads from the same Image.gz: Image.gz-dtb-nvt and Image.gz-dtb-fts. These are not two ROMs or two kernel builds. Because NVT and FTS variants currently share identical Qualcomm board/MSM match tuples, concatenating all ten DTBs into one image would make bootloader selection ambiguous. One ROM installer must detect the installed panel and choose the corresponding five-DTB payload; this installer detection and package integration are still an explicit release blocker.

## Files added

- `local_manifests/arrow-6.18.xml`: pinned device/common/vendor/kernel source projects.
- `sources.lock.json`: human-readable source lock.
- `scripts/arrowos/audit-pinned-sources.py`: remote source and partition contract audit.
- `scripts/arrowos/sync-source.sh`: initializes and syncs a dedicated ArrowOS source workspace.
- `scripts/arrowos/prepare-beryllium.sh`: creates Arrow product and replaces legacy 4.9 kernel handoff with the SynThink prebuilt.
- `scripts/arrowos/build-kernel-prebuilt.sh`: builds the SynThink five-DTB image and modules.
- `scripts/arrowos/build-rom.sh`: builds ArrowOS and verifies boot kernel identity and partition image sizes.
- `.github/workflows/arrowos-source-audit.yml`: CI source-lock and script-syntax audit.
- `.github/workflows/arrowos-kernel-prebuild.yml`: one universal NVT+FTS kernel build job.
- `drivers/input/touchscreen/focaltech_touch_mi/`: Beryllium FT8719 driver and firmware baseline from SynThinkV1-5.4.
- `scripts/arrowos/check_beryllium_ft8719_port.py`: FTS source/wiring gate.

## Status — do not flash until all gates pass

- [x] Branch isolated from main.
- [x] ArrowOS 13.1 manifest/vendor source pinned.
- [x] Android 13 Beryllium device/common source pinned.
- [x] Android 13 Beryllium/common proprietary vendor source pinned.
- [x] Physical system/cust/vendor fstab mapping cross-checked.
- [x] ArrowOS Vanilla product overlay and SynThink prebuilt-kernel handoff added.
- [x] Kernel prebuild and ROM build scripts added.
- [ ] Latest CI source audit completes successfully on the repaired scripts.\n- [x] Fixed the latest kernel CI failure: KGSL verification scripts previously inspected repository-root `out/` while Kbuild used `out/arrowos/`; the build now compiles `Image.gz` before checking the KGSL archive/link and passes the actual output directory to both checks.\n- [ ] Re-run universal kernel CI confirms the corrected output-path and build-order fix; the new run is pending/in progress.
- [ ] Universal kernel build compiles both drivers, all ten DTBs, and all configured modules.
- [ ] Full Repo source sync completes in the pinned workspace; source lock/audit alone does not mean the Android source tree has been downloaded or compiled.
- [ ] Universal kernel prebuild succeeds, including modules and both five-DTB payloads.
- [ ] Implement and validate one-ROM installer panel detection and selected boot payload injection. The selector must identify the actual panel from trustworthy runtime hardware/device-tree evidence; it must fail closed if ambiguous. Do not concatenate all ten same-match DTBs.
- [ ] ArrowOS ROM compiles cleanly.
- [ ] ROM ZIP, target_files, boot.img and partition images pass package audit.
- [ ] Actual TWRP flash test reaches bootanimation.
- [ ] Actual device boot reaches launcher/homescreen; display, touch, radio, Wi-Fi, audio, storage and SELinux are checked.

A successful source audit is not a successful ROM build. A successful ROM build is not proof of physical boot. Keep the flash gate closed until the last checks are evidenced.
