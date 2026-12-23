# BakaSU integration — POCO F1 / Linux 6.18

## Pinned source

- Upstream: https://github.com/Baka-SU/BakaSU
- Release: `v1.0.0` (official, non-prerelease GitHub release).
- Exact release tag commit: `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`.
- The earlier integration pin `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd` was seven commits newer than the v1.0.0 tag; it has been superseded. The `KernelSU` gitlink is now pinned to the exact v1.0.0 tag commit.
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
| `fs/stat.c` | `ksu_handle_stat` in native and AArch32 compat path-stat wrappers (`newstat`, `newlstat`, `newfstatat`, `stat64`, `lstat64`, `fstatat64`); `ksu_handle_newfstat_ret` and `ksu_handle_fstat64_ret` for supported fd-stat layouts |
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
- The custom audit verifies native hook call sites, AArch32 path-stat wrappers, and compat execve/execveat routing into the shared Manual Hook body. It also checks the legacy AArch32 `access` entry and its BakaSU hook; this remains a source-level check, not a runtime compat test.
- `faccessat2` is covered as an additional Linux 6.18 entry point; BakaSU's pinned handler does not consume its flags argument, and the original flags still reach `do_faccessat()`.
- The expanded static checker covers all current manual-hook families in their owning source files; CI #68 passed the existing checks. The initial `access` guard correctly exposed the AArch32 `access` entry. The hook and checker correction passed CI #75. Compat-specific stat/exec path review, artifact hash re-verification for CI #62, Android boot-image/DTBO packaging, and on-device boot/display/touch/BakaSU runtime tests remain pending.
- No boot success or flash-ready package is claimed.


## ARM64/AArch32 access() syscall routing audit (2026-12-22)

- [x] Corrected the earlier mistaken conclusion: `arch/arm64/tools/syscall_32.tbl` has `33 common access sys_access`; the native `syscall_64.tbl` does not expose standalone `access`.
- [x] The AArch32 compatibility table also exposes `read` (3), `execve` (11), `setresuid16` (164), `setresuid32` (208), `fstatat64` (327), `faccessat` (334), `execveat` (387), and `faccessat2` (439). The compat syscall table in `arch/arm64/kernel/sys32.c` builds entries through the shared `__arm64_##sym` wrapper macro; per-entry compatibility overrides still need separate verification where the table declares one.
- [x] Added the BakaSU Manual Hook to the generic `SYSCALL_DEFINE2(access)` path because AArch32 exposes it. `dfd` is initialized to `AT_FDCWD` irrespective of `CONFIG_KSU_MANUAL_HOOK`, and the potentially adjusted arguments are passed to `do_faccessat()`.
- [x] Static checker now verifies the access hook, argument forwarding, and the AArch32 syscall-table entry. CI #75 passed this check.
- [x] Source-level compat path audit: AArch32 `execve` and `execveat` compatibility helpers both converge on `do_execveat_common()` (where pre/post hooks run); `fstatat64` maps to the hooked `SYSCALL_DEFINE4(fstatat64)`; `setresuid16` calls `__sys_setresuid()` (where the BakaSU hook runs), while `setresuid32` maps to `sys_setresuid`.
- [x] Extended the static checker to verify compat `execve`/`execveat` convergence and both AArch32 setresuid table routes. CI validation is pending.
- [ ] Runtime AArch32 compat behavior remains untested until device boot.
- [ ] Native/compat runtime behavior remains untested until a bootable image is packaged and tested on device.

## CI #68 confirmation (2026-12-22)

- [x] CI #68 completed successfully with all 10 steps passing, including the BakaSU Manual Hook audit, LLVM 23.1.8 install and AArch64 compiler verification, ARM64 config preparation, and artifact publication.
- [x] Artifact `17607871325` was downloaded and its manifest's five SHA-256 entries independently recalculated; all match the payloads.
- [ ] The additional guard for an unexpected `access` syscall-table entry was committed after CI #68 and must be confirmed by the next run.
- [ ] Static checks are not runtime proof. Native/compat BakaSU behavior and device boot remain unverified.


