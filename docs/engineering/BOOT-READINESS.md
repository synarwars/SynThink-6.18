# SynThink-6.18 Beryllium boot readiness

Last update: 2026-12-23
Target: POCO F1 (beryllium), SDM845, Android 13
Working branch: `main` (no additional branches)

## Verified in CI

- [x] CI #192 (run `51286518290`, commit `6f49935f312f5345e39d5286170020eabaae5f63`) passed all 23 steps.
- [x] LLVM 23.1.8 ARM64 kernel build and final `Image.gz` link passed.
- [x] Built-in DRM MSM parameter metadata check passed for `msm.skip_gpu`.
- [x] EBBG and Tianma compiled DTBs passed static panel/touch/I2C checks.
- [x] Build manifest path/hash checks and artifact upload passed.
- [x] Artifact: `17642343698`, SHA-256 `79e9f74c2d157196e2e629ddbcf5760030ca1eb61f6c2d6eb3b3e96d0a0e1c23`.

## Still blocking a safe boot candidate

- [ ] Reconstruct the real boot image using the exact working ROM boot partition layout; inspect header version, page size, kernel/ramdisk sizes, cmdline, ramdisk contents and compression.
- [ ] Inspect `vendor_boot`/bootconfig availability and content, DTBO table/selection and AVB/vbmeta chain. Current `verify_boot_cmdline.py` checks only the embedded boot-header cmdline and does not establish the final bootloader-composed command line.
- [ ] Confirm the exact panel variant selected by the device's DTBO/boot chain (EBBG vs Tianma) rather than choosing based only on two compiled DTBs.
- [ ] Obtain authoritative vendor values for KGSL 844 MHz and 144 MHz OPP levels, voltage and bandwidth. No guessed OPPs.
- [ ] Prove `msm.skip_gpu=1` on the real boot path; DRM MSM must retain DPU/DSI display while KGSL alone owns and probes the GPU node.
- [ ] Validate A630v2 ZAP/GMU firmware startup and exact Android KGSL ioctl/sysfs ABI plus vendor gralloc/HWC/GL compatibility.
- [ ] Validate touch, backlight, Binder, storage/encryption, SELinux and Android userspace startup.
- [ ] Physical acceptance: POCO splash -> Android bootanimation -> launcher/home, with working display/touch and stable graphics.

## Release and safety rules

- [ ] No flashable boot.img or recovery ZIP is currently approved.
- [ ] The CI artifact is a kernel build artifact (Image.gz, DTBs and build metadata), not a flashable package.
- [ ] Keep KGSL experiment isolated; do not merge it into main before runtime ownership and Android userspace compatibility pass.
- [ ] Do not flash this experiment build. Preserve the known-good 4.9.337-Chimera-V4 rollback kernel.
- [ ] Do not mark bootanimation or homescreen as passed without direct device evidence.

## Next engineering actions

1. Resolve the boot-chain evidence gap before packaging: obtain/reconstruct the exact boot/vendor_boot/DTBO/vbmeta inputs and run the inspectors against those real bytes.
2. Extend validation to bootconfig/vendor_boot and report both embedded cmdline and bootconfig sources separately; do not infer a token from the kernel build alone.
3. Complete vendor GPU ABI/OPP audit and runtime single-owner design before any candidate boot.
4. Only then create a reversible test boot package and validate on hardware through bootanimation and launcher.

## Boot-chain validator implementation — 2026-12-23

