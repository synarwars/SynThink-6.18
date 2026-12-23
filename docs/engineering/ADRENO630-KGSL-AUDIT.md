# Adreno 630 / KGSL compatibility audit

Date: 2026-12-23  
Target: Xiaomi POCO F1 (beryllium), SDM845, Android 13

## Target ROM evidence (user-provided)

| Item | Observed value |
|---|---|
| GPU model | `Adreno630v2` |
| KGSL device | `/dev/kgsl-3d0`, major:minor `234:0` |
| Power levels | 8 |
| Maximum power-level index | 0 |
| Minimum power-level index | 7 |
| Clock at sampling time | 257 MHz |
| Firmware files | `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.mdt`, `a630_zap.elf`, `a630_zap.b00`, `a630_zap.b01`, `a630_zap.b02` |
| KGSL/GPU modules in `/vendor/lib/modules` | No matching filenames listed |

The absence of a vendor module filename does not mean KGSL is absent on the running 4.9 kernel; it may be built in. The runtime device and sysfs evidence proves the ABI is present on the current ROM.

## Linux 6.18 source audit

- The repository contains upstream `drivers/gpu/drm/msm`, including Adreno A6xx and GMU code.
- The repository does not contain a downstream Qualcomm KGSL implementation exposing the legacy `/dev/kgsl-3d0` character-device interface and associated KGSL sysfs ABI.
- DRM MSM and KGSL are different userspace interfaces. Having `CONFIG_DRM_MSM=y`, a DRM card node, or upstream Adreno 6xx support does not establish compatibility with Android userspace that opens KGSL.
- The current Beryllium DTS enables `&gpu` and declares `qcom/sdm845/beryllium/a630_zap.mbn` for the ZAP shader. The device firmware listing instead shows `a630_zap.mdt`, `.elf`, and split `.b00/.b01/.b02` files. Confirm the firmware-loader naming/packaging contract before changing either side.

## Required work (not complete)

1. Select a maintained SDM845 KGSL source implementation and assess its Linux 6.18 API compatibility before porting. Do not invent a Kconfig option or copy a driver from an unrelated SoC/kernel without review.
2. Preserve the Android KGSL userspace contract required by this ROM: device node, ioctl ABI, sysfs attributes, power-level semantics, devfreq integration and expected governor behavior.
3. Audit SDM845 GMU firmware loading, ZAP firmware packaging, reserved memory, clocks, regulators, power domains, OPP tables, interconnect/bandwidth votes, IOMMU and runtime PM.
4. Verify Adreno 630 GPU initialization and recovery under load, then validate the ROM's HWC/Gralloc/SurfaceFlinger path and hardware acceleration.
5. If the ROM can instead use upstream DRM MSM, prove this with its actual graphics userspace/HAL configuration and a complete boot/runtime test. Do not assume it.

## Validation status

- [x] Device-side KGSL/Adreno model, device number, power-level count/range, clock and firmware inventory captured.
- [x] Source/config audit identifies upstream DRM MSM but no downstream KGSL driver in this repository.
- [ ] Compatible KGSL driver integrated and built.
- [ ] Firmware/DT/power/OPP integration verified.
- [ ] Android graphics HAL and SurfaceFlinger verified on-device.
- [ ] Full boot reaches bootanimation and launcher with working GPU acceleration.

**Status: BLOCKER.** Kernel compilation or DRM MSM support alone is insufficient evidence that this Android 13 ROM's GPU stack will work.
