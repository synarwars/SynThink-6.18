# SynThink 6.18 — BakaSU integration status

Last source audit: 2026-12-22
Pinned BakaSU revision: `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd`

## Implemented in source

- BakaSU is included as the `KernelSU` Git submodule from `https://github.com/Baka-SU/BakaSU.git`.
- `drivers/kernelsu` is a symlink to `../KernelSU/kernel`.
- `drivers/Kconfig` sources `drivers/kernelsu/Kconfig`.
- `drivers/Makefile` adds `kernelsu/` for `CONFIG_KSU`.
- The beryllium config fragment enables built-in KSU, Manual Hook and KALLSYMS_ALL.
- Manual hook sites are present in `fs/stat.c`, `fs/exec.c`, `fs/open.c`, `fs/read_write.c`, `kernel/reboot.c` and `kernel/sys.c`.
- The BakaSU automatic input-handler route is selected by `CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y`; a manual `drivers/input/input.c` hook is not required.
- SUSFS and Tracepoint Hook are intentionally excluded.
- BakaSU Manager remains a separate APK.

## Build failures found and corrected

GitHub Actions run #19 reached compilation and reported two source errors:

1. An unmatched `CONFIG_KSU_MANUAL_HOOK` preprocessor block in `kernel/reboot.c`. The unnecessary outer conditional was removed; the BakaSU hook call remains conditionally compiled.
2. An undeclared `fd` passed by the `newfstatat` syscall to `ksu_handle_newfstat_ret` in `fs/stat.c`. That invalid call was removed; the fd-based `newfstat` and `fstat64` return hooks remain.

Fix commits:
- `f1b10bd3548a6590ea228b61888b0ae068a2507c`
- `ae47f7aecfb0f9bf247ad9d546725d37222b7d5f`

## Validation still required

- Latest build after both fixes: run #21, commit `ae47f7aecfb0f9bf247ad9d546725d37222b7d5f`. Result was still in progress at the last check: https://github.com/synarwars/SynThink-6.18/actions/runs/51015788369
- Confirm BakaSU's `kernel/tools/manual_hook_check.mk` passes.
- Confirm the final merged configuration has all required KSU values, with SUSFS and Tracepoint Hook disabled.
- Confirm complete `Image.gz` and both beryllium DTBs build successfully.
- Then inspect boot image header, page size, cmdline, DTB/DTBO layout and ROM compatibility before packaging.
- Device boot, display, touch/DT2W, suspend, thermal, CPU/GPU and storage testing remain separate gates.

## Source of truth for ongoing progress

See [engineering/BAKASU-INTEGRATION.md](engineering/BAKASU-INTEGRATION.md) for the integration design and hook map, and [engineering/PORTING-STATUS.md](engineering/PORTING-STATUS.md) for the current done / pending checklist.

A source integration or passing configuration stage is not proof of a successful kernel build, boot image, or working device. Do not flash an unvalidated image.
