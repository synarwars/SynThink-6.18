# SynThink 6.18 Beryllium multi-DTB recovery packaging — 2026-12-24

## Required release shape

- Exactly two flashable AnyKernel3 ZIPs: one NVT/Tianma and one FTS/EBBG.
- Each ZIP contains exactly one root-level `Image.gz-dtb`.
- Each `Image.gz-dtb` is a gzip kernel followed by five raw FDT blobs in board order.
- The five board IDs are P0 v2 (60 / MSM revision 131072), P0 v2.1 (60 / 131073), P1 v2.1 (61 / 131073), P2 v2.1 (62 / 131073), and MP v2.1 (69 / 131073).
- No separate `Image.gz`, no `dtbs/` directory, and no standalone `.dtb` files inside either ZIP.
- AnyKernel3 keeps the Chimera-style root layout and runs `dump_boot; write_boot;`; the existing ROM ramdisk is preserved.

## Source comparison

- NGK (`Pierre2324/NGK_android_kernel_xiaomi_sdm845`) and Chimera (`xMikkkaa/chimera_kernel_beryllium`) both list five Beryllium board DTBs under the E10 device family in `arch/arm64/boot/dts/qcom/Makefile`.
- Their ARM64 build rule is `Image.gz-dtb: Image.gz $(DTB_OBJS)` with `cat` over the complete DTB object list. This is the reference mechanism: all board DTBs are appended to one kernel image; the Qualcomm boot chain selects the matching board/MSM identity.
- SynThinkV1 5.4's AnyKernel3 script is deliberately simple: `dump_boot; write_boot;`. The package does not perform a runtime one-DTB selector.
- Kaiyaa (`Kaiyaa77Ar/kernel_419_xiaomi_beryllium`, branch `v1.0`) uses the same `Image.gz-dtb: Image.gz $(DTB_OBJS)` plus `cat` rule. All three references therefore confirm the five-DTB appended-image mechanism.

## Changes committed to main

- Added `scripts/synthink/build_five_dtb_image.py` to validate and append exactly five NVT or FTS board DTBs after the compressed kernel.
- Reworked `.github/workflows/beryllium-recovery-zips.yml` to build both NVT and FTS DTB sets and package exactly two ZIPs.
- Updated recovery ZIP acceptance to parse and validate all ten appended DTBs across the two ZIPs.
- Updated DTB identity audit to inspect both five-DTB bundles.
- Work remains on `main`; no new branch was created.

## Important validation limits / remaining work

- CI compilation, FDT identity checks, archive layout checks, and AnyKernel ZIP integrity are required before artifacts are considered ready.
- A successful build does not prove bootloader DTB selection on the physical phone.
- FTS/EBBG panel driver exists in SynThink 6.18 as `drivers/gpu/drm/panel/panel-ebbg-ft8719.c`, with OF match `ebbg,ft8719`; `CONFIG_DRM_PANEL_EBBG_FT8719=y` is in the production config. `edt-ft5x06.c` also has `focaltech,ft8719` OF match and the EBBG DTS nodes use I2C 0x38, IRQ GPIO31 rising-edge, reset GPIO32 active-low. This establishes source-level driver binding only; runtime probe, firmware, panel sequence, and touchscreen operation still require device validation.
- Neither NVT nor FTS bootanimation/HOME is marked verified until physical device testing confirms it.


## CI failure found and corrected — 2026-12-24

- Build #281 failed in the source-test stage before kernel configuration or compilation.
- Seven obsolete tests still invoked the removed one-DTB recovery selector. The selector was intentionally removed because the requested design appends all five DTBs to the single Image.gz-dtb payload.
- Removed the obsolete selector test module and removed stale selector shell/test invocations from the preboot source gate.
- Re-run is required; no kernel compile or package artifact was produced by failed Build #281.

## CI failure diagnosis and correction — 2026-12-24

