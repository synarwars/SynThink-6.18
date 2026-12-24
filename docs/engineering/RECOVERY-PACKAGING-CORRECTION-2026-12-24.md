# Recovery package correction — 2026-12-24

## User-reported failure

- The supplied device video shows the POCO logo, followed by a black display; no Android bootanimation or launcher is visible during the approximately 20-second recording.
- Direct inspection of the previous Build #263 recovery ZIP confirmed the package was not Chimera-compatible: it contained root `Image.gz`, root `Image.gz-dtb`, and a `dtbs/` directory with five standalone DTBs.
- The supplied Chimera-V4 reference ZIP contains one root `Image.gz-dtb`, AnyKernel3 installer files and tools; it has no separate `Image.gz` and no standalone `dtbs/` folder.

## Corrections committed to main

- [x] Replaced runtime DTB selector packaging with five board-specific ZIPs, each containing a single prebuilt root `Image.gz-dtb` made by concatenating `Image.gz` with exactly one matching board DTB during CI.
- [x] No standalone `Image.gz` is placed in any ZIP.
- [x] No `dtbs/` directory or standalone `.dtb` file is placed in any ZIP.
- [x] AnyKernel installer now follows the Chimera flow: `dump_boot`, patch the KGSL ownership cmdline, then `write_boot` using the one root `Image.gz-dtb`; it retains the existing ROM ramdisk and boot metadata.
- [x] Keeps the full boot-partition backup and restore helper before writing.
- [x] Publishes five independent board ZIPs and a separate MP v2.1 package artifact for the user's current reported device.
- [x] Updated the ZIP acceptance workflow to reject extra `Image.gz`, standalone DTBs and `dtbs/`; it verifies appended ARM64 kernel + FDT signatures and board identity.
- [x] Updated the DTB identity audit to extract the appended DTB from each single-image ZIP.
- [ ] Build and both post-build audits must pass before the new packages are considered deliverable.
- [ ] Physical boot remains unverified. The black-screen video is a real failure symptom, but packaging mismatch alone does not prove the kernel/DTB/GPU is the only cause. Preserve Chimera/stock boot backup and do not claim bootanimation or HOME success until device evidence confirms it.

## Relevant reference layout

The verified Chimera ZIP root includes `Image.gz-dtb`, `anykernel.sh`, `banner`, `META-INF/`, and `tools/`. SynThink package checks now enforce the same kernel-image layout, with SynThink's backup/rollback helper and KGSL handoff retained.
