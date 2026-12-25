# SynThink 6.18 — engineering progress ledger

Last updated: 2026-12-22
Branch: `main`
Source baseline: upstream Linux stable v6.18.70
Device target: Xiaomi POCO F1 (beryllium), Qualcomm SDM845

This is the active engineering ledger. Update it alongside implementation and CI evidence. Do not use README for progress tracking.

## Current engineering snapshot (2026-12-23)

- [x] Exact official BakaSU v1.0.0 source pin remains `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`; built-in Manual Hook configuration is validated in CI #86 and #88.
- [x] CI #88 artifact `17611886000` independently verified: archive SHA-256 `98a39564a852db2a048fb6f3ac3436e6d2ac3da887b47d0053d9e5822947869a`; all five payload hashes match the embedded manifest. The artifact is Image.gz + two standalone DTBs + config/map/manifest, not a flashable boot image or recovery ZIP.
- [x] AArch32 fd-stat source decision: retain the ABI-matching `fstat64` hook; do not add a `struct compat_stat` hook solely for legacy `fstat` based on the exact v1.0.0 Android-specific source comment. Runtime tracing on the target Android 13 userspace remains the confirmation gate.
- [x] CI #92 (run `51210081297`, source commit `b544954b639c35952bd838d544f59f9ae6ecfd3a`) completed successfully, including corrected AArch32 syscall-table checks, LLVM 23.1.8 build, Image.gz, both DTBs and artifact publication.
- [ ] Boot image header/DTB/DTBO placement, AVB/vbmeta packaging and recovery ZIP are not complete. No bootability or flash readiness is claimed.
- [ ] Physical POCO F1 boot, panel/display, touch/DT2W, suspend/resume, and BakaSU Manager/root runtime validation remain pending.

## Confirmed complete

