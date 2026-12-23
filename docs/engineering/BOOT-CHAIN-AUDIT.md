# POCO F1 boot-chain audit — SynThink 6.18

Audit date: 2026-12-23
Target: Xiaomi POCO F1 / beryllium / SDM845
Status: evidence collection; no flashable package produced.

## Confirmed device layout

- Boot and DTBO are separate partitions.
- Boot partition was identified as `/dev/block/sde45`; DTBO as `/dev/block/sde37`.
- System and vendor are separate static partitions; no dynamic `super` partition was found.
- The known-good Android 13 boot image was previously supplied by the user and is the required reference. Do not substitute a generic SDM845 boot image or request a replacement unnecessarily.

## Confirmed build output

CI #99 (run `51211830423`) successfully builds and publishes:
- ARM64 `Image.gz`
- EBBG and Tianma DTBs as separate files
- final `.config`, `System.map`, and a SHA-256 manifest

The final config enables `CONFIG_ARM64`, `CONFIG_COMPAT`, `CONFIG_BLK_DEV_INITRD`, `CONFIG_OF` and `CONFIG_OF_FLATTREE`. Kernel command line is empty and `CONFIG_ARM_APPENDED_DTB` is unset. The build artifact is not an Android boot image.

## Required facts before packaging

The following must be extracted from the actual known-good boot image and its matching device metadata; do not infer them from the SoC or from another phone:

- Android boot image header version and exact header fields.
- Page size, kernel/ramdisk/second-stage sizes and offsets, and whether the boot image embeds a DTB.
- Kernel compression/format expected by the bootloader.
- Existing ramdisk contents and required init/fstab/verity integration.
- Boot image command line and bootconfig, preserving required device-specific arguments.
- DTBO image metadata, board/revision entries and overlay selection behavior.
- AVB/vbmeta chain, rollback and signature policy; whether the target recovery/bootloader accepts an unsigned repack.
- Boot partition capacity and alignment constraints.

## Packaging safety rules

1. Never write the standalone `Image.gz` or either standalone DTB directly to the boot partition.
2. Do not append a DTB or choose a header version until the original image proves that layout.
3. Preserve the original ramdisk, command line, bootconfig and required header fields unless a measured incompatibility requires a documented change.
4. Do not rebuild or replace `dtbo.img` merely because two kernel DTBs exist. Determine the actual bootloader overlay flow first.
5. Keep the original known-good boot image as the rollback path.
6. A package may be labelled flashable only after it contains a correctly reconstructed boot image, passes structural inspection and is validated against the target recovery/partition layout. Successful CI compilation alone is not a boot test.

## Current checklist

- [x] Separate boot and DTBO partitions identified.
- [x] Static system/vendor partition layout identified; no dynamic super partition.
- [x] Clean Linux 6.18 ARM64 build and both panel DTBs produced by CI #99.
- [x] Artifact archive and all five payload hashes independently verified.
- [ ] Parse original boot image header and component offsets.
- [ ] Inspect original ramdisk, fstab and bootconfig/cmdline.
- [ ] Inspect original DTBO table and overlay compatibility/selection.
- [ ] Confirm AVB/vbmeta acceptance and boot partition size limits.
- [ ] Implement deterministic boot image reconstruction and structural verifier.
- [ ] Build recovery ZIP with safe backup/rollback behavior.
- [ ] Test boot, display and touch on the POCO F1.


## CI #99 artifact verification and address-space audit (2026-12-23)

- [x] CI #99 completed successfully (run `51211830423`, source `0eaea087631d460163dc0dd4bd6b28944645ddbb`); all ten workflow steps passed and artifact `17611974272` was published.
- [x] Downloaded the artifact and independently recomputed the five payload SHA-256 values; all match `BUILD-MANIFEST.txt`. Archive digest: `dc0fff2787a161dc20c2362216874b2baaa9aa38bad98cd162904f8a4a4235ce`.
- [x] Inspected the actual CI #99 `.config`: it selected 4K pages but also `ARM64_VA_BITS=52`, `ARM64_PA_BITS=52`, and `CONFIG_ARM64_LPA2=y`. The upstream Kconfig describes 52-bit VA as optional and reverts to 48-bit when unsupported, but this is unnecessary configuration risk for the older SDM845/Kryo 385 target and reduces pointer-authentication address bits on hardware that supports 52-bit VA.
- [x] Updated `arch/arm64/configs/synthink_beryllium.config` in commit `02dc0332a83ccca35f905fe66d84d5564951145a` to request 48-bit VA and 48-bit PA, disabling 52-bit VA/PA and LPA2 for this device target.
- [x] Updated the LLVM workflow in commit `4ebe67bfdeeca42851c8f59327cfd4bf7ffe71a0` to assert the final merged configuration is 48-bit VA/PA and LPA2-disabled after `olddefconfig`.
- [ ] CI must prove that `merge_config.sh`/Kconfig retain the intended 48-bit selections and the complete kernel still builds. CI #99 remains valid for the previous 52-bit config only; it does not validate these newer commits.
- [ ] Boot header, ramdisk, command line/bootconfig, DTBO and AVB metadata are still unavailable for local inspection in this workflow. Do not package or flash based on guessed values.

## Address-space configuration handoff (2026-12-23)

- [x] Audited CI #99's actual configuration and found it used 52-bit VA/PA with LPA2 enabled; that artifact is a historical compile baseline, not the intended final SDM845 configuration.
- [x] Updated the Beryllium config fragment to select 48-bit VA/PA and disable 52-bit VA/PA/LPA2. The workflow now checks the resolved numeric Kconfig values (`CONFIG_ARM64_VA_BITS=48`, `CONFIG_ARM64_PA_BITS=48`) and rejects enabled 52-bit/LPA2 symbols.
- [x] CI #101 (run `51213776414`) failed in the newly added config assertion stage before compilation. Its log shows the source/BakaSU checks and `olddefconfig` completed; it is not a kernel compile or device boot failure.
- [x] Replaced the fragile individual choice-symbol text assertions with semantic checks of the final numeric values in commit `bee7144ae281ba2f458b63c74429ddc64c82e29b`.
- [x] CI #102 (run `51214309355`, commit `bee7144ae281ba2f458b63c74429ddc64c82e29b`) completed successfully; the effective 48-bit config, full Image.gz/DTB build, validators and artifact were independently verified in the section below.
- [ ] Boot header/ramdisk/DTBO/AVB extraction, recovery ZIP, and physical boot/display/touch/BakaSU runtime tests remain open. Do not use CI #99's old config artifact as a flashable package.