- [x] Added `scripts/synthink/verify_boot_chain.py` to inspect the real boot.img, optional vendor_boot and optional DTBO inputs together.
- [x] The checker collects parameter sources separately: boot.img cmdline, vendor_boot cmdline, and vendor_boot v4 bootconfig.
- [x] Added Linux bootconfig footer validation using the kernel-defined `#BOOTCONFIG\n` trailer, payload size and additive checksum; malformed footer/size/checksum is rejected.
- [x] The checker rejects missing, conflicting or duplicate `msm.skip_gpu` settings across the supplied boot argument sources. It reports DTBO table entries but explicitly does not guess which overlay the bootloader selects.
- [x] Added unit tests for valid bootconfig footer, missing footer, wrong size and checksum mismatch.
- [x] CI #194 (run `51287769982`, commit `e650ca2c8b0edffcff337cdd3425dad5c8dff07b`) completed checkout, KGSL preparation and the boot-inspector/source-invariant test step successfully; the new bootconfig regression tests are included in that passing test step.
- [x] CI #194 (run `51287769982`, commit `e650ca2c8b0edffcff337cdd3425dad5c8dff07b`) completed successfully, including LLVM setup, ARM64 build/link and artifact publication (artifact `17643940750`, SHA-256 `21ca87a91004d6b996e5c3d22c40013f1c847c6f9dc078f81e763edea8d56099`).
- [ ] The checker has not been run against actual Beryllium boot/vendor_boot/DTBO partition bytes. No physical boot chain has been supplied to this workspace in this session.
- [ ] AVB/vbmeta verification, bootloader DTBO selection, runtime GPU ownership, firmware/HAL, and physical bootanimation/home remain open release gates.


## Dedicated boot-chain CI added — 2026-12-23

- [x] Added active workflow `.github/workflows/beryllium-boot-chain-audit.yml` (workflow ID `465153947`) on `kgsl-port-experiment`.
- [x] Workflow is push-triggered for inspector/test changes and supports manual execution with paths for known-good `boot.img`, optional `vendor_boot.img`, `dtbo.img`, and optional candidate boot image.
- [x] It runs the complete inspector regression suite, structurally inspects supplied partition images read-only, and requires exactly one `msm.skip_gpu=1` in the candidate boot argument sources when a candidate image is supplied.
- [x] It publishes JSON reports and an explicit limitations/status report; it never repacks or flashes an image.
- [x] Workflow run `51289376184` started on commit `797bb89a0941c60d8880df446b5f3bf56f79df69`; at last poll checkout was still running and test/evidence steps had not started.
- [ ] First complete run and test result pending.
- [ ] Real boot/vendor_boot/DTBO files are not present in the current repository evidence paths. Without them the workflow cannot inspect the actual ROM boot chain.
- [ ] AVB/vbmeta, bootloader-selected DTBO, KGSL/DRM runtime, panel/backlight/touch, Android userspace, bootanimation and homescreen remain unverified.


## Dedicated boot-chain audit CI — first successful run

- [x] Workflow `.github/workflows/beryllium-boot-chain-audit.yml` run `51289564272` passed all steps: https://github.com/synarwars/SynThink-6.18/actions/runs/51289564272
- [x] Recursive submodule checkout, pinned KGSL preparation and all 46 inspector/source tests passed.
- [x] Audit artifact `17642269768` was uploaded (342 bytes; SHA-256 `e0e341e519840c3ff5da950094e450b11e36026231f1666b6edd1dae18f43faa`).
- [ ] No actual partition image was available at the configured evidence paths, so the report explicitly records missing boot.img, vendor_boot.img, dtbo.img and candidate boot.img. This successful CI run validates the workflow and tests only, not the real Beryllium boot chain.
- [ ] No AVB/vbmeta or bootloader DTBO selection validation; no physical KGSL/DRM, panel, touch, bootanimation or homescreen proof.


## Runtime boot-to-home evidence gate — 2026-12-23

- [x] Added `.github/workflows/beryllium-runtime-acceptance.yml` for manual validation of captured POCO F1 runtime evidence.
- [x] Added `scripts/synthink/verify_runtime_acceptance.py` with unit tests for boot completion, bootanimation, foreground HOME, display, touchscreen and fatal-kernel diagnostics.
- [x] Required evidence files: `getprop.txt`, `activity.txt`, `home-resolver.txt`, `surfaceflinger.txt`, `logcat.txt`, `dmesg.txt`, and `input-devices.txt`.
- [x] Initial run `51290258848` exposed incorrect regex escaping in the runtime parser. Parser/getprop spacing fixes and regression coverage were added; follow-up run `51290480100` passed the parser tests and workflow. Artifact `17644361409` was uploaded.
- [ ] Run `51290480100` had no `device-evidence/runtime` directory and explicitly reported BLOCKED; passing this CI means only that the validator tests/workflow pass, not that the phone booted.
- [ ] No device capture has been validated yet. The script is an evidence parser, not an emulator and not a remote phone boot test.
- [ ] Do not mark bootanimation or HOME passed until a real capture from the Beryllium device passes the workflow.


