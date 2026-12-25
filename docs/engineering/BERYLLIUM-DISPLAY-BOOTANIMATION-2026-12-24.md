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

## MDP clock handoff implementation and remaining risk

- `drivers/clk/qcom/dispcc-sdm845.c` now uses `clk_rcg2_shared_no_init_park_ops` for `disp_cc_mdss_mdp_clk_src`, preventing registration-time parking onto the safe XO source.
- The MDP source is marked `CLK_IS_CRITICAL` so CCF retains the live RCG and its selected parent across `clk_disable_unused()`. This is scoped to the MDP root, not a global `clk_ignore_unused` boot argument.
- This intentionally favors preserving the active bootloader display handoff. It may keep the MDP source/parent powered longer than normal; actual PLL/GDSC and power behavior must be checked on hardware. Do not assume this is a final power-optimized solution.
- `scripts/synthink/check_beryllium_display_handoff.py` checks the no-init-park ops, critical flag, and relevant clock-core semantics. Hardware behavior remains unverified.
- Do not add a global `clk_ignore_unused` boot argument as a production fix.

## Panel and Android graphics checks

- ArrowOS SDM845 common device configuration includes `hwcomposer.sdm845`, `gralloc.sdm845`, `libdisplayconfig.qti`, and the QTI display allocator service. Reference source: `ArrowOS-Devices/android_device_xiaomi_sdm845-common/sdm845.mk` at `abfa9e1dbcad8e857e98aa73ef265a99dbe7a2e2`.
- The kernel ZIP does not replace or modify those Android vendor HAL binaries. DRM/KGSL source compilation alone does not prove the installed HWC/gralloc binaries can use the 6.18 DRM MSM + upstream KGSL interfaces.
- Extended `collect_runtime_evidence.sh` to capture selected graphics properties, composer/allocator services, `/dev/dri`, `/dev/graphics`, `/dev/kgsl-3d0`, DRM connectors, vendor HWC/gralloc/EGL/GSL library hashes and only their device-node/ioctl strings, plus Adreno 630 GMU/SQE/ZAP firmware filenames. The collector is read-only and is useful on the currently working 4.9 kernel as a baseline and on a future 6.18 boot.
- Until that baseline and a 6.18 runtime capture are compared, vendor HWC/KGSL ABI compatibility remains an explicit bootanimation blocker.
- The boot-to-HOME acceptance validator now also requires `display-stack.txt` and identifies the vendor HWC/composer plus gralloc/allocator. A separate `verify_gpu_display_runtime.py` gate requires the KGSL node and driver binding, DRM card, HWC/gralloc, Adreno EGL/GSL libraries, and GMU/SQE/ZAP firmware filenames. The runtime workflow runs both gates and publishes separate reports; source/build PASS cannot substitute for these physical reports.

- Tianma NVT path is present: `panel-novatek-nt36672a.c`, 1080x2246 mode, 4-lane RGB888 video, 200 ms reset delays, DCS init and bias rails. Existing source gate checks the known SynThink 5.4 panel timings/commands.
- EBBG FT8719 DRM panel driver and the FTS touchscreen binding are present at source level. Their electrical sequence still needs runtime validation.
- Production config builds DRM MSM, DPU, DSI host, 10nm PHY and both panel drivers in.
- Installer sets `msm.skip_gpu=1` so DRM MSM does not also claim Adreno while KGSL is enabled. KGSL compile/link success does not prove the vendor Android GPU HAL can use the upstream KGSL ABI or that GMU/SQE/ZAP firmware starts.
- Bootanimation is a SurfaceFlinger/HWC graphics workload, not a kernel panel test. It requires both a functioning DPU/DSI/panel path and working Android graphics/userspace. The runtime acceptance gate still requires a completed bootanimation message, active display, and foreground HOME.

## Recovery ZIP utility policy — supersedes prior rollback notes

- The previous-boot restore helper and the installer-created boot snapshot have been removed by explicit user request.
- Neither NVT nor FTS ZIP may contain a restore/rollback/previous-boot/stock-boot utility. The installer must not create a boot snapshot, copy a restore helper, or print a rollback command.
- The two read-only diagnostic collectors remain separate: one for recovery pstore/last_kmsg evidence after a failed boot, and one for Android runtime display/GPU evidence after Android starts. They are not restore tools.
- Because the in-package rollback path was deliberately removed, preserve an independently verified recovery image before any future flash. Do not describe the SynThink ZIP as self-restoring.

## Acceptance gates

- [x] Two package variants only: NVT and FTS.
- [x] Each package layout contract: one root `Image.gz-dtb` containing five appended DTBs; no `dtbs/`, standalone `.dtb`, or separate `Image.gz`.
- [x] ZIP includes AnyKernel3 tools; no previous-boot restore helper or boot snapshot is included.
- [x] Build #325, preboot #268, ten-DTB identity audit #327, ZIP acceptance #344, KGSL link #44 passed on the earlier commit `dd9e26adc5`; later display/rollback commits require fresh CI.
- [ ] Compile and all source tests after DPU v4 handoff change.
- [ ] MDP root-clock parent lifetime fix and regression gate.
- [ ] Fresh NVT and FTS package acceptance after all source changes.
- [ ] Real Beryllium pstore/last_kmsg capture after a failed boot, or ADB runtime capture if Android starts.
- [ ] Physical bootanimation completion, active display, touch, and HOME foreground.

## Release decision

Do not flash the current experimental packages. The DPU quiescence source change is not yet compiled; the MDP root-clock handoff remains unresolved; runtime KGSL/GPU HAL and Android display presentation remain unverified. A green CI run cannot prove bootanimation or HOME.


## Latest source/CI status — 2026-12-24

- The DPU v4 quiescence was hardened further: an interface is only disabled if `get_status()` first identifies an enabled timing engine and raw line count advances over a 1 ms interval. After disabling, five stable raw line-counter samples are required, then `get_status()` must report disabled. If progress/stop cannot be proven, DPU initialization fails before display IOMMU attach.
- `get_status()` is used only for active/disabled state checks; it is not polled as a frame-completion signal on SDM845 core v4.
- Source regression checker now verifies active-line proof, disable ordering, stable drain, v4 semantics, and MDP clock parent retention.
- Preboot #285 at commit `b053846330` failed because it ran an older version of the new checker that expected two line-counter reads; the implementation was subsequently strengthened to require the active-progress read before disable and the drain read after disable. The next preboot run #287 and build #342 at commit `cd741af0a4` are pending; no fresh artifact is yet accepted.
- Physical status remains failed: POCO logo then black screen. Neither bootanimation nor HOME is verified.


## Superseding implementation check — 2026-12-25

- Build #402 failed in the DPU translation unit at the local identifier `current`: the kernel's `current` macro expands to `get_current()`, producing a conflicting function declaration under Clang. The line-counter local is renamed to `line_count_now`; this is a compile fix, not a display runtime pass.
- The display-handoff path remains ordered as DPU RM/INTF discovery, proof that an active line counter advances, timing-engine disable, five stable raw line-count samples, disabled-state confirmation, then display IOMMU attach. SDM845 DPU v4 status is not treated as a frame-drain signal.
- The MDP root clock still uses no-init-park plus a critical CCF reference to preserve its bootloader-selected parent across unused-clock cleanup. Hardware PLL/GDSC behavior remains unverified.
- The visible display path still has separate unverified stages: DSI host, 10nm PHY, Tianma NT36672A or EBBG FT8719 panel reset/bias/DCS/backlight, DRM connector/modeset, KGSL Adreno 630 with GMU/SQE/ZAP firmware, vendor HWC/gralloc, SurfaceFlinger and Android bootanimation/HOME. Runtime evidence is required; CI cannot certify these.
- Per user instruction, the previous-boot snapshot and restore utility are removed. The source helper `scripts/synthink/restore_previous_boot.sh` is deleted; installer no longer creates a boot snapshot, copies a restore helper, or prints a restore command. ZIP packaging and acceptance now fail if any restore/rollback/previous-boot tool appears.
- Two flashable packages remain the only intended outputs: NVT/Tianma and FTS/EBBG. Each must contain one root `Image.gz-dtb` with exactly five appended board DTBs, no standalone `Image.gz`, no `dtbs/` directory, and no loose `.dtb` files.
- Build #402 did not produce an accepted artifact. New compile, both ZIP acceptance checks and ten-DTB identity audit must pass on the same main commit. The user's physical result remains POCO splash then black screen; bootanimation and HOME are not verified and flash approval remains false.


## Current installer policy correction — 2026-12-25

The user explicitly requested removal of the previous-boot restore utility. The source helper has been deleted. Both NVT and FTS installers no longer create a boot snapshot, copy a restore script, or print a rollback command. The ZIP workflow must reject any restore/rollback/previous-boot/stock-boot helper in either archive. This intentionally means there is no automatic rollback path in these ZIPs; maintain an independently verified recovery image before any future flash.

The latest recovery Build #402 did not complete: compilation failed because a local variable named `current` in `dpu_kms.c` collided with the arm64 `current` macro. The source now uses `line_count_now`, and the display source checker was updated accordingly. This fix is not validated until a fresh kernel build and package audits pass.

The display path remains unverified on hardware: MDP clock handoff, DPU v4 scanout quiescence, DSI host/PHY, selected panel/backlight, DRM connector, SurfaceFlinger/HWC, KGSL/GMU/SQE/ZAP firmware and Android GPU HAL all remain in the boot-to-animation chain. The known physical result remains POCO splash then black screen; bootanimation and HOME are not confirmed.


## Re-audit — 2026-12-25 (main)

