# BakaSU integration — POCO F1 / Linux 6.18

## Pinned source

- Upstream: https://github.com/Baka-SU/BakaSU
- Exact revision: `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`
- Imported as a Git submodule at `/KernelSU`; `drivers/kernelsu` resolves to `KernelSU/kernel`.
- Integration mode: built-in kernel (`CONFIG_KSU=y`), Manual Hook.
- Manager: separate BakaSU Manager APK; it is not built into the kernel.
- SUSFS: intentionally disabled and not backported.

## Target config fragment

`arch/arm64/configs/synthink_beryllium.config` is a merge fragment layered over upstream ARM64 defconfig.

Required:
- `CONFIG_KSU=y`
- `CONFIG_KSU_MANUAL_HOOK=y`
- `CONFIG_KALLSYMS_ALL=y`
- `CONFIG_KSU_MANUAL_HOOK_AUTO_SETUID_HOOK=n` (Linux 6.18 requires the manual setresuid hook)
- `CONFIG_KSU_MANUAL_HOOK_AUTO_INITRC_HOOK=n` (Linux 6.18 requires the manual sys_read hook)
- `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y` (use BakaSU's supported input-handler integration)
- SUSFS and Tracepoint Hook remain disabled.

## Manual-hook source integration

The implementation is matched to the Linux 6.18 source shape, not copied from an older kernel patch.

| Source | Required BakaSU hook |
|---|---|
| `fs/stat.c` | `ksu_handle_stat`, `ksu_handle_newfstat_ret`, `ksu_handle_fstat64_ret` |
| `fs/exec.c` | `ksu_handle_execveat`, `ksu_handle_post_execveat` in `do_execveat_common` |
| `fs/open.c` | `ksu_handle_faccessat` in legacy `access` (AArch32 compat), `faccessat`, and `faccessat2`; preserve `AT_FDCWD` and pass mutable arguments through to `do_faccessat()` |
| `kernel/reboot.c` | `ksu_handle_sys_reboot` |
| `kernel/sys.c` | `ksu_handle_setresuid` in `__sys_setresuid` |
| `fs/read_write.c` | `ksu_handle_sys_read` in `SYSCALL_DEFINE3(read)` |
| `drivers/input/input.c` | BakaSU automatic input-handler hook enabled; manual patch not selected |

BakaSU's own `kernel/tools/manual_hook_check.mk` is the authoritative build-time gate. It rejects missing required hooks and incompatible legacy hooks. The kernel build must pass this check before the integration is considered complete.

## Validation gates

1. Submodule resolves to the exact pinned commit and the driver symlink resolves.
2. Merge the beryllium fragment with upstream ARM64 defconfig; verify the final `.config` values.
3. Build with the pinned LLVM toolchain and let BakaSU's manual-hook checker run.
4. Build `Image.gz` and both beryllium DTBs.
5. Inspect resulting artifacts and boot-image packaging separately before any flash test.

## Current state / evidence boundary

- Source hooks and Kconfig/Makefile wiring are present; the BakaSU submodule is pinned to the exact revision above.
- CI #62 (run `51196825043`, commit `3f47417c3897ee8e7690fe3d1a681b44e7a7c9ad`) passed the custom `faccessat`/`faccessat2` audit and completed the LLVM 23.1.8 ARM64 kernel link, producing `Image.gz` and both Beryllium DTBs. Its artifact is ID `17605574309`; the artifact ZIP SHA-256 is recorded in `docs/engineering/PORTING-STATUS.md`.
- The custom audit verifies native hook call sites and source-level AArch32 syscall-table routing to shared arm64 wrappers. It also checks the legacy AArch32 `access` entry and its BakaSU hook; this remains a source-level check, not a runtime compat test.
- `faccessat2` is covered as an additional Linux 6.18 entry point; BakaSU's pinned handler does not consume its flags argument, and the original flags still reach `do_faccessat()`.
- The expanded static checker covers all current manual-hook families in their owning source files; CI #68 passed the existing checks. A follow-up regression guard for unexpected `access` syscall-table entries was added in commit `4af7516128d8bd1efb84399bc719f3ba99e76397` and awaits CI #69. Compat-specific stat/exec path review, artifact hash re-verification for CI #62, Android boot-image/DTBO packaging, and on-device boot/display/touch/BakaSU runtime tests remain pending.
- No boot success or flash-ready package is claimed.


## ARM64 access() syscall routing audit (2026-12-22)

- [x] Checked both target syscall tables directly: `arch/arm64/tools/syscall_64.tbl` maps syscall 48 to `faccessat` and syscall 439 to `faccessat2`; `arch/arm64/tools/syscall_32.tbl` maps syscall 334 to `faccessat` and syscall 439 to `faccessat2`.
- [x] Neither the native AArch64 nor AArch32 compat table exposes a syscall named `access`. The generic `SYSCALL_DEFINE2(access)` function in `fs/open.c` is therefore not a callable syscall entry for this target ABI; target userspace access checks route through the hooked `faccessat` entry (or `faccessat2`).
- [x] Added a regression assertion to `scripts/synthink/check_bakasu_faccessat_hooks.py` (commit `4af7516128d8bd1efb84399bc719f3ba99e76397`) to fail if either ARM64 syscall table starts exposing an unhooked `access` entry.
- [ ] Run CI #69 to confirm the new regression assertion; runtime behavior testing on native/compat userspace remains pending until device boot.

## CI #68 confirmation (2026-12-22)

- [x] CI #68 completed successfully with all 10 steps passing, including the BakaSU Manual Hook audit, LLVM 23.1.8 install and AArch64 compiler verification, ARM64 config preparation, and artifact publication.
- [x] Artifact `17607871325` was downloaded and its manifest's five SHA-256 entries independently recalculated; all match the payloads.
- [ ] The additional guard for an unexpected `access` syscall-table entry was committed after CI #68 and must be confirmed by the next run.
- [ ] Static checks are not runtime proof. Native/compat BakaSU behavior and device boot remain unverified.
