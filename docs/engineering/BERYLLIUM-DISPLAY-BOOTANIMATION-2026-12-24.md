# Beryllium display handoff and bootanimation blockers — 2026-12-24

Target: POCO F1 / beryllium / SDM845 / Android 13
Branch policy: main only

## Physical result

- Latest user retest still stops at POCO splash and then a persistent black screen.
- Android bootanimation completion and launcher/HOME are not verified.
- Build, DTB identity and ZIP acceptance passes do not prove display initialization or Android userspace startup.
- No current ZIP is approved for another flash.

## Display path audited

The path that must work before Android can visibly show bootanimation is:

1. SDM845 display clock controller and MDP root clock.
2. DPU hardware/resource initialization and interface timing engines.
3. DPU display IOMMU/SMMU setup and framebuffer/SSPP DMA.
4. MIPI-DSI host and 10nm PHY initialization.
5. Selected panel driver, reset GPIO, bias rails, DCS command sequence and WLED backlight.
6. DRM connector/modeset and Android SurfaceFlinger/HWC display presentation.
7. KGSL Adreno 630, GMU/SQE/ZAP firmware and vendor GPU HAL for accelerated bootanimation composition.

A black screen can arise in the DPU/DSI/panel path or later in Android graphics/userspace. The supplied video proves POCO splash -> black; it does not prove which later subsystem stopped.

## Confirmed source defects and corrections

- Before the latest source change, `dpu_kms_hw_init()` attached the display IOMMU domain before `dpu_rm_init()` created DPU INTF handles. A bootloader-left-running INTF scanout could therefore continue while the driver attached a new display domain.
- Commit `6be9f182` moved the DPU resource initialization ahead of display MMU setup and added a pre-MMU scanout quiescence step.
- Commit `0688ba23` corrected the diagnostic strings in that change.
- The quiescence code disables each discovered INTF and waits for five consecutive stable raw `INTF_LINE_COUNT` samples, at 1 ms intervals, with a 100 ms timeout. It intentionally does not poll `get_status()`: SDM845 DPU core v4 reads back `INTF_TIMING_ENGINE_EN` there, which is not an in-flight-frame completion signal.
- `scripts/synthink/check_beryllium_display_handoff.py` now checks the ordering and DPU v4-specific line-counter method. Both the recovery build and preboot source workflows run this check.
- This is a source-level correction, not yet a compiled or hardware-validated display fix.

## Still unresolved: MDP clock parent lifetime

- `drivers/clk/qcom/dispcc-sdm845.c` still assigns `clk_rcg2_shared_ops` to `disp_cc_mdss_mdp_clk_src`.
- Its registration-time init parks the shared RCG onto the safe XO source. That is a credible cause of a lost MDP scanout during bootloader-to-kernel handoff.
- Simply changing to `clk_rcg2_shared_no_init_park_ops` is not accepted as a complete fix: the bootloader-selected parent must remain prepared through the clock framework's late `clk_disable_unused()` and unprepare passes until the DPU driver owns the clock.
- Do not add a global `clk_ignore_unused` boot argument as a production fix. It suppresses gating for every unused clock and can hide unrelated power/clock defects.
- Required next work: trace the exact SDM845 dispcc parent tree, CCF prepare/enable counts, late-init disable/unprepare behavior and DPU probe ordering; implement a scoped parent-lifetime handoff and add a source regression check. Do not cherry-pick the external patch blindly.

## Panel and Android graphics checks

- Tianma NVT path is present: `panel-novatek-nt36672a.c`, 1080x2246 mode, 4-lane RGB888 video, 200 ms reset delays, DCS init and bias rails. Existing source gate checks the known SynThink 5.4 panel timings/commands.
- EBBG FT8719 DRM panel driver and the FTS touchscreen binding are present at source level. Their electrical sequence still needs runtime validation.
- Production config builds DRM MSM, DPU, DSI host, 10nm PHY and both panel drivers in.
- Installer sets `msm.skip_gpu=1` so DRM MSM does not also claim Adreno while KGSL is enabled. KGSL compile/link success does not prove the vendor Android GPU HAL can use the upstream KGSL ABI or that GMU/SQE/ZAP firmware starts.
- Bootanimation is a SurfaceFlinger/HWC graphics workload, not a kernel panel test. It requires both a functioning DPU/DSI/panel path and working Android graphics/userspace. The runtime acceptance gate still requires a completed bootanimation message, active display, and foreground HOME.

## Recovery ZIP rollback tool correction

- The prior `restore_stock_boot.sh` name was inaccurate. The installer snapshots the exact boot partition present immediately before installation; that image may be Chimera or another kernel and is not guaranteed factory-stock.
- The tool is now named `tools/restore_previous_boot.sh` in the ZIP and is copied to `/sdcard/SynThink-backups/restore-previous-boot.sh`.
- Run it manually from the TWRP/OrangeFox recovery terminal:
  `sh /sdcard/SynThink-backups/restore-previous-boot.sh`
- It checks root, boot partition existence/size, snapshot size, SHA-256 sidecar, then writes and byte-compares a read-back copy before reporting success.
- It is a recovery-terminal rollback helper, not an automatic recovery menu item and not a factory-ROM image downloader.
- Installer now requires `blockdev` and `sha256sum`, validates the 64 MiB boot partition, saves and hashes the pre-install boot, and prints the exact recovery command before writing the candidate kernel.

## Acceptance gates

- [x] Two package variants only: NVT and FTS.
- [x] Each package layout contract: one root `Image.gz-dtb` containing five appended DTBs; no `dtbs/`, standalone `.dtb`, or separate `Image.gz`.
- [x] ZIP includes AnyKernel3 tools and the previous-boot restore helper.
- [x] Build #325, preboot #268, ten-DTB identity audit #327, ZIP acceptance #344, KGSL link #44 passed on the earlier commit `dd9e26adc5`; later display/rollback commits require fresh CI.
- [ ] Compile and all source tests after DPU v4 handoff change.
- [ ] MDP root-clock parent lifetime fix and regression gate.
- [ ] Fresh NVT and FTS package acceptance after all source changes.
- [ ] Real Beryllium pstore/last_kmsg capture after a failed boot, or ADB runtime capture if Android starts.
- [ ] Physical bootanimation completion, active display, touch, and HOME foreground.

## Release decision

Do not flash the current experimental packages. The DPU quiescence source change is not yet compiled; the MDP root-clock handoff remains unresolved; runtime KGSL/GPU HAL and Android display presentation remain unverified. A green CI run cannot prove bootanimation or HOME.
