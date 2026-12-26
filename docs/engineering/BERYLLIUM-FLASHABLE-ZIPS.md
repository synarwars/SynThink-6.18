# Beryllium recovery ZIP — SynThink 6.18.70

## Active target

- Device: POCO F1 / beryllium / SDM845.
- Panel/touch targets are separate hardware variants: NVT/Tianma NT36672A + NT36xxx, and FTS/EBBG FT8719 + FocalTech. The user's reported runtime panel/input identify the NVT variant; the FTS variant remains a separate compatibility build.
- Required deliverables: one NVT/Tianma flashable ZIP and one FTS/EBBG flashable ZIP. Each ZIP contains its own kernel image plus exactly five matching board DTBs; neither ZIP is a ROM package.
- Board DTBs: P0 v2 (60/131072), P0 v2.1 (60/131073), P1 v2.1 (61/131073), P2 v2.1 (62/131073), MP v2.1 (69/131073).

## Package layout — matches SynThinkV1 5.4

The ZIP is assembled using the SynThinkV1-style AnyKernel3 layout:

- one root `Image.gz-dtb` containing the gzip-compressed kernel followed immediately by exactly five concatenated Beryllium FDTs;
- root `anykernel.sh` and `kernel_name`;
- `META-INF/com/google/android/update-binary` and `updater-script`;
- AnyKernel3 `tools/` including `ak3-core.sh`, `busybox`, and `magiskboot`;
- standard empty `modules/`, `ramdisk/`, and `patch/` staging paths.

There are no loose `.dtb` files, no `dtbs/` or `DTB/` directory, no separate `Image.gz`, no second panel ZIP, no build-report/checksum extras, and no restore/rollback/previous-boot tool or boot snapshot. The five FDTs are validated inside the single `Image.gz-dtb` payload.

## Installer behavior

The installer follows the proven SynThinkV1 flow:

1. identify `beryllium`;
2. target only `/dev/block/bootdevice/by-name/boot` on the A-only device;
3. call AnyKernel3 `dump_boot`;
4. call AnyKernel3 `write_boot`.

It does not patch the existing ramdisk command line, add debug flags, change vbmeta, or write dtbo/vendor_boot/vendor/system partitions. The existing ROM ramdisk and boot metadata are repacked by AnyKernel3. No automated restore function is packaged, as explicitly requested.

## Display and black-screen status

The known device panel path is Tianma NT36672A over SDM845 DSI/10nm PHY and MSM DPU, with NVT touchscreen. Static source checks cover the panel node, supplies/reset/backlight, DSI mode, DPU resource and bootloader-splash handoff, and MDP clock-parent retention.

The user has reported that the 6.18 device still reaches a black screen after the POCO logo and does not show bootanimation/HOME. The earlier 6.18 artifact added `msm.skip_gpu=1` plus verbose DRM/logging flags and carried five extra standalone DTB copies. The new package removes the loose DTBs, build-report/checksum/banner extras, and debug-only command-line flags. It retains only `msm.skip_gpu=1` because the KGSL/DRM ownership regression tests require this guard to keep DRM DPU/DSI active while preventing DRM MSM from also claiming Adreno. This is a diagnostic reduction, not proof that the kernel display path is fixed.

No physical 6.18.70 runtime evidence currently proves a connected DSI connector at 1080x2246, completed BootAnimation, `sys.boot_completed=1`, or HOME resumed in foreground. Therefore the ZIP must remain **TEST / NOT APPROVED TO FLASH** until the rebuilt package passes acceptance and the device is proven to boot through HOME.

## CI gates

- Build: `.github/workflows/beryllium-recovery-zips.yml`
- Package acceptance: `.github/workflows/beryllium-artifact-acceptance.yml`
- Physical boot-to-HOME acceptance: `.github/workflows/beryllium-runtime-boot-to-home.yml`

The package audit checks ZIP integrity, exact AnyKernel3 layout, no loose DTBs, no restore/rollback artifacts, installer target and flow, gzip kernel, exactly five appended FDTs, board/MSM IDs, and Tianma/NVT bindings. Package acceptance is not physical boot acceptance.