## CI #82 — AArch32 compat checker result (2026-12-23)

- [x] CI #82 (run 51203287927, commit 33e5037de59703378786400582062b0177ad5070) passed the expanded static checker and the complete LLVM 23.1.8 ARM64 kernel/DTB build workflow.
- [x] The checker now validates AArch32 compat newstat, newlstat, and newfstatat path hooks; stat64/lstat64 hooks; compat execve/execveat convergence into do_execveat_common(); and setresuid16/setresuid32 routing to the hooked common setresuid implementation. It also retains checks for legacy access, faccessat, faccessat2, read, reboot, native/compat stat and exec hook families.
- [x] Artifact 17608663271 was downloaded and all five payload SHA-256 values independently matched the embedded build manifest. This confirms artifact integrity, not device runtime behavior.
- [ ] AArch32 legacy fstat (compat_sys_newfstat, struct compat_stat) remains deliberately outside the native/stat64 return-hook casts. Determine whether a layout-aware compat return hook is needed before changing it.
- [ ] Review statx path-rewrite coverage and validate actual compat execution on-device.
- [ ] No boot, display/touch, or BakaSU runtime success is implied by CI #82.


## statx path metadata coverage (2026-12-23)

- [x] Source review found that Linux 6.18 statx was a path-based metadata syscall not yet covered by the existing BakaSU path-stat hooks.
- [x] Added ksu_handle_stat() to SYSCALL_DEFINE5(statx) before getname_maybe_null() resolves the pathname; the hook can adjust dirfd, pathname and flags, and the adjusted flags are forwarded to do_statx()/do_statx_fd(). The hook is skipped for a NULL filename (fd-based statx).
- [x] Extended scripts/synthink/check_bakasu_faccessat_hooks.py to require the statx hook and adjusted-flags forwarding.
- [ ] CI for source commit 79c06a5f3783fc38199805f92fca4e26e2c2740a and checker commit 093c62d02cd575690d8187227d9d95710dc5f346 is pending. Do not mark the statx change build-validated until the next workflow passes.
- [ ] This adds source-level path coverage only; statx behavior and compat runtime remain untested on device.


## CI #84 — statx hook validated by clean build (2026-12-23)

- [x] CI #84 (run 51204167419, commit 093c62d02cd575690d8187227d9d95710dc5f346) passed the expanded BakaSU checker and full LLVM 23.1.8 ARM64 Image.gz + DTB build workflow.
- [x] Artifact 17607878657 downloaded; archive SHA-256 1ee20a681f08102e14d860f048c946f1e954fffbee6a0e74d868c7e2fe10725b. All five payload hashes in BUILD-MANIFEST.txt were independently recalculated and matched.
- [x] Artifact configuration confirms CONFIG_KSU=y, CONFIG_KSU_MANUAL_HOOK=y, CONFIG_KSU_MANUAL_HOOK_AUTO_INPUT_HOOK=y, CONFIG_KALLSYMS_ALL=y and CONFIG_COMPAT=y; CONFIG_KSU_SUSFS is unset.
- [x] statx path hook is compiled and statically checked; it runs only when filename is non-NULL, before pathname resolution, and preserves adjusted dirfd/flags for the downstream statx path.
- [ ] AArch32 legacy fstat (compat_sys_newfstat, struct compat_stat) remains open for a dedicated layout-aware return hook; native newfstat and stat64 handlers must not be reused by pointer cast.
- [ ] statx and all BakaSU behavior remain untested on the physical device.


## statx checker hardening (2026-12-23)

- [x] Extended the regression checker to verify that statx snapshots its flags, calls the path hook before getname_maybe_null(), and forwards adjusted dirfd/flags to do_statx().
- [x] Added a separate assertion for the fd-only statx branch, which must remain available when filename is NULL.
- [ ] CI validation for checker commit 799570022fc9fb8628d8a03883ddecc9cab37dad is pending.