- Build #281 (run `51656980130`) failed in source regression tests before kernel compilation. The seven failures all came from obsolete tests invoking the deleted one-DTB selector `scripts/synthink/select_beryllium_dtb.sh`; this was a stale test contract, not a compiler or DTB failure.
- Removed the obsolete selector test file and removed the stale `sh -n` check from the preboot workflow. The old runtime selector is not part of the new multi-DTB boot flow.
- Preboot source gate #230 (run `51657585078`) passes regression tests, config-boundary checks, BakaSU hook checks, touchscreen sequence checks, and shell syntax checks.
- Build #282 (run `51657496021`) passed source tests and kernel configuration; kernel and ten-DTB compilation is still running. ZIP assembly and upload are not yet confirmed.
- Source review confirms EBBG FT8719 DRM panel support and FocalTech FT8719 touchscreen OF binding exist; the earlier note saying the panel driver was absent was incorrect.
- No physical-device boot, bootanimation, HOME, or flash approval is claimed.

## Follow-up audit — 2026-12-24

- Build #281 failed in the source unit-test phase because an old selector test still referenced the removed `select_beryllium_dtb.sh`; kernel configuration and compilation were skipped. The obsolete selector test reference was subsequently removed from the current tree; a later preboot run passed the 109-test suite but the run tied to the earlier commit still reported the stale selector in a later workflow step.
- Build #282 reached the kernel/DTB build stage after source tests and configuration passed, but it was superseded while the FTS DTB build loop was being added.
- Build #286 is the current verification run after adding explicit compilation of all five EBBG/FTS DTBs as well as the five Tianma/NVT DTBs: https://github.com/synarwars/SynThink-6.18/actions/runs/51657842803
- The source contains `DRM_PANEL_EBBG_FT8719` and an EBBG panel driver, but the FocalTech FT8719 touchscreen driver is not yet ported into the SynThink 6.18 input tree. Chimera provides a separate `drivers/input/touchscreen/focaltech_touch/` implementation and Kconfig symbol `TOUCHSCREEN_FTS`. Therefore FTS panel DTBs may compile, but FTS touch functionality is not complete or runtime-validated.
- Current build packaging must not be called complete until FTS touchscreen driver is ported and built-in for the FTS variant, the generated ZIPs pass archive/identity audits, and device boot-to-HOME evidence is collected.


## Physical black-screen report and diagnostic rebuild — 2026-12-24

- The user reports that testing the latest generated SynThink 6.18 package still reproduces the prior failure: POCO logo, then black screen; no Android bootanimation and no HOME. Treat this as a confirmed failed device boot. Do not mark the kernel bootable or recommend further flashing based on CI success.
- Build #296 (run `51661343423`, commit `acc62baa5702`) compiled the kernel and ten DTBs, created the two ZIPs, and passed the ZIP acceptance and ten-DTB identity audits. This validates source compilation and package structure only; it does not validate boot.
- The downloaded #296 artifact was inspected directly: exactly two inner ZIPs (NVT and FTS); each has exactly one root `Image.gz-dtb`, with five FDTs appended after the gzip stream; no standalone `Image.gz`, no `dtbs/` directory, and no raw `.dtb` files. The MP v2.1 DTB is the fifth appended FDT in each variant.
- The #296 DT build emitted 500 DTC warnings: 490 `unique_unit_address` and 10 `avoid_unnecessary_addr_size`. There were no DTC `compatible` warnings and no `FDT_ERR_NOTFOUND` lines in that successful run. The repeated unit-address warnings originate from mutually alternative I2C/SPI/serial nodes in the shared SDM845 QUP description; they are not proof of a runtime panel failure and must not be hidden by disabling all DTC diagnostics.
- The NVT/Tianma panel node is enabled with `tianma,fhd-video` / `novatek,nt36672a`, and the kernel includes the matching panel driver. The current upstream panel mode timings match the known Chimera Tianma DTS values: 1080x2246, H front/back/sync 40/44/20, V front/back/sync 15/8/2. Do not arbitrarily change the mode clock based only on the separate runtime-reported 147160 value.
- The common Beryllium DTS already reserves the prior-boot ramoops area at `0xb0000000`; the config already enables PSTORE, PSTORE_RAM and PSTORE_CONSOLE. A diagnostic rebuild now explicitly requires `CONFIG_DRM_MSM_DPU=y`, `CONFIG_DRM_MSM_DSI=y`, and `CONFIG_DRM_MSM_DSI_10NM_PHY=y`, and the AnyKernel installer adds `drm.debug=0x1ff loglevel=8 ignore_loglevel` while retaining `msm.skip_gpu=1`. This is intended to preserve detailed display/kernel logs for the next diagnostic boot, not to claim a fix.
- Next evidence required to isolate the black screen is the prior-boot ramoops/pstore console after a failed boot (if the ROM/recovery exposes it), plus confirmation of which touchscreen ZIP was tested. Do not mark bootanimation or HOME verified until the physical device reaches them.

