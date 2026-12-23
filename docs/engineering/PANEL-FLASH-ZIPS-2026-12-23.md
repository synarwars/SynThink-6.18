# Separate NVT and FTS recovery ZIPs — 2026-12-23

## Request
Produce two independent POCO F1 / Beryllium recovery-flashable ZIPs, one for NVT and one for FTS/FocalTech, each containing a kernel payload concatenated with the matching compiled DTB.

## Verified source-to-DTB mapping
- **NVT ZIP**: Tianma panel DTS + Novatek NT36672A touchscreen node (`novatek,nt36672a-ts`, I2C address 0x01). Source: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-tianma.dts`.
- **FTS ZIP**: EBBG panel DTS + FocalTech FT8719 touchscreen node (`focaltech,ft8719`, I2C address 0x38). Source: `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts`.
- Both DTS variants include shared Beryllium SDM845 identity declarations and must be checked against compiled DTBs before packaging.
- These are distinct panel + touchscreen assemblies, not interchangeable DTBs. The NVT/Tianma variant matches the previously recorded current panel name; FTS/EBBG is a separate alternative.

## Changes committed to main
- Added `.github/workflows/beryllium-panel-flash-zips.yml`.
- Workflow consumes the exact successful LLVM build artifact, checks that each Image.gz-dtb payload ends with its corresponding compiled DTB, checks FDT magic and panel/controller identifiers, then packages two independent ZIPs.
- Uses pinned AnyKernel3 commit `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`.
- ZIPs target only the Beryllium `boot` partition and include a device codename guard. No separate DTBO is written.
- Added the packaging workflow to LLVM build path triggers so a fresh build runs and then invokes packaging through `workflow_run`.
- Expected artifacts: `SynThink-6.18.70-beryllium-NVT.zip`, `SynThink-6.18.70-beryllium-FTS.zip`, and `SHA256SUMS`.

## Current status
- [x] NVT and FTS/FocalTech DTS pairings identified from source.
- [x] Separate recovery ZIP packaging workflow committed on main.
- [x] Packaging workflow tied to exact successful build SHA (including manual run-ID selection).
- [x] Fresh LLVM build trigger added for packaging.
- [ ] Fresh kernel build completes.
- [ ] Both ZIPs are produced and archive integrity checks pass.
- [ ] Recovery installation script behavior is validated against a representative Beryllium boot image.
- [ ] AVB/repack compatibility is validated.
- [ ] Physical device boot to bootanimation and HOME is not yet tested.

## Safety / release note
Do not flash the FTS/EBBG ZIP on the known Tianma/NVT panel device. Use the NVT/Tianma ZIP for that recorded panel identity. The FTS ZIP is a separate hardware variant and should only be used on a matching EBBG + FocalTech assembly. CI archive validation is not a handset boot test. Neither ZIP is approved as a known-good release until its build, repack, AVB, and recovery installation checks complete.