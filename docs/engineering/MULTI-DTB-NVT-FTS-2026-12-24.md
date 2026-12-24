# SynThink 6.18 Beryllium multi-DTB recovery packaging — 2026-12-24

## Required release shape

- Exactly two flashable AnyKernel3 ZIPs: one NVT/Tianma and one FTS/EBBG.
- Each ZIP contains exactly one root-level `Image.gz-dtb`.
- Each `Image.gz-dtb` is a gzip kernel followed by five raw FDT blobs in board order.
- The five board IDs are P0 v2 (60 / MSM revision 131072), P0 v2.1 (60 / 131073), P1 v2.1 (61 / 131073), P2 v2.1 (62 / 131073), and MP v2.1 (69 / 131073).
- No separate `Image.gz`, no `dtbs/` directory, and no standalone `.dtb` files inside either ZIP.
- AnyKernel3 keeps the Chimera-style root layout and runs `dump_boot; write_boot;`; the existing ROM ramdisk is preserved.

## Source comparison

- NGK (`Pierre2324/NGK_android_kernel_xiaomi_sdm845`) and Chimera (`xMikkkaa/chimera_kernel_beryllium`) both list five Beryllium board DTBs under the E10 device family in `arch/arm64/boot/dts/qcom/Makefile`.
- Their ARM64 build rule is `Image.gz-dtb: Image.gz $(DTB_OBJS)` with `cat` over the complete DTB object list. This is the reference mechanism: all board DTBs are appended to one kernel image; the Qualcomm boot chain selects the matching board/MSM identity.
- SynThinkV1 5.4's AnyKernel3 script is deliberately simple: `dump_boot; write_boot;`. The package does not perform a runtime one-DTB selector.
- Kaiyaa (`Kaiyaa77Ar/kernel_419_xiaomi_beryllium`, branch `v1.0`) uses the same `Image.gz-dtb: Image.gz $(DTB_OBJS)` plus `cat` rule. All three references therefore confirm the five-DTB appended-image mechanism.

## Changes committed to main

- Added `scripts/synthink/build_five_dtb_image.py` to validate and append exactly five NVT or FTS board DTBs after the compressed kernel.
- Reworked `.github/workflows/beryllium-recovery-zips.yml` to build both NVT and FTS DTB sets and package exactly two ZIPs.
- Updated recovery ZIP acceptance to parse and validate all ten appended DTBs across the two ZIPs.
- Updated DTB identity audit to inspect both five-DTB bundles.
- Work remains on `main`; no new branch was created.

## Important validation limits / remaining work

- CI compilation, FDT identity checks, archive layout checks, and AnyKernel ZIP integrity are required before artifacts are considered ready.
- A successful build does not prove bootloader DTB selection on the physical phone.
- FTS/EBBG panel driver exists in SynThink 6.18 as `drivers/gpu/drm/panel/panel-ebbg-ft8719.c`, with OF match `ebbg,ft8719`; `CONFIG_DRM_PANEL_EBBG_FT8719=y` is in the production config. `edt-ft5x06.c` also has `focaltech,ft8719` OF match and the EBBG DTS nodes use I2C 0x38, IRQ GPIO31 rising-edge, reset GPIO32 active-low. This establishes source-level driver binding only; runtime probe, firmware, panel sequence, and touchscreen operation still require device validation.
- Neither NVT nor FTS bootanimation/HOME is marked verified until physical device testing confirms it.


## CI failure found and corrected — 2026-12-24

- Build #281 failed in the source-test stage before kernel configuration or compilation.
- Seven obsolete tests still invoked the removed one-DTB recovery selector. The selector was intentionally removed because the requested design appends all five DTBs to the single Image.gz-dtb payload.
- Removed the obsolete selector test module and removed stale selector shell/test invocations from the preboot source gate.
- Re-run is required; no kernel compile or package artifact was produced by failed Build #281.

## CI failure diagnosis and correction — 2026-12-24

- Build #281 (run `51656980130`) failed in source regression tests before kernel compilation. The seven failures all came from obsolete tests invoking the deleted one-DTB selector `scripts/synthink/select_beryllium_dtb.sh`; this was a stale test contract, not a compiler or DTB failure.
- Removed the obsolete selector test file and removed the stale `sh -n` check from the preboot workflow. The old runtime selector is not part of the new multi-DTB boot flow.
- Preboot source gate #230 (run `51657585078`) passes regression tests, config-boundary checks, BakaSU hook checks, touchscreen sequence checks, and shell syntax checks.
- Build #282 (run `51657496021`) passed source tests and kernel configuration; kernel and ten-DTB compilation is still running. ZIP assembly and upload are not yet confirmed.
- Source review confirms EBBG FT8719 DRM panel support and FocalTech FT8719 touchscreen OF binding exist; the earlier note saying the panel driver was absent was incorrect.
- No physical-device boot, bootanimation, HOME, or flash approval is claimed.

## Follow-up audit — 2026-12-24

- Build #281 failed in the source unit-test phase because an old selector test still referenced the removed `select_beryllium_dtb.sh`; kernel configuration and compilation were skipped. The obsolete selector test reference was subsequently removed from the current tree; a later preboot run passed the 109-test suite but the run tied to the earlier commit still reported the stale selector in a later workflow step.
- Build #282 reached the kernel/DTB build stage after source tests and configuration passed, but it was superseded while the FTS DTB build loop was being added.
- Build #286 is the current verification run after adding explicit compilation of all five EBBG/FTS DTBs as well as the five Tianma/NVT DTBs: https://github.com/synarwars/SynThink-6.18/actions/runs/51657842803
- The source contains `DRM_PANEL_EBBG_FT8719` and an EBBG panel driver, but the FocalTech FT8719 touchscreen driver is not yet ported into the SynThink 6.18 input tree. Chimera provides a separate `drivers/input/touchscreen/focaltech_touch/` implementation and Kconfig symbol `TOUCHSCREEN_FTS`. Therefore FTS panel DTBs may compile, but FTS touch functionality is not complete or runtime-validated.
- Current build packaging must not be called complete until FTS touchscreen driver is ported and built-in for the FTS variant, the generated ZIPs pass archive/identity audits, and device boot-to-HOME evidence is collected.