## Physical black-screen retest and display-handoff root-cause audit — 2026-12-24

- User retested the kernel and reports the same failure as the supplied video: POCO logo followed by a persistent black screen, with no Android bootanimation and no HOME. Therefore boot-to-userspace/display is still **FAILED / unverified**; no successful boot claim is permitted.
- Latest Actions run at audit time: build #307 (51671919339) was pending; build #306 (51671901128) was in progress. The preceding build #303 (51671616779) was cancelled during kernel/DTB compilation, so no fresh ZIP from that run was produced. Acceptance and ten-DTB identity audits for the new commits were skipped while their prerequisite build had not completed.
- A fresh Beryllium-specific DRM/clock patch series dated 2026-12-24 describes a highly relevant boot-handoff failure: Poco F1 bootloader leaves DPU INTF_1 scanning out; DSI host/PHY are reinitialized while that stream is active, causing panel DCS reads and DSI FIFO errors. It identifies MDP root-clock parking on XO during clock registration as a second display-pipeline hazard. Reference: https://lore-kernel.gnuweeb.org/all/20261224-beryllium-dpu-v1-0-0b1ce731df8f%40protonmail.com/
- Source audit confirms both relevant changes are absent from current SynThink main:
  - drivers/clk/qcom/dispcc-sdm845.c still assigns clk_rcg2_shared_ops to disp_cc_mdss_mdp_clk_src.
  - drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c does not stop bootloader-left-running INTF timing engines. In dpu_kms_hw_init(), _dpu_kms_mmu_init() currently attaches/initializes the display IOMMU before dpu_rm_init() creates INTF objects. This ordering can expose the still-running splash scanout to an empty new IOMMU domain.
- Do not cherry-pick the posted DPU patch verbatim. Its initial implementation polls get_status() after disabling timing, but on SDM845 DPU core major version 4 dpu_hw_intf_get_status() reads back INTF_TIMING_ENGINE_EN; the poll can report stopped immediately and fail to wait for the in-flight frame. It also calls the stop helper after MMU/IOMMU initialization. Both problems were explicitly raised in review on the patch thread.
- The clock patch also has a review concern: using clk_rcg2_shared_no_init_park_ops alone leaves the bootloader-selected parent exposed to clk_disable_unused() / GDSC ordering. The clock handoff fix must preserve the live parent safely and be checked against the 6.18 clock framework before merging.
- Next source fix must be designed for SDM845 DPU v4 specifically: initialize DPU resource/INTF handles and quiesce the bootloader scanout before attaching the new IOMMU domain; use a real v4-compatible frame-quiescence check (not the v5+ status-bit assumption); then address MDP RCG parent lifetime without reintroducing the GDSC wedge. Add source regression checks and require build + both ZIP audits before generating test packages.
- Current device evidence still does not distinguish a display-only failure from a later kernel/userspace hang. A serial/pstore/ramoops or reachable ADB log is needed to prove whether Android reaches userspace while the panel is black. The existing video alone proves only logo-to-black transition.


## Physical black-screen retest and root-compatible correction — 2026-12-24