## CI #102 — 48-bit SDM845 build verified (2026-12-23)

- [x] CI #102 completed successfully: run `51214309355`, source commit `bee7144ae281ba2f458b63c74429ddc64c82e29b`. All workflow steps passed, including BakaSU Manual Hook source checks, clean LLVM 23.1.8 setup, final Kconfig validation, kernel link, both DTBs, compiled-DTB validator, manifest validation and artifact publication.
- [x] Effective configuration verified in the CI log and downloaded artifact: `CONFIG_ARM64_VA_BITS=48`, `CONFIG_ARM64_PA_BITS=48`; 52-bit VA, 52-bit PA and LPA2 are disabled. `CONFIG_KSU=y` and `CONFIG_KSU_MANUAL_HOOK=y` are enabled; page size is 4K.
- [x] Compiled EBBG and Tianma DTBs both passed the board/panel/touchscreen wiring validator, including I2C addresses, IRQ/reset, regulators, pinctrl and 1080x2246 geometry.
- [x] Artifact `17614043704` downloaded and independently inspected. Archive SHA-256: `7349dbebdc22106a4d7f47469b4ceeabc22e20980cd26f48e1fbef75f278ca93`. It contains exactly six entries: Image.gz, two DTBs, .config, System.map and BUILD-MANIFEST.txt. It is not a boot.img or recovery ZIP.
- [x] Independently recomputed payload SHA-256 values and matched the embedded manifest:
  - Image.gz: `12c8acf0a435773388a2a76152a7ca48d96f38969c04f33d1f8ec1ec8acc8f9e`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - .config: `d82961da36d590b20dd5a714e58ab59379a34b78ae91087d8ef9cb0cfd2e9e02`
  - System.map: `696abc349ca947cc76ee9715bad1b7939afb899db615074de14436634f6cf6eb`
- [ ] Original Android boot image header/ramdisk/cmdline/bootconfig, DTBO metadata and AVB/vbmeta policy still need device-matched inspection. No boot image or flashable ZIP has been generated.
- [ ] Physical boot, display, touch, suspend/wake and BakaSU Manager/root runtime remain untested. DT2W is not implemented/verified.

## CI #102: 48-bit configuration and artifact verified (2026-12-23)

- [x] CI #102 completed successfully: run `51214309355`, source commit `bee7144ae281ba2f458b63c74429ddc64c82e29b`, LLVM 23.1.8. All workflow steps passed, including BakaSU manual-hook source checks, LLVM cleanup/toolchain verification, configuration preparation, Image.gz + both DTBs build, compiled-DTB validator, manifest verification and artifact publication.
- [x] The effective final configuration explicitly reports `CONFIG_ARM64_VA_BITS=48`, `CONFIG_ARM64_PA_BITS=48`; 52-bit VA, 52-bit PA and `CONFIG_ARM64_LPA2` are disabled. This closes the configuration/build gate that was not validated by CI #99.
- [x] Artifact `17614043704` downloaded and independently inspected. Archive SHA-256: `7349dbebdc22106a4d7f47469b4ceeabc22e20980cd26f48e1fbef75f278ca93`.
- [x] All five payload hashes independently recomputed and match the embedded manifest: Image.gz `12c8acf0a435773388a2a76152a7ca48d96f38969c04f33d1f8ec1ec8acc8f9e`; EBBG DTB `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`; Tianma DTB `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`; .config `d82961da36d590b20dd5a714e58ab59379a34b78ae91087d8ef9cb0cfd2e9e02`; System.map `696abc349ca947cc76ee9715bad1b7939afb899db615074de14436634f6cf6eb`.
- [x] Artifact contents are exactly the build outputs (Image.gz, two standalone DTBs, .config, System.map, manifest). It is still not an Android `boot.img` or recovery ZIP and must not be flashed directly.
- [ ] Parse the user's original known-good boot image to establish header version, page size, kernel/ramdisk/DTB layout, command line and bootconfig. The source image is not available in this execution workspace, so no values are inferred.
- [ ] Inspect original ramdisk/fstab, matching DTBO table/overlay selection, AVB/vbmeta and boot partition capacity before implementing a repacker.
- [ ] Recovery ZIP, safe backup/rollback, physical boot/display/touch, suspend/wake and BakaSU runtime tests remain pending. DT2W is not implemented/verified.

## Read-only Android boot image inspection tooling (2026-12-23)