## Post-build artifact gate — 2026-12-23

- [x] Added `beryllium-artifact-gate` as a dependent job in `.github/workflows/llvm-toolchain.yml`; it downloads the exact artifact from the same successful build run.
- [x] Static checks cover gzip and AArch64 Image magic, FDT headers and `dtc` parsing for both panel DTBs, 19 required Android 13/BakaSU/DRM/KGSL/display/touch config values, linked GPU/DRM/skip_gpu symbols, and all five manifest hashes.
- [x] The gate does not create a boot.img/recovery ZIP and cannot prove physical boot.
- [x] End-to-end build plus artifact gate run `51290613950` passed both jobs. Kernel artifact `17644336909` and static gate report `17644219791` were uploaded. No boot.img or flashable ZIP was generated.
- [ ] Actual boot/vendor_boot/DTBO/vbmeta evidence, selected panel, GPU runtime ownership/firmware/HAL, Android userspace, bootanimation and homescreen are still unverified.
- [ ] Not approved for flashing or merge to `main`; retain 4.9.337-Chimera-V4 rollback.


## Latest runtime acceptance improvements — 2026-12-23

- [x] Runtime proof now verifies the actual device codename is `beryllium` and running kernel release is Linux `6.18.70`; a capture from the 4.9.337-Chimera-V4 fallback is rejected.
- [x] Added root-only read-only collector `scripts/synthink/collect_runtime_evidence.sh`. It captures the minimal eight required text files, filters BootAnimation-only logcat, filters kernel diagnostics and redacts MAC addresses.
- [x] Added collection instructions in `docs/engineering/DEVICE-EVIDENCE-COLLECTION.md`; warns not to publish raw boot images or unfiltered logs in this public repository.
- [x] Runtime CI run `51291935212` passed shell syntax and all 9 parser regression tests.
- [ ] Run `51291935212` did not find `device-evidence/runtime`, so device acceptance remains BLOCKED. The run is only proof that the collector syntax and validator tests pass.
- [x] Build artifact gate run `51290613950` passed Image.gz gzip/AArch64 magic, DTB headers and dtc parsing, config, linked symbol and manifest hash checks.
- [ ] Review nonfatal `dtc` duplicate-unit-address warnings in GeniQUP nodes and verify the actual selected panel/DTBO on hardware.
- [ ] No physical POCO logo → bootanimation → launcher/home test, no KGSL/DRM runtime binding proof, and no flashable boot package. Do not merge KGSL to `main` or flash experimental artifacts; retain 4.9.337-Chimera-V4 rollback.


## GENI QUP alias warning audit — 2026-12-23

- [x] Explained duplicate-unit-address warnings as alternate Qualcomm GENI SE I2C/SPI/UART nodes sharing the same register base, rather than three simultaneously active controllers.
- [x] Base SDM845 aliases QUP14/QUP15 are disabled. Each Beryllium panel DTS enables `i2c14` only; SPI/UART aliases remain disabled.
- [x] Added a source regression test for those invariants. Boot-chain audit run `51292295364` passed all 62 tests.
- [ ] Actual runtime probe of I2C14, touchscreen and selected panel remains unverified.
- [ ] Latest LLVM build run `51292295362` was still pending/in progress at this update.


## Recovery-side failure evidence hardening — 2026-12-23

- [x] Recovery collector syntax failure from run `51292782147` was traced to an extra `done`; fixed in commit `7115bf1dafa326f75358a4e5a86373fb440b517a`.
- [x] The pstore loop now tolerates unmatched shell globs and skips empty files, which is important for Android recovery's `/system/bin/sh`.
- [x] Added regression tests for the Python previous-boot analyzer and a fixture-driven shell collector test; CI runs both.
- [x] Documented the recovery procedure and private evidence sharing in `DEVICE-EVIDENCE-COLLECTION.md`.
- [ ] Latest recovery collector test, boot-chain audit and LLVM build must complete successfully before the fix is considered CI-verified.
- [ ] No pstore/last_kmsg from an actual failed SynThink boot is present; failure stage remains unknown.
- [ ] Do not retry flashing based on guesswork. A passing shell/parser test does not demonstrate that the kernel boots, reaches bootanimation or launches HOME.