## BakaSU v1.0.0 release pin correction (2026-12-23)

- [x] Verified the official GitHub release tag `v1.0.0` is a published, non-prerelease release; the exact tag resolves to commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`.
- [x] Compared the previous project pin `fa2d5e6d9b12ad1afea5e3c36463aca3ef6b42cd` against the release tag: the old pin was seven commits ahead of the v1.0.0 tag, so it was not an exact release pin.
- [x] Updated the `KernelSU` submodule gitlink to the exact v1.0.0 release commit in project commit `68b622b99127093d32b6feb281295cca03a09b49`.
- [x] Updated the CI submodule SHA assertion to require the v1.0.0 commit. CI must re-run to prove the exact release source still passes the full hook audit and build.
- [ ] Verify all manual-hook APIs and build behavior against the exact v1.0.0 source in the next CI run; do not rely solely on the older-pin CI results.
- [ ] AArch32 legacy fstat return layout, boot-image packaging, and physical device tests remain open.


## Exact v1.0.0 CI result and remaining AArch32 stat gap (2026-12-23)

- [x] CI #86 (`51207987432`) built successfully with submodule commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`, the exact official `v1.0.0` release tag target.
- [x] The custom faccessat/faccessat2 source assertions passed against the release checkout; the full LLVM 23.1.8 ARM64 Image.gz + two DTB build completed and published artifact `17611490813`.
- [x] Artifact `.config` independently confirms built-in KSU, Manual Hook, automatic input-handler hook, KALLSYMS_ALL and SELinux; SUSFS and auto setuid/initrc hooks remain disabled.
- [ ] Compat `newfstat`/legacy `fstat` uses `struct compat_stat`; the existing `ksu_handle_newfstat_ret` hook expects `struct stat __user **`. Reinterpreting a compat pointer as native stat is unsafe and is explicitly not done. Investigate an API-level compat return hook with matching layout before marking this complete.
- [ ] Runtime root/manager, sucompat behavior and actual device boot remain unverified.


## Exact v1.0.0 build result — CI #86 (2026-12-23)

