# SynThink 6.18 — source audit and next implementation gates

Audit date: 2026-12-22
Audited branch: `main`
Audited base commit: `08e72ed43aaf8d904ce780cc17f93088d8378725`

## Confirmed in the source tree

- The repository contains the upstream Linux 6.18 source tree and the Qualcomm SDM845 device-tree family.
- POCO F1 device trees are present:
  - `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi`
  - `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts`
  - `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-tianma.dts`
- The Qualcomm DTB Makefile already lists both EBBG and Tianma beryllium DTBs.
- The existing toolchain workflow validates LLVM/Clang and generic ARM64 `defconfig` + `prepare`; it is not a beryllium build.
- Device baseline and partition observations are recorded in `DEVICE-BASELINE.md`.

## BakaSU — required integration, not yet present

BakaSU remains a required project feature. The following is the pinned integration target and design agreed for this port:

- Reference commit: `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`.
- Built into the kernel; Manual Hook mode.
- Manager APK remains a separate userspace application.
- SUSFS is intentionally excluded.
- Required Kconfig targets: `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, and `CONFIG_KALLSYMS_ALL=y`.
- Manual hook touch points to audit against the pinned BakaSU change list: `fs/stat.c`, `fs/exec.c`, `fs/open.c`, `kernel/reboot.c`, `kernel/sys.c`, and `fs/read_write.c`.

### Current source audit result

No BakaSU/KernelSU source directory, BakaSU Kconfig integration, or BakaSU hook changes were found in the current `main` tree audit. In particular, `drivers/Kconfig` and `drivers/Makefile` currently have no `drivers/kernelsu` integration entry. Therefore BakaSU must not be described as integrated or enabled yet.

Do not add only config symbols or a placeholder directory and call this complete. The actual pinned source, Kconfig/Makefile wiring, each required hook, symbol dependencies, and build result must all be verified.

## Next implementation order

1. Generate a dedicated beryllium configuration from the upstream ARM64 baseline and required device capabilities; keep EBBG and Tianma panel variants selectable.
2. Verify DTB targets, panel selection, boot image header/DTB/DTBO layout, and the ROM's boot arguments before packaging.
3. Import and manually apply the pinned BakaSU Manual Hook changes to Linux 6.18.70; wire Kconfig and Makefile and verify all six hook sites against the actual change list.
4. Add CI stages for beryllium config validation, BakaSU symbol assertions, DTB compilation, and then a full ARM64 kernel build.
5. Only claim a flashable image after successful full build and boot-image packaging checks. Do not flash an unvalidated image.

## Evidence boundary

This audit is a source-tree inspection only. It does not claim that BakaSU is integrated, that a beryllium defconfig exists, that the device tree has been built, or that a complete kernel/boot image has been produced.