## Recovery-side logo-failure triage — 2026-12-23

- [x] Added a recovery-safe, read-only pstore collector and analyzer. It distinguishes previous-boot logs from recovery's own dmesg.
- [x] Dedicated recovery workflow `51293008110` passed shell syntax and all 8 collector/analyzer regression tests.
- [x] No pstore/last_kmsg was present in CI; report status is BLOCKED, not a clean boot.
- [x] Boot-chain audit `51292990044` passed all 70 source/inspector tests.
- [ ] A fatal signature in real previous-boot pstore would fail the triage workflow and block another test attempt pending diagnosis.
- [x] Build run `51292990050` completed successfully and its dependent static artifact gate passed. Artifacts: kernel `17644104312`, gate report `17644648695`.
- [ ] No physical 6.18.70 boot, bootanimation, foreground HOME, or actual touch/display runtime proof yet.


## GPU-aware Android boot acceptance — 2026-12-23

- [x] Runtime validator now requires effective `msm.skip_gpu=1`, a present KGSL device node and sysfs device, the KGSL platform driver bound, and DRM card0, alongside Android bootanimation/HOME/display/touch checks.
- [x] Boot-chain audit run `51293655166` passed 75 source/inspector tests.
- [x] Build + artifact gate run `51292990050` passed. It is a compile/static-artifact result only; it is not a phone boot result.
- [ ] Runtime collector integration test first failed because its cmdline source was hard-coded in the collector; `PROC_CMDLINE` is now honored and the test fixture newline corrected. Latest rerun `51293726877` remains pending.
- [ ] Latest runtime acceptance run `51293382692` ran 13 passing validator tests but failed the evidence step because no real `device-evidence/runtime` directory was supplied. This fail-closed result is expected; no physical boot evidence was provided.
- [ ] No real 6.18.70 bootanimation, HOME, GPU runtime binding, or touchscreen evidence; no flashable package approved. Preserve 4.9.337-Chimera-V4 rollback.


## Runtime GPU ownership gate — 2026-12-23

- [x] Runtime acceptance requires exactly one `msm.skip_gpu=1` in the effective kernel command line.
- [x] Runtime evidence requires KGSL char device + sysfs device + bound `kgsl-3d0` platform driver and DRM `card0`, in addition to bootanimation, SurfaceFlinger, foreground HOME and touchscreen evidence.
- [x] Collector regression test and validator tests passed in run `51293751931` (14 tests total). The acceptance job correctly failed closed because `device-evidence/runtime` was absent.
- [x] Boot-chain audit `51293655166` passed 75 tests, but no original boot.img, DTBO or candidate image was supplied; this is not a boot-chain pass.
- [x] LLVM build/artifact-gate run `51293488366` passed both jobs. Kernel artifact `17646127634` (18,146,783 bytes; SHA-256 `abea618b9902fbdbe3b4bb134ca32e3f406a8c8c5a8f1c3783a20fecacccfa3e`); static report `17645657328` (498 bytes).
- [ ] Physical POCO F1 6.18.70 boot, panel/DTBO selection, GPU firmware/HAL runtime, bootanimation and HOME remain unverified. No package approved for flashing; keep 4.9.337-Chimera-V4 rollback.


## Bootanimation and display proof tightened — 2026-12-23

- [x] Runtime validator requires a BootAnimation completion message and stopped bootanim service.
- [x] SurfaceFlinger must report an active/connected display, not merely a display entry.
- [x] Run `51294089562` passed all 16 parser/collector regression tests.
- [ ] Device-acceptance step in that run correctly failed closed because `device-evidence/runtime` is absent. No real bootanimation/display/HOME evidence yet.
- [x] LLVM build plus artifact gate run `51293488366` passed. Static artifact validation cannot replace physical boot.


## Private stock boot-chain capture and latest CI — 2026-12-23

