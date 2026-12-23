# SynThink 6.18 — Beryllium boot readiness

Updated: 2026-12-23
Target: POCO F1 / beryllium / SDM845
Active branch: `main` only

## Confirmed

- [x] Only `main` remains in the repository branch search. Continue all work on `main`; do not create experiment branches.
- [x] Main KGSL CI run `51302352115` completed successfully. All 8 job steps passed, including pinned KGSL source verification, KGSL archive validation, vmlinux link validation, built-in GPU parameter symbol validation, and evidence artifact upload.
- [x] The KGSL result is compile/link evidence only. It does not prove GPU firmware loading, Android KGSL ABI/HAL compatibility, correct runtime GPU-node ownership, display output, or physical boot.
- [x] Added `scripts/synthink/verify_stock_evidence_manifest.py` and regression tests. The validator separates a well-formed evidence manifest from actual boot readiness and never approves flashing from metadata alone.
- [x] Updated `.github/workflows/beryllium-stock-evidence.yml` to run the manifest tests and publish a JSON readiness report under `out/stock-evidence/report.json`.

## Evidence-backed blockers

- [ ] The current stock evidence manifest says the captured DTBO dump has zero nonzero bytes and is not structurally valid. Obtain a fresh raw dump of the actual DTBO partition before relying on it.
- [ ] Confirm whether the running ROM uses a separate `vendor_boot` partition and capture it if present.
- [ ] AVB/vbmeta signature and descriptor-chain verification has not been performed. The manifest explicitly records that it is unverified.
- [ ] Bootloader-selected DTBO overlay is unknown.
- [ ] The candidate 6.18 kernel has not been booted on the phone.
- [ ] No device evidence proves Android bootanimation completed.
- [ ] No device evidence proves the launcher/HOME activity is foreground.
- [ ] No device evidence proves KGSL, DRM card0, panel/backlight, touchscreen, storage, Binder and BakaSU work together in the running Android session.
- [ ] No boot image or recovery ZIP is approved for flashing.

## CI observations (2026-12-23)

- Run `51304193570` (boot-chain audit #34) passed all inspector regression tests but correctly stopped because `device-evidence/boot.img` and `device-evidence/dtbo.img` were absent from the repository checkout. This is missing real device input, not a parser failure.
- Run `51303988158` (runtime acceptance #37) passed validator regression tests but correctly stopped because `device-evidence/runtime` was not supplied. A CI runner cannot independently boot the phone.
- Run `51303988192` (recovery failure analysis #7) passed. This only verifies the pstore analyzer/collector path; it is not a boot-success test.
- Run `51305912417` (stock evidence gate #2) exposed a CI defect: the workflow referenced a missing `test_stock_evidence_manifest.py` module. Added the validator and tests to repair this.
- Run `51306992112` (stock evidence gate #6) failed because the first workflow repair wrote malformed YAML/shell line continuations. Replaced the workflow file with a clean version. Do not count this run as validation.
- Earlier stock evidence gate run `51306944426` passed before the test module existed; it is not evidence for the repaired validator/test pair.
- Latest KGSL main CI run `51302352115` is green; the repaired stock evidence workflow must complete on the latest `main` commit before its CI repair is marked validated.

## Acceptance rule

The only acceptable physical boot result is:

`POCO splash -> Android bootanimation completes -> launcher/HOME is foreground`

A logo-only boot, black screen, reboot loop, kernel compile, DTB compile, successful vmlinux link, or passing static test is a failure to meet this acceptance target. Do not claim boot-ready or produce a flashable package from compile-only artifacts.

## Next work order

1. Complete and rerun the repaired stock evidence manifest CI.
2. Obtain and inspect fresh real stock boot.img, DTBO, vbmeta and (if applicable) vendor_boot images; compare exact header/cmdline/DTBO metadata rather than guessing.
3. Build a candidate only after boot-chain metadata is known; package with matching ramdisk/DTBO/AVB strategy and verify the resulting image structurally.
4. Keep KGSL runtime validation separate: firmware/GMU, GPU-node ownership, vendor ioctl/sysfs ABI, GPU HAL and display DPU/DSI.
5. Flash only after the recovery/rollback path is confirmed, then capture runtime evidence. Mark success only after bootanimation completion and HOME are both proven on the POCO F1.


## Follow-up CI status — 2026-12-23

- [x] Stock evidence validator regression suite passed in run `51306973201` (#5): all four unit tests passed, manifest validation passed, and artifact `17652280341` was uploaded. This run validated the script/test pair before the final workflow-output formatting repair.
- [x] Corrected the stock evidence workflow YAML and report artifact paths in commit `fc45028b6632bf3882d50299b9399b4b3c4ce9ed`.
- [ ] Run `51307035463` (#7) is validating that final workflow revision; checkout is in progress at this update. Its result is not yet known.
- [ ] Kernel build run `51306973254` (#247) passed source invariants and the LLVM purge stage; dependency installation was still running. No Image.gz/DTB result is claimed yet.
- [ ] Boot-chain audit run `51306973375` (#36) is still in progress; no real boot.img or dtbo.img has been committed, so it cannot establish the real image chain.


- [x] Final repaired stock evidence gate run `51307035463` (#7, commit `fc45028b6632bf3882d50299b9399b4b3c4ce9ed`) completed successfully. All four regression tests, manifest validation, and report artifact upload passed; artifact `17652365135` (1,857 bytes) was published. This green result means the manifest is well-formed and the report correctly records blockers; it does **not** mean boot readiness or flash approval.
- [x] Boot-chain audit run `51306973375` (#36) passed KGSL source preparation, collector shell syntax, and all read-only inspector tests, then correctly failed the binary-evidence gate because no real `boot.img` or `dtbo.img` was supplied. This is the current real boot-chain blocker, not a kernel compile failure.
- [ ] LLVM/kernel build run `51306973254` (#247) has passed source invariants, removal of preinstalled LLVM/Clang, and dependency installation; official LLVM installation was still running at the last check. Full Image.gz/DTB build result remains pending.