- [x] Rechecked the current recovery installer: it uses one root `Image.gz-dtb`, preserves the installed ROM ramdisk via AnyKernel3 `dump_boot` / `write_boot`, and contains no boot snapshot, previous-boot restore command, or restore-helper copy.
- [x] Confirmed the deleted `scripts/synthink/restore_previous_boot.sh` is absent from the current `scripts/synthink/` directory.
- [x] Recovery ZIP assembly has explicit archive-name rejection for restore/rollback/previous-boot/stock-boot entries and rejects installer snapshot/restore tokens. The two diagnostic collectors are read-only and are not restore utilities.
- [ ] No new ZIP has been produced from the latest source: recovery build #409 (run `51698874675`) failed while compiling the imported FTS driver in `drivers/input/touchscreen/focaltech_touch_mi/focaltech_core.c`. Reported failures include missing pinctrl/GPIO declarations, obsolete DRM notifier types/constants, and an incompatible `proc_ops` generic association. ZIP packaging and acceptance were therefore skipped.
- [x] Fixed a separate malformed Python conditional in `.github/workflows/beryllium-artifact-acceptance.yml` in commit `d2c9d3918e808faf5c0a3d452a08f6d70930ae35`; this corrects the audit script but does not imply that an archive has passed it.
- [ ] Current intended package shape remains two panel-specific ZIPs (NVT/Tianma and FTS/EBBG), each with exactly one root `Image.gz-dtb` containing five appended board DTBs. They are not five separate board ZIPs.
- [ ] The latest ZIP acceptance and ten-DTB identity workflows were skipped because the build failed. The current main branch has no newly accepted recovery ZIP from this build.
- [ ] Source-level display handoff checks cover MDP/DPU ordering, DSI/PHY/panel and Android display handoff requirements; these do not prove a live panel or Android graphics stack.
- [ ] No current runtime evidence directory is present. POCO splash -> black screen remains the last physical result; completed bootanimation, active SurfaceFlinger display, and foreground HOME remain unverified. No ZIP is approved for flashing.


## Follow-up full display-path re-audit — 2026-12-25

Audited the current `main` source after commit `73dfe19e9c29f2d450867a44277053d14884ecd2`.

### Verified in source (not a device boot result)

- [x] Production config explicitly enables `CONFIG_DRM_MSM=y`, `CONFIG_DRM_MSM_DPU=y`, `CONFIG_DRM_MSM_DSI=y`, `CONFIG_DRM_MSM_DSI_10NM_PHY=y`, and both `CONFIG_DRM_PANEL_NOVATEK_NT36672A=y` and `CONFIG_DRM_PANEL_EBBG_FT8719=y`.
- [x] Production config enables Qualcomm KGSL and upstream KGSL for Adreno; installer sets `msm.skip_gpu=1` so DRM MSM does not claim Adreno simultaneously. This is intended single-owner separation (DRM MSM still owns DPU/DSI; KGSL owns GPU).
- [x] Beryllium DPU KMS source creates resource-manager INTF handles before the display-MMU attach. For any active timing engine it proves the raw line counter advances, disables timing, waits for five stable raw line-counter samples (bounded by 100 ms), verifies timing disabled, and only then attaches the display IOMMU domain.
- [x] DPU INTF source confirms SDM845 core v4 reads `INTF_TIMING_ENGINE_EN` for status; raw `INTF_LINE_COUNT` is used for the drain check. This avoids treating the v5+ status bit as frame completion.
- [x] MDP root RCG source uses no-init-park shared RCG ops and `CLK_IS_CRITICAL` to retain the bootloader-selected root clock/parent across unused-clock cleanup. Actual PLL/GDSC behavior is still hardware-dependent.
- [x] NVT/Tianma NT36672A panel source includes regulator rails, reset sequence, DCS initialization and the expected 1080x2246 panel mode.
- [x] EBBG FT8719 panel source includes regulator rails, reset sequencing and vendor DSI initialization commands.
- [x] Runtime boot-to-HOME validator requires Android boot completion, SurfaceFlinger running, bootanimation completion, resolved HOME equal to resumed foreground activity, active display, HWC/gralloc identification, and a touchscreen. A separate GPU/display runtime validator is invoked for KGSL, GPU nodes and firmware.

### Current hard blockers