- The latest user retest still fails: POCO splash transitions to a black screen; Android bootanimation and HOME are not reached. This is a physical boot failure. A successful compile or ZIP audit is not boot acceptance.
- The previous successful Build #296 artifact (run `51661343423`, commit `acc62baa5702f1a74a14abe781d7087f56157b62`) passed kernel + ten-DTB compilation, ZIP archive validation, and board/MSM identity audit. Those checks did not validate runtime display, KGSL firmware/probe, SurfaceFlinger, or Android boot.
- Rechecked the known-good stock root compatibles: `qcom,sdm845-mtp`, `qcom,sdm845`, and `qcom,mtp`. The new ten Beryllium DTS variants previously omitted the MTP compatibles and retained only the generic `qcom,sdm845` fallback. Updated all ten root compatible lists to preserve the stock MTP compatibles after the Xiaomi-specific first entries.
- Extended `check_beryllium_board_revisions.py` to validate both NVT and FTS root-compatible lists, board IDs, MSM revisions, and panel compatible strings for all ten DTS variants.
- Extended the final merged-config gate to require built-in SDM845 DPU, DSI host, 10nm DSI PHY, Tianma NT36672A panel, and EBBG FT8719 panel. The build workflow explicitly asserts both panel drivers.
- Confirmed `msm.skip_gpu=1` is a real built-in DRM MSM parameter in `drivers/gpu/drm/msm/adreno/adreno_device.c`; it gates Adreno driver registration and GPU component matching. An earlier conclusion that it was undeclared was incorrect because the initial inspection looked only at `msm_drv.c`.
- The black-screen symptom alone does not identify whether the failure is in DSI panel takeover, KGSL/GMU firmware/probe, UFS/first-stage mount, or later Android graphics startup. No cause is claimed until previous-boot pstore/ramoops evidence or a runtime session is available.
- Current verification after the root-compatible/config-gate fixes: Build #320 (run `51672476157`) pending; preboot source gate #263 (run `51672459588`) pending. Do not flash this revision until the build and both archive/identity audits complete.
- The correct variant for the known-good Tianma/NT36672A hardware is NVT/Tianma. FTS/EBBG is a separate panel variant and must not be used on a Tianma panel.
- `bootanimation_verified=false`, `home_verified=false`, and `flash_approval=false` remain mandatory until the phone physically reaches HOME with active display and touch.


## Follow-up: DPU v4 handoff and rollback audit — 2026-12-24

- The current source previously attached the DPU display IOMMU before creating INTF hardware handles. A bootloader-left-running Beryllium splash scanout could therefore continue into a newly attached display domain.
- Commits `6be9f182` and `0688ba23` reorder DPU resource initialization and disable discovered INTF timing engines before MMU attach. Quiescence uses raw `INTF_LINE_COUNT` stability for SDM845 DPU core v4; it does not rely on the v5+ status bit.
- Added `scripts/synthink/check_beryllium_display_handoff.py` and wired it into both recovery build and preboot source workflows.
- The MDP clock source is still on `clk_rcg2_shared_ops`. The no-init-park change alone is not accepted until parent prepare/lifetime through CCF late disable/unprepare is solved. This remains a display blocker.
- Audited the recovery tool: it is a manual TWRP/OrangeFox terminal rollback helper, not an automatic recovery menu action. The previous name implied factory-stock restore even though the installer only backs up the boot partition currently installed.
- Renamed the helper to `restore_previous_boot.sh`, included it as `tools/restore_previous_boot.sh` in each ZIP, and copied it to `/sdcard/SynThink-backups/restore-previous-boot.sh`. The installer prints the exact command to run from recovery.
- The rollback helper now validates root, block-device size, snapshot length and SHA-256 before writing, then reads back the restored partition and byte-compares it with the snapshot. It explicitly warns that the snapshot is not necessarily factory stock.
- Corrected installer preflight to obtain the actual boot partition size with `blockdev --getsize64`, enforce the known 64 MiB Beryllium boot partition, require `sha256sum`, and validate the backup before proceeding.
- Corrected a literal escaped newline in the ZIP build-report shell block that would have caused the packaging step to execute an invalid command.
- Added rollback semantics to `check_beryllium_config_safety.py`; ZIP workflow runs shell syntax checks on installer and restore helper.
- Fresh CI is required for all commits after `dd9e26adc5`. DPU compile, package integrity and runtime boot are not yet revalidated.
- Release remains blocked: MDP clock parent lifetime unresolved; no physical evidence of completed bootanimation, active display/touch, or HOME.


## Latest display/installer implementation audit — 2026-12-24

