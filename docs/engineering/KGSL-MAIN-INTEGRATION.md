# KGSL SDM845 integration status

Updated: 2026-12-23
Target: POCO F1 / Beryllium / SDM845
Source pin: Qualcomm KGSL 9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473

## Moved to main

- [x] Qualcomm KGSL source is referenced from main as a pinned Git submodule.
- [x] Kernel GPU Kconfig and Makefile expose the KGSL directory to Kbuild.
- [x] Linux 6.18 compatibility preparation and archive verification scripts are included.
- [x] GPU/display split source regression tests are included.
- [x] A separate experimental Beryllium config enables KGSL for compile/link CI only.
- [x] A dedicated main-branch CI workflow builds the KGSL + DRM MSM candidate and publishes evidence artifacts.

## Proven by earlier experiment CI

- [x] Qualcomm KGSL source compiled into an 84-object archive.
- [x] Combined KGSL + DRM MSM vmlinux link passed in experiment CI #180/#182.
- [x] Both Beryllium panel DTBs passed static panel/touch source checks in the earlier experiment build.

## Not yet proven

- [ ] This transplanted main-branch build must rerun successfully.
- [ ] Runtime GPU node ownership and msm.skip_gpu=1 boot-parameter activation.
- [ ] GMU, SQE and ZAP firmware loading on the target ROM.
- [ ] Android vendor KGSL ioctl/sysfs ABI and GPU HAL compatibility.
- [ ] GPU OPP/voltage/bandwidth values.
- [ ] Boot image/DTBO/AVB reconstruction and recovery ZIP.
- [ ] Physical POCO splash -> Android bootanimation -> launcher/home validation.

## Safety gate

The production synthink_beryllium.config is not changed to enable KGSL. The separate experiment config and CI artifact are compile/link candidates only. Do not flash them until runtime ownership, firmware, boot-chain and physical boot gates pass.