## Work log — 2026-12-27 (main branch)

- Target is the kernel-only SynThinkV1-style AnyKernel3 Recovery ZIP for POCO F1 / beryllium. The ROM installer archive format is unrelated and is not used here.
- Previous full build run `51990284211` failed while compiling imported downstream KGSL: Linux 6.18 removed the legacy `from_timer()`, `del_timer()`, and `del_timer_sync()` interfaces used by `drivers/gpu/msm/kgsl_drawobj.c`.
- Compatibility fix committed on `main` as `ec1ce6eed67e64f37053fed1bc27094d494df986`: use `timer_container_of()`, `timer_delete()`, and `timer_delete_sync()` from Linux 6.18 timer API.
- Rebuild run `52000988012` and KGSL compile/link run `52000988035` were started for that exact commit. Their final results are pending; no kernel ZIP is declared complete until build and ZIP acceptance pass.
- FTS is still an explicit pending item on `main`: the current production config and workflow only build NVT/Tianma, and `drivers/input/touchscreen/focaltech_touch_mi/` is not yet imported into this 6.18 tree. Do not claim FTS support until the driver is ported, compiled, and its EBBG DTBs and package variant pass checks.
- No physical flash or boot-to-HOME result is available for this commit. A successful CI build or ZIP integrity check is not physical boot validation.


## Work log — 2026-12-27 (continued source audit)

- Confirmed current branch head before edits: `8950b40b84f07c6d2d84d44f376ade288f777ccd`.
- KGSL Linux 6.18 wall-clock compatibility was fixed in two source files:
  - `drivers/gpu/msm/adreno_ringbuffer.h`: `struct timespec` replaced by `struct timespec64`, with the owning time64 header included.
  - `drivers/gpu/msm/adreno_ringbuffer.c`: legacy `getnstimeofday()` replaced by `ktime_get_real_ts64()`, with `linux/timekeeping.h` included.
  - Commits: `d8f0bd7b7cbff86f9b27d333b9b51e5c273d7f04`, `f3353d695df6fd89123c2cda552cc75b5627e6f1`.
- FTS DTB builder mismatch corrected: FTS DTS and driver/checker use `focaltech,focal`; the five-DTB image builder incorrectly required `focaltech,ft8719`. Commit: `373d25ba546644c98cee2e9c7853d41c27ddbc88`.
- FTS AnyKernel installer hardened to require the boot partition and one root `Image.gz-dtb`, use the same KGSL single-owner cmdline guard as NVT, and use automatic vbmeta patch handling. Commit: `5a9f8e2c4467449a5f68573ee5f0287ebfaf79da`.
- **Not yet complete:** FTS driver directory is still absent from the 6.18 repository tree; root touchscreen Kconfig/Makefile and production workflow do not import/build it. The current build workflow remains NVT-only. The importer and FTS checker are present but the preboot workflow only syntax-compiles them; it does not execute the importer or port checker.
- **Not yet complete:** no complete KGSL rebuild has been run after the timespec64 change, and no package has been generated or accepted from these commits. The remaining KGSL compatibility surface still requires a full source/build audit.
- **Not yet complete:** the FTS installer is a source-side script only; it is not yet packaged or tested. Both NVT and FTS five-DTB variants remain unbuilt.
- No device flash, bootanimation, `sys.boot_completed=1`, or HOME evidence exists. Do not mark the ZIP flash-approved or claim boot-to-HOME.
- CI intentionally has not been triggered during this repair batch; run it only after the remaining source/workflow integration audit and cohesive changes are finished.


## Dual-panel integration update — 2026-12-27

