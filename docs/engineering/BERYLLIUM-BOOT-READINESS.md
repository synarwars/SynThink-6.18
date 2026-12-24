# SynThink 6.18 — Beryllium boot readiness

Updated: 2026-12-23
Target: POCO F1 / beryllium / SDM845
Active branch: `main` only

## Confirmed repository state

- [x] Repository default branch is `main`; current branch listing contains only `main`. No new branch is to be created.
- [x] The Arrow-v13.1-beryllium-EXTENDED ROM package layout shown by the user contains `boot.img` and `vbmeta.img`; it does not contain a separate `dtbo.img`.
- [x] The boot/AVB audit now treats `boot.img` and `vbmeta.img` as the stock ROM image pair. A separate DTBO file is not a required workflow input.
- [x] The kernel's DTB variants remain built from the kernel source and checked as part of the kernel build; they are not a reason to stop the source/build pipeline.
- [x] KGSL main compile/link CI run `51302352115` was previously confirmed green. This remains compile/link evidence only, not physical boot evidence.
- [x] Stock manifest gate run `51307035463` (#7) completed successfully. It validates the manifest and publishes a report; it does not certify a boot.
- [x] The only visible branch is `main`. Continue all repository changes on `main`.

## Repository and artifact inventory

- [x] Inspected the public repositories under the `synarwars` account relevant to kernel lineage: `SynThink-6.18`, `Project-SynThink-6.xx-ROM`, `SynThink-6.12`, `SynThink-5.15`, `SynThinkV1-5.4`, and `SynThinkV1-4.9`.
- [x] Inspected release listings for the six repositories above; GitHub currently returns no published Releases for them. Their build history is available through Actions artifacts instead.
- [x] Previous 6.18 project repository run `51006249883` (#102) has artifact `beryllium-linux-6.18-kernel-five-boards-ten-panel-combinations` (11,945,693 bytes; expires 2027-01-05). This is a kernel/DTB build artifact, not a ROM boot image.
- [x] Current 6.18 repository run `51307035463` (#7) uploaded the stock manifest report artifact `17652365135`.
- [ ] Import and compare the useful prior 6.18 source/config/build evidence against current `main`; do not blindly copy artifacts from older workspaces.

## CI results observed 2026-12-23

- [x] `51307035463` (#7) stock evidence manifest gate: SUCCESS.
- [ ] `51306973375` (#36) boot-chain audit: FAILED because the old workflow incorrectly required a separate `dtbo.img` and candidate image. Workflow is being corrected to use the ROM's actual `boot.img` + `vbmeta.img` layout and to keep source/build checks independent of optional binary evidence.
- [ ] `51306973254` (#247) LLVM/kernel build: IN PROGRESS at last observed poll; no final Image.gz/DTB result is claimed.
- [x] `Project-SynThink-6.xx-ROM` run `51006249883` (#102) built its five-board/ten-panel kernel/DTB artifact successfully. This is historical compile evidence, not a physical boot test.

## Work completed / pending

- [x] Main-only workflow and progress documentation policy established.
- [x] KGSL source is integrated into the current main build validation path; GPU runtime/HAL remains a separate acceptance gate.
- [x] Boot image inspector and boot-argument verifier exist in `scripts/synthink/`.
- [x] Boot/AVB workflow updated to remove the incorrect mandatory separate-DTBO dependency and recognize `boot.img` + `vbmeta.img`.
- [ ] Add/verify direct AVB descriptor and signature inspection for the supplied vbmeta image using the AVB tooling available in CI.
- [ ] Produce a recovery-flashable boot package from the actual boot image layout; preserve original ramdisk and boot header fields, and verify AVB behavior. Do not publish a guessed image.
- [ ] Finish KGSL runtime ownership, GMU/ZAP firmware loading, vendor ioctl/sysfs ABI, GPU HAL and power/interconnect checks.
- [ ] Confirm panel variant and runtime DSI/backlight/touch behavior.
- [ ] Physical acceptance: POCO splash -> Android bootanimation completes -> launcher/HOME foreground. A compile pass or splash-only boot is not acceptance.

## Non-negotiable validation rule

Do not stop source analysis, driver work, config audits, unit tests, kernel compilation, DTB generation, packaging-tool development, or artifact comparisons because an optional binary is absent from one checkout. Continue independent work and report exactly which evidence has or has not been verified. Do not request another upload from the user. Never claim physical boot success without device evidence of bootanimation and HOME.


## 2026-12-23 — Independent kernel artifact acceptance gate

- [x] Rechecked LLVM/kernel build run `51306973254` (#247): all 12 job steps completed successfully, including LLVM 23.1.8 setup, ARM64 configuration, Image.gz/DTB compilation, panel-specific Image.gz-dtb assembly and artifact upload.
- [x] Artifact `17652302688` was uploaded (49,172,881 bytes; SHA-256 `c48fb14f09d5fc95b5a5d4d62f2c7e00b0e4bbf5b70d6a42f496aba25f1d21ed`). It is build output, not a flashable boot.img.
- [x] Boot/AVB audit run `51308695090` (#37) completed successfully after removing the incorrect separate-DTBO dependency. This verifies source tests and audit workflow operation; it does not verify actual stock image bytes if those images are not in the checkout.
- [x] Added `.github/workflows/beryllium-artifact-acceptance.yml`: it automatically downloads artifacts from successful main LLVM builds and independently checks arm64 Image.gz magic, both panel DTBs, exact Image.gz-dtb concatenation, BakaSU Manual Hook and DRM/panel/touch config, and SHA-256 inventory.
- [x] Added the artifact-acceptance workflow to LLVM build path triggers so changing this gate reruns the full main kernel build and then the independent artifact audit.
- [ ] The new full build and its dependent artifact audit are queued by the latest main commits; verify both actual run results before marking them passed.
- [ ] A successful artifact audit still does not create or validate Android boot.img/ramdisk/AVB packaging. The artifact explicitly remains non-flashable.
- [ ] Continue source-level KGSL/DRM firmware, ownership, vendor ABI and display checks; physical bootanimation and HOME acceptance remain unverified.

## Acceptance boundary

The pipeline now validates the built kernel payload independently after the main build. It does not claim a physical boot. Keep the release gate closed until the candidate is packed against the Arrow 13.1 Beryllium boot image format, AVB behavior is accounted for, and the device demonstrably reaches completed Android bootanimation and launcher/HOME. Do not require a separate dtbo.img when the user's ROM package does not contain one. Do not stop independent source/build/test work because an optional image is absent from a checkout.
 
## 2026-12-23 — Build #248 and independent artifact audit completed

- [x] LLVM/kernel build #248, run `51309852988`, completed SUCCESS on `main`; all 13 job steps passed, including source/unit tests, removal of preinstalled LLVM, LLVM 23.1.8 install, ARM64 configuration, Image.gz + both panel DTBs, panel-specific Image.gz-dtb assembly, manifest verification and artifact upload.
- [x] Build artifact `17653047533` uploaded: 49,171,865 bytes, SHA-256 `cba2cd6d80b7f881516698be119e4d28cd564f92c815bc6c9544dfe31fa33276`. This is a kernel/DTB artifact, not a flashable boot.img.
- [x] Independent artifact acceptance #1, run `51310467807`, completed SUCCESS; all six job steps passed, including download from build #248 and validation of ARM64 Image.gz, exact EBBG/Tianma Image.gz-dtb concatenation, panel DTBs, required BakaSU/DRM/panel/touch config and SHA-256.
- [x] Added production-vs-experiment config guard: production keeps KGSL disabled until runtime GPU ownership/firmware/vendor-HAL acceptance, while the isolated KGSL config remains compile/link-only. The guard also requires Android Binder/storage, DRM MSM, BakaSU Manual Hook and KALLSYMS_ALL in production config.
- [x] Added regression tests for unsafe production KGSL enablement, missing KGSL upstream experiment config and missing BakaSU Manual Hook.
- [ ] New main LLVM build and KGSL compile/link workflow are triggered by the config-guard changes; inspect their final outcomes before marking passed.
- [ ] Boot.img repackaging/AVB acceptance remains incomplete. Do not rename Image.gz-dtb to boot.img or flash it directly.
- [ ] KGSL runtime single-owner binding, firmware/GMU/SQE/ZAP, Android vendor ioctl/sysfs and GPU HAL remain unverified.
- [ ] Physical acceptance remains unverified: POCO splash -> completed Android bootanimation -> resolved HOME component in foreground, with active display and touchscreen.

## Release-safety decision

The production config must not enable the KGSL experiment merely because compile/link succeeds. Keep the known-good 4.9 rollback route intact. Do not publish a flashable recovery ZIP until boot image layout, ramdisk preservation, AVB handling, DTB selection and kernel command line are verified. The ROM's supplied image pair is boot.img + vbmeta.img; no separate dtbo.img is a mandatory input.


## CI follow-up — config guard test correction — 2026-12-23

- [x] Boot/AVB audit #39 (run `51311116313`) passed all steps, including pinned submodule preparation and the full source/image-inspector unittest discovery.
- [x] The first KGSL config-guard attempt #3 (run `51310954789`) exposed a Python unittest import-path issue in the new test module; no kernel compile was attempted in that failed run.
- [x] Corrected the test to load the checker by its file path using `importlib.util`, consistent with other repository tests. This is a test harness correction, not a relaxation of the safety assertions.
- [x] KGSL config-guard rerun #4 (run `51311116329`) passed checkout, pinned KGSL revision validation, GPU/display tests and all four new production-vs-experiment config tests. LLVM installation/build is still running.
- [x] Main LLVM build #251 (run `51311116245`) passed checkout and the complete `scripts/synthink/test_*.py` discovery plus BakaSU and Novatek source checks. Toolchain install and kernel compilation are still running.
- [ ] Do not mark #251 or KGSL #4 as complete until the full build/link and artifact upload steps pass.
- [ ] Independent artifact acceptance will run after a successful LLVM build. Physical boot-to-home remains unverified.

## Current authoritative branch policy

Only `main` is active. Older references in historical entries to `kgsl-port-experiment` and `kgsl-port-v2` describe past work only and are not instructions to recreate or use those branches.


## 2026-12-23 — Correct ROM image-pair evidence contract

- [x] Rechecked main build #251 / run `51311116245`: all 13 steps SUCCESS; artifact `17652273509` uploaded (49,173,225 bytes; SHA-256 `82d3393a2b77a7c00e86112b1eeed7f8a2964983c0b042701943a516e6c02814`).
- [x] Rechecked KGSL compile/link #4 / run `51311116329`: all 10 steps SUCCESS; artifact `17653937543` uploaded (18,075,856 bytes; SHA-256 `c88015d6b353d26ecd2addf6f701c89647f346baf61dccc0ec7747e0c1ffbc14`). This is experiment compile/link evidence only.
- [x] Rechecked independent artifact audit #4 / run `51311768460`: all 7 steps SUCCESS.
- [x] Corrected `verify_stock_evidence_manifest.py`: stock evidence requires `boot.img` and `vbmeta.img`; separate `dtbo.img` metadata is optional and diagnostic-only.
- [x] Added regression test proving a ROM package with only boot + vbmeta passes manifest schema validation without approving a flash.
- [ ] Stock evidence manifest CI rerun after this correction is pending.
- [ ] AVB signature/descriptor verification, safe boot repackaging and physical bootanimation/HOME remain incomplete.


## 2026-12-23 — Optional-DTBO manifest correction verified

- [x] Stock evidence manifest gate #8 / run `51313912273` SUCCESS: all regression tests pass, including the new boot.img + vbmeta.img-only package case; manifest validation still explicitly refuses flash approval.
- [x] Boot/AVB source audit #40 / run `51313931156` SUCCESS: pinned KGSL checkout, all source/image-inspector tests, boot/vbmeta optional-image inspection, and candidate-argument conditional all passed.
- [x] Confirmed the workflow no longer treats a separate `dtbo.img` as a required ROM package component.
- [ ] Main LLVM build #253 / run `51313931163` still running at last check; its result and dependent artifact audit are not yet recorded as passed.
- [ ] AVB cryptographic signature/descriptor validation, safe boot repackaging and physical boot-to-HOME remain incomplete.


## 2026-12-23 — Main build #253 and artifact audit #6 verified

- [x] Main LLVM/kernel build #253 / run `51313931163` completed SUCCESS. All 13 steps passed: source invariants and image-inspector tests, removal of preinstalled Clang/LLVM, official PGO LLVM installation, AArch64 compiler validation, config/ccache preparation, kernel build and artifact publication.
- [x] Build artifact `17654592866` uploaded: 49,169,895 bytes; SHA-256 `f1b8d8ca1a6ca16addf891dddbf79206cadd2a54f1e4c3868f8e959fee2ca265`. Contains build outputs; it is not a flashable boot.img or recovery ZIP.
- [x] Independent artifact acceptance #6 / run `51314468940` completed SUCCESS. All seven steps passed: exact source checkout, artifact download, ARM64 Image.gz validation, EBBG/Tianma DTB and exact panel Image.gz-dtb concatenation, required BakaSU/DRM/panel/touch config and checksum report.
- [x] Stock evidence gate #9 / run `51313931267` passed the boot.img + vbmeta.img-only manifest contract without granting flash approval.
- [x] Boot/AVB source audit #40 / run `51313931156` passed the source and inspector regression suite.
- [ ] Build #253 and artifact audit #6 prove kernel build and artifact integrity only; they do not prove bootloader acceptance, ramdisk preservation, AVB compatibility, Android init, bootanimation, SurfaceFlinger or HOME.
- [ ] Next gate: parse the stock boot.img header, page size, kernel/ramdisk/DTB layout and cmdline; preserve ramdisk; generate a candidate only after matching format; verify vbmeta/AVB metadata and rollback constraints before marking flashable.
- [ ] Keep release gate closed until device evidence confirms POCO splash -> completed bootanimation -> HOME/launcher foreground and working display/touch/GPU/BakaSU runtime.



## 2026-12-23 — AVB vbmeta structural CI added

- [x] Added `scripts/synthink/inspect_avb_vbmeta.py`: read-only parser for AVB0 header, authentication/auxiliary block lengths, hash/signature/public-key/descriptor region bounds, rollback index metadata and SHA-256.
- [x] Added `scripts/synthink/test_inspect_avb_vbmeta.py` with valid-header, bad-magic, truncated-header, declared-block-overrun and descriptor-overrun regression cases.
- [x] Extended `.github/workflows/beryllium-boot-chain-audit.yml` to run the vbmeta inspector automatically when `device-evidence/vbmeta.img` exists; no standalone `dtbo.img` is required.
- [ ] CI execution for this addition is pending; do not mark it passed until the new Actions run completes.
- [ ] This is structural validation only. Cryptographic signature verification, chained descriptors, rollback policy and bootloader acceptance remain pending; it does not authorize flashing.
- [ ] No physical evidence yet confirms POCO splash -> completed Android bootanimation -> launcher/HOME. Keep flash/release gate closed.


## 2026-12-23 — AVB audit CI failure diagnosed and corrected

- [x] Boot/AVB audit #42 / run `51314924342` failed after all 91 source tests passed. Exact failure: shell syntax error caused by a doubled line-continuation backslash before the vbmeta inspector pipe.
- [x] Corrected the workflow continuation to one backslash; workflow audit #45 / run `51315601081` was created for the corrected workflow (pending at last check).
- [x] Corrected AVB header parsing: `flags` is at byte offset 104 and `rollback_index_location` at 108; descriptor offset/size remain at 112/120. Updated the synthetic vbmeta fixture to use the correct offsets.
- [ ] Await #45 and latest source-test result before marking the AVB inspector green.
- [ ] Build #257 / run `51315564672` is in progress; do not claim its output is ready until complete.
- [ ] No stock boot.img/vbmeta.img is present at the workflow's default repository paths, so image-specific inspection and AVB signature verification remain blocked. The workflow correctly continues source tests without inventing image evidence.
- [ ] No on-device boot evidence yet: splash, completed bootanimation and HOME are not proven. Flash/release gate remains closed.


## 2026-12-23 — Candidate boot preservation gate added

- [x] Added `scripts/synthink/verify_boot_repack.py`, a read-only verifier comparing a candidate boot image with the stock image and exact selected kernel payload.
- [x] Gate requires identical header version, page size, OS version, command line, ramdisk, second stage, recovery-DTBO component and DTB component; optional expected panel DTB is byte-compared explicitly.
- [x] Added five regression tests covering safe kernel replacement, ramdisk mutation, cmdline mutation, kernel mismatch and malformed image.
- [x] Extended boot/AVB workflow dispatch inputs so a supplied stock boot + candidate boot + expected kernel can run the preservation gate. This does not create/repack a boot image or grant flash approval.
- [ ] CI execution for the new preservation gate is pending.
- [ ] No stock/candidate image triplet is available at the default repository paths; image-level comparison remains blocked until existing repo evidence is present.
- [ ] AVB signature/rollback verification, KGSL runtime and physical bootanimation-to-HOME remain open. No flash approval.


## 2026-12-23 — AVB audit green; repack gate CI queued

- [x] Corrected boot/AVB audit #45 / run `51315601081` completed SUCCESS.
- [x] Follow-up boot/AVB audit #46 / run `51315769190` completed SUCCESS on the source containing the AVB parser/test corrections.
- [x] All source/image-inspector regression tests executed by those audits passed; #42 and #43 remain historical failures caused by the shell continuation defect and are not hidden.
- [x] Added read-only candidate boot preservation verifier and tests; workflow #47 / run `51315825541` is running for the expanded workflow wiring.
- [ ] LLVM/kernel build #259 / run `51315769255` is still running at last check; no artifact result claimed yet.
- [ ] Stock `boot.img`, `vbmeta.img`, candidate boot and selected kernel are not available at the default checkout evidence paths, so image-pair and byte-preservation checks have not been performed on the user's actual ROM files.
- [ ] AVB cryptographic signature/rollback verification, KGSL runtime and actual POCO splash -> completed bootanimation -> HOME remain unverified. Flash/release gate stays closed.


## 2026-12-23 — Latest CI verification and remaining boot gates

- [x] Boot/AVB audit #47, run `51315825541`, completed SUCCESS on `main`; all seven job steps passed, including pinned KGSL source preparation, full Python regression discovery, optional stock boot/vbmeta inspection, candidate argument checks and audit artifact publication (`17653719121`, 360 bytes).
- [x] LLVM/kernel build #259, run `51315769255`, completed SUCCESS; all ten build steps passed, including preinstalled Clang/LLVM purge, LLVM 23.1.8 installation, AArch64 toolchain verification, ARM64 configuration and kernel artifact publication (`17654929343`, 49,173,176 bytes).
- [x] Runtime boot-to-HOME validator workflow trigger cleaned up: removed duplicate test path entry. The workflow still requires captured device evidence and deliberately blocks acceptance when evidence is absent.
- [ ] Independent artifact-acceptance workflow result for build #259 must be checked separately; the kernel build's own green status is not the artifact-gate result.
- [ ] The 360-byte boot/AVB report is a status artifact, not proof that real stock `boot.img`/`vbmeta.img` bytes were present or cryptographically verified. AVB signature/key-chain verification remains pending.
- [ ] No candidate Android `boot.img` has passed the stock-ramdisk/header/cmdline preservation gate; no recovery-flashable ZIP is approved.
- [ ] KGSL runtime ownership, A630v2 GMU/SQE/ZAP firmware, vendor KGSL ioctl/sysfs ABI, GPU HAL/gralloc/HWC and power/interconnect validation remain pending.
- [ ] Panel selection (EBBG vs Tianma), DSI/backlight, touch, storage/Binder and SELinux must be verified on the actual device.
- [ ] Physical acceptance remains BLOCKED until a captured POCO F1 / beryllium session running 6.18.70 proves Android bootanimation completed and the resolved HOME activity is foreground, with active display and touchscreen. A successful Actions build or POCO splash is not sufficient.

### Current decision

Keep production KGSL disabled until runtime single-owner and vendor-stack checks pass. Keep all changes on `main`; do not create branches. Continue source, build, static validation and packaging-tool work independently, but do not publish or recommend flashing a candidate until the boot-chain and runtime gates pass.


## Latest verified state — 2026-12-23 (runs #47 / #259 / artifact #12)

- [x] Boot/AVB audit #47 (`51315825541`) passed.
- [x] LLVM/kernel build #259 (`51315769255`) passed and uploaded kernel/DTB artifact `17654929343` (49,173,176 bytes; SHA-256 `c536d763af86be0bde91ba7f3cf19d883086effc2ef21c757c95afeec855cacd`). It is not a boot.img or flashable ZIP.
- [x] Artifact acceptance #12 (`51316349044`) passed static artifact checks. The report has been hardened to state `gpu_runtime_ready=false` and enumerate the unverified KGSL/firmware/vendor-HAL blockers.
- [ ] KGSL runtime: the production kernel config does not yet establish the required legacy KGSL device/ioctl/sysfs contract. GMU/SQE/ZAP firmware, GPU power/OPP/bandwidth and Arrow vendor GPU HAL remain unverified. DRM MSM support alone is insufficient.
- [ ] Device boot acceptance: no evidence currently proves POCO splash -> completed Android bootanimation -> HOME foreground on Linux 6.18.70. A passing CI build is not physical boot proof.
- [ ] No boot.img or recovery ZIP is approved for flashing. Keep the known-working 4.9.337-Chimera-V4 rollback.



## Independent artifact gate — build #259

- [x] Independent Beryllium kernel artifact acceptance run `51316349044` completed SUCCESS; all seven listed job steps passed, including download from the successful LLVM build, ARM64 Image.gz integrity, EBBG/Tianma DTB validation, exact Image.gz-dtb concatenation, required config checks and artifact publication (`17656245870`, 941 bytes).
- [ ] This artifact gate is static artifact consistency only. It does not construct or validate Android boot.img, verify vbmeta signatures, or prove physical bootanimation/HOME.
- [ ] The next runtime validator run `51316591006` and LLVM build run `51316580523` are still in progress at this update; inspect their final results before closing the current cycle.


## Preboot source gate added — 2026-12-23

- [x] Added `.github/workflows/beryllium-preboot-source-gate.yml` on `main`. It runs the full `scripts/synthink` regression suite, BakaSU Manual Hook checks, Novatek touch sequencing, shell collector syntax and production-vs-experiment KGSL configuration guard.
- [x] The workflow publishes a separate preboot readiness report and explicitly keeps `flash_approval=false`, `bootanimation_verified=false` and `home_verified=false` until actual device evidence exists.
- [ ] Production GPU mismatch remains an open engineering gate: production config keeps KGSL disabled, while runtime acceptance requires a bound KGSL device/sysfs node plus DRM display. Do not mark GPU/HOME readiness or enable KGSL in production without resolving firmware, vendor ABI, GPU HAL and single-owner validation.
- [ ] Actual stock/candidate boot image byte-preservation, vbmeta trust verification, recovery package validation and physical boot-to-HOME remain pending.


## Preboot source readiness run #1 — final result

- [x] Run #1 (51318165780) completed SUCCESS on main; full source regression suite, production/experiment config boundary, BakaSU Manual Hook checks, Novatek power/reset/IRQ sequence, and read-only collector shell syntax all passed.
- [x] Report artifact 17657220179 published (756 bytes). It deliberately records bootanimation_verified=false, home_verified=false, and flash_approval=false.
- [ ] This success is a source-preflight result only. It does not validate the actual Arrow boot image/vbmeta, KGSL runtime/HAL, or physical boot.
- [ ] Production KGSL remains disabled while runtime acceptance requires KGSL node/sysfs binding. Resolve the downstream firmware/vendor ABI/GPU HAL and single-owner issue before changing production GPU policy.
- [ ] POCO splash -> completed bootanimation -> HOME is still not verified on-device.


## KGSL experiment CI #5 — 2026-12-23

- [x] Extended the isolated KGSL compile/link workflow to run the compiled EBBG and Tianma DTBs through the same Beryllium panel/touch wiring validator used by the production LLVM build.
- [ ] KGSL experiment run #5 (51318412273) is queued. It remains compile/link-only and must not be treated as a production/flash candidate.
- [ ] Even if #5 passes, runtime ownership, GMU/SQE/ZAP firmware, Arrow vendor KGSL ABI/GPU HAL, GPU power/OPP/bandwidth, bootanimation and HOME remain unverified.


## Non-KGSL boot audit — UFS first-stage blocker fixed in config

- [x] Audited the inherited ARM64 defconfig for drivers needed before Android first-stage init. Found `CONFIG_SCSI_UFS_QCOM=m` in upstream defconfig, while Beryllium's system storage is UFS. A module-only Qualcomm UFS host driver is a boot-critical risk because the kernel may not enumerate storage before init needs the system partitions.
- [x] Overrode `CONFIG_SCSI_UFS_QCOM=y` in `arch/arm64/configs/synthink_beryllium.config`; also explicitly keep `SCSI_UFSHCD` and `SCSI_UFSHCD_PLATFORM` built-in.
- [x] Added `scripts/synthink/check_beryllium_boot_config.py` plus regression tests. The check validates the final merged `out/.config`, not just the fragment: UFS, DM/verity, ext4/fscrypt, Binder, devtmpfs, Qualcomm serial console, SDM845 pinctrl, RPMh/power domains, SPMI regulators, SMMU, SELinux, DRM display and both touch drivers must be built-in.
- [x] Wired this fail-closed check into the LLVM build immediately after `olddefconfig`. A future regression that turns UFS back into a module will stop the build.
- [ ] LLVM build #265 and preboot source gate #5 are queued/pending for the updated UFS gate. Confirm their final conclusions before marking this config fix CI-validated.
- [ ] Still open outside KGSL: compare compiled reserved-memory/bootloader handoff and DT identity against actual Arrow boot evidence; validate DSI panel timing/backlight/reset and touchscreen IRQ at runtime; confirm UFS enumeration and first-stage mounts; validate initramfs/boot header/cmdline and AVB; confirm Binder/SELinux/services reach launcher.
- [ ] No physical POCO 6.18.70 session has yet proved logo -> completed bootanimation -> HOME. No flash approval.


## Boot-critical config CI regression and rerun — 2026-12-23

- [x] The first broad boot-chain regression run #48 (51319236528) caught a defect in the newly added test fixture (the fixture used human-readable descriptions as config values). The production checker was not the failing code.
- [x] Corrected the test fixture in commit 4244e43444cf200a0823bcd71e84dcac4ae99514 so it now generates valid final .config entries, including the quoted Binder devices value.
- [ ] Reruns on the corrected commit: preboot source gate #6 (51319418861), LLVM build #266 (51319418809), and boot/AVB regression #49 (51319418763) are queued; record final results after completion.
- [ ] Qualcomm UFS is now explicitly built-in in the Beryllium fragment; only a successful final merged-config check in LLVM build #266 will confirm the override survived olddefconfig.



## Latest boot audit and F2FS correction — 2026-12-23

- [x] LLVM/kernel build #266 (run `51319418809`) completed SUCCESS; all 13 steps passed, including the fail-closed check against final `out/.config`. The build artifact is kernel/DTB output only, not a boot.img or recovery ZIP.
- [x] Preboot source gate #6 (run `51319418861`) completed SUCCESS; all source regressions, BakaSU hook, Novatek sequence, collector syntax and production/experiment separation passed.
- [x] Boot/AVB audit #49 (run `51319418763`) completed SUCCESS; all eight job steps passed. Its audit artifact is only 360 bytes and does not represent real stock boot/vbmeta cryptographic verification.
- [x] Artifact acceptance #19 (run `51321911702`) completed SUCCESS. It validates the kernel build artifact, not an Android boot image or physical boot.
- [x] Rechecked the user's previously supplied Arrow fstab details from prior device diagnostics: userdata supports ext4/F2FS; system, vendor and system_ext are physical ext4 partitions with first_stage_mount; no super/logical partitions; no fileencryption, metadata_encryption or inlinecrypt mount flags were present.
- [x] Found F2FS was not explicitly enabled in the inherited defconfig even though the ROM fstab advertises it as a userdata filesystem option. Updated `synthink_beryllium.config` to enable `CONFIG_F2FS_FS=y` and `CONFIG_F2FS_FS_SECURITY=y`.
- [x] Expanded the boot config gate to require procfs, sysfs, tmpfs, F2FS and F2FS SELinux labels in addition to UFS, DM/verity, ext4/fscrypt, Binder IPC/BinderFS/device nodes, console, SDM845 power/pinctrl, SELinux, DRM, panels and touch.
- [ ] New CI after the F2FS/early-filesystem change must complete successfully before marking the updated merged config green.
- [ ] No stock boot.img/vbmeta binary is present in the repository evidence paths, so header/ramdisk preservation and AVB cryptographic verification cannot be performed on the actual Arrow image here.
- [ ] No physical 6.18.70 device capture proves UFS enumeration, first-stage mounts, display/touch, completed bootanimation or HOME. KGSL/vendor GPU HAL compatibility also remains unverified.
- [ ] Do not create or publish a flashable ZIP from Image.gz-dtb alone. No boot.img repackaging, AVB verification, runtime acceptance or boot-to-HOME proof has passed; flash approval remains false.



## DTB bootloader identity comparison still open — 2026-12-23

- [x] Confirmed the current source DTBs declare `qcom,board-id = <69 0>` and `qcom,msm-id = <QCOM_ID_SDM845 0x20001>` (compiled CI expects decimal `69 0` and `321 131073`).
- [x] Prior known-good Beryllium/Arrow DTB diagnostics recorded different raw values: board-id `1157627904 0` and msm-id `1090584576 16777728`.
- [ ] The existing DTB CI only validates the source's self-declared IDs and compatible strings; it does not prove those IDs are accepted by this device's Qualcomm bootloader. The different raw encodings need a proper format-aware comparison before any boot image is approved.
- [ ] Do not blindly rewrite the IDs based only on decimal values: establish whether these are legacy downstream bootloader IDs versus upstream qcom ID bindings, and verify the actual selected DTB path/layout. Until resolved, bootloader DTB selection remains a release blocker.


## 2026-12-23 — Latest main CI and DTB identity gate

- [x] LLVM/kernel build #268 (run `51323352199`) completed SUCCESS on `main`; all 13 job steps passed, including the final merged boot-critical configuration check after `olddefconfig`, kernel/DTB compilation and artifact publication (`17659606687`, 49,897,930 bytes).
- [x] Preboot source readiness #8 (run `51323352231`) completed SUCCESS; all source regression tests, BakaSU/Novatek checks, production-vs-experiment boundary and readiness report publication passed.
- [x] Independent kernel artifact acceptance #21 (run `51326518229`) completed SUCCESS; all seven steps passed, including artifact download, ARM64 Image.gz validation, EBBG/Tianma DTB integrity and exact Image.gz-dtb concatenation.
- [x] Added `scripts/synthink/audit_beryllium_dtb_identity.py` and regression tests to compare compiled Tianma DTB root `qcom,board-id` and `qcom,msm-id` against the DTB embedded in the known-good stock boot image. The audit deliberately does not assume upstream and legacy decimal encodings are interchangeable.
- [x] Added `.github/workflows/beryllium-dtb-identity-audit.yml`, triggered after successful main LLVM builds. It downloads the exact build artifact and publishes a separate identity report.
- [ ] The known-good stock boot image is not present at `device-evidence/boot-known-good.img` in the current repository checkout; the new workflow will report `BLOCKED_REFERENCE_MISSING` until an already-available repository copy exists. No additional upload is requested.
- [ ] The observed legacy stock identity (`1157627904 0`, `1090584576 16777728`) still differs from current upstream-style DTB IDs (`69 0`, `321 131073`). Do not approve a boot image until the actual binary comparison resolves this.
- [ ] No stock boot/vbmeta pair was available for cryptographic AVB verification or candidate boot repack preservation. No recovery ZIP/flash approval.
- [ ] Physical POCO F1 acceptance remains unverified: splash -> completed bootanimation -> foreground HOME with display, touch and GPU runtime active. A green source/build/artifact gate is not a handset boot test.


## Stock DTB evidence reconciliation and audit correction — 2026-12-23

- [x] Inspected the checked-in stock boot-chain manifest: stock boot header is v1, page size 4096, with kernel and ramdisk sizes recorded. A v1 header has no dedicated DTB component field; the previous workflow's assumption that a DTB could be extracted from this boot image was too strong.
- [x] Added the previously recorded raw device DTB identity to `device-evidence/stock-boot-chain-manifest.json`: board-id `1157627904 0`; msm-id `1090584576 16777728`. The manifest labels these as prior device diagnostics, not as values extracted from its boot.img.
- [x] Corrected the DTB audit to use a declared DTB component only when present, otherwise compare against the separately labelled recorded device identity. It reports the evidence source and never reports flash approval.
- [x] Updated the DTB identity workflow to check out current audit code/manifest on main while downloading DTBs from the exact successful build run.
- [ ] The built DTB currently declares board-id `69 0` and msm-id `321 131073`, which do not exactly match the recorded legacy values. The new audit should surface this as a failing identity comparison; do not silently normalize or rewrite either encoding.
- [ ] There is also a boot-image fingerprint discrepancy in the records: prior supplied-image notes record SHA256 prefix `535ff601dc3c...`, while the checked-in manifest lists `daeabf584cbb...`. They must not be treated as the same image until independently reconciled. No binary is available in the current repository checkout to resolve this.
- [ ] DTBO dump is recorded as all-zero/structurally invalid; bootloader DTBO selection remains unknown.
- [ ] AVB signature verification, candidate boot repack, GPU/HAL runtime, and physical logo -> bootanimation -> HOME remain unverified. Flash approval remains false.


## Compiled DTB binary inspection — build #270 artifact

- [x] Downloaded and inspected the exact LLVM build #270 artifact (`17659606687`); the artifact acceptance workflow #23 also passed.
- [x] Independently parsed the compiled Tianma DTB FDT root properties from the artifact: `qcom,board-id = [69, 0]`; `qcom,msm-id = [321, 131073]`.
- [x] Compared these exact compiled values with the recorded prior device diagnostics: board-id `[1157627904, 0]`; msm-id `[1090584576, 16777728]`. Both root properties differ.
- [ ] Resolve the legacy-vs-upstream ID encoding and actual Qualcomm bootloader DTB matching semantics before selecting or packaging this DTB. Do not treat matching model/compatible strings or panel DTB compilation as proof of bootloader selection.
- [ ] Build #270's initial DTB audit report was `BLOCKED_REFERENCE_MISSING`; it did not compare IDs. The corrected workflow now uses the separately labelled recorded identity manifest; await its next run after a successful LLVM build.


## DTB audit workflow correction — 2026-12-23

The dependent identity audit workflow previously checked out the manifest but did not pass it to the audit script. Run #4 therefore published `BLOCKED_REFERENCE_MISSING`, despite workflow-level SUCCESS. That result is not evidence of identity compatibility. The workflow is now corrected to pass `--reference-manifest device-evidence/stock-boot-chain-manifest.json` and no longer allows a missing-reference result to exit successfully. The next successful kernel build should trigger a fail-closed comparison.

Current known mismatch remains:
- Recorded device diagnostics: board-id `1157627904 0`; msm-id `1090584576 16777728`.
- Compiled Tianma DTB from build #270: board-id `69 0`; msm-id `321 131073`.

No ID normalization or flashable packaging is permitted until the bootloader's DTB selection semantics and exact selected DTB path are established. Root-ID comparison alone also cannot establish display initialization or boot-to-HOME.

**Boot acceptance remains NOT PASSED:** no verified candidate boot image, no usable DTBO evidence, no AVB signature verification, no physical bootanimation capture, and no HOME foreground capture. Build/artifact CI success is not a handset boot test.


## Build #273 identity result and dual-panel gate — 2026-12-23

Build #273 and its artifact acceptance passed, but the corrected stock-device DTB identity audit **FAILED** with a real comparison:
- Recorded device diagnostic `qcom,board-id`: `1157627904 0`; compiled Tianma: `69 0`.
- Recorded device diagnostic `qcom,msm-id`: `1090584576 16777728`; compiled Tianma: `321 131073`.

This is a genuine unresolved mismatch, not a missing-reference condition. The audit is being expanded to compare both EBBG and Tianma variants from the exact same successful build artifact. Both inherit the common Beryllium DTS identity; neither is approved for boot-image packaging until the encoding/selection behavior is proven. No guessed numeric conversion or blanket DTB property edit is acceptable.

The kernel and DTB compile successfully, but compilation does not establish that the bootloader selected the intended DTB. There is still no validated boot.img + usable dtbo/vbmeta chain, no verified candidate repack, and no physical boot-to-HOME evidence. In particular, splash/logo visibility is not sufficient: acceptance requires completed Android bootanimation and foreground HOME, with display, touch and GPU functioning. **Flash approval remains false.**


## Runtime boot-to-HOME acceptance gate — 2026-12-23

A dedicated workflow `.github/workflows/beryllium-runtime-boot-to-home.yml` now validates actual captured device evidence, not build-time proxies. It requires all ten runtime captures and checks:
- Device codename `beryllium` and running kernel `6.18.70`.
- Android `sys.boot_completed=1`, SurfaceFlinger running, and bootanim stopped.
- BootAnimation completion evidence in logcat.
- Resolved HOME component equals the resumed foreground activity.
- SurfaceFlinger reports an active display; input evidence identifies the touchscreen.
- GPU evidence includes the required device node, sysfs node, bound KGSL driver and DRM card; fatal kernel diagnostics reject acceptance.

If `device-evidence/runtime/` is absent, the workflow reports BLOCKED and fails rather than inferring success. Existing tests cover positive boot-to-HOME evidence and negative cases including incomplete animation, wrong foreground activity, inactive display, missing touch and fatal kernel errors.

The workflow has been connected to the preboot source gate. Its existence does not mean the phone has booted: there are currently no captured runtime files in the repository. The actual POCO F1 must still be proven to pass the POCO splash, finish bootanimation and reach foreground HOME. No flash approval is granted by this gate or by kernel build success.


## 2026-12-23 — Latest DTB/runtime gate follow-up

- [x] LLVM build #276 (51332029961) completed SUCCESS and published the kernel/DTB artifact.
- [x] Independent artifact acceptance #29 (51332557824) completed SUCCESS for the exact #276 artifact: ARM64 Image.gz, EBBG/Tianma DTBs and combined Image.gz-dtb payload structure.
- [x] Dual-panel stock identity audit #8 (51332557613) completed and reported REVIEW_BYTE_ORDER for both EBBG and Tianma. Both variants exactly match the recorded device diagnostic values after 32-bit byte swapping. This is diagnostic evidence only; the original diagnostic collection format is not preserved, so this is not an identity PASS and does not approve flashing.
- [x] Preboot source gate #20 (51332841183) completed SUCCESS with the corrected runtime tests and production/experiment config boundary.
- [x] Runtime validator corrected: boot-to-HOME checks no longer require KGSL or msm.skip_gpu=1. This avoids coupling basic boot/display/HOME acceptance to the separate production KGSL bring-up. The boot-to-HOME gate still requires Android boot-complete, BootAnimation completion, resolved foreground HOME, active SurfaceFlinger display, touchscreen evidence and no fatal kernel diagnostics.
- [x] Consolidated collector syntax and collector regression tests into .github/workflows/beryllium-runtime-boot-to-home.yml; removed duplicate legacy runtime workflow.
- [ ] LLVM build #278 (51332779452) remains IN PROGRESS at last poll; official LLVM toolchain download is underway after successful source tests, compiler purge and dependency installation.
- [x] Preboot gate #21 (51332997627) completed SUCCESS; full source regression, production/experiment config boundary, BakaSU/touch checks and collector syntax passed.
- [ ] Runtime boot-to-HOME #6 (51332997513) passed collector/parser regression tests but has no real device evidence directory. The physical acceptance step therefore remains BLOCKED; this is not evidence of either a successful or failed handset boot.
- [ ] Confirm original device DTB diagnostic command/byte format; verify actual bootloader DTB and overlay selection; reconcile stock boot SHA discrepancy and invalid all-zero DTBO capture.
- [ ] Complete actual AVB signature/trust/rollback verification and byte-preserving boot image repack.
- [ ] Complete KGSL/vendor GPU runtime integration as its own release gate.
- [ ] Obtain real handset proof of POCO splash -> completed Android bootanimation -> foreground HOME with display and touch active.
- [ ] No boot.img or flashable recovery ZIP is approved. No physical boot-to-HOME success is claimed.

CI build and artifact acceptance are necessary but do not replace real-device boot acceptance.


## 2026-12-23 — NVT/FTS ZIP build #28 diagnosis and correction

- [x] LLVM toolchain workflow #313 (run 51342468466) completed SUCCESS: source checks, compiler purge/install, AArch64 toolchain validation, kernel config preparation and artifact publication passed.
- [x] Preboot source gate #29 (run 51342468523) completed SUCCESS: source regression, production/experiment config boundary, BakaSU/touch checks and collector checks passed.
- [ ] NVT/FTS ZIP workflow #28 (run 51342468503) failed in both matrix jobs at the combined kernel/DTB build step. The kernel linked and `Image.gz` was generated; the diagnostic artifacts contained the merged config and Image.gz but did not contain the requested Beryllium DTB. The selected DTB validation and packaging steps were skipped.
- [x] Confirmed both Beryllium DTB targets are listed in `arch/arm64/boot/dts/qcom/Makefile` and both DTS source files exist on main.
- [x] Corrected `.github/workflows/beryllium-recovery-zips.yml` to build the exact matrix-selected DTB target explicitly instead of relying on the aggregate `dtbs` target. Added fail-closed diagnostics for `CONFIG_ARCH_QCOM` and any generated Beryllium DTB files.
- [ ] Rerun NVT/FTS ZIP workflow after this correction; verify both exact DTBs, panel/touch compatibles and I2C addresses, combined Image.gz-dtb payloads, AnyKernel3 ZIP integrity and uploaded artifacts.
- [ ] Physical boot acceptance remains NOT PASSED: no verified boot.img/vbmeta/AVB chain and no real-device evidence for completed bootanimation and foreground HOME. Do not flash based on this CI correction alone.

Note on run numbers: the preboot-source gate runs #20 and #21 are recorded above as SUCCESS; the failed dual-panel ZIP workflow in the latest commit is run #28. If another workflow's #20/#21 is intended, identify it by its workflow name rather than reusing the run number alone.


## 2026-12-23 — NVT/FTS ZIP build #29 follow-up

- [x] Inspected NVT job logs from run 51361596647. Source checks, config merge, LLVM install, kernel build step setup, and boot-safety regression tests passed up to the DTB command.
- [x] Root cause confirmed: the explicit target was passed as `arch/arm64/boot/dts/qcom/<board>.dtb` to the top-level make. Kbuild prepended the DTS root again and failed with `No rule to make target 'arch/arm64/boot/dts/arch/arm64/boot/dts/qcom/...'`.
- [x] Corrected workflow in commit `4597b5f`: build `Image.gz` separately, then invoke make with `-C arch/arm64/boot/dts` and the relative target `qcom/<board>.dtb`; validate the actual output under `out/arch/arm64/boot/dts/qcom/`.
- [ ] Confirm FTS job conclusion from run 51361596647; it was still running when the NVT failure was diagnosed.
- [ ] Validate both selected DTBs, touch-panel compatibles, generated Image.gz-dtb payloads, AnyKernel3 ZIP contents and checksums on the next run.
- [ ] Physical boot remains unverified. Do not claim no POCO-logo hang until the exact boot image/DTB/AVB chain has been flashed and logs or user confirmation show bootanimation and HOME.


## 2026-12-23 — CI build-time optimization

- [x] Added a version-pinned LLVM 23.1.8 archive cache so matrix jobs and later runs do not repeatedly download the same large compiler archive.
- [x] Changed ccache restore fallbacks to permit reuse of prior NVT/FTS object-cache entries across panel variants; the exact per-variant primary cache keys remain isolated.
- [ ] Measure the next NVT/FTS Actions run before claiming a runtime reduction. The first run after this change may still be slow while the shared cache is populated.
- [ ] Current NVT/FTS build #30 has not completed both variants; one job has failed during the kernel/DTB build step and the other was still running at last poll. Failure log retrieval returned a GitHub artifact-storage 404, so do not infer the precise failure cause.
- [ ] Keep the physical boot gate unchanged: CI compilation and ZIP creation are not evidence of bootanimation or HOME.


## 2026-12-23 — Beryllium DT root-compatible correction

- [x] Compared current Tianma/EBBG DTS against the upstream Beryllium compatible-binding correction: each variant must list its panel-specific compatible first, then `xiaomi,beryllium`, then `qcom,sdm845`.
- [x] Corrected both root compatible lists; the prior DTS omitted the generic Beryllium fallback, which can break consumers that match the generic device string.
- [x] Extended the NVT/FTS CI DTB validation to require the correct panel-specific root compatible plus both generic fallbacks.
- [ ] Validate the correction in the next completed NVT/FTS run; no physical boot claim is made.

## 2026-12-23 — Correct single-DTB Kbuild invocation

- [x] Retrieved the complete failed NVT and FTS job logs from run `51362009380`.
- [x] Confirmed both variants successfully produced `out/arch/arm64/boot/Image.gz`; both then failed because the workflow invoked the DTB target from inside `arch/arm64/boot/dts` as `qcom/<name>.dtb`, which this tree's Kbuild did not expose as a standalone target.
- [x] Fixed `.github/workflows/beryllium-recovery-zips.yml` to invoke the canonical top-level target `arch/arm64/boot/dts/qcom/<name>.dtb` while retaining the isolated NVT/FTS config and post-build FDT compatibility/address checks. Fix commit: `eb68778e8e79fd0157091fb2a7cc89c0da9604e2`.
- [ ] Verify the new main workflow run reaches DTB generation, FDT checks, Image.gz-dtb assembly and ZIP packaging for both panel variants.
- [ ] Measure actual ccache hit rate and total build duration after the archive/cache changes; do not claim a speedup until the new run completes.
- [ ] A CI artifact is not proof of boot. Keep physical acceptance open until the device passes POCO splash, completes Android bootanimation and reaches HOME.

## 2026-12-23 — Prevent stale CI queue buildup

- [x] Updated the panel ZIP workflow concurrency policy so a newer commit on the same ref cancels a superseded in-progress build instead of waiting behind it. This prevents obsolete full kernel builds from consuming runner time after a fix is pushed.
- [x] Kept NVT and FTS matrix jobs parallel and independent; the change does not merge their configs or artifacts.
- [ ] Verify the next run starts on the latest `main` revision and that the top-level DTB target succeeds.
- [ ] Compare elapsed time and ccache statistics against the previous 30+ minute runs before recording a measured speed improvement.

## 2026-12-23 — Correct Kbuild individual-DTB pattern target

- [x] Inspected the kernel top-level Makefile DTB pattern rule: `%.dtb` itself prepends `arch/arm64/boot/dts/` before delegating to the DTB tree.
- [x] Confirmed CI #36 FTS failure: `Image.gz` built successfully, but passing `arch/arm64/boot/dts/qcom/<board>.dtb` duplicated the source-tree prefix under `O=out` and produced a nonexistent nested target.
- [x] Corrected the workflow to pass only `qcom/<board>.dtb` to the top-level pattern rule. Output validation still checks the expected `out/arch/arm64/boot/dts/qcom/<board>.dtb`. Commit: `00c3f8e441586196ec5322ec079d7d6f7b73bb53`.
- [ ] Verify the new CI build compiles both selected DTBs, validates root and touch-node properties, creates `Image.gz-dtb`, packages ZIPs and uploads artifacts.
- [ ] Measure build elapsed time and ccache hit rate after both panel jobs complete.
- [ ] Physical boot acceptance remains pending: POCO splash must progress to bootanimation completion and HOME; CI alone cannot establish this.

## 2026-12-23 — Fail-closed DTB identity gate before ZIP packaging

- [x] Reconfirmed the current candidate DTS identity is `board-id = <69 0>` and `msm-id = <QCOM_ID_SDM845 0x20001>`; the recorded device diagnostics match only after 32-bit byte swapping.
- [x] The audit tool explicitly classifies that condition as `REVIEW_BYTE_ORDER`, not PASS. The manifest states the original diagnostic collection method is unknown. No numeric DTB ID changes are justified by this evidence.
- [x] Added the same stock-device identity audit to the NVT/FTS recovery ZIP workflow before payload assembly and packaging. A REVIEW/FAIL result now stops the job before a flashable ZIP can be produced; the report is retained in build diagnostics. Commit: `007d5a50e34d830dd23db575f135c3109d3fb8bd`.
- [ ] Resolve the source/endianness of the original device diagnostic values and obtain authoritative bootloader DTB selection evidence. Only an exact, explained identity PASS may unblock ZIP packaging.
- [ ] Complete stock boot/DTBO/vendor_boot inventory, AVB signature/trust verification and byte-preserving boot-image repack. The manifest currently records an unusable all-zero DTBO capture and unverified AVB signature.
- [ ] Run the new workflow on both panels; expect a fail-closed identity block until the reference evidence is resolved. This is intentional protection, not a kernel compilation failure.
- [ ] Real POCO F1 evidence must still show splash -> completed bootanimation -> foreground HOME, with active display and touchscreen. No boot or flash approval is claimed.

### Latest CI state — run #38

- [x] Run #37 (source revision before the fail-closed identity gate) was superseded; NVT was cancelled after setup/config checks and FTS was still active when superseded. It is not a passing build.
- [ ] Run #38 (workflow run `51377925370`) is testing the corrected individual-DTB Kbuild target and the new pre-package identity gate. NVT has started; FTS is queued at the latest poll.
- [ ] No DTB, combined payload, ZIP, or physical boot result is accepted until this run reports its exact step conclusions.


## 2026-12-23 — Diagnose CI run #38 and remove brittle release-string check

- [x] Retrieved both complete job logs for run `51377925370` (NVT job `158739902393`, FTS job `158739902917`). Both variants compiled `Image.gz` and successfully generated their selected Beryllium DTB; the corrected Kbuild target is now working.
- [x] Confirmed both jobs failed inside the combined build step after DTB generation, before touchscreen-node validation, identity audit, Image.gz-dtb assembly and ZIP packaging. The failing command was a silent exact-string assertion requiring `kernelrelease == 6.18.70-SynThink`; it did not print the actual value, making the failure opaque.
- [x] Changed the workflow to print the actual `kernelrelease` and validate the required kernel base version `6.18.70` while permitting a legitimate local-version suffix. Workflow fix commit: `5757183800b5044c86343a00ef44cc0e0b660adb`.
- [ ] Confirm the next run's printed kernelrelease and ensure both panel jobs pass the combined build step.
- [ ] The DTB identity audit remains fail-closed. Do not bypass it: the known-good boot image is absent and the manifest's recorded IDs only match after byte swapping with unknown diagnostic provenance. Resolve reference identity before packaging a flashable ZIP.
- [ ] No physical device boot has been established. Require POCO splash -> bootanimation -> HOME evidence before declaring boot success.


## 2026-12-23 — Single-panel-first decision

- [x] Stop building two Beryllium panel variants in parallel. The current device evidence identifies the working ROM panel as Tianma / Novatek NT36672A, so CI now builds only the NVT/Tianma target first.
- [x] FTS / EBBG / FT8719 is deferred. Do not add the second variant until the single NVT path has passed build, DTB validation, boot-chain verification and physical boot-to-HOME acceptance.
- [x] Preserve the existing workflow concurrency group so the new single-panel run supersedes the prior dual-panel run instead of wasting runner time.
- [ ] Port/verify the Tianma DTB against trusted Beryllium device evidence. Do not infer DTB correctness from compilation alone.
- [ ] Keep flashable ZIP packaging blocked until exact DTB/boot-chain identity is resolved; then test POCO splash, bootanimation and HOME on-device.
- [ ] Reintroduce FTS as a second independent matrix target only after NVT is accepted.


## 2026-12-23 — Root cause of single-NVT CI failures #40/#41

- [x] Retrieved the failed NVT job logs for run #40 (`51385566141`, job `158766333576`) and run #41 (`51385588048`, job `158766619729`). Both completed kernel `Image.gz` and the Tianma DTB build; both stopped at the same pre-package DTB identity audit. They are duplicate failures, not separate compiler or linker failures.
- [x] Exact audit result in both runs: `REVIEW_BYTE_ORDER`. Candidate DTB root cells are `qcom,board-id = [69, 0]` and `qcom,msm-id = [321, 131073]`; manifest values are `[1157627904, 0]` and `[1090584576, 16777728]`. The manifest values byte-swap to the candidate values. The audit intentionally returns exit 1 and keeps `flash_approval=false` because the diagnostic collection method was not recorded.
- [x] Identified the repeated `fdtget: Error at 'compatible': FDT_ERR_NOTFOUND` messages as non-fatal noise from the recursive touchscreen-node walker: it probes every node for a `compatible` property and catches `CalledProcessError` for nodes without that optional property. These messages are not the job's failing condition. The actual terminating condition is the identity audit's `REVIEW_BYTE_ORDER` result.
- [ ] Recover the exact original command/output format used to collect the two device identity values, or obtain a trusted stock DTB/bootloader-selected DTB dump and parse its FDT cells directly. Do not silently byte-swap the manifest, change DTS IDs, or weaken the audit without provenance.
- [ ] Port/compare the Tianma display and NVT touch DTS against trusted Beryllium source/runtime evidence; current CI only proves the present DTS compiles, not that the panel/touch wiring or bootloader selection is correct.
- [ ] No new build was launched for this diagnosis. Keep one NVT target only, keep FTS deferred, and keep flashable ZIP packaging blocked until the identity and boot-chain evidence are resolved.
- [ ] Physical acceptance is still NOT PASSED: no device evidence shows POCO splash -> completed bootanimation -> foreground HOME.


## 2026-12-23 — Five Beryllium board-revision DTB targets recovered from independent vendor source

- [x] Located the exact five-board inventory in the prior SynThink project audit and independently re-fetched the pinned vendor DTS roots from `Kaiyaa77Ar/kernel_419_xiaomi_beryllium`, commit `1caca3f39a192faeb5c4db761e21cfc6dabeaf2a`.
- [x] Five hardware roots are: `p0-v2` (board-id 60, msm-id <321 0x20000>), `p0-v2.1` (60, <321 0x20001>), `p1-v2.1` (61, <321 0x20001>), `p2-v2.1` (62, <321 0x20001>), and `mp-v2.1` (69, <321 0x20001>). P0 v2 and P0 v2.1 share board-id 60, so board-id alone cannot distinguish them; the complete SoC revision tuple is required.
- [x] Verified from vendor root sources that P0 v2 includes `sdm845-v2.dtsi`; the other four include `sdm845-v2.1.dtsi`. Vendor P1/P2/MP board and pinctrl sources inherit the preceding P0/P1/P2 chain; this does not mean the SoC revision differences can be discarded.
- [x] Recovered the prior five-board generator and audit history. It explicitly labels its outputs as experimental scaffolds, not completed hardware ports. It reused the same upstream SoC/common hardware and only changed selection metadata plus limited shared pinctrl/regulator fragments. Those generated outputs are NOT accepted as completed DTB ports and must not be copied blindly.
- [x] Clarification: Android `system_ext`, physical ext4 partitions, and Dynamic Partitions are userspace/partition-layout and first-stage-mount concerns. They do not define separate hardware DTBs. The five DTBs are for five Beryllium board/SoC revisions; each may need panel-specific variants (Tianma/NVT or EBBG/FTS) if both panel families are supported.
- [ ] Port the actual P0 v2 versus v2.1 SoC differences into upstream 6.18 bindings/drivers (including PDC/TLMM interrupt mapping and GCC/SPMI/SMMU deltas) before treating the five roots as boot-selectable.
- [ ] Compare and port the board/pinctrl include chains and all boot-critical resources against the pinned vendor source, then compile and decompile all five outputs and audit selection tuples/reserved memory.
- [ ] Build the first five-target set with Tianma/NVT only; do not multiply by EBBG/FTS until that set is validated. No new five-target CI run was launched as part of source discovery.
- [ ] All five variants remain unported/unvalidated for physical boot; no flashable ZIP or boot-to-HOME claim is authorized.

Pinned reference roots:
- `beryllium-p0-v2.dts`
- `beryllium-p0-v2.1.dts`
- `beryllium-p1-v2.1.dts`
- `beryllium-p2-v2.1.dts`
- `beryllium-mp-v2.1.dts`


## 2026-12-23 — Five-board Beryllium DTB port (Tianma/NVT first pass)

- [x] Recovered the exact five board roots from vendor reference `Kaiyaa77Ar/kernel_419_xiaomi_beryllium`, commit `1caca3f39a192faeb5c4db761e21cfc6dabeaf2a`.
- [x] Added five mainline-based Tianma/NVT DTB roots and registered them in the Qualcomm DTB Makefile:
  - `sdm845-xiaomi-beryllium-p0-v2-tianma.dtb`: board-id <60 0>, msm-id <321 0x20000>.
  - `sdm845-xiaomi-beryllium-p0-v2.1-tianma.dtb`: board-id <60 0>, msm-id <321 0x20001>.
  - `sdm845-xiaomi-beryllium-p1-v2.1-tianma.dtb`: board-id <61 0>, msm-id <321 0x20001>.
  - `sdm845-xiaomi-beryllium-p2-v2.1-tianma.dtb`: board-id <62 0>, msm-id <321 0x20001>.
  - `sdm845-xiaomi-beryllium-mp-v2.1-tianma.dtb`: board-id <69 0>, msm-id <321 0x20001>.
- [x] Preserved the same Tianma/Novatek panel, GPIO31 interrupt, GPIO32 reset, and 1080x2246 geometry across the five first-pass board roots.
- [x] Confirmed the vendor include inheritance: P1 inherits P0, P2 inherits P1, MP inherits P2; their pinctrl include chain follows the same inheritance. The board-root and SoC-revision identity cells are distinct and retained.
- [ ] Port the vendor SDM845 v2 PDC/TLMM IRQ-domain mapping and v2 clock/GCC/CAMCC/DISPCC/GPUCC/VIDEOCC overrides into Linux 6.18-compatible bindings/drivers before calling P0-v2 hardware support complete.
- [ ] Audit the v2.1 SPMI workaround removal, GCC compatible, and SMMU ASID-retention difference against the mainline v6.18 driver bindings.
- [ ] Port and compare the complete Beryllium P0 pinctrl/board overlay semantics. Vendor 4.9 DTS files contain downstream-only properties and drivers; they are not copied wholesale into mainline.
- [ ] Build all five DTBs in CI and inspect their compiled FDT root identity cells and panel/touch nodes.
- [ ] FTS/EBBG panel variants remain a separate follow-up after Tianma/NVT five-board compile and runtime validation.
- [ ] No physical bootanimation/HOME evidence exists yet; no flash approval.


## 2026-12-23 — Five-target Tianma DTS integration

- [x] Added five distinct mainline-tree Tianma/NVT DTB roots: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1. The root selection tuples are pinned to the independent vendor source commit `1caca3f39a192faeb5c4db761e21cfc6dabeaf2a`.
- [x] P0 v2 uses board-id 60 / MSM revision 0x20000; P0 v2.1 uses 60 / 0x20001; P1 v2.1 uses 61 / 0x20001; P2 v2.1 uses 62 / 0x20001; MP v2.1 uses 69 / 0x20001.
- [x] Added all five targets to QCOM Kbuild and expanded the existing main-only workflow matrix. Each matrix entry asserts its own board-id and MSM revision and runs the identity audit against its pinned variant.
- [ ] This is the first five-root selector integration, not a completed downstream hardware-resource port. The vendor source has P0/P1/P2/MP include inheritance; mainline currently uses the shared Beryllium common DTS. Remaining work is a node-by-node audit/port of hardware differences, especially SDM845 v2 PDC/TLMM mapping and v2.1 GCC/SPMI/SMMU changes, plus board pinctrl/regulator resources where mainline lacks equivalents.
- [ ] Five-target CI compile/decompile and audit pending. Do not flash. No bootanimation or HOME evidence exists.
- [ ] Bootloader DTB selection, DTBO, AVB, panel/touch runtime, and physical boot-to-HOME remain unverified. FTS remains deferred.


## 2026-12-23 — Five-board / dual-panel FTS expansion

- [x] Corrected the CI panel-config selector to use each matrix row's NVT/FTS value.
- [x] Expanded the CI matrix from five NVT jobs to ten isolated jobs: five Beryllium board/MSM tuples × NVT and FTS panel variants.
- [x] Added five EBBG/FT8719 root DTS variants at I2C address 0x38, each carrying the matching board/MSM identity tuple.
- [x] Added the five EBBG DTB targets to the Qualcomm DTS Makefile.
- [ ] Validate FTS Kconfig and actual focaltech driver compatible/binding support; do not infer driver support from the DTS name alone.
- [ ] Validate all ten DTBs and identity audit in CI before treating the matrix as complete.
- [ ] The five board revisions still share mainline common SDM845 hardware DTS; downstream controller/pinctrl deltas, especially P0 v2 vs v2.1, remain to be ported and audited.
- [ ] Physical POCO F1 acceptance remains unverified: splash -> completed Android bootanimation -> launcher/HOME. No flash approval.


## 2026-12-23 — Dual-panel matrix CI dispatched

- [x] Five-board × two-panel matrix workflow pushed to main at commit ec645606c012819dd1fd034cafdd38c8f0d2353b.
- [x] CI run 51396411925 started with all 10 matrix jobs present (NVT-P0-V2, NVT-P0-V21, NVT-P1-V21, NVT-P2-V21, NVT-MP-V21, FTS-P0-V2, FTS-P0-V21, FTS-P1-V21, FTS-P2-V21, FTS-MP-V21).
- [x] FTS driver source inspection confirms edt-ft5x06.c contains a focaltech,ft8719 OF match and FT8719 chip data.
- [ ] Wait for all ten jobs to finish and inspect config/build/DTB audit results; jobs were still at checkout when last polled.
- [ ] Fix any FTS/NVT DTS, Kconfig, identity or packaging failures based on actual job logs; do not start redundant runs before reading failures.
- [ ] No claim of bootanimation/HOME: this requires physical POCO F1 runtime evidence and remains blocked.

## 2026-12-24 — Dual-panel CI results and LLVM workflow correction

- [x] Inspected all ten jobs in NVT/FTS matrix run `51396411925`: all 10 completed with conclusion `success`; each built its isolated kernel and selected DTB, passed its per-variant config/DTB checks, and uploaded a non-flashable artifact.
- [x] Confirmed all ten candidate artifacts exist. They are `Image.gz-dtb` payloads only, explicitly marked non-flashable; they are not Android `boot.img` files and have no physical-device boot evidence.
- [x] Retrieved the failing LLVM workflow job log for run `51396411820`. Compiler installation, compiler path/version/AArch64 probe, BakaSU checks, config merge, boot-config checks, and the kernel Image.gz build completed. The workflow then failed because it still asserted obsolete single-DTB filenames (`sdm845-xiaomi-beryllium-ebbg.dtb` and `...-tianma.dtb`) and continued with stale dual-panel packaging checks that no longer match the five-board matrix.
- [x] Removed the obsolete single-DTB validation/package block from `.github/workflows/llvm-toolchain.yml`. The LLVM workflow now acts as a compiler + config + Image.gz smoke test; the dedicated five-board/two-panel matrix remains the authoritative DTB and payload builder. Artifact upload now matches the smoke-test outputs. Fix commit: `6dac62cd5e8ab949d927d45907657fdc691cfd59`.
- [ ] Verify the LLVM smoke workflow triggered by the fix commit and confirm the Image.gz smoke job completes successfully.
- [ ] Hardware DT port is still incomplete: the five root DTS variants currently share mainline common SDM845 hardware nodes; vendor P0 v2/v2.1 PDC/TLMM, GCC, SPMI, SMMU, pinctrl, regulator and panel resource deltas remain to be audited and ported.
- [ ] FTS/EBBG FT8719 DTS is a first-pass scaffold; verify actual EBBG timings, reset/IRQ GPIOs, pinctrl and regulator wiring against trusted working source/device evidence.
- [ ] Resolve stock boot/DTBO/AVB and exact bootloader DTB selection before producing any flashable package.
- [ ] Physical acceptance remains NOT PASSED: no verified POCO F1 run has shown splash -> full Android bootanimation -> launcher/HOME. Do not flash or claim boot success from CI artifacts alone.

## 2026-12-24 — Independent artifact acceptance and panel metadata

- [x] Corrected per-artifact report metadata: NVT artifacts identify Tianma / Novatek NT36672A; FTS artifacts identify EBBG / FocalTech FT8719. Workflow commit: `d746ddcc5245bc6b65586a7c978bddc41ca744c7`.
- [x] Replaced the obsolete artifact-acceptance workflow, which expected two legacy single-board artifacts, with an independent audit of all ten matrix artifacts. It verifies exact artifact inventory, SHA256, gzip/arm64 Image signature, appended FDT header/size, board/MSM report tuple, panel/touch metadata, and non-flashable/no-physical-boot labels. Commits: `e25558b2e1732b9a49b83e297e9b7609e8b87893`, `b0680e59285e3f3bdecddf5321c0f5bfcbcaeb31`.
- [ ] Matrix run `51521303461` is rebuilding all ten artifacts with corrected panel metadata; audit runs automatically only after the matrix completes successfully.
- [ ] LLVM smoke workflow fix run is queued as `51521358388`; confirm it completes after the prior run was superseded by the newer main commit.
- [ ] The ten-artifact audit is structural acceptance only. It cannot test bootloader DTB selection, display initialization, touch input, Android init, bootanimation, or launcher.
- [ ] Physical boot acceptance remains NOT PASSED. Do not create or flash a boot image/ZIP until board-specific hardware DT port, boot-chain identity, DTBO/AVB and on-device splash-to-HOME evidence are complete.



## 2026-12-24 — Corrected five-board build contract and hardware-port audit

- [x] Retired the incorrect ten-output NVT/FTS matrix as the default build path. The prior ten artifacts represented five board revisions multiplied by two panel families; that was not the requested release structure.
- [x] Replaced it on `main` with one CI job that builds one `Image.gz` and exactly five Tianma/Novatek board DTBs: P0 v2, P0 v2.1, P1 v2.1, P2 v2.1, and MP v2.1.
- [x] The job assembles one ZIP containing the kernel, five individually named DTBs, a build report, and SHA256 inventory. It is explicitly NONFLASHABLE; it is not a Qualcomm multi-DT table, `Image.gz-dtb`, Android `boot.img`, or a recovery installer.
- [x] Replaced the old ten-artifact audit with an independent audit of the single ZIP: exact inventory (five DTBs), SHA256, ARM64 kernel image header, board/MSM tuple, Tianma panel compatible, and Novatek NT36672A touchscreen compatible.
- [x] Confirmed in source that `novatek-nvt-ts.c` has an OF match for `novatek,nt36672a-ts`; the Tianma panel driver matches `tianma,fhd-video`. The touch node is wired to TLMM GPIO31 interrupt, GPIO32 reset, 1.8V IOVCC, and LAB VCC in the current common Beryllium DTS.
- [x] Confirmed the five Tianma board roots encode board IDs 60/60/61/62/69 and MSM revisions 0x20000 for P0 v2 and 0x20001 for the four v2.1 revisions.
- [ ] CI run #63 / `51522526899` is in progress; do not mark the new bundle build or its dependent audit successful until both finish.
- [ ] Hardware-port gap: the five current board DTS roots still share one `sdm845-xiaomi-beryllium-common.dtsi` and differ primarily in board/MSM identity. This is not yet proof that P0 v2 versus v2.1 silicon-specific controller, regulator, pinctrl, SPMI, clocks, power-domain, and reserved-memory differences have been ported. The downstream board DTS reference must be compared and those deltas ported before boot qualification.
- [ ] Panel/touch evidence is currently based on the known Tianma/NT36672A configuration. EBBG/FT8719 remains a separate hardware family and is not silently mixed into these five Tianma DTBs. It needs its own verified panel identification path before it can be selected.
- [ ] Qualcomm DTB selection/packaging is still unverified against the actual bootloader contract. Do not concatenate five FDTs blindly, rename the ZIP, or flash this bundle.
- [ ] Physical acceptance remains not tested: POCO splash -> completed Android bootanimation -> launcher/HOME.

### Current boot-port blockers

1. Port and validate revision-specific SDM845 SoC includes/quirks for P0 v2 versus v2.1 before treating all five DTBs as hardware-complete.
2. Compare the common Beryllium DTS against a trusted Beryllium vendor tree for PMIC rails, GPIO/pinctrl, UFS reset/supplies, DSI panel power/reset/timings, touchscreen IRQ/reset, WLAN/BT, audio, USB and reserved-memory.
3. Reconcile the board/MSM tuples against the stock device-tree bytes and the bootloader's multi-DT selection rules. A numeric tuple that merely compiles is not acceptance.
4. Verify boot header, ramdisk, cmdline, AVB/vbmeta and DTB placement against the user's actual Arrow 13.1 boot image before any flashable artifact is considered.


## 2026-12-24 — Vendor board-port comparison and panel/touch source gate

- [x] Retrieved and compared the five vendor board roots from `Kaiyaa77Ar/kernel_419_xiaomi_beryllium` at pinned commit `1caca3f39a192faeb5c4db761e21cfc6dabeaf2a`.
- [x] Confirmed vendor board roots: P0 v2 includes `sdm845-v2.dtsi`; P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1 include `sdm845-v2.1.dtsi`. P1/P2/MP pinctrl and board overlays form an inheritance chain from P0 rather than five unrelated hardware trees.
- [x] Compared the silicon-revision overlays with Linux 6.18 driver match tables. Mainline 6.18 recognizes `qcom,gcc-sdm845` and `qcom,sdm845-pinctrl`; it does not recognize downstream-only `qcom,gcc-sdm845-v2/v2.1` or `qcom,sdm845-pinctrl-v2`. Those vendor compatible strings were deliberately not copied into the mainline DTS because doing so would leave the clock/pinctrl devices without a matching driver.
- [x] Confirmed the PDC range table in mainline `sdm845.dtsi` already matches the vendor v2 overlay. The v2.1 SPMI workaround deletion and SMMU no-ASID-retention deletion target properties not present in the current mainline DTS; they are not blindly transplanted.
- [x] Confirmed the vendor Tianma panel definition uses 1080x2246 at 60 Hz with HFP/HBP/HSW 40/44/20 and VFP/VBP/VSW 15/8/2. The Linux 6.18 NT36672A panel driver has the same active resolution and porch values, 4 DSI lanes, and 161331 kHz mode clock.
- [x] Confirmed the panel driver acquires vddio/vddpos/vddneg, reset GPIO6 and WLED backlight. The shared Beryllium DTS maps those to 1.8V L14, LAB, IBB, TLMM GPIO6 and PMI8998 WLED.
- [x] Confirmed the NVT touchscreen driver matches `novatek,nt36672a-ts`; all five Tianma board DTS roots use I2C14 address 0x01, TLMM GPIO31 rising-edge IRQ, GPIO32 reset, 1.8V IOVCC, LAB VCC and 1080x2246 dimensions. The shared TLMM states cover active and sleep for GPIO31/32.
- [x] Added `scripts/synthink/check_beryllium_panel_port.py` and wired it into the five-DTB build source gate. It fails if the Tianma mode, supply/reset bindings, touch compatible, or any of the five board roots drift from the verified source contract.
- [ ] New bundle build run #67 / `51523089567` is in progress. The prior attempt #64 / `51522625207` failed at checkout because the GitHub expression braces in the workflow were malformed; this was fixed in commit `19d0eb7cc3b62255cc74c01ccdd7ae474b464415`. Do not count #64 as a build result.
- [ ] The five-board DTBs still require full compiled-FDT property validation and comparison against stock bootloader selection behavior. Source-level checks are not electrical or runtime proof.
- [ ] The downstream v2/v2.1 overlays contain additional camera, fingerprint, audio, charger and peripheral data. The current mainline common DTS ports the boot-critical UFS, PMIC, DSI, NVT touch, USB, UART/BT, audio and reserved-memory paths; non-boot-critical peripheral parity still needs a node-by-node audit before calling the entire vendor overlay port complete.
- [ ] No flashable package and no physical boot claim. Splash, bootanimation and HOME remain unverified.


## 2026-12-24 — Panel bias rails and compiled-DTB checks

- [x] Narrowed Beryllium LAB and IBB regulator constraints to 5.5 V, matching the pinned vendor Tianma NT36672A supply table; existing 300 kΩ IBB discharge resistor and panel GPIO6 reset mapping remain.
- [x] Added compiled-DTB assertions for exactly one enabled Tianma panel and one NT36672A touchscreen per board DTB; checks require panel vddio/vddpos/vddneg/backlight/reset properties and NVT I2C address 0x01, GPIO31 rising-edge IRQ, GPIO32 active-low reset, both supply handles, pinctrl states and 1080x2246 dimensions.
- [x] Kept the separate LLVM smoke workflow manual-only. The single five-DTB build already installs the pinned LLVM toolchain and performs the kernel build; the previous push trigger duplicated expensive toolchain work.
- [ ] Latest five-DTB run #70 / `51523276983` is queued; its result is pending. Earlier overlapping runs were cancelled by newer commits and are not build evidence.


## 2026-12-24 — Final CI gate revision

- [x] Panel source gate now checks critical NT36672A page/exit and display-on initialization commands in addition to timings and rails.
- [x] Compiled-DTB gate validates the panel and touch node properties, not just their compatible strings.
- [x] The single-bundle workflow remains the only automatic full kernel/DTB build path; the separate LLVM workflow is manual-only to avoid duplicate automatic toolchain builds.
- [ ] Current source revision `9950381592cf6184e1f4d46657df56d5308591ab`, bundle run #71 / `51523447021`: pending. Earlier #70 was superseded by the added panel-command gate; no successful bundle artifact has been confirmed yet.


## 2026-12-24 — Continue boot-path port, not just five DTB files

### Verified results from the previous baseline

- [x] Kernel + five board DTB build #71 / run `51523447021` completed SUCCESS on source commit `9950381592cf6184e1f4d46657df56d5308591ab`.
- [x] Independent one-ZIP audit #117 / run `51526783762` completed SUCCESS. It verified the kernel ARM64 header, five exact board tuples, panel/touch compatibles and SHA256 inventory. This is artifact integrity only.
- [x] The obsolete two-file stock identity audit #100 / run `51523716408` was diagnosed: it searched for old `sdm845-xiaomi-beryllium-ebbg.dtb` and `...tianma.dtb` files that no longer exist in the five-board bundle. It is replaced with a five-variant audit triggered by the actual bundle build.
- [x] Confirmed the reference SynThink-5.10 AnyKernel selector model: the recovery reads live `qcom,board-id` and `qcom,msm-id`, selects exactly one DTB, then creates `Image.gz-dtb` by concatenating `Image.gz` and that one raw FDT. It does not concatenate all five FDTs into one QCDT blob.
- [x] Added `scripts/synthink/select_beryllium_dtb.sh`: fail-closed mapping for all five ArrowOS board tuples; output is one selected `Image.gz-dtb`; script never writes a partition.
- [x] Added `scripts/synthink/test_select_beryllium_dtb.py`: tests all five mappings, exact Image.gz + single-DTB bytes, unknown board refusal, missing identity refusal and missing DTB refusal.
- [x] Added selector to the single non-flashable ZIP and its SHA256 inventory. Independent artifact audit now requires the selector, validates its shell syntax and checks the nine-file bundle inventory.
- [x] Corrected the NVT GPIO31 pinctrl state from `output-disable` to explicit `input-enable` for active and sleep, matching the vendor Beryllium P0 pinctrl definition. GPIO32 reset remains 16 mA/high active and 2 mA/low sleep.
- [x] Ported explicit GCC compatible matching for the two SDM845 silicon revisions into Linux 6.18 `drivers/clk/qcom/gcc-sdm845.c`: `qcom,gcc-sdm845-v2` and `qcom,gcc-sdm845-v2.1` both map to the mainline GCC descriptor. Each of the five board DTS roots now carries its correct SoC revision compatible plus the generic fallback.
- [x] Added `scripts/synthink/check_beryllium_board_revisions.py` and compiled-DTB checks for the correct v2/v2.1 GCC binding. It also checks the QUPv3 frequency steps against the downstream v2 table and confirms the mainline PDC range table matches the vendor v2 map.
- [ ] Do not copy the old downstream GCC `rate_max[]` fixup into Linux 6.18: mainline `struct clk_init_data` no longer exposes that field. The frequency table itself matches; any runtime voltage/clock-rate differences still need on-device measurements and logs.
- [ ] P0 v2 vendor `qcom,enable-ahb-bus-workaround` and `qcom,no-asid-retention` properties are not consumed by the current Linux 6.18 SPMI/Arm-SMMU drivers. They were not copied as inert properties. Their actual runtime relevance must be established before attempting a driver backport.
- [ ] Vendor camera, fingerprint, battery/charger, haptics, and audio overlays are not yet fully ported. They are not represented as complete merely because the common mainline DTS compiles.
- [ ] New integrated bundle build #88 / run `51527991717` is pending after selector and SoC-revision GCC integration. Earlier attempts #84–#87 were invalid workflow runs caused by a malformed YAML tail while editing the ZIP inventory block; they are not build failures of the kernel source.
- [ ] The corrected five-board identity workflow must run after #88 succeeds; it checks each compiled FDT against the pinned vendor tuple for P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1.
- [ ] Stock `boot.img` and `vbmeta.img` bytes are not present in this repository checkout; the manifest contains recorded metadata and hashes only. Actual byte-preserving boot-image repack and AVB signature/descriptor verification remain blocked on those image bytes.
- [ ] Physical boot still unverified. The CI cannot prove the phone leaves the POCO logo, completes Android bootanimation, or reaches launcher/HOME. Do not flash this non-flashable artifact or claim boot success.

### Current selector contract

| Recovery identity | Selected board DTB |
|---|---|
| board 60 / MSM revision 0x20000 | P0 v2 |
| board 60 / MSM revision 0x20001 | P0 v2.1 |
| board 61 / MSM revision 0x20001 | P1 v2.1 |
| board 62 / MSM revision 0x20001 | P2 v2.1 |
| board 69 / MSM revision 0x20001 | MP v2.1 |

The installer model must select one matching FDT at recovery time. The archive holds all five candidate DTBs; the kernel payload handed to the boot image is `Image.gz` plus only the selected FDT. Unknown tuples must abort instead of guessing.

### Boot-to-HOME gates still required

1. Build and pass all five board identity audits from the same successful bundle run.
2. Compare compiled FDT resources against stock Beryllium reference FDTs beyond root IDs: UFS/ICE, PMIC rails, PDC/TLMM, DSI/PHY, WLED, touch, reserved memory and boot-critical firmware references.
3. Repack only after obtaining and parsing the actual Arrow boot image: preserve header v1, 4096-byte page, original ramdisk bytes, command line, kernel load addresses and AVB/vbmeta relationship; append exactly one recovery-selected raw FDT to the gzip kernel payload.
4. Keep KGSL disabled in production until firmware/GMU/ZAP, IOMMU, vendor ioctl/sysfs ABI and Android GPU HAL ownership are proven.
5. Run a controlled device test with a recoverable 4.9 rollback image. Capture pstore/last_kmsg and runtime evidence. Acceptance requires completed bootanimation, a resolved foreground HOME activity, working panel/backlight and working touch—not POCO splash alone.


## 2026-12-24 — P0 v2 SMMU retention workaround ported

- [x] Rechecked the downstream Beryllium v2 SoC DTS and 4.19 Arm-SMMU driver. The inherited `qcom,no-asid-retention` property is a real hardware quirk: downstream Arm-SMMU uses TLBIALL instead of TLBIASID for stage-1 context/range invalidations when ASID state can be lost across retention.
- [x] Ported this behavior to the Linux 6.18 Arm-SMMU driver: `struct arm_smmu_device` records the boolean DT property; context invalidation uses `ARM_SMMU_CB_S1_TLBIALL` when set; range invalidation also falls back to TLBIALL.
- [x] Added `qcom,no-asid-retention` only to the P0 v2 `&apps_smmu` node. P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1 do not inherit this quirk, matching the vendor v2.1 delete-property overlay.
- [x] Added source gate asserting driver support and exact P0-v2-only DTS scoping; added compiled-DTB gate to prove the boolean property exists only in P0 v2.
- [ ] This driver change has not compiled yet. Latest integrated build #92 / run `51528401400` is queued at source commit `778120f03b0c70088fcdab8bb08b9dd2d0fcdaaf`. Do not count cancelled runs #90/#91 as failures of the new driver port.
- [ ] The downstream `qcom,enable-ahb-bus-workaround` property appears in the vendor SPMI DTS but no consumer was found in the pinned downstream `spmi-pmic-arb.c` or current Linux 6.18 driver. It is not copied as an inert flag. Keep it as an open source-evidence item, not a claimed port.
- [ ] GCC v2/v2.1 compatible binding is now present, but the downstream-only voltage `rate_max[]` mutation cannot be transplanted directly because Linux 6.18 `struct clk_init_data` no longer has that field. QUPv3 frequency entries match the vendor v2 table; runtime clock-rate and CX-voltage behavior remain a device-test item.


## 2026-12-24 — Read-only stock boot-chain capture prepared

- [x] Added `tools/collect_stock_boot_chain_evidence.sh` for Android/Termux root shell. It reads the known Beryllium boot partition path `/dev/block/sde45` (or resolves a by-name boot link), optionally reads DTBO `/dev/block/sde37`, records raw board/MSM identity bytes, boot args, AVB state, fstab, partition links and SHA256, and creates a tar.gz archive.
- [x] Collector is strictly read-only: it uses `dd if=...` to copy the source partitions and never opens a partition for writing. It has environment overrides for testing/alternate by-name paths.
- [x] Added the collector to the preboot source gate for shell syntax validation; the gate also checks panel/touch source and SDM845 board-revision invariants.
- [ ] The captured stock `boot.img`/DTBO bytes are still needed before any real repack comparison. Repository metadata alone is insufficient to preserve the exact Arrow ramdisk, boot header, cmdline and AVB relationship.
- [ ] After a successful device boot test, use `scripts/synthink/collect_runtime_evidence.sh` and commit only the filtered evidence files under `device-evidence/runtime/` (do not upload unrelated user logs). The runtime acceptance workflow requires sys.boot_completed=1, SurfaceFlinger running, bootanimation stopped with completion log, resolved HOME equal to the resumed activity, active display and a touchscreen input node.


## 2026-12-24 — Evidence/CI status update

- [x] Preboot source gate #69 / run `51528872984` passed after adding the GCC v2/v2.1 and Arm-SMMU no-ASID-retention source checks.
- [x] Preboot source gate #70 / run `51529046654` passed after adding the read-only boot/DTBO/vbmeta collector syntax check.
- [x] Boot/AVB audit #59 / run `51529266914` passed its source and inspector regression suite. It explicitly reported stock images absent; this is not an AVB or boot-image repack pass.
- [ ] DTBO inspector and page-alignment regression tests are in boot audit runs #60/#61; results pending.
- [ ] Integrated kernel + five-DTB build #92 / run `51528401400` is still compiling. Its source tests and final kernel configuration steps have passed; the kernel+DTB build step has not yet completed.
- [ ] After #92 succeeds, its dependent single-ZIP integrity audit and five-board stock identity audit must both pass before the bundle is considered CI-accepted.


## 2026-12-24 — DTBO structural audit regression passed

- [x] Added `tools/inspect_android_dtbo.py`: validates Android DT table magic/header, entry-table bounds, page alignment, embedded FDT magic/totalsize and overlapping entry ranges.
- [x] Added fixture tests for valid multi-entry DTBO, bad table magic, bad FDT magic, overlapping entries and truncated headers.
- [x] Boot/AVB audit #61 / run `51529367713` passed the source and DTBO inspector regression suite.
- [ ] The run had no `device-evidence/boot-stock.img`, `vbmeta-stock.img`, or `dtbo-stock.img` files, so actual stock boot/vbmeta/DTBO bytes remain uninspected. The audit workflow is now triggered when those files are added under `device-evidence/`.


## 2026-12-24 — Independent package audit now executes the real selector

- [x] Extended the post-build artifact audit to run the selector shipped inside the ZIP against each of the five actual compiled DTBs using synthetic recovery identity cells.
- [x] For every tuple, the audit requires the output bytes to equal exactly `Image.gz + that one matching DTB`; it also verifies an unknown tuple exits nonzero and creates no output.
- [x] Independent artifact audit is now responsible for checking the shipped selector against the actual artifact, not only fake DTB fixtures in the source regression suite.
- [ ] This stronger audit will execute on the next successful integrated bundle run. Current bundle build #92 is still running.


## 2026-12-24 — BakaSU kernel source pin verified

- [x] Confirmed `KernelSU` submodule URL is `https://github.com/Baka-SU/BakaSU.git`.
- [x] Confirmed submodule commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac` is exactly the signed `v1.0.0` tag target, not a moving branch.
- [x] The build workflow checks that exact submodule commit; kernel config requires `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y`.
- [x] Manager APK remains separate from the kernel ZIP; no Manager APK is embedded in the kernel image or current non-flashable bundle.
- [ ] BakaSU runtime root grant and Manager pairing still require on-device acceptance after a bootable candidate exists.


## 2026-12-24 — Dual proven SynThink 5.4 lineages added as first-class references

- [x] Added CI workflow `.github/workflows/beryllium-proven-54-reference-audit.yml`. It is triggered by relevant 6.18 DTS/panel/NVT changes and can be run manually.
- [x] Reference A: `synarwars/SynThinkV1-5.4`, pinned to commit `e55932f48699ce2d5a264a1084482bc0841d58eb`. It checks out the exact Beryllium Tianma panel DTS, P0 board DTS, common DSI clock overlay and touchscreen pinctrl source.
- [x] Reference B: `synarwars/SynThink-5.4`, release `source-5.4.302`. CI downloads the source archive and verifies SHA-256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`.
- [x] The same CI also verifies the reference `boot-working.img` SHA-256 `b706c230efba7702c24122888465b1300c7c9f4daa6c8ca6842e3862c49ec2a9` and Arrow 4.9 ROM boot image SHA-256 `7ee552be8c2351a096c908ea99bf55dcf75a2b75fbf5509343a980aff5b68f5e`. These images are inspected as references only; CI never flashes them.
- [x] Added `scripts/synthink/audit_proven_54_references.py` to compare both 5.4 lineages' panel dimensions/porches/init markers, NVT/FTS I2C nodes, GPIO31/32 contract, active/sleep/release pinctrl and four DSI clock resources against 6.18.
- [ ] The new dual-reference audit result is pending. Its report is deliberately non-blocking for the kernel build; any 6.18 gaps are recorded explicitly and must be resolved or justified before flashable packaging.
- [ ] Initial source-level review already found a high-priority difference: SynThinkV1 5.4 uses NVT node `novatek@62` / I2C `0x62`, plus FTS `focaltech@38` / I2C `0x38`; current 6.18 MP DTS uses `touchscreen@1` / I2C `0x01` and does not declare the FTS node. Do not blindly change the address until the 6.18 NVT driver's expected address and the actual Arrow ROM node are verified.
- [ ] 6.18 panel clock currently declares `161331 kHz`; device's reported running ROM mode was `147160`. The 5.4 references provide the vendor porch and DSI command contract. Reconcile the clock discrepancy against the exact ROM golden mode before considering the panel port complete.
- [ ] Physical acceptance remains separate: a successful CI report cannot prove that the POCO F1 reaches completed Android bootanimation and HOME.


## 2026-12-24 — Corrected NVT I2C address using both 5.4 references

- [x] Compared the exact SynThinkV1-5.4 Beryllium P0 DTS at pinned commit `e55932f48699ce2d5a264a1084482bc0841d58eb`: Novatek node is `novatek@62`, `reg = <0x62>`; FocalTech is a separate `focaltech@38`, `reg = <0x38>`.
- [x] The 6.18 NVT driver uses `client->addr` for I2C transfers; it does not override the address in its driver. Therefore the previous 6.18 `reg = <0x01>` did not match the proven 5.4 board contract.
- [x] Updated all five 6.18 Tianma DTBs from `touchscreen@1 / reg 0x01` to `touchscreen@62 / reg 0x62`.
- [x] Updated `check_beryllium_panel_port.py` to reject the old address and require the 0x62 node in each of the five board DTS files.
- [ ] Rebuild and compiled-DTB audit after this correction are pending. This is a source-level correction based on the proven reference; runtime touch probe still needs device evidence.
- [ ] FTS remains a distinct optional controller path at 0x38. It is not enabled as a second controller in the current Tianma/NVT 6.18 baseline because the 6.18 FocalTech vendor driver/firmware path has not yet been ported and validated.


## 2026-12-24 — Added both boot-proven 5.4 baselines; build #92 failure fixed

### Baselines pinned for porting
- [x] SynThinkV1-5.4: pinned to successful Beryllium build source commit `e285e4b589401c5d6ca399184e12fa0a0d83b6d0` (Actions build #92 / run `50889024901`). Reference files include the Tianma NT36672A panel DTS and Beryllium P0 touch/power DTS.
- [x] SynThink-5.4: pinned to release `source-5.4.302`; source archive SHA256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`. Companion working boot image SHA256 `b706c230efba7702c24122888465b1300c7c9f4daa6c8ca6842e3862c49ec2a9`. Reference workflow build #250 / run `49882401803` completed successfully.
- [x] Added `.github/workflows/beryllium-known-good-baseline-port-audit.yml`. It downloads both pinned baselines, verifies the 5.4 archive and working-boot hashes, and compares panel timing/init, touch GPIO, IOVDD/LAB/IBB, WLED and Linux 6.18 DRM/NVT equivalents. This is a source-port audit, not a physical boot assertion.
- [x] Added `scripts/synthink/audit_known_good_baselines.py` and added GCC/SMMU source paths to the integrated build trigger.

### Concrete failure discovered in integrated build #92
- [x] Build #92 / run `51528401400` failed in kernel compilation: `ARM_SMMU_CB_S1_TLBIALL` was referenced by the P0 SMMU workaround but missing from the Linux 6.18 register header.
- [x] Added the context-bank TLBIALL register offset `0x618` to `drivers/iommu/arm/arm-smmu/arm-smmu.h`, matching the Qualcomm downstream 5.4 register definition.
- [ ] Re-run integrated kernel + five-DTB build after this correction. Do not mark it fixed until compiler and artifact audits pass.

### Baseline-derived hardware contract
- Tianma mode: 1080x2246, HFP/HBP/HSW 40/44/20, VFP/VBP/VSW 15/8/2, 60 Hz; Linux 6.18 panel driver uses 161331 kHz and matching porches.
- Panel power: 1.8 V I/O, LAB positive bias, IBB negative bias, WLED backlight, GPIO6 panel reset.
- NVT touch: IOVDD, LAB/IBB supplies, GPIO32 reset, GPIO31 interrupt; touch size 1080x2246.
- Legacy 5.4 DSI command properties are represented in the 6.18 DRM panel driver rather than copied as downstream DT properties.
- [ ] Resolve active mode clock discrepancy against the actual Arrow 13.1 stock DTB: runtime reports 147160 while source mode is 161331 kHz. Do not silently rewrite the timing based only on the runtime string.
- [ ] No captured Linux 6.18 device session yet proves POCO splash -> completed Android bootanimation -> launcher HOME. CI success is not physical boot success.


## 2026-12-24 — Added the two proven 5.4 references (not 5.10-only)

### Reference sources pinned for comparison

- [x] **SynThinkV1-5.4**: repository `synarwars/SynThinkV1-5.4`, reference commit `6730a4b90cacd2f48ca1a10ec56b0d754b4f6404`. Its `SYNTHINK_STATUS.md` identifies this import baseline as the owner-reported known-booting baseline. The later CI #11 build at `160f54fb...` is explicitly not physical-boot proof; the status file records that the later OC805 candidate reached POCO logo then black screen.
- [x] **SynThink-5.4**: repository `synarwars/SynThink-5.4`, source release `source-5.4.302`, archive SHA-256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`. The audit records an earlier owner-confirmed 5.4 boot on the Linux 4.9 ROM, but does not identify the exact successful artifact/build. Later CI #237 compile/package passed but the user rejected that runtime candidate.
- [x] **SynThink-5.10** remains a supplemental reference only; it is no longer the sole comparison baseline.

### Concrete 5.4 boot-path findings to carry into 6.18

- [x] SynThink-5.4 builds `Image.gz-dtb` by appending the five Beryllium DTBs to the compressed kernel image and verifies that all five compiled FDT hashes are present in that image. Its AnyKernel3 package uses `KERNEL=Image.gz-dtb`, `split_boot`, and `flash_boot` so the existing boot ramdisk is preserved. This is a stronger boot-path reference than a ZIP containing only a standalone `Image.gz` plus loose DTBs.
- [x] SynThink-5.4 keeps NVT and FTS as isolated panel/controller variants; its audit explicitly says the known-good NVT path remains default and FTS is an explicit alternate. Do not enable both controllers against one physical panel.
- [x] SynThinkV1-5.4 Beryllium DTS uses the Tianma NT36672A panel, NVT address `0x62`, IRQ GPIO31, reset GPIO32, and IOVCC/LAB/IBB supplies. It also declares FTS as a separate controller node. Those are reference facts to reconcile with the exact board/ROM contract, not instructions to copy the old downstream DTS wholesale.
- [x] SynThinkV1-5.4's display overlay explicitly declares four DSI clocks: `BYTECLK_MUX_0_CLK`, `PCLK_MUX_0_CLK`, `BYTECLK_SRC_0_CLK`, and `PCLK_SRC_0_CLK`. Its status report says this four-clock overlay was added after the previous SynThinkV1 package showed POCO logo then black screen. It is a source-level correction, not evidence that the later package booted.
- [x] SynThinkV1-5.4's panel power table specifies 1.8 V VDDIO and 5.5 V LAB/IBB, with separate load and post-on/pre-off delays. The 6.18 panel driver uses regulator bulk-enable and its own reset/init sequence; the electrical and timing equivalence must be checked, not inferred from matching supply names.
- [ ] The current 6.18 panel clock remains `161331 kHz` with 1080x2246 and 40/44/20 horizontal plus 15/8/2 vertical porches. The previously captured ROM mode reports `147160 kHz`. Resolve this mismatch against the exact stock DTB/DTBO before calling the display port matched.
- [ ] Current 6.18 touch node uses `reg = <0x01>`, while the SynThinkV1-5.4 downstream DTS uses `novatek@62` / `reg = <0x62>`. The address difference must be reconciled with the actual ROM's I2C enumeration and the upstream NT36672A touch driver's expected protocol before changing it.
- [ ] The current 6.18 selector/artifact must be checked against the 5.4 appended-`Image.gz-dtb` packaging contract. Current five-DTB ZIP remains non-flashable; no repack/flash approval is implied.

### New CI

- [x] Added `.github/workflows/beryllium-proven-kernel-reference-audit.yml` on `main`. It fetches the pinned SynThinkV1-5.4 commit, downloads and SHA-256 verifies the SynThink-5.4.302 source release, then compares their board DTS, pinctrl, Tianma panel, display overlay, NVT/FTS drivers and defconfig against the current 6.18 source.
- [x] Added `scripts/synthink/compare_proven_boot_references.py` to emit machine-readable source hashes, semantic excerpts and bounded cross-generation diffs. It labels missing paths and unresolved differences as review items; it does not transplant downstream code.
- [ ] The new reference-audit CI run and artifact are pending. Its result must be reviewed before deciding which 5.4 boot-path changes are safe to port.
- [ ] The exact previously booted SynThink-5.4 artifact/commit and device-side boot evidence are still needed to turn the user's historical boot confirmation into a reproducible golden artifact.



## 2026-12-24 — Added SynThink 5.4 and SynThinkV1 5.4 as boot-known reference baselines

- [x] Added explicit references beyond SynThink-5.10:
  - `SynThink-5.4`: boot-confirmed baseline is recorded in `docs/SYNTHINK-5.4-AUDIT.md` (user-confirmed boot on the target Linux 4.9-based ROM). Successful build/package reference: run #250, `49882401803`, commit `a6cdae720afc`; all four NVT/FTS × stock596/OC710 jobs built and uploaded AnyKernel3 ZIPs successfully.
  - `SynThinkV1-5.4`: Beryllium hardware source reference includes the five board revision DTS files, P0 pinctrl inherited by P1/P2/MP, and the Tianma NT36672A GCDB command/timing source. Successful CI references include run #92 `50889024901` and NVT/FTS stress run #140 `50889024733`, both on commit `e285e4b58940`. These runs prove compile/package, while the device boot confirmation is from the user's established project history.
- [x] Added `.github/workflows/beryllium-known-good-parity.yml` and `scripts/synthink/check_beryllium_known_good_parity.py`. CI checks the actual 6.18 Tianma init and shutdown command arrays against SynThinkV1 5.4's GCDB table, checks 1080×2246 and all horizontal/vertical porches, checks NVT GPIO31/GPIO32 electrical states and rails, and checks the P0 v2 SMMU quirk.
- [x] Cross-version command comparison found a real shutdown-port mismatch: Linux 6.18 sent vendor register `C3=0x01` during panel power-off, while the known-good SynThinkV1 5.4 panel table sends `C3=0x00`. Corrected the 6.18 off-command to `C3=0x00`. Init command arrays were independently compared: 286 vendor writes match in order; shutdown sequence now matches all four vendor writes.
- [x] Found and fixed a compile blocker in the new P0 v2 SMMU workaround: Linux 6.18's `arm-smmu.h` lacked the `ARM_SMMU_CB_S1_TLBIALL` register definition. Added the Qualcomm register offset `0x618`, matching the SynThinkV1/downstream SMMU register definition.
- [ ] New known-good parity workflow and integrated kernel build must pass after these changes. No 6.18 boot-to-animation or HOME result is claimed.
- [ ] A timing discrepancy remains under investigation: known-good SynThinkV1 DTS porch values calculate to a 161331 kHz DRM pixel clock, while the earlier captured running ROM mode diagnostic reported 147160. Preserve the known-good porch/command set for now; reconcile the diagnostic's clock field against the actual stock boot/DTBO and DRM mode before changing the panel clock.


## 2026-12-24 — Both boot-confirmed SynThink 5.4 trees are now mandatory references

User correction accepted: SynThink-5.10 is not the sole comparison baseline. Porting and regression work must cross-check both 5.4 projects below before declaring Beryllium hardware support complete.

### Pinned reference sources

- [x] **SynThinkV1-5.4**: repository `synarwars/SynThinkV1-5.4`, pinned baseline commit `6730a4b90cacd2f48ca1a10ec56b0d754b4f6404`. Its status tracker identifies this as the user-reported known-booting Beryllium baseline. The pinned tree contains all five board DTS roots, Tianma NT36672A and EBBG FT8719 panel descriptions, Beryllium pinctrl, downstream display supply table and NVT/FTS driver sources.
- [x] **SynThink-5.4**: repository `synarwars/SynThink-5.4`, source release `source-5.4.302`. Its audit tracker records the user-confirmed Beryllium boot baseline and user-confirmed FTS touch-safe build #207. Source asset: `SynThink-5.4-source.zip`; expected SHA-256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`. This source archive is the pinned CI input; the tracker repo itself contains the audit record, not the kernel source tree.
- [x] **SynThink-5.10** remains a supplementary packaging/DTB-selector reference only. It does not replace either 5.4 hardware baseline.

### New CI and comparison coverage

- [x] Added `.github/workflows/beryllium-known-good-54-reference.yml`. It checks out the pinned SynThinkV1-5.4 commit, downloads SynThink-5.4 source-5.4.302, verifies its published source SHA-256, then compares both source trees against the current Linux 6.18 tree.
- [x] Added `scripts/synthink/compare_known_good_54_sources.py`. The report fingerprints all five Beryllium board DTS variants, panel DTS, shared power/pinctrl/display files and touchscreen/display driver source. It also parses downstream Tianma DSI command packets and the mainline 6.18 panel command arrays to report payload parity explicitly.
- [x] CI is triggered by relevant Beryllium DTS, panel, DRM display, touchscreen, and comparison-script changes; report artifact is retained for 30 days.
- [ ] Latest comparison run #6 / `51531455578` is queued. Earlier run #5 / `51531431725` was cancelled by a newer source commit; cancellation is not a source-audit failure.
- [ ] Review the generated command-packet comparison and hardware-value differences before making any more panel sequencing or timing edits. No 5.4 downstream API is to be copied blindly into mainline 6.18.

### Port rules now enforced for the next 6.18 changes

1. Preserve the 5.4-proven hardware facts: Tianma panel command payloads, 1080x2246 geometry, 1.8 V IOVCC, 5.5 V LAB/IBB bias, panel reset GPIO6, NVT IRQ/reset GPIO31/32, DSI clock requirements and board-revision overlays. Confirm each against both 5.4 sources and the actual Arrow ROM evidence.
2. Preserve separate NVT and FTS panel configurations. They share physical IRQ/reset resources and must not be enabled as concurrent controllers for one device.
3. Translate the hardware sequence into Linux 6.18 DRM, regulator, GPIO-descriptor, pinctrl, I2C and PM APIs. Compare actual command payloads, not only compatible strings or file names.
4. Do not declare boot success from source parity or Actions. Physical acceptance remains POCO splash -> Android bootanimation -> completed boot -> resolved launcher HOME, with runtime evidence.


## 2026-12-24 — Consolidated 5.4 parity gates (no duplicate audit pipeline)

- [x] Confirmed the repository already has two complementary 5.4 reference workflows: `beryllium-known-good-54-reference.yml` compares SynThinkV1-5.4 and the pinned SynThink-5.4.302 source archive; `beryllium-known-good-parity.yml` verifies the user-confirmed SynThink-5.4 boot baseline record and performs exact Tianma panel command/timing/GPIO/SMMU parity against SynThinkV1-5.4.
- [x] Removed the duplicate audit workflow/script created during this continuation; continued the existing CI paths instead of leaving parallel duplicate checks.
- [x] Extended `check_beryllium_known_good_parity.py` to validate NVT node name/address for all five 6.18 board DTS files against the SynThinkV1 5.4 `novatek@62 / reg=<0x62>` contract and verify the separate 5.4 FTS `focaltech@38 / reg=<0x38>` reference.
- [x] Extended the independent compiled-artifact acceptance workflow to read the NVT `reg` property from every compiled DTB and require address 0x62. Source-only checks cannot mask a wrong compiled I2C address now.
- [ ] The new source parity, preboot and five-DTB rebuild runs are queued/running; no post-correction compile or compiled-DTB pass is claimed yet.


### Boot payload alignment update — 2026-12-24

- [x] The integrated 6.18 build now also assembles `Image.gz-dtb` as `Image.gz` followed by all five compiled board DTBs in deterministic P0 v2, P0 v2.1, P1 v2.1, P2 v2.1, MP v2.1 order, matching the SynThink-5.4 build's documented packaging pattern.
- [x] The single ZIP retains the five individual DTB files for inspection and the selector dry-run, and now includes the combined multi-FDT payload as well.
- [x] Independent artifact acceptance now verifies byte-for-byte that `Image.gz-dtb == Image.gz + DTB[0] + DTB[1] + DTB[2] + DTB[3] + DTB[4]`; it also keeps the five-board selector positive and unknown-board fail-closed tests.
- [ ] This only validates payload construction. It does not yet prove that the POCO XBL/ABL bootloader selects the intended appended FDT, that the boot image header/ramdisk/AVB contract is correct, or that Android reaches bootanimation/HOME.
- [ ] The package remains explicitly non-flashable until stock boot/DTBO/vbmeta evidence and the bootloader's actual DTB selection contract are reconciled.


## 2026-12-24 — Reference-audit consolidation and latest source corrections

- [x] Confirmed the repository already had two canonical CI workflows for the two 5.4 references: `.github/workflows/beryllium-known-good-54-reference.yml` (source inventory plus exact Tianma command/timing/touch/SMMU parity) and `.github/workflows/beryllium-legacy-reference-audit.yml` (five board revisions, NVT electrical/protocol binding, panel and packaging reference).
- [x] Removed the duplicate workflow/script introduced during this session. Continue using the two existing workflows; do not multiply overlapping CI jobs.
- [x] The current five Linux 6.18 board DTS files now use NVT hardware I2C address `0x62` (`touchscreen@62`), consistent with SynThinkV1-5.4 and SynThink-5.4. The current build workflow checks compiled `reg == 0x62`; the earlier `0x01` observation is superseded. `0x01` is the vendor driver's separate firmware/bootloader address, not the hardware I2C address.
- [ ] The Tianma panel clock mismatch remains open: current DRM mode is 161331 kHz while the previously captured ROM panel mode reports 147160 kHz. Do not silently alter it until stock DTB/DSI evidence explains the difference.
- [ ] The five-FDT payload decision remains open. SynThink-5.4's source build appends five FDTs to Image.gz-dtb; current 6.18 intentionally keeps five DTBs as separate files and uses a fail-closed selector to produce Image.gz plus one selected DTB. The independent artifact audit currently rejects a prebuilt Image.gz-dtb in the ZIP. Do not override that contract until XBL/ABL selection behaviour is verified from the stock boot image/DTBO and exact device identity.
- [ ] Current cross-generation run `51531880807` (legacy reference audit #9) was in progress at last poll; the known-good parity workflow was re-triggered on later main commits. Record only final CI results after reviewing their artifacts.
- [ ] Physical 6.18 acceptance remains not proven: no device evidence confirms POCO splash -> completed Android bootanimation -> launcher/HOME. CI source parity and compiled DTBs cannot establish that outcome.


### Latest CI queue snapshot — 2026-12-24

- [ ] Known-good 5.4 parity workflow #19 / run `51532134018`: in progress; it checks out SynThinkV1-5.4 at `6730a4b...`, downloads the hash-pinned SynThink-5.4.302 source, compares source inventory, then enforces Tianma command/timing, touch and SMMU parity.
- [ ] Legacy cross-generation audit #15 / run `51532090438`: in progress; tool installation, archive cache and SynThinkV1 reference-file fetch passed; SynThink-5.4 archive extraction is in progress.
- [ ] Main five-DTB build #142 / run `51532090377`: pending queue. The earlier superseded build attempts were cancelled by newer main commits; none of those cancellations count as a build pass or fail.
- [ ] No completed 6.18 artifact acceptance or physical boot-to-HOME result is available from this latest cycle yet.


## 2026-12-24 — 5.4 parity gate expanded; P0 v2 SMMU register definition repaired

- [x] Reworked `scripts/synthink/check_beryllium_known_good_parity.py` to require both SynThinkV1-5.4 and the verified SynThink-5.4 source archive, not only SynThinkV1 or SynThink-5.10.
- [x] The parity gate now compares the five board identities, the P0 v2/v2.1 silicon includes, Tianma 1080x2246 porch geometry, full init and shutdown command payload sequences, panel 1.8 V / 5.5 V supplies, WLED/reset GPIO6, NVT hardware address 0x62, FTS address 0x38, touch IRQ/reset GPIO31/32, and P0 v2 SMMU retention handling.
- [x] Cross-checked SynThinkV1-5.4 Tianma command data against the current Linux 6.18 panel arrays: the vendor init payloads match after separating the standard sleep-out/display-on DCS writes; the shutdown payloads also match. This is source parity only.
- [x] Fixed a concrete compile blocker in `drivers/iommu/arm/arm-smmu/arm-smmu.h`: `arm-smmu.c` used `ARM_SMMU_CB_S1_TLBIALL` for the P0 v2 retention workaround, but the register constant was absent from the header. Added the downstream-verified context-bank register offset `0x618`.
- [x] Fixed escaped regular expressions in the legacy cross-generation source checker; its previous BLOCKED results for board identity and node extraction were false negatives from literal backslash matching. Its run #15 had 8/22 checks pass and 14 blocked; it did not establish real DTS mismatches.
- [ ] Canonical combined 5.4 reference workflow `Beryllium known-good SynThink 5.4 cross-reference` run #25 / `51532328842` is pending. It downloads the 248 MiB SynThink-5.4 archive, verifies the SHA-256, compares both references and runs the strict parity gate.
- [ ] Preboot source gate #118 / `51532320120` is still running. The integrated kernel/five-DTB build #150 / `51532320084` is queued; no compile or bundle acceptance is claimed yet.
- [ ] Earlier recovery build runs #129–#131 were triggered while the workflow YAML tail was malformed and produced no jobs; the main-branch workflow was subsequently repaired. Treat those as workflow-definition failures, not kernel compile results.


## 2026-12-24 — Cross-reference both booted SynThink 5.4 projects and correct NVT hardware port

### Pinned 5.4 references
- [x] SynThinkV1-5.4: `synarwars/SynThinkV1-5.4`, source pin `e285e4b589401c5d6ca399184e12fa0a0d83b6d0`; Actions build #92 / run `50889024901` completed successfully with both NVT and FTS jobs. The user identifies this project as a proven-boot Beryllium reference.
- [x] SynThink-5.4: `synarwars/SynThink-5.4`, `fix/hydra-stock-display-baseline` commit `a6cdae720afc06b73eb724049a653ca2c9c764ca`; Actions build #250 / run `49882401803` completed successfully for NVT/FTS and stock596/oc710 packaging. Its source archive is pinned by SHA256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`.
- [x] Canonical workflow `.github/workflows/beryllium-known-good-54-reference.yml` now compares both 5.4 source trees and pins SynThinkV1 to the successful NVT/FTS source revision above. It checks the complete Tianma command payloads, mode porches, touchscreen protocol/bus address, GPIO, regulator and SMMU behavior.
- [x] Removed the duplicate reference-audit workflow; the canonical workflow is the single source of truth.

### Hardware correction applied to Linux 6.18
- [x] Confirmed from both 5.4 source trees that the Beryllium NT36672A controller is on I2C hardware address `0x62`; `0x01` is a separate Novatek firmware/bootloader protocol address, not the DTS client address.
- [x] Replaced all five 6.18 generic `touchscreen@62` bindings with the vendor `novatek@62` binding, compatible `novatek,NVT-ts_mi845`, hardware address `0x62`, GPIO31 IRQ, GPIO32 reset, VDDIO/LAB/IBB supplies, active/suspend pinctrl and hardware-revision firmware names.
- [x] Imported the SynThinkV1 NT36xxx Beryllium driver source/header/firmware-update logic into `drivers/input/touchscreen/nt36xxx_beryllium/`; adapted its I2C probe/remove signatures and replaced the downstream DRM blank notifier with Linux 6.18 device-PM callbacks.
- [x] Added the dedicated `CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM` Kconfig/Kbuild entry. The generic upstream NT11205 driver is disabled for this device.
- [x] Fixed the previous kernel compile error by defining `ARM_SMMU_CB_S1_TLBIALL = 0x618`, the SDM845 context-bank register used by the P0 v2 ASID-retention workaround.
- [x] Updated the boot-config, panel-port and NVT sequence gates to require the actual Beryllium vendor driver and hardware address, rather than accepting a generic Novatek compatible string.

### CI / remaining blockers
- [ ] New integrated five-DTB build #170 / run `51532821171` is pending. It must compile the imported NT36xxx driver, kernel and all five board DTBs before any artifact audit can run.
- [ ] Cross-reference audit #35 / run `51532821212` is pending; it must pass exact panel command payload comparison against both 5.4 projects and the new NVT binding checks.
- [ ] Firmware payload availability is not yet proven. The driver requests the Beryllium NT36672 firmware through `request_firmware`; verify the Arrow ROM provides the matching `novatek_nt36672_e10*.fw` files before claiming touch probe success.
- [ ] The DRM panel mode currently encodes a 161331 clock while the known ROM diagnostic reported 147160. Resolution and porch values match the 5.4 references; pixel-clock reconciliation remains open.
- [ ] The 5.4 DRM blank notifier was not copied into Linux 6.18. The imported driver uses system suspend/resume PM callbacks; screen-off gesture/wake behavior needs runtime validation.
- [ ] No current CI job can prove physical bootanimation or HOME. Final acceptance still requires on-device evidence of `sys.boot_completed=1`, completed bootanimation and the resumed launcher HOME activity.
- [ ] No flashable recovery ZIP is authorized until the stock boot/DTBO/vbmeta chain and the actual boot image packaging have been reconciled.


## 2026-12-24 — Ported the actual SynThink 5.4 NT36xxx touchscreen contract

- [x] The two 5.4 reference trees use the vendor NT36xxx protocol, not the generic NT11205-style binding: hardware I2C address `0x62`, firmware/bootloader address `0x01`, OF compatible `novatek,NVT-ts_mi845`.
- [x] Linux 6.18 now builds the dedicated `drivers/input/touchscreen/nt36xxx_beryllium/` driver (`CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM=y`); the generic `CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS` is explicitly disabled to avoid binding the wrong protocol.
- [x] All five Tianma board DTS files now use `novatek@62`, VDDIO/LAB/IBB supply names, GPIO32 reset, GPIO31 IRQ, the driver's `pmx_ts_active/pmx_ts_suspend` pinctrl state names, and the two hardware-revision firmware selectors from the 5.4 references.
- [x] Fixed the literal escaped-newline corruption in the imported NT36xxx C source and removed duplicate semicolons from all five DTS nodes.
- [x] Added `check_beryllium_nt36xxx_port.py`; the main build and preboot gates now check the real vendor driver, address split, DT properties and firmware config instead of the unrelated generic NVT driver.
- [x] Updated the main build's compiled-DTB check and the independent ZIP acceptance audit to require `novatek,NVT-ts_mi845`, hardware address `0x62`, GPIO/regulator/pinctrl bindings and both firmware selectors.
- [x] Corrected the single ZIP payload contract: it contains one `Image.gz`, exactly five separate raw DTBs, checksums/report and a selector which appends exactly one matching DTB. It no longer concatenates five raw DTBs into one unverified `Image.gz-dtb` blob.
- [ ] Build #175 / run `51533118383`, preboot gate #142 / run `51533118296`, and dual 5.4 cross-reference #39 / run `51533118412` are queued. Their results are pending.
- [ ] Firmware availability in the actual Arrow vendor filesystem, NVT chip identification, touch IRQ/input events, and Android runtime remain unverified until device evidence is collected.
- [ ] Panel pixel clock still requires reconciliation with the ROM live diagnostic (reported `147160`) before display acceptance. No physical boot-to-animation/HOME claim is made.


## 2026-12-24 — Corrected the Beryllium touchscreen port using both proven 5.4 trees

- [x] Confirmed from SynThinkV1-5.4 and SynThink-5.4 source that the Beryllium NT36672A controller is registered at hardware I2C address `0x62`; the firmware/bootloader transport uses a separate I2C address `0x01`.
- [x] The 6.18 DTS now uses the actual downstream-compatible binding `novatek,NVT-ts_mi845` at `novatek@62`, with GPIO31 IRQ, GPIO32 reset, VDDIO/LAB/IBB supplies, active/suspend pinctrl and both hardware-profile firmware names.
- [x] The 6.18 production config selects `CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM=y` and explicitly disables the generic `CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS` driver. The dedicated `drivers/input/touchscreen/nt36xxx_beryllium/` port implements the downstream NT36xxx page-selection, chip-trim detection, event-buffer, gesture and PM paths.
- [x] Updated the build config gate, source gate, and compiled-DTB audit to validate the real `0x62` node and separate `0x01` firmware/bootloader address, rather than the old generic NT11205 binding.
- [x] Disabled automatic firmware flashing (`BOOT_UPDATE_FIRMWARE=0`) because no matching, checksum-verified Beryllium firmware blob is pinned in the source tree. The existing controller firmware is left untouched; firmware update must not be attempted with an unverified file.
- [x] Restored the regulator reference-count behavior needed by gesture wake in the NT36xxx system suspend/resume callbacks: retain VDDIO/LAB/IBB while gesture wake is enabled, then release the extra references on resume. Regression checks now cover this ordering.
- [ ] The preboot gate run `51532836611` failed on an obsolete test expectation for the GPIO helper signature; the helper/test were reconciled and the test now checks gesture-mode PM and the disabled firmware-update guard. A new preboot run is pending.
- [ ] Integrated Linux 6.18 kernel + five-DTB build and the two-tree SynThink 5.4 parity workflow are pending on the latest source commit.
- [ ] Display blank/unblank integration for double-tap-to-wake is not yet proven by Linux 6.18 runtime evidence. The standard system-suspend gesture path is source-checked, but this is not equivalent to verifying Android screen-off DT2W.
- [ ] Physical validation remains mandatory: POCO splash must progress to Android bootanimation, then `sys.boot_completed=1`, SurfaceFlinger running and the resolved HOME launcher. No physical 6.18 boot is claimed.


## 2026-12-24 — Corrected the dual-5.4 reference interpretation

- [x] The mandatory reference CI now checks **both** boot-confirmed projects: SynThinkV1-5.4 pinned at `e285e4b589401c5d6ca399184e12fa0a0d83b6d0`, and SynThink-5.4 `source-5.4.302` with verified SHA-256 `38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9`. SynThink-5.10 remains supplementary only.
- [x] The source comparison completed its inventory stage successfully: both 5.4 trees contain all five Beryllium board roots, and their Tianma panel DTS files have the same SHA-256 `96df3a7139da1a155b9d03f4c6da54b179dd7ee5f0c4bd3e1d3bb3a8f81f61d2`.
- [x] The two 5.4 projects do **not** use identical NVT OF strings. SynThinkV1's Beryllium node uses `novatek,NVT-ts_mi845` with its `nt36xxx_los` driver; SynThink-5.4's node uses `novatek,NVT-ts` with its matching `nt36xxx` driver. Both use hardware I2C `0x62`, firmware/bootloader I2C `0x01`, the same GPIO31 IRQ/GPIO32 reset and VDDIO/LAB/IBB hardware. Linux 6.18 deliberately ports the SynThinkV1 `_mi845` binding/driver; the parity test now checks each reference against its own matching driver instead of forcing one compatible string onto both.
- [x] The 5.4 Tianma command tables contain 288 two-byte packets. Linux 6.18 sends the standard sleep-out/display-on DCS writes separately and has 286 vendor packets. The earlier report's false mismatch was caused by parsing `0x1` as absent; the parser now accepts one- or two-digit hexadecimal bytes. No panel command was changed to mask that parser error.
- [x] Preboot source gate #167 / run `51534161715` passed all 108 unit tests, production/experiment config boundary checks, BakaSU hook checks, touchscreen sequencing and evidence-collector syntax checks.
- [x] The strict dual-reference check was corrected after run #52 exposed the NVT binding difference; the current workflow tests each 5.4 driver's actual OF match and the 6.18 selected port.
- [ ] Latest dual-5.4 cross-reference run #62 / `51534647152` is in progress. Earlier runs were cancelled by newer main commits; run #52 failed on the now-corrected assumption that both references shared the same NVT compatible.
- [ ] Latest integrated kernel/five-DTB build #213 / `51534674838` is pending; no successful kernel/DTB build or accepted bundle is claimed yet.
- [ ] Physical boot-to-home remains unverified. The bundle is still non-flashable until the stock boot/DTBO/vbmeta chain is captured and reconciled; Android bootanimation and HOME must then be proven on the POCO F1 itself.


## 2026-12-24 — Both 5.4 compatible aliases reconciled; latest CI queued

- [x] Verified the two proven 5.4 source trees do not use the same OF compatible spelling: SynThinkV1-5.4 uses `novatek,NVT-ts_mi845`; SynThink-5.4's pinned source-5.4.302 tree uses `novatek,NVT-ts`. Both describe the same Beryllium NT36xxx controller at hardware I2C address `0x62`; the separate firmware/bootloader address remains `0x01`.
- [x] The Linux 6.18 NT36xxx OF match table now advertises both compatible strings, while the five selected Tianma board DTS roots retain the device-specific `novatek,NVT-ts_mi845` binding.
- [x] The reference checker now compares the correct compatible for each pinned source rather than incorrectly requiring the Hydra 5.4 tree to use the SynThinkV1 spelling.
- [x] The NVT gesture suspend path now balances regulator references across suspend/resume/remove; the IRQ lifecycle no longer reads internal `irq_desc` state and fails closed if GPIO-to-IRQ mapping is invalid.
- [x] Preboot source gate #167 / run `51534161715` passed its complete source regression suite, production/experiment config boundary, BakaSU hook checks, NVT sequence checks and evidence collector checks. Later PM/compatible refinements are being rechecked by the latest preboot run.
- [ ] Latest dual-reference audit #68 / run `51534845534` is queued; prior #48/#52 attempts exposed and corrected the Hydra compatible mismatch, but no final dual-tree parity PASS has been recorded yet.
- [ ] Latest kernel+five-DTB build #222 / run `51534872311` is queued. Earlier build attempts were cancelled while the NVT port was still receiving fixes; no final compiled bundle is accepted yet.
- [ ] Latest preboot gate #188 / run `51534872183` is queued for the current source revision.
- [ ] Stock Arrow firmware presence for `novatek_nt36672_e10_hw01.fw` and `novatek_nt36672_e10_hw02.fw` still needs device evidence.
- [ ] Pixel-clock mismatch (DRM mode 161331 vs ROM diagnostic 147160), real panel illumination, NVT IRQ reports, Android bootanimation completion and launcher HOME remain runtime acceptance items.
- [ ] No flashable ZIP or physical boot-to-HOME claim until the current build, both reference checks, stock boot-chain audit and on-device runtime evidence pass.


## 2026-12-24 — Current gate state after dual-compatible and gesture-PM fixes

- [x] Reconciled both boot-proven 5.4 OF strings: V1 `novatek,NVT-ts_mi845`, SynThink-5.4 `novatek,NVT-ts`. The 6.18 driver match table accepts both; all five board DTS nodes advertise both, retain hardware address 0x62 and firmware/bootloader address 0x01.
- [x] Corrected the old generic NVT sequence checker to delegate to the Beryllium NT36xxx checker; the previous preboot failure was a Python indentation error in that stale checker, not a kernel build failure.
- [x] Added strict lifecycle-order checks for gesture-mode regulator references: acquire before gesture mode, balance on resume, release on remove; firmware flashing remains disabled.
- [x] Preboot source gate #190 / run `51535182283` passed after the checker-wrapper repair. It covers 108 unit tests, config boundaries, BakaSU hooks, NT36xxx binding/lifecycle and evidence collectors.
- [ ] Latest preboot gate #192 / run `51535482087` is rechecking the gesture-regulator lifecycle assertions on the latest commit.
- [ ] Dual 5.4 source parity #70 / run `51535481960` is comparing both complete source lineages and their respective NVT OF matches.
- [ ] Integrated kernel + five-DTB build #226 / run `51535482039` is queued. The build must compile the NT36xxx driver and all five board DTBs before the one-ZIP artifact audit can run.
- [ ] The stock boot/DTBO/vbmeta dump is still absent. No flashable package has been made; no physical POCO splash-to-bootanimation-to-HOME success is claimed.


## 2026-12-24 — Latest source and dual-5.4 gates passed

- [x] Preboot source readiness #192 / run `51535482087` passed on the NT36xxx lifecycle-checker revision: all 108 unit tests, config boundary, BakaSU hooks, touch sequence and evidence collector checks passed.
- [x] Dual SynThink 5.4 parity #70 / run `51535481960` passed. Both source archives were downloaded/verified; board, panel, touch, regulator and display invariants passed; exact Tianma command/timing/touch/SMMU comparison against both 5.4 lineages passed.
- [ ] Integrated kernel + five-DTB build #226 / run `51535482039` remains queued. No compile pass or artifact acceptance is claimed until that job and the downstream bundle audit complete.
- [ ] Stock boot-chain capture and physical boot-to-HOME evidence are still absent; the current artifact remains non-flashable.


## 2026-12-24 — Integrated build blocker found and patched

- [x] Rechecked integrated five-DTB build #226 / run `51535482039`: source checks, toolchain install, and ARM64 configuration passed; compilation failed in the Beryllium NT36xxx driver because Linux 6.18 no longer declares the legacy `of_get_named_gpio_flags()` helper.
- [x] Patched `drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.c` to use the still-declared `of_get_named_gpio()` API. The old flags outputs were not consumed anywhere in this driver, so this removes the compile-time API mismatch without changing GPIO polarity handling in the driver.
- [ ] Rebuild after commit `4b796907bd1ccaab61de3f2c7bbe52f5ca37faba`; confirm NT36xxx compiles and then verify all five DTBs, KGSL link, and artifact audit. No pass is claimed yet.
- [ ] The two latest dependent DTB identity and bundle-acceptance workflows were skipped because their source build did not produce a successful artifact; this is expected dependency gating, not a successful audit.
- [ ] Flashable boot image, stock ramdisk/AVB preservation, physical bootanimation and HOME are still unverified. Keep device-test/release gate closed.


- [x] Follow-up preboot source readiness #193 / run `51541618838` passed after the NT36xxx GPIO API patch. All source regression tests, production-vs-experiment KGSL boundary checks, BakaSU hook checks, touch-sequence checks and evidence-collector syntax checks passed.
- [ ] Integrated kernel/five-DTB rebuild #227 / run `51541618756` is still running at this update; do not claim compile, DTB or bundle acceptance until it completes.
- [ ] Dual known-good SynThink 5.4 parity #71 / run `51541618734` is still running; compare both 5.4 lineages, not only 5.10 or one 5.4 tree.


## 2026-12-24 — Recovery-flashable test package is now the build target

- [x] Corrected the earlier workflow direction: device testing requires a flashable installer, so packaging is no longer blocked on prior device-boot evidence.
- [x] Added `scripts/synthink/anykernel.sh` using pinned AnyKernel3 commit `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`. It targets the Beryllium boot partition, unpacks the existing boot image, replaces the kernel component, and repacks using the existing ROM ramdisk.
- [x] Installer creates a timestamped full 64 MiB boot-partition backup under `/sdcard/SynThink-backups/` and refuses to write if storage is unavailable, backup fails, or backup size is not exactly 67108864 bytes.
- [x] Installer does not write vbmeta and sets AnyKernel3 `PATCH_VBMETA_FLAG=0` to retain the existing boot-image AVB flags.
- [x] Package includes Image.gz, exactly five Tianma DTBs, the recovery-time selector, AnyKernel3 update-binary and ARM magiskboot. Archive layout places `META-INF` at ZIP root as required by recovery.
- [x] Selector supports the five upstream Linux DTB tuples and the user's recorded legacy vendor recovery tuple only when the FDT model explicitly identifies Beryllium MP v2.1; all other unknown identities fail closed.
- [ ] Recovery-flashable ZIP build #233 / run `51542886894` was queued against the prior packaging revision. A newer rerun is triggered by subsequent root-layout, backup-hardening and source-gate changes; wait for that exact run to pass before downloading.
- [ ] Physical test is the next stage after the ZIP artifact is uploaded: flash from TWRP/OrangeFox with the verified stock boot backup retained, then collect splash, bootanimation completion, HOME, display/touch and root evidence.
- [ ] This package is a test installer, not a claim that the kernel has already booted. Do not flash a failed/incomplete artifact; use only the latest successful run's ZIP.


- [x] Added persistent rollback helper `scripts/synthink/restore_stock_boot.sh`; installer copies it beside the timestamped stock boot backup. It validates the exact 64 MiB image and SHA-256 before restoring the boot partition.
- [x] Installer and rollback helper are both syntax-checked in the source gate and packaged at the AnyKernel3 ZIP root/tools path.
- [ ] Latest package build must include the rollback-helper commit and pass ZIP-root layout checks before a flashable artifact is shared.


- [x] Latest main-only integrated installer build #240 / run `51543212229` started on commit `3c6c1c36efd96f9134255e1978a350e1feea374d`; it uses the corrected ZIP-root AnyKernel3 layout, 64 MiB timestamped backup, persistent restore helper and five-DTB selector.
- [x] Superseded queued build attempts were cancelled; only the latest package build is now active under the updated concurrency policy.
- [ ] Await #240 compile, five-DTB identity checks, AnyKernel3 archive validation and artifact upload. No downloadable flash ZIP is claimed until upload succeeds.


## 2026-12-24 — NVT OEM helper link failure correction

- [x] Build #240 (run `51543212229`) reached final vmlinux link after kernel objects compiled, then failed because `nvt_get_oem_data()` referenced `Init_BootLoader()` and `Resume_PD()` while both helpers were hidden inside `#if BOOT_UPDATE_FIRMWARE`.
- [x] Confirmed both helpers already exist in `nt36xxx_fw_update.c`; this was a preprocessor visibility defect, not missing Novatek protocol implementation.
- [x] Moved only the two shared transport helpers outside the firmware-update compile guard. Firmware erase/program/update routines remain guarded by `BOOT_UPDATE_FIRMWARE`; firmware flashing remains disabled in the Beryllium configuration.
- [ ] Rebuild and verify vmlinux link, five DTBs, AnyKernel3 archive root/layout and artifact upload. No physical boot/bootanimation/HOME result is claimed until device evidence exists.


## 2026-12-24 — Build #241 packaging failure and correction

- [x] Build #241 (run `51547792877`) compiled and linked the kernel successfully; the five Tianma DTBs also built and passed the board-ID, panel, and NT36xxx hardware-port checks.
- [x] Packaging then failed because the pinned upstream AnyKernel3 revision has no root-level `banner` file; the workflow incorrectly treated that optional file as mandatory.
- [x] Updated the packaging step to require `META-INF` and `LICENSE`, copy those required files, and copy `banner` only when present. AnyKernel3's framework tools are still copied into the tools directory.
- [ ] Re-run ZIP packaging, archive integrity/root layout checks, and artifact upload after commit `03b3e193744b622db4b1957824f2d3adc2c51c04`.
- [ ] Device boot, bootanimation, and HOME remain unverified; no ZIP artifact is claimed until upload succeeds.


## 2026-12-24 — Chimera recovery package, ArrowOS boot header and NGK/KGSL integration

### User-provided recovery and ROM references

- [x] Inspected `Chimera-V4-OC844.zip`: root payload is `Image.gz-dtb`, `anykernel.sh`, `banner`, `META-INF/com/google/android/update-binary`, `updater-script`, and `tools/` containing `ak3-core.sh`, `busybox`, `magiskboot`, `magiskpolicy`, and support binaries.
- [x] Corrected SynThink AnyKernel variable names to the lowercase AnyKernel3 contract (`block`, `is_slot_device`, `ramdisk_compression`, `patch_vbmeta_flag`). The custom installer still keeps its full-partition backup and rollback script.
- [x] Recovery ZIP build now stages a root `Image.gz-dtb` (MP v2.1 preseed only); at install time the recovery board-ID selector replaces it with exactly one of the five matching Tianma DTBs. The source `Image.gz` and five DTBs remain inside the ZIP to support this selection.
- [x] Recovery package copies the user-supplied Chimera banner (credit preserved), the pinned AnyKernel3 `META-INF`/tools framework and `magiskboot`. Archive checks require the root `Image.gz-dtb`, banner, installer, five DTBs and rollback helper.
- [x] The ArrowOS ZIP contains `boot.img`, `vbmeta.img`, and the three transfer-list metadata files; it does not include the extracted vendor filesystem payload.
- [x] ArrowOS `boot.img` inspected: Android boot header v1, 4096-byte page size, kernel payload 22,779,258 bytes, ramdisk 1,364,576 bytes, header DTB size 0, image file size 67,092,480 bytes. This supports using AnyKernel3 to unpack/repack the existing boot image while preserving its ramdisk/header; it is not a standalone boot.img generated by this workflow.
- [x] Installer now appends `msm.skip_gpu=1` to the unpacked boot command line before repacking. It is intended to leave MSM DPU/DSI display enabled while preventing DRM MSM from claiming the shared Adreno GPU device. Installer aborts if that command-line change cannot be persisted.
- [x] AVB behavior remains conservative: no vbmeta partition write; original boot is backed up to `/sdcard/SynThink-backups` before writing.

### External source reference: Pierre2324 NGK

- [x] Inspected public source repository [Pierre2324/NGK_android_kernel_xiaomi_sdm845](https://github.com/Pierre2324/NGK_android_kernel_xiaomi_sdm845), branch [`s-caf` at commit `38e0073609646a2163a0b332d56f5b7c4f95ea37`](https://github.com/Pierre2324/NGK_android_kernel_xiaomi_sdm845/tree/38e0073609646a2163a0b332d56f5b7c4f95ea37).
- [x] Reviewed its Beryllium P0 v2, P0 v2.1 and MP v2.1 DTS/DTSI plus the legacy `drivers/gpu/msm` KGSL Kconfig/Makefile and Adreno/Power-control source.
- [x] NGK confirms the legacy Beryllium hardware topology used as reference: Tianma NT36672A panel, Novatek touchscreen at I2C 0x62, reset GPIO32 and IRQ GPIO31; it also carries the EBBG panel path.
- [x] NGK's `drivers/gpu/msm` is a downstream vendor KGSL implementation from an older Android kernel lineage. It is used as a hardware/driver reference, not copied wholesale into Linux 6.18 because its downstream msm-bus and SMMU dependencies are not a drop-in match for this tree.
- [x] Current 6.18 integration uses the pinned [Qualcomm upstream KGSL submodule `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`](https://github.com/qualcomm-linux/kgsl/tree/9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473), with the in-tree/Kbuild and Linux 6.18 API adaptations already covered by the KGSL integration checks.
- [x] Qualcomm KGSL source recognizes the standard `qcom,adreno` GPU binding and includes the Adreno 630 v2 core; current SDM845 DTS provides `qcom,adreno-630.2`, the GMU, IOMMU, OPP table and ZAP-shader reserved-memory node.
- [x] Production config now enables built-in `CONFIG_QCOM_KGSL=y` and `CONFIG_QCOM_KGSL_UPSTREAM=y`. The main build verifies KGSL objects in `built-in.a`, KGSL symbols in the linked kernel and the built-in `msm.skip_gpu` parameter. Each of the five DTBs is additionally checked for the Adreno 630.2/GMU/ZAP bindings.
- [ ] Device runtime acceptance remains pending: confirm vendor firmware files (`a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.mdt` or the firmware names actually requested by the A630v2 descriptor), KGSL probe and `/dev/kgsl-3d0`, vendor ioctl/sysfs compatibility, GPU HAL and sustained graphics operation. The supplied ArrowOS archive did not contain vendor filesystem bytes, so firmware presence cannot be verified from that ZIP.
- [ ] The new KGSL-enabled recovery ZIP must pass CI packaging and be tested on the device. Do not claim bootanimation or HOME until those are observed on the POCO F1.

### Superseding decision — 2026-12-24

The earlier 2026-12-23 decision to keep KGSL disabled in production is superseded. The current test-kernel configuration enables built-in Qualcomm KGSL and the recovery installer enforces the single-owner split with `msm.skip_gpu=1`. This is an intentional KGSL-enabled test build, not a claim that vendor firmware/HAL runtime or boot-to-HOME has passed. Keep the ZIP labeled TEST until device acceptance is recorded.

### Current CI handoff

- [ ] New main build is triggered by the KGSL production-config, AnyKernel installer, five-DTB GPU-binding and package changes. Confirm all source tests, LLVM compile, KGSL archive/link checks, five DTB checks, ZIP integrity and artifact upload before providing the new test artifact.
- [ ] Physical acceptance remains: POCO splash -> Android bootanimation completes -> launcher/HOME foreground. Compile/link and a successful ZIP test are not runtime acceptance.


### AnyKernel3 image-selection precedence fix — 2026-12-24

- [x] The pinned AnyKernel3 core scans `Image.gz` before `Image.gz-dtb`. Keeping both at the package root would cause it to flash the source kernel without the selected FDT.
- [x] Installer now runs the five-board selector first, then moves `Image.gz` to `tools/Image.gz.kernel-source` before `write_boot`. This leaves only the selected root `Image.gz-dtb` in AnyKernel3's image search order.
- [x] Added a regression check requiring the order: DTB selector -> move source Image.gz -> `write_boot`. The recovery ZIP acceptance audit repeats the same check.
- [ ] The replacement build must pass source tests, KGSL link checks, five DTB checks, package audit and artifact upload before the ZIP is treated as ready for device testing.

- [x] Boot/AVB source and image-inspector audit #65 passed on commit `4036528ecabe90cb21b29b368f6d8bcb62301b7d`; the new AnyKernel image-order regression is included in its source test run. This is source/image inspection evidence, not a physical boot or boot-to-HOME result.

- [x] ArrowOS `vbmeta.img` inspected separately: AVB0 header v1.0, 4096 bytes, algorithm type 2, flags field `3`. The recovery installer does not write the vbmeta partition; no vbmeta change is needed for this supplied image.

- [x] Final preboot source readiness gate #217 passed on commit `73d799655956d181b6592f9fa8bd7b04580480ee`; this includes the KGSL production configuration, single-owner installer guard and Image.gz/Image.gz-dtb ordering regression.
- [ ] Build #259 and KGSL link-check #14 are the active build validations for this revision.

- [x] Known-good reference workflow #72 passed: both pinned SynThinkV1-5.4 and SynThink-5.4 source trees were compared against 6.18 for Tianma panel commands/timing, touchscreen, regulator, display and SMMU parity. [Run #72](https://github.com/synarwars/SynThink-6.18/actions/runs/51547792893).

- [x] Cross-reference rerun #73 passed after KGSL production config was enabled; both SynThinkV1-5.4 and SynThink-5.4 comparisons remain green. [Run #73](https://github.com/synarwars/SynThink-6.18/actions/runs/51636450625).

- [x] GPU OPP table checked in `sdm845.dtsi`: current upstream Adreno 630.2 table tops at 710 MHz. No 805 MHz overclock was introduced in this bootability pass; keep the stock OPP/fuse behavior until KGSL firmware and thermal runtime are verified.