- [x] Upstream Linux v6.18.70 source tree is present.
- [x] Official kernel.org PGO LLVM/Clang 23.1.8 toolchain workflow is present.
- [x] LLVM 23.1.8 previously passed version, linker, AArch64 target, generic ARM64 defconfig and prepare checks (Run #15); this did not compile the device kernel.
- [x] Beryllium common DTS and EBBG/Tianma panel DTS files are present; both DTB targets are listed in the Qualcomm DTS Makefile.
- [x] User-provided device partition/mount baseline is recorded in `docs/engineering/DEVICE-BASELINE.md`.
- [x] BakaSU submodule is pinned to the exact official v1.0.0 release commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`; `drivers/kernelsu` links to `../KernelSU/kernel`. Older historical CI entries used a pre-release pin and must not be treated as v1.0.0 evidence.
- [x] BakaSU Kconfig/Makefile integration is present.
- [x] Manual Hook call sites are present in `fs/stat.c`, `fs/exec.c`, `fs/open.c`, `fs/read_write.c`, `kernel/reboot.c`, and `kernel/sys.c`; automatic input-handler hook is selected.
- [x] EBBG/Novatek panel drivers and EDT FTS/NVT touch drivers are present in the source.
- [x] SUSFS and Tracepoint Hook are not enabled; Manager APK remains separate.

## Source/configuration fixes recorded

- [x] Run #19 reboot preprocessor scope issue fixed in `kernel/reboot.c` (commit `f1b10bd3548a6590ea228b61888b0ae068a2507c`).
- [x] Run #19 invalid `fd` reference in the `newfstatat` hook fixed in `fs/stat.c` (commit `ae47f7aecfb0f9bf247ad9d546725d37222b7d5f`).
- [x] `CONFIG_DRM=y` requested after Run #23 exposed modular DRM.
- [x] Run #27 identified `QCOM_LLCC=m` and `QCOM_OCMEM=m` as tristate dependencies limiting `DRM_MSM`; beryllium config now requests both built-in.
- [x] Run #29 exposed an escaped-newline bug in the compiler probe C source in the workflow; the probe now writes a real newline using `printf '%s\\n'`.

## Current validation — pending

- [x] Run #30 passed LLVM 23.1.8 installation, compiler identity/AArch64 probe, and final config assertions including `QCOM_LLCC=y`, `QCOM_OCMEM=y`, and `DRM_MSM=y`.
- [x] Run #30 entered full kernel compilation; failure isolated to BakaSU preinit compilation because generated SELinux `flask.h` was not yet available on its include path/order.
- [x] Run #31 confirmed all toolchain and beryllium config assertions still pass, but disproved the guessed direct target `security/selinux/flask.h` (`No rule to make target`).
- [x] Run #32 again passed LLVM installation, AArch64 compiler probe, and all device/BakaSU configuration assertions, but the SELinux-directory target exited before the header check; no kernel objects or DTBs were verified.
- [x] Run #33 passed LLVM installation, AArch64 compiler probe, and all device/BakaSU configuration assertions through the DRM/panel/touch checks; it stopped at the explicit SELinux assertion because `CONFIG_SECURITY_SELINUX` was not enabled in the device config fragment.
- [x] Added `CONFIG_SECURITY_SELINUX=y` (commit `deed48be54673552b966dd1bfe70b929c6bf4f2b`); Run #34 proved `olddefconfig` drops it because its `SECURITY_NETWORK` prerequisite was unset.
- [x] Enabled the missing `CONFIG_SECURITY_NETWORK=y` prerequisite (commit `241c864a5bf86c0785cd930fb5e63a7328435bb8`).
- [x] Run #35 confirmed SELinux survives `olddefconfig`; LLVM 23.1.8 and all device/BakaSU/DRM/panel/touch config assertions passed.
- [x] Run #35 showed `security/selinux/selinux.o` is not a valid top-level target (`No rule to make target`). Inspection of `security/selinux/Makefile` confirmed `genheaders` is a host program and its command generates both `flask.h` and `av_permissions.h`.
- [x] Run #36 passed LLVM installation, compiler identity/AArch64 probe, and all final device/BakaSU/DRM/panel/touch configuration assertions; it failed because `security/selinux/genheaders` is not exposed as a top-level Kbuild target.
- [x] Inspected `security/selinux/Makefile` and `genheaders.c`; confirmed the host generator only needs the SELinux include directory and writes both generated headers.
- [x] Run #37 passed direct SELinux generator build and generated both `flask.h` and `av_permissions.h`.
- [x] Run #37 BakaSU Manual Hook checker passed: setresuid, sys_read, execveat, faccessat, stat return hooks, and reboot hooks were all found; BakaSU compatibility probes completed.
- [x] Run #37 produced `out/arch/arm64/boot/Image.gz`, `sdm845-xiaomi-beryllium-ebbg.dtb`, and `sdm845-xiaomi-beryllium-tianma.dtb`; workflow `test -s` assertions passed.
- [x] Reviewed both touchscreen Device Tree compatible strings against Linux 6.18 driver match tables: `focaltech,ft8719` is supported by `edt-ft5x06`, and `novatek,nt36672a-ts` is supported by `novatek-nvt-ts`.
- [x] Full BakaSU-enabled ARM64 `Image.gz` and both EBBG/Tianma DTBs compile successfully in Run #37 and again in Run #38.
- [x] `manual_hook_check.mk` executes during Kbuild and reports no missing/incompatible required hook sites in Run #37.
- [x] Static source scan confirms the pinned BakaSU checker’s required hook tokens exist in `fs/exec.c`, `fs/open.c`, `fs/stat.c`, `fs/read_write.c`, `kernel/reboot.c`, and `kernel/sys.c`; this is token-presence evidence only, not proof that hook semantics or signatures are correct.
- [ ] Finish semantic review of remaining hook edge cases (including `faccessat2`); checker success does not replace semantic review.
- [x] CI validates the merged Beryllium config assertions (BakaSU built-in Manual Hook, DRM MSM built-in, both panels, NVT/FTS touch, SELinux); [ ] compare remaining boot/runtime requirements against the target ROM.

## Device validation and packaging — pending

- [ ] Inspect boot image header, page size, cmdline, DTB/DTBO placement, AVB/vbmeta behavior and packaging requirements.
- [ ] Validate EBBG and Tianma panel initialization on-device.
- [ ] Validate NVT and FTS touchscreen operation and DT2W independently.
- [ ] Validate suspend/resume, thermal behavior, CPU/GPU frequency control, storage and interactive smoothness.
- [ ] Package a boot image only after successful kernel/DTB compilation and boot-chain inspection.
- [ ] Do not label any image bootable until packaging and on-device boot/display/touch tests pass.

## CI evidence

- Run #15 passed LLVM toolchain and generic ARM64 defconfig/prepare only.
- Run #19 found two source issues, both fixed as recorded above.
- Run #23 failed because `DRM` was modular.
- Run #26 retained DRM, panel and touch config symbols but `DRM_MSM` fell to `m`.
- Run #27 showed `QCOM_LLCC=m` and `QCOM_OCMEM=m`; its config assertion failed before compilation.
- Run #28 was cancelled by the workflow concurrency group when the next push arrived; it provides no validation result.
- Run #29 installed LLVM 23.1.8 and verified tool paths/version/AArch64 target, then failed at the standalone compiler probe because the generated C file contained literal backslash-n characters. It did not reach Kconfig or kernel compilation.
- Commit `db91587e5ccef4bc6afe92d0cd0f15566f269356` fixed that probe.
- Run #30 (commit `db91587e5ccef4bc6afe92d0cd0f15566f269356`) passed the compiler probe and all beryllium config assertions, then failed during compilation at `drivers/kernelsu/preinit/preinit.o`: `security/selinux/include/security.h` could not resolve generated `flask.h`. It did not produce a verified `Image.gz` or device DTBs.
- Run #31 (commit `29932ba10a791bc12fe6fb3368d97871153d4cd1`) passed LLVM installation, AArch64 compiler probe, and all beryllium configuration assertions, then failed because `security/selinux/flask.h` is not a direct Kbuild target (`No rule to make target`). No kernel or DTB output was verified.
- Commit `d448dc2133a1b91b32878b14bd664a90690cf211` changed the workflow to build `security/selinux/selinux.o` and expose `out/security/selinux` through `KCFLAGS`.
- Run #34 passed toolchain installation and device/BakaSU/DRM/panel/touch assertions, but `olddefconfig` dropped `CONFIG_SECURITY_SELINUX=y` because `CONFIG_SECURITY_NETWORK` was unset. The required network security hook option was enabled in the device fragment (commit `241c864a5bf86c0785cd930fb5e63a7328435bb8`).
- Run #35 (workflow commit preceding this fix) passed LLVM 23.1.8, compiler identity/AArch64 probe, final merged config including SELinux, BakaSU, DRM MSM, both panels, and NVT/FTS touch assertions. It failed only because `security/selinux/selinux.o` is not a valid direct top-level target. No Image.gz or DTBs were produced.
- Workflow commit `c381a6551a1838214efddd70ddb736979b5b584f` attempted the `security/selinux/genheaders` Kbuild target; Run #36 disproved that target.
- Run #36 (commit `c381a6551a1838214efddd70ddb736979b5b584f`) passed LLVM/toolchain and all final configuration assertions, then failed with `No rule to make target 'security/selinux/genheaders'`. It did not generate SELinux headers or compile kernel objects/DTBs.
- Commit `4585bec111f161d87e9d800e4a4df8b738214b57` replaces the invalid Kbuild target with direct host compilation of `security/selinux/genheaders.c` using the SELinux include directory, then executes the generator for both headers.
- Run #37 (workflow `51177598747`, commit `4585bec111f161d87e9d800e4a4df8b738214b57`) completed successfully. Logs confirm `HOSTCC security/selinux/genheaders`, generation of both SELinux headers, BakaSU v1.0.0 pinned to `fa2d5e6d` using Manual Hook, and successful checks for all required manual hooks. The build produced `Image.gz` plus both EBBG and Tianma Beryllium DTBs; all three non-empty artifact assertions passed.
- Commit `e3eb5f25fee3b90fe1136adfbe7c26d0e2280461` adds a post-build upload step for `Image.gz`, both panel DTBs, `.config`, and `System.map` (14-day retention).
- Run #38 (workflow `51184414943`, job `158087014472`, commit `e3eb5f25fee3b90fe1136adfbe7c26d0e2280461`) completed successfully. Logs confirm `Image.gz` creation, four artifact files selected, upload finalized successfully (artifact ID `17600942586`, 17,371,722 bytes; SHA-256 `d8bce462f1917583cb2519a86e646a185545e3a99219bf636f48e7c5dab40cc8`). Artifact URL: `https://github.com/synarwars/SynThink-6.18/actions/runs/51184414943/artifacts/17600942586`.
- A pinned-source semantic review verified the Manual Hook function prototypes and key call placement for sys_read, setresuid, execveat/post_execveat, faccessat, stat return hooks, and reboot. `faccessat2` remains an explicit review item; no speculative patch was made.

## Device Tree identity and display/touch audit (2026-12-22)

- [x] Compared common DTS board identity with the user-provided running 4.9 DT values: source has `qcom,board-id = <69 0>`; runtime reports `1157627904/0` (hex `0x45000000/0`). The first cell is the same board identifier in the bootloader/runtime encoding (69 shifted into the high byte); this is not evidence of a board-id mismatch.
- [ ] Resolve the `qcom,msm-id` representation before changing it. Current common DTS uses `<QCOM_ID_SDM845 0x20001>` (the binding macro is 321); the user's runtime dump reports `1090584576/16777728`. These are not directly equal as printed. Need compare the raw DT property encoding and bootloader's Qualcomm ID convention against the known-good 4.9 DTB; do not blindly replace either cell.
- [x] Confirmed both panel DTS files select exactly one panel via `&display_panel`, set it `status = "okay"`, and set the matching touch node `status = "okay"`: EBBG/FT8719 and Tianma/NT36672A. Both use touch IRQ GPIO 31, reset GPIO 32, 1.8 V I/O supply and LAB VCC supply; both define 1080x2246 dimensions.
- [ ] Source-level matching and successful DTB compilation do not validate the panel's DSI timings, reset sequence, regulator sequencing, touch I2C address on physical hardware, or actual panel/touch operation. Device validation remains pending.

## Follow-up display-driver audit (2026-12-22)

- [x] Confirmed the Beryllium `qcom,msm-id = <QCOM_ID_SDM845 0x20001>` matches the upstream Linux v6.18 SDM845 DTS convention exactly; no speculative change made. The user-supplied runtime decimal values still require raw-property decoding from the known-good DTB before treating them as a mismatch.
- [x] Confirmed EBBG panel compatible `ebbg,ft8719` has a matching MIPI-DSI panel driver and the enabled `CONFIG_DRM_PANEL_EBBG_FT8719=y`; Tianma `tianma,fhd-video` has a matching NT36672A panel driver and `CONFIG_DRM_PANEL_NOVATEK_NT36672A=y`. Both drivers are built into the intended device config.
- [x] Confirmed both panel drivers request the `vddio`, `vddpos`, and `vddneg` supplies that the shared DTS panel node provides. Touch drivers' regulator names (`vcc`, `iovcc`) also match their touch-node supply properties.
- [ ] **Display timing discrepancy to resolve before device boot validation:** the user-reported known-good 4.9 Tianma mode is `1080x2246x60x147160`, while the current Linux 6.18 Tianma panel driver declares a 161331 kHz mode with different horizontal/vertical porches. Do not assume either timing is correct without comparing the known-good 4.9 panel driver / boot DTB and panel vendor sequence. This is now a high-priority source audit item; successful DTB compilation alone does not catch it.
- [ ] Verify EBBG timing against a known-good EBBG reference separately; do not reuse Tianma timings for EBBG.
- [ ] Physical validation remains pending for panel initialization, backlight, touch IRQ/I2C, suspend/resume and wake gesture.

## Evidence rule

A source file, config fragment, successful Kconfig merge, or generic compiler probe is not proof of a complete device kernel. Track source integration, final configuration, full compilation, packaging, and on-device validation separately.


## Panel prepare-failure cleanup audit (2026-12-22)

- [x] Found a real cleanup defect in the NT36672A/Tianma panel driver's `.prepare()` error path: after regulator enable succeeded, a DSI command failure asserted reset but did not disable `vddio`, `vddpos`, and `vddneg`. Updated the error path to call the existing `nt36672a_panel_power_off()` helper so reset is asserted and the panel rails are released.
- [x] Found the same class of defect in EBBG FT8719 `.prepare()`: a failed DSI init asserted reset but left the three panel supplies enabled. Added `regulator_bulk_disable()` after asserting reset.
- [x] Run #39 (workflow run `51186058389`, commit `628150558fa16e0f90f81956892feb698fc070e0`) passed after the initial panel cleanup changes. The log confirms the full `Image.gz dtbs` build command and non-empty assertions for both EBBG and Tianma DTBs; artifact ID `17600443420`, SHA-256 `bc9d97585b4e6aa09ecc1f557a543b02ed3133174785975065dc1d904d85dad6`.
- [x] Follow-up regulator error-path review: NT36672A now returns immediately if `regulator_bulk_enable()` fails, avoiding an extra disable after the regulator API has already rolled back partial enables. EBBG now logs a regulator-disable failure during DSI-init cleanup rather than silently discarding it.
- [ ] Run CI against these follow-up error-path refinements; confirm compiler warnings/errors and DTB/kernel build.
- [ ] Hardware validation remains required for both panels. This cleanup change does not establish correct timing, successful DSI initialization, display output, or bootability.


## Follow-up regulator error-path review (2026-12-22)

- [x] NT36672A: separated regulator-enable failure from DSI-command failure. A failed `regulator_bulk_enable()` returns directly; the cleanup path is only used after successful rail enable, preventing an unbalanced extra bulk-disable call.
- [x] EBBG FT8719: cleanup still asserts reset and attempts to disable all panel supplies; any disable failure is now emitted with `dev_err()` while preserving the original DSI initialization error as the function return.
- [ ] Re-run the full LLVM 23.1.8 `Image.gz dtbs` CI after these latest source changes.
- [ ] Timing comparison with the exact known-good 4.9 Tianma panel driver / DTB is still open. No timing values were changed.


## Panel shutdown-path review (2026-12-22)

- [x] Run #41 (workflow `51186807841`, job `158095405509`, source commit `f56f29183346a79a5305782c5f436141145d3cdd`) completed successfully after the NT36672A regulator-enable and EBBG init-cleanup refinements. The complete BakaSU-enabled `Image.gz dtbs` build and artifact upload passed. Artifact ID `17601573868`, size 17,370,148 bytes, SHA-256 `421a8b7ad3c0541ccb5669170fb4b939c446e715297220370e4088645e69ddbf`. [Run #41](https://github.com/synarwars/SynThink-6.18/actions/runs/51186807841) · [artifact](https://github.com/synarwars/SynThink-6.18/actions/runs/51186807841/artifacts/17601573868).
- [x] Reviewed normal panel shutdown: NT36672A already logs DSI-off and regulator power-off errors and returns the power-off result.
- [x] Found EBBG FT8719 `.unprepare()` silently discarded both DSI-off and regulator-disable errors. Updated it to log each failure and return the DSI-off error preferentially, otherwise the regulator-disable result (commit `5594921a74c4abe9d04590b7dcc8576fe769c83a`).
- [ ] Run CI against the latest EBBG shutdown-path change; confirm no compiler or build regression.
- [ ] Display mode/timing validation remains open: Tianma's current 161331 kHz declaration still differs from the user-reported known-good 4.9 mode 147160 kHz. No timing change is justified without the exact 4.9 source/DTB comparison.
- [ ] Actual hardware checks remain pending for both panels, backlight, touch, suspend/resume and wake gesture. CI compilation is not proof of boot or functional display/touch.


- [x] Review correction: the first shutdown-path patch used a literal escaped backslash in the new log format strings. Corrected both format strings to normal C newline escapes in commit `bbf52e9645e923f38feaa021c233f281c3ceb279`; the prior run #42 targets the pre-correction commit and is not final validation.
- [ ] Run CI for corrected shutdown-path source (commit `bbf52e9645e923f38feaa021c233f281c3ceb279`).


## Latest CI and source review (2026-12-22)

- [x] Run #43 (workflow `51187637998`, job `158098260774`, commit `bbf52e9645e923f38feaa021c233f281c3ceb279`) completed successfully. It purged preinstalled distro Clang/LLVM, installed kernel.org PGO LLVM 23.1.8, passed compiler identity/AArch64 checks, merged and asserted the Beryllium/BakaSU/DRM/panel/touch configuration, generated SELinux headers, and completed the full `Image.gz dtbs` build.
- [x] Run #43 uploaded artifact ID `17601707574`, size 17,370,614 bytes, SHA-256 `f92c7c0e5ad059ef49e80b4ceb721a87063c303d0b980fe446f9e9caf79876ab`. [Run #43](https://github.com/synarwars/SynThink-6.18/actions/runs/51187637998) · [artifact](https://github.com/synarwars/SynThink-6.18/actions/runs/51187637998/artifacts/17601707574). This is build evidence only, not a boot test.
- [x] Confirmed the EBBG FT8719 prepare/unprepare error logs contain normal C newline escapes after commit `bbf52e9645e923f38feaa021c233f281c3ceb279`; the correction is covered by Run #43.
- [x] Confirmed the workflow path filter includes `drivers/gpu/drm/panel/**`, so future panel-driver edits trigger the kernel build workflow.
- [ ] Tianma mode comparison remains unresolved: Linux 6.18 declares 161331 kHz with H porch/sync/back-porch 40/20/44 and V 15/2/8, while the user's running 4.9 environment reports 147160 kHz. Do not change this speculatively; exact known-good 4.9 source or raw boot-DTB timing evidence is still required.
- [ ] Review panel DSI command/reset sequencing and EBBG timing against an exact known-good source/reference. Source-level review and successful build do not validate physical panel behavior.
- [ ] Package/boot-chain inspection and actual device boot, display, backlight, touch and suspend/resume validation remain pending.


## Cross-check against SynThinkV1-5.4 Beryllium panel DTS (2026-12-22)

- [x] Located the existing Tianma NT36672A reference in `SynThinkV1-5.4`: `arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-tianma-fhd-nt36672a-video.dtsi` (blob `b3c90e6bcb6b2d44b70a1f43d9289d4871a36ca9`).
- [x] Important correction to the earlier timing note: the 6.18 Tianma mode's horizontal/vertical porches and sync widths (H 40/20/44, V 15/2/8) **match exactly** the 5.4 reference DTS values. The prior wording that the porches differ was inaccurate; only the reported pixel-clock value remains unexplained.
- [x] The 5.4 Tianma DTS explicitly declares 60 Hz and 1080x2246, but the inspected timing node does not provide an explicit pixel-clock property. Therefore it does not, by itself, establish that 147160 kHz is the correct replacement for the 6.18 driver's calculated 161331 kHz mode clock.
- [ ] Resolve the remaining clock discrepancy using the exact known-good 4.9 source/DTB or a raw mode/timing dump that exposes the pixel clock and totals. Do not alter the 6.18 clock based only on the `147160` runtime string.
- [x] The EBBG 5.4 DTS reference separately specifies H porch/sync/back-porch 28/4/16, V 120/4/12 and reset sequence `<1 4>, <0 1>, <1 15>`; 6.18 EBBG mode porches match those values. Reset polarity/timing equivalence still needs driver-level review before claiming identical behavior.


## Panel reset-sequence comparison with SynThinkV1-5.4 DTS (2026-12-22)

- [x] EBBG FT8719 reset polarity/ordering is consistent across the legacy DTS and 6.18 driver when accounting for `GPIO_ACTIVE_LOW`: legacy physical sequence high/low/high (4/1/15 ms); 6.18 logical GPIO sequence 0/1/0 with 4–5/1–2/15–16 ms. Current common DTS panel reset is GPIO 6, active-low. This is a source-level equivalence check, not hardware proof.
- [x] Tianma NT36672A legacy 5.4 DTS reset sequence is `<0 10>, <1 10>`; current 6.18 driver uses active-low logical values 1 then 0 with 200 ms delays each (physical low then high). Ordering/polarity align after active-low translation, but the delay is substantially longer than the legacy 10/10 ms sequence. The 6.18 driver comment explicitly says the longer delay was needed to avoid intermittent white screens on AOSP and marks reducing it as a FIXME.
- [ ] Do not shorten Tianma reset delays yet. First compare the exact known-good 4.9 source and/or boot behavior; the longer AOSP delay may be intentional. Check whether the 400 ms total reset wait affects boot timing separately from the POCO-logo display failure.
- [ ] Remaining high-priority unknowns: Tianma pixel-clock discrepancy, exact 4.9 panel driver/DTB behavior, DSI host lane/PHY setup and physical panel initialization.

## Follow-up panel sequencing audit (2026-12-22)

- [x] Rechecked the latest EBBG FT8719 source after Run #43: the reset GPIO is requested with logical initial HIGH and the reset helper drives logical 0 for 4–5 ms, logical 1 for 1–2 ms, then logical 0 for 15–16 ms. With the Beryllium EBBG DTS reset line marked `GPIO_ACTIVE_LOW`, this maps to physical high/low/high and aligns with the previously recorded 5.4 reference reset sequence (<1 4>, <0 1>, <1 15>). This supports reset-polarity/timing consistency at source level; it is not a hardware validation.
- [x] Confirmed the EBBG and Tianma DTS files select distinct panel compatibles and touch compatibles: EBBG/FT8719 uses `ebbg,ft8719` + `focaltech,ft8719`; Tianma/NT36672A uses `tianma,fhd-video` + `novatek,nt36672a-ts`. Do not mix their panel or touch drivers.
- [x] Confirmed the current NT36672A mode porches remain H 40/20/44 and V 15/2/8, matching the recorded SynThink 5.4 Tianma DTS reference. The remaining 161331-vs-147160 clock question is still unresolved; no clock or porch was changed.
- [ ] Obtain exact known-good 4.9 panel timing/DTB evidence before modifying the NT36672A pixel clock. The reported runtime mode string alone is insufficient to justify changing the mode.
- [ ] Next source audit: verify complete DSI lane/format/mode flags, panel init command ordering, and backlight/DSI host graph against the known-good device tree. Then inspect boot image/DTBO packaging separately.
- [ ] Device boot and actual display/backlight/touch/suspend-resume behavior remain unverified. Run #43 proves the source compiles and both DTBs are produced, not that the phone passes the POCO logo.

## DSI host graph and lane audit (2026-12-22)

- [x] Reviewed the common Beryllium DTS DSI host graph: `mdss_dsi0` and `mdss_dsi0_phy` are enabled; the panel node is connected to `mdss_dsi0_out` through reciprocal endpoints; the output declares data lanes <0 1 2 3>. Both FT8719 and NT36672A drivers configure four DSI lanes, so the lane count is consistent at source level.
- [x] Confirmed common panel supply wiring: `vddio-supply` maps to the 1.8 V L14A regulator, `vddpos-supply` to LAB, and `vddneg-supply` to IBB. These names match both panel drivers' bulk regulator requests.
- [x] Confirmed panel backlight is wired through the common `pmi8998_wled` backlight phandle. Actual WLED operation and brightness still require device validation.
- [x] Confirmed the per-panel DTS overrides enable exactly one panel compatible and its corresponding touch compatible. Both touch nodes use IRQ GPIO 31, reset GPIO 32 active-low, I2C address 0x01 (Novatek) or 0x38 (FocalTech), and link back to the selected panel node.
- [ ] DSI host graph and lane count are source-consistent, but this does not prove PHY clock rates, electrical lane mapping, panel command acceptance, backlight enable sequencing, or boot success. Those remain hardware/boot validation items.
- [ ] Exact 4.9 display timing and boot-chain/DTBO comparison remain open. Do not change the current 6.18 timing based only on the 147160 runtime string.

## FT8719 vendor initialization comparison (2026-12-22)

- [x] Compared the 6.18 EBBG FT8719 driver with the exact SynThinkV1-5.4 Beryllium EBBG panel DTS `arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-ebbg-fhd-ft8719-video.dtsi`.
- [x] Found a material initialization gap: the 5.4 panel on-command table sends vendor page unlocks (`FF 87 19 01`, `FF 87 19`), CABC/CE parameter blocks (registers `CA`, `D6`, `D7`), restores vendor pages, and then sends DCS brightness/control/pixel-format-related commands before sleep-out/display-on. The 6.18 `ebbg_ft8719_on()` currently sends only brightness, control-display, power-save, sleep-out and display-on.
- [x] Ported the FT8719 vendor initialization table into the 6.18 DRM panel driver with distinct DSI generic-long and DCS-short writes, preserving payloads and ordering (commit `8ec994b9d91e102aa1275ef167a0ee0cfa393069`).
- [ ] Validate the port with full Image.gz + both DTBs CI; Run #46 is currently in progress. Review DSI packet type/length handling before any device flash.
- [ ] This source discrepancy is a plausible panel initialization/black-screen risk, but it is not yet proven to be the cause of the POCO-logo boot stall. Boot-chain/DTBO and actual hardware validation remain separate open tasks.

## NT36672A shutdown error propagation (2026-12-22)

- [x] Follow-up review found that `nt36672a_panel_unprepare()` logged failures from vendor off commands, DCS display-off, and sleep entry, but overwrote the earlier error at each subsequent step. The final return value therefore exposed only the last power-off result and could hide the first DSI failure from DRM callers.
- [x] Updated the shutdown path to retain the first negative error while still attempting every later DSI shutdown command, required delay, reset assertion, and regulator power-off. Commit: `dec968e5a90ddc9eda56b1868f8a7682b5398328` (`drm/panel: preserve first NT36672A shutdown error`).
- [x] Run #45 (commit `02bd615449a8b93b9e13ccd2380b2c29cbdee8f5`) completed successfully: LLVM 23.1.8 workflow, Beryllium kernel/DTB build, and artifact assertions passed.
- [ ] Hardware validation of Tianma shutdown/restart, panel wake, and suspend/resume remains pending.
- [ ] This is shutdown error reporting/propagation hardening; it does not change panel timing, init command sequence, or claim to fix a POCO-logo boot hang.

## NT36672A shutdown error propagation (2026-12-22)

- [x] Found that NT36672A `.unprepare()` logged failures from the panel-off command sequence, DCS display-off, and sleep-mode commands, but later overwrote the error variable and returned only the regulator power-off result. This hid DSI shutdown failures from DRM callers.
- [x] Updated `.unprepare()` to preserve and return the first failure while still attempting all remaining shutdown operations and powering the panel rails down. Regulator-disable failure is returned when no earlier DSI failure occurred. Commit: `02bd615449a8b93b9e13ccd2380b2c29cbdee8f5`.
- [ ] Full LLVM 23.1.8 `Image.gz dtbs` CI validation for this change is pending.
- [ ] This is shutdown error-reporting hardening; it does not establish or guarantee successful cold boot or resolve the open Tianma pixel-clock comparison.

## NT36672A mode-clock arithmetic check (2026-12-22)

- [x] Recomputed the current 6.18 mode totals: horizontal total = 1184 and vertical total = 2271. At 60 Hz, the required pixel clock is 1184 × 2271 × 60 = 161,331,840 Hz, represented by the driver's integer `.clock = 161331` kHz. The current 6.18 clock is therefore mathematically consistent with its declared porches and 60 Hz.
- [x] The reported 4.9 value 147160 kHz cannot be substituted by itself while retaining the current 6.18 totals and 60 Hz: it would imply approximately 54.7 Hz. This confirms the remaining comparison must recover the complete 4.9 timing tuple (active size, all porches/sync widths, refresh and clock), not just its final clock number.
- [ ] Exact 4.9 timing tuple remains unverified. Keep the 6.18 clock unchanged until the complete reference timing is available.


## Run #45 validation and EBBG initialization gap (2026-12-22)

- [x] Run #45 completed with conclusion `success` for source commit `02bd615449a8b93b9e13ccd2380b2c29cbdee8f5`. All workflow steps passed, including purging preinstalled Clang/LLVM, installing the pinned official LLVM 23.1.8 toolchain, AArch64 compiler verification, merged Beryllium configuration preparation, kernel/DTB build, and artifact publication.
- [x] Run #45 artifact: `SynThink-6.18-beryllium-02bd615449a8b93b9e13ccd2380b2c29cbdee8f5`, artifact ID `17601999975`, size 17,370,945 bytes, SHA-256 `e8c2451b8359601c1a5f25478984954af079f3f1b4c36045ba14c5451da91c5a`. This is a CI build artifact, not a device-tested boot image.
- [x] Rechecked the common DTS wiring: the shared panel node uses panel reset GPIO 6 active-low; the touchscreen nodes have their own reset GPIO 32 active-low and IRQ GPIO 31. Do not confuse panel reset with touch reset.
- [x] Re-opened the SynThinkV1-5.4 EBBG FT8719 vendor DTS and compared it to the current 6.18 DRM driver. Confirmed the 5.4 reference includes vendor-page unlocks, CABC/CE register payloads, page restore, and DCS brightness/control commands before sleep-out/display-on; the 6.18 `ebbg_ft8719_on()` currently sends only the generic DCS brightness/control/power-save and sleep-out/display-on sequence.
- [ ] Port the verified FT8719 vendor command payloads to 6.18 with the correct DSI packet types and exact delays. The reference encodes DCS short writes and generic long writes differently; do not flatten them into a sequence of DCS writes. This remains a high-priority display initialization gap, not yet proven to cause the boot stall.
- [ ] Compare complete EBBG/Tianma mode flags, panel reset/power timing and bootloader handoff against the actual 4.9 boot DTB/DTBO. The available 4.9 runtime mode string does not provide enough data to safely rewrite timing.
- [ ] On-device cold boot, panel illumination, touch, DT2W, suspend/resume and stability remain unverified. Run #45 success proves compilation/artifact creation only.


## FT8719 vendor initialization port (2026-12-22)

- [x] Ported the Beryllium EBBG FT8719 vendor on-command sequence from the SynThinkV1-5.4 panel DTS into `drivers/gpu/drm/panel/panel-ebbg-ft8719.c` (commit `8ec994b9d91e102aa1275ef167a0ee0cfa393069`).
- [x] Kept the command classes distinct: page selectors and vendor DCS controls use DCS writes; vendor unlock/page payloads and CA/D6/D7 parameter blocks use `mipi_dsi_generic_write_multi()`. The original 90 ms sleep-out delay and display-on ordering are retained.
- [x] Preserved all CABC/CE payload bytes and page-selection order from the reference command table, including the standard-page restore before the final DCS controls.
- [x] Build and publish the Beryllium `Image.gz` plus EBBG/Tianma DTBs in CI for commit `8ec994b9d91e102aa1275ef167a0ee0cfa393069` (Run #46, job `158108420536`, success; artifact SHA-256 `db9624e93199e01b042138bfe80525d92e1dca76eefe1c7cb07ae74339581ef2`). Job log explicitly reports `LLVM 23.1.8 passed BakaSU-enabled beryllium Image.gz + DTB build`; artifact includes `Image.gz`, both Beryllium DTBs, `.config`, and `System.map`. This is not a hardware boot test.
- [ ] Confirm at runtime that the DSI host accepts the generic-long packet sequence and that the EBBG panel displays correctly. Source translation and CI success alone do not prove panel operation.
- [x] Reviewed the legacy table's packet types and command-state metadata against Linux 6.18 MIPI-DSI helpers and Qualcomm MSM DSI transfer path: `0x15` two-byte records map to DCS short-write-with-parameter; `0x29` payloads (3+ bytes) map to generic long-write; `0x05` sleep/display commands map to DCS short writes. `MIPI_DSI_MODE_LPM` is applied during panel-on, and the MSM host uses `MIPI_DSI_MSG_USE_LPM` to retain LP transmit mode; panel-off clears LPM for HS. The old per-table final-command marker is not represented by the one-transfer-per-packet DRM helper and does not itself prove an electrical equivalence issue.

## FT8719 follow-up validation — 2026-12-22

- [x] Run #46 completed successfully on source commit `8ec994b9d91e102aa1275ef167a0ee0cfa393069`; all workflow steps passed, including LLVM 23.1.8 setup, AArch64 configuration/preparation, Beryllium kernel/DTB build and artifact assertions.
- [x] Run #46 published artifact `SynThink-6.18-beryllium-8ec994b9d91e102aa1275ef167a0ee0cfa393069` (artifact ID `17603017647`, 17,372,860 bytes; SHA-256 `db9624e93199e01b042138bfe80525d92e1dca76eefe1c7cb07ae74339581ef2`). This is compile/artifact evidence, not boot or panel-hardware evidence.
- [x] Reviewed Linux 6.18 MIPI DSI API: generic writes carry an explicit payload length; DCS sequence helpers construct a DCS command plus parameters. FT8719 port uses generic writes for vendor long packets and DCS writes for page selectors/control commands.
- [x] Reviewed Qualcomm MSM DSI host transfer preparation/restoration: messages with `MIPI_DSI_MSG_USE_LPM` retain LP transmission mode; the host switches to HS only when that flag is absent. The panel driver's `MIPI_DSI_MODE_LPM` selection is therefore relevant to the vendor initialization transaction path.
- [x] Compared the FT8719 vendor sequence byte-for-byte and in order against legacy `SynThinkV1-5.4/arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-ebbg-fhd-ft8719-video.dtsi` (blob `2b39daaac42c31fddb9cd5b5a94a3b25728cd32e`): page selectors, FF unlocks, CA/CABC blocks, all D6/D7 tables, standard-page restore and DCS control values match. Legacy packet types `0x15` (DCS short write with parameter) and `0x29` (generic long write) correspond to the current DCS and generic helper families.
- [ ] Confirm FT8719 page-select packet types and host behavior on the actual SDM845 panel; source-level packet mapping is consistent, but successful compilation does not prove the panel accepts the sequence.
- [ ] Validate EBBG and Tianma panel startup, display stability, brightness/backlight and suspend/resume on the POCO F1.



## FT8719 packet-path audit and CI evidence (2026-12-22)

- [x] Compared the full Beryllium legacy EBBG command table at `SynThinkV1-5.4/arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-ebbg-fhd-ft8719-video.dtsi` with the 6.18 driver byte-for-byte at the payload/page level. The page selectors, unlock sequences, CA CABC tables, D6/D7 CE tables, standard-page restore, and DCS controls match.
- [x] Confirmed Linux 6.18 `mipi_dsi_generic_write()` selects `MIPI_DSI_GENERIC_LONG_WRITE` for payloads longer than two bytes, while `mipi_dsi_dcs_write_buffer()` selects DCS short-write-with-parameter for two-byte command buffers. This matches legacy table data types `0x29` and `0x15` respectively.
- [x] Confirmed MSM DSI host forwards each message to `msm_dsi_manager_cmd_xfer()`; the host transfer path honors `MIPI_DSI_MSG_USE_LPM`. The panel driver sets LPM for initialization and clears it for off commands, consistent with legacy on-command LP and off-command HS metadata.
- [x] CI Run #46 completed successfully for source commit `8ec994b9d91e102aa1275ef167a0ee0cfa393069`; all job steps passed and artifact was published (ID `17603017647`, SHA-256 `db9624e93199e01b042138bfe80525d92e1dca76eefe1c7cb07ae74339581ef2`).
- [ ] Hardware validation is still required: cold boot on Beryllium, panel illumination, stable image, touch response, suspend/resume, and confirmation of no bootloop/black-screen regression. CI and source review do not prove these.
- [ ] Continue boot-chain/DTBO comparison against the known-good 4.9 device baseline and recover the complete 4.9 display timing tuple before changing any clock/porch values.


## FT8719 command-table byte and transport audit (2026-12-22)

- [x] Reopened the exact SynThinkV1-5.4 Beryllium EBBG command table and compared the 6.18 ebbg_ft8719_on() sequence in order. Verified both vendor unlock payloads, all three CA payloads, all eight D6/D7 payloads, both vendor-page restore packets, and DCS writes 0x91/0x51/0x53/0x55 have matching bytes and ordering.
- [x] Verified packet type mapping against the legacy table: its 0x15 two-byte page/control packets are DCS short writes; its 0x29 payloads (including 3-byte FF unlock payloads) are generic long writes. Linux 6.18 mipi_dsi_generic_write() selects generic short only for payload sizes 0–2 and generic long for sizes greater than 2, so the current 3/4/10/13-byte payload calls produce the required generic-long data type.
- [x] Verified the command-state transition: ebbg_ft8719_on() sets MIPI_DSI_MODE_LPM before sending the table; the Qualcomm MSM host keeps LPM when MIPI_DSI_MSG_USE_LPM is set. ebbg_ft8719_off() clears LPM, matching the legacy table's LP on-command state and HS off-command state.
- [x] Verified sleep-out uses 90 ms before display-on, matching the legacy on-command wait values (0x5A for sleep-out and 0 for display-on).
- [ ] The comparison is source-level only. It does not prove the panel accepts the packets on the physical SDM845 link, nor verify the Qualcomm host/PHY electrical behavior, panel power sequencing, backlight, or successful cold boot.
- [ ] Recheck whether the legacy command-table last metadata has any observable host batching/trigger semantics beyond the per-packet writes used by the DRM driver; do not claim strict transport equivalence until this is resolved.
- [ ] Next boot-path task remains a separate audit of boot image header/DTB placement, DTBO selection and bootloader handoff against the user's known-good 4.9 environment. No device boot result is available from CI.


## CI object-level confirmation (2026-12-22)

- [x] Run #46 log explicitly shows `CC drivers/gpu/drm/panel/panel-ebbg-ft8719.o` and `CC drivers/gpu/drm/panel/panel-novatek-nt36672a.o`, plus DTC generation for both `sdm845-xiaomi-beryllium-ebbg.dtb` and `sdm845-xiaomi-beryllium-tianma.dtb`. This confirms the edited EBBG driver was compiled and both panel DTBs were built, not merely that a generic config passed.
- [x] Checked the legacy EBBG panel timing tuple against the current 6.18 mode declaration: 1080x2246, HFP/HSA/HBP 28/4/16, VFP/VSA/VBP 120/4/12, 60 Hz. The 6.18 mode arithmetic matches the legacy tuple; no speculative timing change is needed.
- [ ] Still open: compare the actual bootloader DTB/DTBO and display handoff state against the known-good 4.9 boot chain; source DTS matching is not a substitute for the binary comparison.


## FT8719 DSI packet and CI follow-up (2026-12-22)

- [x] Run #46 (workflow run `51190613173`, commit `8ec994b9d91e102aa1275ef167a0ee0cfa393069`) completed successfully. All workflow steps passed, including removal of preinstalled Clang/LLVM, LLVM 23.1.8 install, AArch64 compiler verification, configuration/prepare validation, and artifact publication. This is build/configuration evidence, not a hardware boot result.
- [x] Reviewed Linux 6.18 DRM MIPI-DSI API: generic writes produce generic packet types, DCS helpers produce DCS packet types, and `MIPI_DSI_MODE_LPM` is converted into `MIPI_DSI_MSG_USE_LPM` by the core transfer path.
- [x] Reviewed the Qualcomm MSM DSI host path: it forwards the `mipi_dsi_msg` to the command transfer manager; command packing distinguishes long packets using `mipi_dsi_packet_format_is_long(msg->type)`; the host keeps low-power transmission when `MIPI_DSI_MSG_USE_LPM` is set. This supports the selected generic-long-write vs DCS-short-write packet classes at source level.
- [x] Compared the FT8719 initialization sequence against `SynThinkV1-5.4/arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-ebbg-fhd-ft8719-video.dtsi` (source blob `2b39daaac42c31fddb9cd5b5a94a3b25728cd32e`): page selectors, vendor unlocks, CA/D6/D7 payload bytes and lengths, standard-page restore, DCS 0x91/0x51/0x53/0x55 controls, sleep-out (90 ms delay), and display-on match the legacy table. The implementation maps legacy data types 0x15 to DCS short writes and 0x29 to generic long writes. This is a source-table comparison, not panel hardware validation.
- [ ] Hardware validation remains pending: actual EBBG panel power/reset timing, DSI response/ACK behavior, display image, brightness/CABC and suspend/resume.
- [ ] Run #46 artifact contents and checksums must be independently recorded before treating the uploaded output as a reproducible flash package; workflow success alone does not establish bootability.

- [x] Run #46 artifact published: artifact ID `17603017647`, name `SynThink-6.18-beryllium-8ec994b9d91e102aa1275ef167a0ee0cfa393069`, size 17,372,860 bytes, SHA-256 `db9624e93199e01b042138bfe80525d92e1dca76eefe1c7cb07ae74339581ef2`, expires 2027-01-05. This is a CI artifact, not a flashable/boot-validated package.


## Tianma timing reference comparison (2026-12-22)

- [x] Located the SynThinkV1-5.4 Beryllium Tianma reference DTS `arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-tianma-fhd-nt36672a-video.dtsi` (blob `b3c90e6bcb6b2d44b70a1f43d9289d4871a36ca9`). Its 1080x2246@60 timing tuple is HFP 40, HBP 44, HSA 20, VFP 15, VBP 8, VSA 2.
- [x] The Linux 6.18 `panel-novatek-nt36672a.c` mode uses the same active dimensions and porches, with `.clock = 161331` kHz; calculated pixel clock is 161,331,840 Hz, consistent with 60 Hz and those totals. No speculative timing change is required for matching the 5.4 source DTS.
- [ ] The user's separately reported running 4.9 mode string `1080x2246x60x147160` still conflicts with this source-reference clock. Determine whether that value comes from another panel/driver mode or runtime reporting before modifying the 6.18 mode. Do not change clock alone because that would break the 60 Hz/porch arithmetic.


## Beryllium bootloader-facing DT identity audit (2026-12-22)

- [x] Compared the current common DTS boot identity with the legacy SynThinkV1-5.4 Beryllium MP v2.1 DTS and its included SDM845 v2.1 SoC DTS.
- [x] `qcom,board-id = <69 0>` matches the legacy Beryllium MP v2.1 root DTS exactly.
- [x] `qcom,msm-id = <QCOM_ID_SDM845 0x20001>` resolves to `<321 0x20001>` and matches the legacy SDM845 v2.1 SoC DTS exactly. No board-id/msm-id source change is justified by this comparison.
- [ ] Root `compatible` strings differ: legacy MP v2.1 uses `qcom,sdm845-mtp`, `qcom,sdm845`, `qcom,mtp`; current Tianma uses `xiaomi,beryllium`, `qcom,sdm845`, and current EBBG uses `xiaomi,beryllium-ebbg`, `qcom,sdm845`. Determine whether the ROM's bootloader/DTBO selection depends on the legacy compatible list before changing it. Do not blindly replace panel-specific compatibles.
- [ ] Binary comparison remains blocked by missing verified copies of the known-good 4.9 boot image and active DTBO in the current working context. Prior user-provided boot image must not be requested again; continue searching existing conversation/library artifacts before concluding it cannot be accessed.
- [ ] The source tree builds two standalone DTBs (EBBG and Tianma), but there is not yet a verified Android boot image header/ramdisk/DTBO packaging path. Do not label the current CI artifact as flashable.


## Compiled DTB validation and build provenance (2026-12-22)

- [x] Updated `.github/workflows/llvm-toolchain.yml` in commit `d80ef8670a84ecc92cabd050f62c64396e833fb9` to install `device-tree-compiler`, inspect the compiled EBBG/Tianma DTBs with `fdtget`, assert the legacy-matching board-id and msm-id values, assert each selected panel compatible, and publish SHA-256/build provenance in `BUILD-MANIFEST.txt`.
- [ ] CI run #47 (`51192055365`) is queued for commit `d80ef8670a84ecc92cabd050f62c64396e833fb9`; DTB assertions and manifest generation are pending execution. Do not mark these checks passed until run #47 completes successfully and its logs/artifact are inspected.
- [ ] These CI checks validate compiled DTB contents and reproducibility metadata only. They do not establish the active DTBO chosen by the bootloader or produce a flashable Android boot image.


## CI DTB assertion correction (2026-12-22)

- [x] Corrected the panel-compatible assertion in workflow commit `0eb100b38a8394ec6bc11c6fe6166d329fac70d7`: the panel is nested below the DSI host, so the check now searches the compiled DTB string table for each expected panel compatible instead of assuming an incorrect root-level `/display-panel` path.
- [ ] CI run #47 (`51192055365`) was started from the preceding workflow revision and remained at checkout when last polled; its result must not be treated as validation of the corrected assertion.
- [ ] CI run #48 for commit `0eb100b38a8394ec6bc11c6fe6166d329fac70d7` is queued; await its complete result and inspect the DTB validation step and build manifest.


## DTB panel assertion follow-up (2026-12-22)

- [x] Run #48 (`51192120490`, commit `0eb100b38a8394ec6bc11c6fe6166d329fac70d7`) completed LLVM 23.1.8 setup and successfully built `Image.gz` plus both Beryllium DTBs.
- [x] Run #48 passed compiled board-id checks (`69 0`), msm-id checks (`321 131073`), and root-compatible checks for both DTBs.
- [x] Run #48 failed only in the panel-compatible assertion after those checks. The `strings | grep -Fxq` check did not reliably validate the nested panel compatible property; this was a CI assertion failure, not a compiler or kernel compile failure.
- [x] Replaced the assertion with a structured decompile-and-match check using `dtc -I dtb -O dts`, checking the complete EBBG compatible and ordered Tianma compatible list. Workflow fix commit: `49dca0e1a12c7f504fc78bd127b7b0b94ae3b0ce`.
- [ ] Await the new workflow run and inspect the panel assertion step and published manifest before marking compiled DTB validation complete.
- [ ] Hardware boot, panel startup, touch, suspend/resume, active DTBO selection, and Android boot-image packaging remain unverified.


## CI #49 failure analysis and direct DTB property check (2026-12-22)

- [x] Run #49 (`51192793886`, workflow commit `49dca0e1a12c7f504fc78bd127b7b0b94ae3b0ce`) installed and verified LLVM 23.1.8, configured the Beryllium build, and compiled the kernel objects through `vmlinux` and `Image.gz` generation. The workflow then failed in the compiled-DTB assertion step; artifact publication was skipped.
- [x] The failure occurred after the root-compatible checks. The revised `dtc -I dtb -O dts` assertions were unnecessarily invoking a full decompile of the SDM845 tree, which emits numerous inherited `unique_unit_address` warnings and made this validation route unsuitable.
- [x] Replaced the decompile/grep route with direct libfdt reads via `fdtget` at the actual nested panel node `/soc@0/display-subsystem@ae00000/dsi@ae96000/panel@0`. The workflow now asserts the exact EBBG value `ebbg,ft8719` and ordered Tianma values `tianma,fhd-video novatek,nt36672a`. Fix commit: `bfcabb83fa21be5f9a78b686e42e53eec443c943`.
- [ ] Await CI run for `bfcabb83fa21be5f9a78b686e42e53eec443c943`; verify direct panel-node reads, manifest generation, and artifact upload before marking DTB validation complete.
- [ ] Root-compatible/board-id/msm-id source values remain unchanged pending bootloader/DTBO evidence.
- [ ] Hardware boot, display, touch, suspend/resume, DTBO selection, and Android boot-image packaging remain unverified.


## CI #50 failure and panel-node discovery correction (2026-12-22)

- [x] Run #50 (51193457928, source commit bfcabb83fa21be5f9a78b686e42e53eec443c943) completed the LLVM 23.1.8 setup, final Beryllium/BakaSU configuration assertions, full Image.gz dtbs compilation, and generated both EBBG and Tianma DTBs.
- [x] The run failed only in the post-build panel assertion: fdtget returned FDT_ERR_NOTFOUND for the guessed absolute path /soc@0/display-subsystem@ae00000/dsi@ae96000/panel@0. This proves the hard-coded path did not match the compiled DTB node path; it does not indicate a kernel compile failure.
- [x] Replaced the guessed path with recursive DTB traversal using fdtget -l and compatible-property matching. The workflow now discovers the EBBG node by ebbg,ft8719 and Tianma node by tianma,fhd-video novatek,nt36672a, then re-reads and asserts each compatible property.
- [ ] Run CI against the recursive node-discovery correction; confirm both nodes are found and artifact upload completes.
- [ ] Inspect uploaded build manifest and hashes after a successful run.
- [ ] This remains compile/DTB structural validation only; boot image packaging, bootloader compatibility, panel output, touch, and on-device boot remain unverified.


## CI #52 recursive panel lookup follow-up (2026-12-22)

- [x] Run #52 (51194182423, commit 803654d88ad9c7b45f5f1352b9b180dabbe4fbaf) successfully installed LLVM 23.1.8, passed compiler/AArch64 checks and final Beryllium/BakaSU configuration assertions, and completed the full Image.gz + DTB compile. Both DTBs were generated and board-id, msm-id, and root-compatible assertions passed.
- [x] The recursive lookup found the correct panel node at /soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0. The assertion still failed because the helper printed a literal backslash-n at the end of the path, causing fdtget to look up a non-existent node name. This is a workflow output-format bug, not a source compile or panel-compatible mismatch.
- [x] Fixed the helper to print the discovered node path without a trailing newline (commit 65a1cf8cccbfc83e2acc6b9f7e3a04693e35209d).
- [ ] Validate the no-newline path fix in the next CI run; require both panel compatible assertions and artifact upload to pass.
- [ ] Device boot/package and physical panel/touch validation remain pending.


## CI #53 and BakaSU access-hook follow-up (2026-12-22)

- [x] CI #53 (run `51194719847`, commit `65a1cf8cccbfc83e2acc6b9f7e3a04693e35209d`) completed successfully after correcting the recursive DTB panel-node helper to print a path without a trailing newline.
- [x] CI #53 job completed all steps, including LLVM toolchain setup, final Beryllium configuration preparation, kernel/DTB build, and artifact publication.
- [x] CI #53 published artifact `17605565924` (17,372,143 bytes; archive SHA-256 `6bf0ba0a73c27c81d1cf362b7d9637202401c9f41e3bb79e0e45a4f28115eaf5`). Artifact includes the kernel build outputs and `BUILD-MANIFEST.txt` selected by the workflow. This is compile/artifact evidence only, not a bootable Android boot image or on-device validation.
- [x] Re-audited current Linux 6.18 `fs/open.c`: `faccessat` invokes the pinned Manual Hook handler before `do_faccessat()`; `faccessat2` currently invokes `do_faccessat()` directly and has no explicit BakaSU Manual Hook call.
- [ ] Do not blindly add the legacy `ksu_handle_faccessat` to `faccessat2`: verify the pinned BakaSU handler's flag semantics and compatibility with Linux 6.18 first. Decide whether a safe shared wrapper or a dedicated hook is required, then add a checker assertion and compile validation.
- [ ] Download and inspect CI #53 artifact contents/manifest and retain exact hashes for each output; current verified evidence is the GitHub artifact metadata and successful upload step.
- [ ] Boot-chain inspection and real-device boot/display/touch validation remain open. CI #53 does not establish that the device will pass the POCO logo or reach Android.

## CI #53 and BakaSU access-hook follow-up (2026-12-22)

- [x] CI #53 (run `51194719847`, commit `65a1cf8cccbfc83e2acc6b9f7e3a04693e35209d`) completed successfully with LLVM 23.1.8.
- [x] Full BakaSU-enabled ARM64 kernel link and `Image.gz` generation passed; both Beryllium panel DTBs compiled.
- [x] Compiled-DTB validation passed for board ID, MSM ID, root compatible, and recursively discovered EBBG/Tianma panel compatible properties. Both selected panel nodes are `/soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0` in their respective DTBs.
- [x] CI artifact uploaded: `SynThink-6.18-beryllium-65a1cf8cccbfc83e2acc6b9f7e3a04693e35209d` (artifact ID `17605565924`; ZIP SHA-256 `6bf0ba0a73c27c81d1cf362b7d9637202401c9f41e3bb79e0e45a4f28115eaf5`). Contains Image.gz, both DTBs, .config, System.map and BUILD-MANIFEST.
- [x] Semantic review found the BakaSU Manual Hook was called from `faccessat` but not `faccessat2`. Added the same hook to `faccessat2`; the pinned BakaSU handler names its fourth parameter `__unused_flags`, so the flags pointer is passed for signature consistency but is intentionally not interpreted by this handler; commit `4d1e4e153cbce1d55650ed2a51d5458abe9fa81c`.
- [ ] CI for commit `4d1e4e1` must pass before marking the new `faccessat2` call site build-verified.
- [ ] Review whether the BakaSU handler's flag handling and compat syscall coverage require further changes; do not assume hook presence alone proves runtime behavior.
- [ ] Build artifact is not a flashable boot image. Boot header/DTBO/vbmeta packaging and on-device boot/display/touch remain unverified.


## CI #54 — faccessat2 hook validation (2026-12-22)

- [x] Confirmed the current `fs/open.c` source now calls `ksu_handle_faccessat(&dfd, &filename, &mode, &flags)` from `SYSCALL_DEFINE4(faccessat2)`; the earlier ledger statement that faccessat2 had no hook is superseded by commit `4d1e4e153cbce1d55650ed2a51d5458abe9fa81c`.
- [x] The hook receives the syscall's actual flags pointer; this preserves the distinction between `faccessat` (NULL flags) and `faccessat2` (user-supplied flags) at the call site.
- [ ] CI #54 (run `51195442280`, job `158124883256`, commit `4d1e4e153cbce1d55650ed2a51d5458abe9fa81c`) is running. Wait for the full compile, DTB checks, and artifact upload before marking this call-site change build-verified.
- [ ] Still pending: inspect the pinned BakaSU handler implementation for flag semantics and audit 32-bit compat syscall routing. Presence of a call site is not proof of correct runtime behavior.
- [ ] Still pending: inspect the contents and per-file hashes of CI #53's artifact; verify Android boot-image/DTBO/vbmeta packaging and on-device boot/display/touch separately.


## CI #53 artifact inspection (2026-12-22)

- [x] Downloaded and inspected artifact `17605565924`; ZIP contains `Image.gz` (15,762,567 bytes), EBBG DTB (105,528 bytes), Tianma DTB (105,552 bytes), `System.map` (8,818,696 bytes), and `synthink-manifest/BUILD-MANIFEST.txt` (726 bytes).
- [x] Recomputed SHA-256 from extracted ZIP members and matched the manifest:
  - `Image.gz`: `a481f623df9d7a4d7477da79cbbbfbabda88b82c28fbc5a6a781b704449367ab`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config` manifest hash: `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`
- [ ] Artifact ZIP does not actually contain `.config`, although the manifest records its hash. Correct the workflow to publish `.config` as an artifact member (or explicitly remove the claim that it is included); preserve the manifest hash so configuration provenance remains auditable.
- [ ] CI #54 remains the validation gate for the subsequent `faccessat2` source change; its result is not inferred from CI #53.



## CI #55 — artifact configuration inclusion fix (2026-12-22)

- [x] Identified why `.config` was absent from the CI #53 ZIP: GitHub Actions artifact upload excludes hidden files by default, while Kbuild writes the config as `out/.config`.
- [x] Enabled `include-hidden-files: true` on the artifact upload step (commit `bc4f76e5c4157a2ab366c1e54c312ccd9de21b7e`). The upload path remains explicit; this change is intended to include the merged final config without changing kernel build inputs.
- [ ] CI #55 (run `51195695715`, commit `bc4f76e5c4157a2ab366c1e54c312ccd9de21b7e`) is queued. Confirm the next artifact contains `.config` and that its SHA-256 matches the manifest.
- [ ] CI #54 (run `51195442280`) is still listed as in progress at the time of this update; check whether it completes or is cancelled by the newer push. Do not infer its result.


## CI #55 artifact verification and BakaSU faccessat audit (2026-12-22)

- [x] CI #55 completed successfully (run `51195695715`, artifact `17605766000`, commit `bc4f76e5c4157a2ab366c1e54c312ccd9de21b7e`).
- [x] Downloaded artifact ZIP and confirmed it now contains `.config` (317,514 bytes), alongside `Image.gz`, both Beryllium DTBs, `System.map`, and `BUILD-MANIFEST.txt`.
- [x] Recomputed SHA-256 for `Image.gz`, both DTBs, and `.config`; all four exactly match the manifest. This closes the CI #53 hidden-config artifact gap.
- [x] Rechecked pinned BakaSU manual-hook checker at `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`: it explicitly checks for `ksu_handle_faccessat` in `fs/open.c`; the current kernel call sites exist in both `faccessat` and `faccessat2`.
- [x] Confirmed the pinned BakaSU syscall-hook manager registers native `__NR_faccessat` and AArch32 compat `faccessat`; its syscall-dispatch list does not separately register `faccessat2`. The direct manual call in `fs/open.c` is therefore an additional call path, not evidence that the BakaSU syscall dispatcher itself hooks `faccessat2`.
- [ ] Still pending: inspect the actual `ksu_handle_faccessat` implementation and verify whether its optional `flags` pointer is intentionally consumed or ignored; test `AT_EACCESS`, `AT_SYMLINK_NOFOLLOW`, and invalid flag behavior against native and compat callers.
- [ ] Still pending: verify AArch32 compat `faccessat2` routing on arm64; the current source audit has not yet established whether the compat syscall entry reaches the manual hook.
- [x] CI #54 itself was cancelled, but GitHub compare confirms `4d1e4e15` is the merge base/ancestor of CI #55 commit `bc4f76e5`; therefore CI #55 compiled the faccessat2 hook change together with the artifact fix.
- [ ] Still pending: Android boot image + DTBO integration, bootloader selection/AVB compatibility, and on-device boot/display/touch validation.



## CI #55 artifact verification and faccessat2 hardening (2026-12-22)

- [x] CI #55 (run `51195695715`, commit `bc4f76e5c4157a2ab366c1e54c312ccd9de21b7e`) completed successfully: compiler purge, LLVM 23.1.8 installation, AArch64 probe, kernel configuration, Image.gz + both DTBs build, DTB identity/panel assertions, and artifact upload all passed.
- [x] Downloaded artifact `17605766000` and confirmed it now contains `.config` (317,514 bytes), `Image.gz` (15,762,890 bytes), both Beryllium DTBs, `System.map`, and `BUILD-MANIFEST.txt`.
- [x] Independently recomputed SHA-256 for Image.gz, EBBG DTB, Tianma DTB, and `.config`; all four hashes match the manifest exactly. Artifact archive digest: `sha256:9e4aa8df81ad72c0887920c194c2341caa42d20bbbe4d9f597bb9fb558d6e853`.
- [x] Audited pinned BakaSU commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`: its manual `ksu_handle_faccessat` implementation accepts the fourth flags pointer as an intentionally unused argument. The 6.18 `faccessat2` call therefore passes `&flags` without changing BakaSU's handler semantics; the syscall continues into `do_faccessat(..., flags)`.
- [x] Added `scripts/synthink/check_bakasu_faccessat_hooks.py` to assert the handler declaration and the exact call-site wiring for both `faccessat` (NULL flags) and `faccessat2` (pointer to syscall flags, forwarded to `do_faccessat`).
- [x] Added this audit to `.github/workflows/llvm-toolchain.yml` and added `scripts/synthink/**` to its push path filter. Commits: `07c799ed`, `5144a5b6`, `54e0ff5f`, `d6c2adcd`.
- [ ] CI #56 (run `51196602851`, commit `d6c2adcdf9de887c3b1dfb08d13245b474df374f`) is running; wait for the new static hook audit and full build to pass.
- [ ] CI #54 was cancelled by the subsequent push and is not evidence for the faccessat2 change. CI #56 is the validation gate.
- [ ] Still pending: full audit of 32-bit compat syscall dispatch and end-to-end BakaSU Manager/daemon runtime; Android boot-image packaging and on-device boot/display/touch remain unverified.



## BakaSU pinned handler semantics — faccessat flags (2026-12-22)

- [x] Inspected `kernel/feature/sucompat.h` and `kernel/feature/sucompat.c` at pinned BakaSU commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`.
- [x] Confirmed the manual-hook API declares the fourth parameter as `int *__unused_flags`; the implementation intentionally does not read or modify it. Passing `NULL` from `faccessat` and `&flags` from `faccessat2` is therefore compatible with the pinned handler contract; no flags-forwarding change is required for BakaSU's su-path rewrite.
- [x] Confirmed the handler only rewrites the filename for an allowed UID when su-compat is enabled and `ksud` exists; it does not replace the kernel's normal permission/flag validation. The original syscall continues through `do_faccessat(..., flags)`.
- [ ] Still pending: independently verify AArch32 compat syscall table routing for `faccessat2` on arm64 and whether a compat wrapper exists in this exact Linux 6.18 tree. Do not claim compat coverage from the native hook alone.
- [ ] Still pending: add focused static/CI assertions for the two native manual-hook call sites and run runtime checks on device when a bootable image is available.



## CI #55 artifact verification and CI #56 hook-audit repair (2026-12-22)

- [x] CI #55 passed (run `51195695715`, commit `bc4f76e5c4157a2ab366c1e54c312ccd9de21b7e`); artifact `17605766000` downloaded and inspected.
- [x] Artifact now contains `.config` (317,514 bytes), `Image.gz` (15,762,890 bytes), both Beryllium DTBs, `System.map`, and `BUILD-MANIFEST.txt`.
- [x] Recomputed SHA-256 matches manifest for all checked build inputs:
  - `Image.gz`: `3eb5ee8ab66d800df93c1c2f0f2e4c288d3803cc7e134e48a456a62c0d966ff2`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config`: `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`
- [x] CI #56 failed before compilation because the new audit script called `syscall_body()` with three arguments while its helper accepted two. This was a test-script defect, not a kernel compile failure.
- [x] Updated `scripts/synthink/check_bakasu_faccessat_hooks.py` to locate the full `SYSCALL_DEFINE<n>(name, ...)` declaration and corrected its regex escaping. Commits: `3a3d9476`, `2da95458`, `26aeafdf`.
- [ ] Re-run the hook audit and full build on the current source; do not treat the parser fix as validated until a green CI run.
- [ ] Still pending: inspect pinned BakaSU handler semantics for `flags`, confirm compat syscall paths, and validate runtime behavior. The call-site check alone does not establish complete manual-hook coverage.
- [ ] Still pending: create a bootable Android boot image/DTBO package and test boot, display, touch, and BakaSU on hardware. Current CI artifact is not flashable as-is.


## AArch32 faccessat syscall routing audit (2026-12-22)

- [x] Inspected `arch/arm64/tools/syscall_32.tbl`: `faccessat` (334) maps to `sys_faccessat`; `faccessat2` (439) maps to `sys_faccessat2`.
- [x] Inspected `arch/arm64/tools/syscall_64.tbl`: native `faccessat` (48) and `faccessat2` (439) map to their corresponding `sys_*` wrappers.
- [x] Inspected `arch/arm64/kernel/sys32.c`: the AArch32 common syscall table maps entries through `__arm64_##sym`, so both common entries reach the shared arm64 syscall wrappers and therefore the manual-hook call sites in `fs/open.c`. This is source-level routing evidence, not runtime validation on device.
- [x] Added the syscall-table routing assertions to `scripts/synthink/check_bakasu_faccessat_hooks.py` (commit `3f47417c38`).
- [ ] CI #62 (run `51196825043`, commit `3f47417c38`) is queued; wait for the static audit and full kernel build to complete.
- [ ] CI #56 failed because the first checker revision called a two-argument parser with three arguments. The parser was corrected in subsequent commits; runs #57–#61 were cancelled by newer pushes. Do not count any of those as successful validation.
- [ ] Still pending: runtime BakaSU tests for native and AArch32 callers, and full device boot/display/touch testing.



## Current verified status snapshot (2026-12-22)

- [x] Artifact provenance gap closed: CI #55 ZIP includes the hidden `.config`; its bytes and SHA-256 match `BUILD-MANIFEST.txt`.
- [x] BakaSU handler flag contract inspected at pinned submodule commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`: the fourth `ksu_handle_faccessat` argument is intentionally unused by the pinned implementation. Kernel syscall flag validation remains in `do_faccessat()`.
- [x] AArch32 and native syscall tables both map `faccessat` and `faccessat2` to their shared `sys_*` entries; `arch/arm64/kernel/sys32.c` maps common compat entries through `__arm64_##sym`. This is static routing evidence only.
- [x] Hook-audit parser defect identified in CI #56 and corrected in `scripts/synthink/check_bakasu_faccessat_hooks.py`. Intermediate CI runs #57–#61 were cancelled during successive script corrections and are not passing evidence.
- [ ] CI #62 (run `51196825043`, commit `3f47417c3897`) is currently in progress; its hook-audit step and full compile/artifact stages have not yet been reported as completed.
- [ ] Remaining BakaSU work: green CI for the final static checker, then runtime tests for su-path rewrite and native/AArch32 callers.
- [ ] Remaining device work: resolve panel clock discrepancy against the actual known-good 4.9 runtime, produce boot image + DTBO package with verified header/partition compatibility, and test boot/display/touch on device. No current artifact is a flashable Android boot image.


## CI #55 final configuration audit (2026-12-22)

- [x] Inspected the actual archived `.config` rather than relying only on workflow grep output. Confirmed `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KALLSYMS_ALL=y`, `CONFIG_SECURITY_SELINUX=y`, `CONFIG_DRM_MSM=y`, both panel drivers built-in, and both configured touch drivers built-in.
- [x] Confirmed the intended hook mode: tracepoint hook disabled, SUSFS disabled, automatic setuid/initrc LSM hooks disabled for Linux 6.18, and automatic input-handler hook enabled.
- [ ] CI #62 static BakaSU syscall audit has passed; full compiler/build/artifact stages remain in progress at the latest poll. No compile result is claimed yet.


## CI #62 — AArch32 faccessat routing and full build verified (2026-12-22)

- [x] CI #62 completed successfully: run `51196825043`, commit `3f47417c3897ee8e7690fe3d1a681b44e7a7c9ad`.
- [x] The custom BakaSU audit passed before compilation. It checks the native `faccessat` and `faccessat2` handler call sites, preserves the `flags` pointer for `faccessat2`, and verifies the arm64 native/AArch32 syscall-table routing through shared wrappers.
- [x] LLVM 23.1.8 full ARM64 kernel link completed; `vmlinux`, `System.map`, `Image`, and `Image.gz` were generated.
- [x] Both Beryllium DTBs passed compiled-DTB identity and panel-node validation. CI log reports EBBG and Tianma panel node paths under `/soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0`.
- [x] Artifact uploaded: ID `17605574309`, size 17,439,178 bytes; ZIP SHA-256 `4758387e819067047b93ab7be8041cd24ec32ba50c70c6f4d5d3a025992c139f`. Artifact includes `.config`, `Image.gz`, both DTBs, `System.map`, and `BUILD-MANIFEST.txt`.
- [ ] Artifact #62 has not yet been downloaded and independently inspected; manifest hashes still need recomputation for this run.
- [ ] Static routing is not an on-device AArch32 runtime test. BakaSU Manager/daemon and su-path behavior remain unverified on hardware.
- [ ] Android boot-image/DTBO packaging and POCO F1 boot, display, brightness, touch, and suspend/resume tests remain pending.

## BakaSU audit follow-up — source coverage (2026-12-22)

- [x] Re-read current hook call sites in `fs/open.c`, `fs/exec.c`, `fs/read_write.c`, `fs/stat.c`, `kernel/sys.c`, and `kernel/reboot.c`.
- [x] Confirmed the current tree contains the expected handler references for setresuid, read, execveat/post-execveat, stat/newfstatat/fstat64, faccessat/faccessat2, and reboot.
- [ ] The dedicated custom checker currently gives detailed assertions for the faccessat/faccessat2 path; broader assertions for every manual-hook family are still pending.
- [ ] Review compat-specific stat and exec syscall entry paths separately before claiming complete compat hook coverage.


## CI #62 final result and syscall-audit trigger hardening (2026-12-22)

- [x] CI #62 (run `51196825043`, commit `3f47417c3897ee8e7690fe3d1a681b44e7a7c9ad`) completed successfully. The dedicated BakaSU access-hook audit passed, LLVM 23.1.8 compiled and linked the ARM64 kernel, both Beryllium DTBs passed identity/panel assertions, and the artifact upload completed.
- [x] Artifact #62 metadata: ID `17605574309`, 17,439,178 bytes, archive SHA-256 `4758387e819067047b93ab7be8041cd24ec32ba50c70c6f4d5d3a025992c139f`. Per-file manifest/hash recomputation remains pending.
- [x] Identified a CI coverage gap: the audit reads `arch/arm64/kernel/sys32.c` and both `arch/arm64/tools/syscall_{32,64}.tbl`, but edits to those files did not trigger the workflow.
- [x] Added all three syscall-routing source paths to the workflow push filter (commit `141f39108ccc5d7c0dd5e46c826946b81d385b8a`). This ensures future compat-table changes rerun the audit and full build.
- [ ] CI triggered by commit `141f3910` must pass; this workflow-only change has not yet been validated by its own run.
- [ ] Download artifact #62 and recompute the hashes of `Image.gz`, both DTBs, and `.config` against `BUILD-MANIFEST.txt`.
- [ ] Expand semantic/compat review beyond static syscall-table routing: runtime BakaSU behavior for native and AArch32 callers, plus compat stat/exec paths, is not yet device-verified.
- [ ] Android boot-image/DTBO/vbmeta packaging and POCO F1 boot/display/touch/suspend validation remain incomplete. No current CI artifact is claimed to be flashable.


## BakaSU full manual-hook static audit expansion (2026-12-22)

- [x] Expanded `scripts/synthink/check_bakasu_faccessat_hooks.py` beyond the prior faccessat-only assertions.
- [x] The checker now validates the hook call sites in their owning source files: pre/post execveat, setresuid, read argument rewrite, newfstatat/newfstat/fstat64/fstatat64, reboot, and faccessat/faccessat2.
- [x] Kept the syscall-table assertions for native and AArch32 faccessat/faccessat2 routing.
- [ ] The expanded checker has not yet been executed by CI. CI #63 must pass before this wider static audit is considered validated.
- [ ] This is source-level coverage only; it does not establish runtime behavior for compat syscalls, BakaSU daemon/Manager, or the device.


## CI #62 artifact hash verification and latest audit state (2026-12-22)

- [x] Downloaded CI #62 artifact `17605574309` and verified archive SHA-256: `4758387e819067047b93ab7be8041cd24ec32ba50c70c6f4d5d3a025992c139f`.
- [x] Extracted archive contains `.config` (317,514 bytes), `Image.gz` (15,759,539 bytes), both Beryllium DTBs, `System.map`, and `BUILD-MANIFEST.txt`.
- [x] Recomputed manifest hashes from extracted files; all four match:
  - `Image.gz`: `2f5d8db4f9761fe469cb9cb836c2311d825966ef8089600f741e18405d042eb7`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config`: `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`
- [x] Workflow path filter now includes `arch/arm64/kernel/sys32.c` and both arm64 syscall tables (commit `141f39108ccc5d7c0dd5e46c826946b81d385b8a`).
- [ ] CI #63 (run `51197556238`) and CI #64 (run `51197596435`) were cancelled by newer pushes; neither validates the workflow-only change or expanded audit.
- [ ] CI #65 (run `51197626428`, commit `ba16a84243bad85161ebb383f67c889f895cba93`) is currently in progress. Its expanded BakaSU hook checker and full build remain the current validation gate.
- [ ] Device runtime checks, boot-image/DTBO packaging, and panel/touch validation remain pending.


## CI #65 — expanded BakaSU Manual Hook audit and full build (2026-12-22)

- [x] CI #65 (run `51197626428`, commit `ba16a84243bad85161ebb383f67c889f895cba93`) completed successfully.
- [x] The expanded Python audit passed before compilation. It checks the call sites in their owning syscall/helper bodies for setresuid, read argument rewriting, pre/post execveat, stat return hooks, reboot, faccessat and faccessat2.
- [x] The audit also checks native and AArch32 syscall-table entries for faccessat/faccessat2 and their shared arm64 wrapper mapping.
- [x] LLVM 23.1.8 toolchain verification, final Beryllium Kconfig merge/preparation, full ARM64 kernel build/link, and both compiled Beryllium DTB validations passed in the same run.
- [x] Artifact uploaded: ID `17606138821`, size 17,439,866 bytes, archive SHA-256 `eb3f6dbf421ab3529be845ce63ef472354d13e775e57afee1ad40243f73d6766`. [CI #65](https://github.com/synarwars/SynThink-6.18/actions/runs/51197626428) · [artifact](https://github.com/synarwars/SynThink-6.18/actions/runs/51197626428/artifacts/17606138821).
- [ ] Independently download/extract artifact #65 and recompute per-file hashes against `BUILD-MANIFEST.txt`; upload success alone is not hash-verification evidence.
- [ ] Static checker success is source-level evidence only. Continue semantic review of each BakaSU hook against the pinned implementation, especially compat stat/exec paths and return-hook behavior; perform native/AArch32 runtime checks when a bootable image exists.
- [ ] Current artifact is still a kernel/DTB build artifact, not a verified Android boot image. Boot header/page size, DTB/DTBO/vbmeta handling, packaging, physical boot, display, backlight, touch and suspend/resume remain pending.

## CI #65 artifact independently verified (2026-12-22)

- [x] Downloaded artifact #65 (ID `17606138821`) and recomputed archive SHA-256: `eb3f6dbf421ab3529be845ce63ef472354d13e775e57afee1ad40243f73d6766`; matches GitHub artifact metadata.
- [x] Extracted ZIP contains `Image.gz` (15,759,673 bytes), EBBG DTB (105,528 bytes), Tianma DTB (105,552 bytes), hidden `.config` (317,514 bytes), `System.map` (8,818,750 bytes), and `synthink-manifest/BUILD-MANIFEST.txt`.
- [x] Recomputed all four hashes recorded in the build manifest; all match:
  - `Image.gz`: `d53c1aa3ecf3e94c1d984bc1f098993c71f2829787eeceaa41cc29baefae3d2f`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config`: `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`
- [ ] `System.map` is present but not currently covered by the manifest hash list; consider adding its digest to the provenance manifest in a future workflow improvement.
- [ ] No Android boot image, DTBO, or vbmeta artifact is included. Packaging and physical device validation remain blocked on boot-chain inspection and runtime testing.

## Build provenance manifest hardening (2026-12-22)

- [x] CI #65 artifact inspection found `System.map` was uploaded but omitted from the manifest's SHA-256 list.
- [x] Updated `.github/workflows/llvm-toolchain.yml` to include `out/System.map` in the manifest hash command (commit `2df8a941b5acac676de6f8bdd99b5b47f36b5933`).
- [ ] The workflow-triggered run for this change must pass, and its new manifest must be independently checked before marking System.map provenance validation complete.


## CI #66 artifact and Manual Hook follow-up (2026-12-22)

- [x] CI #66 (run `51198264049`, commit `2df8a941b5acac676de6f8bdd99b5b47f36b5933`) completed successfully; LLVM 23.1.8 setup, BakaSU faccessat audit, merged ARM64 config preparation, and artifact publication all passed.
- [x] Downloaded and independently inspected artifact `17605872530` (17,441,752 bytes; archive SHA-256 `d13f9a4f676d349a4696f03c227e5b4ac5aafeae2fe2ed59f0ae6739ed5afb59`).
- [x] Recomputed and matched all five manifest payload hashes: `Image.gz` = `6a6fa16ca88ea0f8c39d4ccc25c9ef014fa61fbd7dd54b602286ea86e5964691`; EBBG DTB = `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`; Tianma DTB = `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`; `.config` = `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`; `System.map` = `4166a9ddf475a3711496195bde9f12d621ee925bb1c0f6a18d17ba80b9e2482e`.
- [x] Reviewed the actual `fs/open.c` bodies: `faccessat` calls `ksu_handle_faccessat(&dfd, &filename, &mode, NULL)` before `do_faccessat(..., 0)`; `faccessat2` passes `&flags` and forwards the potentially adjusted flags to `do_faccessat`. This confirms the intended argument flow at these two syscall entry points.
- [x] Compared the pinned BakaSU `kernel/tools/manual_hook_check.mk` at `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`: its required manual-hook check is `ksu_handle_faccessat` in `fs/open.c`; it does not require a separate `access` hook. Keep the current implementation aligned with the pinned contract and do not add an unrequested duplicate hook. A broader behavior test of userspace `access()` remains optional runtime coverage, not a missing required hook.
- [ ] Continue semantic audit of the remaining Manual Hook sites and compat paths; the static checker is not runtime validation.
- [ ] Device boot-chain, Android 13 userspace/vendor compatibility, panel/touch, suspend/resume and runtime validation remain pending. CI artifact is a kernel payload plus standalone DTBs, not a flashable boot image and not proof of bootability.


## Pinned BakaSU contract cross-check (2026-12-22)

- [x] Read the exact pinned `KernelSU/kernel/tools/manual_hook_check.mk` from BakaSU commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`. It requires `ksu_handle_faccessat` in `fs/open.c`, plus the existing setresuid, sys_read, execveat, stat and reboot hooks; it does not specify a separate `access` syscall hook.
- [x] Confirmed the repository's hook audit is intentionally stricter than the upstream token-only check for faccessat/faccessat2: it checks call placement, pointer arguments, forwarding of adjusted flags, syscall table entries, and AArch32 shared-wrapper routing.
- [ ] Runtime behavior of BakaSU manager/allowlist and root operations on the Android 13 ROM is not yet tested; static checks do not establish successful root operation on-device.


## BakaSU access() alias coverage review (2026-12-22)

- [x] Re-read the current Linux 6.18 `fs/open.c` access-family implementations rather than relying on token-presence checks.
- [x] Confirmed `faccessat` and `faccessat2` invoke `ksu_handle_faccessat()` before entering `do_faccessat()`; the latter forwards the possibly adjusted pathname, dirfd, mode and flags.
- [x] Confirmed the separate `SYSCALL_DEFINE2(access)` entry currently calls `do_faccessat(AT_FDCWD, filename, mode, 0)` directly and therefore does **not** pass through the BakaSU Manual Hook at the syscall entry.
- [ ] Determine from the pinned BakaSU commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd` and its legacy integration whether `access()` is intentionally outside sucompat rewriting or whether this is a real coverage gap. Do not add a second hook or alter generic `do_faccessat()` until duplicate-call and credential/path semantics are checked.
- [ ] If the pinned contract requires `access()` coverage, add a narrowly scoped manual hook and a dedicated checker assertion, then run full LLVM 23.1.8 CI. If it does not, document the intentional exclusion and add a regression assertion so the distinction stays explicit.
- [ ] This is a source-level finding only; no runtime BakaSU behavior is claimed. Native/AArch32 runtime testing remains pending.

## CI #66 provenance result (2026-12-22)

- [x] CI #66 (run `51198264049`, commit `2df8a941b5acac676de6f8bdd99b5b47f36b5933`) completed successfully.
- [x] Downloaded artifact `17605872530` and independently recomputed the five payload hashes; `Image.gz`, both Beryllium DTBs, `.config`, and `System.map` all match `BUILD-MANIFEST.txt` (details recorded in the preceding CI #66 entry).
- [x] The workflow change that adds `System.map` to the manifest hash list is therefore validated by a successful build and matching artifact contents.
- [ ] CI success and matching hashes do not validate Android boot-image/DTBO packaging or physical boot/display/touch behavior.


## Artifact verification and manifest path correction (2026-12-22)

- [x] Run #66 (workflow run `51198264049`, workflow commit `2df8a941b5acac676de6f8bdd99b5b47f36b5933`) completed successfully. All workflow steps passed, including the full ARM64 `Image.gz dtbs` build and artifact upload.
- [x] Downloaded and inspected artifact `17605872530` (`SynThink-6.18-beryllium-2df8a941b5acac676de6f8bdd99b5b47f36b5933`, 17,441,752 bytes). It contains `Image.gz`, EBBG DTB, Tianma DTB, `.config`, `System.map`, and `synthink-manifest/BUILD-MANIFEST.txt`.
- [x] Independently recomputed SHA-256 for all five build outputs against the manifest; all five matched. This verifies artifact integrity, not device bootability.
- [x] Found a manifest usability mismatch: upload-artifact stores the selected files at artifact-root-relative paths, while manifest hash entries used workspace paths prefixed with `out/`. Corrected workflow to emit artifact-relative paths and calculate hashes from inside `out/` (commit `5758271dc795837ddd2640775cf06a424433c7e7`).
- [ ] Validate the manifest-path correction in the next CI run and re-download/recheck the new artifact.
- [ ] Continue boot-chain investigation: compare known-good Android 13 boot image header/page size/cmdline/DTB placement and separate DTBO contents before producing any flashable boot image.
- [ ] Resolve the known-good Tianma mode discrepancy (runtime-reported 147160 kHz versus current source mode 161331 kHz) against the legacy panel driver/DTB before changing panel timing.
- [ ] Continue BakaSU semantic review beyond static hook-presence checks; verify compat syscall behavior, hook argument mutation/return handling, and runtime behavior after first boot.


## CI #67 artifact-relative manifest verification (2026-12-22)

- [x] Run #67 (workflow run `51199383721`, commit `5758271dc795837ddd2640775cf06a424433c7e7`) completed successfully.
- [x] Downloaded artifact `17607053618` (17,443,306 bytes) and confirmed the manifest now names artifact-root-relative paths for `Image.gz`, both DTBs, `.config`, and `System.map`.
- [x] Independently recomputed all five SHA-256 hashes from the downloaded ZIP; all five match the manifest. `Image.gz` = `be6871161493744b7c37fdeaff393eb6d1acb147513069459abed167aeaedc87`; EBBG DTB = `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`; Tianma DTB = `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`; `.config` = `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`; `System.map` = `e6013ef915adc85b09c204ddacf6526be2aeff3502fb6e5bf10b5f25e4d1e212`. The archive contains exactly the expected five payload files plus the manifest.
- [x] Added an in-workflow pre-upload validation step (commit `70c9da2512e0b0501d2bccebcba2d9a0ca385a86`) that checks each of the five manifest paths exists under `out/`, recalculates its SHA-256, and fails the job if any path/hash differs or the count is not five.
- [ ] Validate this new pre-upload manifest self-check in CI #68 and independently inspect the next uploaded artifact.
- [ ] Build a bootable Android boot image only after the known-good boot header, command line, DTB/DTBO and AVB layout have been compared; current artifact remains kernel payload + standalone DTBs, not flashable.
- [ ] Continue source-level BakaSU semantic review and Android 13 compatibility validation; no on-device root/boot result is claimed.


## ARM64 BakaSU access syscall ABI audit (2026-12-22)

- [x] Inspected the actual ARM64 syscall tables. Native AArch64 exposes `faccessat` (48) and `faccessat2` (439); AArch32 compat exposes `faccessat` (334) and `faccessat2` (439).
- [x] Neither target syscall table exposes an `access` syscall entry. The generic `SYSCALL_DEFINE2(access)` implementation in `fs/open.c` is not wired into either target ABI table, so it is not an unhooked syscall path for this device. Keep the BakaSU hook on `faccessat`/`faccessat2`; do not add a redundant generic helper hook.
- [ ] Add/retain a regression assertion for this ABI-table property in the BakaSU audit and validate it in CI. Native and AArch32 runtime tests remain pending until the device boots.

## CI #68 — manifest self-check and artifact verification (2026-12-22)

- [x] Run #68 (workflow run `51201163912`, commit `70c9da2512e0b0501d2bccebcba2d9a0ca385a86`) completed successfully. All 10 workflow steps passed, including BakaSU audit, clean LLVM/Clang purge, LLVM 23.1.8 install, AArch64 compiler verification, merged Beryllium config preparation, pre-upload manifest self-check, and artifact publication.
- [x] Artifact `17607871325` downloaded and independently inspected. Archive size reported by GitHub: 17,442,563 bytes. Archive SHA-256: `d7b24cfbc05e0244d727d30af86af41d2d4ab87e7db04a42356f36c701cdff95`.
- [x] ZIP contains `Image.gz` (15,762,363 bytes), EBBG DTB (105,528 bytes), Tianma DTB (105,552 bytes), `.config` (317,514 bytes), `System.map` (8,818,750 bytes), and `synthink-manifest/BUILD-MANIFEST.txt`.
- [x] Independently recomputed all five payload SHA-256 values; every value matches the manifest:
  - `Image.gz`: `ebc01a3a69e00f6d7be9bd5c539e785fde0ba735f46f6a85ae4721a493717ef5`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config`: `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`
  - `System.map`: `3e9263118118341b9394c464348fb0b4171397c15c070eecb2fc548e60eaa45a`
- [x] Confirmed the BakaSU audit script includes a regression assertion that neither ARM64 native nor AArch32 syscall table exposes an unhooked `access` syscall entry. CI #68 passed this check.
- [ ] This remains a kernel payload + standalone DTB artifact, not an Android boot image. Boot header/page size, cmdline, DTB/DTBO placement and AVB/vbmeta compatibility are still not established; no flashability or device boot success is claimed.
- [ ] Device validation remains pending: boot, display/backlight, both touchscreen variants, DT2W, suspend/resume, thermal and performance behavior.

## CI #68 artifact verification and next gates (2026-12-22)

- [x] Run #68 (workflow run `51201163912`, commit `70c9da2512e0b0501d2bccebcba2d9a0ca385a86`) completed successfully; all 10 job steps passed, including BakaSU faccessat/faccessat2 audit, removal of preinstalled Clang/LLVM, installation and verification of kernel.org LLVM 23.1.8, final ARM64 config preparation, and artifact publication.
- [x] Downloaded and inspected artifact `17607871325` (`SynThink-6.18-beryllium-70c9da2512e0b0501d2bccebcba2d9a0ca385a86.zip`). It contains `Image.gz` (15,762,363 bytes), EBBG DTB (105,528 bytes), Tianma DTB (105,552 bytes), `.config` (317,514 bytes), `System.map` (8,818,750 bytes), and `synthink-manifest/BUILD-MANIFEST.txt`.
- [x] Independently recalculated all five payload SHA-256 values; each matches the manifest:
  - `Image.gz`: `ebc01a3a69e00f6d7be9bd5c539e785fde0ba735f46f6a85ae4721a493717ef5`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config`: `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`
  - `System.map`: `3e9263118118341b9394c464348fb0b4171397c15c070eecb2fc548e60eaa45a`
- [x] Added a regression guard to `scripts/synthink/check_bakasu_faccessat_hooks.py`: if either ARM64 syscall table later exposes an `access` entry, the audit now fails and requires explicit hook review. Commit: `4af7516128d8bd1efb84399bc719f3ba99e76397`.
- [ ] Confirm the new `access`-table regression guard in the next CI run.
- [ ] Continue compat-specific BakaSU stat/exec semantic review and resolve boot-chain/DTB selection and Tianma timing discrepancy before any flashable package is produced.
- [ ] On-device boot, display, touch, suspend/resume, and BakaSU runtime validation remain untested. The CI artifact is a kernel image plus standalone DTBs, not a boot.img or recovery-flashable ZIP.


## CI #75 and AArch32 access() hook validation (2026-12-22)

- [x] CI #75 (run `51202179566`, commit `524e287d93bbcbe41a2c6e7e8833d1c1430005b3`) completed successfully; all 10 workflow steps passed, including the expanded BakaSU checker, LLVM 23.1.8 toolchain verification, ARM64 config preparation, and artifact publication.
- [x] Artifact `17606794620` published (17,441,320 bytes; archive digest `7b9b7b02282e2a08bdc16b6fe5e5a789d6162f8fe48fc74d4e6e7682a2a549d5`). Artifact is kernel/DTB build output, not a boot image or recovery ZIP.
- [x] Corrected the stale access audit: AArch32 syscall 33 exposes `access`; the BakaSU hook now runs in `SYSCALL_DEFINE2(access)`, with `dfd = AT_FDCWD` initialized for both KSU-enabled and disabled builds and adjusted arguments forwarded to `do_faccessat()`.
- [x] Regression checker verifies the access hook and argument forwarding; CI #75 passed.
- [ ] Audit remaining compat syscall overrides individually, especially AArch32 `execveat` (table declares `compat_sys_execveat`), `fstatat64`, and `setresuid16`. Do not infer compat coverage solely from shared syscall wrappers.
- [ ] Boot-image/DTBO/AVB packaging and physical boot/display/touch/BakaSU runtime tests remain unverified.

## BakaSU AArch32 access() Manual Hook correction (2026-12-22)

- [x] CI #69 exposed an incorrect earlier audit conclusion: `arch/arm64/tools/syscall_32.tbl` contains `33 common access sys_access`. Native AArch64 has no standalone `access` entry, but AArch32 compat does.
- [x] Added `ksu_handle_faccessat(&dfd, &filename, &mode, NULL)` to `SYSCALL_DEFINE2(access)`, initializing `dfd = AT_FDCWD` for all configurations and forwarding the possibly rewritten arguments to `do_faccessat()`.
- [x] Extended the checker to require the access hook and verify that the adjusted dirfd, filename and mode are forwarded. The table assertion now explicitly requires the AArch32 legacy entry.
- [ ] Validate the corrected hook and checker in CI. Runtime AArch32 compat and BakaSU behavior remain untested until device boot.

## AArch32 compat Manual Hook path review (2026-12-22)

- [x] AArch32 `execve` and `execveat` compat helpers both call `do_execveat_common()`; the existing pre/post BakaSU hooks therefore cover those compat entry paths at source level.
- [x] AArch32 `fstatat64` maps to `sys_fstatat64`, whose `SYSCALL_DEFINE4(fstatat64)` body invokes `ksu_handle_stat`.
- [x] AArch32 `setresuid16` converts the 16-bit IDs then calls `__sys_setresuid()`; `setresuid32` routes to `sys_setresuid`, which also calls the hooked helper.
- [x] Extended `scripts/synthink/check_bakasu_faccessat_hooks.py` to assert the compat exec convergence and both setresuid table routes. Checker commit: `1823a6f1acdc33c12bd49b2fdc68258a3d1858c7`.
- [ ] Run CI against the expanded checker; runtime compat behavior is still untested.

## BakaSU execveat post-hook control-flow review (2026-12-22)

- [x] Re-read the actual `do_execveat_common()` implementation in the current tree after CI #68. The pre-hook runs after the `IS_ERR(filename)` guard and before argument counting / binary preparation, allowing BakaSU to adjust fd, filename, argv, envp and flags before execution.
- [x] Confirmed the post-hook is reached through the shared `out_ret` path after `bprm_execve()` and after the ordinary pre-execution failure paths that set `retval` (including allocation and argument-copy failures). It receives the final `retval` pointer.
- [x] Confirmed the early `IS_ERR(filename)` return occurs before either Manual Hook; this path has no valid `struct filename *` to pass to the hook and is intentionally not treated as a missing post-hook call.
- [ ] Continue semantic review against the exact pinned BakaSU implementation for hook return-value conventions, pointer lifetime/ownership after filename or argument rewriting, and compat-specific exec/stat routing. Static source placement is not runtime proof.
- [ ] No source change was made in this review; do not claim the remaining semantic/compat review is complete.


## AArch32 legacy access syscall correction (2026-12-22)

- [x] CI #69 (workflow run `51201907414`, commit `4af7516128d8bd1efb84399bc719f3ba99e76397`) exposed a real audit error: `arch/arm64/tools/syscall_32.tbl` contains syscall 33 `access` routed to `sys_access`. The earlier statement that neither target ABI exposes `access` was incorrect for AArch32 compat.
- [x] Confirmed `arch/arm64/kernel/sys32.c` maps common compat entries to shared `__arm64_sys_*` wrappers. Therefore the compat `access` entry reaches the generic `SYSCALL_DEFINE2(access)` body in `fs/open.c`.
- [x] Added the BakaSU Manual Hook to the legacy `access` syscall, initializing `dfd = AT_FDCWD`, passing `filename` and `mode` by reference with NULL flags, and forwarding the possibly adjusted `dfd` to `do_faccessat()`. Source commit `407bb492edd51b61a616dca2f691666599575be5`; argument-forwarding correction `4de3ca218117e7945a5f35693f56bb7a2236bc27`.
- [x] Updated the BakaSU regression checker to require the AArch32 `access -> sys_access` table route and the hook in the access syscall body. Checker commits `9c1809f459fbd105f89934dad00838f58a75db24` and `9aeff0dff0d55bd7c451709a4793ccd18b65461d` (regex matcher correction).
- [ ] Run CI against the corrected access hook and checker; verify static audit and full Image.gz/DTB build.
- [ ] Re-review the pinned BakaSU handler semantics for legacy access, including whether its argument rewriting is correctly honored by the syscall's AT_FDCWD path; no device runtime claim is made.


## CI #75 and BakaSU legacy access() guard follow-up (2026-12-22)

- [x] CI #75 (run `51202179566`, commit `524e287d93bbcbe41a2c6e7e8833d1c1430005b3`) completed successfully; all 10 workflow steps passed, including the BakaSU source audit, LLVM 23.1.8 toolchain, ARM64 config preparation, and kernel/DTB artifact publication.
- [x] Re-read the current `fs/open.c` after CI: `dfd = AT_FDCWD` is declared unconditionally before `#ifdef CONFIG_KSU_MANUAL_HOOK`, and the adjusted `dfd`, filename, and mode are forwarded to `do_faccessat()`. This preserves the non-BakaSU build path.
- [x] Tightened `scripts/synthink/check_bakasu_faccessat_hooks.py` to enforce that exact declaration placement; checker commit `e02de4244424d0878ca26fec901c080ff3a203b6`.
- [x] Updated `docs/engineering/BAKASU-INTEGRATION.md` so the hook table includes legacy AArch32 `access()` coverage; docs commit `331d2940881314ba90447b128b7478ffc49e22b2`.
- [ ] CI must validate the stricter config-independent `dfd` assertion. The earlier ABI audit statement that neither ABI exposes `access()` is superseded by the AArch32 correction section above; do not use that earlier statement as current truth.
- [ ] Remaining: compare hook semantics against the pinned BakaSU implementation, complete compat stat/exec routing review, Android boot-image/DTBO packaging, and on-device boot/display/touch/BakaSU validation.


- [x] CI #69 exposed an incorrect earlier audit conclusion: `arch/arm64/tools/syscall_32.tbl` contains `33 common access sys_access`. Native AArch64 has no standalone `access` entry, but AArch32 compat does.
- [x] Added `ksu_handle_faccessat(&dfd, &filename, &mode, NULL)` to `SYSCALL_DEFINE2(access)`, initializing `dfd = AT_FDCWD` for all configurations and forwarding the possibly rewritten arguments to `do_faccessat()`.
- [x] Extended the checker to require the access hook and verify that the adjusted dirfd, filename and mode are forwarded. The table assertion now explicitly requires the AArch32 legacy entry.
- [ ] Validate the corrected hook and checker in CI. Runtime AArch32 compat and BakaSU behavior remain untested until device boot.

## BakaSU execveat post-hook control-flow review (2026-12-22)

- [x] Re-read the actual `do_execveat_common()` implementation in the current tree after CI #68. The pre-hook runs after the `IS_ERR(filename)` guard and before argument counting / binary preparation, allowing BakaSU to adjust fd, filename, argv, envp and flags before execution.
- [x] Confirmed the post-hook is reached through the shared `out_ret` path after `bprm_execve()` and after the ordinary pre-execution failure paths that set `retval` (including allocation and argument-copy failures). It receives the final `retval` pointer.
- [x] Confirmed the early `IS_ERR(filename)` return occurs before either Manual Hook; this path has no valid `struct filename *` to pass to the hook and is intentionally not treated as a missing post-hook call.
- [ ] Continue semantic review against the exact pinned BakaSU implementation for hook return-value conventions, pointer lifetime/ownership after filename or argument rewriting, and compat-specific exec/stat routing. Static source placement is not runtime proof.
- [ ] No source change was made in this review; do not claim the remaining semantic/compat review is complete.


## AArch32 legacy access syscall correction (2026-12-22)

- [x] CI #69 (workflow run `51201907414`, commit `4af7516128d8bd1efb84399bc719f3ba99e76397`) exposed a real audit error: `arch/arm64/tools/syscall_32.tbl` contains syscall 33 `access` routed to `sys_access`. The earlier statement that neither target ABI exposes `access` was incorrect for AArch32 compat.
- [x] Confirmed `arch/arm64/kernel/sys32.c` maps common compat entries to shared `__arm64_sys_*` wrappers. Therefore the compat `access` entry reaches the generic `SYSCALL_DEFINE2(access)` body in `fs/open.c`.
- [x] Added the BakaSU Manual Hook to the legacy `access` syscall, initializing `dfd = AT_FDCWD`, passing `filename` and `mode` by reference with NULL flags, and forwarding the possibly adjusted `dfd` to `do_faccessat()`. Source commit `407bb492edd51b61a616dca2f691666599575be5`; argument-forwarding correction `4de3ca218117e7945a5f35693f56bb7a2236bc27`.
- [x] Updated the BakaSU regression checker to require the AArch32 `access -> sys_access` table route and the hook in the access syscall body. Checker commits `9c1809f459fbd105f89934dad00838f58a75db24` and `9aeff0dff0d55bd7c451709a4793ccd18b65461d` (regex matcher correction).
- [ ] Run CI against the corrected access hook and checker; verify static audit and full Image.gz/DTB build.
- [ ] Re-review the pinned BakaSU handler semantics for legacy access, including whether its argument rewriting is correctly honored by the syscall's AT_FDCWD path; no device runtime claim is made.


## CI #75 and BakaSU legacy access() guard follow-up (2026-12-22)

- [x] CI #75 (run `51202179566`, commit `524e287d93bbcbe41a2c6e7e8833d1c1430005b3`) completed successfully; all 10 workflow steps passed, including the BakaSU source audit, LLVM 23.1.8 toolchain, ARM64 config preparation, and kernel/DTB artifact publication.
- [x] Re-read the current `fs/open.c` after CI: `dfd = AT_FDCWD` is declared unconditionally before `#ifdef CONFIG_KSU_MANUAL_HOOK`, and the adjusted `dfd`, filename, and mode are forwarded to `do_faccessat()`. This preserves the non-BakaSU build path.
- [x] Tightened `scripts/synthink/check_bakasu_faccessat_hooks.py` to enforce that exact declaration placement; checker commit `e02de4244424d0878ca26fec901c080ff3a203b6`.
- [x] Updated `docs/engineering/BAKASU-INTEGRATION.md` so the hook table includes legacy AArch32 `access()` coverage; docs commit `331d2940881314ba90447b128b7478ffc49e22b2`.
- [ ] CI must validate the stricter config-independent `dfd` assertion. The earlier ABI audit statement that neither ABI exposes `access()` is superseded by the AArch32 correction section above; do not use that earlier statement as current truth.
- [ ] Remaining: compare hook semantics against the pinned BakaSU implementation, complete compat stat/exec routing review, Android boot-image/DTBO packaging, and on-device boot/display/touch/BakaSU validation.


- [x] Re-read the actual `do_execveat_common()` implementation in the current tree after CI #68. The pre-hook runs after the `IS_ERR(filename)` guard and before argument counting / binary preparation, allowing BakaSU to adjust fd, filename, argv, envp and flags before execution.
- [x] Confirmed the post-hook is reached through the shared `out_ret` path after `bprm_execve()` and after the ordinary pre-execution failure paths that set `retval` (including allocation and argument-copy failures). It receives the final `retval` pointer.
- [x] Confirmed the early `IS_ERR(filename)` return occurs before either Manual Hook; this path has no valid `struct filename *` to pass to the hook and is intentionally not treated as a missing post-hook call.
- [ ] Continue semantic review against the exact pinned BakaSU implementation for hook return-value conventions, pointer lifetime/ownership after filename or argument rewriting, and compat-specific exec/stat routing. Static source placement is not runtime proof.
- [ ] No source change was made in this review; do not claim the remaining semantic/compat review is complete.


## AArch32 legacy access syscall correction (2026-12-22)

- [x] CI #69 (workflow run `51201907414`, commit `4af7516128d8bd1efb84399bc719f3ba99e76397`) exposed a real audit error: `arch/arm64/tools/syscall_32.tbl` contains syscall 33 `access` routed to `sys_access`. The earlier statement that neither target ABI exposes `access` was incorrect for AArch32 compat.
- [x] Confirmed `arch/arm64/kernel/sys32.c` maps common compat entries to shared `__arm64_sys_*` wrappers. Therefore the compat `access` entry reaches the generic `SYSCALL_DEFINE2(access)` body in `fs/open.c`.
- [x] Added the BakaSU Manual Hook to the legacy `access` syscall, initializing `dfd = AT_FDCWD`, passing `filename` and `mode` by reference with NULL flags, and forwarding the possibly adjusted `dfd` to `do_faccessat()`. Source commit `407bb492edd51b61a616dca2f691666599575be5`; argument-forwarding correction `4de3ca218117e7945a5f35693f56bb7a2236bc27`.
- [x] Updated the BakaSU regression checker to require the AArch32 `access -> sys_access` table route and the hook in the access syscall body. Checker commits `9c1809f459fbd105f89934dad00838f58a75db24` and `9aeff0dff0d55bd7c451709a4793ccd18b65461d` (regex matcher correction).
- [ ] Run CI against the corrected access hook and checker; verify static audit and full Image.gz/DTB build.
- [ ] Re-review the pinned BakaSU handler semantics for legacy access, including whether its argument rewriting is correctly honored by the syscall's AT_FDCWD path; no device runtime claim is made.


## CI #75 and BakaSU legacy access() guard follow-up (2026-12-22)

- [x] CI #75 (run `51202179566`, commit `524e287d93bbcbe41a2c6e7e8833d1c1430005b3`) completed successfully; all 10 workflow steps passed, including the BakaSU source audit, LLVM 23.1.8 toolchain, ARM64 config preparation, and kernel/DTB artifact publication.
- [x] Re-read the current `fs/open.c` after CI: `dfd = AT_FDCWD` is declared unconditionally before `#ifdef CONFIG_KSU_MANUAL_HOOK`, and the adjusted `dfd`, filename, and mode are forwarded to `do_faccessat()`. This preserves the non-BakaSU build path.
- [x] Tightened `scripts/synthink/check_bakasu_faccessat_hooks.py` to enforce that exact declaration placement; checker commit `e02de4244424d0878ca26fec901c080ff3a203b6`.
- [x] Updated `docs/engineering/BAKASU-INTEGRATION.md` so the hook table includes legacy AArch32 `access()` coverage; docs commit `331d2940881314ba90447b128b7478ffc49e22b2`.
- [ ] CI must validate the stricter config-independent `dfd` assertion. The earlier ABI audit statement that neither ABI exposes `access()` is superseded by the AArch32 correction section above; do not use that earlier statement as current truth.
- [ ] Remaining: compare hook semantics against the pinned BakaSU implementation, complete compat stat/exec routing review, Android boot-image/DTBO packaging, and on-device boot/display/touch/BakaSU validation.


- [x] CI #69 exposed an incorrect earlier audit conclusion: `arch/arm64/tools/syscall_32.tbl` contains `33 common access sys_access`. Native AArch64 has no standalone `access` entry, but AArch32 compat does.
- [x] Added `ksu_handle_faccessat(&dfd, &filename, &mode, NULL)` to `SYSCALL_DEFINE2(access)`, initializing `dfd = AT_FDCWD` for all configurations and forwarding the possibly rewritten arguments to `do_faccessat()`.
- [x] Extended the checker to require the access hook and verify that the adjusted dirfd, filename and mode are forwarded. The table assertion now explicitly requires the AArch32 legacy entry.
- [ ] Validate the corrected hook and checker in CI. Runtime AArch32 compat and BakaSU behavior remain untested until device boot.

## BakaSU execveat post-hook control-flow review (2026-12-22)

- [x] Re-read the actual `do_execveat_common()` implementation in the current tree after CI #68. The pre-hook runs after the `IS_ERR(filename)` guard and before argument counting / binary preparation, allowing BakaSU to adjust fd, filename, argv, envp and flags before execution.
- [x] Confirmed the post-hook is reached through the shared `out_ret` path after `bprm_execve()` and after the ordinary pre-execution failure paths that set `retval` (including allocation and argument-copy failures). It receives the final `retval` pointer.
- [x] Confirmed the early `IS_ERR(filename)` return occurs before either Manual Hook; this path has no valid `struct filename *` to pass to the hook and is intentionally not treated as a missing post-hook call.
- [ ] Continue semantic review against the exact pinned BakaSU implementation for hook return-value conventions, pointer lifetime/ownership after filename or argument rewriting, and compat-specific exec/stat routing. Static source placement is not runtime proof.
- [ ] No source change was made in this review; do not claim the remaining semantic/compat review is complete.


## AArch32 legacy access syscall correction (2026-12-22)

- [x] CI #69 (workflow run `51201907414`, commit `4af7516128d8bd1efb84399bc719f3ba99e76397`) exposed a real audit error: `arch/arm64/tools/syscall_32.tbl` contains syscall 33 `access` routed to `sys_access`. The earlier statement that neither target ABI exposes `access` was incorrect for AArch32 compat.
- [x] Confirmed `arch/arm64/kernel/sys32.c` maps common compat entries to shared `__arm64_sys_*` wrappers. Therefore the compat `access` entry reaches the generic `SYSCALL_DEFINE2(access)` body in `fs/open.c`.
- [x] Added the BakaSU Manual Hook to the legacy `access` syscall, initializing `dfd = AT_FDCWD`, passing `filename` and `mode` by reference with NULL flags, and forwarding the possibly adjusted `dfd` to `do_faccessat()`. Source commit `407bb492edd51b61a616dca2f691666599575be5`; argument-forwarding correction `4de3ca218117e7945a5f35693f56bb7a2236bc27`.
- [x] Updated the BakaSU regression checker to require the AArch32 `access -> sys_access` table route and the hook in the access syscall body. Checker commits `9c1809f459fbd105f89934dad00838f58a75db24` and `9aeff0dff0d55bd7c451709a4793ccd18b65461d` (regex matcher correction).
- [ ] Run CI against the corrected access hook and checker; verify static audit and full Image.gz/DTB build.
- [ ] Re-review the pinned BakaSU handler semantics for legacy access, including whether its argument rewriting is correctly honored by the syscall's AT_FDCWD path; no device runtime claim is made.


## CI #75 and BakaSU legacy access() guard follow-up (2026-12-22)

- [x] CI #75 (run `51202179566`, commit `524e287d93bbcbe41a2c6e7e8833d1c1430005b3`) completed successfully; all 10 workflow steps passed, including the BakaSU source audit, LLVM 23.1.8 toolchain, ARM64 config preparation, and kernel/DTB artifact publication.
- [x] Re-read the current `fs/open.c` after CI: `dfd = AT_FDCWD` is declared unconditionally before `#ifdef CONFIG_KSU_MANUAL_HOOK`, and the adjusted `dfd`, filename, and mode are forwarded to `do_faccessat()`. This preserves the non-BakaSU build path.
- [x] Tightened `scripts/synthink/check_bakasu_faccessat_hooks.py` to enforce that exact declaration placement; checker commit `e02de4244424d0878ca26fec901c080ff3a203b6`.
- [x] Updated `docs/engineering/BAKASU-INTEGRATION.md` so the hook table includes legacy AArch32 `access()` coverage; docs commit `331d2940881314ba90447b128b7478ffc49e22b2`.
- [ ] CI must validate the stricter config-independent `dfd` assertion. The earlier ABI audit statement that neither ABI exposes `access()` is superseded by the AArch32 correction section above; do not use that earlier statement as current truth.
- [ ] Remaining: compare hook semantics against the pinned BakaSU implementation, complete compat stat/exec routing review, Android boot-image/DTBO packaging, and on-device boot/display/touch/BakaSU validation.


## AArch32 stat/exec compatibility audit (2026-12-22)

- [x] Compared the pinned BakaSU `manual_hook_check.mk` at `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd` and confirmed its required stat hooks: `ksu_handle_stat`, `ksu_handle_newfstat_ret`, and `ksu_handle_fstat64_ret`. The pinned `ksu_handle_stat` user-pointer variant rewrites the su path to sh for eligible UIDs; the fstat return handlers use distinct native and stat64 layouts.
- [x] Confirmed AArch32 `execve` and `execveat` use compat argument wrappers that both reach `do_execveat_common()`, where the existing pre/post BakaSU hooks execute.
- [x] Added `ksu_handle_stat` to the AArch32 compat `newstat`, `newlstat`, and compat `newfstatat` wrappers, and to the AArch32 `stat64`/`lstat64` path syscalls. Existing `fstatat64` and `fstat64` hooks remain in place. Source commit: `a9a4d14fb65c2c9386f65a0ff7d06ab924ee802d`.
- [x] Expanded `scripts/synthink/check_bakasu_faccessat_hooks.py` to verify compat stat hook placement, adjusted-argument forwarding for stat64/lstat64, and compat exec routing. Checker commits: `178341299eaf743120547184e74e4770edac7d48` and `33e5037de59703378786400582062b0177ad5070`.
- [ ] CI validation is pending. The old AArch32 `fstat` entry uses `compat_sys_newfstat` with `struct compat_stat`, which is not the same layout accepted by the pinned BakaSU native/stat64 return handlers; do not cast it to either handler. Review whether a dedicated compat-stat return hook is needed. `statx` path rewriting is also not yet added or proven necessary.
- [ ] No device runtime test has been performed; these are source-level compatibility changes only.


## CI #82 — AArch32 stat/exec hook validation pending (2026-12-22)

- [x] Added compat path-stat hooks to `COMPAT_SYSCALL_DEFINE2(newstat)`, `COMPAT_SYSCALL_DEFINE2(newlstat)`, and the compat `newfstatat` wrapper, using `AT_FDCWD` and the correct follow/no-follow flags where applicable.
- [x] Added `ksu_handle_stat` to AArch32 `stat64` and `lstat64` syscall paths; existing `fstatat64` and `fstat64` hooks remain unchanged.
- [x] Extended the source checker to inspect compat stat wrappers and verify compat `execve`/`execveat` both reach `do_execveat_common()`.
- [ ] CI #82 (run `51203287927`, commit `33e5037de59703378786400582062b0177ad5070`) is running. It must pass the expanded static audit and the LLVM 23.1.8 ARM64 config/build/artifact stages before these changes are treated as build-validated.
- [ ] AArch32 legacy `fstat` syscall 108 uses `compat_sys_newfstat` and `struct compat_stat`, unlike the pinned BakaSU native/stat64 return-handler layouts; no unsafe cast was added. Dedicated compat return-hook coverage and `statx` path behavior remain open review items.
- [ ] Device runtime behavior, boot-image/DTBO packaging, display/touch and BakaSU manager/root validation remain untested.

- [x] CI #82 live progress update: BakaSU Manual Hook/compat audit step passed, complete purge of preinstalled Clang/LLVM passed, and kernel dependency installation passed. Official LLVM 23.1.8 download/install is in progress; config/build/artifact stages have not run yet.


## CI #82 — AArch32 stat/exec audit and clean build (2026-12-23)

- [x] CI #82 (run 51203287927, commit 33e5037de59703378786400582062b0177ad5070) completed successfully; all 10 workflow steps passed, including the expanded BakaSU source audit, purge of preinstalled Clang/LLVM, kernel dependency installation, official LLVM 23.1.8 install/identity checks, ARM64 configuration assertions, full Image.gz dtbs build, and artifact publication.
- [x] The expanded checker now passes its source-level assertions for AArch32 compat stat wrappers, compat execve/execveat convergence into do_execveat_common(), and setresuid16/setresuid32 routing, in addition to legacy access() and the existing Manual Hook families.
- [x] Downloaded artifact 17608663271 (17,442,439 bytes; archive SHA-256 01bdd63fa7238d73fc43e7aa5b02e758bab18738dca2b7c667fc8d20a33d3e4b). Independently recalculated all five payload hashes; all match synthink-manifest/BUILD-MANIFEST.txt:
  - Image.gz: d366f8cae780a47a1e34155224255459c41788e75823bbbef9334ea1c427007a
  - EBBG DTB: 64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488
  - Tianma DTB: 9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3
  - .config: 6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0
  - System.map: 9b85a65d60f454b23b8ece7d02fe477f5e683c76cc9934f64eeba902a2aff730
- [ ] AArch32 legacy fstat syscall 108 still uses compat_sys_newfstat and struct compat_stat; dedicated BakaSU return-hook semantics need review. Do not cast it to native/stat64 handlers without a correct layout-aware implementation.
- [ ] Review statx path rewriting and remaining compat edge cases; current checker passing is source-level validation, not runtime ABI proof.
- [ ] Boot image header/DTB/DTBO placement, AVB/vbmeta and recovery package remain unresolved; artifact is kernel payload + DTBs, not a flashable boot image or recovery ZIP.
- [ ] Physical POCO F1 boot, Tianma/EBBG display, NVT/FTS touch, suspend/resume, and BakaSU manager/root tests remain pending.


## BakaSU statx path-hook follow-up (2026-12-23)

- [x] Identified an uncovered modern path-stat entry: Linux 6.18 SYSCALL_DEFINE5(statx) resolved the supplied pathname without calling ksu_handle_stat().
- [x] Added the BakaSU path hook before getname_maybe_null(), guarded for non-NULL filename, and forwarded adjusted dirfd/path/flags. Source commit 79c06a5f3783fc38199805f92fca4e26e2c2740a.
- [x] Added a regression assertion for the statx hook and adjusted flags. Checker commit 093c62d02cd575690d8187227d9d95710dc5f346.
- [ ] CI is pending for this change; no build validation claimed yet.
- [ ] AArch32 fstat (fd-based compat_stat return layout), statx compat execution, and all on-device BakaSU behavior remain open. Do not pass struct compat_stat to native/stat64 return hooks.


## CI #84 — statx BakaSU hook build validation (2026-12-23)

- [x] CI #84 (run 51204167419, commit 093c62d02cd575690d8187227d9d95710dc5f346) completed successfully; all workflow steps passed, including the BakaSU source checker, LLVM 23.1.8 verification, ARM64 config validation, Image.gz + both DTB build, DTB identity/panel checks, manifest validation, and artifact upload.
- [x] Downloaded artifact 17607878657 (17,443,063 bytes; archive SHA-256 1ee20a681f08102e14d860f048c946f1e954fffbee6a0e74d868c7e2fe10725b). Independently recalculated all five payload hashes; each matches BUILD-MANIFEST.txt:
  - Image.gz: 137137cf47ab4757f74fcd39c7c98b77d07bb60019c8ce7c638759458243fd50
  - EBBG DTB: 64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488
  - Tianma DTB: 9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3
  - .config: 6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0
  - System.map: d98b3acfa14c9a5da10e4710cfb99e29f22748f3ca2d92e8645829ad85eb5496
- [x] Inspected artifact .config: ARM64, CONFIG_COMPAT, SELinux, CONFIG_KSU=y, CONFIG_KSU_MANUAL_HOOK=y, CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y, CONFIG_KALLSYMS_ALL=y are enabled; SUSFS remains disabled.
- [ ] AArch32 legacy fstat returning struct compat_stat is not yet covered by a layout-aware BakaSU return hook. Keep this explicitly open; do not reuse native/stat64 pointer handlers.
- [ ] Boot image header/DTB/DTBO placement, AVB/vbmeta and recovery package remain unresolved. Artifact is Image.gz + DTBs + config/map/manifest, not a flashable boot image or recovery ZIP.
- [ ] Physical POCO F1 boot, panel, touchscreen, suspend/resume and BakaSU manager/root tests remain pending.


## statx regression-check refinement (2026-12-23)

- [x] Strengthened the BakaSU checker to validate statx flags snapshot, hook-before-path-resolution ordering, adjusted dirfd/flags forwarding, and the filename-NULL fd-only branch. Checker commit 799570022fc9fb8628d8a03883ddecc9cab37dad.
- [x] CI #85 run 51205378116 has started; checkout and the BakaSU source-checker step passed.
- [ ] Remaining LLVM purge, toolchain verification, config/build, DTB checks, manifest validation and artifact publication are still running/pending. Do not treat the source-checker pass as a completed kernel build.


## CI #85 — statx regression checks and artifact verification (2026-12-23)

- [x] CI #85 (run `51205378116`, commit `799570022fc9fb8628d8a03883ddecc9cab37dad`) completed successfully; all 10 workflow steps passed, including BakaSU source audit, removal of preinstalled Clang/LLVM, official LLVM 23.1.8 verification, ARM64 configuration preparation, Image.gz + both DTB build, and artifact publication.
- [x] Downloaded artifact `17610321209` (17,439,998 bytes; archive SHA-256 `d10ad5c5780525f80bd6a6843b256745569bcf6e8ae0f918c879c04474155be4`). Independently recalculated all five payload hashes; all match `BUILD-MANIFEST.txt`:
  - Image.gz: `1552775d7db923e18d14a7d1e7e41c231e9f262e91d5b02f144ef7e91c0cf403`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config`: `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`
  - `System.map`: `3c36164e2e4d2f5846f9e58d46ff8ff926e1dbba3c4123d4b45725f200f431d4`
- [x] Artifact configuration confirms ARM64, COMPAT, SELinux, built-in KSU, Manual Hook, automatic input-handler integration, and KALLSYMS_ALL; SUSFS and automatic setuid/initrc hooks are disabled as intended.
- [x] Important evidence boundary: CI #85 tested submodule commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`, not the exact BakaSU v1.0.0 release tag. The source pin has since been corrected to release commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`; the next CI run must revalidate against that exact release.
- [ ] AArch32 legacy `fstat` syscall 108 still needs a layout-aware `struct compat_stat` return-hook solution; do not cast to native/stat64 handlers.
- [ ] Boot-image header/DTB/DTBO placement, AVB/vbmeta and recovery ZIP packaging remain unresolved. Current artifact is Image.gz + DTBs + config/map/manifest, not a flashable image/package.
- [ ] Physical POCO F1 boot, Tianma/EBBG display, NVT/FTS touch, suspend/resume, and BakaSU Manager/root runtime tests remain pending.

## BakaSU v1.0.0 source pin alignment (2026-12-23)

- [x] Verified official release `v1.0.0` resolves to commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`.
- [x] Corrected `KernelSU` submodule gitlink to that exact release commit; project commit `68b622b99127093d32b6feb281295cca03a09b49`.
- [x] Updated `.github/workflows/llvm-toolchain.yml` to assert the exact v1.0.0 submodule SHA; workflow update commit `75a6a8eff22ff60c3d53b30f4ddb9b3d41db7062`.
- [x] CI #86 completed successfully against the corrected exact v1.0.0 release pin; see the detailed artifact/hash record below.


## CI #86 — exact BakaSU v1.0.0 pin validation (2026-12-23, in progress)

- [x] CI #86 run `51207987432` started from commit `75a6a8eff22ff60c3d53b30f4ddb9b3d41db7062`, after the KernelSU gitlink was moved to exact release commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`.
- [x] Checkout and the custom BakaSU faccessat/faccessat2 Manual Hook source audit passed with the exact v1.0.0 submodule checkout.
- [x] LLVM purge, toolchain install/verification, ARM64 configuration, full Image.gz + both DTB build, manifest checks and artifact upload all completed successfully; see the completed CI #86 record below.


## CI #86 — exact BakaSU v1.0.0 build verified (2026-12-23)

- [x] CI #86 run `51207987432` completed successfully for commit `75a6a8eff22ff60c3d53b30f4ddb9b3d41db7062`; exact submodule pin `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac` was checked out and the custom faccessat/faccessat2 Manual Hook audit passed.
- [x] Full clean ARM64 kernel build completed with kernel.org LLVM 23.1.8; Image.gz, EBBG DTB, Tianma DTB, config and System.map were published as artifact `17611490813` (17,440,622 bytes; archive SHA-256 `6affbfe99a5cbcab7f533de3bd4eeb88a7d747b138b05473ffe78286fa7f76fc`).
- [x] Downloaded the artifact and independently checked all five payload hashes against the manifest; all five match. Image.gz SHA-256 `06d52a6805a90403756c6437d3f6656008a9895a99a395e34863ea0f55bd4025`; EBBG DTB `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`; Tianma DTB `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`; config `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`; System.map `1ff562fbb941ce348490e1ac5daa181c2194d1a7ff39e1c34697f8622c46d77d`.
- [x] Independently inspected `.config`: `CONFIG_ARM64=y`, `CONFIG_COMPAT=y`, `CONFIG_SECURITY_SELINUX=y`, `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y`, `CONFIG_KALLSYMS_ALL=y`; SUSFS, automatic setuid and automatic initrc hooks are disabled.
- [x] Build log confirms DTB board IDs and MSM IDs passed, and both panel compatible nodes were found. This validates compiled DTB contents, not actual panel initialization on hardware.
- [ ] AArch32 legacy `newfstat`/`fstat` by-fd return hook remains unresolved: the compat syscall writes `struct compat_stat`, while the existing BakaSU return hook is typed for native `struct stat`; no unsafe pointer cast will be introduced. Need a compat-layout-aware implementation or an explicitly justified upstream API extension.
- [ ] Boot image/DTB/DTBO placement, AVB/vbmeta and recovery ZIP packaging remain open; CI artifact is not flashable as-is.
- [ ] Physical POCO F1 boot, display, touch, suspend/resume and BakaSU Manager/root runtime verification remain pending.


## Compat fstat layout regression guard (2026-12-23)

- [x] Added a static regression check in `scripts/synthink/check_bakasu_faccessat_hooks.py` requiring AArch32 `COMPAT_SYSCALL_DEFINE2(newfstat)` to keep its `vfs_fstat()` + `cp_compat_stat()` conversion and forbidding accidental calls to native/stat64 return hooks with `struct compat_stat`.
- [x] The checker change is committed as `1946fde5f233f86b518da70987615dd4c0b78b61`; a regex-escaping correction is committed as `f27c35345f2d3be1d3f1e4cdb9562a4fbf73fcb2`.
- [ ] CI run #87 was superseded/cancelled by the next push before its checkout; CI #88 for the corrected checker is queued (`51208977901`). Await its hook audit and full build result.
- [ ] This is a safety/regression guard, not an implementation of the missing compat return hook. Compat `fstat` BakaSU path remains pending.


## Post-CI #86 audit follow-up (2026-12-23)

- [x] Downloaded CI #86 artifact `17611490813` into the working runtime and independently recalculated SHA-256 for all five payloads; every payload matches the embedded manifest.
- [x] Confirmed the artifact contains only `Image.gz`, the two standalone DTBs, `.config`, `System.map` and the manifest. No `boot.img` or recovery ZIP is present; this artifact is not directly flashable.
- [x] Re-reviewed `COMPAT_SYSCALL_DEFINE2(newfstat)` in `fs/stat.c`: it obtains native kernel metadata in `struct kstat` but copies to userspace as `struct compat_stat` through `cp_compat_stat()`.
- [ ] Do not pass `struct compat_stat __user *` to `ksu_handle_newfstat_ret()` or `ksu_handle_fstat64_ret()`; those hooks are for different userspace layouts. A proper compat-aware return handler or a verified BakaSU-supported alternative is still required before claiming full legacy AArch32 fstat coverage.
- [ ] Next engineering task: trace the v1.0.0 `sucompat`/stat hiding behavior and design a layout-correct compat return hook with regression checks, then rebuild CI.


## CI #88 and compat-stat semantic follow-up (2026-12-23)

- [x] CI #88 (run `51208977901`, commit `f27c35345f2d3be1d3f1e4cdb9562a4fbf73fcb2`) completed successfully. Every job step passed: corrected AArch32 compat-stat regression checker, removal of preinstalled distro Clang/LLVM, official LLVM 23.1.8 installation and AArch64 compiler verification, final ARM64/Beryllium/BakaSU config assertions, full `Image.gz dtbs` build, DTB identity/panel checks, manifest hash checks and artifact publication.
- [x] CI #88 validates that `COMPAT_SYSCALL_DEFINE2(newfstat)` continues to copy metadata with `cp_compat_stat()` and is not accidentally wired to native `ksu_handle_newfstat_ret()` or stat64 return handlers. This is a regression guard; it intentionally does not add an ABI-incompatible cast or claim compat fstat hiding is implemented.
- [x] Reviewed exact BakaSU v1.0.0 `kernel/feature/sucompat.c`: `ksu_handle_stat()` is pathname-based and rewrites the `/system/bin/su` pathname to the ksud shell path for eligible callers. The reviewed function has no fd-based `compat_stat` return transformation. The upstream `manual_hook_check.mk` checks for native `ksu_handle_newfstat_ret` and `ksu_handle_fstat64_ret` call sites by token presence; it does not specify a compat-layout return hook.
- [ ] Do not infer from the upstream checker alone that legacy AArch32 fd-based `fstat` metadata hiding is required or already covered. Trace the intended v1.0.0 behavior and test compat stat calls before deciding whether a separate compat-layout hook is needed. Keep native ABI unchanged.
- [ ] Boot-image/DTB/DTBO placement, AVB/vbmeta and recovery ZIP packaging remain unresolved. CI artifact is still `Image.gz` + two standalone DTBs + config/map/manifest, not a flashable boot image or ZIP.
- [ ] Physical POCO F1 boot, panel, touchscreen, suspend/resume, BakaSU Manager/root and AArch32 compat runtime tests remain pending.


## CI #88 artifact integrity and configuration verification (2026-12-23)

- [x] Downloaded artifact `17611886000` (17,440,543 bytes); archive SHA-256 `98a39564a852db2a048fb6f3ac3436e6d2ac3da887b47d0053d9e5822947869a`.
- [x] Independently recalculated all five payload SHA-256 values against `synthink-manifest/BUILD-MANIFEST.txt`; all match:
  - Image.gz: `1cafd1c73f5ae4b3277019c873f7180cd91f6a06916fc028fd8b195414773046`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - .config: `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`
  - System.map: `e111bbd48edb465a60f29014d40041acd3d45031f10ca759211d8a1730668847`
- [x] Independently inspected the artifact config: ARM64, COMPAT, SELinux, built-in KSU, Manual Hook, automatic input-handler hook and KALLSYMS_ALL are enabled; SUSFS is disabled.
- [ ] The artifact still contains no boot.img, dtbo image or recovery ZIP. Packaging/boot-chain inspection and physical boot validation are not complete.


## BakaSU v1.0.0 compat-stat helper implementation audit (2026-12-23)

- [x] Inspected the exact pinned release file `kernel/runtime/ksud_integration.c`, not a later branch: it defines `STAT_NATIVE`, `STAT_COMPAT`, and `STAT_STAT64` in `stat_type_t`.
- [x] Confirmed `ksu_handle_newfstat_ret()` calls the common helper with `STAT_NATIVE`, while `ksu_handle_fstat64_ret()` calls it with `STAT_STAT64`.
- [x] Found a critical limitation in `ksu_common_newfstat_ret()`: its layout selection is currently binary (`if (type)` selects `struct stat64`; otherwise `struct stat`). The declared `STAT_COMPAT` enum value has no dedicated `struct compat_stat` offset/width handling in this helper. Passing `STAT_COMPAT` today would therefore incorrectly select the stat64 layout; do not add a compat call using this helper without first correcting the helper's layout dispatch.
- [ ] Decide whether the AArch32 legacy `newfstat` hook is required for the target Android userspace. If required, implement a distinct layout-aware compat path in a maintained BakaSU patch/fork or an upstream-accepted change; preserve the exact v1.0.0 baseline reference and native/stat64 behavior. Do not silently modify the pinned release or claim the enum alone provides compat support.
- [ ] Add compile-time/layout regression checks for the compat `st_size` offset and field width, then run the full clean LLVM build. Runtime validation on 32-bit userspace remains required.

## AArch32 stat ABI route regression checks (2026-12-23)

- [x] Confirmed `arch/arm64/tools/syscall_32.tbl` routes legacy `fstat` to `compat_sys_newfstat`, `fstat64` to shared `sys_fstat64`, and `fstatat64` to `sys_fstatat64`.
- [x] Added explicit table-route assertions to `scripts/synthink/check_bakasu_faccessat_hooks.py` in commit `17f82966de881d4f39ef97cb868a7ef638798c07`; this prevents a future syscall-table change from silently invalidating the compat-stat assumptions.
- [x] The checker still verifies that compat `newfstat` copies through `cp_compat_stat()` and never passes its `struct compat_stat __user *` to native/stat64 return hooks.
- [ ] Run CI for commit `17f82966de881d4f39ef97cb868a7ef638798c07`; until it passes, the new table-route assertions are source-reviewed but not CI-validated.
- [ ] `STAT_COMPAT` in the pinned BakaSU helper remains an enum-only value without a third layout implementation; no compat return hook has been added. Native and stat64 paths remain distinct.
- [ ] Device boot, AArch32 runtime behavior, root/Manager operation, and boot.img/DTBO/recovery packaging remain unverified.


## BakaSU compat-stat guard added (2026-12-23)

- [x] Extended `scripts/synthink/check_bakasu_faccessat_hooks.py` to inspect the pinned submodule's `kernel/runtime/ksud_integration.c`, not just the kernel syscall call sites.
- [x] The checker now requires the upstream `STAT_COMPAT` enum and enforces that any future `STAT_COMPAT` helper call and a matching `struct compat_stat` `st_size` layout branch are introduced together. This prevents a wrapper from silently routing compat data through the current native/stat64-only layout selection.
- [x] Updated the engineering ledger in this directory; README was not modified.
- [ ] CI #89/#90 were cancelled by subsequent pushes before completion. CI #91 (run `51210012176`, commit `6fe60390f36a3d2a5f7d5c2bc8a8c8b8511119a6`) is running; await the source audit and full clean build before marking this checker addition validated.
- [ ] This is a guard only; no compat return hook has been implemented. Boot image packaging, AVB/DTBO integration and physical-device tests remain open.

## AArch32 legacy fstat syscall-table correction (2026-12-23)

- [x] Reviewed the actual Linux 6.18 `arch/arm64/tools/syscall_32.tbl` columns: syscall number, ABI, syscall name, native entry, then optional compat entry.
- [x] Found and corrected a false-positive risk in the checker: AArch32 `fstat` (108) has `sys_newfstat` in the native-entry column and `compat_sys_newfstat` in the compat-entry column. The prior assertion incorrectly compared the compat handler against the native-entry column.
- [x] Checker now asserts exact AArch32 syscall numbers and the correct column/handler for `fstat` (108), `fstat64` (197), and `fstatat64` (327).
- [x] Checker change committed as `b544954b639c35952bd838d544f59f9ae6ecfd3a`; CI validation is pending.
- [ ] Confirm the workflow run after this correction completes successfully. Earlier rapid-push runs #89 and #90 were cancelled by the workflow concurrency policy and are not validation evidence.
- [ ] Keep legacy compat `fstat` return-value hiding unimplemented until a layout-correct BakaSU compat API exists; do not cast `struct compat_stat` to native/stat64.
- [ ] Boot image/DTBO packaging, device boot/display/touch, and on-device BakaSU Manager/root tests remain pending.

## BakaSU AArch32 fstat decision — source audit (2026-12-23)

- [x] Re-read the exact pinned v1.0.0 `kernel/runtime/ksud_integration.c` stat-return implementation. `ksu_handle_newfstat_ret()` is the native `struct stat` path; `ksu_handle_fstat64_ret()` is explicitly documented in the release source as the 32-bit call path and uses `struct stat64`.
- [x] Confirmed the v1.0.0 Tracepoint Hook implementation (disabled in this project config) separately routes AArch32 compat `fstat` to the `fstat64` syscall and documents: “Android system use fstat64 for this usecase”. This corroborates the intended Android userspace path; it is not proof for every third-party 32-bit binary.
- [x] Existing kernel integration routes AArch32 `fstat64` to `sys_fstat64`, and that syscall calls `ksu_handle_fstat64_ret()` with the matching `struct stat64` layout. The regression checker verifies this mapping and hook call.
- [x] Engineering decision: do not add a `struct compat_stat` return hook solely for legacy AArch32 `fstat`. The supported Android use-case is the `fstat64` path; adding a compat hook would require modifying the pinned BakaSU helper, whose `STAT_COMPAT` enum currently has no distinct layout handling.
- [ ] Validate on the target Android 13 userspace (and, if available, a 32-bit process) that the relevant metadata query uses `fstat64`. Reopen this decision only if runtime tracing demonstrates a required legacy `fstat` path.
- [ ] Physical boot, display/touch, BakaSU Manager/root, suspend/resume and boot-image/DTBO/AVB packaging remain pending. CI #88 is compile/static-check evidence only.

## AArch32 syscall-table audit correction (2026-12-23)

- [x] Corrected the checker to interpret `arch/arm64/tools/syscall_32.tbl` columns by ABI: AArch32 `fstat` is syscall 108 and must use column 5 (`compat_sys_newfstat`); `fstat64` is 197 using column 4 (`sys_fstat64`); `fstatat64` is 327 using column 4 (`sys_fstatat64`).
- [x] The earlier generic table check could inspect the native-entry column for `fstat`; the corrected checker now validates syscall number and the actual AArch32 handler column. Change: `b544954b639c35952bd838d544f59f9ae6ecfd3a`.
- [x] CI #92 (`51210081297`) has passed checkout and the BakaSU hook checker with the corrected column assertions; full LLVM build and artifact publication are still running.
- [ ] Legacy AArch32 `fstat` still has no BakaSU fd-return metadata rewrite: it copies to `struct compat_stat`. The decision not to add this hook applies to the expected Android `fstat64` use-case only; runtime tracing on Android 13 is still required before claiming all 32-bit callers are covered.
- [ ] Do not confuse the passing `fstat64` route with implementation of the legacy `fstat` return hook. No pointer cast or speculative API patch is permitted.

## CI #92 verification and touchscreen DTB checks (2026-12-23)

- [x] CI #92 run `51210081297` completed successfully for commit `b544954b639c35952bd838d544f59f9ae6ecfd3a`; all workflow steps passed, including corrected AArch32 syscall-table assertions, purge of old Clang/LLVM, official LLVM 23.1.8 verification, final config checks, complete Image.gz + both DTB build, DTB identity/panel checks, manifest validation and artifact publication.
- [x] Downloaded CI #92 artifact `17611062909`; archive SHA-256 `773dd19f4862bfce0dd5daf87a34cf38f988ec40dcc8ae94ca0db437a735e80c`. Independently recomputed all payload hashes and matched the embedded manifest: Image.gz `3d59f92a5c53e5d02a661fac61ad06ac14c88e162eee95581d63a3a3c17de2a7`; EBBG DTB `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`; Tianma DTB `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`; config `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`; System.map `3c36164e2e4d2f5846f9e58d46ff8ff926e1dbba3c4123d4b45725f200f431d4`.
- [x] Independently inspected CI #92 config: ARM64, COMPAT, built-in BakaSU Manual Hook, DRM MSM, both panel drivers and both touchscreen drivers are enabled.
- [x] Source DTS and driver tables match EBBG FocalTech FT8719 (`focaltech,ft8719`, I2C 0x38) and Tianma Novatek NT36672A (`novatek,nt36672a-ts`, I2C 0x01). Both specify 1080x2246, GPIO31 interrupt, GPIO32 reset, and default/sleep pinctrl.
- [x] Extended `.github/workflows/llvm-toolchain.yml` in commit `ee2c72f63988eba5ce4f3a5f8d623e987d3acf1e` to inspect compiled DTB touchscreen nodes, status, I2C addresses, dimensions and pinctrl names; documented the checks in `docs/engineering/DEVICE-DRIVER-AUDIT.md` (commit `349aa7a81a26b17a6502d21adeff2c1dca1b3e9a`).
- [ ] CI for the new touchscreen DTB assertions is pending. It must pass before these added checks are considered validated against compiled DTBs.
- [ ] Boot image header/DTB/DTBO placement, AVB/vbmeta integration and recovery ZIP packaging remain incomplete. CI artifact is still Image.gz + two DTBs + config/map/manifest, not directly flashable.
- [ ] Physical boot, panel initialization, touch input, DT2W/gesture suspend-resume, BakaSU Manager/root and runtime AArch32 checks remain pending.



## Device-tree wiring validator added (2026-12-23)

- [x] Added `scripts/synthink/check_beryllium_dtb.py` to validate the actual compiled EBBG/Tianma DTBs, including exact panel-to-touchscreen phandle association and I2C bus enablement.
- [x] Added the validator to `.github/workflows/llvm-toolchain.yml` after DTB compilation and existing panel/root identity checks.
- [ ] CI #96 (run `51210923188`, commit `3806ce0bfa8453622e7ae0a20c80a0efa1517f5f`) is pending; validator execution and complete kernel artifact publication are not yet confirmed. Runs #93-#95 were cancelled during rapid corrections.
- [ ] Device runtime panel mode, display initialization, touch/IRQ, suspend/gesture, bootloader DTB/DTBO selection, and physical boot remain unverified.

## Novatek touchscreen sequence fix (2026-12-23)

- [x] Corrected `nvt_ts_start()` ordering: regulator enable -> reset deassert -> 100 ms controller startup wait -> IRQ enable. Previously IRQ was enabled while the controller was still held in reset.
- [x] Added `scripts/synthink/check_novatek_touch_sequence.py` and invoked it in `.github/workflows/llvm-toolchain.yml`; shutdown order and IRQF_NO_AUTOEN/open-close wiring are guarded.
- [ ] New source checker and full clean kernel/DTB build require CI success.
- [ ] Touch input and suspend/resume require on-device testing. DT2W remains unsupported/unverified; no gesture implementation has been claimed.

- [ ] CI #98 (run `51211072625`, source commit `f43064ff8ca1e8133f3fe49ecc5a1015484abd5f`) is the active validation run for the compiled-DTB wiring validator and Novatek reset/IRQ ordering regression checker. At the latest poll it had started but was still in checkout; no checker/build result is claimed yet.
- [x] CI #96 and #97 were cancelled by subsequent source pushes before completion; they are not validation evidence.

- [x] CI #98 source-check step completed successfully: BakaSU faccessat/faccessat2 checker and Novatek touchscreen reset/IRQ sequencing checker both passed. Toolchain install, full Image.gz/DTB build, compiled-DTB wiring validation and artifact upload remain in progress.


## CI #98 DTB validator correction (2026-12-23)

- [x] CI #98 (run `51211072625`, source commit `f43064ff8ca1e8133f3fe49ecc5a1015484abd5f`) passed both source checkers and completed the full LLVM 23.1.8 ARM64 kernel link, `Image.gz` generation, and both compiled DTBs.
- [x] The expanded `check_beryllium_dtb.py` passed for EBBG and Tianma, including board identity, panel/touch compatible pairing, I2C addresses, GPIO, supplies, pinctrl and 1080x2246 geometry.
- [x] CI #98 then failed in a redundant shell assertion that required an explicit `status = "okay"` property on both touchscreen nodes. Device Tree permits an omitted `status` property; omission means the node is enabled. The structural validator had already passed.
- [x] Corrected `.github/workflows/llvm-toolchain.yml` in commit `0eaea087631d460163dc0dd4bd6b28944645ddbb`: the final check now accepts either explicit `status = "okay"` or an omitted status property, and rejects explicit disabled/invalid values.
- [ ] CI rerun for the corrected workflow must pass the remaining address/geometry/pinctrl assertions, manifest hash checks and artifact upload. Do not mark this correction CI-validated until that run completes.
- [ ] The CI artifact is still not a boot.img or recovery ZIP. Boot header/DTB placement, DTBO/AVB handling, packaging, physical boot/display/touch and BakaSU runtime validation remain pending.

- [x] CI #99 was automatically triggered by the workflow correction: run `51211830423`, source commit `0eaea087631d460163dc0dd4bd6b28944645ddbb`. The run has started; no final build or artifact result is claimed yet.


## CI #99 successful build and artifact verification (2026-12-23)

- [x] CI #99 run `51211830423`, source commit `0eaea087631d460163dc0dd4bd6b28944645ddbb`, completed successfully: all 10 workflow steps passed, including BakaSU and Novatek source checks, clean LLVM 23.1.8 installation, ARM64 config validation, kernel link, both DTBs, compiled-DTB assertions, manifest checks and artifact publication.
- [x] Downloaded artifact `17611974272` (`SynThink-6.18-beryllium-0eaea087631d460163dc0dd4bd6b28944645ddbb`). Archive SHA-256: `dc0fff2787a161dc20c2362216874b2baaa9aa38bad98cd162904f8a4a4235ce`; GitHub artifact digest agrees.
- [x] Independently extracted the artifact and recomputed all five manifest payload hashes. Image.gz `66a77a34449cb6900641cd6738465b8e2d3035810f2233333f255412f03f2a23`; EBBG DTB `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`; Tianma DTB `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`; .config `6d941a7038c56f7cf05bc637ccc4b69b6af4aeaa4a540b3a96356dd546f0f9a0`; System.map `bef38303f96779b394645eb137c0d072e7674614aa34f9e56905176059e8aee4`. All match the embedded manifest exactly.
- [x] Inspected final config: ARM64, COMPAT, initramfs support and flattened Device Tree are enabled; kernel command line is empty, and appended-DTB mode is not enabled. This is a kernel build artifact, not a complete Android boot image.
- [ ] Determine the exact POCO F1 boot image header version, page size, kernel/ramdisk/DTB layout, cmdline and boot signature/AVB expectations from the known-good boot image and matching DTBO before packaging.
- [ ] Produce a correctly assembled boot image and recovery ZIP only after the boot-chain facts above are confirmed. Do not flash the current standalone Image.gz/DTBs.
- [ ] Physical boot, display, touchscreen, suspend/resume, BakaSU Manager/root and runtime AArch32 checks remain outstanding.


## Current handoff summary (2026-12-23)

- Latest verified source build: CI #99, run `51211830423`, commit `0eaea087631d460163dc0dd4bd6b28944645ddbb` — success.
- Latest artifact: `17611974272`; archive and five payload hashes independently verified against its manifest.
- Latest main documentation commit: `584382630e3a35218f6bc343a5576c8c24f8ef4b`. Engineering notes remain under `docs/engineering/`; README was not changed.
- Boot packaging work is now tracked in [BOOT-CHAIN-AUDIT.md](BOOT-CHAIN-AUDIT.md). Do not assemble a boot image or recovery ZIP until the original boot header, ramdisk, DTBO selection and AVB constraints are confirmed.
- Immediate engineering gates: (1) boot-chain extraction/reconstruction, (2) package structural verification, (3) on-device boot/display/touch, (4) BakaSU runtime and suspend/wake tests. CI success is not a substitute for these gates.


## CI #99 passed; SDM845 address-space configuration tightened (2026-12-23)

- [x] CI #99 (run `51211830423`, source commit `0eaea087631d460163dc0dd4bd6b28944645ddbb`) completed successfully: all ten workflow steps passed, including source checkers, LLVM 23.1.8 install, final config, Image.gz + both DTBs, compiled-DTB wiring checks, manifest validation and artifact publication.
- [x] Downloaded artifact `17611974272`; archive SHA-256 `dc0fff2787a161dc20c2362216874b2baaa9aa38bad98cd162904f8a4a4235ce`. Independently verified all five payload hashes against the embedded manifest.
- [x] Artifact audit found the generic upstream ARM64 defconfig had selected 52-bit VA/PA and LPA2 with 4K pages. Added explicit 48-bit VA/PA selection and disabled 52-bit/LPA2 in `arch/arm64/configs/synthink_beryllium.config` (commit `02dc0332a83ccca35f905fe66d84d5564951145a`).
- [x] Added post-`olddefconfig` CI assertions for 48-bit VA/PA and LPA2 disabled (workflow commit `4ebe67bfdeeca42851c8f59327cfd4bf7ffe71a0`).
- [ ] The 48-bit address-space change requires a fresh complete CI build. The successful CI #99 artifact predates this change and must not be presented as validating it.
- [ ] Boot image reconstruction, DTBO/AVB audit, recovery ZIP and physical boot/display/touch validation remain pending. DT2W is not implemented/verified.
- [x] CI #100 (run `51213764103`, config commit `02dc0332a83ccca35f905fe66d84d5564951145a`) was cancelled during checkout when the subsequent workflow change triggered CI #101; it did not reach any source/config/build checks and is not validation evidence.
- [ ] CI #101 (run `51213776414`, workflow commit `4ebe67bfdeeca42851c8f59327cfd4bf7ffe71a0`) is pending runner execution at the latest poll; await its final config assertions and full build.


## CI #101 address-width assertion failure and correction (2026-12-23)

- [x] CI #101 (run `51213776414`, workflow commit `4ebe67bfdeeca42851c8f59327cfd4bf7ffe71a0`) reached LLVM installation and `olddefconfig`; the resolved BakaSU v1.0.0 Manual Hook and display/touch options were present.
- [x] The job exited immediately after printing the final configuration, before kernel compilation. This is a configuration-assertion failure, not a compiler, BakaSU source-check, DTB, or boot failure.
- [x] Replaced fragile checks for individual choice-symbol text with semantic checks of the resolved numeric `CONFIG_ARM64_VA_BITS=48` and `CONFIG_ARM64_PA_BITS=48`, while explicitly rejecting enabled 52-bit VA/PA and LPA2. Workflow correction commit: `bee7144ae281ba2f458b63c74429ddc64c82e29b`.
- [x] The automatically triggered CI #102 rerun passed the full build, DTB validation, manifest checks and artifact publication; see the CI #102 handoff appended below.
- [ ] Boot image reconstruction, DTBO/AVB audit, recovery ZIP, device boot/display/touch and BakaSU runtime tests remain pending.

## Latest handoff — CI #102 successful (2026-12-23)

- [x] CI #102 / run `51214309355` passed on source `bee7144ae281ba2f458b63c74429ddc64c82e29b`; all 13 job steps succeeded.
- [x] Final ARM64 address-space config is 48-bit VA + 48-bit PA; 52-bit modes and LPA2 disabled. BakaSU v1.0.0 built-in Manual Hook remains enabled.
- [x] LLVM 23.1.8 build produced Image.gz and both panel DTBs; compiled DTB wiring and manifest/hash validators passed.
- [x] Artifact `17614043704` verified locally; archive SHA-256 `7349dbebdc22106a4d7f47469b4ceeabc22e20980cd26f48e1fbef75f278ca93`. Full payload hashes and boot-chain limitations are recorded in `BOOT-CHAIN-AUDIT.md`.
- [ ] Still pending: parse actual known-good boot image header and ramdisk, inspect fstab/cmdline/bootconfig, inspect matching DTBO and AVB/vbmeta, then build and structurally validate boot.img/recovery ZIP.
- [ ] Still pending: physical POCO F1 boot/display/touch/suspend and BakaSU runtime testing. DT2W remains unimplemented/unverified.
- [ ] Do not flash Image.gz or standalone DTBs; CI #102 artifact is not a flashable package.

## CI #102 handoff — 2026-12-23

- [x] CI #102 / run `51214309355` succeeded on commit `bee7144ae281ba2f458b63c74429ddc64c82e29b`. The resolved ARM64 configuration is 48-bit VA + 48-bit PA with 52-bit VA/PA and LPA2 disabled.
- [x] Full LLVM 23.1.8 build produced Image.gz and both Beryllium panel DTBs; BakaSU v1.0.0 Manual Hook source checks and compiled-DTB validator passed; artifact manifest checks passed.
- [x] Artifact `17614043704` verified locally; archive SHA-256 `7349dbebdc22106a4d7f47469b4ceeabc22e20980cd26f48e1fbef75f278ca93`. See [BOOT-CHAIN-AUDIT.md](BOOT-CHAIN-AUDIT.md) for all payload hashes and boot-chain gates.
- [ ] Build output is still not a flashable boot image. Original boot header/ramdisk/bootconfig, DTBO selection and AVB constraints must be inspected before packaging.
- [ ] Recovery ZIP and on-device boot/display/touch, suspend/wake, BakaSU runtime and AArch32 checks remain outstanding. DT2W is not verified.
- [ ] Continue source-level compatibility and boot-chain work; keep all status records in `docs/engineering/`, not README.

## Boot image inspection tooling handoff (2026-12-23)

- [x] Added a read-only Android boot image header inspector for formats v0–v4 and synthetic unit tests under \`scripts/synthink/\`.
- [x] Wired its unit tests into the main LLVM CI validation stage; CI #105 run `51219361570` passed the inspector tests and existing BakaSU/Novatek source checks. Full kernel build is still running.
- [ ] Actual POCO F1 known-good boot image parsing, ramdisk/DTBO/AVB audit, boot repack and recovery ZIP remain pending. The inspector has not been run against the real device image.
- [ ] Do not flash the build artifact or any standalone kernel/DTB payload.


## Latest handoff — CI #105 successful (2026-12-23)

- [x] CI #105 / run `51219361570` passed on commit `bdf26e309d3e81ff8819c041f5162d8024585bf7`; all workflow steps completed successfully.
- [x] Synthetic boot-image parser tests, BakaSU v1.0.0 Manual Hook source checks, Novatek source checks, clean LLVM 23.1.8 toolchain setup, ARM64 config preparation, kernel link and Image.gz build passed.
- [x] Both compiled Beryllium panel DTBs passed board identity and display/touch wiring validation: EBBG FT8719 and Tianma NT36672A. This does not establish hardware operation or display correctness at runtime.
- [x] Artifact `17614463175` published (17,422,864 bytes; SHA-256 `7d9aa20118380eaa8adc9c4a13bc6b22ea0fd1cee3173b0102522adae54eb8cc`). It contains Image.gz, two DTBs, .config, System.map and build manifest only.
- [ ] Android boot image/ramdisk/bootconfig and DTBO/AVB inspection still pending; synthetic parser tests do not substitute for parsing the real known-good image.
- [ ] No boot.img or recovery ZIP exists yet. Do not flash the CI artifact or standalone kernel/DTB files.
- [ ] Physical boot, display, touch, suspend/wake and BakaSU runtime testing remain pending; DT2W is not verified.
- [ ] Keep all future completion/pending notes in `docs/engineering/`, never README.


## CI #105 completed — full build and DTB validation passed (2026-12-23)

- [x] CI #105 run `51219361570`, commit `bdf26e309d3e81ff8819c041f5162d8024585bf7`, succeeded through all workflow steps.
- [x] Official LLVM 23.1.8 PGO toolchain was installed after purging preinstalled Clang/LLVM; compiler AArch64 support and final ARM64 configuration checks passed.
- [x] Full kernel link and `Image.gz` build passed. Both compiled EBBG/Tianma DTBs passed panel/touchscreen wiring checks; manifest path/hash checks passed.
- [x] Artifact `17614463175` published (17,422,864 bytes; SHA-256 `7d9aa20118380eaa8adc9c4a13bc6b22ea0fd1cee3173b0102522adae54eb8cc`). It contains six build outputs and is not a boot.img/recovery ZIP.
- [ ] Download and independently verify the artifact payload hashes against `BUILD-MANIFEST.txt`.
- [ ] Parse the real known-good boot image and matching DTBO; inspect ramdisk/fstab/init, cmdline/bootconfig, AVB/vbmeta and partition constraints before reconstructing boot.img or recovery ZIP.
- [ ] Device boot, display, touch, suspend/wake and BakaSU runtime remain untested. DT2W is not verified.
- [ ] Continue recording work in `docs/engineering/`; README remains untouched.

 
## Boot inspector hardening handoff (2026-12-23)

- [x] Added a bounds/order guard preventing legacy recovery-DTBO metadata from overlapping preceding boot image components.
- [x] Added regression tests for overlapping recovery-DTBO, unaligned recovery-DTBO and v2 DTB overrun.
- [ ] CI #106/#107 are running or queued; await the final successful test/build result before marking this hardening verified.
- [ ] Actual known-good POCO F1 boot image inspection and all boot-chain/runtime gates remain open.

- [x] CI #106 (run `51221113180`) was cancelled by the subsequent push and is not counted as a pass.
- [ ] CI #107 (run `51221121166`) is currently in progress; checkout started, and the new regression tests have not yet reported a result.


## CI #105 artifact integrity independently verified (2026-12-23)

- [x] Downloaded CI #105 artifact `17614463175`; local archive SHA-256 matches GitHub digest.
- [x] Extracted six files and recomputed the five payload SHA-256 hashes; all match `BUILD-MANIFEST.txt` (Image.gz, EBBG/Tianma DTBs, .config and System.map).
- [x] Artifact integrity is confirmed; packaging and physical device validation remain separate pending gates.


## CI #107 parser-hardening validation (2026-12-23)

- [x] CI #106 was cancelled by a newer push; do not count it as a pass.
- [x] CI #107 passed source validation (boot-image inspector tests plus BakaSU and Novatek checks) and completed compiler purge.
- [ ] CI #107 full LLVM 23.1.8 kernel/DTB build and artifact publication are still running.
- [ ] Real boot image, DTBO/AVB, recovery package and device runtime tests remain pending.


## Status correction — CI #107 successful (2026-12-23)

This section supersedes earlier entries in this file that describe CI #107 as running or pending.

- [x] CI #107 / run `51221121166` passed all workflow steps on `d1213c987b71d865a37e17aeae5138cf86724411`.
- [x] Parser regression tests passed, including the newly added malformed recovery-DTBO and v2-DTB cases.
- [x] BakaSU v1.0.0 and Novatek source checks, LLVM 23.1.8/AArch64 toolchain checks, ARM64 config, full kernel link, Image.gz, EBBG/Tianma DTB validation and artifact publication passed.
- [x] Artifact `17614094983` published; archive SHA-256 `1f876eea1088bea74afe9f785d56b5c223d2e8fbd109005c43cdb53cddcf15f6`. It is build output only, not a flashable image.
- [ ] Independently recompute payload hashes for #107 artifact; actual boot image parsing, boot packaging, and all physical-device tests remain open.


## Vendor boot inspector work (2026-12-23)

- [x] Added read-only vendor_boot v3/v4 inspector with v4 ramdisk table metadata and board-ID parsing.
- [x] Added synthetic regression tests for valid v3/v4 layouts and malformed header/table/DTB ranges. The existing generic unittest discovery includes this test file.
- [ ] CI #108/#109 are triggered by the inspector and test commits; wait for a successful complete run before marking them passed.
- [ ] No evidence yet that POCO F1 uses a separate modern vendor_boot partition. Existing device layout evidence indicates static legacy partitions; verify actual partition map before any packaging decision.
- [ ] Real image inspection, DTBO/AVB, ramdisk and physical boot/runtime remain pending.

- [x] CI #108 (run `51221766748`) was cancelled by the subsequent test commit and is not counted as a pass.
- [ ] CI #109 (run `51221772628`) is in progress; checkout started and vendor_boot inspector tests have not yet reported a result.


## Latest verified build and boot-chain tooling status (2026-12-23)

- [x] CI #107 passed end-to-end, including boot-image parser regression tests, BakaSU/Novatek source checks, LLVM 23.1.8, ARM64 configuration, kernel link/Image.gz, both panel DTBs and artifact publication.
- [x] Downloaded CI #107 artifact `17614094983`; archive digest and all five manifest payload hashes were independently verified.
- [x] Added a read-only DTBO table inspector for versions 0–2 with synthetic tests. CI #112 is pending final confirmation.
- [x] Fixed vendor_boot inspector NUL-string handling after CI #109 revealed padded names were not decoded cleanly.
- [ ] CI #113 must pass before marking the vendor_boot correction verified.
- [ ] No boot.img or flashable recovery ZIP has been produced. Do not flash standalone `Image.gz` or DTBs.
- [ ] Real-device boot image, vendor_boot (if applicable), DTBO, ramdisk/fstab/init, cmdline/bootconfig, AVB/vbmeta and partition layout still need direct inspection before packaging.
- [ ] Physical POCO F1 boot/display/touch/suspend-wake and BakaSU runtime testing remain pending. DT2W is not verified.
- [ ] Continue recording completion and pending items in `docs/engineering/`; README remains untouched.

- [x] CI #112 was cancelled by the next push before checkout and is not counted as a pass.
- [ ] CI #113 is running the vendor_boot NUL-string correction; await source test results and full build before closing this item.

- [x] CI #113 source-validation passed after the vendor_boot NUL-termination fix; the complete synthetic parser suite and BakaSU/Novatek checks passed.
- [ ] LLVM setup, full kernel/DTB build and artifact publication in CI #113 are still running/pending.


## CI #113 — vendor_boot inspector correction and clean build verified (2026-12-23)

- [x] CI #113 / run `51221947039` completed successfully on source commit `433dd1619cc9851c0fb43bbbc22e1e7a61368603`; all ten workflow steps passed.
- [x] Vendor_boot v3/v4 inspector regression tests passed after trimming NUL padding from fixed-width vendor boot strings. Boot-image, DTBO, BakaSU v1.0.0 and Novatek source checks also passed.
- [x] LLVM 23.1.8 toolchain setup, AArch64 compiler verification, final ARM64 config preparation, kernel link and Image.gz + both Beryllium DTBs build passed.
- [x] Downloaded artifact `17615677838` (17,423,139 bytes); archive SHA-256 `5d99768191436fb3de1de4f6569d500e5c634f169a2c6dadec38b64aaed53c3b`. Independently recalculated all five payload hashes; every entry matches `BUILD-MANIFEST.txt`.
- [x] Artifact config confirms `CONFIG_ARM64_VA_BITS=48`, `CONFIG_ARM64_PA_BITS=48`, `CONFIG_COMPAT=y`, `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y`, `CONFIG_KALLSYMS_ALL=y` and SELinux enabled.
- [ ] CI artifact remains kernel build output only: no boot.img or recovery ZIP. Real known-good boot image, DTBO, ramdisk/fstab/init, cmdline/bootconfig, AVB/vbmeta and partition matching still need direct inspection.
- [ ] POCO F1 boot/display/touch/suspend-wake and BakaSU Manager/root runtime remain untested. DT2W remains unverified.
- [ ] Continue tracking work in `docs/engineering/`; README remains untouched.


## Next boot-chain parser hardening — vendor_boot ramdisk overlap guard (2026-12-23)

- [x] Added an overlap guard to the v4 vendor ramdisk table inspector: two table entries may not claim intersecting byte ranges inside the vendor ramdisk section (commit `75612caf475701520fdec3cb42a3132822f5744e`).
- [x] Added a synthetic overlapping-entry regression test (commit `c4b62728a4b3cb5543cfc0a183fe2da0e22400e3`).
- [x] Updated the boot-chain audit ledger in `docs/engineering/BOOT-CHAIN-AUDIT.md`; README was not changed.
- [ ] Await CI for the new overlap regression and full LLVM/kernel/DTB build.
- [ ] Actual POCO F1 boot image/ramdisk/DTBO/AVB inspection, boot.img reconstruction, recovery ZIP, physical boot/display/touch and BakaSU runtime remain pending.


## Ramdisk inspection tooling added — CI #120 pending (2026-12-23)

- [x] Added a read-only Android ramdisk CPIO inspector at `scripts/synthink/inspect_ramdisk.py`; supported input formats are uncompressed newc/crc, gzip, xz and LZMA-alone.
- [x] Added CPIO region/path bounds checks, NUL-terminated pathname validation, per-file SHA-256 reporting and checksum validation for CRC CPIO records (`070702`).
- [x] Added synthetic tests for raw/gzip/xz archives, init/fstab discovery, truncated header, malformed path, payload overrun, CRC mismatch and LZ4 detection without attempting an unsafe decode.
- [x] CI workflow's existing generic unittest discovery includes the new `test_inspect_ramdisk.py` file automatically; no README or workflow bypass was added.
- [ ] CI #120 / run `51223889348` is in progress on commit `7b0e96b82ecaf86cbacb8808d4c23d21e7fbe196`; wait for source tests and the full kernel build before marking the new inspector validated. CI #119 was triggered by an earlier test commit and may be cancelled/superseded.
- [ ] LZ4/Zstandard/vendor wrappers are explicitly unsupported by this first version; add a decoder only after confirming the actual ramdisk format and a safe maintained implementation.
- [ ] No real POCO F1 boot image/ramdisk has been parsed in this turn. Header, ramdisk format/content, fstab/init, DTBO selection, AVB/vbmeta and boot partition constraints remain open.
- [ ] No boot.img or recovery ZIP has been produced. Physical boot/display/touch/suspend-wake and BakaSU Manager/root runtime remain untested. DT2W remains unverified.
- [ ] Continue recording completed and pending work under `docs/engineering/`; README remains untouched.


## Parser CI handoff correction — current candidate #123 (2026-12-23)

- [x] The vendor_boot v4 ramdisk-entry overlap guard and synthetic regression are committed and present on main.
- [x] Ramdisk CPIO CRC validation/trailer checks and boot payload format/OS-version identification were added by subsequent source commits; these are now part of the current source tree.
- [x] CI #119–#122 were cancelled/superseded by later pushes before complete validation; do not count them as passes.
- [ ] CI #123 / run `51223950604` is the current candidate for the full synthetic parser suite, BakaSU/Novatek source checks, LLVM 23.1.8 build, compiled DTB validation and artifact publication.
- [ ] No physical boot image has been parsed and no flashable boot.img/recovery ZIP exists. Device boot/display/touch/suspend-wake and BakaSU runtime remain pending.
- [ ] README remains untouched; status tracking continues in `docs/engineering/`.


## Current parser work handoff — CI #126 queued (2026-12-23)

- [x] Added read-only Android boot payload signature identification and packed OS-version decoding with synthetic tests.
- [x] Added read-only ramdisk CPIO inspection for newc/crc, gzip, XZ and LZMA-alone; validates CPIO header/path/payload bounds, CRC records and trailer semantics, and reports init/fstab candidates without extracting or executing files.
- [x] Added LZMA-alone and malformed compressed-archive regression coverage; corrected malformed trailer/decompression handling and the boot payload fixture bytes in subsequent commits.
- [x] Added a v4 vendor_boot ramdisk-table overlap guard and a regression fixture.
- [ ] CI #126 / run `51224011130` is queued on current main commit `37444533b726ca032fda95a4c76425e60232714e`; wait for generic source tests, LLVM setup, full kernel/DTB build and artifact publication. Earlier rapid-push runs were superseded/cancelled and are not passes.
- [ ] Real POCO F1 boot.img, ramdisk, DTBO and AVB/vbmeta still have not been parsed in this execution workspace. The user's known-good image remains the required reference; do not substitute another image or infer its layout.
- [ ] Boot.img reconstruction, recovery ZIP, physical boot/display/touch/suspend-wake, DT2W and BakaSU Manager/root runtime remain pending. No CI artifact is flashable. README remains untouched.


## Boot payload and ramdisk parser handoff — 2026-12-23

- [x] Added signature-only kernel/ramdisk payload identification to the Android boot-image inspector and packed Android OS-version decoding, with synthetic tests.
- [x] Added read-only ramdisk CPIO inspection with gzip/XZ/LZMA-alone support, file metadata and hashes, init/fstab discovery, CPIO bounds checks, CRC validation and malformed archive handling.
- [x] Fixed the boot payload test's escaped signature bytes; current validation target is source commit `37444533b726ca032fda95a4c76425e60232714e`.
- [x] CI #119–#123 and #125 were superseded/cancelled; none is treated as a successful test. CI #124 is still in progress and CI #126 is pending.
- [ ] Wait for CI #126 to complete all source tests and full kernel/DTB build before closing parser validation.
- [ ] No actual POCO F1 boot image or ramdisk has been parsed. Real ramdisk compression may be LZ4 or another format not currently decoded; do not infer its contents.
- [ ] Boot image reconstruction, DTBO overlay matching, AVB/vbmeta, recovery ZIP, physical boot/display/touch/suspend-wake and BakaSU runtime remain pending. DT2W remains unverified.
- [ ] All progress remains in `docs/engineering/`; README untouched.


## Ramdisk parser resource guard (2026-12-23)

- [x] Added a 512 MiB decoded-output ceiling to gzip, XZ and LZMA-alone ramdisk parsing, including explicit truncated-stream rejection.
- [x] Added regression coverage proving gzip and XZ output above the configured ceiling is rejected.
- [ ] CI validation of the latest parser guard/test commits is pending.
- [ ] Actual POCO F1 boot.img/ramdisk/DTBO/AVB inspection, boot reconstruction and recovery ZIP remain pending. No physical boot/display/touch/suspend-wake or BakaSU runtime test has been performed. README remains untouched.


## Latest ramdisk guard correction — CI #129 pending (2026-12-23)

- [x] Reviewed the bounded LZMA decompression loop and added an immediate size-limit rejection before attempting to drain buffered decoder output; this prevents a zero-length max_length call from being interpreted as an unbounded decode.
- [x] CI #128 / run 51224188500 was cancelled during checkout by this follow-up source correction; it did not run the test or build steps and is not validation evidence.
- [ ] CI #129 / run 51224246552, source commit d86ba51578adb6a730e8e81512c82c203130e633, is pending runner execution. Wait for the complete parser suite and kernel/DTB build.
- [ ] All real-device boot-chain and runtime gates remain open. README remains untouched.


## CI #129 and boot-to-home safety gates (2026-12-23)

- [x] CI #129 / run `51224246552` passed all workflow steps on `d86ba51578adb6a730e8e81512c82c203130e633`; parser unit tests, LLVM 23.1.8 setup, ARM64 configuration, kernel link and both Beryllium DTBs completed successfully.
- [x] Downloaded artifact `17617836855`; archive SHA-256 `5faf33370ca18e2820c03c23300c1a391b2a831c8e80ac90e5eed20df386e28f`. All five payload hashes independently match the build manifest.
- [x] Config confirms `CONFIG_ARM64_VA_BITS=48`, `CONFIG_ARM64_PA_BITS=48`, `CONFIG_COMPAT=y`, `CONFIG_SECURITY_SELINUX=y`, `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y`, `CONFIG_KALLSYMS_ALL=y`.
- [ ] No physical boot test has been performed. CI success does not prove the phone passes the POCO logo, reaches Android bootanimation, or reaches the launcher/home screen.
- [ ] Keep release/flash packaging blocked until the original known-good boot image and matching DTBO are parsed, ramdisk/fstab/init and cmdline/bootconfig are preserved, AVB/vbmeta and partition limits are verified, and the rebuilt image passes structural checks.
- [ ] Device validation acceptance criteria: first boot reaches Android bootanimation; then launcher/home screen; touch/display work; no bootloop or repeated reboot; recovery rollback remains available. Capture boot logs/pstore where possible before declaring success.
- [ ] Test both panel variants only against the physically identified panel. Tianma/NT36672A and EBBG/FT8719 are separate targets; do not flash a guessed DTB.
- [ ] Never flash standalone Image.gz or standalone DTB. No flashable recovery ZIP exists in this artifact.


## Android 13 early-boot configuration gap found and corrected (2026-12-23)

- [x] Inspected the independently downloaded CI #129 `.config` rather than relying only on the config fragment. It exposed a critical Android userspace gap: Binder IPC/BinderFS were absent, `BLK_DEV_DM=m`, and `DM_VERITY` / `FS_ENCRYPTION` were absent.
- [x] Added built-in Android Binder IPC, BinderFS and default `binder,hwbinder,vndbinder` devices to `arch/arm64/configs/synthink_beryllium.config`.
- [x] Changed device-mapper to built-in and enabled built-in dm-verity, ext4 and fscrypt for Android first-stage mount and userdata compatibility.
- [x] Added hard CI assertions after `olddefconfig` for Binder IPC/BinderFS/devices, built-in device mapper, dm-verity, ext4 and fscrypt. CI must fail rather than publish a kernel if Kconfig silently drops any of these.
- [ ] CI after commit `082e37704832c14da62c628c4f1766b3e6fd2fee` must prove all required symbols survive `olddefconfig` and the complete kernel/DTB build.
- [ ] Android 13 init/servicemanager/system_server still require runtime proof. Binder config is a necessary baseline, not a guarantee that bootanimation/home will work.
- [ ] Confirm real device filesystem/encryption and fstab flags against the original boot ramdisk and ROM. Current known partition context says static ext4; do not infer AVB/verity policy without inspecting boot/vbmeta/fstab.
- [ ] Explicit no-stuck-logo acceptance: successful boot must progress from POCO splash to Android bootanimation, then launcher/home screen. A build, kernel link, or early kernel log alone is not acceptance. Also verify touch, display/backlight, storage mount, SELinux enforcing, and no reboot loop.
- [ ] Preserve rollback to the known-good 4.9 boot path. No flashable artifact is permitted until original boot image/ramdisk, matching DTBO, boot arguments/bootconfig, AVB/vbmeta and partition sizes are established.

 
## POCO F1 KGSL runtime evidence and Linux 6.18 compatibility blocker (2026-12-23)

- [x] User-provided ROM diagnostics confirm the current legacy kernel exposes both `/dev/kgsl-3d0` and `/dev/dri/card0`.
- [x] KGSL sysfs identifies the GPU as `Adreno630v2`; available clocks are 844/710/596/520/414/342/257/144 MHz and governor is `msm-adreno-tz`. The reported current clock was 257 MHz.
- [x] Platform driver `kgsl-3d` is bound to `5000000.qcom,kgsl-3d0`; KGSL sysfs exposes devfreq, gpubusy, power-level and clock controls. This is direct evidence that the ROM's active kernel has a downstream KGSL interface.
- [x] User-provided input diagnostics identify the active touchscreen as `NVTCapacitiveTouchScreen`, with 1080x2246 coordinate range.
- [x] Audited current SynThink-6.18 source tree: no `drivers/gpu/msm/` KGSL implementation and no KGSL source files are present. The in-tree `drivers/gpu/drm/msm/` Adreno A6xx implementation is DRM/MSM, not the KGSL character-device ABI.
- [ ] KGSL compatibility is a hard GPU/userspace integration blocker for this ROM until a compatible SDM845 KGSL implementation is ported and built, or runtime evidence establishes that the ROM's vendor graphics stack can use the DRM path without KGSL.
- [ ] Do not claim that `CONFIG_DRM_MSM=y`, `/dev/dri/card0`, or successful Adreno DRM compilation substitutes for `/dev/kgsl-3d0`. Do not invent `CONFIG_KGSL`: the current upstream tree has no such Kconfig symbol.
- [ ] KGSL port work must audit the exact SDM845 downstream source baseline, Adreno 630 firmware/ZAP loading, GMU, IOMMU/SMMU, OPP/devfreq, regulators, clocks, interconnect/bus scaling, power collapse, ioctl/UAPI and sysfs compatibility with the ROM's vendor blobs. Port only a coherent compatible source set; do not cherry-pick isolated files.
- [ ] SELinux diagnostics show the untrusted Franco Kernel app is denied reads of KGSL `gpubusy` and devfreq. These AVCs concern that app's access and are not evidence that KGSL itself failed to initialize; do not weaken SELinux globally to hide them.
- [ ] Display remains a separate validation track: MSM DPU/DSI and panel drivers need actual boot/runtime validation even after KGSL is addressed. Acceptance remains POCO splash -> Android bootanimation -> launcher/home with display/backlight/touch and GPU composition operational.
- [ ] No flashable image/ZIP or physical SynThink-6.18 boot has been validated. README remains untouched.


## Adreno 630 / KGSL compatibility gate (2026-12-23)

- [x] Recorded new device diagnostics: Adreno630v2, 8 KGSL power levels (indices 0-7), device 234:0, sampled 257 MHz, and A630 GMU/SQE/ZAP firmware files present under `/vendor/firmware`.
- [x] Recursive source-tree audit found upstream DRM MSM A6xx/A630 code, but no `drivers/gpu/msm/` KGSL implementation or KGSL Kconfig symbol.
- [x] Confirmed `CONFIG_DRM_MSM=y` is not equivalent to the ROM's observed `/dev/kgsl-3d0` and KGSL sysfs ABI. The config intentionally does not invent/enable a nonexistent KGSL symbol.
- [ ] Integrate and validate a compatible SDM845 KGSL port, or prove the target ROM GPU userspace supports the DRM MSM interfaces. Until then GPU/HAL compatibility and boot-to-home readiness remain blocked.
- [ ] Audit A630 GMU/SQE/ZAP firmware lookup, GPU DT node, OPPs, clocks, power domains, interconnects and IOMMU against the actual vendor firmware package.
- [x] CI #131 (run `51226458670`) was cancelled during config/preparation and did not produce a validated artifact; it is not a passing build.
- [x] Detailed evidence and next steps recorded in `docs/engineering/KGSL-ADRENO630-AUDIT.md`.



## Adreno 630 / KGSL compatibility audit (2026-12-23)

- [x] Target ROM diagnostics supplied by user confirm `gpu_model=Adreno630v2`, KGSL device major:minor `234:0`, 8 power levels (max index 0, min index 7), and observed clock 257 MHz.
- [x] Vendor firmware inventory confirms `a630_gmu.bin`, `a630_sqe.fw`, and `a630_zap.mdt/.elf/.b00/.b01/.b02` are present under `/vendor/firmware`; no matching KGSL/GPU module name was listed in `/vendor/lib/modules`. This does not prove the legacy driver was a module; it may be built into the running 4.9 kernel.
- [x] Source audit confirms this Linux 6.18 tree contains upstream `drivers/gpu/drm/msm` Adreno 6xx/GMU support, but no downstream Qualcomm KGSL driver/Kconfig implementation providing the legacy `/dev/kgsl-3d0` ABI. The device's DRM node and KGSL node coexisted on its current 4.9 kernel.
- [x] Beryllium common DTS enables `&gpu` and declares the ZAP shader firmware path `qcom/sdm845/beryllium/a630_zap.mbn`; this must be reconciled with the actual vendor firmware packaging before assuming firmware loading works.
- [ ] Port or integrate a Linux-6.18-compatible SDM845 KGSL implementation, including its userspace ABI/sysfs/devfreq interfaces, or establish that this ROM's complete graphics stack supports upstream DRM MSM without KGSL. Do not add a guessed Kconfig symbol.
- [ ] Verify GMU/ZAP firmware names, loading paths, reserved memory, power domains, OPP/frequency table, interconnect/bandwidth votes and IOMMU behavior against the target device.
- [ ] Build and validate graphics userspace/HWC startup, SurfaceFlinger, GPU acceleration and sustained operation on hardware. No GPU compatibility or homescreen claim is made yet.

CI #131 (run `51226458670`) was cancelled during final configuration preparation; it is not a successful build and produced no validated artifact.


## Qualcomm KGSL source candidate reviewed (2026-12-23)

- [x] Identified official Qualcomm KGSL repository and pinned candidate branch commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473` (`gfx-kernel.le.0.0`).
- [x] Source includes explicit Adreno A630v2 core and firmware names `a630_sqe.fw`, `a630_gmu.bin`, `a630_zap.mdt`, matching filenames reported from the user's vendor firmware directory.
- [x] Source includes Linux 6.17/6.18 API-version conditionals and `QCOM_KGSL_UPSTREAM` compatibility option; this makes it a viable port candidate, not proof of build compatibility.
- [ ] Integrate source with Kconfig/Kbuild and validate SDM845 dependencies, firmware lookup, KGSL ioctl/sysfs ABI and runtime. No driver files have been imported into the kernel tree yet.
- [ ] Avoid binding DRM MSM and KGSL simultaneously to the same GPU node without resolving exclusive device ownership.
- [x] Details and exact pin recorded in `docs/engineering/KGSL-ADRENO630-AUDIT.md`.

## Adreno 630 / KGSL ROM baseline and 6.18 source audit (2026-12-23)

- [x] Recorded user diagnostics from POCO F1 Android 13 / Linux 4.9.337-Chimera-V4: GPU `Adreno630v2`; KGSL device `234:0`; 8 power levels; `max_pwrlevel=0`, `min_pwrlevel=7`; current clock `257 MHz`.
- [x] Confirmed firmware under `/vendor/firmware`: `a630_gmu.bin`, `a630_sqe.fw`, and `a630_zap.mdt/.elf/.b00/.b01/.b02`. No KGSL/GPU/Adreno module filename was found in `/vendor/lib/modules`; this does not prove the exact 4.9 build configuration.
- [x] Audited tracked Linux 6.18 source: no downstream Qualcomm KGSL driver source or KGSL Kconfig symbol. `drivers/gpu/Makefile` includes upstream `drm/`; `drivers/gpu/drm/msm/adreno/a6xx_*` is DRM MSM, not the legacy KGSL character-device/sysfs ABI.
- [x] Confirmed Beryllium config enables `CONFIG_DRM_MSM=y` but has no KGSL driver. Do not represent DRM MSM as a drop-in KGSL replacement.
- [ ] **Blocking Android GPU compatibility item:** integrate a Linux-6.18-compatible SDM845/Adreno 630 KGSL implementation, or prove this ROM's userspace/HAL operates with DRM MSM and required interfaces. Do not invent `CONFIG_QCOM_KGSL`; no such symbol exists in the current tree.
- [ ] Port/review KGSL dependencies against SDM845 DTS: GMU, clocks, regulators, interconnect/LLCC, IOMMU, power domains, firmware names/loading and memory carveouts.
- [ ] Define and test ROM-required KGSL ABI, including `/dev/kgsl-3d0`, `gpu_model`, `gpu_available_frequencies`, `gpuclk`, `gpubusy`, power-level controls and devfreq. Preserve observed 8-level ordering (0=max, 7=min) unless source proves otherwise.
- [ ] Check final merged CI `.config` and build/link logs after a KGSL implementation is selected; no KGSL build or runtime validation exists yet.
- [ ] Physical GPU/HWC validation remains pending. Do not claim Android bootanimation or launcher compatibility until SurfaceFlinger/HWC/GPU operation is confirmed on-device.

## Boot-success gate — splash to Android launcher (2026-12-23)

- [x] User requirement recorded: boot must proceed beyond POCO splash to Android bootanimation and launcher/homescreen; avoiding a logo hang is a release gate.
- [ ] Complete boot-chain extraction and exact boot.img/DTBO/AVB reconstruction; preserve the user's known-good boot image for rollback.
- [ ] Before first flash, require full kernel+DTB build; final config audit (Binder, device-mapper/verity, ext4/fscrypt, SELinux, storage, KGSL/HWC); boot image structural validation; recovery ZIP backup/rollback checks.
- [ ] After first boot, require evidence for bootanimation, SurfaceFlinger/HWC, launcher, touch, storage and root manager. If it stops at splash or black screen, capture ramoops/pstore and recovery logs before changing unrelated subsystems.


## GPU / KGSL update — 2026-12-23

- [x] Recorded the user's Adreno 630 v2 diagnostics from the working 4.9 ROM: 8 power levels (indices 0–7), KGSL device 234:0, sampled clock 257 MHz, and A630 GMU/SQE/ZAP firmware inventory.
- [x] Confirmed that the existing upstream DRM MSM config is not equivalent to the Android vendor KGSL character-device ABI.
- [x] Identified and reviewed Qualcomm KGSL source candidate commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`; A630v2 firmware requests match the vendor GMU/SQE/ZAP .mdt filenames.
- [x] Reviewed SDM845 GPU/GMU/IOMMU/OPP node and Beryllium enablement; recorded the ZAP firmware path/suffix discrepancy for investigation.
- [ ] Port Qualcomm KGSL into the Linux 6.18 in-tree build with adapted Kbuild/Kconfig and all upstream dependency shims; external-module Makefile cannot be assumed to work in-tree.
- [ ] Resolve QFPROM/NVMEM dependencies, governor selection, GPU node ownership (KGSL vs DRM MSM), and firmware path semantics.
- [ ] Build and validate KGSL, its 6.18 sysfs/ioctl ABI, and Android graphics HAL/userspace.
- [ ] Build a structurally correct boot image/ZIP and test physical POCO F1 boot through bootanimation and homescreen. No boot-to-home success is claimed.
- [x] CI #131 (run `51226458670`) was cancelled during configuration/preparation; no artifact was published and it is not a passing build.

Progress details: `docs/engineering/KGSL-ADRENO630-AUDIT.md`. README intentionally unchanged.


## CI #132 — LLVM 23.1.8 build and Adreno 630 evidence (2026-12-23)

- [x] CI #132 (run `51229497789`, commit `7731682cd1506b98d0603a9395271f8ce1a84190`) completed successfully. All workflow steps passed, including source-invariant tests, LLVM 23.1.8 installation, final Kconfig preparation, full ARM64 `Image.gz` build, both Beryllium DTBs, DTB identity/panel/touch checks, manifest verification and artifact publication.
- [x] Artifact `17621493087` downloaded and inspected. Archive SHA-256: `ec8dd84e1b18559d3c142e263b23e55a158243cb9185a3e238936388fedc207b`. Manifest SHA-256 entries for Image.gz, EBBG DTB, Tianma DTB, .config and System.map were inspected; the archive contains exactly these six files including the manifest.
- [x] Effective artifact .config confirms built-in Android Binder IPC/BinderFS and binder devices, device mapper, dm-verity, ext4, fscrypt, SELinux, DRM MSM, BakaSU Manual Hook, and the expected kernel feature configuration.
- [x] Effective artifact .config does **not** contain `CONFIG_QCOM_KGSL`; no KGSL driver was compiled. This is consistent with the source-tree audit and remains a GPU/HAL compatibility blocker for the observed ROM KGSL userspace.
- [x] Latest user ROM diagnostic recorded: Adreno630v2; 8 KGSL power levels; max index 0/min index 7; KGSL device 234:0; sampled 257 MHz; firmware `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.mdt/.elf/.b00/.b01/.b02`; no matching KGSL/GPU/Adreno module filename listed under `/vendor/lib/modules`.
- [ ] CI #132 artifact is a kernel `Image.gz` plus two standalone DTBs, .config, System.map and manifest. It is **not** a boot.img or recovery ZIP and is not ready to flash.
- [ ] No physical 6.18 boot test has been performed. POCO splash -> Android bootanimation -> launcher/home remains unverified. Do not claim boot success or ask the user to flash this artifact.
- [ ] Next blocking work: controlled integration/build audit of the pinned Qualcomm KGSL candidate (`9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`), including Linux 6.18 Kbuild/API compatibility, SDM845 dependencies, firmware/DT matching and Android KGSL ioctl/sysfs ABI. Do not enable KGSL and DRM MSM against the same GPU node without a deliberate ownership design.
- [ ] Boot-chain extraction/packaging, boot.img/DTBO/AVB verification, GPU/HWC runtime, panel/backlight/touch, storage, SELinux and BakaSU Manager/root tests remain pending. Preserve the known-good 4.9.337-Chimera-V4 rollback path.

## CI #132 and Qualcomm KGSL port candidate review (2026-12-23)

- [x] CI #132 (run `51229497789`, commit `7731682cd1506b98d0603a9395271f8ce1a84190`) succeeded: LLVM 23.1.8 kernel link, `Image.gz`, EBBG/Tianma DTBs, compiled-DTB panel/touch validators and artifact upload. Artifact `17621493087`, SHA-256 `ec8dd84e1b18559d3c142e263b23e55a158243cb9185a3e238936388fedc207b`.
- [x] CI #132 is upstream DRM MSM only; it does not include KGSL and is not a boot image/ZIP or hardware test.
- [x] Reviewed pinned Qualcomm KGSL candidate `qualcomm-linux/kgsl` commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`: QCOM_KGSL Kconfig, external-module Kbuild, A6xx/GMU code, upstream compatibility stubs and A630 firmware names are present.
- [x] Created isolated branch `kgsl-port-experiment` and pinned Qualcomm KGSL as submodule `drivers/gpu/kgsl` at `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`; main remains free of the imported driver.
- [ ] Resolve QFPROM, firmware path, devfreq governor, DTS ownership, external-module-to-in-tree Kbuild adaptation and Linux 6.18 API dependencies before enabling or integrating KGSL.
- [ ] Boot-chain reconstruction, recovery ZIP, first boot, Android bootanimation and launcher validation remain pending.


## Qualcomm KGSL port candidate — SDM845 blockers refined (2026-12-23)

- [x] Reviewed Qualcomm KGSL candidate commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`: it explicitly supports `adreno_gpu_core_a630v2` and requests the matching A630 SQE/GMU/ZAP firmware filenames found on the device.
- [x] Confirmed Linux 6.18 SDM845 DTS has the expected `qcom,adreno-630.2` / `qcom,adreno` GPU compatible, linked GMU and Adreno SMMU; Beryllium common DTS enables the GPU node.
- [x] Candidate has matching core KGSL sysfs handlers for model, available frequencies, GPU clock/busy and power-level controls; exact vendor ioctl/sysfs ABI comparison remains pending.
- [ ] Candidate OPP profile does not yet match ROM diagnostics: upstream table tops at 710 MHz and bottoms at 257 MHz, while ROM reports 844 MHz and 144 MHz endpoints. Resolve voltage/OPP/bandwidth values from trusted SDM845 sources before any change.
- [ ] Candidate's generic `gki_k2c.conf` defaults to `simple_ondemand` unless `CONFIG_QCOM_SCM_ADDON=y`; ROM reports `msm-adreno-tz`. Governor selection and build integration need deliberate review.
- [ ] Candidate is a standalone KGSL source tree with downstream dependency stubs and meta-qcom integration guidance, not an already integrated Linux-stable patch. In-tree Kconfig/Kbuild and Linux 6.18 API compile remain unproven.
- [ ] Do not enable KGSL in production config or bind KGSL and DRM MSM to the same GPU node until the port builds and device ownership/DT/firmware is validated.
- [x] Detailed candidate, DTS, OPP, governor and ABI findings are recorded in `docs/engineering/KGSL-ADRENO630-AUDIT.md`.

## Isolated KGSL source import (2026-12-23)

- [x] Created `kgsl-port-experiment` from main and added `.gitmodules` plus a gitlink at `drivers/gpu/kgsl`, pinned to Qualcomm commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`.
- [x] Verified GitHub tree metadata reports `drivers/gpu/kgsl` as mode `160000`, type `commit`, with the exact pinned SHA. Main branch has not imported or enabled this driver.
- [ ] Convert candidate Kbuild from its external-module assumptions to safe in-tree integration, resolve QFPROM and vendor-stub dependencies, and build before changing device config.

## Qualcomm KGSL compile experiment — isolated branch (2026-12-23)

- [x] `kgsl-port-experiment` now has guarded KGSL Kconfig/Kbuild entries, compile-only `QCOM_KGSL=y` and QFPROM config, a preparation adapter for the candidate's external-module Makefile, and a deliberate `msm-adreno-tz` governor override matching the running ROM.
- [x] LLVM workflow can build the selected branch and applies the KGSL adapter only on `kgsl-port-experiment`; main remains unmodified for KGSL runtime selection.
- [x] CI #137 run `51236147444` for commit `66948aa6658cc1b73fd2f4f5d4adb5f51e40a5dd` was queued at the time of this update.
- [ ] Validate the adapter and compile/link result. Do not treat queued/running CI as a successful build.
- [ ] Resolve GPU-node ownership between DRM MSM's Adreno driver and KGSL before any runtime image; retain the DPU/DSI display path.
- [ ] No flashable image or physical boot-to-home test. Keep main as the known non-KGSL build baseline and preserve 4.9 rollback.

## KGSL experiment CI #137 — preparation failure and correction (2026-12-23)

- [x] CI #137 (`51236147444`) checked out the pinned submodule and entered the KGSL preparation step; it stopped before toolchain install or kernel compilation.
- [x] Failure was isolated to the adapter's text matcher: Qualcomm's governor value is escaped in the make fragment, while the first script expected unescaped quoted strings. No kernel object was built or published.
- [x] Corrected the matcher to validate/replace the `simple_ondemand` token independent of escaping; a new isolated-branch CI run is expected from the script update.
- [ ] Re-run adapter, Kconfig preparation and full build; no KGSL compile result exists yet.

## Qualcomm KGSL in-tree compile experiment update (2026-12-23)

- [x] Reviewed the active isolated `kgsl-port-experiment` branch: it now has guarded `drivers/gpu/Kconfig` and `drivers/gpu/Makefile` wiring, a compile-only config enabling `NVMEM_QCOM_QFPROM` and `QCOM_KGSL`, and an adapter script that preserves the vendor external Makefile while preparing the candidate for in-tree Kbuild.
- [x] Confirmed the experiment explicitly warns not to flash and records that DRM MSM and KGSL may compete for the SDM845 GPU node. This config must never be copied into production before a deliberate GPU-node ownership design.
- [x] CI #137 (`51236147444`) failed in the preparation script before compiler installation or kernel compilation. The failure was an overly strict check for two literal quoted governor strings; Qualcomm's make config uses escaped quote syntax and the script did not match it. This was a script-validation failure, not a kernel compile failure.
- [x] The preparation check was revised in subsequent branch commits to match the `simple_ondemand` token in the candidate profile; the revised script must still pass CI before proceeding.
- [ ] Latest compile experiment CI #140 (`51236348005`, commit `d2a2239bd684352e3de53592bf455de77e14e314`) is pending/in progress at the time of this update. Await the preparation step and full kernel link result.
- [ ] Even if the compile-only experiment succeeds, review unresolved symbols/warnings, final `.config`, module/built-in mode, GPU-node binding, OPP/voltage/bandwidth, ZAP firmware contract, vendor ABI, HWC and actual device boot. Do not produce or flash a release artifact from this branch.
- [ ] Production `main` remains without KGSL source/config enablement. The last known-good main build is CI #132; no 6.18 physical boot has been proven to reach Android bootanimation or launcher.

## CI #140 — KGSL preparation stage passed (2026-12-23)

- [x] CI #140 (`51236348005`, commit `d2a2239bd684352e3de53592bf455de77e14e314`) completed checkout of the pinned Qualcomm submodule, passed `prepare_kgsl_in_tree.py`, and passed the existing BakaSU/device invariant test step.
- [x] The earlier CI #137 failure was isolated to the preparation script's governor-string matcher; no kernel compilation had started in that failed run.
- [ ] CI #140 is still running through LLVM purge/install and the full ARM64 configuration/build/link path. KGSL compile result is not yet available.
- [ ] No runtime or boot-to-home claim. The branch is compile-only and explicitly not flashable while DRM MSM/KGSL GPU-node ownership, OPP/voltage, firmware ZAP naming and vendor ABI remain unresolved.

## Adreno 630 source/DTS compatibility findings (2026-12-23)

- [x] Qualcomm KGSL candidate contains an A630v2 core profile and the exact firmware basenames `a630_sqe.fw`, `a630_gmu.bin`, `a630_zap.mdt` reported by the user's ROM.
- [x] Candidate KGSL matches the current GPU node's generic `qcom,adreno` compatible. DRM MSM also matches legacy `qcom,kgsl-3d0`; the `msm` module's `skip_gpu` parameter can gate its GPU component registration and component matching, but the DPU-only runtime path remains untested.
- [x] Current Beryllium DTS ZAP firmware override points to `qcom/sdm845/beryllium/a630_zap.mbn`, unlike the vendor inventory's `a630_zap.mdt`; candidate KGSL prioritizes this DTS override over its A630v2 fallback.
- [x] Current upstream SDM845 OPP table (710, 675, 596, 520, 414, 342, 257 MHz) differs from ROM KGSL (844, 710, 596, 520, 414, 342, 257, 144 MHz).
- [ ] Resolve ZAP firmware property, authoritative 844/144 MHz OPP values and DRM MSM GPU skip/DPU binding before any runtime image.

## Qualcomm KGSL in-tree build-system correction (2026-12-23)

- [x] A second source audit found the Qualcomm candidate's external-module Kbuild forces `CONFIG_QCOM_KGSL=m` when `ANDROID_BUILD_TOP` is unset. In an in-tree CI build this could silently omit KGSL from `Image.gz` despite `.config` showing `y`.
- [x] Updated the isolated-branch adapter to remove only this external-build override, preserve the external wrapper, use the in-tree devfreq include path, and keep the ROM-observed `msm-adreno-tz` governor.
- [x] Added a CI post-build gate requiring `out/drivers/gpu/kgsl/msm_kgsl.o` and the `kgsl_3d_init` symbol in `System.map`; a passing `.config` alone is no longer accepted as proof of KGSL linkage.
- [x] CI #143 (`51236968918`, commit `82b2e8db4071064af1ab7d4f90a5f47f17d97cd0`) has passed the KGSL preparation and source-invariant stages; toolchain installation is underway. Compilation/linkage has not yet been validated.
- [ ] Wait for CI #143's final KGSL object/link checks. Do not merge or flash the experiment until that gate passes and runtime binding/firmware/OPP blockers are addressed.

## Latest Adreno 630 capture and KGSL compile gate (2026-12-23)

- [x] Recorded the user's second ROM capture: Adreno630v2, KGSL device 234:0, eight power levels (max index 0/min index 7), sampled 257 MHz, and exact GMU/SQE/ZAP firmware inventory. The 844-to-144 MHz frequency table is retained as a separate earlier observation; 257 MHz is only the instantaneous sample.
- [x] Reviewed CI #143 (51236968918) on the isolated kgsl-port-experiment branch. Qualcomm submodule checkout, adapter, config assertions, LLVM setup and the general ARM64 link reached completion.
- [x] CI #143 failed its explicit KGSL link gate because out/drivers/gpu/kgsl/msm_kgsl.o was missing. AR drivers/gpu/kgsl/built-in.a alone is insufficient; no KGSL object/link success is claimed.
- [ ] Fix the nested Kbuild object selection and prove msm_kgsl.o plus kgsl_3d_init in the linked image/System.map, then rerun the isolated build.
- [ ] Existing upstream main build remains the non-KGSL baseline; keep the KGSL experiment isolated and do not merge/flash until compile, firmware, OPP, DT ownership and vendor ABI gates pass.
- [ ] No 6.18 physical boot test. Acceptance remains POCO splash -> Android bootanimation -> launcher/home with display, touch and GPU composition working. A CI artifact or successful kernel link is not proof of these milestones.

## Latest continuation — Adreno 630 / KGSL (2026-12-23)

- [x] Recorded the latest user diagnostic from the working 4.9.337-Chimera-V4 ROM in `KGSL-ADRENO630-AUDIT.md`: Adreno630v2, 8 power levels (max index 0/min index 7), device 234:0, sampled 257 MHz, and A630 GMU/SQE/ZAP firmware inventory.
- [x] Rechecked repository branches: `main`, `kgsl-port-experiment`, and `kgsl-port-v2` exist. No additional branch should be created; keep KGSL isolated until validation.
- [x] Inspected experiment CI #144 (run `51239162465`, commit `5286e26c6ce3f17801f4dc27848082e8ada032df`). LLVM setup, Kconfig preparation, and ARM64 kernel link completed and `Image.gz` was generated.
- [ ] CI #144 failed at the KGSL post-link assertion. The log does not yet establish whether the expected composite object/archive member or a linked KGSL symbol is absent. Instrument the build output and archive/symbol inspection before changing Kbuild.
- [ ] Qualcomm KGSL port is not yet validated as an in-tree Linux 6.18 driver; no runtime KGSL ABI, firmware probe, HWC/gralloc, or GPU performance validation.
- [ ] No boot.img or recovery ZIP is available/validated from this experiment. Do not flash it.
- [ ] POCO F1 physical boot to Android bootanimation and launcher/homescreen remains untested. The known-good 4.9.337-Chimera-V4 rollback path must be preserved.


## KGSL / Adreno 630 status update (2026-12-23)

- [x] Recorded the user's ROM diagnostic: Adreno630v2, 8 power levels (max index 0, min index 7), KGSL device 234:0, sampled 257 MHz, and vendor A630 GMU/SQE/ZAP firmware inventory. Full details are in `docs/engineering/KGSL-ADRENO630-AUDIT.md` on the KGSL experiment branch.
- [x] Confirmed this main branch still has no integrated Qualcomm KGSL driver. `CONFIG_DRM_MSM=y` alone does not provide the downstream KGSL userspace ABI.
- [x] A pinned Qualcomm KGSL candidate has been compiled in isolation on `kgsl-port-experiment`; CI #143 reached kernel link but failed its first post-link symbol assertion. CI #144 also reached kernel link and generated Image.gz, then failed because a post-build check incorrectly required the composite intermediate `msm_kgsl.o` to remain on disk.
- [x] Removed that invalid intermediate-file assertion on the experiment branch in commit `7ca847f2abb28e186d61886c07209a79e53c0ef4`; archive membership and linked-vmlinux symbol checks remain mandatory.
- [ ] Await the corrected CI run. KGSL is not merged into `main` and must not be considered validated yet.
- [ ] Resolve DRM MSM versus KGSL GPU-node ownership, exact firmware path/name selection, OPP table differences (ROM: 844/710/596/520/414/342/257/144 MHz; current upstream DTS differs), and SDM845 resource/power dependencies.
- [ ] Boot-chain extraction/reconstruction, DTBO/AVB validation, recovery ZIP, and physical POCO F1 test remain incomplete. No bootanimation or homescreen result exists yet.
- [ ] Preserve the known-good 4.9.337-Chimera-V4 rollback path. Do not flash the KGSL experiment build.

## GPU DT / KGSL continuation (2026-12-23)

- [x] Inspected SDM845 GPU DT node: `qcom,adreno-630.2`, KGSL register-name resource, IRQ, Adreno SMMU, GMU, OPP and GFX3D interconnect are declared in `sdm845.dtsi`.
- [x] Beryllium common DTS enables `&gpu` and declares ZAP firmware at `qcom/sdm845/beryllium/a630_zap.mbn`.
- [ ] Firmware lookup/packaging mismatch is open: user-visible vendor inventory lists `a630_zap.mdt/.elf/.b00/.b01/.b02` under `/vendor/firmware`; do not change firmware-name or copy files until the actual firmware search path and symlinks are inspected.
- [ ] KGSL vs DRM MSM single-owner binding plan is unresolved. Do not enable both drivers against the same GPU node.
- [x] CI #145 (run `51241722312`, commit `7ca847f2abb28e186d61886c07209a79e53c0ef4`) passed KGSL preparation and source-invariant checks at last poll.
- [ ] CI #145 was still in progress at last poll; no build pass/artifact is claimed.
- [ ] Boot image/ramdisk/DTBO/AVB reconstruction and physical boot to bootanimation + launcher remain open. Do not flash compile-only KGSL experiment output.


## KGSL CI #145 result and next validation step (2026-12-23)

- [x] CI #145 / run `51241722312` completed with failure after LLVM 23.1.8 installation, ARM64 configuration validation, and kernel link. The build produced `vmlinux` and `Image.gz`; artifact publication was skipped.
- [x] The failing stage was the post-link KGSL evidence check, not compiler installation or the main kernel link.
- [x] The initial check was too specific: it required the literal archive member `msm_kgsl.o`, although Kbuild may archive constituent objects under different names. The log confirms `out/drivers/gpu/kgsl/built-in.a` was created but does not expose its member list, so the exact failing predicate is not yet proven.
- [x] Added a diagnostic verifier on `kgsl-port-experiment` that prints every KGSL archive member and KGSL-named defined symbol from `vmlinux`, and fails unless both object membership and linked symbols are present. Updated the experiment workflow to use it.
- [ ] Re-run the isolated KGSL build and inspect the verifier output. Do not weaken the proof or mark KGSL validated if the archive is empty, has no KGSL/Adreno objects, or vmlinux has no KGSL symbols.
- [ ] KGSL remains isolated and is not merged into `main`. The firmware/OPP/resource and DRM-vs-KGSL ownership audits remain open.
- [ ] No boot.img or recovery ZIP exists; no POCO F1 bootanimation or launcher test has been performed. Never flash compile-only output. Preserve the known-good 4.9.337-Chimera-V4 rollback.


## CI #145 completed result — 2026-12-23

- [x] Run #145 (51241722312, commit 7ca847f2abb28e186d61886c07209a79e53c0ef4) completed with failure after the full ARM64 kernel link. The log shows vmlinux, Image.gz, and drivers/gpu/kgsl/built-in.a were generated; artifact publication was skipped.
- [x] LLVM 23.1.8 installation, compiler/AArch64 probe, Kconfig checks, BakaSU hook checks, and kernel link all completed before the failure.
- [x] The failure occurred in the post-link KGSL assertion. The run's inline check expected a literal msm_kgsl.o member in built-in.a; that predicate is too narrow to establish whether Kbuild archived the composite or its constituent objects. The run did not print archive members, so the exact archive contents remain unverified.
- [x] The experiment branch now contains a diagnostic verifier that enumerates archive members and KGSL-named defined symbols in vmlinux; its result has not yet been run/confirmed.
- [ ] Re-run the experiment using the diagnostic verifier and inspect the actual archive members and final linked symbols. Do not weaken the evidence gate.
- [ ] KGSL remains isolated on kgsl-port-experiment; no merge to main, no GPU probe, and no Android KGSL/HAL validation.
- [ ] Boot image/DTBO/AVB packaging, recovery ZIP, and physical boot to bootanimation and launcher remain pending. No compile-only artifact is flashable. Preserve the known-good 4.9.337-Chimera-V4 rollback.


## Continuation — KGSL evidence verifier / CI #148 (2026-12-23)

- [x] Inspected completed CI #145 (run `51241722312`): LLVM 23.1.8 installation and ARM64 kernel build/link succeeded; `Image.gz` was generated, but artifact publication was skipped because the KGSL post-link assertion failed.
- [x] Confirmed #145 executed the older inline assertion requiring the literal archive member `msm_kgsl.o`; that assertion is not reliable for Kbuild composite objects and does not prove the actual archive contents.
- [x] Confirmed the current `kgsl-port-experiment` workflow is wired to `scripts/synthink/verify_kgsl_link.py`, which reports archive members and linked symbols and fails closed if either proof is missing.
- [x] Added archive symbol-index diagnostics to the verifier; commit `315181b897b74c95d5702eec7ba7b4eab569ac74` on the existing `kgsl-port-experiment` branch.
- [ ] CI #148 / run `51245739439` was triggered by that commit and was pending/queued at the time of this update. Inspect its verifier output before making any Kbuild or driver changes.
- [ ] KGSL is still experimental and not merged to `main`; do not enable a dual DRM-MSM/KGSL GPU binding or flash this experiment.
- [ ] Firmware path, ROM OPP alignment, GPU power/resource dependencies, Android HWC/gralloc compatibility, boot image/DTBO/AVB packaging and physical boot remain unvalidated.
- [ ] No 6.18 bootanimation or launcher/home result exists yet. Acceptance remains actual POCO F1 boot through Android bootanimation to homescreen; preserve 4.9.337-Chimera-V4 rollback.


## CI queue correction (2026-12-23)

- [x] The first diagnostic rerun (#148, run `51245739439`) was superseded/cancelled during checkout by a newer verifier commit; it did not produce build evidence.
- [x] The latest existing-branch verifier update is commit `1ca5931b` (run #149 / `51245794506`). It expands evidence inspection to archive members, `vmlinux`, `vmlinux.unstripped`, and `System.map` without accepting an empty KGSL archive.
- [ ] Run #149 is pending/queued at this update. Do not infer pass/fail until its job starts and the final verifier output is read.
- [ ] No flashable image, Android bootanimation, or homescreen has been validated. Boot-chain packaging and physical testing remain mandatory before release.

## CI #145 / KGSL verifier follow-up — 2026-12-23

- [x] Re-read the complete CI #145 job log (51241722312, source 7ca847f2abb28e186d61886c07209a79e53c0ef4). The failure was specifically the post-link shell assertion `llvm-ar t .../built-in.a | grep -qx 'msm_kgsl.o'`; the build had already generated `vmlinux`, `Image.gz`, and `drivers/gpu/kgsl/built-in.a`.
- [x] This proves the former exact archive-member-name check was too narrow; it does not establish that KGSL was absent or that the link failed. CI #145 did not reach artifact publication.
- [x] The experiment branch now uses `scripts/synthink/verify_kgsl_link.py`, which prints every archive member, counts KGSL/Adreno members, checks defined KGSL symbols in both `vmlinux` and `vmlinux.unstripped`, and reports System.map matches. It still fails closed if there is no KGSL object/symbol evidence.
- [x] New verifier workflow commit: `1ca5931beea0a456a07ec2f44e52b3e9910b1d6b`.
- [x] CI #149 started on that commit (run `51245794506`, job `158293137662`); checkout, KGSL preparation, boot-image/source invariant tests have passed. Compiler cleanup was in progress at last check; ARM64 build and verifier result are pending.
- [ ] Wait for CI #149 to complete; inspect the explicit archive member and linked-symbol output, final .config, DTBs and artifact manifest.
- [ ] Keep this as a compile-only experiment. KGSL/DRM GPU-node ownership, ZAP firmware path, 844/144 MHz OPP data, vendor ioctl/sysfs ABI and Android HWC/gralloc runtime remain unresolved.
- [ ] No boot.img/ZIP or physical POCO F1 boot test exists. POCO splash → Android bootanimation → launcher remains an unverified release gate. Never flash this branch or its compile-only artifact.

## CI #149 diagnosis and KGSL Kconfig dependency correction — 2026-12-23

- [x] CI #149 (`51245794506`, commit `1ca5931beea0a456a07ec2f44e52b3e9910b1d6b`) completed the ARM64 link and generated `Image.gz`, `vmlinux`, and an empty `drivers/gpu/kgsl/built-in.a`; strict verifier correctly rejected it.
- [x] Root cause: the KGSL Kconfig option depends on `NVMEM_QCOM_QFPROM || QCOM_QFPROM`. The fragment requested `CONFIG_NVMEM_QCOM_QFPROM=y` but omitted parent `CONFIG_NVMEM=y`; the QFPROM symbol is inside `if NVMEM`, so Kconfig discarded it and consequently discarded `CONFIG_QCOM_KGSL=y`.
- [x] Added `CONFIG_NVMEM=y` and `CONFIG_QCOM_KGSL_UPSTREAM=y` to the isolated experiment config. The upstream `drivers/video/Kconfig` already sources `drivers/gpu/Kconfig`; a temporary duplicate source insertion was reverted, so no duplicate Kconfig registration remains.
- [x] Workflow now explicitly fails early and prints relevant final .config lines if any required NVMEM/QFPROM/KGSL/upstream/governor setting is absent. Commit `0576495122e08b7820361a7480617dab1fdb40ac`.
- [ ] Re-run CI against the latest experiment commit; verify final .config first, then actual KGSL objects and linked symbols.
- [ ] Do not mark KGSL validated until nonempty object archive and symbols are confirmed. DRM/KGSL GPU-node ownership, ZAP firmware path, OPP/voltage/bandwidth, KGSL ioctl/sysfs ABI and Android HWC remain unresolved.
- [ ] No flashable boot image/ZIP and no physical test through POCO splash → Android bootanimation → launcher. Experiment artifacts remain non-flashable.

## GPU driver ownership audit — 2026-12-23

- [x] Compared pinned Qualcomm KGSL `adreno_match_table`/probe logic with upstream Linux 6.18 DRM MSM `dt_match`/probe logic.
- [x] Both drivers can match the SDM845 GPU node whose compatible list includes `qcom,adreno-630.2` and fallback `qcom,adreno`. KGSL explicitly chooses the `qcom,adreno` node when no legacy `qcom,kgsl`/`qcom,kgsl-3d0` node exists; DRM MSM also matches `qcom,adreno`.
- [x] This confirms a real GPU-node ownership conflict risk if both drivers are enabled unchanged.
- [ ] Do not simply disable `CONFIG_DRM_MSM`: MSM DRM also supplies the display/DSI pipeline needed to reach bootanimation. Investigate a controlled split in which KGSL owns the GPU node while DRM MSM retains the display controller, or use a known-good downstream binding arrangement.
- [ ] No change to device-tree `compatible` or DRM matching is approved until the display component graph and GPU probe path are traced and compile-tested.
- [ ] KGSL firmware path (`a630_zap.mbn` in DTS vs vendor `a630_zap.mdt/.elf/.b00...`) remains unresolved. No firmware rename/symlink assumption.
- [ ] Boot image/ramdisk/DTBO packaging and physical boot remain unverified; preserve known-good 4.9 rollback.

## KGSL in-tree build root cause and correction (2026-12-23)

- [x] CI #149 (run `51245794506`, commit `1ca5931beea0a456a07ec2f44e52b3e9910b1d6b`) completed ARM64 link and emitted `Image.gz`, but the strict verifier found `out/drivers/gpu/kgsl/built-in.a` empty (zero archive members). This is a real integration failure, not a verifier false positive.
- [x] Root cause identified in `scripts/synthink/prepare_kgsl_in_tree.py`: it transformed the upstream `Kbuild` text but wrote the transformed rules into `Makefile`, leaving the original `Kbuild` in place. Linux Kbuild prefers `Kbuild` over `Makefile`, so the untouched upstream external-build rule still forced `CONFIG_QCOM_KGSL=m`; the in-tree archive remained empty.
- [x] Corrected the preparation script to preserve the original as `Kbuild.external` and write the transformed in-tree rules back to the active `Kbuild`. The external `CONFIG_QCOM_KGSL=m` override is removed from the file that Kbuild actually reads.
- [x] Fix commit: `3b22e866aca5af886b39ff11831aed82e9f825d1` on `kgsl-port-experiment`.
- [ ] CI #154 (run `51248180532`) is queued for this fix; must prove non-empty `built-in.a`, KGSL/Adreno object members, and linked symbols.
- [ ] Even after compile/link passes, this is not runtime GPU validation. DRM MSM/KGSL node ownership, ZAP firmware resolution, OPP/power/bandwidth, Android vendor KGSL ABI/HWC and boot-chain packaging remain open.
- [ ] No boot.img/ZIP or physical boot test exists. Do not flash this experiment; POCO splash → Android bootanimation → launcher remains a required release gate.

## CI #149 — root cause and in-tree Makefile correction (2026-12-23)

- [x] CI #149 (run `51245794506`, commit `1ca5931beea0a456a07ec2f44e52b3e9910b1d6b`) completed compiler installation and AArch64 validation, then compiled the kernel to `Image.gz` but correctly failed the KGSL gate: `drivers/gpu/kgsl/built-in.a` had zero members.
- [x] Confirmed the pinned Qualcomm repository's top-level `Makefile` is an external-module wrapper (`all`, `modules_install`, and recursive `$(KERNEL_SRC)` calls), while `Kbuild` contains the actual `obj-$(CONFIG_QCOM_KGSL) += msm_kgsl.o` composite-object rules.
- [x] Updated `prepare_kgsl_in_tree.py` to preserve both upstream external-build files (`Kbuild.external`, `Makefile.external`) and install the transformed Kbuild object rules as the active in-tree `drivers/gpu/kgsl/Makefile`. It explicitly verifies the active composite-object rule exists.
- [x] Fix commit: `5d2a25d757f0c84bfaafd79e797bbbb8976d52ef` on `kgsl-port-experiment`; the workflow path filter starts a fresh validation run.
- [ ] CI rerun must prove non-empty `built-in.a`, KGSL/Adreno object members, and linked symbols before compile integration is accepted.
- [ ] GPU node ownership, actual vendor firmware resolution, OPP/voltage/bandwidth, Android KGSL ABI/HWC compatibility, boot image packaging and physical boot remain incomplete. No flashable artifact or successful bootanimation/home screen has been produced.

## CI #155 — in-tree KGSL Makefile rerun (2026-12-23)

- [x] Run #155 started on commit `5d2a25d757f0c84bfaafd79e797bbbb8976d52ef` (run ID `51248435936`, job `158301633594`).
- [x] Checkout, pinned KGSL preparation, boot-image inspector/BakaSU/Novatek invariant tests, legacy LLVM purge and build dependency installation passed.
- [ ] LLVM 23.1.8 installation is in progress; ARM64 config/build and the strict KGSL archive/symbol verifier have not run yet.
- [ ] No bootable image, recovery ZIP, or physical POCO F1 boot validation is available from this run.


## KGSL in-tree build failure diagnosis and next experiment — 2026-12-23

- [x] CI #149 (run 51245794506, commit 1ca5931beea0a456a07ec2f44e52b3e9910b1d6b) completed the ARM64 kernel link and generated Image.gz, vmlinux, and an empty drivers/gpu/kgsl/built-in.a.
- [x] The strict verifier correctly caught that no KGSL objects were compiled. This is a real integration/build-system failure, not a verifier naming issue.
- [x] Confirmed the Qualcomm submodule Kconfig declares QCOM_KGSL tristate with ARCH_QCOM and QFPROM dependency; CI's final .config assertions confirm CONFIG_QCOM_KGSL=y, NVMEM_QCOM_QFPROM=y and the msm-adreno-tz governor.
- [x] Confirmed top-level drivers/gpu/Makefile recurses into kgsl/ and the experiment preparation script converts the external Kbuild into an in-tree Makefile. The remaining uncertainty is how the composite object rule is interpreted during recursive Kbuild.
- [x] For the isolated compile experiment only, commit b04b971710b9ca5b6cb144d0dc5a25c45449e121 changes the prepared composite rule to obj-y += msm_kgsl.o. CI still independently requires CONFIG_QCOM_KGSL=y; this isolates whether the upstream tristate rule is the reason the archive is empty.
- [x] CI #156 (run 51248720121) was triggered on the updated experiment branch; it is pending at last check.
- [ ] Inspect CI #156: require actual KGSL source compile lines, non-empty KGSL archive members and final linked KGSL symbols. If compile errors arise, fix source compatibility rather than weakening checks.
- [ ] Keep branch isolated. Do not merge or flash. This forced obj-y is diagnostic only until the full Kconfig/Kbuild integration is understood and validated.
- [ ] Firmware path, GPU DT ownership (KGSL vs DRM MSM), OPP/regulator/interconnect values, vendor ioctl/sysfs ABI, HWC/gralloc, boot image/ramdisk/DTBO/AVB and physical boot remain unresolved. No bootanimation or homescreen test exists.

## KGSL follow-up — 2026-12-23

- [x] CI #156 reached compilation of the pinned Qualcomm KGSL sources; LLVM 23.1.8 installation and AArch64 checks passed.
- [x] Identified the first real Linux 6.18 KGSL API blocker in the 6.17+ UBWC path: const-qualification mismatch and unsafe handling of an `ERR_PTR` result.
- [ ] Guarded UBWC adaptation is present only on `kgsl-port-experiment`; follow-up CI #158 (run `51250663526`) is running. Do not treat the patch or forced built-in Kbuild rule as production-ready until the complete build passes.
- [ ] KGSL archive/symbol validation, full Image.gz + both DTBs, boot image packaging and physical POCO boot-to-home remain unverified.
- [ ] No flashable artifact is approved. Preserve the working 4.9.337-Chimera-V4 rollback path.

## KGSL experiment validation correction — 2026-12-23

CI #158 (run `51250663526`) stopped before compiler setup because the preparation script's mutable-pointer check falsely matched the substring inside the corrected `const struct` declaration. The source compile did not run in #158. The assertion is now exact-line/tab-prefixed on `kgsl-port-experiment`; the next CI run must prove the fix and compile the candidate. No KGSL merge or flashable artifact is approved.



## Latest KGSL port experiment — 2026-12-23

- [x] Isolated Qualcomm KGSL compile experiment is tracked separately; it is not merged into `main`.
- [x] CI #156 (run `51248720121`) reached KGSL source compilation and exposed a Linux 6.18 UBWC const-pointer API mismatch in pinned Qualcomm source; build failed before artifact publication.
- [x] Experiment preparation script has been updated to use a const UBWC config pointer and safely convert `ERR_PTR` to NULL, with a pre-build assertion.
- [ ] Retest run `51250800578` remains pending. KGSL is not yet validated and no GPU-ready kernel artifact exists.
- [ ] Shared GPU-node ownership between KGSL and DRM MSM, vendor firmware load, Android KGSL ioctl/sysfs ABI, boot image packaging, and physical POCO F1 boot-to-homescreen remain open gates. No flashable package is approved.

## GPU ownership blocker — 2026-12-23

- [x] Source audit confirmed the same Beryllium GPU DT node (`qcom,adreno-630.2`, `qcom,adreno`) matches both the pinned Qualcomm KGSL driver and DRM MSM's GPU component table.
- [ ] Resolve exclusive GPU node ownership without disabling DRM MSM's DPU/display support. Do not enable both GPU probes against the same node.
- [ ] Validate KGSL GMU component binding and Android vendor KGSL ABI before any bootable image attempt.



- [x] KGSL experiment preparation checks were tightened after a false-positive substring assertion blocked CI run `51250974852`; the exact declaration check is fixed.
- [ ] Retest run `51251086904` is queued. No successful KGSL link or flashable image has been produced.


- [x] Latest isolated KGSL CI run `51251141053` passed its source-preparation and device/source invariant checks after correcting the UBWC assertion.
- [ ] Toolchain setup is still running; no KGSL object/link verification or artifact has yet been produced by this run.


### Latest KGSL compile finding (2026-12-23)

- [x] CI `51251141053` passed KGSL preparation and source invariants, then entered the kernel build and compiled multiple KGSL objects.
- [x] It failed on a const-discarding assignment: Qualcomm KGSL kept UBWC config in a mutable `void *` field although Linux 6.18 returns a const config pointer.
- [x] The isolated experiment now changes that storage field to `const void *` and checks the transformation.
- [ ] Retest `51254603349` is queued. KGSL is not validated; no flashable package or device boot test exists.


### KGSL follow-up — const UBWC storage and CI retest (2026-12-23)

- [x] CI `51251141053` confirmed KGSL objects compile up to the UBWC storage assignment, where const qualification was lost through upstream `void *ubwc_cfg_data`.
- [x] Isolated prep now changes the field to `const void *` and checks the exact declaration line. A previous validation attempt had a substring false positive; the check is now exact-line based.
- [x] CI run `51254717774` passed KGSL prep and device/source invariants; compiler cleanup is currently running. Full compile and archive/link validation are pending.
- [ ] GPU node ownership must be resolved: current SDM845 DT exposes a single `qcom,adreno` GPU node, while KGSL and DRM MSM both have Adreno platform support. Do not blindly disable DRM MSM because the same DRM stack provides DPU/DSI display needed for bootanimation and homescreen.
- [ ] No bootable image/ZIP or physical POCO boot-to-homescreen evidence exists yet.


## 2026-12-23 — Latest isolated KGSL compile follow-up
- Isolated KGSL experiment commit `176feeec5117313597b00110282c58feba9cfece` adds a Linux 6.18 CoreSight source-enable callback compatibility transform after CI #51254717774 exposed the new `coresight_path` parameter requirement.
- Experiment CI #51257060386 is running; KGSL remains not merge-ready. No KGSL ownership solution or device boot validation is complete. Main branch remains free of the experimental KGSL integration.


## 2026-12-23 — Isolated KGSL link-stage finding
- Experiment CI #51257060386 progressed through configuration and compilation of the KGSL/DRM MSM objects but failed at vmlinux link due to duplicate global A6xx symbols shared by the two drivers. The experiment branch now namespaces the KGSL copies (commit `8ce046db6d83370b83994e5d1bcb623b667c8e17`) for a further isolated build test.
- Main remains unchanged with respect to KGSL integration. No flashable artifact or physical POCO F1 boot result exists. Do not merge or flash KGSL experiment output.


## 2026-12-23 — KGSL / DRM MSM duplicate-symbol gate
- CI #51257060386 passed the preparation, device-source checks, toolchain install, and configuration stages; KGSL translation units compiled. Final vmlinux link failed on duplicate global symbols shared by Qualcomm KGSL and DRM MSM: `adreno_zap_shader_load`, `a6xx_fenced_write`, `a6xx_gmu_gx_is_on`, `a6xx_gmu_sptprac_is_on`, `a6xx_gmu_wait_for_idle`, `a6xx_gmu_remove`, `a6xx_hfi_init`, `a6xx_hfi_start`, and `a6xx_hfi_stop`.
- The linker identified the competing definitions in `drivers/gpu/drm/msm/adreno/*` and `drivers/gpu/kgsl/*`. This confirms the two Adreno implementations cannot both be linked into vmlinux unchanged.
- Experiment workflow now performs isolated KGSL object/archive compilation only and explicitly does not claim vmlinux integration. Added `scripts/synthink/verify_kgsl_archive.py` to verify the expected object archive. Commits: `5579557f`, `e42b633d`.
- Open: choose a supported GPU/display architecture or a module strategy with validated Android module loading/packaging. Do not disable DRM_MSM wholesale; preserve DPU/DSI display. KGSL is not merge-ready and no flashable artifact is approved.


## 2026-12-23 — KGSL compile isolation and namespace follow-up
- The pinned Qualcomm KGSL preparation transform now prefixes the nine internal Adreno helper identifiers confirmed to collide with DRM MSM (`kgsl_` prefix), consistently across KGSL C/header sources. This is an experiment-only source transform; no upstream submodule revision is changed.
- The experiment CI was changed to compile the KGSL composite object/archive independently instead of attempting a vmlinux link while the coexistence strategy is being validated. The archive verifier checks the composite `msm_kgsl.o` member and KGSL-defined symbols. This is not evidence of final kernel integration or runtime operation.
- Latest validation run: [CI #51259806411](https://github.com/synarwars/SynThink-6.18/actions/runs/51259806411), commit `e198b4d7b77d574001063d78118d16dec7255d5a`; status pending at documentation update. Prior run #51257060386 did compile KGSL translation units but failed final vmlinux link on the nine duplicate symbols before namespace prefixing was introduced.
- KGSL remains isolated/not merge-ready. Boot image reconstruction, recovery ZIP, and physical boot to bootanimation/homescreen remain unverified.

### 2026-12-23 — KGSL experiment status update
- Latest isolated KGSL CI (`51259806411`) compiled 84 archive members successfully but exposed an incorrect verifier assumption: this Qualcomm source builds separate `obj-y` objects rather than a single `msm_kgsl.o`.
- The verifier correction is committed only on `kgsl-port-experiment` (`781b869cf7c36783f75ec3bd02ae3cb5ecdeb1de`); its rerun is CI `51260318784`. No KGSL driver code has been merged into `main`.
- **Current gate:** confirm the corrected archive check; then solve the duplicate DRM MSM/KGSL Adreno symbol ownership before attempting a complete link. Preserve DRM MSM DPU/DSI display support.
- **Boot gate remains open:** no validated 6.18 boot image/flashable ZIP and no physical confirmation of POCO splash → Android bootanimation → launcher. Do not flash compile-only artifacts.
 
### 2026-12-23 — KGSL validation workflow sequencing
- CI `51260318784` confirms the corrected verifier passed: required KGSL core, Adreno 630, GMU and sysfs archive members are present; 589 KGSL-named defined-symbol lines were observed.
- The job then failed because the experiment path skipped the kernel/DTB build while later steps still required `Image.gz` and both Beryllium DTBs. This is a workflow sequencing defect, not a KGSL compiler error.
- Updated `.github/workflows/llvm-toolchain.yml` on `kgsl-port-experiment` (`dbf5f1d23b5600e7c0eaaa566365ba597fedcdf9`): first compile/archive KGSL in isolation, then disable `CONFIG_QCOM_KGSL` and separately build the DRM MSM display kernel plus both panel DTBs. The manifest will explicitly state that KGSL is not linked into this image.
- **Pending:** CI validation of this two-stage workflow; resolve duplicate Adreno symbol ownership before any combined link; verify firmware and boot-chain compatibility; produce a properly packaged boot image only after these gates; physical boot through bootanimation and launcher. This image is a display-stack validation build, not the final Android GPU-ready kernel.


## 2026-12-23 — CI #178 two-stage KGSL/display validation

- [x] CI #178 (run `51261172993`, commit `dbf5f1d23b5600e7c0eaaa566365ba597fedcdf9`) completed successfully with LLVM 23.1.8.
- [x] The isolated Qualcomm KGSL stage compiled and archived 84 object members; required KGSL core, Adreno 630, GMU and sysfs objects were present. The archive contained 589 KGSL-defined symbol entries. This proves object-level compilation only.
- [x] The workflow then explicitly disabled KGSL and completed a separate DRM MSM display build. The published artifact manifest states `kgsl_validation=isolated-object-archive-only; not linked into vmlinux` and `CONFIG_QCOM_KGSL=n`.
- [x] Final artifact independently inspected: `Image.gz`, EBBG and Tianma DTBs, `.config`, `System.map`, manifest. Final config has `CONFIG_DRM_MSM=y`, `CONFIG_QCOM_KGSL` unset, `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KALLSYMS_ALL=y`, and both NVT/FTS touchscreen drivers enabled.
- [x] Workflow source checks passed for both panel/touch DTB paths (1080x2246 geometry, panel/controller compatible, I2C address, IRQ/reset, supplies and pinctrl). This is static DTB validation, not panel/touch runtime evidence.
- [ ] KGSL/DRM MSM single-owner architecture and full vmlinux link remain unresolved. Do not merge the experiment or treat the published display image as KGSL-enabled.
- [ ] Boot image reconstruction still requires exact known-good boot/DTBO/AVB/ramdisk metadata. CI artifact is not a boot.img or recovery ZIP.
- [ ] Physical test remains mandatory: POCO splash -> Android bootanimation -> launcher/home, including display, touch, GPU/HAL, storage, Binder and BakaSU runtime. No such device test has been recorded.


## 2026-12-23 — Combined GPU link experiment queued

- [x] CI #178 established that the pinned KGSL source compiles into an 84-member object archive; the prior published image deliberately had KGSL disabled.
- [x] The existing `kgsl-port-experiment` workflow was advanced (commit `5483eb23b68ee58d00009a043211c13fd3c95d5b`) to retain `CONFIG_QCOM_KGSL=y` alongside `CONFIG_DRM_MSM=y` and attempt a complete combined `Image.gz`/vmlinux link. Post-link checks require both KGSL platform-probe and DRM MSM display symbols in `System.map`.
- [ ] Await combined-link CI. This remains an isolated experiment on the already-existing branch; no new branch was created.
- [ ] Even a successful link does not prove the two drivers safely arbitrate the same GPU DT node, nor that GMU/firmware, KGSL ioctl ABI, HWC/gralloc or runtime power management work. No flash is authorized.


## 2026-12-23 — CI #179 link failure diagnosed; CoreSight dependency enabled

- [x] CI #179 compiled the complete 84-object KGSL archive, then failed during `LD vmlinux.o` because `coresight_unregister`, `coresight_get_platform_data`, and `coresight_register` were undefined.
- [x] Root cause is missing CoreSight framework in the experiment config, not a KGSL C compilation error. Enabled `CONFIG_CORESIGHT=y` on the existing `kgsl-port-experiment` branch (commit `8814120a98cd4b11e4b96037aeedbb0f635405b4`).
- [ ] Re-run combined KGSL + DRM MSM link. Keep KGSL out of main until complete link and subsequent runtime ownership/ABI checks pass.
- [ ] No boot image or device boot evidence; POCO logo -> bootanimation -> homescreen remains unverified.


## 2026-12-23 — CI #180 successful combined link; boot gate still open

- [x] CI #180 (run `51266238703`, experiment commit `8814120a98cd4b11e4b96037aeedbb0f635405b4`) passed end-to-end. Enabling `CONFIG_CORESIGHT=y` resolved the CI #179 undefined CoreSight symbols.
- [x] Combined kernel link passed with KGSL and DRM MSM symbols present; final `Image.gz`, EBBG/Tianma DTBs, `.config`, `System.map` and build manifest were uploaded as artifact `SynThink-6.18-beryllium-8814120a98cd4b11e4b96037aeedbb0f635405b4`.
- [x] Static DTB checks passed for both panel/touch variants. This does not prove the device's actual panel variant or runtime display/touch behavior.
- [ ] KGSL/DRM GPU-node single-owner binding, DRM DPU/DSI behavior with Adreno GPU registration skipped, KGSL GMU/ZAP firmware resolution, exact Beryllium OPP/bandwidth values, Android KGSL ioctl ABI and GPU HAL remain unvalidated.
- [ ] The artifact is not a boot.img or flashable recovery ZIP. No physical boot test exists; reaching Android bootanimation and homescreen is not yet proven. Preserve the known-good 4.9 rollback path.
- [ ] Continue on the existing experiment branch only; do not create branches, merge KGSL into main, or flash the experiment before the runtime and boot-chain gates pass. Progress details are maintained in `docs/engineering/`, not README.


## 2026-12-23 — A630v2 ZAP firmware path corrected in isolated experiment

- [x] Pinned KGSL A630v2 source identifies its default ZAP firmware as `a630_zap.mdt`, matching the working ROM's observed firmware inventory.
- [x] Removed the conflicting `a630_zap.mbn` override from the common Beryllium DTS on `kgsl-port-experiment` only (commit `9f197cc6bdcc891cd0b202cc3b579dc48f9323d6`); this lets KGSL use its A630v2 default filename.
- [ ] CI #181 is running to rebuild and validate the changed DTS and kernel artifact.
- [ ] Runtime firmware/GMU, GPU ownership and display DPU/DSI behavior remain untested. No flashable boot image or physical bootanimation/home evidence; do not flash the experiment.


## 2026-12-23 — Added GPU/display split source regression tests

- [x] Added static regression tests on `kgsl-port-experiment` to verify the DRM Adreno skip gate, independent MDP component discovery, DPU/DSI default enablement, and KGSL legacy GPU-node match. The test is part of the existing unittest discovery in CI.
- [ ] CI must confirm the new tests and full build pass.
- [ ] Static source checks do not prove runtime GPU ownership or display/boot. No flashable image or physical bootanimation/homescreen result yet.


## 2026-12-23 — CI #181 passed; CI #182 adds GPU/display split checks

- [x] CI #181 passed the A630v2 ZAP DTS correction and complete build/static DTB validation. Artifact includes Image.gz, both Beryllium panel DTBs, .config, System.map and manifest; it is not a boot image or flashable ZIP.
- [x] Confirmed DRM MSM is linked as composite `msm.o`; `msm.skip_gpu=1` is the expected built-in parameter namespace derived from that object, not a runtime-tested boot argument.
- [ ] CI #182 is running the new source regression tests for GPU skip and independent display component paths.
- [ ] No physical boot test; bootanimation and homescreen remain unverified.


- [x] CI #182 has passed checkout, pinned KGSL preparation, and the full source-invariant unittest step including the new GPU/display split regression tests. LLVM/toolchain and kernel build stages are still running; final result pending.


## CI #182 final result and boot-readiness gate — 2026-12-23

- [x] CI #182 (run `51280960683`, job `158408235079`, commit `35037888754491842dcf6abb944e58dcc960a981`) completed successfully. All 23 job steps reported completed/success, including source invariants, LLVM purge, LLVM 23.1.8 install and identity/AArch64 verification, ARM64 config preparation, full kernel link, DTB checks and artifact upload.
- [x] Build log confirms final `vmlinux` link, `System.map`, `Image.gz`, and both EBBG/Tianma DTBs. It explicitly reports: `LLVM 23.1.8 passed BakaSU-enabled beryllium Image.gz + DTB build.`
- [x] CI #182 artifact `17640172953`, name `SynThink-6.18-beryllium-35037888754491842dcf6abb944e58dcc960a981`, size 18,147,247 bytes, archive SHA-256 `08683be002d189682a84723fe428b6a51ee64bcb3a0ff6d455446522f02d47eb`. It contains six files rooted under the build output: Image.gz, EBBG DTB, Tianma DTB, .config, System.map and BUILD-MANIFEST.txt. Artifact retention is 14 days; it is not a boot.img or flashable recovery ZIP.
- [x] Build log confirms both compiled DTBs passed static panel/touch wiring checks: EBBG FT8719 at I2C 0x38 and Tianma NT36672A at I2C 0x01, including IRQ/reset, supplies, pinctrl and 1080x2246 geometry. These checks do not validate the physical panel variant, DSI timing or runtime display.
- [x] New `test_gpu_display_split.py` source invariants passed as part of CI #182. The combined kernel link includes KGSL and DRM MSM symbols; this is link evidence, not proof of safe runtime GPU-node ownership or Android GPU HAL compatibility.
- [ ] Boot image/DTBO/AVB reconstruction and recovery ZIP remain incomplete. Do not flash the CI artifact's Image.gz directly.
- [ ] Physical boot test remains outstanding: POCO splash → Android bootanimation → launcher/homescreen. No claim of successful boot is made until this is tested on the device.
- [ ] Remaining release blockers: validate DRM MSM DPU/DSI plus KGSL single-node ownership and firmware/GMU startup; verify vendor KGSL ioctl/sysfs and graphics HAL compatibility; resolve authoritative OPP/voltage/bandwidth data; confirm boot image header/ramdisk/cmdline/DTBO/AVB packaging; then perform staged on-device boot and capture logs.



## 2026-12-23 — Follow-up boot-path source audit

- [x] Rechecked the effective-config assertions in `.github/workflows/llvm-toolchain.yml`: Binder IPC/BinderFS and binder,hwbinder,vndbinder; built-in device mapper, dm-verity, ext4 and fscrypt; DRM MSM and both panel drivers; both supported touch drivers are required to remain enabled after `olddefconfig`. CI #182 passed this build path.
- [x] Rechecked experiment-branch DRM source: the optional Adreno GPU component is gated by `skip_gpu`, while MDP/DPU/DSI registration calls are independent. This supports a candidate architecture to leave display registration active while KGSL owns the legacy GPU node.
- [ ] The expected built-in parameter `msm.skip_gpu=1` has not been placed into or verified in the actual boot command line/bootconfig. Do not assume it is active.
- [ ] Device Tree source and static DTB checks do not establish which EBBG/Tianma panel overlay the bootloader selects. Exact boot image and DTBO matching is still a blocker.
- [ ] The kernel build artifact is still not a flashable boot image. The original boot/ramdisk and matching DTBO/AVB metadata have not been parsed in this workspace; no recovery ZIP should be produced from guessed layout.
- [ ] No physical 6.18 boot test exists. Final acceptance remains POCO splash → Android bootanimation → launcher/home with working display/backlight/touch, storage, Binder, GPU composition and BakaSU. A logo-only boot is failure.


## Authoritative continuation status — 2026-12-23 (supersedes stale branch notes)

- Active branch: `main` only. The current GitHub branch listing has only `main`; historical notes naming KGSL experiment branches are historical and must not be followed or recreated.
- Main kernel build #248 / run `51309852988`: SUCCESS; artifact `17653047533` contains Image.gz, both Beryllium panel DTBs, panel-specific Image.gz-dtb payloads, config, System.map and manifests. This is not a flashable boot.img.
- Independent artifact audit #1 / run `51310467807`: SUCCESS; downloaded and validated the #248 artifact, including ARM64 kernel format, DTB identity/concatenation, production config and checksums.
- Boot/AVB audit #39 / run `51311116313`: SUCCESS; source tests and optional stock-image audit steps passed. It does not certify physical boot.
- KGSL config guard: `scripts/synthink/check_beryllium_config_safety.py` and `test_beryllium_config_safety.py` now enforce production KGSL isolation until runtime acceptance. First test attempt exposed import-path error; corrected using importlib file loading. KGSL run #4 / `51311116329` passed the source/config regression stage; full compile/link is still running.
- Main LLVM build #251 / `51311116245` passed the complete source/unit test stage and BakaSU/Novatek source checks; toolchain setup/build still running at last check.
- Production config keeps KGSL disabled and DRM MSM enabled. The isolated KGSL experiment config is compile/link-only; do not flash it solely because it links.
- Outstanding: finish LLVM #251 and KGSL #4; verify subsequent artifact audit; complete safe boot.img + vbmeta AVB/ramdisk integration without inventing header/layout; finish KGSL runtime ownership, firmware/GMU/SQE/ZAP, Android KGSL ABI/GPU HAL and power/bandwidth; then staged device boot.
- Physical release acceptance is only achieved when the POCO F1 demonstrably passes POCO splash, completes Android bootanimation, resolves and foregrounds HOME, and has working display/backlight/touch, Binder, storage, GPU composition and BakaSU. No such physical 6.18 evidence is recorded yet.
- User has explicitly said no more file uploads will be supplied. Continue independent source, CI, artifact, config, and packaging-tool work; never stop those tasks because an optional file is absent from a checkout.
- ROM reference layout is Arrow-v13.1-beryllium-EXTENDED with `boot.img` and `vbmeta.img`; a separate `dtbo.img` is not a required input.
 

## 2026-12-23 update — confirmed build and KGSL results

- [x] Linux 6.18 build #251 succeeded; artifact contains kernel/DTB build outputs, not a flashable boot image.
- [x] KGSL experiment compile/link #4 succeeded; no runtime GPU/HAL acceptance is implied.
- [x] Independent artifact audit #4 succeeded.
- [x] Stock manifest validator now models Arrow's supplied boot.img + vbmeta.img package; a separate dtbo.img is optional diagnostic evidence, not a required ROM image.
- [ ] Re-run stock manifest CI and inspect results.
- [ ] AVB verification, boot packaging, runtime GPU/display and physical boot-to-HOME remain pending.
 

## 2026-12-23 — ROM image-pair correction CI results

- [x] Stock manifest gate #8 passed the updated optional-DTBO schema and regression tests.
- [x] Boot/AVB source audit #40 passed the full source and image-inspector suite.
- [ ] LLVM build #253 remains in progress; do not infer compile success yet.
- [ ] Physical boot-to-home and runtime GPU/display acceptance remain outstanding.


## Latest verified state — 2026-12-23

- [x] Main LLVM/kernel build #253 / `51313931163` SUCCESS; artifact `17654592866`, 49,169,895 bytes, SHA-256 `f1b8d8ca1a6ca16addf891dddbf79206cadd2a54f1e4c3868f8e959fee2ca265`.
- [x] Independent artifact acceptance #6 / `51314468940` SUCCESS; downloaded #253 output and verified ARM64 Image.gz, both Beryllium panel DTBs, exact panel Image.gz-dtb payloads, required config and hashes.
- [x] Stock boot evidence gate #9 / `51313931267` SUCCESS; boot.img + vbmeta.img contract passes without separate dtbo.img; flash approval remains false.
- [x] Boot/AVB audit #40 / `51313931156` SUCCESS; source/image inspector regression suite passed.
- [ ] Flashable boot image/recovery ZIP not yet produced. Preserve stock ramdisk and verify Android boot header/page size/DTB/cmdline plus vbmeta/AVB semantics before release.
- [ ] KGSL remains experiment-only: compile/link is not proof of runtime ownership, firmware/GMU/SQE/ZAP, vendor KGSL ABI or GPU HAL.
- [ ] No confirmed physical bootanimation or HOME on 6.18. Logo-only boot is failure.
- [ ] Continue on `main` only; no new branches and no separate dtbo.img upload requirement.


## Active FTS import blocker — 2026-12-25

- [x] Reproduced latest Build #414 failure on commit `7f8d97ade831ca30b3f730a4ebf3242e2771829a`: the pinned SynThink 5.4 Action #203 source archive checksum passes, but the Linux 6.18 FTS importer stops at its downstream DRM-notifier guard before toolchain installation or kernel compilation.
- [x] Updated the importer to print every exact residual downstream notifier token with source line and text instead of the previous generic error. Commit: `336198aaf97c9694b38360e4284683073c024f99`.
- [ ] The new diagnostic-triggered CI run must identify the remaining source construct. Do not remove notifier handling or weaken the guard until that exact source context is reviewed and converted to the mainline FB notifier contract.
- [ ] Build, ten DTBs, ZIP acceptance, and KGSL link checks remain blocked/skipped until the importer and FTS port checker pass.
- [ ] Packaging still violates the requested single-ZIP contract: the current workflow explicitly creates two packages (NVT and FTS). Do not mark packaging complete or flash-ready.
- [ ] No device runtime evidence proves bootanimation or HOME. Keep all artifacts TEST/not approved; restore/rollback functionality must remain absent.
