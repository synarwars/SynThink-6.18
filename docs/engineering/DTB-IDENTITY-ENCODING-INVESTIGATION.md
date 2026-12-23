# SynThink 6.18 — DTB identity encoding investigation

Updated: 2026-12-23
Target: POCO F1 / beryllium / SDM845
Branch: `main`

## Verified facts

- [x] LLVM build #274 (`51330882660`) completed successfully.
- [x] Preboot source gate #15 (`51331083226`) completed successfully.
- [x] Artifact acceptance #27 (`51331467601`) completed successfully for kernel/DTB structure and Image.gz-dtb concatenation. This is not Android boot or flash-package acceptance.
- [x] Dual-panel DTB identity audit #6 (`51331467588`) downloaded the exact #274 artifact and ran the comparison for EBBG and Tianma. The prior audit reported raw decimal differences.
- [x] Source DTS confirms both panel variants include `sdm845-xiaomi-beryllium-common.dtsi`; that common file declares `qcom,board-id = <69 0>` and `qcom,msm-id = <QCOM_ID_SDM845 0x20001>`.
- [x] `include/dt-bindings/arm/qcom,ids.h` defines `QCOM_ID_SDM845` as 321.
- [x] The recorded device diagnostic numbers convert by 32-bit byte swap to the exact source/build values:
  - board-id: 1157627904 (0x45000000) -> 69 (0x00000045)
  - msm-id cell 1: 1090584576 (0x41010000) -> 321 (0x00000141)
  - msm-id cell 2: 16777728 (0x01000200) -> 131073 (0x00020001)
- [x] Added a diagnostic-only byte-order classifier and regression test. It records the potential byte-order explanation but does not silently normalize the manifest or convert a mismatch into flash approval.
- [x] Updated the dual-panel identity report summary to distinguish `REVIEW_BYTE_ORDER` from a clean PASS or an unrelated FAIL.

## Interpretation — not yet proven

The three recorded values are an exact 32-bit byte-swapped representation of the upstream FDT cells. This is consistent with a little-endian host-word dump of big-endian FDT property bytes. However, the original device diagnostic command/output format is not preserved in the manifest. Therefore the byte-order explanation is a strong hypothesis, not yet verified provenance.

Do not change the recorded raw evidence, DTS values, or pass criteria until the original diagnostic collection method is confirmed from existing source evidence. The updated audit deliberately remains non-passing for `REVIEW_BYTE_ORDER`.

## Current CI boundary

- [x] LLVM build #274: SUCCESS.
- [x] Preboot gate #15: SUCCESS.
- [x] Artifact acceptance #27: SUCCESS.
- [x] Previous DTB audit #6: ran both panel variants and reported the raw mismatch.
- [x] New byte-order diagnostic regression passed in build #276's source/image-inspector test step and boot/AVB source audit #54.
- [ ] Wait for build #276 and its dependent dual-panel DTB report using the updated summary classification.
- [ ] Verify the actual bootloader-selected DTB and overlay path from a valid stock boot/DTBO evidence source.
- [ ] Reconcile the stock boot SHA-256 discrepancy and invalid all-zero DTBO capture.
- [ ] AVB signature/trust/rollback verification against actual stock images remains pending.
- [ ] Preserve and validate the actual boot image header, ramdisk, cmdline and DTB during any candidate repack.
- [ ] Production KGSL/vendor GPU runtime and panel/touch runtime remain unverified.
- [ ] Physical acceptance remains unverified: POCO splash -> completed Android bootanimation -> foreground HOME, with display and touch functional.
- [ ] No boot image or recovery ZIP is approved for flashing.

## CI and safety policy

The LLVM workflow runs the full `scripts/synthink/test_*.py` suite and triggers for DT source or `scripts/synthink/**` changes. The preboot gate runs the same regression suite. The dependent DTB identity workflow downloads DTBs from the exact successful build. A successful compiler or artifact check must never be described as a physical boot result.