- [x] Added \`scripts/synthink/inspect_android_bootimg.py\`, a read-only parser for Android boot header versions 0–4. It reports the header version, declared header/page sizes, kernel and ramdisk offsets/sizes, legacy second-stage/recovery-DTBO/DTB regions where declared, command line, image SHA-256 and bounds errors.
- [x] The tool does not extract, modify, repack or flash images. It does not guess DTB placement for v0, does not inspect vendor_boot, DTBO, AVB/vbmeta or ramdisk contents, and cannot establish which image the POCO F1 bootloader actually accepts.
- [x] Added synthetic unit fixtures covering v0–v4, bad magic, truncation, invalid page size and component overrun in \`scripts/synthink/test_inspect_android_bootimg.py\`.
- [x] Added the unit-test invocation to the LLVM CI source-validation stage so future commits exercise the parser.
- [x] CI #105 / run `51219361570` completed the new boot-image inspector unit-test step successfully, together with the BakaSU and Novatek source invariants. The full kernel build is still running; parser tests are synthetic fixtures only, not a parse of the actual POCO F1 image.
- [ ] Run the inspector against the user's original known-good boot image when it is available in the working environment; preserve the original file and use the JSON report as evidence. No actual device image values have been inferred.
- [ ] Ramdisk/fstab/init, bootconfig, DTBO table/selection, AVB/vbmeta, boot partition size and recovery compatibility still require separate inspection.
- [ ] Repacking, recovery ZIP, physical boot/display/touch and BakaSU runtime tests remain blocked on those device-specific facts.

Reference: AOSP [Boot image header](https://source.android.com/docs/core/architecture/bootloader/boot-image-header) documents the versioned v0–v4 header layouts. Android version alone is not used here to select a header; the parser reads the actual header version field.


## CI #105 — boot-image inspector tests and full kernel build passed (2026-12-23)

- [x] CI #105 / run `51219361570` completed successfully on source commit `bdf26e309d3e81ff8819c041f5162d8024585bf7`.
- [x] The source-validation stage passed the synthetic Android boot-image inspector unit tests plus the BakaSU v1.0.0 Manual Hook and Novatek touchscreen source-invariant checks.
- [x] LLVM 23.1.8 PGO toolchain was installed after the workflow purged the runner's preinstalled Clang/LLVM packages; the workflow verified the active compiler/linker and AArch64 target.
- [x] ARM64 configuration preparation, kernel link, `Image.gz`, both Beryllium DTBs, compiled-DTB validation, manifest/hash validation and artifact upload all passed.
- [x] The compiled DTBs report `xiaomi,beryllium-ebbg qcom,sdm845` and `xiaomi,beryllium qcom,sdm845`; the EBBG FT8719 touchscreen at I2C 0x38 and Tianma Novatek NT36672A touchscreen at I2C 0x01 passed the wiring validator. The validator also passed IRQ/reset, supplies, pinctrl and 1080x2246 geometry checks. This is source/compiled-DTB validation, not a hardware test.
- [x] CI artifact ID `17614463175`, name `SynThink-6.18-beryllium-bdf26e309d3e81ff8819c041f5162d8024585bf7`, size 17,422,864 bytes; GitHub artifact ZIP digest SHA-256: `7d9aa20118380eaa8adc9c4a13bc6b22ea0fd1cee3173b0102522adae54eb8cc`. Retention expires 2027-01-06.
- [x] The build log confirms the artifact contains six outputs: `Image.gz`, EBBG DTB, Tianma DTB, `.config`, `System.map` and `BUILD-MANIFEST.txt`.
- [ ] The artifact is not an Android `boot.img` and is not a recovery-flashable ZIP. Do not flash `Image.gz` or standalone DTBs.
- [ ] The parser tests use synthetic fixtures only. The original known-good POCO F1 boot image has not been parsed in this workspace; no header version, offsets, ramdisk layout, cmdline or bootconfig values are claimed.
- [ ] Still required before packaging: inspect the actual boot image and ramdisk/fstab/init, match DTBO metadata/overlay selection, inspect AVB/vbmeta and boot partition constraints, then structurally validate a reconstructed boot image and recovery package.
- [ ] Physical POCO F1 boot/display/touch/suspend-wake and BakaSU Manager/root runtime remain untested. DT2W is not verified.


## CI #105 — complete LLVM build verified (2026-12-23)

- [x] CI #105 / run `51219361570`, source commit `bdf26e309d3e81ff8819c041f5162d8024585bf7`, completed successfully. All workflow steps passed: boot-image inspector unit tests and BakaSU/Novatek source checks; removal of preinstalled Clang/LLVM; installation and AArch64 verification of official PGO LLVM 23.1.8; ARM64 configuration; full kernel link and `Image.gz`; both panel DTBs; compiled-DTB wiring checks; manifest verification and artifact upload.
- [x] Build log confirms successful final link (`vmlinux`), `System.map`, `Image`, and `Image.gz`. Both compiled panel/touch paths passed: EBBG FT8719 at I2C 0x38 and Tianma NT36672A at I2C 0x01, including GPIO, regulator, pinctrl and 1080x2246 checks.
- [x] Artifact `17614463175`, name `SynThink-6.18-beryllium-bdf26e309d3e81ff8819c041f5162d8024585bf7`, size 17,422,864 bytes. GitHub-reported archive SHA-256: `7d9aa20118380eaa8adc9c4a13bc6b22ea0fd1cee3173b0102522adae54eb8cc`; retention expires 2027-01-06.
- [x] Artifact file list confirmed by workflow upload log: six files — `Image.gz`, EBBG DTB, Tianma DTB, `.config`, `System.map`, and `BUILD-MANIFEST.txt`.
- [ ] Independently download/extract artifact and recompute each payload hash against its manifest; archive digest alone is not payload-level verification.
- [ ] The artifact is not an Android `boot.img` or recovery ZIP. Do not flash the standalone kernel or DTBs.
- [ ] Actual known-good POCO F1 boot image parsing, ramdisk/fstab/init, bootconfig/cmdline, DTBO/AVB audit, recovery packaging and physical boot/display/touch/suspend/BakaSU runtime remain pending. Synthetic parser tests are not device-image evidence.

 
## Boot inspector hardening — pending CI #106/#107 (2026-12-23)

- [x] Hardened the legacy v1/v2 recovery-DTBO parser to reject a declared recovery-DTBO region that starts before the end of the preceding header/kernel/ramdisk/second-stage data. Page-alignment and total-image bounds checks remain enforced.
- [x] Added synthetic regression cases for overlapping recovery-DTBO, unaligned recovery-DTBO and v2 DTB overrun.
- [ ] CI #106 (run `51221113180`) and CI #107 (run `51221121166`) were triggered by the parser/test commits; final status and test results have not yet been confirmed. Do not mark these new cases passed until a run completes successfully.
- [ ] These are parser safety checks only; they do not provide the missing real-device boot image, ramdisk, DTBO or AVB facts.

- [x] Follow-up status check: CI #106 / run `51221113180` was cancelled when the next push superseded it; it is not validation evidence.
- [ ] CI #107 / run `51221121166` is currently in progress on the parser-test commit `d1213c987b71d865a37e17aeae5138cf86724411`. Checkout has started; source tests and build stages are still pending.


## CI #105 artifact payload verification (2026-12-23)

- [x] Downloaded artifact `17614463175` and verified the local archive SHA-256 exactly matches GitHub's digest: `7d9aa20118380eaa8adc9c4a13bc6b22ea0fd1cee3173b0102522adae54eb8cc`.
- [x] Extracted exactly six files and independently recomputed all five payload hashes; every value matches `synthink-manifest/BUILD-MANIFEST.txt`:
  - `Image.gz`: `75deb5150b48bc36a51443bdad8a73cb6eaeec44a0c101a7dac5ee800394194d`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config`: `d82961da36d590b20dd5a714e58ab59379a34b78ae91087d8ef9cb0cfd2e9e02`
  - `System.map`: `d4fa11327f2d9a61f891fb8f08503bfd978f4a875468a8aff0e786fe782fefbf`