- [x] The exact release-tag submodule commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac` passes CI #86 source assertions and a clean LLVM 23.1.8 ARM64 build.
- [x] CI run: `51207987432`; artifact: `17611490813`; all five payload hashes independently verified against `synthink-manifest/BUILD-MANIFEST.txt`.
- [x] Built-in KSU, Manual Hook, input-handler hook, KALLSYMS_ALL and SELinux are enabled in the generated config; SUSFS and automatic setuid/initrc hooks are disabled.
- [ ] The upstream v1.0.0 manual-hook checker detects native `newfstat` and `fstat64` hooks in `fs/stat.c`, but that does not prove the legacy compat `newfstat` return path is covered. Compat `newfstat` writes `struct compat_stat`; it must not be passed to a handler expecting native `struct stat` or `struct stat64` layout.
- [ ] Continue by inspecting BakaSU v1.0.0's actual `sucompat` stat-hiding contract and determine whether a compat-aware handler is needed. Any API extension must preserve native ABI and be guarded by `CONFIG_KSU_MANUAL_HOOK`.
- [ ] No boot image or recovery ZIP is produced by this workflow. Physical device root and boot tests remain pending.


## CI #88 — compat-stat guard and v1.0.0 semantic audit (2026-12-23)

- [x] CI run `51208977901` on commit `f27c35345f2d3be1d3f1e4cdb9562a4fbf73fcb2` passed every workflow step, including the compat-stat checker, LLVM 23.1.8, ARM64 configuration assertions, Image.gz + EBBG/Tianma DTB build, DTB checks, manifest verification and artifact publication.
- [x] The checker now protects the AArch32 legacy `newfstat` ABI: `COMPAT_SYSCALL_DEFINE2(newfstat)` must use `vfs_fstat()` and `cp_compat_stat()`, and must not pass `struct compat_stat __user *` to the native `ksu_handle_newfstat_ret()` or `ksu_handle_fstat64_ret()` hooks.
- [x] Exact v1.0.0 `kernel/feature/sucompat.c` review confirms that `ksu_handle_stat()` is a pathname rewrite for eligible callers: it changes the `/system/bin/su` pathname to the ksud shell path. It does not itself implement fd-based stat-result rewriting.
- [x] Exact v1.0.0 `kernel/tools/manual_hook_check.mk` requires native `ksu_handle_newfstat_ret` and `ksu_handle_fstat64_ret` call-site tokens in `fs/stat.c`; this checker is a token-presence check and does not define a compat `struct compat_stat` return-hook API.
- [ ] Do not add a compat hook by casting `struct compat_stat` to native `struct stat`/ `struct stat64`. First establish whether v1.0.0's expected sucompat behavior requires fd-based AArch32 metadata rewriting; if it does, design a distinct compat-layout-aware implementation and tests without changing native ABI.
- [ ] AArch32 compat runtime behavior, BakaSU Manager/root operation and physical-device boot remain untested. Successful CI is build/static-check evidence only.


## Compat-stat enum is not yet an implemented layout (2026-12-23)

- [x] Exact v1.0.0 `kernel/runtime/ksud_integration.c` defines `STAT_COMPAT`, but the common return helper currently handles only two layouts: native `struct stat` for zero, and `struct stat64` for every nonzero type.
- [x] The native and stat64 public wrappers pass `STAT_NATIVE` and `STAT_STAT64`, respectively. There is no wrapper passing `STAT_COMPAT`, and no compat-specific `offsetof(struct compat_stat, st_size)`/field-width branch in the helper.
- [ ] Therefore the enum declaration must not be interpreted as support. A compat hook requires a proper third layout branch and public wrapper in a maintained source patch/fork (or an upstream fix); simply passing `STAT_COMPAT` would use the wrong stat64 layout.
- [ ] Keep the project's submodule pinned to official BakaSU v1.0.0 until a separately reviewed patch strategy is chosen. Do not introduce an ABI-unsafe cast or silently move the release pin.

## AArch32 syscall-table route audit (2026-12-23)

- [x] Verified the 32-bit ARM syscall table routes legacy `fstat` to `compat_sys_newfstat`, which writes `struct compat_stat`; this path must not call native/stat64 return handlers.
- [x] Verified `fstat64` routes to shared `sys_fstat64`, whose user buffer is declared `struct stat64 __user *` and whose return hook is `ksu_handle_fstat64_ret()`; this is distinct from legacy `fstat`.
- [x] Verified `fstatat64` routes to `sys_fstatat64`, a pathname-based call that uses `ksu_handle_stat()` before VFS lookup.
- [x] Added regression assertions for these exact AArch32 table mappings in `scripts/synthink/check_bakasu_faccessat_hooks.py` (commit `17f82966de881d4f39ef97cb868a7ef638798c07`).
- [ ] CI for the new assertions is pending. These checks establish routing and source signatures, not proof of runtime ABI behavior on a 32-bit process.
- [ ] BakaSU v1.0.0 `STAT_COMPAT` remains unsupported by its current common return helper; no `compat_stat` return hook is wired. A separate correct-layout implementation is required before adding that hook.


## Compat-stat helper regression guard (2026-12-23)

- [x] Extended the project checker to inspect the exact pinned BakaSU `kernel/runtime/ksud_integration.c` helper and its `STAT_COMPAT` enum.
- [x] The checker requires any future wrapper passing `STAT_COMPAT` to be accompanied by a distinct `struct compat_stat` `st_size` offset and width branch. The current official v1.0.0 source has no such wrapper/branch, so the safe current state remains no compat hook.
- [ ] CI #91 (`51210012176`) is running against checker commit `6fe60390f36a3d2a5f7d5c2bc8a8c8b8511119a6`; source-audit and full-build validation pending.

## AArch32 fd-stat compatibility decision (2026-12-23)

- [x] The exact v1.0.0 source distinguishes native `ksu_handle_newfstat_ret()` (`struct stat`) from `ksu_handle_fstat64_ret()` (`struct stat64`); the latter is explicitly commented “32-bit call uses this!”.
- [x] In the separate Tracepoint Hook implementation, v1.0.0 routes AArch32 compat `fstat` to `orig_sys_fstat64` and comments “Android system use fstat64 for this usecase”. This project disables Tracepoint Hook, but its Manual Hook integration independently covers the `fstat64` syscall with the ABI-matching `struct stat64` return hook.
- [x] The kernel's AArch32 syscall table maps `fstat64` to `sys_fstat64`; the kernel wrapper calls `ksu_handle_fstat64_ret()` after successful `cp_new_stat64()`. The CI regression checker protects this route.
- [x] Decision: no separate `struct compat_stat` return hook is being added for legacy AArch32 `fstat` at this stage. The release's own Android-specific comment identifies `fstat64` as the relevant 32-bit Android path. This avoids an unnecessary fork of the pinned official v1.0.0 API and avoids misusing its unimplemented `STAT_COMPAT` enum.
- [ ] Confirm the target Android 13 userspace's actual syscall path with runtime tracing or a 32-bit test process. If a required caller uses legacy `fstat` rather than `fstat64`, revisit with a separately implemented and layout-tested compat handler; do not cast pointers.
- [ ] This source audit does not prove runtime BakaSU root behavior or device boot. Manager/root, AArch32 runtime, boot image/DTBO/AVB packaging, display and touch remain untested.

## AArch32 legacy fstat routing guard (2026-12-23)

The compat syscall table has five relevant whitespace-separated columns when an override exists: syscall number, ABI, name, native entry, compat entry. In Linux 6.18:

- `108 common fstat sys_newfstat compat_sys_newfstat`: AArch32 must use the fifth-column compat handler, not the native entry.
- `197 common fstat64 sys_fstat64`: the fourth-column entry is the ABI-aware stat64 handler.
- `327 common fstatat64 sys_fstatat64`: the fourth-column entry is the path-based stat64 handler.

The static checker now asserts both syscall numbers and the correct handler column. This prevents a misleading table check from passing when it accidentally inspects the native entry for AArch32 `fstat`. The change is in commit `b544954b639c35952bd838d544f59f9ae6ecfd3a`; CI is pending.

This does not add fd-result rewriting to `compat_sys_newfstat`. That path copies a kernel `struct stat` into userspace `struct compat_stat`; the native BakaSU return helpers do not expose a compat-layout-specific API. Do not add a pointer cast. A dedicated compat-aware BakaSU helper (or a reviewed upstream implementation) and matching layout tests are prerequisites.


## CI #113 — official BakaSU v1.0.0 source checks reconfirmed (2026-12-23)

- [x] CI #113 / run `51221947039` passed the BakaSU source-invariant checks as part of the successful full workflow.
- [x] The project release pin remains the official `v1.0.0` tag target, commit `5a0e8dd6cbfe62690d8060a3c3e98d35fe686eac`; the kernel is built-in with Manual Hook and the separate Manager APK remains outside the kernel build.
- [x] CI #113 final artifact config confirms built-in KSU, Manual Hook, automatic input-handler hook, KALLSYMS_ALL and SELinux enabled; SUSFS is absent.
- [ ] This CI source check/build does not validate Manager installation, root grant, sucompat behavior or runtime hooks on the POCO F1.
- [ ] Keep the compat legacy-fstat ABI limitation documented above; do not cast `struct compat_stat` to native/stat64 pointers.