- Corrected the earlier follow-up note: the MDP root clock parent-lifetime change is now implemented in `drivers/clk/qcom/dispcc-sdm845.c`. The MDP RCG uses `clk_rcg2_shared_no_init_park_ops` and `CLK_IS_CRITICAL`, preserving the bootloader-selected RCG configuration and keeping the RCG/selected parent referenced across CCF late unused-clock disable. The source gate checks the relevant clock-core semantics; hardware PLL/GDSC behavior remains unverified until a physical boot.
- Hardened DPU v4 handoff in `dpu_kms_hw_init()`: it identifies an enabled timing engine, requires its raw line counter to advance before disabling it, then waits for five stable 1 ms samples and confirms the engine disabled before display IOMMU attach. The SDM845 v4 path does not use `get_status()` as a completion poll. If an enabled interface cannot demonstrate progress or stop, initialization fails closed before MMU attach.
- Added/updated `scripts/synthink/check_beryllium_display_handoff.py` to guard ordering, v4 line-counter semantics, active scanout detection, and MDP clock parent lifetime. It is called by both preboot and recovery-build workflows.
- Fixed installer rollback preflight: the installer now requires the 64 MiB boot partition, `blockdev`, writable internal storage and `sha256sum`; it creates a timestamped pre-install boot snapshot and SHA-256 before calling `dump_boot`/ `write_boot`. Shell syntax is part of CI.
- The ZIP rollback tool is `tools/restore_previous_boot.sh`, copied to `/sdcard/SynThink-backups/restore-previous-boot.sh`. It restores the exact pre-install boot image, validates partition size and SHA-256, and verifies readback. It is not a factory-stock image restore unless the previously installed image was factory stock.
- The earlier installer had a literal escaped newline and an undefined partition-size variable; both are corrected in current `main`. The preboot workflow now checks the renamed restore helper.
- Latest CI after these changes must complete. The previous successful Build #325 / Preboot #268 and two archive audits validated the earlier commit `dd9e26adc5`, not these display/rollback changes. No new ZIP is authorized until the new build and both audits pass.
- Physical black-screen status remains **FAILED**. The DPU/clock source corrections are targeted engineering changes, not proof that bootanimation or HOME now appears. Do not mark boot success until the user retests and confirms it.


## FTS Action #203 import, electrical binding, and CI dependency closure — 2026-12-24

- Audited the actual SynThink 5.4 Action #203 build diagnostics rather than treating the generic upstream EDT driver as equivalent. The current 6.18 tree previously bound focaltech,ft8719 to edt-ft5x06; that was not the requested focaltech_touch_mi implementation.
- Added a deterministic CI import of the exact SynThink 5.4.302 source archive (SHA-256 38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9) and a Linux 6.18 compatibility port. The importer extracts only drivers/input/touchscreen/focaltech_touch_mi, applies the Action #203 optional-AVDD correction, converts the legacy I2C probe/remove and procfs APIs, replaces downstream DRM notifier calls with the mainline FB notifier path, and replaces removed set_fs/vfs_read with kernel_read.
- The FTS driver is wired through the root touchscreen Kconfig/Makefile and production config as built-in CONFIG_TOUCHSCREEN_FTS_MI=y; CONFIG_FB=y supplies the notifier compatibility path. The generic EDT driver no longer claims the FT8719 compatible.
- All five EBBG DTBs now use the Action #203 OF compatible focaltech,focal and its expected GPIO, regulator, project-name, display-coordinates, timeout and cutoff-power properties. The five FTS nodes use separate FTS pinctrl states: GPIO31 IRQ pull-up/falling-edge active state and GPIO32 reset active-high, with safe suspend pull-down/output-low state. NVT retains its own separate IRQ configuration.
- Added check_beryllium_fts_port.py and extended ten-DTB validation to reject the generic EDT-only FTS binding or incomplete vendor properties. The recovery build imports the source before Kconfig/configuration; the KGSL and standalone ten-DTB workflows were also updated to import it before any make invocation because the root Kconfig references the imported directory.
- Display-handoff implementation now addresses the SDM845 DPU v4 review hazards: DPU RM/INTF handles are initialized and bootloader scanout is disabled/quiesced using raw line-count stabilization before the display IOMMU attaches. The MDP RCG uses no-init-park together with CLK_IS_CRITICAL; Linux 6.18 clock-core checks verify critical registration acquires prepare/enable references recursively on the selected parent and that clk_disable_unused preserves those references. The no-init-park operation is therefore not used alone.
- CI dependency corrections: KGSL link-check #63 failed before configuration because it had not imported the FTS Kconfig directory; the workflow now imports the pinned source before running olddefconfig. Standalone DTB audit #21 failed because ld.lld was missing from host packages. Audit #22 then exposed a second independent issue: checkout omitted recursive submodules, leaving drivers/gpu/kgsl/Kconfig absent. The workflow now installs lld and checks out recursive submodules; audit #23 is the rerun.
- Preboot source gate #342 passed, including Python syntax, FTS binding/configuration, display-handoff, clock-parent lifetime, and rollback checks. Recovery build #402 and KGSL link-check #65 were still running at this update; their kernel compile/link outcomes are not yet claimed.
- The recovery ZIP contains tools/restore_previous_boot.sh. It restores and verifies the exact pre-install boot snapshot; it does not fetch or contain a factory-stock boot image. A true factory-stock restore requires the actual stock boot.img (and matching vbmeta/AVB evidence where applicable). The current boot-chain audit still has no stock boot candidate or runtime boot-to-HOME evidence.
- Physical boot status remains FAILED / not accepted: the previously tested build still produced POCO logo then black screen, without bootanimation or HOME. No boot success or flash approval is inferred from source gates, compilation, or package audits.


