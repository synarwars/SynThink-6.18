# POCO F1 NVT / FTS separate flashable recovery ZIPs

Updated: 2026-12-23

## Reference workflow

The requested model is SynThink 5.4 Actions run 49801762133:
- two independent matrix jobs: `build (NVT)` and `build (FTS)`
- each job compiles its own kernel configuration
- each job assembles its own AnyKernel3 recovery ZIP
- each job publishes its own FLASHABLE artifact

Reference: https://github.com/synarwars/SynThink-5.4/actions/runs/49801762133

## Variant pairing

| Variant | Panel DTB | Touchscreen compatible | I2C address | Driver config |
|---|---|---|---|---|
| NVT | `sdm845-xiaomi-beryllium-tianma.dtb` | `novatek,nt36672a-ts` | `0x01` | `CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS=y` |
| FTS | `sdm845-xiaomi-beryllium-ebbg.dtb` | `focaltech,ft8719` | `0x38` | `CONFIG_TOUCHSCREEN_EDT_FT5X06=y` |

Correction after source inspection: mainline Linux 6.18's `drivers/input/touchscreen/edt-ft5x06.c` includes the `focaltech,ft8719` OF match and FT8719 chip data. The FTS build uses this existing driver; it does not need an unported 5.4 vendor driver. The NVT build uses `novatek-nvt-ts.c`.

## Implemented on main

- `.github/workflows/beryllium-recovery-zips.yml` is now a two-entry matrix workflow: `NVT` and `FTS`.
- Each matrix job starts from the same pinned main commit, configures its own touchscreen driver (selected driver built-in; alternate driver disabled), runs its own kernel and DTB build, and packages only its matching DTB with its own kernel gzip stream.
- NVT pairs Tianma NT36672A with the Novatek driver.
- FTS pairs EBBG FT8719 with the EDT/FocalTech FT8719 support.
- Both jobs use pinned AnyKernel3 commit `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`, the same package model as the 5.4 reference: `KERNEL=Image.gz-dtb`, `split_boot`, then `flash_boot`.
- Each job validates its own DTB compatible, I2C address, resolution, selected config, ZIP integrity, and required AnyKernel3 entries.
- Each job publishes a separate artifact:
  - `SynThink-6.18.70-Beryllium-NVT-FLASHABLE`
  - `SynThink-6.18.70-Beryllium-FTS-FLASHABLE`
- Build diagnostics are uploaded separately per variant.
- `check_beryllium_boot_config.py` now accepts `--panel-variant` to validate the selected controller without requiring the other controller in that build.
- The old single-image artifact-to-ZIP workflow has been replaced; it no longer waits for another workflow's artifact or requires a manually supplied run ID.
- No README changes. No extra branches.

## Validation status

The workflow and config-audit changes have been committed to `main`. Matrix run #20 (run ID `51335951168`) was started before a final packaging cleanup. The corrected workflow is queued as run ID `51336075087` on commit `db73951636fbdacc63cc7e769ff1ffb2ee770a3e`. The GitHub Actions matrix must complete successfully before either artifact is considered produced. A green ZIP/archive validation is not proof of physical boot. Neither splash-to-bootanimation nor HOME has been verified on the handset by this CI.

## Safety notes

The installer targets the non-A/B POCO F1 boot partition through AnyKernel3's `BLOCK=boot` and `IS_SLOT_DEVICE=0` configuration. AnyKernel3 splits and repacks the installed boot image so the existing ramdisk is retained. Do not claim successful handset boot until the user flashes the relevant variant and verifies bootanimation and HOME.
