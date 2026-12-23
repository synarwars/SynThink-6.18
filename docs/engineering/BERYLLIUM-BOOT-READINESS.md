# SynThink 6.18 — Beryllium boot readiness

Updated: 2026-12-23
Target: POCO F1 / beryllium / SDM845
Active branch: `main` only

## Confirmed repository state

- [x] Repository default branch is `main`; current branch listing contains only `main`. No new branch is to be created.
- [x] The Arrow-v13.1-beryllium-EXTENDED ROM package layout shown by the user contains `boot.img` and `vbmeta.img`; it does not contain a separate `dtbo.img`.
- [x] The boot/AVB audit now treats `boot.img` and `vbmeta.img` as the stock ROM image pair. A separate DTBO file is not a required workflow input.
- [x] The kernel's DTB variants remain built from the kernel source and checked as part of the kernel build; they are not a reason to stop the source/build pipeline.
- [x] KGSL main compile/link CI run `51302352115` was previously confirmed green. This remains compile/link evidence only, not physical boot evidence.
- [x] Stock manifest gate run `51307035463` (#7) completed successfully. It validates the manifest and publishes a report; it does not certify a boot.
- [x] The only visible branch is `main`. Continue all repository changes on `main`.

## Repository and artifact inventory

- [x] Inspected the public repositories under the `synarwars` account relevant to kernel lineage: `SynThink-6.18`, `Project-SynThink-6.xx-ROM`, `SynThink-6.12`, `SynThink-5.15`, `SynThinkV1-5.4`, and `SynThinkV1-4.9`.
- [x] Inspected release listings for the six repositories above; GitHub currently returns no published Releases for them. Their build history is available through Actions artifacts instead.
- [x] Previous 6.18 project repository run `51006249883` (#102) has artifact `beryllium-linux-6.18-kernel-five-boards-ten-panel-combinations` (11,945,693 bytes; expires 2027-01-05). This is a kernel/DTB build artifact, not a ROM boot image.
- [x] Current 6.18 repository run `51307035463` (#7) uploaded the stock manifest report artifact `17652365135`.
- [ ] Import and compare the useful prior 6.18 source/config/build evidence against current `main`; do not blindly copy artifacts from older workspaces.

## CI results observed 2026-12-23

- [x] `51307035463` (#7) stock evidence manifest gate: SUCCESS.
- [ ] `51306973375` (#36) boot-chain audit: FAILED because the old workflow incorrectly required a separate `dtbo.img` and candidate image. Workflow is being corrected to use the ROM's actual `boot.img` + `vbmeta.img` layout and to keep source/build checks independent of optional binary evidence.
- [ ] `51306973254` (#247) LLVM/kernel build: IN PROGRESS at last observed poll; no final Image.gz/DTB result is claimed.
- [x] `Project-SynThink-6.xx-ROM` run `51006249883` (#102) built its five-board/ten-panel kernel/DTB artifact successfully. This is historical compile evidence, not a physical boot test.

## Work completed / pending

- [x] Main-only workflow and progress documentation policy established.
- [x] KGSL source is integrated into the current main build validation path; GPU runtime/HAL remains a separate acceptance gate.
- [x] Boot image inspector and boot-argument verifier exist in `scripts/synthink/`.
- [x] Boot/AVB workflow updated to remove the incorrect mandatory separate-DTBO dependency and recognize `boot.img` + `vbmeta.img`.
- [ ] Add/verify direct AVB descriptor and signature inspection for the supplied vbmeta image using the AVB tooling available in CI.
- [ ] Produce a recovery-flashable boot package from the actual boot image layout; preserve original ramdisk and boot header fields, and verify AVB behavior. Do not publish a guessed image.
- [ ] Finish KGSL runtime ownership, GMU/ZAP firmware loading, vendor ioctl/sysfs ABI, GPU HAL and power/interconnect checks.
- [ ] Confirm panel variant and runtime DSI/backlight/touch behavior.
- [ ] Physical acceptance: POCO splash -> Android bootanimation completes -> launcher/HOME foreground. A compile pass or splash-only boot is not acceptance.

## Non-negotiable validation rule

Do not stop source analysis, driver work, config audits, unit tests, kernel compilation, DTB generation, packaging-tool development, or artifact comparisons because an optional binary is absent from one checkout. Continue independent work and report exactly which evidence has or has not been verified. Do not request another upload from the user. Never claim physical boot success without device evidence of bootanimation and HOME.
