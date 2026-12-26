# Beryllium dual-panel recovery integration status

## Required deliverables
- NVT/Tianma ZIP: one AnyKernel3 archive containing one root `Image.gz-dtb` with exactly five appended NVT board FDTs.
- FTS/EBBG ZIP: one separate AnyKernel3 archive containing one root `Image.gz-dtb` with exactly five appended FTS board FDTs.
- No loose DTB files or `dtbs/` directory, no separate `Image.gz`, no ROM `boot.img`, and no restore/rollback utility.
- Both installers target only the A-only Beryllium boot partition, preserve the existing ramdisk through AnyKernel3, and reserve Adreno for built-in KGSL using `msm.skip_gpu=1`.

## Source integration
- FTS driver source is pinned to the SynThink-5.4 `source-5.4.302` release by SHA-256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`.
- The FTS workflow imports and applies the Linux 6.18 port before compilation.
- Root touchscreen Kconfig and Makefile wire `TOUCHSCREEN_FTS_MI`; the FTS config overlay disables NVT panel/touch and enables EBBG/FTS.
- NVT remains the default production config; FTS is a distinct build configuration and package.

## Validation boundary
- Source import/checker, Kconfig resolution, compiler, DTB validation, package layout, ZIP integrity, and artifact acceptance must all pass before a ZIP is called CI-ready.
- CI cannot prove physical display initialization, touchscreen response, Android bootanimation, `sys.boot_completed=1`, or HOME foreground.
- No device boot is claimed without user-supplied runtime evidence. A passing ZIP build is not flash approval.
