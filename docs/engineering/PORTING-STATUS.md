# SynThink 6.18 — engineering progress ledger

Last updated: 2026-12-22
Branch: `main`
Current source baseline: upstream Linux stable v6.18.70
Device: Xiaomi POCO F1 (beryllium), Qualcomm SDM845

This file is the active progress ledger. Update it as implementation and validation evidence changes. Do not use README as the project-status record.

## Confirmed complete

- [x] Full upstream Linux v6.18.70 source tree imported into the repository.
- [x] Official kernel.org LLVM/Clang 23.1.8 toolchain workflow exists.
- [x] LLVM 23.1.8 previously passed compiler/linker version, AArch64 backend, ARM64 defconfig and prepare checks. This is not a device kernel build.
- [x] POCO F1 common DTS and both panel variants are present; both DTB targets are listed in the Qualcomm DTS Makefile.
- [x] Device partition/mount baseline from user-provided Termux output is recorded in `docs/engineering/DEVICE-BASELINE.md`.
- [x] BakaSU submodule is pinned to `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`; `drivers/kernelsu` links to `../KernelSU/kernel`.
- [x] Kconfig and Makefile wire BakaSU into the kernel build.
- [x] Manual Hook call sites are present in `fs/stat.c`, `fs/exec.c`, `fs/open.c`, `fs/read_write.c`, `kernel/reboot.c`, and `kernel/sys.c`; automatic input-handler hook is selected.
- [x] Both POCO F1 panel drivers and both supported touch drivers are present upstream.
- [x] SUSFS and Tracepoint Hook are not enabled. Manager APK remains separate from the kernel image.

## Fixed after CI findings

- [x] Run #19 reboot preprocessor scope issue fixed in `kernel/reboot.c` (commit `f1b10bd3548a6590ea228b61888b0ae068a2507c`).
- [x] Run #19 invalid `fd` reference in the `newfstatat` hook fixed in `fs/stat.c` (commit `ae47f7aecfb0f9bf247ad9d546725d37222b7d5f`).
- [x] Run #23 prerequisite corrected: `CONFIG_DRM=y` is now requested so built-in MSM DRM is eligible.
- [x] Run #27 identified the remaining tristate cause: `CONFIG_QCOM_LLCC=m` and `CONFIG_QCOM_OCMEM=m`. The MSM DRM Kconfig depends on each being either built-in or disabled; module-valued dependencies cap `DRM_MSM` at `m`.
- [x] Beryllium config now requests `CONFIG_QCOM_LLCC=y` and `CONFIG_QCOM_OCMEM=y`; CI asserts both after `olddefconfig`.

## Current validation — not yet complete

- [ ] Run #28 must confirm `QCOM_LLCC=y`, `QCOM_OCMEM=y`, and `DRM_MSM=y` survive `olddefconfig`.
- [ ] Full BakaSU-enabled ARM64 `Image.gz` and both DTBs compilation must complete successfully.
- [ ] Confirm `manual_hook_check.mk` completes without missing or incompatible hook errors.
- [ ] Review every BakaSU hook call site against the pinned source and Linux 6.18 syscall signatures.
- [ ] Validate final device configuration against the target ROM and all required subsystems.

## Device validation and packaging — pending

- [ ] Inspect boot image header, page size, cmdline, DTB/DTBO placement, AVB/vbmeta behavior and packaging requirements.
- [ ] Validate EBBG and Tianma panel initialization on-device.
- [ ] Validate NVT and FTS touchscreen operation and DT2W independently.
- [ ] Validate suspend/resume, thermal behavior, CPU/GPU frequency control, storage, and interactive smoothness.
- [ ] Package a boot image only after kernel/DTB build passes and boot-chain details are confirmed.
- [ ] Do not label an image bootable until packaging and on-device boot/display/touch tests pass.

## Latest CI evidence

- Run #15 passed LLVM toolchain and generic ARM64 defconfig/prepare only.
- Run #19 exposed and led to fixes for two source errors: unterminated conditional in `kernel/reboot.c` and invalid `fd` reference in `fs/stat.c`.
- Run #23 failed because `DRM` was still modular.
- Run #26 confirmed `DRM=y`, panel drivers and touch drivers were retained, but `DRM_MSM` fell to `m`.
- Run #27 printed dependency values: `ARCH_QCOM=y`, `COMMON_CLK=y`, `IOMMU_SUPPORT=y`, `OF=y`, `PM=y`, `QCOM_AOSS_QMP=y`, `QCOM_COMMAND_DB=y`, while `QCOM_LLCC=m` and `QCOM_OCMEM=m`. Kconfig source confirms these two tristates participate in the `DRM_MSM` dependency expression. Run #27 failed at the config assertion before kernel/DTB compilation.
- The follow-up change makes LLCC and OCMEM built-in and adds explicit assertions. No build success is claimed until the next CI run finishes.

## Evidence rule

A source file, config fragment, successful Kconfig merge, or generic toolchain check is not proof of a complete device kernel. Track source integration, final configuration, full compilation, packaging, and on-device validation separately.
