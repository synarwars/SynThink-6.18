# SynThink 6.18 — engineering progress ledger

Last updated: 2026-12-22
Branch: `main`
Current source baseline: upstream Linux stable v6.18.70
Device: Xiaomi POCO F1 (beryllium), Qualcomm SDM845

This file is the active progress ledger. Update it as implementation and validation evidence changes. Do not use README as the project-status record.

## Confirmed complete

- [x] Full upstream Linux v6.18.70 source tree imported into the repository.
- [x] Official kernel.org LLVM/Clang 23.1.8 toolchain workflow exists.
- [x] LLVM 23.1.8 was previously verified on GitHub Actions: compiler/linker versions, AArch64 backend, ARM64 defconfig and prepare passed. This was a toolchain check, not a device kernel build.
- [x] POCO F1 common DTS and both panel variants are present:
  - `sdm845-xiaomi-beryllium-common.dtsi`
  - `sdm845-xiaomi-beryllium-ebbg.dts`
  - `sdm845-xiaomi-beryllium-tianma.dts`
- [x] Both beryllium DTB targets are listed in the Qualcomm DTS Makefile.
- [x] Device partition/mount baseline from user-provided Termux output is recorded in `DEVICE-BASELINE.md`.
- [x] BakaSU is pinned as a Git submodule at exact revision `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`; `.gitmodules` points to `https://github.com/Baka-SU/BakaSU.git`.
- [x] `drivers/kernelsu` symlink points to `../KernelSU/kernel`.
- [x] `drivers/Kconfig` sources `drivers/kernelsu/Kconfig`; `drivers/Makefile` builds `kernelsu/` for `CONFIG_KSU`.
- [x] Beryllium config fragment exists at `arch/arm64/configs/synthink_beryllium.config` with built-in KSU, Manual Hook, KALLSYMS_ALL and the Linux 6.18-compatible manual setresuid/sys_read hook choices.
- [x] Manual Hook source sites are present in `fs/stat.c`, `fs/exec.c`, `fs/open.c`, `fs/read_write.c`, `kernel/reboot.c`, and `kernel/sys.c`. BakaSU automatic input-handler hook is selected; no manual input.c patch is intended.
- [x] Upstream display drivers exist for both POCO F1 panels: `panel-ebbg-ft8719.c` and `panel-novatek-nt36672a.c`.
- [x] Device config fragment requests built-in `DRM`, backlight class, MSM DRM, both panels, and both touch drivers. Final retention still awaits CI.
- [x] Upstream touch drivers support both DT compatibles: `edt-ft5x06.c` supports `focaltech,ft8719`; `novatek-nvt-ts.c` supports `novatek,nt36672a-ts`.
- [x] SUSFS is not enabled or backported; Tracepoint Hook is not selected.
- [x] Manager APK remains a separate userspace artifact, not part of the kernel image.

## Fixed after CI findings

- [x] Run #19 exposed an unterminated `CONFIG_KSU_MANUAL_HOOK` preprocessor block in `kernel/reboot.c`. Removed the unintended outer conditional around normal reboot syscall declarations/body; retained the guarded BakaSU hook call.
- [x] Run #19 exposed an invalid `fd` reference in the `newfstatat` syscall hook in `fs/stat.c`. Removed that invalid return-hook call; the fd-based `newfstat` and `fstat64` return hooks remain.
- [ ] Re-run full BakaSU-enabled kernel build after source/config fixes. Run #26 failed at the `CONFIG_DRM_MSM=y` assertion, before kernel/DTB compilation. Its final `.config` retained `CONFIG_DRM=y`, both panel drivers and both touch drivers as built-in, but Kconfig reduced `CONFIG_DRM_MSM=y` to `CONFIG_DRM_MSM=m`. The workflow's next run prints the tristate dependency inputs (`ARCH_QCOM`, `COMMON_CLK`, `IOMMU_SUPPORT`, `OF`, `PM`, and optional Qualcomm services) to identify the exact dependency limiting MSM DRM.
- [ ] Confirm the BakaSU `manual_hook_check.mk` completes without missing/incompatible hook errors.
- [ ] Confirm final merged `.config` contains required KSU, display, panel and touchscreen settings, and does not enable SUSFS or Tracepoint Hook.
- [ ] Confirm `Image.gz` and both beryllium DTBs are generated and non-empty.