- [x] Artifact integrity is now verified at both archive and payload levels. It remains build output only, not a boot.img or flashable ZIP.


## Parser hardening CI handoff — #107 in progress (2026-12-23)

- [x] CI #106 (run `51221113180`) was cancelled by the subsequent push; it is not validation evidence.
- [x] CI #107 (run `51221121166`, source `d1213c987b71d865a37e17aeae5138cf86724411`) passed the complete source-validation step, including all current boot-image inspector unit tests and BakaSU/Novatek source invariants.
- [x] The run also completed the old Clang/LLVM purge; kernel dependency installation was in progress at the latest check.
- [ ] Await LLVM installation, final ARM64 configuration, complete kernel link/Image.gz, both DTB validations and artifact publication before marking CI #107 complete.
- [ ] Parser hardening remains synthetic-test evidence only until the actual POCO F1 boot image is parsed.


## Status correction — CI #107 completed successfully (2026-12-23)

This section supersedes the earlier entries above that say CI #107 is pending, running, or awaiting artifact publication.

- [x] CI #107 / run `51221121166`, source commit `d1213c987b71d865a37e17aeae5138cf86724411`, completed with conclusion `success`.
- [x] All 10 workflow stages passed, including the boot-image inspector regression suite (including recovery-DTBO overlap/alignment and v2 DTB bounds cases), BakaSU/Novatek source checks, clean LLVM 23.1.8 setup, ARM64 configuration, kernel link, `Image.gz`, both compiled panel DTBs, DTB wiring checks, manifest validation and artifact publication.
- [x] CI artifact ID `17614094983`, name `SynThink-6.18-beryllium-d1213c987b71d865a37e17aeae5138cf86724411`, size 17,422,460 bytes; GitHub archive SHA-256 `1f876eea1088bea74afe9f785d56b5c223d2e8fbd109005c43cdb53cddcf15f6`; retention through 2027-01-06. [Run and artifact](https://github.com/synarwars/SynThink-6.18/actions/runs/51221121166).
- [x] Build log confirms six outputs only: `Image.gz`, EBBG DTB, Tianma DTB, `.config`, `System.map`, and `BUILD-MANIFEST.txt`.
- [ ] Payload hashes for this #107 artifact have not yet been independently recomputed outside CI. CI manifest verification passed.
- [ ] This does not create a boot.img or flashable recovery ZIP. Real boot image/ramdisk/DTBO/AVB inspection and device testing remain pending.


## Vendor boot v3/v4 inspector added — CI #108/#109 pending (2026-12-23)

- [x] Added read-only `scripts/synthink/inspect_vendor_bootimg.py` for Android `vendor_boot` header versions 3 and 4. It reports header fields and checked component regions; for v4 it also parses ramdisk table entries and board-ID words.
- [x] Added synthetic tests in `scripts/synthink/test_inspect_vendor_bootimg.py` for v3 layout, v4 table/bootconfig, bad magic, invalid page size, undersized table entry, ramdisk-table range overflow and DTB overrun.
- [x] Existing workflow uses generic unittest discovery (`test_*.py`), so the new tests are included without a workflow-specific test command.
- [ ] CI #108 (run `512211?`, commit `7d92e7ee3a252ad18ac6dab04d97d57ed8fa82f2`) is running; CI #109 (commit `3576a49bb49c3d540ed7461d8fdcac4876ec72af`) is queued/running after the test file push. Await successful source tests and full build before marking this inspector validated.
- [ ] The parser is based on AOSP's published `vendor_boot_img_hdr_v3/v4` and v4 ramdisk table definitions: https://android.googlesource.com/platform/system/tools/mkbootimg/+/refs/heads/main/include/bootimg/bootimg.h . It is not yet tested against a real vendor_boot image.
- [ ] The POCO F1 device facts previously collected show static partitions and no `super`; do not assume a modern vendor_boot partition exists. Confirm the actual boot/vendor_boot partition map before using this parser or creating a modern boot package.
- [ ] This tool does not parse DTBO tables, AVB/vbmeta, generic bootconfig semantics, ramdisk contents or bootloader selection policy. It never writes or repacks images.

- [x] CI #108 / run `51221766748` was cancelled by the subsequent test-file push; it is not validation evidence.
- [ ] CI #109 / run `51221772628`, source commit `3576a49bb49c3d540ed7461d8fdcac4876ec72af`, is currently in progress. Checkout has started; source-validation tests and build stages are pending.


## CI #107 complete — parser hardening and artifact integrity (2026-12-23)

- [x] CI #107 / run `51221121166`, commit `d1213c987b71d865a37e17aeae5138cf86724411`, completed successfully. All source checks, LLVM 23.1.8 toolchain verification, ARM64 configuration, full kernel link, `Image.gz`, both DTBs, compiled-DTB validation and artifact publication passed.
- [x] The added malformed-image regression cases passed: recovery-DTBO overlap, unaligned recovery-DTBO and v2 DTB bounds.
- [x] Artifact `17614094983` was downloaded. ZIP SHA-256 independently matches GitHub digest `1f876eea1088bea74afe9f785d56b5c223d2e8fbd109005c43cdb53cddcf15f6`.
- [x] Extracted six-file payload checked against `BUILD-MANIFEST.txt`; all five payload hashes passed:
  - `Image.gz`: `0cde03b5b911ac5e585a1c8e7f95b8398fe6f04414f43ed8bc23dcc4b40de299`
  - EBBG DTB: `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`
  - Tianma DTB: `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`
  - `.config`: `d82961da36d590b20dd5a714e58ab59379a34b78ae91087d8ef9cb0cfd2e9e02`
  - `System.map`: `5c744d0a20d657e61145ade0ee3a6ba1907627934c0adaf15079597a7b376276`
- [ ] The artifact remains raw build output only, not a boot.img or recovery ZIP. Device boot/runtime validation is still outstanding.

## DTBO inspector and vendor_boot test follow-up (2026-12-23)

- [x] Added read-only `scripts/synthink/inspect_dtbo.py` for Android DTBO table versions 0–2. It validates table dimensions, metadata bounds, entry bounds/alignment/overlap, supported compression flags and uncompressed FDT header size. It reports IDs/revisions/custom fields but does not extract/apply overlays or infer bootloader selection.
- [x] Added synthetic tests for DTBO v0/v1/v2, bad magic, truncated entry table, metadata overlap, unaligned entry and invalid FDT size.
- [ ] CI #112 / run `51221898986` is building the corrected DTBO test fixture; final source-test and build status is pending.
- [x] CI #109 / run `51221772628` exposed a vendor_boot inspector string-decoding defect: NUL-padded ramdisk names were returned with trailing NUL bytes.
- [x] Fixed `c_string()` in `inspect_vendor_bootimg.py` to split at an actual NUL byte.
- [ ] CI #113 / run `51221947039` is queued for the vendor_boot fix and current source suite. Do not count the fix as validated until it passes.
- [ ] All inspectors still use synthetic fixtures only; no real POCO F1 boot, vendor_boot or DTBO image has been parsed. The device's known-good boot image remains unverified at the byte level.

- [x] CI #112 / run `51221898986` was cancelled by the next source push before checkout completed; it is not a test result.
- [ ] CI #113 / run `51221947039` is in progress on vendor_boot string fix commit `433dd1619cc9851c0fb43bbbc22e1e7a61368603`; source validation has not yet completed.

- [x] CI #113 source-validation step passed on commit `433dd1619cc9851c0fb43bbbc22e1e7a61368603`, including the corrected vendor_boot NUL-string test, all boot-image and DTBO synthetic tests, and BakaSU/Novatek source invariants.
- [ ] CI #113 has not yet completed LLVM setup, kernel link, compiled-DTB checks or artifact publication; full-build result remains pending.


## CI #113 parser/build handoff correction (2026-12-23)

This entry supersedes the earlier lines in this file that describe CI #113 as running or awaiting LLVM/build completion.

- [x] CI #113 / run `51221947039` completed successfully on `433dd1619cc9851c0fb43bbbc22e1e7a61368603`; all ten workflow steps passed.
- [x] Android boot-image v0-v4, vendor_boot v3/v4 and DTBO v0-v2 synthetic parser suites passed in the source-validation stage.
- [x] The full Linux 6.18.70 build, Image.gz, both Beryllium DTBs and manifest publication passed.
- [x] Artifact `17615677838` downloaded; archive SHA-256 `5d99768191436fb3de1de4f6569d500e5c634f169a2c6dadec38b64aaed53c3b`. All five payload hashes independently match the embedded manifest.
- [ ] No real POCO F1 boot.img, vendor_boot or DTBO bytes have been parsed in this work session. Synthetic fixtures do not establish the device's actual header version, component offsets, ramdisk format, cmdline, bootconfig or overlay selection.
- [ ] Before packaging: inspect the actual boot image, ramdisk contents and fstab/init; inspect the actual DTBO image and match overlay board IDs/revisions against the compiled panel DTBs; inspect AVB/vbmeta and boot partition constraints.
- [ ] Device partition facts previously collected indicate legacy static partitions and no super partition; no modern vendor_boot partition has been established. Do not create a vendor_boot image based only on the generic parser.
- [ ] Boot.img reconstruction, recovery ZIP, physical boot/display/touch/suspend-wake and BakaSU runtime tests remain blocked on direct device-image/runtime evidence. Do not flash raw CI artifacts.


## Vendor_boot v4 ramdisk table overlap hardening (2026-12-23)

- [x] Read-only vendor_boot v4 inspector now rejects ramdisk table entries whose byte ranges overlap another entry, in addition to existing bounds checks against the vendor ramdisk section.
- [x] Added a synthetic regression fixture with overlapping platform/recovery ramdisk ranges.
- [ ] The new regression is pending the next complete CI run; do not count the source change as CI-verified until the test suite and full build pass.
- [ ] This parser hardening does not establish that this POCO F1 uses vendor_boot. Device partition evidence still indicates legacy separate boot and DTBO partitions; inspect actual image/partition metadata before packaging.


## Read-only ramdisk inspection tooling (2026-12-23)

- [x] Added `scripts/synthink/inspect_ramdisk.py`: read-only parser for Android ramdisk CPIO newc/crc archives, with gzip, xz and LZMA-alone decoding. It reports paths, file sizes/types, SHA-256 of regular-file payloads, init presence and fstab candidates; it does not extract, execute, write or repack.
- [x] Added CPIO bounds and NUL-terminated pathname checks; CRC-format (`070702`) payload checksums are validated rather than silently accepted.
- [x] Added synthetic tests for uncompressed newc/crc, gzip, xz, truncated headers, malformed names, payload overrun, CRC mismatch and explicit LZ4 detection.
- [ ] CI #119/#120 must complete the generic `unittest discover` suite before this inspector is marked validated. #119 may be superseded by #120 after the final test edit.
- [ ] LZ4/Zstandard and vendor-specific wrappers are not decoded by this parser; it reports those formats as unsupported. Actual POCO F1 ramdisk compression must be identified from the real boot image before choosing the next decoder.
- [ ] This tool has not been run against the device's original boot image. Real ramdisk/fstab/init facts, boot reconstruction, DTBO/AVB, recovery ZIP and device runtime remain pending.


## Boot payload and OS-version inspection enhancement (2026-12-23)

- [x] Extended the read-only Android boot image inspector to identify common kernel/ramdisk payload signatures: gzip, LZ4 frame/legacy, XZ, Zstandard, raw ARM64 Image, ELF and cpio-newc. Detection is signature-only; it does not decompress or extract payloads.
- [x] Added decoding of the packed Android boot header OS-version field for legacy v0-v2 and modern v3-v4 headers, retaining the raw integer alongside major/minor/patch/year/month fields.
- [x] Added synthetic regression tests for gzip kernel + cpio-newc ramdisk identification and packed Android OS-version decoding.
- [ ] Await CI for the new parser/test changes before treating the enhancement as validated.
- [ ] This enhancement does not reveal the actual POCO F1 image format until the original known-good boot image is parsed. It does not inspect ramdisk contents, fstab/init, bootconfig, AVB/vbmeta or select DTBO overlays.


## CI handoff correction — parser test runs superseded (2026-12-23)

- [x] CI #114–#122 were superseded/cancelled by subsequent source/test pushes before completion; none of those cancelled runs count as parser validation.
- [x] The vendor_boot v4 overlapping ramdisk-entry guard and regression test remain present on current main.
- [x] Ramdisk parser now validates CPIO CRC payload checksums and requires an empty CPIO trailer payload; boot payload-format/OS-version identification has also been added to the read-only inspection path.
- [ ] CI #123 / run `51223950604` is the current full validation candidate. Await source test, LLVM, full kernel/DTB build and artifact publication before marking the accumulated parser changes verified.
- [ ] Actual POCO F1 boot image, ramdisk, DTBO and AVB bytes remain uninspected; parser tests remain synthetic.


## Parser CI handoff correction — 2026-12-23

This section supersedes the earlier pending-run notes above where they conflict.

- [x] CI #119 (run `51223875040`), #120 (`51223889348`), #121 (`51223921638`), #122 (`51223943706`), #123 (`51223950604`) and #125 (`51224004856`) were cancelled/superseded before a complete source-validation result; none is counted as a pass.
- [x] The boot-image inspector now reports signature-only kernel/ramdisk payload format and decodes the packed Android OS-version field; synthetic tests cover these additions. This does not decompress payloads or infer the actual device image.
- [x] Ramdisk inspector hardening now normalizes gzip/XZ/LZMA decompression errors, rejects non-empty CPIO trailers and validates CPIO CRC payload checksums. Tests include LZMA-alone, corrupt gzip, malformed trailer and CRC mismatch.
- [x] Corrected escaped byte signatures in the boot payload format regression test; latest source commit is `37444533b726ca032fda95a4c76425e60232714e`.
- [ ] CI #124 / run `51223987735` is in progress; CI #126 / run `51224011130` is pending on the corrected test commit. Wait for a complete successful run before marking the parser changes validated.
- [ ] Ramdisk inspector still does not decode LZ4/Zstandard. The original POCO F1 boot image has not been inspected in this execution workspace, so actual compression, init/fstab contents, DTBO matching, AVB and boot packaging remain unknown.


## Consolidated parser handoff — CI #126 queued (2026-12-23)

- [x] Current main includes boot-image header/offset inspection, signature-only kernel/ramdisk format identification, packed OS-version decoding, DTBO v0-v2 table inspection, vendor_boot v3-v4 metadata inspection, and CPIO ramdisk listing/checksum validation.
- [x] Ramdisk parser supports uncompressed newc/crc, gzip, XZ and LZMA-alone. LZ4, Zstandard and vendor-specific wrappers remain explicitly unsupported rather than guessed.
- [x] Vendor_boot v4 parser rejects overlapping ramdisk table entries.
- [ ] CI #126 / run `51224011130` is queued after the latest test fixture correction; no new full validation result is available yet.
- [ ] Synthetic tests do not establish the actual POCO F1 boot format. Parse the previously supplied known-good boot image and matching DTBO before selecting header/layout or overlay.
- [ ] No boot.img or recovery ZIP is produced. Keep flash packaging blocked until ramdisk/fstab/init, cmdline/bootconfig, DTBO selection, AVB/vbmeta and partition constraints are established.


## Ramdisk decompression resource guard (2026-12-23)

- [x] Added a 512 MiB maximum decoded-size guard for gzip, XZ and LZMA-alone ramdisk inputs. The parser rejects output beyond the limit and rejects truncated compressed streams instead of allocating unbounded output.
- [x] Removed a duplicate zlib import and added a regression test that lowers the limit and verifies both gzip and XZ decompression are stopped.
- [ ] Await CI source-validation and full kernel/DTB build for this guard.
- [ ] This is a parser safety limit, not a claim about the actual POCO F1 ramdisk size or compression. The real supplied boot image remains unparsed.


## LZMA output-limit edge-case correction (2026-12-23)

- [x] Added an immediate decoded-size check before draining buffered LZMA output, avoiding a zero max_length request that could otherwise permit unbounded decompression.
- [x] CI #128 was cancelled during checkout and did not execute parser tests or build steps.
- [ ] CI #129 / run 51224246552 is the validation candidate for the corrected guard and accumulated parser suite.


## CI #129 — parser suite and kernel artifact verified (2026-12-23)

- [x] CI #129 / run `51224246552` completed successfully on commit `d86ba51578adb6a730e8e81512c82c203130e633`; all workflow steps passed, including the boot/vendor_boot/DTBO/ramdisk parser tests and full LLVM 23.1.8 kernel/DTB build.
- [x] Artifact `17617836855` downloaded (17,422,811 bytes); archive SHA-256 `5faf33370ca18e2820c03c23300c1a391b2a831c8e80ac90e5eed20df386e28f`.
- [x] Independently recomputed all five payload hashes; all match `BUILD-MANIFEST.txt`: Image.gz `e5022e834a54f0e9a1ae4121466352995124f58917774838e1d6c930f029ccaa`; EBBG DTB `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`; Tianma DTB `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`; .config `d82961da36d590b20dd5a714e58ab59379a34b78ae91087d8ef9cb0cfd2e9e02`; System.map `3f60fe9d39cc0ac4539903b3d08921a19b0bdaeb8de7a0bf88ce1c904c838dc9`.
- [x] Effective config confirms 48-bit VA/PA, COMPAT, SELinux, built-in KSU, Manual Hook, automatic input hook and KALLSYMS_ALL.
- [ ] Artifact still contains only Image.gz, two standalone DTBs, .config, System.map and manifest; it is not a boot.img/recovery ZIP.
- [ ] The root DTS compatibles are `xiaomi,beryllium`/ `xiaomi,beryllium-ebbg` plus `qcom,sdm845`, while the previously observed legacy runtime DT used `qcom,sdm845-mtp`, `qcom,sdm845`, `qcom,mtp`. Do not blindly rewrite compatibles: bootloader/DTBO matching must be determined from the original boot image and DTBO table.
- [ ] Tianma DTS identifies NT36672A and touch geometry 1080x2246; EBBG DTS identifies FT8719 and the same geometry. Source/build checks are not proof that the correct panel DTB is selected at runtime.
- [ ] Boot animation and Android home-screen milestones are explicitly unverified until a correctly reconstructed image boots on the actual POCO F1. No promise of avoiding the POCO logo can be made from CI alone.
- [ ] Preserve known-good 4.9 boot path and do not flash standalone Image.gz/DTB. Do not publish a flashable ZIP until original boot/ramdisk, DTBO selection, AVB and partition constraints are known.


## Android userspace boot blockers — Binder and first-stage storage (2026-12-23)

- [x] Inspected the actual CI #129 artifact `.config`: `CONFIG_ANDROID_BINDER_IPC` and BinderFS were missing; `CONFIG_BLK_DEV_DM=m`; dm-verity and fscrypt were not enabled.
- [x] This is a concrete Android 13 boot-readiness gap. Binder IPC is required for Android service communication; without it, reaching bootanimation and launcher is not a realistic expectation.
- [x] Updated `synthink_beryllium.config` to enable built-in Binder IPC, BinderFS, the standard three binder devices, built-in device mapper, dm-verity, ext4 and fscrypt.
- [x] Updated CI to assert these exact effective `.config` values after `olddefconfig`, preventing silent Kconfig drops from being published.
- [ ] The new CI must pass all assertions and rebuild Image.gz + both DTBs before this correction is considered build-validated.
- [ ] Verify actual ROM fstab and encryption/verity policy from the original boot ramdisk/vbmeta. dm-verity is enabled in the kernel but must not be forced at runtime if the ROM boot chain does not use it.
- [ ] Root DTB compatibles remain `xiaomi,beryllium` / `xiaomi,beryllium-ebbg` + `qcom,sdm845`, while the old 4.9 runtime DT reported `qcom,sdm845-mtp`, `qcom,sdm845`, `qcom,mtp`. Board ID `69 0` and MSM ID `321 131073` match the reported legacy values, but the compatible-list difference is still an investigation item; do not rewrite it without original bootloader/DTBO evidence.
- [ ] Device-level acceptance remains mandatory: POCO splash -> Android bootanimation -> launcher/home screen, with working display/backlight/touch and no bootloop. CI success is not boot success.

 
## KGSL / Adreno 630 vendor ABI audit (2026-12-23)

- [x] Device diagnostics supplied by the user confirm the running ROM's kernel exposes `/dev/kgsl-3d0`, `/sys/class/kgsl/kgsl-3d0`, and a bound `kgsl-3d` platform driver at `5000000.qcom,kgsl-3d0`.
- [x] Runtime GPU identity is `Adreno630v2`; reported frequency table: 844, 710, 596, 520, 414, 342, 257 and 144 MHz. The governor is `msm-adreno-tz`.
- [x] The same ROM also exposes `/dev/dri/card0`; this does not prove its vendor EGL/graphics stack can operate without KGSL.
- [x] Current SynThink-6.18 tree contains upstream MSM DRM/Adreno A6xx but no downstream KGSL driver source. Mainline DRM's UAPI and KGSL's character-device ioctl/UAPI are distinct interfaces.
- [ ] Treat KGSL as a blocking vendor compatibility item. Determine the exact ROM vendor EGL/GLES/Vulkan/Gralloc/Composer expectations and port a coherent SDM845 KGSL implementation with matching firmware, GMU, power, clock, interconnect, IOMMU and DT integration before claiming graphics readiness.
- [ ] Never add a fictitious `CONFIG_KGSL` option or mark DRM MSM as KGSL-equivalent. Do not change panel timings or root DT compatibles as a workaround for a GPU ABI gap.
- [ ] User-provided AVC denials for `com.franco.kernel` reading `gpubusy` and devfreq are app-domain SELinux denials; they do not establish a KGSL driver fault and do not justify permissive SELinux.
- [ ] Boot-to-home acceptance still requires physical validation of both display pipeline and vendor GPU composition. No physical SynThink-6.18 boot or flashable recovery package exists yet.


## Android graphics bring-up gate — 2026-12-23

- [x] The working Android 13 ROM uses Qualcomm KGSL for Adreno 630 v2: `/dev/kgsl-3d0` (234:0), KGSL sysfs, and the `msm-adreno-tz` devfreq governor were observed by the user.
- [x] The current SynThink 6.18 source has upstream DRM MSM/A630 support, but no integrated Qualcomm KGSL driver. This is not sufficient evidence that the existing vendor graphics HAL can initialize.
- [x] The Qualcomm KGSL source candidate is pinned and audited in `docs/engineering/KGSL-ADRENO630-AUDIT.md`; it is not yet integrated or compiled in this kernel.
- [ ] Before any boot-to-home candidate: integrate and compile a compatible KGSL path, validate the expected ioctl/sysfs ABI and firmware loading, and resolve exclusive ownership of the GPU node between KGSL and DRM MSM.
- [ ] Validate Android graphics composer/gralloc/allocator and SurfaceFlinger startup, then confirm bootanimation and launcher/home on the physical POCO F1.
- [ ] A splash/logo-only boot is a failed test. No flashable boot image or recovery ZIP is currently approved.

This gate is independent of Binder, storage, panel, touch and BakaSU checks: all must pass together for a boot-to-home result.

## Latest 6.18 continuation / boot release gate (2026-12-23)

- [x] The separate `kgsl-port-experiment` branch now carries the pinned Qualcomm KGSL source as an isolated in-tree compile experiment. It is deliberately not merged to `main` because GPU driver binding and vendor runtime compatibility are unresolved.
- [x] CI #149 exposed an actual integration defect: transformed rules were written to `Makefile` while the original higher-priority `Kbuild` remained active, leaving the KGSL archive empty. The preparation script now transforms the active `Kbuild` and preserves the external original as `Kbuild.external` (commit `3b22e866aca5af886b39ff11831aed82e9f825d1`).
- [ ] CI #154 (run `51248180532`) must complete and prove KGSL object archive membership and final linked symbols. A successful `Image.gz` build without KGSL is not sufficient for Android vendor graphics.
- [ ] Actual supplied known-good boot image and matching DTBO have not been parsed in this execution workspace. Do not infer header version, kernel/ramdisk compression, cmdline, bootconfig, AVB or selected panel overlay from synthetic parser tests.
- [ ] Before any flashable output: inspect original boot and DTBO, verify ramdisk init/fstab and encryption/verity, confirm exact board/MSM/panel identity and bootloader handoff, reconstruct a compatible boot image, and verify partition/AVB constraints.
- [ ] No boot.img or recovery ZIP is approved. Preserve working 4.9.337-Chimera-V4 rollback. Do not flash standalone `Image.gz` or DTBs.
- [ ] Final acceptance requires a physical POCO F1 boot through POCO splash → Android bootanimation → launcher/home, with display/backlight/touch, Binder/storage, SELinux and vendor GPU composition functioning. Until that test occurs, the no-stuck-logo requirement is not verified.


## Current GPU compile gate and boot readiness — 2026-12-23

- [x] CI #149 / run 51245794506 completed the generic ARM64 link and generated Image.gz, but the strict post-link check found the KGSL archive empty. This is a real GPU integration failure; the resulting artifact stage was skipped.
- [x] The follow-up experiment branch changes the isolated KGSL composite rule to `obj-y += msm_kgsl.o` while retaining CI assertions for `CONFIG_QCOM_KGSL=y`, QFPROM and the Adreno governor. This is a diagnostic-only test, not an approved production Kbuild rule.
- [x] CI #156 / run 51248720121 started on the new experiment commit. Checkout, pinned KGSL preparation and source-invariant tests passed; compiler cleanup was in progress at last poll.
- [ ] CI #156 must show actual KGSL C compilation, non-empty archive members and linked KGSL symbols before this port can progress to runtime integration.
- [ ] Even a passing KGSL compile test does not establish bootability: GPU-node ownership, firmware loading, vendor KGSL ioctl/sysfs ABI, OPP/power/interconnect, HWC/gralloc and SurfaceFlinger remain unverified.
- [ ] Keep boot packaging blocked. Do not use standalone Image.gz/DTBs or generate a flashable ZIP from compile-only artifacts. The supplied known-good boot image must remain the reference input for exact header/ramdisk/cmdline inspection; do not ask the user to resend it.
- [ ] No 6.18 physical boot has been demonstrated. POCO splash → Android bootanimation → launcher/home remains the required device-level acceptance test, not something CI can certify.


## Superseding GPU build / boot gate — CI #182 (2026-12-23)

This section supersedes older pending statements above that CI #156/#154 or the empty KGSL archive are still the current compile gate.

- [x] The isolated `kgsl-port-experiment` has since passed combined KGSL + DRM MSM compilation/link in CI #180 and #181; CI #182 (run `51280960683`, commit `35037888754491842dcf6abb944e58dcc960a981`) also completed successfully.
- [x] CI #182 produced `Image.gz`, EBBG and Tianma DTBs, `.config`, `System.map` and manifest. Artifact ID `17640172953`; SHA-256 `08683be002d189682a84723fe428b6a51ee64bcb3a0ff6d455446522f02d47eb`. This is a build artifact, not a boot.img or flashable ZIP.
- [x] Source-level regression test for DRM Adreno skip and independent MDP component registration passed. It does not demonstrate actual boot-parameter parsing, GPU node ownership, DPU/DSI runtime binding, KGSL probe, firmware load or Android composition.
- [ ] Earlier CI #149/#156 empty-archive notes are historical diagnostics, not the current state. Do not use them as evidence that the present experiment still has an empty archive.
- [ ] Keep KGSL changes isolated on `kgsl-port-experiment`; no merge to `main` until the vendor KGSL ABI/HAL, GMU/ZAP firmware, OPP/power/interconnect, and DRM DPU/DSI coexistence are validated.
- [ ] Original boot/DTBO/AVB evidence remains unavailable for direct inspection in this execution. Preserve all prior user-supplied device facts, but do not infer missing boot header, ramdisk, bootconfig, selected DTBO or AVB details.
- [ ] Boot packaging remains blocked. Do not flash `Image.gz` or either standalone DTB. No physical 6.18 boot has been demonstrated.
- [ ] Device acceptance remains: POCO splash → Android bootanimation → launcher/home, with display/backlight/touch, storage/Binder, SELinux and vendor graphics composition working. A splash-only or rebooting device is a failed test.


## 2026-12-23 — Follow-up repository/branch audit after CI #182

- [x] Rechecked repository branch heads: `main` is at `a5971fc7cc2e35adefb9af5e60e9aead3c811703`; the existing `kgsl-port-experiment` branch is at `ef27360fdc29744b5d24ae9f2af17d3bc44af564`.
- [x] Confirmed the main branch's latest commits are documentation-only follow-ups to the CI #182 evidence. No new source integration or bootable image was introduced on main by those commits.
- [x] Found an additional pre-existing branch named `kgsl-port-v2` at `fdb73be4de9d78aaf772e1250c961abc8f784afa`. This audit did not create or modify it; do not use or merge it without an explicit review. Continue the active experiment only on the established `kgsl-port-experiment` branch.
- [x] Re-read the CI #182 GPU/display source regression test and workflow. The workflow validates source invariants, compiles the combined experimental kernel and checks DTBs; it does not run the kernel on the POCO F1, parse the original boot image, or validate Android userspace graphics.
- [ ] Reconcile the latest experiment-branch head after `ef27360fdc29744b5d24ae9f2af17d3bc44af564` with the exact CI run and inspect the changed source before treating it as validated. CI #182 only proves commit `35037888754491842dcf6abb944e58dcc960a981`.
- [ ] Confirm the exact compiled built-in parameter namespace and boot-time activation of the DRM Adreno skip control; the static source test alone does not prove that the final boot command line supplies the parameter or that the GPU node is exclusively bound to KGSL at runtime.
- [ ] Reconstruct boot.img only after the actual known-good boot image and matching DTBO/AVB/ramdisk metadata are parsed. No boot image or recovery ZIP is approved.
- [ ] Physical acceptance is still open: the POCO F1 must pass splash → Android bootanimation → launcher/home, with display/backlight/touch, Binder/storage, GPU composition and BakaSU checked. A logo-only boot is a failure.