- Added root touchscreen Kconfig/Makefile wiring for `TOUCHSCREEN_FTS_MI`.
- Added `arch/arm64/configs/synthink_beryllium_fts.config` as a separate overlay: FTS/EBBG enabled, NVT/Tianma panel and touch disabled. The NVT base config remains the default.
- Added a separate FTS recovery build workflow. It downloads the pinned SynThink-5.4 source release, checks the expected SHA-256, imports/ports the driver, runs `check_beryllium_fts_port.py`, builds the FTS image and five EBBG DTBs, and validates the ZIP layout.
- Updated the FTS installer to match the NVT boot-partition, systemless, vbmeta, diagnostic-tool, and KGSL ownership policy.
- Corrected the FTS branch in `check_beryllium_boot_config.py` so it requires EBBG/FTS and rejects NVT panel/touch options.
- Source edits are committed, but the new FTS workflow and the latest KGSL build are still pending CI. Do not treat either package as build-verified until the corresponding workflow succeeds.
- No physical test evidence is available for either 6.18 variant; bootanimation/HOME remains unverified.


## Reconciliation audit — 2026-12-27 (current main)

- The FTS workflow is present and downloads the pinned SynThink-5.4-source.zip release asset. GitHub release metadata confirms the asset exists and its SHA-256 matches the importer's pinned digest. The workflow imports and ports the driver during CI; the driver directory is therefore generated in the build workspace rather than tracked in the 6.18 tree.
- The FTS workflow builds an independent FTS config, five EBBG DTBs, and a separate AnyKernel3 ZIP. It invokes the FTS port checker and checks the ZIP's required do.systemless=1 and msm.skip_gpu=1 installer properties.
- The previous FTS installer did not satisfy its own workflow contract: it used do.systemless=0, omitted boot-partition and Image.gz-dtb guards, did not apply/verify the KGSL single-owner cmdline, and did not copy the recovery/runtime diagnostic collectors. These are now corrected in device/beryllium/anykernel/fts/anykernel.sh.
- The FTS port checker now enforces the installer safety contract, and the FTS workflow runs sh -n on that installer. Its push trigger now includes device/**, so installer changes cannot silently skip the FTS build.
- This source-side correction is not a successful kernel build or ZIP acceptance. The FTS workflow must pass after this commit; device flash, bootanimation completion, sys.boot_completed=1, and launcher/HOME remain separate unverified acceptance requirements.


## KGSL DTB probe blocker — 2026-12-27

- The Adreno 630 KGSL probe requires the child node qcom,gpu-pwrlevels, the qcom,bus-table-ddr array, and an interconnect path named gpu_icc_path. Before this repair, the Beryllium overlay only enabled &gpu and set its chip ID; the upstream node had no legacy power-level or DDR table and named its path gfx-mem. KGSL could therefore fail before GPU runtime initialization even when the kernel compiled.
- The common Beryllium DTS now carries the SDM845 A630 bus table and eight power-level entries from the boot-proven SynThinkV1-5.4/Akedore DTS, explicitly includes RPMh power-level bindings, and exposes the interconnect under the name expected by KGSL. All ten NVT/FTS DTBs inherit this common overlay.
- The source gate and compiled-DTB validator now assert the exact bus table, ICC name, initial power level, and all eight GPU power-level tuples. The dedicated KGSL workflow also runs the validator against its compiled NVT DTBs and executes the whole-tree removed-API regression test.
- This repairs a verified DTB/probe integration omission, not a completed GPU runtime test. KGSL probe, GMU HFI/DCVS, IOMMU attachment, SurfaceFlinger acceleration, and boot-to-HOME still require successful CI and device evidence.

- Follow-up alignment: the seven non-zero KGSL power-level frequencies now match the seven existing SDM845 6.18 GPU OPP entries (710/675/596/520/414/342/257 MHz). The bus-index ranges and RPMh voltage levels retain the proven A630 mapping. This avoids a mismatch because the KGSL OPP builder deliberately keeps a pre-populated DT OPP table.

- RPMh level constants are supplied through the existing include chain: sdm845.dtsi includes qcom-rpmpd.h, which includes qcom,rpmhpd.h. The source checker verifies that chain rather than requiring a duplicate direct include in the Beryllium common overlay.