- [x] Added read-only `collect_boot_chain_images.sh` to dump the current known-working ROM's `boot` and `dtbo` partitions, plus optional `vendor_boot`/`vbmeta` partitions, into local storage for private analysis. It does not write to block devices.
- [x] The boot-chain audit workflow checks the new collector's shell syntax. Run `51294146639` passed 77 Python tests and all workflow steps.
- [ ] No actual partition images have yet been supplied; boot header, ramdisk, DTBO selection and AVB chain remain uninspected.
- [x] Runtime acceptance tests now require BootAnimation completion, active/connected SurfaceFlinger display, foreground HOME, touch, exactly one `msm.skip_gpu=1`, KGSL device/sysfs/bound driver and DRM card0. Run `51294089562` passed all 16 parser/collector tests.
- [ ] Run `51294089562` deliberately failed the final acceptance step because no real `device-evidence/runtime` directory was present. This is not a physical boot failure; it means the phone has not supplied evidence.
- [x] LLVM kernel build and dependent static artifact gate run `51293488366` both passed; artifact `17646127634` and gate report `17645657328` were published. Neither is a flashable package.
- [ ] Physical POCO splash → bootanimation → launcher/home remains unverified. No flashable package approved; retain 4.9.337-Chimera-V4 rollback and do not merge KGSL to `main`.

## First-stage Android boot config gate — 2026-12-23

- [x] Added required built-in config checks for initrd + gzip ramdisk, devtmpfs and mount, proc/sysfs/tmpfs, input/evdev, network/Unix/IPv4, MSM serial console, memcg, SELinux and ext4 security.
- [x] Full build and artifact-gate run 51294471257 passed: all 37 required config checks, both DTB parses, linked symbols and 5 manifest hashes.
- [ ] A passing config gate is not physical boot proof. The real POCO F1 must still reach Android bootanimation and foreground HOME with active display, touch and working KGSL/DRM ownership.


## Android first-stage boot configuration preflight — 2026-12-23

- [x] Artifact gate now checks 18 additional first-stage boot options (initrd/gzip, devtmpfs, procfs/sysfs/tmpfs, input/evdev, UNIX/network, Qualcomm serial console, memcg, SELinux and ext4 security).
- [x] Manually inspected `.config` from previous successful artifact `17646127634`; all 18 additional options were enabled.
- [x] Run `51294471257` completed with both build and stricter artifact gate successful; report artifact `17647130396`, kernel artifact `17646640578`.
- [ ] Configuration checks remain static; they do not prove first-stage init mounts the actual ROM partitions or that the phone reaches bootanimation/HOME.


## KGSL branch consolidation update — 2026-12-23

- [x] The KGSL compile/link candidate and pinned Qualcomm KGSL source are now on `main`; the dedicated main workflow completed successfully in run `51302352115` (commit tested: `932e2987c8675783cb6ffb81e25c26b0deca3137`).
- [x] The main workflow passed source preparation, regression tests, LLVM setup, configuration, ARM64 Image.gz/DTB build, KGSL archive verification, vmlinux link verification, built-in `msm.skip_gpu` metadata verification and artifact upload.
- [x] Boot-chain audit, runtime acceptance and recovery-evidence workflows/tools are already present on main. Stock-evidence workflow now targets main.
- [x] Branch-only source audit review found the v2 `audit_kgsl_candidate.py` was obsolete: it explicitly expected KGSL not to be linked in-tree. It was not retained; the integrated archive/link verifiers are the authoritative checks.
- [x] Existing main boot-chain manifest and progress/readiness documents already contain the evidence and historical CI results; no duplicate or stale copies were imported.
- [ ] CI success is compile/link evidence only. It does not prove the POCO F1 passed the splash, Android bootanimation or HOME.
- [ ] The KGSL branch refs remain present pending deletion through GitHub branch controls; the current GitHub integration available here can inspect and update files/refs but does not expose a branch-delete action.


## 2026-12-24 main-branch recheck