## Superseding implementation check — 2026-12-25

- Build #402 failed in the DPU translation unit at the local identifier `current`: the kernel's `current` macro expands to `get_current()`, producing a conflicting function declaration under Clang. The line-counter local is renamed to `line_count_now`; this is a compile fix, not a display runtime pass.
- The display-handoff path remains ordered as DPU RM/INTF discovery, proof that an active line counter advances, timing-engine disable, five stable raw line-count samples, disabled-state confirmation, then display IOMMU attach. SDM845 DPU v4 status is not treated as a frame-drain signal.
- The MDP root clock still uses no-init-park plus a critical CCF reference to preserve its bootloader-selected parent across unused-clock cleanup. Hardware PLL/GDSC behavior remains unverified.
- The visible display path still has separate unverified stages: DSI host, 10nm PHY, Tianma NT36672A or EBBG FT8719 panel reset/bias/DCS/backlight, DRM connector/modeset, KGSL Adreno 630 with GMU/SQE/ZAP firmware, vendor HWC/gralloc, SurfaceFlinger and Android bootanimation/HOME. Runtime evidence is required; CI cannot certify these.
- Per user instruction, the previous-boot snapshot and restore utility are removed. The source helper `scripts/synthink/restore_previous_boot.sh` is deleted; installer no longer creates a boot snapshot, copies a restore helper, or prints a restore command. ZIP packaging and acceptance now fail if any restore/rollback/previous-boot tool appears.
- Two flashable packages remain the only intended outputs: NVT/Tianma and FTS/EBBG. Each must contain one root `Image.gz-dtb` with exactly five appended board DTBs, no standalone `Image.gz`, no `dtbs/` directory, and no loose `.dtb` files.
- Build #402 did not produce an accepted artifact. New compile, both ZIP acceptance checks and ten-DTB identity audit must pass on the same main commit. The user's physical result remains POCO splash then black screen; bootanimation and HOME are not verified and flash approval remains false.


## Current packaging and compile correction — 2026-12-25

- The previous-boot restore helper is removed from source and both ZIPs. No installer boot snapshot or rollback command remains. The package audit explicitly rejects archive entries matching restore, rollback, previous-boot, or stock-boot names. This is an intentional user-requested removal; maintain an independent known-good recovery image before any future flash.
- Build #402 failed during DPU compilation because `current` collided with the arm64 `current` macro. The local variable was renamed to `line_count_now`; the DPU display-handoff regression checker now expects the corrected identifier. A new build is mandatory before considering the source compile-valid.
- Preboot #342 passed the source gate for its own commit, but that does not override the failed Build #402. The new main commit must pass preboot, kernel/ten-DTB compilation, and both NVT/FTS archive acceptance audits.
- The user's known Tianma/NT36672A handset maps to NVT/Tianma. FTS/EBBG remains a separate hardware variant. Neither package is approved for flashing until CI and device boot-to-HOME evidence are complete.
