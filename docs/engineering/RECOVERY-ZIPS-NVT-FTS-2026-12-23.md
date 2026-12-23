# POCO F1 NVT / FTS recovery ZIP packaging

Updated: 2026-12-23

## Requested split and DTB pairing

| ZIP variant | Display DTB | Touch node | Compatible | I2C address |
|---|---|---|---|---|
| NVT-Tianma | sdm845-xiaomi-beryllium-tianma.dtb | touchscreen@1 | novatek,nt36672a-ts | 0x01 |
| FTS-EBBG | sdm845-xiaomi-beryllium-ebbg.dtb | touchscreen@38 | focaltech,ft8719 | 0x38 |

The NVT pairing matches the known Tianma panel identity (nt36672a). The FTS pairing matches the EBBG / FT8719 device-tree variant. Do not interchange these DTBs.

## CI packaging implementation

- Added `.github/workflows/beryllium-recovery-zips.yml`.
- It consumes the exact Image.gz-dtb artifacts from a successful LLVM build on main.
- It checks the panel/touch compatible strings and confirms the exact matching DTB bytes are appended to each Image.gz-dtb payload.
- It clones upstream AnyKernel3, places the selected Image.gz-dtb at the package root, and uses AnyKernel3 dump/repack/write flow to preserve the installed boot ramdisk.
- It targets the POCO F1 boot partition at `/dev/block/bootdevice/by-name/boot`.
- It creates two independent ZIPs and validates each archive with `unzip -t` before publishing artifacts.
- No README changes and no new branch.

## Important driver status

The 6.18.70 Beryllium config currently has `CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS=y`, and the Tianma DTS uses the matching `novatek,nt36672a-ts` compatible.

The EBBG DTS declares `focaltech,ft8719`, but the current 6.18 tree does not contain a FocalTech FT8719 touchscreen driver or a `CONFIG_TOUCHSCREEN_FTS_MI` option. The FocalTech source exists in the older SynThinkV1-5.4 tree, but it uses older vendor-kernel interfaces and has not yet been ported or built against Linux 6.18. Therefore an FTS-EBBG ZIP can carry the correct EBBG DTB, but its touchscreen functionality is NOT validated and must not be represented as working. This is a source-level blocker, not a device-test blocker.

## Build / package status

- Recovery ZIP workflow committed on `main`.
- The LLVM build was triggered by the workflow integration change; latest observed run at documentation time: #288 (run ID 51334903313), in progress.
- Earlier package attempts were skipped because their triggering kernel build runs were cancelled; no ZIP artifact was produced by those skipped runs.
- ZIP creation, archive integrity checks, and upload remain pending the successful build artifact.
- No physical device boot test has been performed. CI packaging is not evidence of splash-to-bootanimation-to-HOME.

## Flash safety

Do not flash an FTS ZIP expecting touchscreen input until the FT8719 driver is ported, enabled, and verified in the built kernel. Do not treat either ZIP as proven to boot on hardware until handset testing is performed. The AnyKernel3 package preserves and repacks the installed boot ramdisk; it does not establish DTB bootloader selection or AVB compatibility by itself.