- [x] Confirmed the five NGK board IDs at pinned source commit `38e0073609646a2163a0b332d56f5b7c4f95ea37`: 60, 60, 61, 62 and 69 for P0 v2, P0 v2.1, P1 v2.1, P2 v2.1 and MP v2.1.
- [x] Reconciled the legacy NGK/Akedore `qcom,kgsl-3d0` node with the newer Qualcomm KGSL standard binding already present in Linux 6.18 (`qcom,adreno-630.2` + `qcom,adreno-gmu-630.2`). Do not add a duplicate GPU node.
- [x] Keep DRM MSM built-in for DPU/DSI and use `msm.skip_gpu=1` for single GPU ownership by KGSL.
- [x] Build #259 compiled and linked the kernel image but failed the post-link audit due to an incorrect assumption about the name of the archive member; the validator has been corrected.
- [ ] Build #261 / KGSL #16 corrected archive and vmlinux-symbol verification pending.
- [ ] Five DTB validation and recovery ZIP artifact publication pending.
- [ ] Device runtime probe and physical boot acceptance (POCO logo -> bootanimation -> HOME) remain pending. No runtime success is claimed.


## Uploaded recovery/ROM reference inspection — 2026-12-24

- [x] `Chimera-V4-OC844.zip` inspected directly: standard AnyKernel3 script targets `/dev/block/bootdevice/by-name/boot`, uses `dump_boot` then `write_boot`, `ramdisk_compression=auto`, and `patch_vbmeta_flag=auto`. It contains root `Image.gz-dtb`, `META-INF/com/google/android/update-binary`, and `tools/magiskboot`.
- [x] `ArrowOS.zip` contains a boot image with Android boot header v1, page size 4096, and compressed ARM64 kernel reporting `4.9.337-Etude-Op.13-No.2-g7c7048d2`.
- [x] The uploaded ArrowOS archive contains transfer-list metadata but no complete extracted vendor filesystem or vendor firmware payload. It therefore does not prove that a Linux 6.18 KGSL/Android vendor ABI will work on this ROM.
- [ ] Treat the 6.18 recovery ZIP as a TEST artifact until vendor/firmware and Android GPU HAL compatibility are established. Do not claim it is safe for the supplied 4.9.337 base solely because the ZIP packages correctly.


## CI #261 failure analysis and immediate fixes — 2026-12-24

- [x] Kernel build and all five Tianma DTB compilations completed successfully in run `51644008828` (Build #261).
- [x] Build #261 then failed its inline GPU/DTB validator because the traversal only recorded nodes carrying a `compatible` property. The `gpu/zap-shader` child is intentionally an unlabelled node, so the validator falsely reported that the ZAP node was absent. Fixed traversal to record every node and collect `compatible` only when present.
- [x] KGSL link-check #16 (run `51644008841`) compiled and linked Qualcomm KGSL: 84 archive members, 570 KGSL symbols in `vmlinux.unstripped`, 569 in `vmlinux`, 559 System.map entries; built-in `msm.skip_gpu` parameter and DRM GPU registration gate all passed.
- [x] KGSL #16's final failure was stale DTB filenames from an earlier EBBG/Tianma build layout. Replaced them with the current five Beryllium Tianma DTB targets and compile checks.
- [x] Recovery workflow correction committed: `8b7b77699aaa707377b5daac05c0f356c8fd2895`.
- [x] KGSL workflow correction committed: `c6dc7f911cdc1ffb8f6e54c98c77782925b8b727`.
- [ ] Build #262 must pass GPU/GMU/ZAP plus touch/panel validation and publish the recovery ZIP.
- [ ] KGSL #17 must complete its compile/link and five-DTB existence checks.
- [ ] Runtime GPU firmware probe, vendor HAL/ABI, Android bootanimation and launcher remain unverified.


## Final installer parity and rerun — 2026-12-24

- [x] Matched Chimera AnyKernel3 AVB behavior: `patch_vbmeta_flag=auto` (was previously hard-coded to `0`).
- [x] KGSL link workflow now watches Beryllium DTS and DTSI changes, not just driver/config files.
- [x] Build #262 was cancelled by the subsequent installer correction before it reached DTB validation; it is not a pass/fail result.
- [ ] Build #263 (run `51647671579`) is the current recovery bundle run on commit `70b980ded78608a6ab2e3628a587bd59eb7f02fd`.
- [ ] KGSL #18 (run `51647677567`) is queued on commit `abf4c4f7b0ba76dec9e1b3c7c11629da0bdb8415`; KGSL #17 is the previous run and may be superseded by concurrency.
- [ ] No recovery ZIP artifact has been published by these reruns yet.
