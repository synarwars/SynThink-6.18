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
| `fs/open.c` | `ksu_handle_faccessat` |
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

- Source hooks and Kconfig/Makefile wiring have been added to this repository.
- The BakaSU submodule is pinned; the build workflow must initialize submodules.
- No successful BakaSU-enabled kernel build or boot is claimed yet. The integration remains pending until CI proves the full build and the resulting device image is validated.