## Still pending — do not mark complete until evidence exists

- [ ] Successful complete BakaSU-enabled ARM64 kernel build on the pinned LLVM toolchain.
- [ ] Review all BakaSU hook call sites against the pinned submodule implementation and Linux 6.18 syscall signatures.
- [ ] Validate the final beryllium configuration for the target ROM and required device subsystems.
- [ ] Inspect the device's boot image header, page size, cmdline, DTB/DTBO placement, AVB/vbmeta behavior and packaging requirements.
- [ ] Validate EBBG and Tianma display/panel initialization on-device.
- [ ] Validate both touchscreen variants (NVT and FTS), including DT2W independently. The upstream drivers are present and now requested built-in; runtime/gesture operation is not yet verified.
- [ ] Validate suspend/resume, thermal behavior, CPU/GPU frequency control, storage, and interactive smoothness.
- [ ] Package a boot image only after the kernel and DTBs pass build checks and the boot-chain details are confirmed.
- [ ] Do not flash or label an image bootable until packaging and device boot/display/touch tests pass.

## Latest CI evidence

- Run #15 previously passed LLVM toolchain installation and generic ARM64 `defconfig`/prepare only.
- Run #19 failed during the BakaSU-enabled kernel compile:
  - `kernel/reboot.c:746`: unterminated conditional directive.
  - `fs/stat.c:576`: undeclared identifier `fd`.
- Both source defects have now been corrected in commits:
  - `f1b10bd3548a6590ea228b61888b0ae068a2507c` — reboot preprocessor scope.
  - `ae47f7aecfb0f9bf247ad9d546725d37222b7d5f` — invalid newfstatat fd hook.
- Run #21 was superseded by later configuration/CI updates before its final result could be used as validation.
- Run #23 failed during config validation: `CONFIG_DRM_MSM=y` was requested while its parent `CONFIG_DRM` remained `m`, so Kconfig could not retain the built-in selection. The fragment now promotes `CONFIG_DRM=y` and `CONFIG_BACKLIGHT_CLASS_DEVICE=y`; the workflow asserts both prerequisites.
- Run #25 failed at final merged-config assertions; it did not reach kernel or DTB compilation.
- Run #26 exposed the precise failure: `CONFIG_DRM_MSM` was reduced to `m` although the fragment requested `y`; the other displayed device and BakaSU options were retained. No compile was attempted. The next CI run prints all tristate dependencies before asserting.

## Latest repository audit — 2026-12-22

- [x] Verified the `KernelSU` gitlink points to the exact BakaSU commit `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`.
- [x] Verified `drivers/kernelsu` is a Git symlink (mode `120000`) whose target is `../KernelSU/kernel`.
- [x] Verified `drivers/Kconfig` sources `drivers/kernelsu/Kconfig` and `drivers/Makefile` includes `kernelsu/` when `CONFIG_KSU` is set.
- [x] Verified all required manual hook identifiers exist in their Linux 6.18 source files: stat/newfstat/fstat64 in `fs/stat.c`; execveat/post_execveat in `fs/exec.c`; faccessat in `fs/open.c`; sys_read in `fs/read_write.c`; sys_reboot in `kernel/reboot.c`; setresuid in `kernel/sys.c`.
- [x] Verified the pinned BakaSU source contains `kernel/tools/manual_hook_check.mk`; its Kbuild includes this checker when `CONFIG_KSU_MANUAL_HOOK` is selected. The checker is therefore expected to reject missing or incompatible hook markers during the kernel build.
- [x] Verified the workflow initializes submodules recursively, checks the pinned BakaSU revision and symlink, merges the beryllium config, asserts the required final config values, and requests `Image.gz dtbs`.
- [ ] Run #25 has not yet completed; no build success or generated artifact is claimed from it.

## Evidence rule

A source file, config fragment, successful Kconfig merge, or a successful generic toolchain check is not proof of a complete device kernel. Keep the state of source integration, configuration validation, full compilation, image packaging, and on-device boot testing separate.
