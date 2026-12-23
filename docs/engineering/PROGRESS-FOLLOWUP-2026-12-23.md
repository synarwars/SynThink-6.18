# SynThink 6.18 — progress follow-up (2026-12-23)

Active branch: `main` only. README unchanged.

## Completed in this continuation

- [x] Rechecked recent GitHub Actions. LLVM build #274 (`51330882660`), preboot gate #15 (`51331083226`) and artifact acceptance #27 (`51331467601`) passed.
- [x] Confirmed DTB audit #6 (`51331467588`) ran against the exact successful #274 artifact and compared both EBBG and Tianma.
- [x] Investigated the current DTB identity discrepancy against the actual common DTS and `qcom,ids.h`. The device diagnostic decimal cells are exact 32-bit byte-swapped forms of the current compiled values. This points to a possible little-endian raw-word diagnostic artifact; original collection command is not preserved, so this is not treated as proven.
- [x] Added byte-swap diagnostic reporting to `scripts/synthink/audit_beryllium_dtb_identity.py`; it never rewrites evidence and never grants flash approval.
- [x] Added a regression test for the exact byte-swapped relationship.
- [x] Updated dual-panel identity workflow summary to distinguish `REVIEW_BYTE_ORDER` from PASS and ordinary FAIL.
- [x] Added `docs/engineering/DTB-IDENTITY-ENCODING-INVESTIGATION.md` with evidence, interpretation and blockers.
- [x] Corrected a contradictory runtime gate: boot-to-HOME acceptance no longer requires KGSL binding or `msm.skip_gpu=1`, because production KGSL is intentionally isolated/disabled pending vendor ABI and firmware validation. KGSL acceleration is now explicitly a separate release gate.
- [x] Updated runtime validator tests to prove HOME acceptance is independent of GPU workaround flags and KGSL artifacts; the actual HOME, bootanimation, display and touchscreen checks remain mandatory.
- [x] Merged runtime collector shell syntax and collector regression tests into the single boot-to-HOME workflow, then removed the duplicate legacy runtime workflow to prevent two competing acceptance definitions.
- [x] Audited DTB identity artifact #8: both EBBG and Tianma returned `REVIEW_BYTE_ORDER`; both show exact byte-swapped correspondence. The workflow correctly exits non-zero and keeps `flash_approval=false`.

## Current Actions (latest observed)

- [x] LLVM build #276 (`51332029961`): SUCCESS; all steps completed and artifact published. Build #275 was cancelled by the newer same-branch run.
- [x] Artifact acceptance #29 (`51332557824`): SUCCESS; exact build artifact manifest, Image.gz, both panel DTBs and combined payload structure validated.
- [x] DTB identity audit #8 (`51332557613`): completed with expected diagnostic `REVIEW_BYTE_ORDER` for both panel variants, not PASS; raw mismatch preserved and flash approval false.
- [x] Preboot gate #20 (`51332841183`): SUCCESS after updated runtime tests and full source/config/collector checks.
- [ ] LLVM build #278 (`51332779452`): IN PROGRESS at latest poll; old Clang/LLVM purge, dependency install, LLVM 23.1.8 install, compiler/AArch64 validation and cache restore passed; ARM64 config/preparation is running.
- [x] Preboot gate #21 (`51332997627`): SUCCESS; full source regression, production/experiment config boundary, BakaSU/touch checks and collector syntax passed.
- [x] Runtime boot-to-HOME #6 (`51332997513`): collector/parser regression tests passed; acceptance report is BLOCKED because no real device evidence directory exists. Artifact `17662897178` explicitly reports missing POCO F1 runtime evidence and `flash_approval=false`.
- [x] Preboot gate #16 (`51332023790`): SUCCESS.
- [ ] Preboot gate #17 (`51332029998`): PENDING at last poll.
- [x] Boot/AVB source audit #54 (`51332030047`): SUCCESS for source and image-inspector checks only; not AVB signature validation.
- [x] Boot/AVB source audit #54 and build #276 source regression step both passed the new byte-order diagnostic tests.
- [x] Artifact acceptance #29 (`51332557824`): structural manifest, compressed kernel, panel DTBs and combined payload checks passed; report upload was still running at last poll.
- [ ] DTB identity audit #8 (`51332557613`): running against exact #276 build artifact; report not yet available.

## Still pending / release blockers

- [ ] Confirm the original device DTB diagnostic command or existing captured bytes so the possible host-endian interpretation can be verified, not guessed. Audit #8 confirms the same byte-swap pattern in both panels but deliberately does not promote it to PASS.
- [ ] Verify actual bootloader DTB selection and overlay path using valid stock boot/DTBO evidence.
- [ ] Reconcile the recorded stock boot SHA-256 discrepancy and invalid all-zero DTBO capture.
- [ ] Verify AVB signature/trust/rollback against the actual stock images.
- [ ] Validate byte-preserving Android boot image repack, including header, ramdisk, cmdline and selected DTB.
- [ ] Complete production KGSL/vendor GPU runtime integration and display/touch runtime checks.
- [ ] Obtain physical runtime proof for POCO splash -> completed bootanimation -> foreground HOME, with display/touch active. CI cannot emulate this handset acceptance.
- [ ] Add and pass a separate GPU/KGSL runtime acceptance gate before release; boot-to-HOME PASS does not certify GPU acceleration.
- [ ] No flashable ZIP or boot image is approved. No bootanimation or HOME success is claimed.

## Rules retained

- All work remains on `main`; no branches created.
- No README changes.
- Experimental KGSL remains isolated from production.
- CI build, source, DTB structure and artifact checks are not physical boot acceptance.