- [ ] The latest full kernel build #409 (run `51698874675`, source commit `be9aeb93c7c93550b5b2769216637acfa73971f1`) fails while compiling the imported FTS driver. Exact compiler failures: missing pinctrl consumer declarations (`devm_pinctrl_get`, `pinctrl_lookup_state`, `pinctrl_select_state`), missing OF GPIO declaration (`of_get_named_gpio_flags`), removed/incompatible legacy DRM blank notifier types/constants (`drm_notify_data`, `DRM_EVENT_BLANK`, `DRM_BLANK_*`), and incompatible `proc_ops` generic association. The build does not reach ZIP assembly.
- [ ] Consequently, recovery ZIP acceptance #423 and ten-DTB identity audit #406 are skipped; there is no fresh accepted NVT/FTS ZIP pair from the latest source.
- [ ] The last successful preboot source-only gate (#349) is not a kernel build or a hardware display test. The later documentation/acceptance-workflow commits do not resolve the FTS compiler failures.
- [ ] There is no `device-evidence/runtime/` capture for the 6.18.70 candidate. The runtime workflow explicitly blocks without the device-captured files.
- [ ] The last reported physical outcome remains POCO splash followed by black screen. No evidence proves panel modeset, Android bootanimation completion, HOME foreground, touchscreen operation, or KGSL/vendor GPU HAL compatibility on 6.18.

### Required next acceptance sequence

1. Port FTS to Linux 6.18 APIs and replace/remove the obsolete DRM blank notifier integration with a supported display power/blank notification path; do not merely silence the compiler or drop suspend/resume behavior.
2. Re-run FTS port checks and the complete kernel + ten-DTB build.
3. Produce both NVT and FTS five-DTB ZIPs, then run archive-content/restore exclusion, checksum, DTB identity, and boot-image/AVB audits on the exact same source commit.
4. Capture a real Beryllium 6.18.70 boot session and pass bootanimation/HOME plus separate KGSL/HWC/gralloc/firmware runtime gates.
5. Only then reconsider flash approval. Source presence and a green CI preflight are not substitutes for physical boot-to-HOME proof.

Release status: **BLOCKED — not flash-approved**.


## Follow-up source audit — 2026-12-25 (Linux 6.18 FTS build correction)

- Latest confirmed build failure (#409, commit `be9aeb93c7`) was not a DPU/display compile failure. It stopped in the dynamically imported SynThink 5.4 Action #203 FTS source at `focaltech_core.c`.
- Exact compile defects from the job log: missing explicit pinctrl consumer and OF-GPIO declarations; downstream DRM blank notifier payload/constants left after the earlier notifier conversion; and the importer had converted a debugfs `file_operations` table into `proc_ops`, while Linux 6.18 `debugfs_create_file()` requires `file_operations`.
- [x] Updated `scripts/synthink/import_fts_touchscreen_54.py` to include `linux/pinctrl/consumer.h` and `linux/of_gpio.h`, convert the FTS blank-notifier payload/action and blank states to mainline FB notifier semantics, and preserve `tpdbg_operations` as `file_operations` for debugfs while converting procfs tables to `proc_ops`.
- [x] Updated `scripts/synthink/check_beryllium_fts_port.py` to explicitly verify those header, FB-notifier, and debugfs/procfs distinctions. This closes the false-positive source-check gap that allowed #409 to pass its FTS preflight before compilation.
- [ ] The exact importer changes are being tested by build #412 on main commit `a40fec309045282119160b0e30bda8615fd0873e`. Do not count them as fixed until that job compiles the FTS translation unit and finishes kernel + ten-DTB build.
- [ ] Build #412 has not yet produced ZIPs; its downstream ZIP acceptance and ten-DTB identity workflows have not run. Earlier acceptance runs were skipped because the parent build failed.
- [x] Rechecked runtime acceptance requirements: the boot-to-HOME validator requires a real Beryllium session running 6.18.70, `sys.boot_completed=1`, SurfaceFlinger running, bootanimation observed and stopped, completed animation evidence in logcat, resolved HOME equal to the resumed foreground activity, an active/connected SurfaceFlinger display, HWC/composer and gralloc/allocator identification, and a touchscreen input device. A separate GPU/display validator requires KGSL device/sysfs/driver binding, DRM card, HWC/gralloc, Adreno EGL/GSL and GMU/SQE/ZAP firmware evidence.
- [ ] No `device-evidence/runtime/` capture is present in this repository at this audit. Thus physical bootanimation completion, working HOME display, and touch are not proven. The known device result remains POCO splash then black screen.
- [ ] Display source checks remain source-level only: DPU resource/INTF discovery and bootloader scanout quiescence before display IOMMU attach; SDM845 DPU v4 raw line-counter drain; MDP RCG live-parent preservation; then DSI host/10nm PHY, panel reset/bias/DCS/backlight, DRM modeset, SurfaceFlinger/HWC/gralloc and Adreno acceleration. Hardware timing, selected panel, vendor HAL ABI and full Android presentation still require device evidence.
- [x] Main-only policy maintained; no extra branch created.


## Latest CI correction — 2026-12-25

- Build #412 on `a40fec3090` failed in the import step before compilation: the FTS vendor source does not contain the assumed `#include "focaltech_core.h"` insertion anchor. This is a source-importer defect, not a kernel/display result.
- [x] Commit `991ee234ca09c8c7627de7bcfddc13dfa2af7cc9` replaces that assumption with insertion at the first actual include directive and fails closed if the source has no include block.
- [ ] Build #413 on `991ee234ca09c8c7627de7bcfddc13dfa2af7cc9` is queued/running. Until its importer, compile, ten-DTB build and ZIP packaging steps finish successfully, no new recovery ZIP is accepted.
- [ ] ZIP acceptance and ten-DTB identity audit remain skipped for failed parent builds; the next successful build must trigger both audits.

## CI failure and corrective action — 2026-12-25 (latest)

- Build #414 / run `51705015871`, commit `7f8d97ade831ca30b3f730a4ebf3242e2771829a`, failed in the FTS import/port step before dependency installation, LLVM installation, kernel configuration, kernel compilation, DTB compilation, or ZIP packaging.
- The job log reports only `FTS core still references downstream DRM notifier API`; it does not print the token or source line, despite the importer's intended detail message. The diagnostic was therefore changed in commit `e66118ca3ec7f437f2578a99033f2e09dac5206a` to emit the exact remaining token names and source lines using an unambiguous representation.
- [ ] Await a fresh main-branch run to capture the actual residual source references. Do not remove notifier behavior or weaken the gate until those references are identified and the callback semantics are preserved.
- Build #414's dependent ZIP acceptance and DTB identity audit were skipped. No kernel, DTBs, or flashable ZIPs were produced by that run.
- [ ] Packaging still violates the user's explicit single-ZIP requirement: `.github/workflows/beryllium-recovery-zips.yml` currently creates two packages (NVT and FTS), each with five DTBs. This must be redesigned as one ZIP containing exactly the intended five board DTBs; do not combine both panel families into ten DTBs or create separate ZIPs.
- [ ] The package workflow must also be corrected to the user's specified final layout only after the panel/DTB selection contract is validated. The current installer includes no restore helper, and the workflow rejects restore/rollback entries.
- [ ] No runtime evidence exists proving the 6.18.70 candidate reaches bootanimation completion or HOME. The previously reported device result remains POCO splash followed by black screen. Source audits and preboot gates are not physical boot proof.
- Release status: **BLOCKED — not flash-approved**.


## FTS notifier follow-up — 2026-12-25

- Recovery Build #415 ran the pinned SynThink 5.4 Action #203 source importer and exposed the exact remaining downstream token: `event == DRM_EVENT_BLANK` at the FTS screen-blank callback. The prior conversion only covered `evdata->event == DRM_EVENT_BLANK`; this callback receives the notifier action as its separate `event` argument.
- Targeted importer correction now maps that remaining action comparison to `event == FB_EVENT_BLANK`, matching the mainline framebuffer notifier callback contract. The FTS source checker also explicitly rejects any remaining `DRM_EVENT_BLANK` or `DRM_BLANK_` token.
- This is a narrow source-port correction only. Build, DTB compilation, ZIP creation, package acceptance, and hardware boot are not yet validated.
- Packaging remains a known requirement mismatch: current workflow still emits two panel-specific ZIPs. User requires exactly one flashable ZIP containing five DTBs directly in the archive; do not claim this is satisfied or produce a ten-DTB substitute.
- Previous-boot restore/snapshot tools remain prohibited and must stay absent.


## FTS notifier correction — 2026-12-25 (main)

- Recovery Build #415 (run 51708572643, commit 336198aaf97c9694b38360e4284683073c024f99) failed in the source import stage before LLVM installation, kernel compilation, DTB compilation, or ZIP packaging.
- Exact remaining source reference was `event == DRM_EVENT_BLANK` at imported `focaltech_core.c:1926`. The earlier importer replacement only matched `evdata->event == DRM_EVENT_BLANK`, so it did not convert this actual callback expression.
- Commit `1b480c94c4bdc0274449e0cb0727ab66a2220976` adds the exact `event == DRM_EVENT_BLANK` to `event == FB_EVENT_BLANK` conversion. This is a targeted API translation; it does not remove the notifier callback.
- Fresh Build #416 and dependent audits must pass before claiming the FTS driver compiles. The new commit has not yet been validated by CI at the time of this note.
- Packaging remains noncompliant with the one-ZIP requirement: the current workflow still emits separate NVT and FTS ZIPs and assembles ten panel-specific DTBs across them. Do not flash either output as the requested final package. The package workflow must be consolidated to one ZIP with the requested five-board DTB payload.
- No device runtime evidence exists for bootanimation completion or HOME on 6.18.70. The current candidate remains not approved for flashing.


## Single-package correction — 2026-12-25 (main)

- The recovery workflow now emits only one archive: `SynThink-6.18.70-Beryllium-nvt-5DTB-AnyKernel3-TEST.zip`, with the five Tianma/NVT board DTBs appended to one root `Image.gz-dtb`. It no longer loops over NVT and FTS to create two separate archives.
- The package selection is deliberately Tianma/NVT because the known-good Beryllium display evidence identifies the installed panel as Tianma NT36672A and the previously observed touch device as NVT. This single package does not claim EBBG/FTS-panel DTB coverage.
- The ten-DTB compile/identity audit can still validate both source DTB families, but the requested flashable artifact is one ZIP with exactly five board DTBs. The ZIP acceptance workflow has been changed to require exactly one NVT archive and parse exactly five FDTs.
- Workflow and acceptance edits are committed on main, but the revised package contract has not yet completed a fresh Actions run. Do not flash until the new build and ZIP acceptance pass.
- FTS source portability is a separate source/build gate. The targeted notifier conversion was committed; Build #419 was already queued against an intermediate revision and must be inspected separately. No 6.18 physical boot, bootanimation, or HOME success is claimed.


## Latest CI correction — 2026-12-25

- Single-package Build #420 (run 51708754113) successfully imported and ported the pinned Action #203 FTS source, then failed in the FTS checker itself: the checker file contained a literal escaped newline in a Python expression and raised SyntaxError. No LLVM install, kernel compile, DTB build, or ZIP assembly ran.
- Commit `51d82c3bf6e2532c89da61cdc0fae05d46c1e7e0` fixes the checker expression using a valid parenthesized multiline condition. This is a checker syntax correction; it is not evidence of FTS compilation.
- Single-package Build #421 (run 51708872283) is queued/running on that correction. Wait for the complete job and the dependent acceptance audit before declaring build or packaging success.
- The one-ZIP packaging workflow and acceptance contract now both target one NVT/Tianma archive with exactly five board DTBs. The current panel-specific package intentionally does not certify EBBG/FTS-panel DTB support.
- Device boot remains unverified: no evidence yet for display initialization, bootanimation completion, or HOME. Flash approval remains false.

## Full re-audit after Build #421 — 2026-12-25

### CI results (exact main revision `51d82c3bf6e2532c89da61cdc0fae05d46c1e7e0`)

- [x] FTS source import and its source-level checker completed successfully.
- [x] Pinned LLVM 23.1.8 installation and kernel configuration completed.
- [x] Preboot source readiness gate #360 passed; this is source/config validation only, not a kernel build or device boot.
- [x] KGSL link check #78 passed; this is a KGSL archive/link check only.
- [ ] Full kernel build #421 failed while compiling the dynamically imported FocalTech driver:
  - `focaltech_core.c:1638`: `of_get_named_gpio_flags()` is absent from Linux 6.18 `include/linux/of_gpio.h`; that header exposes `of_get_named_gpio()` only.
  - `focaltech_core.c:1926`: `FB_EVENT_BLANK` is absent from Linux 6.18 `include/linux/fb.h`.
- [ ] DTB compilation, image assembly, ZIP creation, and archive audit were skipped because kernel compilation failed. Acceptance audit #434 was skipped for the same reason.
- [ ] Build #421 produced no accepted flashable ZIP. Do not flash.

### Additional FTS notifier finding

- The prior importer maps the vendor DRM blank event to the framebuffer notifier API, but the current Linux 6.18 `include/linux/fb.h` does not define `FB_EVENT_BLANK`.
- The same header provides no-op inline `fb_register_client()` / `fb_unregister_client()` stubs unless `CONFIG_FB_NOTIFY` is enabled. The production config and build assertions currently check `CONFIG_FB=y`, not `CONFIG_FB_NOTIFY=y`.
- Therefore, merely fixing the missing symbol or forcing the FTS object to compile would not prove that the screen-blank callback is actually registered or receives display power transitions. A real supported display-to-touch power/blank integration must be implemented and runtime-verified; do not silence the callback or claim FTS suspend/gesture behavior works.
- The current package is intentionally NVT/Tianma-only, but the build still imports and compiles FTS and requires `CONFIG_TOUCHSCREEN_FTS_MI=y`. This makes an unrelated FTS compile defect block the NVT package and is a build-graph mismatch to resolve deliberately, without silently dropping a user-required FTS feature.

### Display / bootanimation / HOME audit

- [x] Production configuration requests built-in MSM DRM, DPU, DSI host, DSI 10nm PHY, Tianma NT36672A panel, EBBG FT8719 panel, and Qualcomm KGSL.
- [x] Source checker verifies DPU resource/INTF discovery and quiesces bootloader scanout before display IOMMU attachment. On SDM845 DPU v4 it uses raw INTF line-counter stability, not the v5+ status bit, as the frame-drain condition.
- [x] Source contains the MDP root-clock live-parent preservation change and Tianma NT36672A regulator/reset/DCS initialization with the 1080x2246 mode.
- [ ] These are source-level checks only. The build has not completed, so no compiled kernel/DTB can be inspected as a candidate artifact.
- [ ] No device evidence proves the full chain: selected Beryllium DTB -> MDP clocks -> DPU -> DSI host/10nm PHY -> Tianma panel rails/reset/DCS/backlight -> DRM connector/modeset -> KGSL/Adreno firmware -> vendor HWC/gralloc -> SurfaceFlinger -> completed bootanimation -> HOME foreground.
- [ ] There is still no valid 6.18.70 runtime capture proving `sys.boot_completed=1`, bootanimation observed and stopped, active display, SurfaceFlinger/HWC/gralloc, touch input, and HOME as the resumed foreground activity. The last reported physical result remains POCO logo followed by black screen.
- Release remains **BLOCKED — not flash-approved**.

### BakaSU pin audit

- The main-branch `KernelSU` gitlink currently pins `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`, and the workflow asserts that exact SHA.
- The requested reference SHA `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd` is a different commit; its visible commit change is manager translation updates, not the kernel-side Manual Hook implementation. Do not claim the gitlink equals the requested reference SHA.
- The production config does set `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`; the exact requested reference-vs-kernel-submodule relationship still needs an explicit source/ancestry audit before claiming exact commit parity.


## Re-audit and production scope correction — 2026-12-25

### Build #421 failure and response
- Build #421 (run `51708872283`, commit `51d82c3`) passed source import, pinned LLVM installation, source regression checks and kernel configuration, then failed compiling the imported FTS driver. Exact compiler errors:
  - `focaltech_core.c:1638`: `of_get_named_gpio_flags()` is no longer declared by Linux 6.18 `include/linux/of_gpio.h`; only `of_get_named_gpio()` is exposed.
  - `focaltech_core.c:1926`: `FB_EVENT_BLANK` is not defined in Linux 6.18 `include/linux/fb.h`; mainline has no equivalent legacy blank event in this header.
- Do not describe the Action #203 FTS driver as Linux 6.18 build-validated. It is not part of the current production artifact.
- The production hardware target is the device-confirmed Tianma NT36672A + NVT/NT36xxx path. The production config now explicitly disables EBBG FT8719 and generic EDT FT5x06, and no longer imports/builds the unvalidated FTS MI driver. The FTS source/DTBs remain separate research material, not production support.
- Production recovery workflow now compiles the five NVT/Tianma DTBs only, validates their board/MSM identity, and assembles one NVT ZIP. The package is one root `Image.gz-dtb` whose payload is a gzip kernel followed by exactly five concatenated FDTs; no `dtbs/` directory or standalone `.dtb` files are packaged. The acceptance workflow requires exactly one ZIP and parses exactly five FDTs.
- Current board tuples: P0 v2 (60/131072), P0 v2.1 (60/131073), P1 v2.1 (61/131073), P2 v2.1 (62/131073), MP v2.1 (69/131073).

### Display-to-HOME chain audit
- Static source gates cover: Beryllium DTB panel node and supplies/reset/backlight; NVT I2C 0x62, IRQ/reset GPIO and pinctrl; Tianma NT36672A 1080x2246 DSI video mode and DCS initialization; MSM DRM + SDM845 DPU; DSI host + 10nm PHY; DPU bootloader-splash quiescence using the SDM845 v4 raw line counter before display IOMMU attach; and the MDP root RCG/parent clock hold across `clk_disable_unused()`.
- Runtime evidence collection now records actual `card*-DSI-*` connector status and modes in `drm-connectors.txt`. Runtime acceptance requires a connected DSI connector advertising 1080x2246, active SurfaceFlinger display, HWC and gralloc identification, BootAnimation start/completion evidence and stopped bootanim service, `sys.boot_completed=1`, and the resolved HOME activity actually resumed in foreground.
- The runtime validator is evidence-based: source checks do not prove panel light-up or bootanimation/HOME. The runtime workflow correctly blocks when `device-evidence/runtime/` is absent. No physical 6.18.70 boot-to-HOME evidence has been supplied or accepted yet.

### Current CI and release boundary
- Production Build #436 (run `51719417425`, commit `563af1e`) is the first build after removing the unbuildable FTS driver from the NVT production path. It must finish kernel compilation, five NVT DTBs, single-ZIP assembly and upload.
- Preboot source readiness #373 (run `51719417444`) and boot/AVB audit #80 (run `51719417420`) are still running at this note.
- Runtime boot-to-HOME #14 (run `51719417463`) is not physical boot evidence; it runs the fail-closed evidence gate. The latest runtime workflow also requires `drm-connectors.txt`.
- BakaSU remains configured as built-in KSU + Manual Hook in the production config, but runtime root/manager behavior has not been tested on a 6.18.70 device.
- Restore/previous-boot functionality remains excluded; source and ZIP acceptance checks reject restore/rollback artifacts.
- Release status remains **NOT APPROVED TO FLASH** until Build #436 and the ZIP acceptance audit pass, and a real POCO F1 session proves DSI-connected 1080x2246 output, completed bootanimation and foreground HOME.

## Follow-up hardening — NVT-only build graph

- The production artifact is specifically the user's known-installed NVT/Tianma configuration. The current recovery workflow does not import the Action #203 FTS driver; the production config safety checker explicitly rejects `CONFIG_TOUCHSCREEN_FTS_MI=y`.
- Added a second post-`olddefconfig` assertion that fails if `CONFIG_TOUCHSCREEN_FTS_MI=y` is enabled. This prevents an unvalidated legacy FTS notifier from entering the NVT-only build by an accidental Kconfig dependency.
- Added `docs/engineering/**` to the workflow path filter so engineering audit changes can trigger a fresh end-to-end CI run.
- The old Build #421 FTS compile errors remain documented as a historical failure of that revision. They are not addressed by pretending the FTS port works; this NVT/Tianma artifact excludes FTS by design. A separate FTS-capable package must wait for a genuine Linux 6.18 display/power notifier implementation and its own validation.
- This change does not change the DPU/DSI/panel implementation. Bootanimation and HOME remain unverified until the rebuilt image boots on the actual Beryllium device and the runtime validator captures successful Android boot completion.


### Orphan FTS Kconfig reference found in Build #439
- Build #439 (run `51719543735`, commit `1a4d971`) passed dependency installation, LLVM installation, all source regression tests and source preflight, then stopped during `olddefconfig`: `drivers/input/touchscreen/Kconfig:1434` still sourced missing `drivers/input/touchscreen/focaltech_touch_mi/Kconfig`.
- The matching stale `obj-$(CONFIG_TOUCHSCREEN_FTS_MI) += focaltech_touch_mi/` entry also remained in the touchscreen Makefile. Both orphan integration lines have now been removed on main (Kconfig commit `7d18198d`, Makefile commit `6a0a0452`). This aligns the root build graph with the explicitly NVT-only production config; it does not remove or alter the NVT/NT36xxx driver.
- Build #440 and its preboot checks must validate the Kconfig cleanup. Kernel compilation, five DTB compilation, ZIP creation and package audit remain unproven until that new run completes.


## Re-audit status — 2026-12-25 03:50 UTC

### Production graph and CI corrections
- The current production artifact is NVT/Tianma only. The imported Action #203 FTS driver is explicitly excluded from the production config because its Linux 6.18 port failed compilation (\`of_get_named_gpio_flags\` undeclared; \`FB_EVENT_BLANK\` absent from mainline headers). Do not claim FTS/EBBG support in this artifact.
- Build #439 (run \`51719543735\`, commit \`1a4d971\`) passed all 120 Python source tests, BakaSU hook audit, NT36xxx touchscreen checks, Tianma panel checks, DPU display-handoff checks, and five board-revision checks. It then failed at \`olddefconfig\` because the root touchscreen Kconfig still sourced the now-absent \`focaltech_touch_mi/Kconfig\`; the corresponding stale Makefile object entry also remained.
- Both orphan references have now been removed: Kconfig commit \`7d18198db8156e1537c1b6d0fd307193f943e2f2\`, Makefile commit \`6a0a04521da1e396080ff0027451906f1ef2b8ae\`. This removes only the unvalidated FTS build edge; the production NT36xxx/NVT driver stays enabled.
- Latest production Build #444 (run \`51719758490\`, commit \`15bedcae51d514fbe318df0cbc430f2c756abf99\`) is running after those corrections. It has checked out the exact main revision and is installing build dependencies; no kernel compile, DTB compile, ZIP or upload result is available yet.
- Preboot source readiness #380 (run \`51719743192\`) is still running on the revision with the orphan references removed. Earlier preboot #377 passed before the Kconfig/Makefile cleanup.

### Display and Android path re-check
- Source inspection confirms the SDM845 DPU match selects the SDM845 DPU 4.0 catalog; its INTF_1 is DSI controller 0. The SDM845 DSI0 host maps at \`0xae94000\`, its PHY compatible is \`qcom,dsi-phy-10nm\`, and the Beryllium common DTS enables DSI0/PHY and links the four-lane endpoint to the panel.
- The selected panel node matches \`tianma,fhd-video\`; the built-in NT36672A driver provides the 1080x2246 mode, DCS init sequence, reset GPIO, vddio/vddpos/vddneg rails and WLED backlight. The NVT touchscreen node is at I2C 0x62 with its reset/IRQ GPIO and pinctrl setup. These are source/config findings, not proof of electrical operation.
- The DPU handoff code and its source checker pass: it creates DPU INTF resources, proves a live line counter, disables the bootloader splash timing engine, waits for stable raw SDM845 DPU v4 line-counter samples, then attaches the display IOMMU. The MDP root RCG is held through \`clk_disable_unused()\`. Hardware clock, PLL, IOMMU and panel light-up still need a physical boot.
- \`msm.skip_gpu=1\` is not merely a ZIP string: \`adreno_device.c\` declares the \`skip_gpu\` module parameter and skips Adreno DRM driver registration when set; the installer patches this argument so KGSL is the single Adreno owner while DRM MSM retains DPU/DSI.
- Runtime acceptance #17 (run \`51719702796\`) now passes the collector/parser regression tests, including DSI connector/mode fixtures, then correctly returns BLOCKED because \`device-evidence/runtime/\` is absent. There is still no real 6.18.70 device capture proving connected DSI at 1080x2246, completed bootanimation, SurfaceFlinger, foreground HOME and touch input.

### Current decision
- One test ZIP with a single root \`Image.gz-dtb\` containing exactly five NVT/Tianma DTBs remains the intended package. No \`dtbs/\` directory, separate panel ZIP, or restore/rollback utility is intended.
- BakaSU built-in Manual Hook source/config audit passed in Build #439, but root/manager operation has not been verified on a running 6.18.70 device.
- Status remains **NOT APPROVED TO FLASH** until Build #444 completes all compile/package stages, the single-ZIP acceptance audit passes, and the physical runtime gate proves bootanimation completion and HOME.


### Latest recheck — 2026-12-25 03:52 UTC
- Preboot readiness #381 (run `51719817159`, commit `33db5734`) passed the complete source regression suite, production/experiment config boundary, BakaSU Manual Hook checks, NVT touchscreen sequencing checks and runtime collector tests.
- Standalone NVT five-DTB compile audit #35 (run `51719964502`, commit `0a97c751`) passed ARM64 Qualcomm DTB build, all five NVT/Tianma DTB validations and artifact upload.
- Production Build #446 (run `51719924584`, commit `50c3fce7`) passed LLVM installation, source tests and kernel configuration; kernel plus five-DTB compilation is currently running. ZIP validation/assembly and upload have not started.
- KGSL SDM845 compile/link candidate #89 (run `51719867502`) passed source tests and LLVM install; experiment configuration/build is still running. This is compile/link evidence only, not runtime GPU certification.
- The most recent source tree has no `device-evidence/runtime/` files. Physical boot acceptance therefore remains blocked; DSI connector connected + 1080x2246, bootanimation completion and foreground HOME must be captured from an actual 6.18.70 device session.
- Do not flash until Build #446 and the one-ZIP acceptance audit pass and the physical boot-to-HOME gate is satisfied.


### Package format and latest CI — 2026-12-25 03:55 UTC
- The final archive contract has been clarified to match the requested layout: exactly one flashable ZIP containing root `Image.gz-dtb` plus five root-level NVT/Tianma `.dtb` files. No `dtbs/` or `DTB/` directory, no separate panel ZIP, and no restore/rollback tools.
- The five root DTB filenames are `sdm845-xiaomi-beryllium-p0-v2-tianma.dtb`, `p0-v2.1-tianma.dtb`, `p1-v2.1-tianma.dtb`, `p2-v2.1-tianma.dtb`, and `mp-v2.1-tianma.dtb` (with the common prefix). Each root DTB is also appended byte-for-byte to the root `Image.gz-dtb` in Qualcomm board/MSM selection order. The package acceptance workflow verifies both copies are identical, all five board/MSM IDs, panel/touch bindings, exact one-ZIP count and absence of nested DTB directories or restore utilities.
- The package validation shell block briefly became malformed during this change; workflow runs #447–#453 failed before any kernel work. The validation block was repaired in commits `16d9dbe6` and `5791f1f9`. Do not treat those intermediate workflow failures as a completed build or artifact.
- BakaSU submodule now points to the requested Manual Hook reference commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`; the production workflow checks this exact SHA.
- Build #446 (run `51719924584`) was cancelled when package-format changes superseded it; it did not complete kernel compilation. Latest corrected Build #455 (run `51720378876`, commit `5791f1f9`) is running from a clean checkout. No compile/package result is available yet.
- Standalone NVT five-DTB compile audit #35 passed, and preboot #381 passed. These do not replace the full kernel build or flashable ZIP acceptance.
- Runtime evidence directory is still absent. DSI connector status/mode, bootanimation completion, SurfaceFlinger, foreground HOME and touch must be proven on the physical POCO F1 before flash approval.
- Status remains **NOT APPROVED TO FLASH** until Build #455 and its ZIP acceptance audit pass and the physical boot-to-HOME gate passes.


## Packaging and BakaSU reference confirmation — 2026-12-25

- The production ZIP now carries exactly five NVT/Tianma `.dtb` files at the ZIP root (no subdirectory) **and** the same five FDTs appended to the single `Image.gz-dtb` used by AnyKernel. The acceptance audit checks the exact five root filenames, rejects nested DTBs, and byte-compares each root DTB with its corresponding appended FDT. This matches the requested one-ZIP/five-root-DTB layout.
- The kernel submodule is now pinned to the requested BakaSU reference `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`; the build workflow checks that exact SHA before building. The previous pointer `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac` was seven commits behind and lacked the `linux/eventpoll.h` include added by the requested reference.
- Build runs #447–#460 were cancelled or failed while the packaging workflow and submodule pin were being corrected; none produced an approved artifact. The current Build #462 (run `51720840684`, commit `3c9101bfc9e9dc3054005183f6413bb4c6f7e329`) checks out the corrected main revision and is in progress. The separate NVT five-DTB compile audit #39 succeeded on the preceding source revision; Build #462 must still compile the kernel and package the exact ZIP.
- Runtime acceptance #19 is running its collector/parser regression checks, but there is still no uploaded physical runtime evidence directory. The source-level DPU/DSI/Tianma and KGSL ownership checks do not prove that the phone reaches bootanimation or HOME.

## Superseding package contract and current verification — 2026-12-25 04:00 UTC

This section supersedes the earlier 03:55 note that described standalone root-level `.dtb` copies.

### Exact flashable ZIP layout
- The one flashable NVT/Tianma test ZIP contains one root `Image.gz-dtb`; that file is a gzip kernel followed by exactly five appended FDTs in Qualcomm board/MSM selection order.
- The ZIP contains **no standalone `.dtb` files**, no `dtbs/` or `DTB/` directory, no second panel ZIP, and no restore/rollback helper. The installer/ZIP workflow now enforces this exact layout and checks exactly one output ZIP.
- Five appended board variants: `p0-v2`, `p0-v2.1`, `p1-v2.1`, `p2-v2.1`, `mp-v2.1`. The acceptance workflow extracts the appended FDTs from `Image.gz-dtb` and checks board ID, MSM revision, panel and NVT bindings. It does not expect standalone DTB copies.

### Current CI
- Preboot source readiness #383 (run `51720840649`, commit `3c9101bfc9e9dc3054005183f6413bb4c6f7e329`) passed the complete Python regression suite, BakaSU Manual Hook/source checks, production-vs-experiment config boundary, NVT panel/touch sequencing, DPU handoff and collector syntax checks.
- Runtime boot-to-HOME #19 (run `51720840634`, same commit) passed collector/parser regression tests, including AOSP `BootAnimation done` log handling. The physical-evidence step correctly returned BLOCKED because `device-evidence/runtime/` is absent. This is an intentional no-flash gate, not a source-test failure.
- The separate NVT five-DTB compile audit #42 (run `51720962206`, commit `615763f00c720ff95670ff43ed2431b19bb965e9`) is running. YAML parsing and ARM64 configuration have passed; DTB compilation is in progress.
- Production kernel/ZIP Build #466 (run `51720962125`, commit `615763f00c720ff95670ff43ed2431b19bb965e9`) is running from the corrected workflow. At note time, checkout completed and build dependencies were installing; LLVM verification, kernel compilation, DTB packaging, ZIP audit and upload remain pending.
- BakaSU submodule pointer is exactly `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`; production workflow asserts this SHA. `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y` are required, and the kernel source checks the manual `setresuid` and `sys_read` call sites.
- Production artifact remains NVT/Tianma-only, matching the known installed Tianma panel and NVT touchscreen. FTS is not built into this production variant; its legacy notifier port remains separate and must not be described as supported by this ZIP.

### Display-to-HOME acceptance
- Source checks cover MDP root-clock retention, DPU resource/INTF discovery, SDM845 DPU v4 raw line-counter drain before display IOMMU attach, DSI/10nm PHY configuration, Tianma NT36672A power/reset/DCS sequence and NVT touch bindings.
- These checks are source-level only. No actual 6.18.70 phone capture proves DSI connected at 1080x2246, HWC/gralloc, SurfaceFlinger, BootAnimation completion, touch, or HOME in the foreground.
- Release status remains **BLOCKED / NOT APPROVED TO FLASH** until the current full kernel build and exact one-ZIP audit pass, and real device evidence passes both boot-to-HOME and GPU/display runtime validators.

## NT36672A display-clock and bootanimation reference — 2026-12-25

- Rechecked the clock concern against the original upstream Poco F1 Tianma NT36672A panel-driver patch: its DRM mode uses `.clock = 161331` with the same 1080x2246 active area and 40/20/44 horizontal plus 15/2/8 vertical porch timings as the current 6.18 driver.
- That upstream patch explicitly documents a 200 ms panel reset interval as necessary to get Android bootanimation reliably. The current 6.18 panel power-on path retains the 200 ms reset phases.
- The older ROM diagnostic string `1080x2246x60x147160` has not been proven to report the DRM pixel clock. It must not be copied into `drm_display_mode.clock` merely because it appears as the final diagnostic field. Changing 161331 without identifying that field would risk making the 60 Hz mode inconsistent with the validated geometry.
- Decision: keep the upstream-aligned 161331 kHz DRM mode and 200 ms reset sequence. Record the 147160 field's exact meaning as unresolved until a source-level trace or live clock capture identifies it. This is a measurement-semantics review item, not evidence that the current DRM mode is wrong.
- Reference: https://lkml.indiana.edu/2008.3/04473.html (original Novatek NT36672A driver patch for Poco F1/Tianma; mode clock and bootanimation reset timing).
- This remains source-level evidence only. DSI panel light-up, backlight, SurfaceFlinger, bootanimation completion and HOME still require a physical Beryllium boot capture.


## Latest package workflow recovery — 2026-12-25 04:00 UTC

- A sequence of intermediate commits briefly malformed the package workflow's root-DTB comparison block and left duplicate YAML steps after artifact upload. Runs #465 and #467–#469 failed before any job started; they did not compile a kernel or produce an artifact.
- The package workflow has been restored to a syntactically valid revision on main. It copies the five named NVT/Tianma DTBs into the ZIP root, hashes those files, verifies the exact five root filenames, rejects nested DTBs and a `dtbs/` directory, and still embeds the same five FDTs in the one `Image.gz-dtb` flashed by AnyKernel. The acceptance workflow already requires this exact layout and byte-compares each root DTB with its appended copy.
- The BakaSU submodule remains pinned at `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`; the build workflow's pinned-source check matches it. No branch other than main is used.
- Latest Build #470 (run `51721152159`, commit `127d214fe5e6b6195d5353f40dea34fe09c3d53d`) is queued after the workflow repair. It has not yet started its job; kernel compilation, five-DTB packaging, and ZIP acceptance remain pending.
- Independent five-NVT-DTB compile audit #39 passed. Audit #44 is queued on the latest commit.
- Runtime acceptance #19 passed its parser tests (including explicit AOSP BootAnimation completion cases) and correctly blocked because there is no captured POCO F1 runtime evidence directory. No bootanimation or HOME success is claimed.

## Recovery ZIP layout clarification — 2026-12-25

- The single flashable ZIP carries the five unique NVT/Tianma board DTBs as root-level `.dtb` files (no `dtbs/` directory) and also appends those same five DTBs to the root `Image.gz-dtb` payload for Qualcomm bootloader selection.
- These are five unique board variants represented in both accessible root files and the boot payload, not ten different board/panel DTBs. The acceptance audit checks each root-level DTB byte-for-byte against its corresponding appended FDT and rejects extra or nested DTBs.
- The package remains NVT/Tianma only; no second FTS/EBBG panel set is included. Restore/rollback utilities remain forbidden.

## Correction to package layout decision — 2026-12-25 04:01 UTC

The latest archive contract is **one flashable ZIP with five root-level .dtb files and one root Image.gz-dtb**, with no dtbs/ or DTB/ folder and no separate panel ZIPs. Each root-level DTB is byte-identical to its corresponding FDT appended in Image.gz-dtb; the acceptance audit explicitly verifies this relationship and all five board/MSM IDs. This corrects the immediately preceding note that said standalone DTB files were omitted.

- Build workflow assembly and archive checks were repaired in commit 6d44b27724f0dc7efcd9c3f02edafa811b5578b2.
- Latest production Build #471 (run 51721261696, exact source commit 6d44b27724f0dc7efcd9c3f02edafa811b5578b2) is queued. Build #470 on the prior package revision and DTB compile audit #44 are in progress; do not treat either as final validation for #471.
- Five root DTB names: sdm845-xiaomi-beryllium-p0-v2-tianma.dtb, sdm845-xiaomi-beryllium-p0-v2.1-tianma.dtb, sdm845-xiaomi-beryllium-p1-v2.1-tianma.dtb, sdm845-xiaomi-beryllium-p2-v2.1-tianma.dtb, sdm845-xiaomi-beryllium-mp-v2.1-tianma.dtb.
- BakaSU remains pinned to fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd. Source/preboot gate #383 passed; runtime gate #19 passed parser tests but remains blocked because no physical runtime evidence directory exists.
- The kernel/ZIP remains **NOT APPROVED TO FLASH** until a complete build, archive acceptance audit and physical boot-to-HOME evidence all pass.


## Re-audit update — 2026-12-25 04:02 UTC

- The NVT/NT36xxx driver still had legacy `of_get_named_gpio_flags`/GPIO-number operations. Commit `33db5734fe34234417be0b8e6d9cc328f9998d7c` ports it to Linux 6.18 GPIO descriptors (`devm_gpiod_get`, `gpiod_to_irq`, `gpiod_set_value_cansleep`) and adds standard `reset-gpios`/`irq-gpios` properties to all five Tianma DTBs. The matching source/DTB validators were updated.
- Standalone NVT five-board DTB audit #39 (run `51720641545`) passed the five NVT/Tianma DTB compile and board/MSM/panel/touch checks. Later audit #46 is running against the latest package workflow.
- The archive contract now explicitly includes one flashable ZIP, root `Image.gz-dtb`, and exactly five root-level NVT/Tianma `.dtb` files. The five standalone files are byte-compared against the five appended FDTs. No `dtbs/` or `DTB/` directory, no second ZIP, and no restore/rollback tools are allowed. The current package gate validates the exact five filenames and one-ZIP count.
- BakaSU submodule is pinned to requested commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`; the kernel config enables built-in `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`. Manager APK remains separate from the kernel ZIP.
- Production remains NVT/Tianma only because the observed Beryllium panel is Tianma/NT36672A with NVT touch. FTS/EBBG Action #203 is not in this production kernel or five-DTB ZIP; its Linux 6.18 port is not yet validated. Do not describe this package as universal FTS support.
- Latest production Build #471 (run `51721261696`, commit `6d44b277`) and follow-up Build #472 (run `51721350630`, commit `9218a833`) have not yet completed kernel compilation/package acceptance. Build #471 was in LLVM installation when last checked; #472 is queued with non-cancelling concurrency to prevent follow-up commits cancelling the active build.
- Runtime acceptance #19 (run `51720840634`) passed collector/parser regression tests, including the AOSP `BootAnimation done` completion line, but correctly returns BLOCKED because `device-evidence/runtime/` is absent. No real 6.18.70 boot has proved DSI connected at 1080x2246, bootanimation completion, SurfaceFlinger, HOME foreground, KGSL/HWC/gralloc, or touch input.

Release status: **NOT APPROVED TO FLASH** until a full kernel build, exact one-ZIP/five-root-DTB acceptance audit, and physical boot-to-HOME evidence all pass.

## Build #471 and final package contract — 2026-12-25

- Build #471 (run `51721261696`, commit `6d44b27724f0dc7efcd9c3f02edafa811b5578b2`) passed checkout, LLVM 23.1.8 installation, source regression checks and Android 13 Beryllium configuration. The full kernel plus five-board DTB compile is in progress; ZIP assembly and upload have not started.
- The package layout is one flashable ZIP with five root-level NVT/Tianma `.dtb` files and the same five FDTs appended to `Image.gz-dtb`. There is no `dtbs/` directory, separate `Image.gz`, second FTS/EBBG panel set, or restore/rollback tool. The acceptance workflow compares each root DTB byte-for-byte with its appended copy.
- Preboot readiness #383 passed source/config, BakaSU Manual Hook, NVT touch, panel, DPU handoff and MDP clock-preservation checks. These remain source-level checks.
- Boot/AVB audit #85 passed its unit tests but reports stock boot/vbmeta images and candidate boot image are absent from the checkout; structural AVB and repack gates remain blocked.
- Runtime boot-to-HOME #19 passed collector/parser regression tests and correctly returned BLOCKED because no real `device-evidence/runtime/` capture exists. Therefore bootanimation completion, active display, HWC/gralloc, KGSL firmware and foreground HOME remain unverified on hardware.
- No flash approval until the build and ZIP acceptance audit pass and a real Beryllium 6.18.70 boot capture reaches completed bootanimation and HOME.


## Full re-audit — 2026-12-25 04:22 UTC

### Confirmed source and packaging state
- Latest independent five-NVT/Tianma-DTB compile audit #46 (run `51721350556`, commit `9218a833`) completed successfully: YAML parse, ARM64 Qualcomm config, all five DTB compiles, board/MSM identity, panel/touch bindings and artifact upload passed.
- Production Build #471 (run `51721261696`, commit `6d44b277`) is still running. Checkout, LLVM 23.1.8 install, source regression suite and Android 13 Beryllium `olddefconfig` all passed; the kernel + five DTB compile step remains in progress. ZIP assembly and upload have not run. Build #472 (run `51721350630`) is pending behind #471 because the workflow concurrency policy is deliberately non-cancelling.
- Panel driver `DRM_PANEL_NOVATEK_NT36672A` exists in both Kconfig and Makefile; the NVT driver binds `novatek,NVT-ts_mi845`, obtains reset and IRQ via GPIO descriptors, and requests its threaded IRQ. All five NVT/Tianma DTS files expose matching I2C address 0x62, GPIO 32 reset, GPIO 31 IRQ and pinctrl states. Firmware update is compiled out (`BOOT_UPDATE_FIRMWARE=0`); the named firmware config is not a required packaged blob in this driver configuration.
- The common DTS enables MDSS DSI0, DSI0 10nm PHY supply, Tianma panel supplies (VDDIO/LAB/IBB), WLED backlight and active-low panel reset GPIO 6. The Tianma panel driver matches `tianma,fhd-video`, requests the regulator set/reset GPIO/backlight, and advertises the upstream-aligned 1080x2246 mode and 4-lane RGB888 video link. The upstream-aligned mode clock remains 161331 kHz; 200 ms panel reset timing is retained.
- DPU source statically quiesces bootloader INTF scanout using the SDM845 v4 raw line counter before attaching the display IOMMU domain. MDP root RCG parent retention is guarded by source regression checks. These are not physical display tests.

### Boot-to-HOME and unresolved compatibility boundary
- Runtime acceptance #19 (run `51720840634`) passed parser/collector tests, then intentionally failed closed with `BLOCKED`: `device-evidence/runtime/` is absent. The validator requires Beryllium + kernel 6.18.70, Android boot complete, SurfaceFlinger running, BootAnimation observed and explicitly completed, bootanim stopped, resolved HOME resumed, active SurfaceFlinger display, connected DSI connector advertising 1080x2246, vendor HWC/gralloc identity and touchscreen evidence.
- The current Android vendor HWC is not proven to operate correctly against the mainline DRM MSM/fbdev interface. Presence of the HWC/gralloc shared libraries is not proof that they initialize or can commit frames. This must be proven by actual SurfaceFlinger/HWC runtime evidence on the POCO F1; do not infer bootanimation/HOME from a connected DSI connector alone.
- The runtime collector captures display device nodes and vendor HAL strings, but no actual runtime capture exists yet. No source-only result can certify the display path through bootanimation and HOME.
- The five DTBs are board-ID/MSM-revision variants, not five partition-layout variants. Dynamic partitions are supported by built-in device mapper (the dm-linear target is included in `dm-mod`), dm-verity, ext4 and F2FS. A dynamic/system_ext layout is a partition/fstab/userspace mapping issue, not a separate panel DTB. Actual mount compatibility still requires a device boot.
- Restore/previous-boot functionality is absent from the production installer. The installer only dumps the current boot for AnyKernel repack, patches command-line diagnostics/GPU ownership, then writes the kernel while retaining the ROM ramdisk; it does not save a rollback image or offer a restore action. Archive acceptance rejects restore/rollback-named entries.
- BakaSU is pinned to the exact requested Manual Hook commit and configured built-in; Manager APK is not copied into the kernel ZIP.
- Release remains **NOT APPROVED TO FLASH**. The full build/ZIP gate and physical boot-to-HOME/HWC evidence remain mandatory.


## User-requested SynThinkV1 5.4 ZIP format and black-screen re-audit — 2026-12-25

### Reference package inspected
- Downloaded and inspected the actual SynThinkV1 5.4 NVT build artifact from Actions run `50889024901`, artifact `17477304536`. Its flashable archive is `SynThinkV1-NVT-OC805.zip`.
- The reference ZIP has one root `Image.gz-dtb`, root `anykernel.sh`, root `kernel_name`, `META-INF/com/google/android/update-binary` + `updater-script`, standard `modules/`, `ramdisk/`, `patch/` placeholders, and the full AnyKernel3 `tools/` set including `ak3-core.sh` and `magiskboot`.
- The 6.18 package workflow is now rebuilt to this layout: **one flashable ZIP** named `SynThink-6.18.70-Beryllium-NVT-AnyKernel3.zip`; the five board FDTs are appended to the one root `Image.gz-dtb` only. There are no loose root-level `.dtb` files, no `dtbs/` or `DTB/` directory, no separate ZIP per board, no banner/build report/SHA file in the flashable ZIP.
- Retained only the two read-only diagnostic collectors under `tools/`; they collect evidence and do not back up or restore boot. All restore/rollback/previous-boot utilities remain excluded.
- Installer matches the A-only Beryllium AnyKernel3 target and the SynThinkV1 identity/metadata. It keeps the `msm.skip_gpu=1` boot argument because this 6.18 design assigns the Adreno device to built-in KGSL while DRM MSM owns DPU/DSI. This is not a GPU-off flag; it prevents DRM MSM from also claiming the GPU. Installer verifies that the argument was persisted before `write_boot`.
- ZIP acceptance was aligned to the actual required KGSL single-owner boot argument and now checks the SynThinkV1 root layout, update-binary, updater-script, AnyKernel3 core/tools, placeholders, no loose DTBs, and no restore utilities.

### Display-path comparison against the black-screen history
- Prior 5.4 black-screen investigation found the downstream SDE display node needed four clocks: `mux_byte_clk0`, `mux_pixel_clk0`, `src_byte_clk0`, `src_pixel_clk0`. That exact four-clock property belongs to the downstream SDE binding and must not be copied verbatim into the Linux 6.18 upstream DRM DSI host.
- Linux 6.18 SDM845 upstream DSI0 uses its own six clock names: `byte`, `byte_intf`, `pixel`, `core`, `iface`, `bus`, with byte/pixel PLL parents from `mdss_dsi0_phy` and the SDM845 10nm PHY. New static checks now verify all six clock sources/names, both assigned PLL parents, PHY linkage, Beryllium MDSS/DSI0/PHY enabled states, four data lanes, reciprocal DSI0-to-panel endpoints, and Tianma NT36672A enabled on all five board DTS files.
- The mainline panel path is `panel-novatek-nt36672a.c`: it requests `vddio`, `vddpos`, `vddneg`, reset GPIO and backlight; it runs the Tianma reset sequence, DCS init, exit-sleep and display-on. The Beryllium common DTS supplies these resources and each NVT/Tianma board DTS enables the panel.
- Static source verification is not a physical screen-on test. The previously shared video attachment is not present in the currently accessible files, so the current report uses the user's statement that the phone still blackscreens plus the earlier recorded symptom, not a fresh frame-by-frame inspection.

### Latest validation boundary
- Preboot readiness #391 (run `51806719451`, commit `dad1c39d`) passed the full source regression suite, production/experiment boundary, BakaSU Manual Hook, NVT touchscreen sequence and read-only collector checks.
- The recovery workflow YAML was rebuilt cleanly in commit `35d0d773`; Build #489 (run `51806819752`) and five-DTB audit #53 (run `51806819778`) are running. No completed kernel build or flashable ZIP exists yet for this layout.
- The display DSI static audit is run in the full kernel workflow before packaging. Physical DSI connector, bootanimation completion, SurfaceFlinger/HWC/gralloc, KGSL bind and foreground HOME evidence are still absent.
- **Do not flash yet.** Build #489 must compile, package and upload; the separate ZIP acceptance workflow must pass; and an actual Beryllium session must prove the display reaches bootanimation and HOME before release approval.


## SynThinkV1 5.4 package comparison and black-screen recheck — 2026-12-25 15:30 UTC

### Actual ZIP comparison
- Downloaded and inspected the real SynThinkV1 NVT artifact from Actions run #92 (repo `SynThinkV1-5.4`, artifact `SynThinkV1-nvt-beryllium-build`). Its flashable ZIP contains one `Image.gz-dtb`, `anykernel.sh`, `kernel_name`, AnyKernel3 `META-INF/` and `tools/`, plus the standard empty `modules/`, `ramdisk/` and `patch/` paths. Its installer uses AnyKernel3 `dump_boot` followed by `write_boot`.
- Downloaded and inspected the actual SynThink 6.18 Build #472 artifact. It was not in the SynThinkV1 layout: it contained five loose root-level `.dtb` copies, `BUILD-REPORT.txt`, `SHA256SUMS`, `banner`, and a custom installer with multiple boot-command-line edits.
- The current package workflow is now being rebuilt to match the SynThinkV1 layout: one root `Image.gz-dtb` with exactly five concatenated FDTs inside it; root `anykernel.sh` and `kernel_name`; AnyKernel3 `META-INF/` and `tools/`; standard `modules/`, `ramdisk/`, `patch/` staging paths. No loose DTB copies, no DTB directory, no build report/checksum/banner, no second ZIP, and no restore/rollback utility.
- The installer retains exactly one kernel-specific command-line guard, `msm.skip_gpu=1`. This is not a debug flag: the source regression checks establish that DRM MSM must retain DPU/DSI components while the GPU is reserved for built-in KGSL. The installer no longer adds `drm.debug`, `loglevel`, or `ignore_loglevel`. It retains the V1-style AnyKernel `dump_boot` / `write_boot` flow and copies only the read-only diagnostic scripts to shared storage.
- The one-ZIP acceptance gate now parses the five appended FDTs directly from `Image.gz-dtb`, verifies all board/MSM IDs and Tianma/NVT bindings, rejects any loose `.dtb` or `dtbs/` directory, checks the A-only boot target and KGSL guard, and rejects restore/rollback files.

### CI status and boot boundary
- Preboot source readiness #390 (run `51806647938`) passed after restoring the required KGSL single-owner guard and read-only diagnostic references in the installer.
- The intermediate revisions that removed `msm.skip_gpu=1` failed the existing source safety/regression suite. That guard is restored and must not be removed from the 6.18 installer unless the DRM/KGSL ownership design is changed and revalidated.
- The corrected production Build #489 (run `51806819752`, commit `35d0d773`) is queued/pending. Independent five-DTB audit #53 (run `51806819778`) is in progress. The older #486/#487/#488 attempts refer to superseded intermediate revisions and are not release evidence.
- The reported black screen after the POCO logo remains unresolved. No current physical runtime capture proves the DSI connector is connected at 1080x2246, BootAnimation completes, SurfaceFlinger stays running, `sys.boot_completed=1`, or HOME is resumed. The package layout correction removes extra installer behavior and loose payload duplication; it does not by itself prove or guarantee a display-driver fix.
- Release remains **NOT APPROVED TO FLASH** until the new Build #489 and package acceptance pass, followed by a real POCO F1 test reaching bootanimation and HOME.


### Package/CI recheck after V1 layout conversion — 2026-12-25 15:27 UTC
- The independent five-board NVT/Tianma compile audit #53 (run `51806819778`) passed workflow YAML parsing, ARM64 Qualcomm configuration, all five DTB compiles, identity/panel/touch checks and artifact upload.
- Preboot #391 (run `51806719451`) passed the source regression suite and production config checks with the KGSL ownership guard restored.
- Production Build #486 (run `51806719462`, commit `dad1c39`) passed LLVM 23.1.8 installation, all source regression tests, and Android 13 Beryllium `olddefconfig`; kernel and five-DTB compilation is still in progress. Its package recipe is already the SynThinkV1-style single-image layout.
- Build #489 was cancelled by the next commit before it produced an artifact. Build #490 (run `51806962682`, commit `b02c7e56`) is pending with the final best-effort diagnostic-copy installer revision. Do not treat pending/cancelled runs as a flashable artifact.
- The final package contract has no loose DTB files: only one root `Image.gz-dtb` with exactly five appended FDTs, plus SynThinkV1-style AnyKernel3 files and the `kernel_name`. No report/checksum/banner extras, no restore function, and no second panel ZIP.
- Installer command line is limited to the single required `msm.skip_gpu=1` KGSL/DRM ownership guard. The old verbose `drm.debug`, `loglevel`, and `ignore_loglevel` flags are removed. Recovery/runtime diagnostic collectors are copied best-effort; inability to mount `/sdcard` no longer aborts kernel installation.
- The repository still contains no `device-evidence/runtime/` capture. The reported black screen after the POCO logo remains unresolved; no physical DSI-connected 1080x2246, completed BootAnimation, or HOME evidence exists.
- Release remains **NOT APPROVED TO FLASH** until a full build and package acceptance pass, followed by a real device boot through bootanimation to HOME.


### Locally repacked SynThinkV1-style test ZIP — 2026-12-25 15:29 UTC
- Created `SynThink-6.18.70-Beryllium-NVT-AnyKernel3-REPACKED-TEST.zip` from the successful Build #472 `Image.gz-dtb` payload and the current SynThinkV1-style AnyKernel3 installer. This is a packaging-only repack, not a new kernel compile.
- The compared GitHub tree between Build #472 commit `9218a833` and current main contains no kernel source or production config changes; only packaging/installer, workflow, documentation and display-checker changes. The compressed kernel + five-DTB image is therefore the same tested binary payload as Build #472.
- ZIP layout checks passed locally: one root `Image.gz-dtb`, `anykernel.sh`, `kernel_name`, AnyKernel3 `META-INF/` and `tools/`, and empty standard `modules/`, `ramdisk/`, `patch/` paths. No loose `.dtb`, no `dtbs/` directory, no `BUILD-REPORT.txt`, `SHA256SUMS`, `banner`, or restore/rollback files.
- ZIP CRC/integrity and shell syntax checks passed. The appended FDT parser found exactly five FDTs and byte-matched each against the five standalone FDT copies from the already CI-accepted Build #472 artifact. The prior package acceptance #472 also verified those exact five FDT board/MSM IDs and Tianma/NVT bindings.
- Test ZIP SHA-256: `1d32947c69f1ad930973264a0a8c5a7e67bacb108e7c535b672686f58ccda332`. Its `Image.gz-dtb` SHA-256 is `ec8ccfe19843f0e4710e1ad370cf08eea9df1cce0a5983d80c455e71f199f0c4`.
- The installer uses the V1-style `dump_boot` / `write_boot` sequence and only the required `msm.skip_gpu=1` KGSL single-owner guard. It does not add debug logging arguments or include a restore function.
- This repack does **not** fix or certify the black screen: it uses the same kernel binary that was previously built. It is a TEST ZIP for package-layout/installer comparison only. Build #486 remains in kernel compilation; Build #490 is queued for a fresh full build using the final best-effort diagnostic-copy installer.


### Critical display configuration gap found — PMI8998 WLED (2026-12-25)
- Audit of the actual production config against the Tianma panel's Device Tree found `CONFIG_BACKLIGHT_QCOM_WLED` was absent from both `defconfig` and `synthink_beryllium.config`, even though `sdm845-xiaomi-beryllium-common.dtsi` assigns `backlight = <&pmi8998_wled>` and enables `&pmi8998_wled`.
- Linux 6.18 provides `drivers/video/backlight/qcom-wled.c` under `CONFIG_BACKLIGHT_QCOM_WLED` (supports PMI8998). Without it, the panel's `drm_panel_of_backlight()` lookup may defer/fail, leaving no panel backlight driver and a plausible fully black display even if DSI init proceeds.
- Fixed by adding `CONFIG_BACKLIGHT_QCOM_WLED=y` and explicitly enabling `CONFIG_REGULATOR_QCOM_SPMI=y` in the production fragment; the config safety checker and full kernel workflow now require both. Display handoff source audit now verifies the WLED driver/Kconfig, enabled PMI8998 WLED DT node, panel backlight phandle, and panel driver's DT backlight/reset GPIO acquisition.
- This is a concrete configuration defect and strong black-screen candidate, not proof of the sole runtime cause. The panel can still fail due to DSI/PLL, DPU handoff, panel init, firmware, HWC/gralloc, or boot image/ramdisk compatibility. Rebuild and physical runtime evidence are still mandatory.
- New full build is Build #495 (run `51807223708`, commit `54ae04f5`); preboot #396 (run `51807223692`) and five-DTB audit #54 (run `51807217361`) were queued/running at the time of this note. Earlier Build #486/#489 revisions are superseded and must not be flashed.


### Final display gate strengthening — live backlight evidence (2026-12-25)
- The runtime collector now records `/sys/class/backlight/*` into `backlight.txt` (brightness, actual_brightness, max_brightness and bl_power). The physical boot-to-HOME validator requires at least one active backlight with nonzero brightness and max brightness and `bl_power=0`. This specifically distinguishes a connected DSI connector from an actually illuminated panel.
- Added regression coverage for a backlight-off capture; the runtime parser/collector regression tests passed in runtime gate #24/#25 before the no-device-evidence stage blocked the report. Preboot readiness #408 (run `51807987820`) passed all source regression/config/BakaSU/NVT collector gates.
- Known-good SynThinkV1 5.4 comparison #128 (run `51807318981`) passed: the Linux 6.18 Tianma NT36672A panel driver's 286 DCS payload packets exactly match the boot-confirmed 5.4 reference, and the 5.4 cross-reference also confirmed the matching 288-packet downstream payload parity. This reduces the likelihood of a panel command-table mismatch; it does not prove DSI electrical timing or actual illumination.
- Current latest build #508 (run `51808119322`, commit `9e69e538`) and five-DTB compile audit #56 (run `51808119317`) are running. Build #486 and intermediate #507 were cancelled/superseded; do not use artifacts from those runs.
- Physical runtime evidence remains absent, so the black-screen cause is not yet closed. The missing WLED driver was a concrete source/config defect and has been corrected; the next physical test must confirm a live WLED backlight sysfs node and nonzero brightness, a connected DSI 1080x2246 mode, bootanimation completion, and foreground HOME.


### Updated CI state after WLED/backlight corrections — 2026-12-25 15:38 UTC
- Preboot readiness #408 (run `51807987820`, commit `98e8e1f1`) passed all source regression tests, production/experiment config checks, BakaSU, NVT touchscreen and runtime collector tests, including the new backlight evidence parser/collector.
- Five-DTB compile audit #56 (run `51808119317`, commit `9e69e538`) passed workflow YAML parsing, ARM64 Qualcomm config, compilation and validation of all five NVT/Tianma DTBs, and artifact upload.
- Full Build #508 (run `51808119322`, commit `9e69e538`) has passed LLVM 23.1.8 install, source regression suite including the six-clock DSI/10nm PHY/PMI8998 WLED static audit, and Android 13 Beryllium olddefconfig/config gates. Kernel and five board DTBs are compiling now; package assembly/upload have not started.
- Runtime boot-to-HOME #25 passed collector/parser regression tests, then correctly blocked because no real device evidence was supplied. The missing physical evidence is not a code test failure.
- Current package ZIP is still not available. Only Build #508's eventual artifact plus the separate ZIP acceptance PASS can be considered a flashable candidate. Physical black-screen closure still requires a POCO F1 boot with nonzero PMI8998 WLED brightness, DSI connected 1080x2246, bootanimation completion and HOME foreground.


### Installer robustness refinement — 2026-12-25
- The two read-only evidence collectors remain inside `tools/` in the flashable ZIP. Copying them to `/sdcard` during recovery is now best-effort only; an unmounted `/sdcard` produces a warning and cannot abort the kernel installation. Missing collectors inside the ZIP still abort before boot write.
- This installer-only refinement supersedes Build #508; Build #509 (run `51808844214`, commit `fad69131`) is the current full build candidate. Build #508 is an earlier package-script revision and must not be used if a newer Build #509 artifact becomes available.


### Current release candidate — Build #509
- Preboot #409 (run `51808844380`, commit `fad69131`) passed the complete source regression suite, config safety boundary, BakaSU Manual Hook, NVT touch and read-only collector checks after the optional `/sdcard` diagnostic copy was made non-fatal.
- Build #509 (run `51808844214`, commit `fad69131`) passed LLVM installation and all source/display regression tests, including the SDM845 six-clock DSI0 + 10nm PHY, Tianma panel DCS parity, PMI8998 WLED driver/DT binding, and installer shell syntax. Android 13 Beryllium configuration is in progress; compilation and ZIP assembly have not started yet at this check.
- Five-DTB independent audit #56 (run `51808119317`) passed for the same kernel/DTB source revision; it is not a substitute for the full Build #509 artifact.
